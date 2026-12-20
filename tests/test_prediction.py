#!/usr/bin/env python3
"""Tests for her predictions: what she expects an action to do, how the
outcome compares (surprise), and what surprise changes (core/learning/prediction.py)."""

import json
import os
import sys
import unittest
from datetime import datetime
from unittest.mock import MagicMock, patch

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(os.path.dirname(__file__))

from core.cognition.curiosity_system import CuriositySystem
from core.learning.learning_system import Experience, LearningSystem, Lesson
from core.learning.prediction import (
    CALIBRATION_WINDOW, IMPROVED_EPSILON, MAX_PREDICTED_NEEDS, NO_CALIBRATION, NOTABLE_SURPRISE, STRONG_SURPRISE, Calibration,
    Outcome, Prediction, compare, full_needs, improved_needs, parse_prediction,
)
from core.memory.autobiography import episode_from_event
from core.needs.maslow_needs import MaslowNeedsSystem
from core.timeline import KINDS, SURPRISE, EventLog, make_surprise, record_surprise
from core.timeline.events import TimelineEvent

NEEDS = tuple(MaslowNeedsSystem().needs)


def experience_kwargs(action="eat soup", before=50.0, after=60.0, **extra):
    kwargs = dict(
        action_taken=action, action_reasoning="hungry",
        needs_before={"hunger": 30.0}, needs_after={"hunger": 80.0},
        emotions_before={"joy": 10.0}, emotions_after={"joy": 20.0},
        world_context={"location": "home"},
        overall_satisfaction_before=before, overall_satisfaction_after=after,
    )
    kwargs.update(extra)
    return kwargs


def checked(improves=("hunger",), chance=0.9, performed=True, credited=True, improved=("hunger",), full=()):
    prediction = Prediction(tuple(improves), chance)
    outcome = Outcome(performed, credited, tuple(improved))
    return prediction, outcome, compare(prediction, outcome, full)


class TestParsePrediction(unittest.TestCase):
    def test_a_valid_prediction(self):
        p = parse_prediction({"improves": ["hunger", "Social Connection", "hunger"], "chance": 0.8}, NEEDS)
        self.assertEqual(p, Prediction(("hunger", "social_connection"), 0.8))
        self.assertEqual(p.to_dict(), {"improves": ["hunger", "social_connection"], "chance": 0.8})

    def test_unknown_needs_are_dropped(self):
        p = parse_prediction({"improves": ["hunger", "happiness"], "chance": 0.5}, NEEDS)
        self.assertEqual(p.improves, ("hunger",))

    def test_a_long_list_is_cut_to_the_first_three_in_her_order(self):
        self.assertEqual(MAX_PREDICTED_NEEDS, 3)
        p = parse_prediction({"improves": ["thirst", "hunger", "achievement", "belonging",
                                           "social_connection", "confidence"], "chance": 0.7}, NEEDS)
        self.assertEqual(p, Prediction(("thirst", "hunger", "achievement"), 0.7))

    def test_duplicates_and_unknown_names_do_not_count_toward_the_cap(self):
        p = parse_prediction({"improves": ["hunger", "happiness", "Hunger", "energy", "thirst",
                                           "hunger", "sleep", "safety"], "chance": 0.6}, NEEDS)
        self.assertEqual(p.improves, ("hunger", "thirst", "sleep"))

    def test_exactly_three_are_kept_unchanged(self):
        p = parse_prediction({"improves": ["sleep", "hunger", "thirst"], "chance": 0.9}, NEEDS)
        self.assertEqual(p.improves, ("sleep", "hunger", "thirst"))

    def test_a_cut_list_is_scored_only_on_what_was_kept(self):
        p = parse_prediction({"improves": ["hunger", "thirst", "health", "belonging",
                                           "social_connection", "confidence"], "chance": 0.8}, NEEDS)
        result = compare(p, Outcome(True, True, ("hunger", "thirst")))
        self.assertEqual(result.missed, ("health",))
        self.assertTrue(result.held)

    def test_an_empty_list_is_an_answer_but_only_unknown_names_is_not(self):
        self.assertEqual(parse_prediction({"improves": [], "chance": 0.3}, NEEDS), Prediction((), 0.3))
        self.assertIsNone(parse_prediction({"improves": ["happiness", 3], "chance": 0.3}, NEEDS))

    def test_absent_or_invalid_is_no_prediction(self):
        for value in (None, "it will help", ["hunger"], {"improves": ["hunger"]},
                      {"chance": 0.5}, {"improves": "hunger", "chance": 0.5},
                      {"improves": ["hunger"], "chance": True}, {"improves": ["hunger"], "chance": 80},
                      {"improves": ["hunger"], "chance": -0.1}, {"improves": ["hunger"], "chance": "likely"},
                      {"improves": ["hunger"], "chance": float("nan")}):
            with self.subTest(value=value):
                self.assertIsNone(parse_prediction(value, NEEDS))
        self.assertEqual(parse_prediction({"improves": ["hunger"], "chance": "0.7"}, NEEDS).chance, 0.7)


