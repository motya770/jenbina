#!/usr/bin/env python3
"""Tests for the behavioural evaluation harness (core/evaluation)."""

import json
import os
import sys
import unittest
from collections import Counter
from datetime import datetime
from unittest.mock import MagicMock

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from typing import Any

from langchain.schema import HumanMessage
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from core.environment.location_system import PaloAltoLocationSystem
from core.evaluation import (
    ACTION_CASES, BeatRecord, ScriptedLLM, UnknownPromptError, average, compute_metrics,
    format_score, format_table, replay, score, score_current, score_decisions, unavailable_notes,
)
from core.evaluation.action_cases import ACTION_KEYS, LabelledAction
from core.evaluation.metrics import longest_run
from core.evaluation.replay import DEFAULT_START, SimClock, bind_decay_to, new_being
from core.evaluation.scripted_llm import classify, suits_time
from core.evaluation.world import simulated_world_state, world_state_factory
from core.needs.maslow_decision_chain import create_maslow_action_executor
from core.needs.maslow_needs import MaslowNeedsSystem

# The keyword matcher's measured accuracy on ACTION_CASES: a regression guard.
KEY_BASELINE = (62, 105)
DESTINATION_BASELINE = (103, 105)
# How she carried out her plans in one simulated day (96 steps, seed 0) when
# plan steps became commitments judged by what happened: a regression guard.
PLAN_BASELINE = {"plans_finished": 10, "completion_rate": 0.769, "follow_rate": 0.636}


class TestActionCases(unittest.TestCase):
    def test_enough_cases_cover_every_key_twice(self):
        self.assertGreaterEqual(len(ACTION_CASES), 80)
        counts = Counter(case.key for case in ACTION_CASES)
        for key in ACTION_KEYS:
            self.assertGreaterEqual(counts[key], 2, key)
        self.assertGreater(counts[None], 0)
        self.assertEqual(len({case.text for case in ACTION_CASES}), len(ACTION_CASES))

    def test_labels_are_executor_keys_and_real_places(self):
        execute = create_maslow_action_executor(MaslowNeedsSystem())
        for key in ACTION_KEYS:
            self.assertTrue(execute(key)["satisfied_needs"], key)
        self.assertEqual(execute("not_a_key")["satisfied_needs"], {})
        places = set(PaloAltoLocationSystem().locations)
        for case in ACTION_CASES:
            self.assertIn(case.key, set(ACTION_KEYS) | {None}, case.text)
            self.assertIn(case.destination, places | {None}, case.text)

    def test_known_mistakes_are_labelled(self):
        labels = {case.text: case.key for case in ACTION_CASES}
        self.assertEqual(labels["Read a book at home"], "learn_new_things")
        self.assertEqual(labels["Visit the Computer History Museum"], "learn_new_things")
        self.assertEqual(labels["Call it a night"], "sleep")
        self.assertEqual(labels["Walk to Coupa Cafe and work on my goals"], "work_on_goals")
        self.assertIn("Write in my journal at the kitchen table", labels)


