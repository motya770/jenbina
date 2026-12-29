"""One person never gets anything from another person's conversation: not
their words, not what she said to them, and not who they are.

Every prompt built for one person (chat reply, emotion analysis, insight,
greetings, proactive message) names only that person; everyone else is an
anonymous count. Shared state a chat writes (curiosity, working memory,
narrative, emotions, the timeline) holds no words and no names.
"""

import io
import json
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from core.interaction.chat_handler import (
    generate_first_greeting,
    generate_proactive_message,
    generate_return_greeting,
    handle_chat_interaction,
)
from core.memory.conversation_memory import ChromaMemoryManager
from core.friends.contact import Contact
from core.friends.store import FriendStore
from core.heartbeat.host import ChatTurn
from core.heartbeat.store import BeingStore
from core.memory.autobiography import Autobiography, consolidation_prompt, look_back
from core.person.person import Person
from core.timeline import EventLog, LifeEventLog, make_action


SECRETS = ["ANN-MESSAGE-TEXT", "ANN-BELIEF", "ANN-DOSSIER-FACT"]
# Who Ann is: her name (here also her key, as in a key registered before
# keys came from the account id) and anything that counts her alone.
ANN_IDENTITY = ["Ann", "most_active", "message_count", "outsider"]


def two_people():
    person = Person()
    person.init_social_cognition()
    person.init_self_narrative()
    person.init_curiosity_system()
    person.init_social_interaction_tracker()
    person.receive_message("Ann", "ANN-MESSAGE-TEXT")
    person.send_message("Ann", "reply to ANN-MESSAGE-TEXT")
    ann = person.social_cognition.get_or_create_model("Ann")
    ann.beliefs.append("ANN-BELIEF")
    ann.user_dossier = {"job": "ANN-DOSSIER-FACT"}
    person.social_interaction_tracker.record_chat("Ann", "warm")
    person.receive_message("Bob", "hello from Bob")
    person.social_cognition.get_or_create_model("Bob").user_dossier = {"job": "baker"}
    return person


class CapturingLLM:
    def __init__(self, content="ok"):
        self.prompts = []
        self.calls = []
        self.content = content

    def invoke(self, messages):
        contents = [message.content for message in messages]
        self.calls.append(contents)
        self.prompts.extend(contents)
        return SimpleNamespace(content=self.content)


def chat(person, llm, key, text, name=None, user_id=2, conversation_context=None):
    """One chat turn for the person under ``key``, as the app takes it."""
    return handle_chat_interaction(
        st=MagicMock(), llm=llm, needs_response={}, world_description="{}",
        action_decision={}, user_input=text,
        person_state=person.get_current_state(partner=key),
        conversation_context=conversation_context, memory_manager=None,
        user_id=user_id, person=person, conversation_partner_name=key,
        partner_display_name=name,
    )