class TestOutcomeAndSurprise(unittest.TestCase):
    def test_improved_needs_use_the_epsilon(self):
        before = {"hunger": 40.0, "sleep": 50.0, "love": 60.0, "odd": "x"}
        after = {"hunger": 40.0 + IMPROVED_EPSILON, "sleep": 50.9, "love": 55.0, "odd": 3}
        self.assertEqual(improved_needs(before, after), ["hunger"])

    def test_full_needs_respect_each_ceiling(self):
        self.assertEqual(full_needs({"hunger": 99.5, "purpose": 99.5, "love": 60.0},
                                    {"hunger": 100.0, "purpose": 200.0}), ["hunger"])

    def test_full_needs_agree_with_improved_needs_at_the_boundary(self):
        # Exactly one point of room: a one-point gain counts as improved, so
        # the need is not full and a missed prediction about it is scored.
        at_boundary = 100.0 - IMPROVED_EPSILON
        self.assertEqual(improved_needs({"hunger": at_boundary}, {"hunger": 100.0}), ["hunger"])
        self.assertEqual(full_needs({"hunger": at_boundary}, {"hunger": 100.0}), [])
        # Less than one point of room: no gain of a point is possible.
        self.assertEqual(full_needs({"hunger": at_boundary + 0.01}, {"hunger": 100.0}), ["hunger"])
        self.assertEqual(full_needs({"hunger": 100.0}, {"hunger": 100.0}), ["hunger"])

    def test_a_missed_prediction_with_one_point_of_room_does_not_hold(self):
        prediction = Prediction(("hunger",), 0.9)
        seen = Outcome(performed=True, credited=True, improved=())
        c = compare(prediction, seen, full_needs({"hunger": 99.0}, {"hunger": 100.0}))
        self.assertFalse(c.held)
        self.assertEqual(c.missed, ("hunger",))

    def test_a_confident_prediction_that_came_true_is_no_surprise(self):
        _, _, c = checked(chance=1.0)
        self.assertTrue(c.held)
        self.assertEqual(c.surprise, 0.0)

    def test_a_confident_failure_is_the_largest_surprise(self):
        _, _, done_nothing = checked(chance=0.95, performed=False, credited=False, improved=())
        self.assertFalse(done_nothing.held)
        self.assertEqual(done_nothing.surprise, 0.95)
        _, _, uncredited = checked(chance=0.9, credited=False, improved=())
        self.assertFalse(uncredited.held)
        self.assertEqual(uncredited.missed, ("hunger",))
        self.assertEqual(uncredited.surprise, 0.9)
        _, _, expected_failure = checked(chance=0.2, credited=False, improved=())
        self.assertEqual(expected_failure.surprise, 0.2)
        self.assertGreater(done_nothing.surprise, expected_failure.surprise)

    def test_half_right_holds_and_mostly_wrong_does_not(self):
        _, _, half = checked(improves=("hunger", "health"), chance=0.9, improved=("hunger",))
        self.assertTrue(half.held)
        self.assertEqual(half.surprise, 0.5)
        _, _, third = checked(improves=("hunger", "health", "love"), chance=0.6, improved=("hunger",))
        self.assertFalse(third.held)
        self.assertEqual(third.surprise, 0.6)

    def test_unexpected_gains_and_doubt_surprise_a_success_a_little(self):
        _, _, extra = checked(improves=("hunger",), chance=1.0, improved=("hunger", "health", "security", "stability"))
        self.assertTrue(extra.held)
        self.assertEqual(extra.unexpected, ("health", "security", "stability"))
        self.assertAlmostEqual(extra.surprise, 0.3 * 3 / 4)
        _, _, doubtful = checked(chance=0.2)
        self.assertEqual(doubtful.surprise, 0.4)
        self.assertLessEqual(doubtful.surprise, 0.5)

    def test_a_need_that_could_not_rise_is_not_held_against_her(self):
        _, _, c = checked(improves=("hunger", "health"), chance=0.9, improved=("health",), full=("hunger",))
        self.assertTrue(c.held)
        self.assertEqual(c.scored, ("health",))
        _, _, all_full = checked(improves=("hunger",), chance=0.9, improved=(), full=("hunger",))
        self.assertTrue(all_full.held)

    def test_expecting_nothing(self):
        _, _, c = checked(improves=(), chance=0.9, credited=False, improved=())
        self.assertTrue(c.held)
        self.assertAlmostEqual(c.surprise, 0.05)

    def test_surprise_is_always_within_bounds(self):
        for chance in (0.0, 0.3, 1.0):
            for performed in (True, False):
                for improved in ((), ("hunger",), ("love", "sleep")):
                    _, _, c = checked(("hunger", "health"), chance, performed, True, improved)
                    self.assertTrue(0.0 <= c.surprise <= 1.0)


