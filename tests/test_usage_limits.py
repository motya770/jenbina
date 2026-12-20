"""Usage limits: message length, messages per day and the allowed accounts."""

import os
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.auth.user_db import UserDatabase
from core.interaction.guardrails import BLOCKED_MESSAGE_TYPE
from core.interaction.usage_limits import (
    COUNT_UNAVAILABLE_NOTICE,
    DEFAULT_MAX_MESSAGE_CHARS,
    DEFAULT_MAX_MESSAGES_PER_DAY,
    email_allowed,
    load_limits,
    message_refusal,
)
from core.ui import chat as chat_ui
from tests.test_greeting_generation import _FakeSessionState


class TestLoadLimits(unittest.TestCase):
    def test_defaults(self):
        limits = load_limits({})
        self.assertEqual(limits.max_message_chars, DEFAULT_MAX_MESSAGE_CHARS)
        self.assertEqual(limits.max_messages_per_day, DEFAULT_MAX_MESSAGES_PER_DAY)
        self.assertEqual(limits.allowed_emails, frozenset())

    def test_values_from_the_environment(self):
        limits = load_limits({
            "JENBINA_MAX_MESSAGE_CHARS": "10",
            "JENBINA_MAX_MESSAGES_PER_USER_PER_DAY": "0",
            "JENBINA_ALLOWED_EMAILS": "A@x.com, b@Y.com,,",
        })
        self.assertEqual(limits.max_message_chars, 10)
        self.assertEqual(limits.max_messages_per_day, 0)
        self.assertEqual(limits.allowed_emails, frozenset({"a@x.com", "b@y.com"}))

    def test_unreadable_values_fall_back_to_defaults(self):
        limits = load_limits({
            "JENBINA_MAX_MESSAGE_CHARS": "lots",
            "JENBINA_MAX_MESSAGES_PER_USER_PER_DAY": "-3",
        })
        self.assertEqual(limits.max_message_chars, DEFAULT_MAX_MESSAGE_CHARS)
        self.assertEqual(limits.max_messages_per_day, DEFAULT_MAX_MESSAGES_PER_DAY)


class TestEmailAllowed(unittest.TestCase):
    def test_everyone_when_no_list(self):
        self.assertTrue(email_allowed("anyone@example.com", load_limits({})))

    def test_only_listed_accounts_case_insensitively(self):
        limits = load_limits({"JENBINA_ALLOWED_EMAILS": "friend@example.com"})
        self.assertTrue(email_allowed("Friend@Example.COM", limits))
        self.assertFalse(email_allowed("stranger@example.com", limits))
        self.assertFalse(email_allowed("", limits))
        self.assertFalse(email_allowed(None, limits))


class TestMessageRefusal(unittest.TestCase):
    def setUp(self):
        self.limits = load_limits({
            "JENBINA_MAX_MESSAGE_CHARS": "20",
            "JENBINA_MAX_MESSAGES_PER_USER_PER_DAY": "3",
        })

    def test_a_short_message_under_the_limit_passes(self):
        self.assertIsNone(message_refusal("hello", 2, limits=self.limits))

    def test_a_long_message_is_refused_even_for_the_admin(self):
        notice = message_refusal("x" * 21, 0, exempt=True, limits=self.limits)
        self.assertIn("20", notice)

    def test_the_daily_limit(self):
        self.assertIn("3 messages", message_refusal("hi", 3, limits=self.limits))
        self.assertIsNone(message_refusal("hi", 3, exempt=True, limits=self.limits))

    def test_zero_means_unlimited(self):
        limits = load_limits({"JENBINA_MAX_MESSAGES_PER_USER_PER_DAY": "0"})
        self.assertIsNone(message_refusal("hi", 10_000, limits=limits))


class TestCountRecentMessages(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.tmp.close()
        self.db = UserDatabase(db_path=self.tmp.name)
        self.user = self.db.create_or_update_user("u1", "a@b.c", "A")
        self.other = self.db.create_or_update_user("u2", "d@e.f", "D")

    def tearDown(self):
        os.unlink(self.tmp.name)

    def test_counts_only_this_users_recent_messages_of_the_given_types(self):
        uid = self.user["id"]
        self.db.store_message(uid, "A", "one", "user_message")
        self.db.store_message(uid, "A", "two", BLOCKED_MESSAGE_TYPE)
        self.db.store_message(uid, "Jenbina", "reply", "jenbina_response")
        self.db.store_message(self.other["id"], "D", "other", "user_message")
        old = self.db.store_message(uid, "A", "old", "user_message")
        conn = self.db._get_conn()
        conn.execute("UPDATE conversations SET created_at = datetime('now', '-2 days') WHERE id = ?", (old,))
        conn.commit()
        conn.close()
        self.assertEqual(self.db.count_recent_messages(uid), 1)
        self.assertEqual(self.db.count_recent_messages(uid, ("user_message", BLOCKED_MESSAGE_TYPE)), 2)
        self.assertEqual(self.db.count_recent_messages(uid, ()), 0)


class TestChatRefusal(unittest.TestCase):
    def _run(self, text, admin=False, sent=0, env=None, count_error=None):
        db = MagicMock()
        db.count_recent_messages.return_value = sent
        if count_error is not None:
            db.count_recent_messages.side_effect = count_error
        st = MagicMock()
        st.session_state = _FakeSessionState(current_user={"id": 7}, user_db=db)
        limits = load_limits(env or {"JENBINA_MAX_MESSAGE_CHARS": "10",
                                     "JENBINA_MAX_MESSAGES_PER_USER_PER_DAY": "2"})
        with patch.object(chat_ui, "st", st), \
                patch.object(chat_ui, "is_admin", return_value=admin), \
                patch("core.interaction.usage_limits.get_limits", return_value=limits):
            return chat_ui.chat_refusal(text), db

    def test_too_long(self):
        notice, _ = self._run("x" * 11)
        self.assertIn("10", notice)

    def test_daily_limit_counts_every_message_the_user_sent(self):
        notice, db = self._run("hi", sent=2)
        self.assertIsNotNone(notice)
        db.count_recent_messages.assert_called_once_with(7, ("user_message", BLOCKED_MESSAGE_TYPE))

    def test_admin_is_exempt_from_the_daily_limit(self):
        notice, db = self._run("hi", admin=True, sent=99)
        self.assertIsNone(notice)
        db.count_recent_messages.assert_not_called()

    def test_empty_input(self):
        self.assertIsNone(self._run("")[0])

    def test_an_unreadable_count_refuses_for_now_and_logs_its_type(self):
        import sqlite3
        with self.assertLogs("jenbina.chat", level="WARNING") as logs:
            notice, _ = self._run("hi", count_error=sqlite3.OperationalError("database is locked"))
        self.assertEqual(notice, COUNT_UNAVAILABLE_NOTICE)
        self.assertIn("OperationalError", "\n".join(logs.output))

    def test_an_unreadable_count_does_not_matter_without_a_daily_limit_or_for_the_admin(self):
        unlimited = {"JENBINA_MAX_MESSAGE_CHARS": "10", "JENBINA_MAX_MESSAGES_PER_USER_PER_DAY": "0"}
        notice, db = self._run("hi", env=unlimited, count_error=RuntimeError("down"))
        self.assertIsNone(notice)
        db.count_recent_messages.assert_not_called()
        notice, _ = self._run("hi", admin=True, count_error=RuntimeError("down"))
        self.assertIsNone(notice)

    def test_the_length_check_works_while_the_database_is_down(self):
        notice, _ = self._run("x" * 11, count_error=RuntimeError("down"))
        self.assertIn("10", notice)


if __name__ == "__main__":
    unittest.main()
