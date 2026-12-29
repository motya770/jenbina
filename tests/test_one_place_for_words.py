#!/usr/bin/env python3
"""The whole path of a friend's words: one real host, a fake bridge and a
scripted model, through a talk, an overheard line, a restart and a chat. What a
friend says is in the friend tables and in her voice for that friend, and
nowhere else; and her voice reads nothing private."""

import io
import json
import logging
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from unittest.mock import MagicMock, patch

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(os.path.dirname(__file__))

import core.simulation_runner as runner
from core.auth.user_db import UserDatabase
from core.cognition.meta_cognition import MetaCognitiveSystem
from core.environment.minecraft import MinecraftWorld
from core.evaluation.scripted_llm import ScriptedLLM, ScriptedReply, prompt_text
from core.goals.goal_system import Goal
from core.heartbeat.host import JenbinaHost
from core.heartbeat.store import BeingStore
from core.ui import chat
from test_minecraft_inhabitants import TalkBridge, with_players

NOW = datetime(2026, 12, 29, 12, 0)
ANN = {"id": 1, "display_name": "Ann"}
TALK, HEARD = "MARKED-TALK", "MARKED-HEARD"
MIRA = "minecraft:Mira"


class Recording(ScriptedLLM):
    """The scripted model, also answering her Minecraft voice and a chat, and
    always choosing to talk with ``partner``. Every prompt is kept."""

    def __init__(self):
        super().__init__(seed=0, structure_error_rate=0.0, prediction_garble_rate=0.0)
        self.partner = "Mira"
        self.wording = "Talk with {partner}"
        self.thought = None                         # what every inner thought says, if set
        self.voice: list[tuple[str, str]] = []      # (whom she spoke to, prompt)
        self.chats: list[str] = []
        self.others: list[str] = []
        self.lines: list[tuple[str, bool]] = []

    def invoke(self, value, *args, **kwargs):
        text = prompt_text(value)
        if "who lives in a Minecraft world" in text[:200]:
            partner = re.search(r"(\w+) lives in this world too", text).group(1)
            self.voice.append((partner, text))
            line, end = self.lines.pop(0) if self.lines else ("Good day.", True)
            return ScriptedReply(json.dumps({"say": line, "end": end}))
        if "Respond to the following user message:" in text:
            self.chats.append(text)
            return ScriptedReply("Hello Ann.")
        self.others.append(text)
        return super().invoke(value, *args, **kwargs)

    def _answer_monologue(self, text, rng):
        answer = super()._answer_monologue(text, rng)
        if self.thought is not None:
            answer["thought"] = self.thought
        return answer

    def _answer_decide(self, text, rng):
        return {"chosen_action": self.wording.format(partner=self.partner),
                "reasoning": "I would like company.", "confidence": 0.8}


class Logged(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.DEBUG)
        self.lines: list[str] = []

    def emit(self, record):
        self.lines.append(self.format(record))


class HostCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = os.path.join(temporary.name, "users.db")
        self.user_db = UserDatabase(path)
        self.user_db.create_or_update_user(
            firebase_uid="user-1", email="user-1@example.test", display_name="Ann")
        self.store = BeingStore(path)
        self.llm = Recording()
        self.bridge = TalkBridge(with_players([("Mira", 6), ("Tobin", 8)]))
        for patcher in (patch.object(runner, "get_llm", return_value=self.llm),
                        patch.object(chat, "st"), patch.object(chat, "update_system_stage")):
            patcher.start()
            self.addCleanup(patcher.stop)
        chat.st.session_state.get.side_effect = {"current_user": ANN, "user_db": self.user_db}.get
        self.printed = io.StringIO()
        self.logged = Logged()
        root = logging.getLogger()
        level = root.level
        root.addHandler(self.logged)
        root.setLevel(logging.DEBUG)
        self.addCleanup(root.setLevel, level)
        self.addCleanup(root.removeHandler, self.logged)

    def start(self, owner) -> JenbinaHost:
        host = JenbinaHost(
            self.store, self.user_db, self.llm, self.llm, self.llm, clock=lambda: NOW, owner=owner,
            meta_cognitive_system=MetaCognitiveSystem(self.llm),
            world_provider=MinecraftWorld(self.bridge, clock=lambda: NOW))
        self.addCleanup(host.stop)
        self.assertTrue(host.start(threads=False))
        return host

    def beat(self, host):
        with redirect_stdout(self.printed), redirect_stderr(self.printed):
            self.assertEqual(host.step_once(), "done")
        self.assertEqual(self.llm.unknown, [])


