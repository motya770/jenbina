#!/usr/bin/env python3
"""The friend tables: the one place a friend's words are kept (core.friends.store)."""

import json
import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from core.friends.contact import Contact
from core.friends.names import plain_name
from core.friends.store import FriendStore, inhabitant_id
from core.heartbeat.store import BeingStore, NotOwner

NOW = datetime(2026, 12, 29, 12, 0)
STALE = timedelta(seconds=120)
OWNER = "host:1:aa"
CONTACT_ = Contact("minecraft:Mira", "Mira", "talk", delivered=True, answered=True, answers=1)
UNANSWERED = Contact("minecraft:Mira", "Mira", "talk", delivered=True, answered=False)


class FriendCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db_path = os.path.join(tmp.name, "users.db")
        self.being = BeingStore(self.db_path)
        self.being.acquire_lease(OWNER, NOW, STALE)
        self.friends = FriendStore(self.being)
        self.mine = self.friends.as_owner(OWNER)

    def takeover(self):
        self.being.release_lease(OWNER)
        self.being.acquire_lease("other:1:zz", NOW, STALE)


class TestNames(unittest.TestCase):
    def test_an_inhabitant_id_is_made_from_a_plain_name_only(self):
        self.assertEqual(inhabitant_id("Mira"), "minecraft:Mira")
        self.assertEqual(plain_name("Tobin_2"), "Tobin_2")
        for name in ("", "Mira the Great", "x" * 17, "<b>", "user:1", None, 7, "Mira\n"):
            self.assertIsNone(plain_name(name))
            with self.assertRaises(ValueError):
                inhabitant_id(name)


class TestOwnership(FriendCase):
    def test_nothing_is_written_by_a_process_that_does_not_own_her(self):
        self.takeover()
        with self.assertRaises(NotOwner):
            self.mine.record_talk(CONTACT_, [("her", "Hi")], "Home", NOW)
        with self.assertRaises(NotOwner):
            self.mine.overheard([("Mira", "Psst", True)], NOW)
        self.assertEqual(self.friends.friends(), [])
        self.assertEqual(self.friends.messages("minecraft:Mira"), [])
        self.assertEqual(self.being.get_events(), [])

    def test_the_owner_reads_and_writes_the_same_tables(self):
        self.mine.record_talk(CONTACT_, [("her", "Hi")], "Home", NOW)
        self.assertEqual(self.mine.view("minecraft:Mira"), self.friends.view("minecraft:Mira"))
        self.assertEqual([f.friend_id for f in self.mine.friends()], ["minecraft:Mira"])


class TestTalk(FriendCase):
    def test_a_talk_and_its_event_are_saved_together_or_not_at_all(self):
        with patch.object(BeingStore, "insert_event", side_effect=sqlite3.OperationalError("disk is full")):
            with self.assertRaises(sqlite3.OperationalError):
                self.mine.record_talk(CONTACT_, [("her", "Hi"), ("friend", "Hello")], "Home", NOW)
        self.assertEqual(self.friends.messages("minecraft:Mira"), [])
        self.assertEqual(self.friends.friends(), [])
        self.assertEqual(self.being.get_events(), [])

    def test_the_event_names_its_messages_and_holds_no_words(self):
        contact = self.mine.record_talk(CONTACT_, [("her", "Hi"), ("friend", "MARKED")], "Home", NOW)
        event = self.being.get_events()[-1]
        self.assertEqual((event["kind"], event["created_at"]), ("contact", NOW))
        self.assertEqual(event["detail"]["location"], "Home")
        self.assertEqual(len(contact.message_ids), 2)
        self.assertEqual(event["detail"]["message_ids"], list(contact.message_ids))
        self.assertNotIn("MARKED", json.dumps(event, default=str))
        stored = self.friends.messages_by_id(contact.message_ids)
        self.assertEqual([(m.by, m.form, m.text, m.at) for m in stored],
                         [("her", "said", "Hi", NOW), ("friend", "said", "MARKED", NOW)])

    def test_a_new_friend_starts_as_new_and_the_dates_follow_the_answer(self):
        self.mine.record_talk(UNANSWERED, [("her", "Hi")], "Home", NOW)
        view = self.friends.view("minecraft:Mira")
        self.assertEqual((view.name, view.closeness, view.trust, view.highest), ("Mira", 35, 50, 35))
        self.assertEqual((view.met_at, view.last_contact_at), (NOW, None))
        later = NOW + timedelta(hours=1)
        self.mine.record_talk(CONTACT_, [("her", "Hi"), ("friend", "Yes")], "Home", later)
        view = self.friends.view("minecraft:Mira")
        self.assertEqual((view.met_at, view.last_contact_at), (NOW, later))
        last = later + timedelta(hours=1)
        self.mine.record_talk(UNANSWERED, [("her", "Still there?")], "Home", last)
        self.assertEqual(self.friends.view("minecraft:Mira").last_contact_at, later)

    def test_a_talk_in_which_nothing_could_be_said_is_not_a_meeting(self):
        nothing = Contact("minecraft:Mira", "Mira", "talk", delivered=False, answered=False, problem="no_words")
        self.mine.record_talk(nothing, [], "Home", NOW)
        view = self.friends.view("minecraft:Mira")
        self.assertIsNone(view.met_at)
        self.assertEqual(self.being.get_events()[-1]["title"], "Jenbina could not find the words to say to Mira.")

    def test_a_view_holds_the_last_ten_that_were_said(self):
        self.mine.overheard([("Mira", "From afar", False)], NOW)
        self.mine.record_talk(CONTACT_, [("her", f"line {i}") for i in range(12)], "Home", NOW)
        view = self.friends.view("minecraft:Mira")
        self.assertEqual([m.text for m in view.last], [f"line {i}" for i in range(2, 12)])

    def test_nobody_has_no_view(self):
        self.assertIsNone(self.friends.view("minecraft:Mira"))
        self.assertEqual(self.friends.friends(), [])
        self.assertEqual(self.friends.messages_by_id([]), [])

    def test_pages_of_an_exchange_go_back_to_the_first_line(self):
        for start in range(0, 70, 10):
            self.mine.record_talk(CONTACT_, [("her", f"line {i}") for i in range(start, start + 10)],
                                  "Home", NOW)
        pages, before = [], None
        while True:
            page = self.friends.messages("minecraft:Mira", before=before, limit=30)
            if not page:
                break
            pages.append([m.text for m in page])
            before = page[0].id
        self.assertEqual([len(p) for p in pages], [30, 30, 10])
        self.assertEqual([t for page in reversed(pages) for t in page], [f"line {i}" for i in range(70)])