class TestScorer(unittest.TestCase):
    CASES = (
        LabelledAction("Eat soup", "eat", None),
        LabelledAction("Drink tea at Coupa Cafe", "drink", "Coupa Cafe"),
        LabelledAction("Stare at the wall", None, None),
    )

    def test_accuracy_confusion_and_misses(self):
        result = score(lambda text: "eat", "key", self.CASES)
        self.assertEqual((result.correct, result.total), (1, 3))
        self.assertAlmostEqual(result.accuracy, 1 / 3)
        self.assertEqual(result.confusion["drink"], {"total": 1, "correct": 0, "got": {"eat": 1}})
        self.assertEqual(result.confusion["None"]["got"], {"eat": 1})
        self.assertEqual([(m.text, m.expected, m.got) for m in result.misses],
                         [("Drink tea at Coupa Cafe", "drink", "eat"), ("Stare at the wall", None, "eat")])
        self.assertEqual(json.loads(json.dumps(result.to_dict()))["accuracy"], 0.3333)

    def test_a_decision_resolver_and_a_crashing_one(self):
        seen = []

        def from_decision(decision):
            seen.append(decision)
            return "Coupa Cafe" if "Coupa" in decision["chosen_action"] else None

        result = score(from_decision, "destination", self.CASES, takes="decision")
        self.assertEqual(result.correct, 3)
        self.assertEqual(seen[0], {"chosen_action": "Eat soup"})

        def broken(text):
            raise RuntimeError("bad")

        crashed = score(broken, "key", self.CASES)
        # A crash is a miss even where the label is None, and counted apart.
        self.assertEqual((crashed.correct, crashed.errors, len(crashed.misses)), (0, 3, 3))
        self.assertEqual(crashed.confusion["None"], {"total": 1, "correct": 0, "got": {"<error>": 1}})
        self.assertTrue(all(m.note.startswith("raised RuntimeError") for m in crashed.misses))
        self.assertIn("(3 raised)", format_score(crashed))
        self.assertEqual(result.errors, 0)
        with self.assertRaises(ValueError):
            score(lambda text: None, "place", self.CASES)

    def test_the_current_heuristics_do_not_get_worse(self):
        keys, places = score_current()
        self.assertEqual(keys.total, len(ACTION_CASES))
        self.assertGreaterEqual(keys.accuracy, KEY_BASELINE[0] / KEY_BASELINE[1])
        self.assertGreaterEqual(places.accuracy, DESTINATION_BASELINE[0] / DESTINATION_BASELINE[1])
        self.assertEqual((keys.errors, places.errors), (0, 0))

    def test_the_decision_resolver_uses_the_fields_and_falls_back_to_the_text(self):
        keys, places = score_current()
        scores = score_decisions()
        self.assertEqual(list(scores), ["fields labelled", "fields missing", "fields invalid"])
        labelled_keys, labelled_places = scores["fields labelled"]
        self.assertEqual((labelled_keys.correct, labelled_places.correct), (len(ACTION_CASES), len(ACTION_CASES)))
        for name in ("fields missing", "fields invalid"):
            fallback_keys, fallback_places = scores[name]
            self.assertEqual(fallback_keys.correct, keys.correct, name)
            self.assertEqual(fallback_places.correct, places.correct, name)
            # Not just the totals: the same answer as the heuristics on every case.
            self.assertEqual([m.to_dict() for m in fallback_keys.misses], [m.to_dict() for m in keys.misses])
            self.assertEqual([m.to_dict() for m in fallback_places.misses], [m.to_dict() for m in places.misses])

    def test_the_fallback_answers_what_the_heuristics_answer_case_by_case(self):
        from core.evaluation.crediting import DECISION_VARIANTS, current_resolvers, decision_resolvers
        text_key, text_place = current_resolvers()
        decision_key, decision_place = decision_resolvers()
        variants = {name: make for name, make in DECISION_VARIANTS}
        for name in ("fields missing", "fields invalid"):
            make = variants[name] or (lambda case: case.decision)
            for case in ACTION_CASES:
                decision = make(case)
                self.assertEqual(decision_key(dict(decision)), text_key(case.text), (name, case.text))
                self.assertEqual(decision_place(dict(decision)), text_place(case.text), (name, case.text))

    def test_a_decision_variant_is_built_per_case(self):
        seen = []
        result = score(lambda d: seen.append(d) or d["action_category"], "key", self.CASES, takes="decision",
                       decision_of=lambda case: {"chosen_action": case.text, "action_category": case.key})
        self.assertEqual(result.correct, 3)
        self.assertEqual(seen[1], {"chosen_action": "Drink tea at Coupa Cafe", "action_category": "drink"})