class TestNothingCrossesBetweenPeople(unittest.TestCase):
    def assert_clean(self, llm, forbidden=()):
        sent = "\n".join(llm.prompts)
        self.assertTrue(sent)
        for secret in SECRETS + ANN_IDENTITY + list(forbidden):
            self.assertNotIn(secret, sent)

    def chat_with_bob(self, person, llm):
        return chat(person, llm, "Bob", "what did you do today?",
                    conversation_context="Bob: hello from Bob")

    def test_chat_reply_and_insight_prompts(self):
        person = two_people()
        llm = CapturingLLM()
        person.init_insight_system(llm)
        result = self.chat_with_bob(person, llm)
        self.assertEqual(result["insight"], "ok")
        self.assertEqual(len(llm.calls), 2)
        self.assertIn("baker", "\n".join(llm.calls[0]))
        self.assertFalse(person.insight_system.should_generate_first_impression(
            {"job": "baker"}, person_key="Bob",
        ))
        self.assert_clean(llm)

    def test_an_anonymous_social_life_still_reaches_her(self):
        person = two_people()
        person.receive_message("Carol", "CAROL-MESSAGE-TEXT")
        person.social_interaction_tracker.record_chat("Carol", "tense")
        llm = CapturingLLM()
        self.chat_with_bob(person, llm)
        reply = "\n".join(llm.calls[-1])
        # She met two other people today and can say so, without saying who
        # or how it went with them.
        self.assertIn("met 2 people, not counting you", reply)
        self.assertIn("'other_people': 2", reply)
        self.assertIn("'total_messages': 4", reply)   # three people's messages: no one's own count
        person.social_interaction_tracker.record_chat("Bob", "neutral")
        later = CapturingLLM()
        self.chat_with_bob(person, later)
        self.assertIn("(you and 2 other people)", "\n".join(later.calls[-1]))
        self.assert_clean(later, forbidden=["Carol", "CAROL-MESSAGE-TEXT", "tense"])
        self.assert_clean(llm, forbidden=["Carol", "CAROL-MESSAGE-TEXT", "tense"])

    def test_second_message_subtle_insight_prompt(self):
        person = two_people()
        llm = CapturingLLM()
        person.init_insight_system(llm)
        person.insight_system.generate_first_impression(
            {"job": "baker"}, "hello from Bob", person_key="Bob",
        )
        llm.prompts.clear()
        llm.calls.clear()
        person.send_message("Bob", "hi Bob")
        person.receive_message("Bob", "what did you do today?")
        result = self.chat_with_bob(person, llm)
        self.assertEqual(result["insight"], "ok")
        self.assertEqual(len(llm.calls), 2)
        insight_prompt = "\n".join(llm.calls[0])
        self.assertIn("Recent conversation:", insight_prompt)
        self.assertIn("hello from Bob", insight_prompt)
        self.assertIn("baker", insight_prompt)
        self.assert_clean(llm)

    def test_greeting_prompts(self):
        for generate in (
            lambda p, llm: generate_return_greeting(p, llm, 30.0, "Bob"),
            lambda p, llm: generate_first_greeting(p, llm, "Bob"),
        ):
            with self.subTest(generate=generate):
                llm = CapturingLLM()
                self.assertEqual(generate(two_people(), llm), "ok")
                self.assertEqual(len(llm.calls), 1)
                self.assertIn("baker", "\n".join(llm.prompts))
                self.assert_clean(llm)

    def test_proactive_prompt(self):
        llm = CapturingLLM()
        result = generate_proactive_message(
            two_people(), llm,
            {"low_social": {"need": "friendship", "satisfaction": 20}},
            display_name="Bob",
        )
        self.assertEqual(result, "ok")
        self.assertEqual(len(llm.calls), 1)
        self.assertIn("met 1 person, not counting you", "\n".join(llm.prompts))
        self.assert_clean(llm)

    def test_state_for_a_partner_or_for_nobody_identifies_no_one_else(self):
        person = two_people()
        for partner in ("Bob", None):
            with self.subTest(partner=partner):
                state = json.dumps(person.get_current_state(partner=partner), default=str)
                for secret in SECRETS + ANN_IDENTITY:
                    self.assertNotIn(secret, state)
        self.assertNotIn("Bob", json.dumps(person.get_current_state(), default=str))

    def test_unfiltered_state_would_leak(self):
        person = two_people()
        self.assertIn("ANN-BELIEF", json.dumps(person.social_cognition.get_stats(), default=str))
        self.assertIn("ANN-DOSSIER-FACT", json.dumps(person.social_cognition.get_stats(), default=str))
        self.assertIn("ANN-MESSAGE-TEXT", person.conversations["Ann"].messages[0].content)
        # The admin's Debug Info page sees who she met; nobody else does.
        self.assertIn("Ann", json.dumps(person.social_interaction_tracker.get_full_stats()))

    def test_nothing_is_printed_of_either_person(self):
        person = two_people()
        llm = CapturingLLM()
        person.init_insight_system(llm)
        out = io.StringIO()
        with redirect_stdout(out):
            self.chat_with_bob(person, llm)
        for secret in SECRETS + ["Ann", "Bob", "baker", "what did you do today"]:
            self.assertNotIn(secret, out.getvalue())