class TestOverheard(FriendCase):
    def test_a_character_the_database_cannot_hold_is_replaced(self):
        # Half of an emoji: JSON carries it, SQLite cannot bind it as text.
        self.mine.overheard([("Mira", "psst \ud83d", False)], NOW)
        self.mine.record_talk(CONTACT_, [("her", "hi \ud83d"), ("friend", "\udc00 yes")], "Home", NOW)
        self.assertEqual([m.text for m in self.friends.messages("minecraft:Mira")],
                         ["psst ?", "hi ?", "? yes"])

    def test_only_what_her_voice_was_given_counts_as_shown(self):
        self.mine.overheard([("Mira", "One", False)], NOW)
        given = self.friends.view("minecraft:Mira").overheard
        self.mine.overheard([("Mira", "Two", False)], NOW)              # said while they talk
        self.mine.record_talk(CONTACT_, [("her", "Hi")], "Home", NOW, heard=[m.id for m in given])
        view = self.friends.view("minecraft:Mira")
        self.assertEqual([m.text for m in view.overheard], ["Two"])
        self.assertEqual([m.text for m in view.last], ["Hi"])
        self.assertEqual([(m.text, m.by, m.form) for m in self.friends.messages("minecraft:Mira")],
                         [("One", "friend", "overheard"), ("Two", "friend", "overheard"), ("Hi", "her", "said")])

    def test_overhearing_someone_keeps_the_words_but_is_no_meeting(self):
        self.mine.overheard([("Tobin", "x" * 300, False)], NOW)
        view = self.friends.view("minecraft:Tobin")
        self.assertEqual((view.name, view.met_at, view.last_contact_at), ("Tobin", None, None))
        self.assertEqual(view.overheard[0].text, "x" * 256)
        self.assertEqual(self.being.get_events(), [])

    def test_a_name_that_is_not_plain_never_reaches_the_tables(self):
        self.mine.overheard([("<script>", "Hi", False), ("Mira", "Hello", False), ("Someone", "Yo", True)], NOW)
        self.assertEqual([f.friend_id for f in self.friends.friends()],
                         ["minecraft:Mira", "minecraft:Someone"])

    def test_at_most_twenty_unshown_lines_wait_for_each_friend(self):
        self.mine.overheard([("Mira", f"m{i}", False) for i in range(15)], NOW)
        given = [m.id for m in self.friends.view("minecraft:Mira").overheard]
        self.mine.record_talk(CONTACT_, [("her", "Hi")], "Home", NOW, heard=given)
        self.mine.overheard([("Mira", f"n{i}", False) for i in range(25)], NOW)
        self.mine.overheard([("Tobin", "hello", False)], NOW)
        self.assertEqual([m.text for m in self.friends.view("minecraft:Mira").overheard],
                         [f"n{i}" for i in range(5, 25)])
        self.assertEqual(len(self.friends.view("minecraft:Tobin").overheard), 1)
        # What she was already given stays to be read.
        self.assertEqual(len(self.friends.messages("minecraft:Mira", limit=100)), 15 + 1 + 20)


if __name__ == "__main__":
    unittest.main()