class TestScriptedLLM(unittest.TestCase):
    def test_an_unknown_prompt_fails_loudly_and_is_kept(self):
        llm = ScriptedLLM()
        prompt = "Summarise this document for me. " + "x" * 400
        with self.assertRaises(UnknownPromptError) as raised:
            llm.invoke(prompt)
        self.assertIn(repr(prompt[:200]), str(raised.exception))
        self.assertNotIn("x" * 201, str(raised.exception))
        self.assertEqual(llm.unknown, [prompt[:200]])

    def test_every_prompt_of_the_beat_is_recognised(self):
        from core.cognition import action_decision_chain as decision, inner_monologue as voice
        from core.emotions.emotion_analysis_chain import EMOTION_ANALYSIS_PROMPT
        from core.goals.goal_system import GOAL_GENERATION_PROMPT, MILESTONE_CHECK_PROMPT
        from core.learning.learning_system import LESSON_EXTRACTION_PROMPT
        from core.planning.planning_system import PLAN_GENERATION_PROMPT, REPLAN_PROMPT
        expected = {
            "assess": decision.ASSESS_PROMPT, "deliberate": decision.DELIBERATE_PROMPT,
            "decide": decision.DECIDE_PROMPT, "emotion": EMOTION_ANALYSIS_PROMPT,
            "goals": GOAL_GENERATION_PROMPT, "milestone": MILESTONE_CHECK_PROMPT,
            "lessons": LESSON_EXTRACTION_PROMPT, "plan": PLAN_GENERATION_PROMPT, "replan": REPLAN_PROMPT,
        }
        for kind, template in expected.items():
            self.assertEqual(classify(template.template), kind)
        from core.memory.autobiography import CONSOLIDATION_PROMPT
        self.assertEqual(classify(CONSOLIDATION_PROMPT), "consolidate")
        for template in (voice.DELIBERATION_PROMPT, voice.RUMINATION_PROMPT, voice.WORRY_PROMPT,
                         voice.DAYDREAM_PROMPT):
            self.assertEqual(classify(template.template), "monologue")

    def test_the_assessment_reads_her_needs_by_level(self):
        from core.cognition.action_decision_chain import ASSESS_PROMPT
        from core.needs.maslow_needs import MaslowNeedsSystem
        from core.needs.needs_prompt import format_needs_for_prompt
        needs = MaslowNeedsSystem()
        needs.needs["hunger"].satisfaction, needs.needs["sleep"].satisfaction = 41.6, 12.0
        needs.needs["security"].satisfaction = 70.0
        fields = {name: "" for name in ASSESS_PROMPT.input_variables}
        fields.update(needs_text=format_needs_for_prompt(needs), overall_satisfaction=63.0)
        reply = json.loads(ScriptedLLM(seed=0).invoke(ASSESS_PROMPT.format(**fields)).content)
        self.assertEqual(reply["needs"], {"hunger": 42.0, "sleep": 12.0, "safety": 70.0, "overall": 63.0})

    def test_messages_are_accepted_and_answers_are_json(self):
        llm = ScriptedLLM(seed=3)
        reply = llm.invoke([HumanMessage(content="You are analyzing how a situation affects someone's emotions.")])
        self.assertIsInstance(json.loads(reply.content), dict)
        self.assertEqual(llm.call_counts(), {"emotion": 1})

    def _decide(self, llm, chosen, plan="No active plan.", goals="No goals set yet.",
                lessons="No lessons learned yet."):
        from core.cognition.action_decision_chain import DECIDE_PROMPT
        deliberation = json.dumps({"candidates": [{"action": chosen}]})
        prompt = DECIDE_PROMPT.format(
            assessment="{}", deliberation=deliberation, current_plan_step=plan, current_goals=goals,
            learned_lessons=lessons, action_categories="- eat: a meal", destinations="Coupa Cafe",
            prediction_record="No predictions checked yet.", need_names="hunger, health",
            needs_text="Physiological: hunger 40, health 100 (full)")
        return json.loads(llm.invoke(prompt).content)

    def _offer(self, llm, *texts):
        with llm._lock:
            for text in texts:
                case = next(c for c in ACTION_CASES if c.text == text)
                llm._labels[text], llm._destinations[text] = case.key, case.destination

    def test_the_decision_carries_the_labelled_fields(self):
        llm = ScriptedLLM(seed=0, structure_error_rate=0.0)
        case = next(c for c in ACTION_CASES if c.destination not in (None,) and c.key == "eat")
        self._offer(llm, case.text)
        decision = self._decide(llm, case.text)
        self.assertEqual((decision["chosen_action"], decision["action_category"], decision["destination"]),
                         (case.text, "eat", case.destination))
        self.assertEqual((decision["plan_step"], decision["goal_ids"], decision["lesson_ids"]), (None, [], []))
        self.assertTrue(0.0 <= decision["confidence"] <= 1.0)
        unlabelled = next(c for c in ACTION_CASES if c.key is None)
        self._offer(llm, unlabelled.text)
        self.assertEqual(self._decide(llm, unlabelled.text)["action_category"], "none")

    def test_plan_goals_and_lessons_are_judged_from_the_prompt(self):
        from core.evaluation.scripted_llm import NEED_GOALS
        llm = ScriptedLLM(seed=0, structure_error_rate=0.0)
        eat = "Have breakfast at Coupa Cafe"
        other_eat = next(c.text for c in ACTION_CASES if c.key == "eat" and c.text != eat)
        nap = next(c.text for c in ACTION_CASES if c.key == "sleep")
        self._offer(llm, eat, other_eat, nap)
        hunger_goal, sleep_goal = NEED_GOALS["hunger"][0], NEED_GOALS["sleep"][0]
        goals = (f"- [g-aaaaaa] [short_term] {hunger_goal} (progress: 0%, confidence: 70%) → cook\n"
                 f"- [g-bbbbbb] [short_term] {sleep_goal} (progress: 0%, confidence: 70%) → sleep")
        lessons = (f"- [l-aaaaaa] [action_outcome] {other_eat} leaves me better off (confidence: 0.50, "
                   f"confirmed: 0x) → x\n"
                   f"- [l-bbbbbb] [action_outcome] {nap} leaves me better off (confidence: 0.50, confirmed: 0x) → y")
        plan = (f'Current Plan Step (follow this unless urgent needs override):\nGoal: "{hunger_goal}"\n'
                f'Step 1 of 2: "Cook"\nSuggested action: cook')
        decision = self._decide(llm, eat, plan, goals, lessons)
        self.assertEqual(decision["plan_step"], "follow")             # serves the plan's need
        self.assertEqual(decision["goal_ids"], ["g-aaaaaa"])
        self.assertEqual(decision["lesson_ids"], ["l-aaaaaa"])
        self.assertEqual(self._decide(llm, nap, plan, goals, lessons)["plan_step"], "defer")

    def test_the_fields_are_sometimes_spoilt(self):
        from core.evaluation.scripted_llm import _GARBLED
        always = ScriptedLLM(seed=0, structure_error_rate=1.0)
        text = ACTION_CASES[0].text
        self._offer(always, text)
        spoilt = Counter()
        for _ in range(20):
            decision = self._decide(always, text)
            bad = [f for f in _GARBLED if f not in decision or decision[f] == _GARBLED[f]]
            self.assertEqual(len(bad), 1)
            spoilt["omitted" if bad[0] not in decision else "garbled"] += 1
        self.assertEqual(set(spoilt), {"omitted", "garbled"})
        self.assertEqual(ScriptedLLM().structure_error_rate, 0.1)

    def test_the_decision_predicts_what_the_action_does(self):
        from core.evaluation.scripted_llm import SERVES
        from core.learning.prediction import parse_prediction
        needs = tuple(MaslowNeedsSystem().needs)
        eat = next(c.text for c in ACTION_CASES if c.key == "eat")
        idle = next(c.text for c in ACTION_CASES if c.key is None)
        right = ScriptedLLM(seed=0, structure_error_rate=0.0, prediction_error_rate=0.0, prediction_garble_rate=0.0)
        self._offer(right, eat, idle)
        prediction = parse_prediction(self._decide(right, eat)["prediction"], needs)
        self.assertEqual(set(prediction.improves), set(SERVES["eat"]))
        self.assertTrue(0.6 <= prediction.chance <= 0.95)
        self.assertEqual(parse_prediction(self._decide(right, idle)["prediction"], needs).improves, ())
        wrong = ScriptedLLM(seed=0, structure_error_rate=0.0, prediction_error_rate=1.0, prediction_garble_rate=0.0)
        self._offer(wrong, eat)
        guess = parse_prediction(self._decide(wrong, eat)["prediction"], needs)
        self.assertEqual(len(guess.improves), 2)
        self.assertFalse(set(guess.improves) & SERVES["eat"])
        spoilt = ScriptedLLM(seed=0, structure_error_rate=0.0, prediction_garble_rate=1.0)
        self._offer(spoilt, eat)
        decisions = [self._decide(spoilt, eat) for _ in range(20)]
        self.assertTrue(all(parse_prediction(d.get("prediction"), needs) is None for d in decisions))
        self.assertTrue(any("prediction" not in d for d in decisions))
        self.assertTrue(any("prediction" in d for d in decisions))
        # Drawn last: the rest of the decision is what it was without a prediction.
        plain = ScriptedLLM(seed=0, structure_error_rate=0.0, prediction_garble_rate=0.0)
        self._offer(plain, eat)
        without = lambda d: {k: v for k, v in d.items() if k != "prediction"}   # noqa: E731
        self.assertEqual(without(decisions[0]), without(self._decide(plain, eat)))
        self.assertEqual((ScriptedLLM().prediction_error_rate, ScriptedLLM().prediction_garble_rate), (0.15, 0.1))

    STEP = ('Current Plan Step (my commitment):\nGoal: "Stay hydrated through the day"\n'
            'Step 1 of 2: "Drink"\nSuggested action: drink\nStep category: drink\n')

    def test_a_structured_step_is_followed_by_its_key_or_set_aside_with_a_reason(self):
        llm = ScriptedLLM(seed=0, structure_error_rate=0.0)
        water = next(c.text for c in ACTION_CASES if c.key == "drink")
        bread = next(c.text for c in ACTION_CASES if c.key == "eat")
        paint = next(c.text for c in ACTION_CASES if c.key == "be_creative")
        self._offer(llm, water, bread, paint)
        calm = self.STEP + "No need is urgent: carrying out this step is what I do now."
        followed = self._decide(llm, water, calm)
        self.assertEqual((followed["plan_step"], followed["plan_defer_reason"]), ("follow", None))
        with llm._lock:
            llm._scene = [water, paint]
        self.assertEqual(self._decide(llm, paint, calm)["plan_defer_reason"], "not_possible")
        urgent = self.STEP + "Urgent needs: hunger 30%. I may set the step aside."
        aside = self._decide(llm, bread, urgent)
        self.assertEqual((aside["plan_step"], aside["plan_defer_reason"]), ("defer", "urgent_need"))
        self.assertIsNone(self._decide(llm, water)["plan_defer_reason"])     # no plan step

    def test_the_planner_answers_the_step_fields_from_the_listed_sets(self):
        from core.planning.planning_system import PLAN_GENERATION_PROMPT, format_categories
        from core.evaluation.scripted_llm import NEED_GOALS, SERVES
        prompt = PLAN_GENERATION_PROMPT.format(
            goal_description=NEED_GOALS["thirst"][0], needs_summary="", emotions_summary="",
            world_context="", learned_lessons="", action_categories=format_categories(["drink", "rest"]),
            places="Coupa Cafe; Jenbina's House")
        steps = json.loads(ScriptedLLM(seed=0, structure_error_rate=0.0).invoke(prompt).content)["steps"]
        for step in steps:
            self.assertEqual(step["action_category"], "drink")
            self.assertIn(step["destination"], (None, "Coupa Cafe", "Jenbina's House"))
        spoilt = ScriptedLLM(seed=0, structure_error_rate=1.0)
        for _ in range(5):
            for step in json.loads(spoilt.invoke(prompt).content)["steps"]:
                self.assertTrue("action_category" not in step or "destination" not in step
                                or step["action_category"] == "self-care"
                                or step["destination"] == "somewhere nearby")
        self.assertIn("thirst", SERVES["drink"])

    def test_the_world_offers_a_way_to_do_the_step_when_it_can(self):
        from core.evaluation.scripted_llm import _intention
        text = "=== WHAT SHE MEANS TO DO NEXT (the step of her plan) ===\nStep: x\nCategory: be_creative\n\n"
        self.assertEqual(_intention(text), ("be_creative", None))
        self.assertEqual(_intention(text.replace("\n\n", "\nPlace: Coupa Cafe\n\n")), ("be_creative", "Coupa Cafe"))
        self.assertEqual(_intention("no such section"), (None, None))

    def test_actions_fit_the_time_of_day(self):
        self.assertFalse(suits_time("Have breakfast at Coupa Cafe", "evening"))
        self.assertFalse(suits_time("Go to bed", "morning"))
        self.assertTrue(suits_time("Go to bed", "night"))


