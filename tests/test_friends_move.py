#!/usr/bin/env python3
"""The one-time move of what she knew of the inhabitants into the friend
tables (core.friends.move), on temporary databases only."""

import copy
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from core.auth.user_db import UserDatabase
from core.friends.move import move_once, move_out
from core.friends.store import FriendStore
from core.heartbeat.host import JenbinaHost
from core.heartbeat.store import BeingStore, NotOwner
from core.interaction.chat_handler import handle_chat_interaction, history_context
from core.person.person import Person

NOW = datetime(2026, 12, 29, 12, 0)
MET = datetime(2026, 12, 20, 9, 30)
LAST = datetime(2026, 12, 28, 18, 45)
STALE = timedelta(seconds=120)
OWNER = "host:1:aa"
MIRA = "minecraft:Mira"
ANN = {"id": 1, "display_name": "Ann"}


def relationship(trust=52.0, closeness=41.0):
    return {"trust": trust, "closeness": closeness, "conflict": 4.0, "interactions": 6}


def thought(content):
    return {"content": content, "mode": "rumination", "trigger": content, "emotional_tone": "calm",
            "intensity": 0.5, "timestamp": 1.0}


def old_person_state() -> dict:
    """Her saved state as it was before, with MARKED in every place to be cleared."""
    person = Person()
    person.init_social_cognition()
    person.working_memory.add_note("MARKED note: Mira said the cows left", cycles=3)
    data = json.loads(person.serialize())
    data["working_memory"]["buffer"] = [
        {"content": "MARKED in mind", "source": "experience", "salience": 0.9, "entered_at": 1.0, "source_id": "x"}]
    data["inner_monologue"] = {
        "thought_history": [thought("MARKED thought")], "current_thought": thought("MARKED now"),
        "consecutive_mode_counts": {"rumination": 2}, "last_mode": "rumination", "needs_snapshots": [{"hunger": 50}]}
    model = {"beliefs": ["MARKED belief"], "interests": {"nature": 0.5}, "inferred_emotional_state": "happy",
             "relationship": relationship()}
    data["social_cognition"] = {"models": {
        MIRA: model, "Ann": {"beliefs": ["likes tea"], "relationship": relationship(70, 60)}}}
    return data


def old_situation(lines=("me: Hello there", "Mira: MARKED hi")) -> dict:
    return {
        "phase": "awake", "phase_since": NOW.isoformat(), "awake_since": NOW.isoformat(), "location": "Home",
        "last_beat_at": NOW.isoformat(), "beats_day": "2026-12-29", "beats_count": 3, "beat_index": 7,
        "last_chat_at": MET.isoformat(),
        "history": [{"action_decision": {"chosen_action": "MARKED history"}}],
        "last_responses": {"action_decision": {"chosen_action": "MARKED response"}},
        "reflection": "MARKED reflection",
        "world": {"minecraft": {
            "home": [1.0, 64.0, 2.0], "talks": {"day": "2026-12-29", "count": 2}, "deaths": 1,
            "heard": [{"from": "Mira", "text": "MARKED heard", "whisper": True, "at": NOW.isoformat()}],
            "people": {"Mira": {"met": MET.isoformat(), "talks": 3, "last": LAST.isoformat(),
                                "lines": list(lines)}},
        }},
    }


class MoveCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.db_path = os.path.join(temporary.name, "users.db")
        self.user_db = UserDatabase(self.db_path)
        created = self.user_db.create_or_update_user(
            firebase_uid="user-1", email="user-1@example.test", display_name="Ann")
        self.assertEqual(created["id"], ANN["id"])
        self.being = BeingStore(self.db_path)
        self.friends = FriendStore(self.being)

    def save(self, state, situation):
        text = state if isinstance(state, str) else json.dumps(state)
        self.assertTrue(self.being.save_state(text, situation))

    def move(self):
        self.being.acquire_lease(OWNER, NOW, STALE)
        return move_once(self.being, OWNER, NOW)

    def saved(self) -> tuple[dict, dict]:
        text, situation = self.being.load_state()
        return json.loads(text), situation

    def raw_row(self):
        with sqlite3.connect(self.db_path) as conn:
            return conn.execute("SELECT person_state_json, situation_json FROM being_state").fetchone()

    def marks(self):
        with sqlite3.connect(self.db_path) as conn:
            return [name for name, in conn.execute("SELECT name FROM friend_marks")]

    def make_host(self):
        llm = MagicMock()
        host = JenbinaHost(self.being, self.user_db, llm, llm, llm, clock=lambda: NOW,
                           meta_cognitive_system=MagicMock())
        self.addCleanup(host.stop)
        return host


