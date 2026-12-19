"""Private conversation content must stay out of another person's prompts."""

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
from core.heartbeat.store import BeingStore
from core.memory.autobiography import Autobiography, consolidation_prompt, look_back
from core.person.person import Person
from core.timeline import LifeEventLog, make_action


SECRETS = ["ANN-MESSAGE-TEXT", "ANN-BELIEF", "ANN-DOSSIER-FACT"]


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
    def __init__(self):
        self.prompts = []
        self.calls = []

    def invoke(self, messages):
        contents = [message.content for message in messages]
        self.calls.append(contents)
        self.prompts.extend(contents)
        return SimpleNamespace(content="ok")


class TestNothingCrossesBetweenPeople(unittest.TestCase):
    def assert_clean(self, llm):
        sent = "\n".join(llm.prompts)
        self.assertTrue(sent)
        for secret in SECRETS:
            self.assertNotIn(secret, sent)

    def chat_with_bob(self, person, llm):
        return handle_chat_interaction(
            st=MagicMock(), llm=llm, needs_response={}, world_description="{}",
            action_decision={}, user_input="what did you do today?",
            person_state=person.get_current_state(partner="Bob"),
            conversation_context="Bob: hello from Bob", memory_manager=None,
            user_id=2, person=person, conversation_partner_name="Bob",
        )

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
        self.assertIn("Ann", "\n".join(llm.prompts))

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
        self.assertIn("Ann", "\n".join(llm.prompts))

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
        self.assert_clean(llm)
        self.assertIn("Ann", "\n".join(llm.prompts))

    def test_unfiltered_state_would_leak(self):
        person = two_people()
        self.assertIn("ANN-BELIEF", json.dumps(person.social_cognition.get_stats(), default=str))
        self.assertIn("ANN-DOSSIER-FACT", json.dumps(person.social_cognition.get_stats(), default=str))
        self.assertIn("ANN-MESSAGE-TEXT", person.conversations["Ann"].messages[0].content)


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
        text = voice_prompt(self.person, ["You are at Home."], "Mira", [], [])
        self.assertNotIn("Moments I remember", text)
        self.assertNotIn("shift at the cafe", text)