class TestCalibration(unittest.TestCase):
    def test_stats_line_and_window(self):
        record = Calibration()
        self.assertEqual(record.format_for_prompt(), NO_CALIBRATION)
        self.assertIsNone(record.stats()["gap"])
        for chance, held in ((0.9, True), (0.9, False), (0.8, True), (0.4, False)):
            record.add(chance, held)
        stats = record.stats()
        self.assertEqual((stats["checked"], stats["hit_rate"], stats["mean_chance"]), (4, 0.5, 0.75))
        self.assertEqual(stats["gap"], 0.25)
        self.assertEqual((stats["sure"], stats["sure_hits"]), (3, 2))
        line = record.format_for_prompt()
        self.assertEqual(line, "of my last 4 predictions 50% came true, while I gave them 75% on average; "
                               "when I was 70%+ sure, 2 of 3 came true.")
        self.assertNotIn("\n", line)
        for _ in range(CALIBRATION_WINDOW + 5):
            record.add(0.5, True)
        self.assertEqual(record.stats()["checked"], CALIBRATION_WINDOW)

    def test_roundtrip_and_garbage(self):
        record = Calibration()
        record.add(0.7, True)
        self.assertEqual(Calibration.from_dict(json.loads(json.dumps(record.to_dict()))).checks, [[0.7, True]])
        self.assertEqual(Calibration.from_dict(None).checks, [])
        self.assertEqual(Calibration.from_dict({"checks": [[2, True], "x", [0.5, 0]]}).checks, [[0.5, False]])