class TestWorld(unittest.TestCase):
    def test_world_follows_the_given_time_not_the_wall_clock(self):
        night = simulated_world_state("Coupa Cafe", datetime(2026, 11, 16, 23, 0))
        self.assertEqual(night.time_data.time_of_day, "night")
        self.assertEqual(night.current_location_info.name, "Coupa Cafe")
        morning = simulated_world_state("Nowhere", datetime(2026, 11, 16, 8, 0))
        self.assertEqual(morning.time_data.time_of_day, "morning")
        self.assertEqual(morning.current_location_info.name, "Jenbina's House")

    def test_the_beat_uses_a_world_factory_from_its_context(self):
        from core.cognition.meta_cognition import MetaCognitiveSystem
        from core.simulation_runner import run_single_iteration_headless
        from core.timeline import EventLog
        llm, clock = ScriptedLLM(), SimClock(datetime(2026, 11, 16, 23, 0))
        person = new_being(llm, clock())
        bind_decay_to(person, clock)
        factory = MagicMock(side_effect=world_state_factory(clock))
        context = {"simulation_history": [], "jenbina_location": "Jenbina's House", "debug_iterations": [],
                   "event_log": EventLog(), "world_state_factory": factory}
        result = run_single_iteration_headless(person, llm, MetaCognitiveSystem(llm), 0, context)
        factory.assert_called_once_with(person_location="Jenbina's House")
        self.assertEqual(result["world_summary"]["time"]["time_of_day"], "night")