class TestMove(MoveCase):
    def test_scores_lines_and_dates_move_and_quotes_go(self):
        state, situation = old_person_state(), old_situation()
        self.save(state, situation)
        self.assertTrue(self.move())

        view = self.friends.view(MIRA)
        self.assertEqual((view.name, view.closeness, view.trust, view.highest), ("Mira", 41.0, 52.0, 41.0))
        self.assertEqual((view.met_at, view.last_contact_at), (MET, LAST))
        self.assertEqual([(m.by, m.form, m.text, m.at) for m in self.friends.messages(MIRA)],
                         [("her", "said", "Hello there", LAST), ("friend", "said", "MARKED hi", LAST)])
        self.assertEqual([f.friend_id for f in self.friends.friends()], [MIRA])

        after_state, after_situation = self.saved()
        self.assertNotIn("MARKED", json.dumps([after_state, after_situation]))
        self.assertEqual(after_state["working_memory"]["notes"], [])
        self.assertEqual(after_state["working_memory"]["buffer"], [])
        self.assertIsNone(after_state["inner_monologue"]["current_thought"])
        self.assertEqual(after_state["inner_monologue"]["thought_history"], [])
        self.assertEqual(sorted(after_state["social_cognition"]["models"]), ["Ann"])
        own = after_situation["world"]["minecraft"]
        self.assertEqual((own["heard"], "people" in own), ([], False))

        # Everything else is as it was.
        def without_cleared(person, world):
            person, world = copy.deepcopy(person), copy.deepcopy(world)
            for key in ("notes", "buffer"):
                del person["working_memory"][key]
            for key in ("current_thought", "thought_history"):
                del person["inner_monologue"][key]
            del person["social_cognition"]["models"]
            for key in ("history", "last_responses", "reflection"):
                del world[key]
            for key in ("heard", "people"):
                world["world"]["minecraft"].pop(key, None)
            return person, world

        self.assertEqual(without_cleared(after_state, after_situation), without_cleared(state, situation))
        self.assertEqual(after_state["social_cognition"]["models"]["Ann"],
                         state["social_cognition"]["models"]["Ann"])

    def test_move_out_changes_nothing_it_was_given(self):
        state, situation = old_person_state(), old_situation()
        before = copy.deepcopy((state, situation))
        move_out(state, situation, set())
        self.assertEqual((state, situation), before)

    def test_a_closeness_below_where_friends_start_stays(self):
        state = old_person_state()
        state["social_cognition"]["models"][MIRA]["relationship"] = relationship(48, 12)
        self.save(state, old_situation())
        self.move()
        view = self.friends.view(MIRA)
        self.assertEqual((view.closeness, view.trust, view.highest), (12.0, 48.0, 35.0))

    def test_an_unanswered_talk_moves_without_a_contact_date(self):
        self.save(old_person_state(), old_situation(lines=("me: Hello?", "me: Anyone?")))
        self.move()
        view = self.friends.view(MIRA)
        self.assertEqual((view.met_at, view.last_contact_at), (MET, None))
        self.assertEqual([(m.by, m.text) for m in view.last], [("her", "Hello?"), ("her", "Anyone?")])

    def test_a_model_that_belongs_to_an_account_is_left_alone(self):
        state = old_person_state()
        state["social_cognition"]["models"]["minecraft:Old"] = {"beliefs": ["an account"],
                                                                "relationship": relationship(80, 75)}
        self.save(state, old_situation())
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("INSERT INTO being_people (user_id, person_key) VALUES (5, 'minecraft:Old')")
        self.move()
        models = self.saved()[0]["social_cognition"]["models"]
        self.assertEqual(sorted(models), ["Ann", "minecraft:Old"])
        self.assertEqual(models["minecraft:Old"], state["social_cognition"]["models"]["minecraft:Old"])
        self.assertIsNone(self.friends.view("minecraft:Old"))

    def test_an_adopted_being_is_marked_and_starts(self):
        # No row of her own yet: she is taken from an account saved before Minecraft.
        person = Person()
        person.init_social_cognition()
        person.working_memory.add_note("kept: from before", cycles=3)
        self.user_db.save_person_state(ANN["id"], person.serialize())
        host = self.make_host()
        self.assertTrue(host.start(threads=False))
        self.assertEqual(self.marks(), ["moved"])
        self.assertEqual(self.friends.friends(), [])
        self.assertEqual(self.saved()[0]["working_memory"]["notes"][0]["content"], "kept: from before")

    def test_it_happens_once(self):
        self.save(old_person_state(), old_situation())
        self.assertTrue(self.move())
        # What is saved afterwards is hers and stays.
        state, situation = self.saved()
        situation["reflection"] = "a later thought"
        self.save(state, situation)
        self.assertFalse(move_once(self.being, OWNER, NOW))
        self.assertEqual(self.saved()[1]["reflection"], "a later thought")
        self.assertEqual(len(self.friends.messages(MIRA)), 2)

    def test_only_the_owner_moves_her(self):
        self.save(old_person_state(), old_situation())
        self.being.acquire_lease("other:1:zz", NOW, STALE)
        before = self.raw_row()
        with self.assertRaises(NotOwner):
            move_once(self.being, OWNER, NOW)
        self.assertEqual((self.raw_row(), self.marks()), (before, []))