class TestLearningFromSurprise(unittest.TestCase):
    def setUp(self):
        self.llm = MagicMock()
        self.llm.invoke.return_value = MagicMock(content="[]")
        self.system = LearningSystem(self.llm)

    def record(self, *check, **extra):
        prediction, outcome, comparison = check or checked()
        return self.system.record_experience(**experience_kwargs(**extra), prediction=prediction,
                                             outcome=outcome, comparison=comparison)

    def test_the_experience_keeps_prediction_outcome_and_surprise(self):
        exp = self.record(*checked(chance=0.8, credited=False, improved=()))
        self.assertEqual(exp.prediction, {"improves": ["hunger"], "chance": 0.8})
        self.assertEqual(exp.outcome, {"performed": True, "credited": False, "improved": []})
        self.assertEqual((exp.surprise, exp.prediction_held), (0.8, False))
        restored = Experience.from_dict(json.loads(json.dumps(exp.to_dict())))
        self.assertEqual(restored.to_dict(), exp.to_dict())
        self.assertEqual(self.system.calibration.checks, [[0.8, False]])

    def test_without_a_comparison_nothing_is_recorded_as_predicted(self):
        exp = self.system.record_experience(**experience_kwargs(), prediction=Prediction(("hunger",), 0.5))
        self.assertIsNone(exp.prediction)
        self.assertIsNone(exp.surprise)
        self.assertEqual(self.system.calibration.checks, [])
        self.assertEqual(exp.expectation_line(), "")

    def test_old_saved_state_loads(self):
        old_experience = {k: v for k, v in Experience(**{
            k: v for k, v in experience_kwargs().items()
            if k not in ("needs_before", "needs_after", "emotions_before", "emotions_after")},
            needs_before={}, needs_after={}, needs_delta={}, emotions_before={}, emotions_after={},
            emotions_delta={}).to_dict().items()
            if k not in ("prediction", "outcome", "surprise", "prediction_held")}
        restored = LearningSystem.from_dict(
            {"experiences": [old_experience], "lessons": [], "experience_count_since_extraction": 1}, self.llm)
        self.assertIsNone(restored.experiences[0].surprise)
        self.assertIsNone(restored.experiences[0].prediction_held)
        self.assertEqual(restored.calibration.checks, [])
        self.assertEqual(restored._experiences_since_early_extraction, LearningSystem.SURPRISE_EXTRACTION_COOLDOWN)
        self.assertEqual(restored.format_calibration_for_prompt(), NO_CALIBRATION)

    def test_calibration_and_cooldown_are_saved(self):
        self.record()
        self.system._experiences_since_early_extraction = 2
        restored = LearningSystem.from_dict(json.loads(json.dumps(self.system.to_dict())), self.llm)
        self.assertEqual(restored.calibration.checks, [[0.9, True]])
        self.assertEqual(restored._experiences_since_early_extraction, 2)

    def test_named_lessons_follow_the_prediction_not_the_mood(self):
        lesson = Lesson("Eating helps", "action_outcome", "hungry", "eat", confidence=0.5)
        self.system.lessons.append(lesson)
        # The prediction failed although she felt better: the lesson is weakened.
        self.record(*checked(chance=0.9, credited=False, improved=()), before=40.0, after=60.0,
                    lesson_ids=[lesson.id])
        self.assertEqual((lesson.times_confirmed, lesson.times_contradicted), (0, 1))
        # The prediction held although she felt worse: the lesson is confirmed.
        self.record(*checked(), before=60.0, after=40.0, lesson_ids=[lesson.id])
        self.assertEqual((lesson.times_confirmed, lesson.times_contradicted), (1, 1))
        self.assertEqual(dict(self.system.lesson_updates),
                         {"prediction_contradicted": 1, "prediction_reinforced": 1})

    def test_without_a_prediction_satisfaction_still_decides(self):
        lesson = Lesson("Eating helps", "action_outcome", "hungry", "eat", confidence=0.5)
        self.system.lessons.append(lesson)
        self.system.record_experience(**experience_kwargs(before=60.0, after=40.0, lesson_ids=[lesson.id]))
        self.assertEqual(lesson.times_contradicted, 1)
        self.assertEqual(dict(self.system.lesson_updates), {"satisfaction_contradicted": 1})

    def test_extraction_sees_expected_against_got_for_surprising_experiences_only(self):
        self.record(action="calm walk")
        self.record(*checked(chance=0.9, performed=False, credited=False, improved=()), action="eat soup")
        prompts = [call.args[0][0].content for call in self.llm.invoke.call_args_list]
        self.assertEqual(len(prompts), 1)          # the surprise brought the extraction forward
        prompt = prompts[0]
        soup = next(line for line in prompt.splitlines() if "Action: eat soup" in line)
        self.assertIn("Expected to improve: hunger (90% sure) | Got: it was not done | Surprise: 0.90", soup)
        walk = next(line for line in prompt.splitlines() if "Action: calm walk" in line)
        self.assertNotIn("Expected", walk)

    def test_a_strong_surprise_brings_extraction_forward_within_a_bound(self):
        strong = checked(chance=0.95, performed=False, credited=False, improved=())
        self.assertGreaterEqual(strong[2].surprise, STRONG_SURPRISE)
        experiences = 60
        for i in range(experiences):
            self.record(*strong, action=f"a{i}")
        calls = self.llm.invoke.call_count
        regular = experiences // LearningSystem.LESSON_EXTRACTION_INTERVAL
        bound = experiences // LearningSystem.SURPRISE_EXTRACTION_COOLDOWN + 1
        self.assertGreater(self.system.early_extractions, 0)
        self.assertLessEqual(self.system.early_extractions, bound)
        self.assertLessEqual(calls, regular + bound)

    def test_a_mild_surprise_waits_for_the_interval(self):
        self.record(*checked(improves=("hunger", "health"), chance=0.9, improved=("hunger",)))
        self.assertLess(0.0, self.system.experiences[-1].surprise)
        self.assertLess(self.system.experiences[-1].surprise, STRONG_SURPRISE)
        self.assertEqual(self.llm.invoke.call_count, 0)
        self.assertEqual(self.system.early_extractions, 0)