class TestReplay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first = replay(12, seed=0)
        cls.again = replay(12, seed=0)
        cls.other = replay(12, seed=1)

    def test_a_seed_gives_the_same_life(self):
        self.assertEqual(self.first.to_dict(), self.again.to_dict())

    def test_seeds_give_different_lives(self):
        actions = lambda r: [rec.chosen_action for rec in r.records]   # noqa: E731
        self.assertNotEqual(actions(self.first), actions(self.other))

    def test_records_of_a_morning(self):
        records = self.first.records
        self.assertEqual(len(records), 12)
        self.assertEqual(records[0].at, DEFAULT_START.isoformat())
        self.assertEqual(records[1].at, "2026-11-16T07:15:00")
        self.assertTrue(all(r.kind == "beat" and r.chosen_action for r in records))
        self.assertTrue(all(sum(r.llm_calls.values()) >= 8 for r in records))
        self.assertEqual(records[0].llm_calls["world"], 1)

    def test_needs_decay_with_simulated_time(self):
        quiet = replay(3, seed=0, minutes_per_beat=60)
        hunger = [r.needs["hunger"] for r in quiet.records]
        person = quiet.person
        self.assertEqual(person.last_decay_at, datetime(2026, 11, 16, 9, 0))
        self.assertTrue(any(later < earlier for earlier, later in zip(hunger, hunger[1:]))
                        or min(hunger) < 100)

    def test_crediting_follows_the_decision_fields(self):
        # The scripted LLM names the labelled key; one decision in ten has a
        # spoilt field, so the measured agreement stays honest, not perfect by fiat.
        records = replay(48, seed=0).records
        metrics = compute_metrics(records).to_dict()
        # Every action the scripted LLM offered is labelled, those that should earn nothing too.
        done = [r for r in records if r.kind == "beat" and r.chosen_action]
        self.assertTrue(done and all(r.labelled for r in done))
        self.assertGreaterEqual(metrics["actions"]["crediting_agreement"], 0.95)
        self.assertGreaterEqual(metrics["actions"]["credited_share"], 0.95)
        self.assertGreaterEqual(metrics["goals_and_plans"]["goals_advanced"], 5)
        self.assertGreaterEqual(metrics["goals_and_plans"]["goals_completed"], 1)

    def test_plans_are_carried_through(self):
        # A day of seed 0: steps are structured, followed by what she does and
        # finished; raise the baseline when a change improves it, never lower it.
        plans = compute_metrics(replay(96, seed=0).records).plans
        self.assertGreaterEqual(plans["structured_share"], 0.9)
        self.assertGreaterEqual(plans["plans_finished"], PLAN_BASELINE["plans_finished"])
        self.assertGreaterEqual(plans["completion_rate"], PLAN_BASELINE["completion_rate"])
        self.assertGreaterEqual(plans["follow_rate"], PLAN_BASELINE["follow_rate"])
        self.assertEqual(plans["steps_completed"] + plans["steps_in_progress"], plans["steps_followed"])

    def test_she_remembers_and_looks_back_once_a_night(self):
        for sleep in (True, False):
            with self.subTest(sleep=sleep):
                result = replay(48, seed=0, minutes_per_beat=60, sleep=sleep)
                memory = compute_metrics(result.records).memory
                # Two simulated days: one summary each, at night or at the day boundary.
                self.assertEqual(memory["summary_days"], ["2026-11-16", "2026-11-17"])
                self.assertEqual(memory["look_back_calls"], 2)
                self.assertGreater(memory["episodes_available"], 100)
                self.assertGreaterEqual(memory["recall_share"], 0.9)
                self.assertGreaterEqual(memory["recalled_per_beat_mean"], 4)
                beats = [r for r in result.records if r.kind == "beat"]
                self.assertTrue(all("consolidate" not in r.llm_calls for r in beats))   # none in a beat
                self.assertEqual(len(result.recall_seconds), len(beats))
                self.assertLess(max(result.recall_seconds), 0.5)

    def test_a_failed_day_summary_is_recorded_not_lost(self):
        class Failing(ScriptedLLM):
            def _answer_consolidate(self, text, rng):
                raise RuntimeError("the summary service is down")

        result = replay(48, seed=0, minutes_per_beat=60, llm=Failing(0))
        memory = compute_metrics(result.records).memory
        self.assertEqual(memory["day_summaries_written"], 0)
        self.assertEqual(memory["look_back_failures"], 2)
        self.assertTrue(all("RuntimeError: the summary service is down" in e for e in memory["look_back_errors"]))
        self.assertEqual(compute_metrics(result.records).robustness["failed_beats"], 0)

        class Garbled(ScriptedLLM):
            def _answer_consolidate(self, text, rng):
                return "not a summary"

        memory = compute_metrics(replay(48, seed=0, minutes_per_beat=60, llm=Garbled(0)).records).memory
        self.assertEqual(memory["day_summaries_written"], 0)
        self.assertGreater(memory["look_back_failures"], 0)

    def test_predictions_are_checked_and_learned_from_within_bounds(self):
        # Most decisions predict and most predictions hold; one in ten or so
        # is unusable, so the path without a prediction keeps being exercised.
        metrics = compute_metrics(replay(48, seed=0).records).to_dict()
        predictions, calls = metrics["predictions"], metrics["robustness"]["llm_calls_per_beat_by_kind"]
        self.assertGreaterEqual(predictions["predicted_share"], 0.75)
        self.assertLess(predictions["predicted_share"], 1.0)
        self.assertGreaterEqual(predictions["checked"], 30)
        self.assertGreaterEqual(predictions["hit_rate"], 0.75)
        self.assertLess(predictions["hit_rate"], 1.0)
        self.assertLessEqual(predictions["mean_surprise"], 0.35)
        self.assertGreater(predictions["notable_surprises"], 0)
        self.assertGreater(predictions["lessons_reinforced"], 0)
        # A surprise may bring lesson extraction forward, at most once in
        # SURPRISE_EXTRACTION_COOLDOWN experiences: a bounded cost.
        from core.learning.learning_system import LearningSystem
        extra = 1 / LearningSystem.SURPRISE_EXTRACTION_COOLDOWN
        self.assertLessEqual(predictions["early_extractions"], metrics["beats"] * extra + 1)
        self.assertLessEqual(calls["lessons"], 1 / LearningSystem.LESSON_EXTRACTION_INTERVAL + extra)

    def test_metrics_of_a_replay(self):
        metrics = compute_metrics(self.first.records).to_dict()
        self.assertEqual(metrics["beats"], 12)
        self.assertEqual(metrics["robustness"]["failed_beats"], 0)
        self.assertGreater(metrics["robustness"]["llm_calls_per_beat_mean"], 0)
        self.assertIn("steps", format_table(metrics))


