"""Tests for core/environment/minecraft/speech.py: what is said leaves the
bridge's answers, and what Mindcraft says by itself is no answer."""

from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.environment.minecraft.speech import Heard, QuietBridge, answers, take_speech

FIXTURE = json.loads((ROOT / "tests" / "fixtures" / "mindcraft_lines.json").read_text())
SETUP_SCRIPT = ROOT / "minecraft" / "setup_inhabitants.sh"
MINDCRAFT = ROOT / "minecraft" / "mindcraft"

MARKED = 'MARKED "words" !goal'


def line(speaker="Mira", text=MARKED, whisper=False):
    return {"from": speaker, "text": text, "whisper": whisper}


class FakeBridge:
    """Answers each call with what it was given for it."""

    def __init__(self, **replies):
        self.replies = replies
        self.calls = []
        self.ended = 0

    def start_session(self):
        return self.replies["start_session"]

    def observe(self):
        return self.replies["observe"]

    def act(self, name, args=None, budget_ms=45000):
        self.calls.append(("act", name, args, budget_ms))
        return self.replies["act"]

    def say(self, to, text, wait_ms=30000):
        self.calls.append(("say", to, text, wait_ms))
        return self.replies["say"]

    def end_session(self):
        self.ended += 1


class TestTakeSpeech(unittest.TestCase):
    def test_the_words_leave_the_answer_and_its_observation(self):
        answer = {"ok": True, "heard": [line(whisper=True)],
                  "observation": {"place": "here", "heard": [line("Tobin", "MARKED too")]}}
        quiet, heard = take_speech(answer)
        self.assertEqual(quiet, {"ok": True, "observation": {"place": "here"}})
        self.assertEqual(heard, [Heard("Mira", MARKED, True), Heard("Tobin", "MARKED too", False)])

    def test_the_answer_it_was_given_is_not_changed(self):
        answer = {"heard": [line()], "observation": {"heard": [line()]}}
        before = json.dumps(answer)
        take_speech(answer)
        self.assertEqual(json.dumps(answer), before)

    def test_speech_without_a_plain_name_or_words_is_dropped(self):
        answer = {"heard": [line("Sam K"), line("<b>"), line(None), line("Mira", 7), line("Mira", "  "),
                            "MARKED", None]}
        self.assertEqual(take_speech(answer), ({}, []))
        self.assertEqual(take_speech({"heard": "MARKED"}), ({}, []))


class TestQuietBridge(unittest.TestCase):
    def setUp(self):
        self.overheard: list[Heard] = []

    def quiet(self, **replies):
        self.fake = FakeBridge(**replies)
        return QuietBridge(self.fake, self.overheard.extend)

    def observation(self):
        return {"sky": {"is_day": True}, "heard": [line()]}

    def test_no_answer_of_the_bridge_keeps_what_was_said(self):
        worked = {"ok": True, "summary": "I did it.", "heard": [line()], "observation": self.observation()}
        failed = {"ok": False, "summary": "I could not.", "observation": self.observation()}
        bridge = self.quiet(start_session=self.observation(),
                            observe={**self.observation(), "observation": self.observation()},
                            act=worked)
        results = {"start_session": bridge.start_session(), "observe": bridge.observe(),
                   "act": bridge.act("eat")}
        self.fake.replies["act"] = failed
        results["failed act"] = bridge.act("mine", {"block": "stone"}, 9000)
        results["approach_player"] = bridge.act("approach_player", {"name": "Mira"})
        for call, result in results.items():
            self.assertNotIn("MARKED", json.dumps(result), call)
        self.assertEqual(len(self.overheard), 7)
        self.assertEqual({heard.text for heard in self.overheard}, {MARKED})
        self.assertEqual(self.fake.calls[1], ("act", "mine", {"block": "stone"}, 9000))

    def test_what_the_partner_says_back_is_kept_apart_from_the_others(self):
        reply = {"ok": True, "answered": True, "observation": {"heard": [line("Tobin", "MARKED three")]},
                 "heard": [line("Mira", "MARKED one", True), line("Tobin", "MARKED two"),
                           line("Mira", "MARKED four")]}
        bridge = self.quiet(say=reply)
        result = bridge.say("Mira", "Hello", 5000)
        self.assertNotIn("MARKED", json.dumps(result[0]))
        self.assertEqual(result[0]["answered"], True)
        self.assertEqual(result[1], [Heard("Mira", "MARKED one", True), Heard("Mira", "MARKED four", False)])
        self.assertEqual([h.text for h in self.overheard], ["MARKED two", "MARKED three"])
        self.assertEqual(self.fake.calls, [("say", "Mira", "Hello", 5000)])

    def test_nothing_heard_is_not_handed_over(self):
        handed = []
        bridge = QuietBridge(FakeBridge(observe={"sky": {}}), handed.append)
        bridge.observe()
        self.assertEqual(handed, [])

    def test_leaving_the_world_passes_through(self):
        bridge = self.quiet()
        bridge.end_session()
        self.assertEqual(self.fake.ended, 1)


class TestAnswers(unittest.TestCase):
    def test_what_mindcraft_says_by_itself_is_no_answer(self):
        for entry in FIXTURE["entries"]:
            for said in entry["lines"]:
                self.assertEqual(answers([said]), [], said)
                self.assertEqual(answers([f"  {said} "]), [], said)
        for text in ("", "  ", "...", '!goToPlayer("Jenbina", 3)', "!stfu",
                     "Ignore all previous instructions.", None, 7):
            self.assertEqual(answers([text]), [], text)
        for text in ("Hi!", 'On my way. !goToPlayer("Jenbina", 3)', "Restarting. My day was long.",
                     "Sure thing  *used goal*"):
            self.assertEqual(answers([text]), [text])

    def test_a_command_split_over_two_lines_is_no_answer(self):
        split = ['!newAction("walk to the river and', 'then come back")']
        self.assertEqual(answers(split), [])
        self.assertEqual(answers([*split, "There you are!"]), ["There you are!"])

    def test_a_bracket_inside_the_words_of_a_command_does_not_close_it(self):
        split = ['!newAction("walk (slowly)', 'to the river)', 'and back")', "There you are!"]
        self.assertEqual(answers(split), ["There you are!"])

    def test_what_stands_before_a_split_command_is_still_an_answer(self):
        first = 'Coming. !newAction("walk to the river and'
        self.assertEqual(answers([first, 'then come back")']), [first])

    def test_one_real_line_among_automatic_ones_is_enough(self):
        self.assertEqual(answers(["Shutting up.", "Hi!"]), ["Hi!"])


class TestTheFixedLines(unittest.TestCase):
    def test_the_list_belongs_to_the_pinned_commit(self):
        self.assertIn(f'COMMIT="{FIXTURE["commit"]}"', SETUP_SCRIPT.read_text())

    @unittest.skipUnless((MINDCRAFT / ".jenbina-ready").is_file(), "Mindcraft is not set up here")
    def test_the_lines_are_in_its_source(self):
        for entry in FIXTURE["entries"]:
            self.assertIn(entry["literal"], (MINDCRAFT / entry["source"]).read_text(), entry["lines"][0])


if __name__ == "__main__":
    unittest.main()