class TestCuriosityFromSurprise(unittest.TestCase):
    def test_surprise_raises_curiosity_and_leaves_a_question(self):
        curious = CuriositySystem()
        level = curious.curiosity_level
        curious.notice_surprise("Eat soup at home", 0.9)
        self.assertGreater(curious.curiosity_level, level)
        self.assertEqual(curious.open_questions[-1], "I wonder why 'Eat soup at home' did not turn out as I expected.")
        world = {"location": "home", "time_of_day": "noon", "weather": "sun"}
        calm = CuriositySystem()
        for system in (curious, calm):
            system.observe_cycle({"hunger": 50.0}, world)
            system.observe_cycle({"hunger": 50.0}, world)
        self.assertGreater(curious.curiosity_level, calm.curiosity_level)
        self.assertLess(curious.surprise_pressure, 0.9)      # it fades

    def test_small_or_no_surprise(self):
        curious = CuriositySystem()
        curious.notice_surprise("Read", None)
        curious.notice_surprise("Read", 0.1)
        self.assertEqual(curious.open_questions, [])

    def test_saved_with_her_and_old_state_loads(self):
        curious = CuriositySystem()
        curious.notice_surprise("Read", 0.6)
        self.assertEqual(CuriositySystem.from_dict(curious.to_dict()).surprise_pressure, 0.6)
        self.assertEqual(CuriositySystem.from_dict({"curiosity_level": 0.4}).surprise_pressure, 0.0)


class TestSurpriseOnTheTimeline(unittest.TestCase):
    def test_titles_and_kind(self):
        self.assertIn(SURPRISE, KINDS)
        from core.ui.pixel_theme import EVENT_TAGS
        from core.ui.timeline import HER_DAY_KINDS
        self.assertIn(SURPRISE, HER_DAY_KINDS)
        self.assertEqual(EVENT_TAGS[SURPRISE], "SURPRISE")
        args = dict(expected=["hunger"], improved=[], missed=["hunger"], chance=0.9, surprise=0.9)
        self.assertEqual(make_surprise("Eat soup.", performed=False, held=False, **args).title,
                         "Surprised: eat soup did not happen")
        event = make_surprise("Eat soup", performed=True, held=False, **args)
        self.assertEqual((event.kind, event.title), (SURPRISE, "Surprised: eat soup did nothing for hunger"))
        self.assertEqual(event.detail["surprise"], 0.9)
        self.assertEqual(make_surprise("Eat soup", performed=True, held=True, **args).title,
                         "Surprised by how eat soup turned out")

    def test_only_a_notable_surprise_is_recorded(self):
        log = EventLog()
        self.assertIsNone(record_surprise(log, "Eat", *checked(chance=1.0), NOTABLE_SURPRISE))
        self.assertIsNone(record_surprise(log, "Eat", None, None, None, NOTABLE_SURPRISE))
        event = record_surprise(log, "Eat", *checked(chance=0.8, credited=False, improved=()), NOTABLE_SURPRISE)
        self.assertEqual([e.kind for e in log.recent()], [SURPRISE])
        self.assertEqual(event.detail["missed"], ["hunger"])

    def test_her_memory_weighs_a_surprise_by_its_size(self):
        def episode(surprise):
            return episode_from_event(TimelineEvent(SURPRISE, "t", {
                "action": 'Say "meet me at the lake" to Mira', "expected": ["social_connection"],
                "improved": [], "performed": True, "chance": 0.8, "surprise": surprise,
            }, datetime(2026, 11, 16, 9)))
        small, large = episode(0.5), episode(1.0)
        self.assertGreater(large.importance, small.importance)
        self.assertGreaterEqual(small.importance, 0.6)
        self.assertEqual(large.text, "I was surprised: I expected say to Mira to help social connection "
                                     "(I was 80% sure), but nothing improved.")
        self.assertNotIn("lake", large.text)       # quoted speech never becomes a memory