class StandInChatModel(BaseChatModel):
    """A LangChain chat model that answers like the scripted LLM but, like a
    live model, keeps no counts and knows no labels. No API is called."""
    script: Any = None

    @property
    def _llm_type(self) -> str:
        return "stand-in"

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        try:
            content = self.script.invoke(list(messages)).content
        except UnknownPromptError:
            content = "{}"
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=content))])


class TestLiveCounting(unittest.TestCase):
    def test_a_model_without_counts_is_counted_through_its_callbacks(self):
        script = ScriptedLLM(seed=0)
        model = StandInChatModel(script=script)
        result = replay(6, seed=0, llm=model)
        self.assertIsNone(model.callbacks)                       # the counter is taken off again
        records = result.records
        self.assertTrue(all(r.kind == "beat" for r in records))
        self.assertEqual(sum(sum(r.llm_calls.values()) for r in records), sum(script.call_counts().values()))
        self.assertEqual(records[0].llm_calls["world"], 1)
        metrics = compute_metrics(records).to_dict()
        self.assertGreater(metrics["robustness"]["llm_calls_per_beat_mean"], 5)
        self.assertEqual(metrics["robustness"]["llm_calls_per_beat_by_kind"]["decide"], 1.0)
        # Without labels agreement cannot be known; the rest is still measured.
        self.assertFalse(any(r.labelled for r in records))
        self.assertIsNone(metrics["actions"]["crediting_agreement"])
        self.assertGreater(metrics["actions"]["credited_share"], 0)
        notes = unavailable_notes(metrics)
        self.assertTrue(any(n.startswith("actions.crediting_agreement: n/a, needs each action's label")
                            for n in notes))
        self.assertRegex(format_table(metrics), r"actions.crediting_agreement +n/a")

    def test_an_unknown_prompt_counts_as_other(self):
        from core.evaluation.call_counter import attach
        model = StandInChatModel(script=ScriptedLLM(seed=0))
        counting = attach(model)
        model.invoke("Fix this invalid JSON and return ONLY valid JSON without any additional text:\n\n{")
        model.invoke("You are analyzing how a situation affects someone's emotions.")
        self.assertEqual(counting.call_counts(), {"other": 1, "emotion": 1})
        counting.detach()
        self.assertIsNone(model.callbacks)

    def test_calls_that_cannot_be_counted_are_unavailable_not_zero(self):
        class Opaque:
            """No call_counts and no callbacks: nothing to count with."""
            def __init__(self):
                self._script = ScriptedLLM(seed=0)

            def invoke(self, value, *args, **kwargs):
                return self._script.invoke(value, *args, **kwargs)

        records = replay(3, seed=0, llm=Opaque()).records
        self.assertTrue(all(r.llm_calls is None for r in records))
        metrics = compute_metrics(records).to_dict()
        robustness = metrics["robustness"]
        self.assertEqual((robustness["llm_calls_per_beat_mean"], robustness["llm_calls_per_beat_max"],
                          robustness["llm_calls_per_beat_by_kind"]), (None, None, None))
        self.assertIn("robustness.llm_calls_per_beat_mean: n/a, the model's calls could not be counted",
                      unavailable_notes(metrics))
        self.assertIsNone(average([metrics, metrics])["robustness"]["llm_calls_per_beat_mean"])

    def test_run_eval_live_prints_counted_calls_and_says_what_it_cannot_know(self):
        import contextlib
        import io
        import run_eval
        from unittest.mock import patch
        out = io.StringIO()
        with patch.object(run_eval, "live_llm", lambda: StandInChatModel(script=ScriptedLLM(seed=0))), \
                contextlib.redirect_stdout(out):
            self.assertEqual(run_eval.main(["--live", "--beats", "3"]), 0)
        text = out.getvalue()
        self.assertIn("(live LLM)", text)
        mean_calls = float(next(line.split()[-1] for line in text.splitlines()
                                if line.startswith("robustness.llm_calls_per_beat_mean")))
        self.assertGreater(mean_calls, 5)
        self.assertRegex(text, r"actions.crediting_agreement +n/a")
        self.assertIn("actions.crediting_agreement: n/a, needs each action's label", text)
        self.assertRegex(text, r"plans.completion_rate +n/a")       # no plan ended in 3 beats
        self.assertNotRegex(text, r"llm_calls_per_beat_mean +0")


