#!/usr/bin/env python3
"""The Friends page and a contact's words on the timeline, from a temporary
database. Friends' words are shown as text and nowhere else."""

import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(os.path.dirname(__file__))

from streamlit.testing.v1 import AppTest

from core.friends.contact import Contact
from core.friends.store import FriendStore, Message
from core.heartbeat.store import BeingStore
from core.timeline import make_contact
from core.ui.friends import exchange_html
from core.ui.timeline import build_timeline, render_timeline

NOW = datetime(2026, 12, 29, 12, 0)
OWNER = "host:1:aa"
MIRA = "minecraft:Mira"
ATTACK = '<img src=x onerror=alert(1)> **bold** [x](javascript:1)'


def message(by="friend", text="Hello", form="said", number=1):
    return Message(number, MIRA, by, form, text, NOW)


def script(db_path):
    from core.friends.store import FriendStore
    from core.heartbeat.store import BeingStore
    from core.ui.friends import render_friends
    render_friends(FriendStore(BeingStore(db_path)))


class TestExchangeHtml(unittest.TestCase):
    def test_everything_is_shown_as_text(self):
        html_ = exchange_html([message("friend", ATTACK)], "Mira")
        self.assertNotIn("<img", html_)
        self.assertIn("&lt;img", html_)

    def test_a_blank_line_cannot_end_the_html_and_start_markdown(self):
        html_ = exchange_html([message("friend", "one\n\n**two**\r\rthree\u2028\u2028four")], "Mira")
        self.assertEqual(len(html_.splitlines()), 1)
        self.assertIn("one<br><br>**two**", html_)

    def test_who_said_what(self):
        html_ = exchange_html([message("her", "Hi", number=1), message("friend", "Yes", number=2),
                               message("friend", "The cows left", "overheard", 3)], "Mira")
        self.assertLess(html_.index("Jenbina"), html_.index("Hi"))
        self.assertIn(">Mira</span>", html_)
        self.assertIn(">Mira, overheard</span>", html_)

    def test_no_messages_is_nothing(self):
        self.assertEqual(exchange_html([], "Mira"), "")


class PageCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.db_path = os.path.join(temporary.name, "users.db")
        self.being = BeingStore(self.db_path)
        self.being.acquire_lease(OWNER, NOW, timedelta(seconds=120))
        self.store = FriendStore(self.being)
        self.friends = self.store.as_owner(OWNER)

    def talk(self, lines, when=NOW):
        contact = Contact(MIRA, "Mira", "talk", delivered=True, answered=True, answers=1)
        return self.friends.record_talk(contact, lines, "Home", when)

    def page(self):
        app = AppTest.from_function(script, args=(self.db_path,), default_timeout=30)
        app.run()
        self.assertFalse(app.exception)
        return app

    @staticmethod
    def shown(app):
        return "\n".join(element.value for element in app.markdown)


class TestFriendsPage(PageCase):
    def test_nobody_yet_is_said_plainly(self):
        self.assertIn("She has no friends to show yet.", self.shown(self.page()))

    def test_the_exchange_is_shown(self):
        self.talk([("her", "Hello there"), ("friend", ATTACK)])
        shown = self.shown(self.page())
        self.assertIn("Mira", shown)
        self.assertIn("Hello there", shown)
        self.assertIn("&lt;img", shown)
        self.assertNotIn("<img", shown)

    def test_how_close_they_are_is_in_words_without_numbers(self):
        self.talk([("her", "Hi"), ("friend", "Hi")])
        for closeness, word in ((12.0, "new"), (43.0, "getting to know each other"), (63.0, "friend"),
                                (87.0, "close friend")):
            with self.being._connection() as conn:
                conn.execute("UPDATE friends SET closeness = ?, trust = ?, highest = ?", (closeness, 91.0, 93.0))
            app = self.page()
            everything = self.shown(app) + " ".join(c.value for c in app.caption)
            self.assertIn(f">{word}</span>", everything)
            for number in (f"{closeness:.0f}", "91", "93"):
                self.assertNotIn(number, everything.replace(NOW.strftime("%d %b %H:%M"), ""), number)

    def test_older_and_newer_go_thirty_messages_at_a_time(self):
        # Only a button that leads somewhere is shown: a disabled one looks
        # like any other in this theme.
        for index in range(65):
            self.talk([("friend", f"line-{index:02d}.")], NOW + timedelta(minutes=index))
        app = self.page()

        def on_page(first, last, buttons):
            shown = self.shown(app)
            self.assertIn(f"line-{first:02d}.", shown)
            self.assertIn(f"line-{last:02d}.", shown)
            self.assertNotIn(f"line-{first - 1:02d}.", shown)
            self.assertNotIn(f"line-{last + 1:02d}.", shown)
            self.assertEqual([b.label for b in app.button], buttons)

        on_page(35, 64, ["Older"])
        app.button[0].click().run()
        on_page(5, 34, ["Older", "Newer"])
        app.button[0].click().run()
        on_page(0, 4, ["Newer"])
        app.button[0].click().run()
        on_page(5, 34, ["Older", "Newer"])
        app.button[1].click().run()
        on_page(35, 64, ["Older"])

    def test_one_page_needs_no_buttons(self):
        self.talk([("her", "Hi")])
        self.assertEqual(len(self.page().button), 0)


class TestContactRows(PageCase):
    def rows(self, items, words):
        with patch("core.ui.timeline.st") as st:
            render_timeline(items, words)
        return [c.args[0] for c in st.markdown.call_args_list if "px-event-contact" in c.args[0]]

    def test_a_contact_row_opens_to_its_words(self):
        contact = self.talk([("her", "Hello there"), ("friend", ATTACK)])
        row, = self.rows(build_timeline([], [make_contact(contact, "Home")]), self.store.messages_by_id)
        details = row[row.index("<details"):]
        self.assertIn("Hello there", details)
        self.assertIn("&lt;img", details)
        self.assertNotIn("<img", row)

        silent = Contact(MIRA, "Mira", "talk", delivered=False, answered=False)
        row, = self.rows(build_timeline([], [make_contact(silent, "Home")]), self.store.messages_by_id)
        self.assertNotIn("<details", row)

    def test_words_that_cannot_be_read_leave_the_row_and_print_no_words(self):
        contact = self.talk([("her", "Hello there")])

        def broken(ids):
            raise ValueError("Hello there")

        with patch("builtins.print") as printed:
            row, = self.rows(build_timeline([], [make_contact(contact, "Home")]), broken)
        self.assertNotIn("<details", row)
        self.assertNotIn("Hello there", " ".join(str(c.args) for c in printed.call_args_list))

    def test_the_home_page_gives_the_timeline_the_words(self):
        from test_live import TestHomeScreen
        home = TestHomeScreen("run_home")
        self.addCleanup(home.doCleanups)
        _, host, mocks, _, _, _ = home.run_home()
        render = mocks["core.ui.timeline.render_timeline"]
        self.assertIs(render.call_args.args[1], host.friends.messages_by_id)


if __name__ == "__main__":
    unittest.main()