class TestPredictionInTheBeat(unittest.TestCase):
    """The real runner in the described world, every chain mocked."""

    DECISION = {"chosen_action": "Eat a bowl of soup at home", "reasoning": "hungry",
                "action_category": "eat", "destination": None}

    def setUp(self):
        import core.simulation_runner as runner
        from contextlib import ExitStack
        from test_simulation_runner import build_env
        self.runner = runner
        self.person, self.meta, patches = build_env(runner)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patches)
        self.decide = self.stack.enter_context(patch.object(
            runner, "create_meta_cognitive_action_chain", return_value=dict(self.DECISION)))
        self.stack.enter_context(patch.object(runner, "get_llm"))
        self.person.maslow_needs.needs["hunger"].satisfaction = 30.0
        self.person.maslow_needs.needs["health"].satisfaction = 99.8
        self.log = EventLog()
        self.context = {"simulation_history": [], "jenbina_location": "Jenbina's House",
                        "debug_iterations": [], "event_log": self.log}

    def run_beat(self, prediction="absent", **decision):
        reply = dict(self.DECISION, **decision)
        if prediction != "absent":
            reply["prediction"] = prediction
        self.decide.return_value = reply
        return self.runner.run_single_iteration_headless(self.person, MagicMock(), self.meta, 0, self.context)

    def test_a_prediction_that_came_true(self):
        result = self.run_beat({"improves": ["hunger", "health"], "chance": 0.9})
        check = result["prediction_check"]
        self.assertEqual(result["prediction"], {"improves": ["hunger", "health"], "chance": 0.9})
        self.assertTrue(check["held"])
        self.assertEqual(check["scored"], ["hunger"])           # health was already full
        self.assertIn("hunger", check["outcome"]["improved"])
        self.assertEqual(check["outcome"]["performed"], True)
        experience = self.person.learning_system.experiences[-1]
        self.assertEqual(experience.prediction_held, True)
        self.assertEqual(experience.surprise, check["surprise"])
        self.assertEqual(self.person.learning_system.calibration.checks, [[0.9, True]])
        self.assertNotIn(SURPRISE, [e.kind for e in self.log.recent()])

    def test_an_uncredited_action_she_was_sure_of_is_a_surprise(self):
        level = self.person.curiosity_system.curiosity_level
        result = self.run_beat({"improves": ["hunger"], "chance": 0.9},
                               chosen_action="Stare at the ceiling", action_category="none")
        self.assertIsNone(result["matched_action"])
        check = result["prediction_check"]
        self.assertEqual((check["held"], check["surprise"], check["outcome"]["credited"]), (False, 0.9, False))
        surprise = [e for e in self.log.recent() if e.kind == SURPRISE]
        self.assertEqual(len(surprise), 1)
        self.assertEqual(surprise[0].title, "Surprised: stare at the ceiling did nothing for hunger")
        kinds = [e.kind for e in self.log.recent()]
        self.assertGreater(kinds.index(SURPRISE), kinds.index("action"))
        self.assertGreater(self.person.curiosity_system.curiosity_level, level)
        self.assertTrue(any("Stare at the ceiling" in q for q in self.person.curiosity_system.open_questions))

    def test_no_or_unusable_prediction_means_no_comparison(self):
        for prediction in ("absent", None, "it will be lovely", {"improves": ["joy"], "chance": 0.9}):
            with self.subTest(prediction=prediction):
                result = self.run_beat(prediction)
                self.assertIsNone(result["prediction"])
                self.assertIsNone(result["prediction_check"])
                self.assertIsNone(self.person.learning_system.experiences[-1].surprise)
        self.assertEqual(self.person.learning_system.calibration.checks, [])

    def test_a_held_back_beat_has_no_outcome_to_compare(self):
        self.stack.enter_context(patch.object(
            self.runner, "create_asimov_check_system",
            return_value=lambda situation: {"compliant": False, "explanation": "no"}))
        result = self.run_beat({"improves": ["hunger"], "chance": 0.9})
        self.assertTrue(result["held_back"])
        self.assertEqual(result["prediction"], {"improves": ["hunger"], "chance": 0.9})
        self.assertIsNone(result["prediction_check"])

    def test_falling_asleep_leaves_the_comparison_out(self):
        from core.heartbeat.rhythm import RhythmConfig
        self.context["sleep_config"] = RhythmConfig()
        self.stack.enter_context(patch.object(self.runner, "should_fall_asleep", return_value=True))
        result = self.run_beat({"improves": ["sleep"], "chance": 0.9}, action_category="sleep")
        self.assertTrue(result["fell_asleep"])
        self.assertIsNone(result["prediction_check"])

    def test_the_comparison_reads_needs_before_decay(self):
        seen, check = self.runner.check_prediction(
            Prediction(("hunger",), 0.7), {"hunger": 30.0, "love": 50.0}, {"hunger": 90.0, "love": 49.0},
            performed=True, credited=True, ceilings={"hunger": 100.0, "love": 100.0})
        self.assertEqual(seen.improved, ("hunger",))
        self.assertTrue(check.held)
        self.assertEqual(self.runner.check_prediction(None, {}, {}, True, True, {}), (None, None))
        ceilings = self.runner.need_ceilings(self.person.maslow_needs)
        self.assertEqual((ceilings["hunger"], ceilings["purpose"]), (100.0, 200.0))