class TestAFriendsWordsStayInOnePlace(HostCase):
    def test_from_a_talk_and_from_what_was_overheard(self):
        self.bridge.replies = [[TALK], ["Bye now."], ["Good day to you."]]
        self.llm.lines = [("Hello Mira.", False), ("See you.", True), ("Hello Tobin.", True)]
        self.bridge.observation = {**self.bridge.observation,
                                   "heard": [{"from": "Mira", "text": HEARD, "whisper": False}]}
        first = self.start("host:1:aa")
        self.beat(first)
        first.stop()

        self.bridge.observation = {k: v for k, v in self.bridge.observation.items() if k != "heard"}
        self.llm.partner = "Tobin"
        second = self.start("host:2:bb")
        self.beat(second)
        memory_manager = MagicMock()
        memory_manager.retrieve_relevant_context.return_value = []
        with redirect_stdout(self.printed), redirect_stderr(self.printed), \
                second.chat_turn(ANN) as turn:
            chat.handle_user_input(second.person, self.llm, memory_manager, False,
                                   "Did you see Mira today?", turn)

        # The talk happened: absence proves nothing otherwise.
        to_mira = "\n".join(prompt for partner, prompt in self.llm.voice if partner == "Mira")
        to_tobin = "\n".join(prompt for partner, prompt in self.llm.voice if partner == "Tobin")
        self.assertIn(TALK, to_mira)
        self.assertIn(HEARD, to_mira)
        self.assertTrue(to_tobin)
        self.assertEqual(len(self.llm.chats), 1)
        kept = [m.text for m in second.friends.messages(MIRA)]
        self.assertIn(TALK, kept)
        self.assertIn(HEARD, kept)
        events = self.store.get_events()
        self.assertEqual([e["kind"] for e in events].count("contact"), 2)
        self.assertTrue(memory_manager.store_conversation.called)
        self.assertTrue(second.autobiography.episodes())

        second.save()
        elsewhere = {
            "a prompt other than her voice for Mira": "\n".join(self.llm.others + self.llm.chats),
            "her voice for Tobin": to_tobin,
            "what the chat memory was given": str(memory_manager.mock_calls),
            "the chat tables": str(self.user_db.get_messages(ANN["id"])),
            "the person": second.person.serialize(),
            "the situation": json.dumps(second.situation.to_dict()),
            "the saved state": json.dumps(self.store.load_state()),
            "the events": str(events + self.store.get_events()),
            "her episodes": str(second.autobiography.episodes()),
            "what was printed": self.printed.getvalue(),
            "what was logged": "\n".join(self.logged.lines),
        }
        for where, text in elsewhere.items():
            if where != "what was logged":
                self.assertTrue(text.strip("[]{}"), f"nothing to look through: {where}")
        for where, text in elsewhere.items():
            for marker in (TALK, HEARD):
                self.assertNotIn(marker, text, f"{marker} in {where}")


class TestHerVoiceReadsNothingPrivate(HostCase):
    def test_no_secret_reaches_the_voice_prompt(self):
        host = self.start("host:1:aa")
        person = host.person
        person.receive_message("user:1", "SECRET-CHAT")
        person.working_memory.add_note("SECRET-NOTE", cycles=5)
        model = person.social_cognition.get_or_create_model("user:1")
        model.beliefs.append("SECRET-BELIEF")
        model.user_dossier = {"job": "SECRET-DOSSIER"}
        model.interests["SECRET-INTEREST"] = 1.0
        person.goal_system.goals.append(Goal("SECRET-GOAL", "short_term", ["friendship"], []))
        self.llm.thought = "SECRET-THOUGHT"
        self.llm.wording = "Talk with {partner} about SECRET-ACTION"
        self.llm.lines = [("Hello.", False), ("Bye.", True)]
        self.bridge.replies = [["Hi."], ["Bye."]]
        self.beat(host)
        self.beat(host)         # now with the first beat's action behind her

        prompts = "\n".join(prompt for _, prompt in self.llm.voice)
        self.assertGreaterEqual(len(self.llm.voice), 2)
        # They are there to be read, and her voice reads none of them.
        self.assertIn("SECRET-ACTION", json.dumps(host.situation.to_dict()))
        self.assertEqual(person.inner_monologue.current_thought.content, "SECRET-THOUGHT")
        self.assertNotIn("SECRET", prompts)


if __name__ == "__main__":
    unittest.main()