class TestTheStartedHost(MoveCase):
    def test_the_started_host_never_had_the_old_words(self):
        self.save(old_person_state(), old_situation())
        host = self.make_host()
        self.assertTrue(host.start(threads=False))
        prompts = []

        def reply(messages):
            prompts.extend(message.content for message in messages)
            return SimpleNamespace(content="Hello Ann.")

        with host.chat_turn(ANN) as turn:
            recent, world = history_context(turn.history)
            handle_chat_interaction(
                st=MagicMock(), llm=SimpleNamespace(invoke=reply),
                needs_response=turn.last_responses.get("needs_response", {}),
                world_description=turn.last_responses.get("world_description", "{}"),
                action_decision=turn.last_responses.get("action_decision", {}),
                user_input="what have you been up to?",
                person_state=host.person.get_current_state(partner=turn.person_key),
                conversation_context=None, memory_manager=None, user_id=turn.user_id,
                person=host.person, conversation_partner_name=turn.person_key, recent_actions=recent)
        self.assertTrue(prompts)
        self.assertNotIn("MARKED", "\n".join(prompts))

        host.save()
        host.stop()
        again = self.make_host()
        self.assertTrue(again.start(threads=False))
        self.assertNotIn("MARKED", json.dumps(self.being.load_state()))
        self.assertNotIn("MARKED", again.person.serialize())

    def test_it_happens_before_she_is_loaded_and_before_any_chat(self):
        self.save(old_person_state(), old_situation())
        host = self.make_host()
        order = []
        real_load = self.being.load_state

        def moving(*args):
            order.append(("move_once", host.hosting))
            return move_once(*args)

        def loading():
            order.append(("load_state", host.hosting))
            return real_load()

        with patch("core.heartbeat.host.move_once", side_effect=moving), \
                patch.object(self.being, "load_state", side_effect=loading):
            self.assertTrue(host.start(threads=False))
            order.append(("started", host.hosting))
        self.assertEqual(order, [("move_once", False), ("load_state", False), ("started", True)])

    def test_a_stop_in_the_middle_changes_nothing(self):
        self.save(old_person_state(), old_situation())
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("CREATE TRIGGER no_mark BEFORE INSERT ON friend_marks "
                         "BEGIN SELECT RAISE(ABORT, 'stopped here'); END")
        before = self.raw_row()
        host = self.make_host()
        with self.assertRaises(sqlite3.Error):
            host.start(threads=False)
        self.assertEqual(self.raw_row(), before)
        self.assertEqual((self.friends.friends(), self.friends.messages(MIRA), self.marks()), ([], [], []))
        self.assertFalse(host.hosting)
        self.assertEqual(self.being.lease_owner(), "")
        host.stop()
        self.assertEqual(self.raw_row(), before)

        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DROP TRIGGER no_mark")
        self.assertTrue(self.make_host().start(threads=False))
        self.assertEqual((len(self.friends.messages(MIRA)), self.marks()), (2, ["moved"]))