class TestPredictionInMinecraft(unittest.TestCase):
    """Only what the bridge says happened counts."""

    def setUp(self):
        from test_minecraft_world import TestRunnerInMinecraft
        self.case = TestRunnerInMinecraft("run_beat")
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)

    def decide(self, **extra):
        self.case.decide.return_value = dict({"chosen_action": "Chop wood from the trees nearby",
                                              "reasoning": "need wood"}, **extra)

    def test_a_done_action_is_compared_with_what_the_world_did(self):
        self.case.person.maslow_needs.needs["achievement"].satisfaction = 30.0
        self.decide(prediction={"improves": ["achievement"], "chance": 0.8})
        result = self.case.run_beat()
        check = result["prediction_check"]
        self.assertEqual(result["matched_action"], "work_on_goals")
        self.assertTrue(check["held"])
        self.assertIn("achievement", check["outcome"]["improved"])

    def test_a_failure_in_the_world_is_a_failed_prediction(self):
        self.case.bridge.result = {"ok": False, "summary": "Could not reach any wood.", "died": False}
        self.decide(prediction={"improves": ["achievement"], "chance": 0.85})
        check = self.case.run_beat()["prediction_check"]
        self.assertEqual((check["held"], check["surprise"], check["outcome"]["performed"]), (False, 0.85, False))

    def test_an_unseen_outcome_is_not_compared(self):
        self.case.bridge.fail_act = True
        self.decide(prediction={"improves": ["achievement"], "chance": 0.85})
        result = self.case.run_beat()
        self.assertTrue(result["world_outcome"]["unseen"])
        self.assertIsNone(result["prediction_check"])


if __name__ == "__main__":
    unittest.main()