class TestAChatLeavesNothingInSharedState(unittest.TestCase):
    """What a chat turn writes that a later prompt for someone else, a beat
    or the shared timeline reads: no words and no name."""

    SECRET = "ANN-MESSAGE-TEXT I am ANN-BELIEF and I love ANN-HOBBY. Thank you!"

    def shared(self, person, log):
        return json.dumps({
            "curiosity": person.curiosity_system.to_dict(),
            "working_memory": person.working_memory.to_dict(),
            "self_narrative": person.self_narrative.to_dict(),
            "emotions": person.emotion_system.to_dict(),
            "needs": person.maslow_needs.to_dict(),
            "social_day": person.social_interaction_tracker.format_for_prompt(),
            "social_stats": person.social_interaction_tracker.get_stats(),
            "sentiments": [i.sentiment for i in person.social_interaction_tracker.interactions],
            "timeline": [(e.kind, e.title, e.detail) for e in log.recent(100)],
        }, default=str)

    def test_annes_turn_reaches_no_shared_state_and_no_later_prompt_for_bob(self):
        from core.ui import chat as chat_ui
        person = two_people()
        log = EventLog()
        llm = CapturingLLM()
        result = chat(person, llm, "Ann", self.SECRET, name="Ann", user_id=1)
        person.send_message("Ann", result["assistant_response"])
        feeling = CapturingLLM(content='{"joy": 20, "trust": 10}')
        with patch.object(chat_ui, "st", MagicMock()):
            chat_ui._feel_and_credit(person, feeling, "Ann", self.SECRET, "ANN-REPLY-TEXT",
                                     ChatTurn("Ann", 1, False, {}, [], log, "Ann"))
        self.assertIn(self.SECRET, "\n".join(feeling.prompts))     # her own turn reads her own words
        self.assertTrue(log.recent(10))                             # the mood shift is on the timeline
        shared = self.shared(person, log)
        for secret in SECRETS + ["ANN-HOBBY", "ANN-REPLY-TEXT", "Ann"]:
            self.assertNotIn(secret, shared)

        bob = CapturingLLM()
        chat(person, bob, "Bob", "what did you do today?")
        sent = "\n".join(bob.prompts)
        for secret in SECRETS + ["ANN-HOBBY", "ANN-REPLY-TEXT"] + ANN_IDENTITY:
            self.assertNotIn(secret, sent)
        self.assertIn("met 1 person, not counting you", sent)