class TestOddStates(MoveCase):
    def odd(self):
        def person(change):
            state = old_person_state()
            change(state)
            return state, old_situation()

        def world(change):
            situation = old_situation()
            change(situation)
            return old_person_state(), situation

        def own(change):
            return world(lambda s: change(s["world"]["minecraft"]))

        def mira(value):
            return own(lambda o: o["people"].update(Mira=value))

        def model(value):
            return person(lambda p: p["social_cognition"]["models"].update({MIRA: value}))

        bare = old_person_state()
        for part in ("working_memory", "inner_monologue", "social_cognition"):
            del bare[part]
        yield "nothing optional", (bare, {})
        yield "working memory is a list", person(lambda p: p.update(working_memory=[]))
        yield "monologue is a list", person(lambda p: p.update(inner_monologue=["MARKED"]))
        yield "social memory is a list", person(lambda p: p.update(social_cognition=[]))
        yield "models are a list", person(lambda p: p.update(social_cognition={"models": []}))
        yield "a model is a list", model(["MARKED"])
        yield "a relationship is text", model({"relationship": "close"})
        yield "scores are not numbers", model({"relationship": {"trust": None, "closeness": "near"}})
        yield "scores are not finite", model({"relationship": {"trust": float("nan"), "closeness": float("inf")}})
        yield "history is a dict", world(lambda s: s.update(history={"a": "MARKED"}))
        yield "world is a list", world(lambda s: s.update(world=["MARKED"]))
        yield "minecraft is a list", world(lambda s: s.update(world={"minecraft": ["MARKED"]}))
        yield "heard is a dict", own(lambda o: o.update(heard={"a": "MARKED"}))
        yield "people is a list", own(lambda o: o.update(people=["MARKED"]))
        yield "a person is a list", mira(["MARKED"])
        yield "half an emoji in a line", mira({"lines": ["me: hi \ud83d", "Mira: MARKED \udc00"]})
        yield "lines are text", mira({"lines": "MARKED", "met": "not a date", "last": 7})
        yield "lines are odd", mira({"lines": [None, 7, "MARKED nobody said"]})
        yield "a name that is not plain", own(lambda o: o["people"].update({"Bad Name": {"lines": ["me: MARKED"]}}))

    def test_odd_states_still_start(self):
        for label, (state, situation) in self.odd():
            with self.subTest(label):
                self.setUp()
                self.save(state, situation)
                host = self.make_host()
                self.assertTrue(host.start(threads=False))
                self.assertEqual(self.marks(), ["moved"])
                after_state, after_situation = self.saved()
                self.assertNotIn("MARKED", json.dumps([after_state, after_situation]))
                host.stop()

    def test_an_unusable_state_is_left_as_it_is(self):
        for text in ("{", "[]", "{}", '"MARKED"', '{"maslow_needs": {}}'):
            with self.subTest(text):
                self.setUp()
                self.save(text, old_situation())
                before = self.raw_row()
                self.assertFalse(self.move())
                self.being.release_lease(OWNER)
                host = self.make_host()
                with self.assertRaises(Exception):
                    host.start(threads=False)
                host.stop()
                self.assertEqual((self.raw_row(), self.marks(), self.friends.friends()), (before, [], []))
                self.assertEqual(self.being.lease_owner(), "")


if __name__ == "__main__":
    unittest.main()