def record(step, kind="beat", action=None, matched=None, **extra):
    return BeatRecord(step=step, at=f"T{step}", kind=kind, chosen_action=action, matched_action=matched, **extra)


class TestMetricFunctions(unittest.TestCase):
    def test_actions(self):
        records = [
            record(0, action="Eat soup", matched="eat", expected_key="eat"),
            record(1, action="Eat soup", matched="eat", expected_key="eat"),
            record(2, action="Read", matched="learn_new_things", expected_key="be_creative"),
            record(3, action="Rob a bank", held_back=True),
            record(4, kind="sleep"),
            record(5, action="Stare", matched=None, expected_key=None),
            record(6, kind="failed"),
        ]
        actions = compute_metrics(records).actions
        self.assertEqual(actions["actions"], 5)
        self.assertEqual(actions["distinct_actions"], 4)
        self.assertEqual(actions["longest_same_action_run"], 2)
        self.assertEqual(actions["credited_share"], 0.75)          # 3 of 4 done, held back excluded
        self.assertEqual(actions["credited_keys"], {"eat": 2, "learn_new_things": 1})
        self.assertEqual(actions["crediting_agreement"], 0.667)    # 2 of 3 labelled
        # An action labelled to earn nothing counts, and crediting it is a mistake.
        records += [record(7, action="Scroll aimlessly through my phone", matched="eat", labelled=True),
                    record(8, action="Stare at the wall", matched=None, labelled=True)]
        self.assertEqual(compute_metrics(records).actions["crediting_agreement"], 0.6)   # 3 of 5

    def test_needs(self):
        records = [
            record(0, satisfaction=80.0, needs={"hunger": 50.0, "love": 60.0, "purpose": 10.0}),
            record(1, kind="sleep", satisfaction=60.0, needs={"hunger": 20.0, "love": 70.0, "purpose": 30.0}),
            record(2, satisfaction=70.0, needs={"hunger": 21.0, "love": 40.0, "purpose": 30.0}),
        ]
        needs = compute_metrics(records).needs
        self.assertEqual((needs["satisfaction_first"], needs["satisfaction_min"],
                          needs["satisfaction_mean"], needs["satisfaction_last"]), (80.0, 60.0, 70.0, 70.0))
        self.assertEqual(needs["critical_physiological_steps"], 1)
        self.assertEqual(needs["lowest_by_level"],
                         {"PHYSIOLOGICAL": 20.0, "SELF_ACTUALIZATION": 10.0, "SOCIAL": 40.0})

    def test_goals_plans_robustness_and_movement(self):
        records = [
            record(0, action="a", events=[{"kind": "goal", "event": "created"}, {"kind": "goal", "event": "created"},
                                          {"kind": "plan", "event": "overridden"}],
                   llm_calls={"world": 1, "decide": 1}, location="Coupa Cafe"),
            record(1, action="b", held_back=True, llm_calls={"world": 1, "decide": 1, "goals": 2},
                   events=[{"kind": "goal", "event": "advanced"}, {"kind": "plan", "event": "step_completed"},
                           {"kind": "plan", "event": "completed"}, {"kind": "move"}], location="Coupa Cafe"),
            record(2, kind="failed", llm_calls={"world": 1}, location="Coupa Cafe", error="NotFoundError: no such model",
                   goals={"abandoned": 1}, plans={"total": 4, "failed": 1}, active_lessons=3),
        ]
        metrics = compute_metrics(records)
        self.assertEqual(metrics.goals_and_plans, {
            "goals_generated": 2, "goals_advanced": 1, "goals_completed": 0, "goals_abandoned": 1,
            "plans_created": 4, "plan_steps_completed": 1, "plan_steps_overridden": 1, "replans": 0,
            "plans_finished": 1, "plans_failed": 1, "active_lessons_end": 3,
        })
        self.assertEqual(metrics.robustness["held_back_beats"], 1)
        self.assertEqual(metrics.robustness["failed_beats"], 1)
        # A failed beat says why: a run that fails must not look like a quiet one.
        self.assertEqual(len(metrics.robustness["failed_beat_errors"]), 1)
        self.assertIn("NotFoundError: no such model", metrics.robustness["failed_beat_errors"][0])
        self.assertEqual(metrics.robustness["llm_calls_per_beat_mean"], 2.33)
        self.assertEqual(metrics.robustness["llm_calls_per_beat_max"], 4)
        self.assertEqual(metrics.robustness["llm_calls_per_beat_by_kind"], {"decide": 0.67, "goals": 0.67, "world": 1.0})
        self.assertEqual(metrics.movement["places_visited"], 2)
        self.assertEqual((metrics.steps, metrics.beats, metrics.sleep_steps), (3, 3, 0))

    def test_plans(self):
        def step(result, followed, reason=None, claim=None, excused=False, structured=True):
            return {"result": result, "followed": followed, "reason": reason, "claim": claim,
                    "excused": excused, "structured": structured}
        records = [
            record(0, plan_progress=step("step_completed", True, claim="defer")),
            record(1, plan_progress=step("step_in_progress", True)),
            record(2, plan_progress=step("step_suspended", False, "urgent_need", "defer", excused=True)),
            record(3, plan_progress=step("step_overridden", False, None, "follow")),
            record(4, plan_progress=step("step_overridden", False, "not_possible", "defer", structured=False)),
            record(5, kind="sleep"),
            record(6, events=[{"kind": "plan", "event": "completed"}],
                   plans={"total": 5, "active": 1, "completed": 2, "failed": 1, "replanned": 1}),
        ]
        self.assertEqual(compute_metrics(records).plans, {
            "steps_evaluated": 5, "structured_share": 0.8, "steps_followed": 2, "follow_rate": 0.4,
            "steps_completed": 1, "steps_in_progress": 1, "false_follow_claims": 1, "deferred": 3,
            "deferred_by_reason": {"none": 1, "not_possible": 1, "urgent_need": 1}, "suspended": 1,
            "plans_finished": 1, "plans_ended": 4, "completion_rate": 0.5,
        })
        self.assertIn("none 1, not_possible 1, urgent_need 1",
                      format_table({"plans": compute_metrics(records).plans}))

    def test_memory(self):
        records = [
            record(0, recalled=0, episodes_available=4),
            record(1, recalled=5, episodes_available=9),
            record(2, kind="sleep", day_summary="2026-11-16", look_back_calls=1, episodes_available=10),
            record(3, recalled=4, episodes_available=12),
        ]
        self.assertEqual(compute_metrics(records).memory, {
            "episodes_available": 12, "day_summaries_written": 1, "summary_days": ["2026-11-16"],
            "recall_share": 0.667, "recalled_per_beat_mean": 3.0, "look_back_calls": 1,
            "look_back_failures": 0, "look_back_errors": [],
        })
        records.append(record(4, kind="sleep", look_back_calls=1, look_back_error="RuntimeError: down"))
        memory = compute_metrics(records).memory
        self.assertEqual((memory["look_back_failures"], memory["look_back_errors"]), (1, ["T4: RuntimeError: down"]))
        self.assertRegex(format_table({"memory": memory}), r"memory.look_back_errors +T4: RuntimeError: down")

    def test_predictions(self):
        records = [
            record(0, action="a", predicted=True, chance=0.9, prediction_held=True, surprise=0.05,
                   lessons_reinforced_by_prediction=2),
            record(1, action="b", predicted=True, chance=0.8, prediction_held=False, surprise=0.8,
                   lessons_contradicted_by_prediction=1, early_extractions=1),
            record(2, action="c", predicted=False),
            record(3, action="d", predicted=True),                       # asleep: not compared
            record(4, action="e", predicted=True, held_back=True),       # not counted
            record(5, kind="sleep"),
        ]
        self.assertEqual(compute_metrics(records).predictions, {
            "predicted_share": 0.75, "checked": 2, "hit_rate": 0.5, "mean_surprise": 0.425,
            "notable_surprises": 1, "calibration_gap": 0.35, "lessons_reinforced": 2,
            "lessons_contradicted": 1, "early_extractions": 1,
        })
        empty = compute_metrics([]).predictions
        self.assertEqual((empty["predicted_share"], empty["hit_rate"], empty["calibration_gap"]), (None, None, None))

    def test_empty_records_and_helpers(self):
        metrics = compute_metrics([]).to_dict()
        self.assertEqual(metrics["actions"]["actions"], 0)
        self.assertIsNone(metrics["needs"]["satisfaction_mean"])
        self.assertIsNone(metrics["actions"]["crediting_agreement"])
        self.assertEqual(longest_run(["a", "b", "b", "b", "a"]), 3)
        runs = [{"x": 1, "credited_keys": {"eat": 2}}, {"x": 3, "credited_keys": {"drink": 2}, "s": "text"}]
        self.assertEqual(average(runs), {"x": 2.0, "credited_keys": {"drink": 1.0, "eat": 1.0}})


if __name__ == "__main__":
    unittest.main()