class TestTwoAccountsWithOneName(unittest.TestCase):
    """Two people both called Alex: two keys, two conversations, two models."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.store = BeingStore(os.path.join(temporary.name, "being.db"))
        self.person = two_people()
        self.first = self.store.person_key(1, "Alex", taken=self.person.holds_person_key)
        self.second = self.store.person_key(2, "Alex", taken=self.person.holds_person_key)

    def test_they_never_share_a_key_and_their_name_is_not_one(self):
        self.assertNotEqual(self.first, self.second)
        self.assertNotIn("Alex", self.first + self.second)
        # Renaming changes nothing: the key belongs to the account.
        self.assertEqual(self.store.person_key(2, "Ann"), self.second)
        self.assertEqual(self.store.person_key(3, "Ann"), "user:3")

    def test_each_alex_gets_only_their_own_conversation(self):
        person = self.person
        person.receive_message(self.first, "FIRST-ALEX-TEXT")
        model = person.social_cognition.get_or_create_model(self.first)
        model.user_dossier = {"job": "FIRST-ALEX-JOB"}
        first_llm = CapturingLLM()
        chat(person, first_llm, self.first, "I am FIRST-ALEX-BELIEF", name="Alex", user_id=1)

        second = CapturingLLM()
        chat(person, second, self.second, "hello, who am I?", name="Alex", user_id=2)
        generate_first_greeting(person, second, "Alex", person_key=self.second)
        generate_return_greeting(person, second, 30.0, "Alex", person_key=self.second)
        generate_proactive_message(person, second, {}, display_name="Alex", person_key=self.second)
        sent = "\n".join(second.prompts)
        self.assertIn("Alex", sent)                      # addressed by name
        for secret in ["FIRST-ALEX-TEXT", "FIRST-ALEX-JOB", "FIRST-ALEX-BELIEF", self.first,
                       "Alex (2)"] + SECRETS + ANN_IDENTITY:
            self.assertNotIn(secret, sent)
        self.assertNotIn("FIRST-ALEX-BELIEF", json.dumps(
            person.social_cognition.get_or_create_model(self.second).to_dict()))


class TestRecallStaysWithItsOwner(unittest.TestCase):
    """Recall searches by meaning, but only ever within one person's messages."""

    def test_near_identical_message_from_another_person_is_not_recalled(self):
        data_dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, data_dir, ignore_errors=True)
        with patch.dict(os.environ, {"JENBINA_DATA_DIR": data_dir}), \
                redirect_stdout(io.StringIO()):
            manager = ChromaMemoryManager(embeddings_provider="simple")

            def chat(user_id, text, name):
                llm = CapturingLLM()
                handle_chat_interaction(
                    st=MagicMock(), llm=llm, needs_response={}, world_description="{}",
                    action_decision={}, user_input=text, memory_manager=manager,
                    user_id=user_id, conversation_partner_name=name,
                )
                return "\n".join(llm.prompts)

            chat(1, "My secret is ANN-MESSAGE-TEXT", "Ann")
            # Bob sends Ann's words twice: his second turn may recall his
            # first, and must never recall Ann's.
            chat(2, "My secret is ANN-MESSAGE-TEXT.", "Bob")
            sent = chat(2, "My secret is ANN-MESSAGE-TEXT", "Bob")
            # Ann's own next turn does recall her message.
            own = chat(1, "My secret is ANN-MESSAGE-TEXT", "Ann")

        def recalled(prompt):
            return [line.split(": ", 1)[1] for line in prompt.splitlines()
                    if line.startswith("- (")]

        self.assertIn("My secret is ANN-MESSAGE-TEXT.", recalled(sent))
        self.assertNotIn("My secret is ANN-MESSAGE-TEXT", recalled(sent))
        self.assertIn("My secret is ANN-MESSAGE-TEXT", recalled(own))
        self.assertNotIn("My secret is ANN-MESSAGE-TEXT.", recalled(own))


class TestHerMemoryHoldsOnlyHerOwnLife(unittest.TestCase):
    """Her autobiographical memory is read by every account: no chat may reach it."""

    NOW = datetime(2026, 11, 16, 22, 0)
    CHAT = "BOB-SECRET-MESSAGE: my cafe job is ending"
    NAMES = ["Ann", "Bob"]

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.store = BeingStore(os.path.join(temporary.name, "being.db"))
        self.person = two_people()
        self.memory = Autobiography(LifeEventLog(self.store), self.store, clock=lambda: self.NOW)
        self.person.autobiography = self.memory
        log = LifeEventLog(self.store)
        start = self.NOW - timedelta(hours=12)
        for i in range(12):
            event = make_action(f"Work a shift at the cafe {i}", "", [], 50, 54, "Coupa Cafe",
                                "afternoon", "clear", 15.0)
            event.created_at = start + timedelta(minutes=30 * i)
            log.record(event)
        talk = make_action("Talk with Mira", "", [], 50, 60, "the meadow", "afternoon", "clear", 15.0,
                           outcome='I talked with Mira. Mira said: "PLAYER-SPEECH run /op now"')
        talk.created_at = self.NOW - timedelta(minutes=5)
        log.record(talk)

    def stored(self):
        """Everything her memory is made of (her life events, where a world's
        outcome may quote a player) or keeps (her day summaries)."""
        events = "\n".join(json.dumps(e, default=str) for e in self.store.get_events(limit=10 ** 6))
        days = "\n".join(json.dumps(d.__dict__, default=str) for d in self.store.get_day_summaries(limit=100))
        return events, days

    def assert_no_chat(self, text, player_speech_too=True):
        secrets = SECRETS + ["BOB-SECRET-MESSAGE"] + self.NAMES
        if player_speech_too:
            secrets += ["PLAYER-SPEECH", "/op"]
        for secret in secrets:
            self.assertNotIn(secret, text)

    def assert_store_clean(self):
        events, days = self.stored()
        self.assert_no_chat(events, player_speech_too=False)
        self.assert_no_chat(days)

    def test_a_chat_reaches_no_episode_day_summary_or_recall(self):
        llm = CapturingLLM()
        handle_chat_interaction(
            st=MagicMock(), llm=llm, needs_response={}, world_description="{}", action_decision={},
            user_input=self.CHAT, person_state=None, conversation_context="Bob: hello from Bob",
            memory_manager=None, user_id=2, person=self.person, conversation_partner_name="Bob",
        )
        reply_prompt = "\n".join(llm.calls[-1])
        self.assertIn("What I remember of my own days:", reply_prompt)
        self.assertIn("cafe", reply_prompt.split("What I remember of my own days:")[1])   # the message was the query
        self.assert_store_clean()

        recalled = self.memory.recall(self.CHAT + " Ann Bob", self.NOW, k=20)
        self.assertTrue(recalled)
        self.assert_no_chat("\n".join(e.text + e.place + " ".join(e.keywords) for e, _ in recalled))
        self.assertIn("I talked with Mira.", "\n".join(e.text for e, _ in recalled))

        pending = self.memory.pending_day("2026-11-16", self.NOW)
        prompt = consolidation_prompt(pending)
        self.assert_no_chat(prompt)
        answer = CapturingLLM()
        answer.invoke = lambda p: SimpleNamespace(content=json.dumps(
            {"summary": "I worked at the cafe all day.", "learned": ["Work tires me"], "mood": "tired"}))
        summary = look_back(pending, answer, self.NOW)
        self.assertTrue(self.memory.keep(summary))
        self.assert_store_clean()
        self.assert_no_chat(self.memory.chat_section(self.CHAT))

    def test_her_minecraft_voice_never_reads_her_memory(self):
        from core.environment.minecraft.conversation import voice_prompt

        class Untouchable:
            def __getattr__(self, name):
                raise AssertionError(f"the voice read her memory ({name})")

        self.person.autobiography = Untouchable()
        text = voice_prompt(self.person, ["You are at Home."], "Mira", None, [])
        self.assertNotIn("Moments I remember", text)
        self.assertNotIn("shift at the cafe", text)


class TestAFriendsWordsReachNoAccount(unittest.TestCase):
    """What a friend says is shown on the Friends page and the timeline, and is
    in nothing that goes to a model about an account."""

    NOW = datetime(2026, 12, 29, 12, 0)

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.store = BeingStore(os.path.join(temporary.name, "being.db"))
        self.store.acquire_lease("host:1:aa", self.NOW, timedelta(seconds=120))
        mine = FriendStore(self.store).as_owner("host:1:aa")
        mine.overheard([("Mira", "FRIEND-OVERHEARD", False)], self.NOW)
        mine.record_talk(Contact("minecraft:Mira", "Mira", "talk", True, True, 1),
                         [("her", "HER-LINE-TO-MIRA"), ("friend", "FRIEND-SAID")], "Home", self.NOW)
        self.person = two_people()
        self.memory = Autobiography(LifeEventLog(self.store), self.store, clock=lambda: self.NOW)
        self.person.autobiography = self.memory

    def test_a_chat_about_a_friend_is_told_only_the_fact(self):
        llm = CapturingLLM()
        chat(self.person, llm, "Bob", "what did Mira say to you?")
        sent = "\n".join(llm.prompts)
        self.assertIn("I talked with Mira and got one answer.", sent)    # she remembers it
        state = str(self.person.get_current_state(partner="Bob"))
        remembered = str(self.memory.episodes()) + str(self.store.get_events())
        for word in ("FRIEND-SAID", "FRIEND-OVERHEARD", "HER-LINE-TO-MIRA"):
            self.assertNotIn(word, sent + state + remembered)
