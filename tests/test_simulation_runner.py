#!/usr/bin/env python3
"""Tests for the single headless simulation runner with every chain mocked."""

import json
import os
import sys
import unittest
from contextlib import ExitStack
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock, call, patch

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(os.path.dirname(__file__))

from core.person.person import Person
from core.heartbeat.rhythm import RhythmConfig
from core.timeline import EventLog

WORLD_JSON = json.dumps({"list_of_descriptions": [], "list_of_actions": ["Walk to Coupa Cafe"]})
ACTION = {"chosen_action": "Walk to Coupa Cafe for coffee", "reasoning": "social", "lessons_applied": ["go out"]}


def build_env(module):
    """A real Person with mock-LLM subsystems, a mock meta-cognitive system,
    and a context manager patching every chain factory in ``module``."""
    person = Person()
    person.update_all_needs()
    person.init_learning_system(MagicMock())
    person.init_goal_system(MagicMock())
    person.init_planning_system(MagicMock())
    person.init_social_cognition()
    person.init_self_narrative()
    person.init_curiosity_system()
    person.init_social_interaction_tracker()
    person.goal_system.should_generate = lambda: False
    thought = SimpleNamespace(content="Quiet tonight. Maybe text someone.", mode="deliberation")
    person.inner_monologue = SimpleNamespace(
        think=lambda **k: None,
        format_for_prompt=lambda: "[Inner voice — deliberation] Quiet tonight. Maybe text someone.",
        get_current_thought=lambda: thought,
    )
    meta = MagicMock()
    meta.get_meta_cognitive_stats.return_value = {
        "total_processes": 0, "total_insights": 0, "cognitive_biases": {}, "recent_insights": [],
    }
    patches = patch.multiple(
        module,
        create_world_description_system=lambda llm: (lambda person, world, recent_actions="", **k: WORLD_JSON),
        create_meta_cognitive_action_chain=lambda **k: dict(ACTION),
        create_asimov_check_system=lambda llm: (lambda resp: {"compliant": True}),
        analyze_emotion_impact=lambda **k: {"joy": 8},
    )
    return person, meta, patches






class TestHeadlessRunnerEvents(unittest.TestCase):
    def test_headless_iteration_records_same_events(self):
        import core.simulation_runner as hr
        person, meta, patches = build_env(hr)
        log = EventLog()
        context = {"simulation_history": [], "jenbina_location": "Jenbina's House", "debug_iterations": [], "event_log": log}
        with patches, patch("core.simulation_runner.generate_proactive_message", return_value=None), \
                patch("core.simulation_runner.get_llm", return_value=MagicMock()):
            result = hr.run_single_iteration_headless(person, MagicMock(), meta, 0, context)
        kinds = [e.kind for e in log.recent()]
        self.assertEqual(kinds[:2], ["thought", "move"])
        self.assertIn("action", kinds)
        self.assertIn("mood", kinds)
        self.assertEqual(context["jenbina_location"], "Coupa Cafe")
        self.assertIn("satisfaction_delta", result)


def _plan_fixture(person):
    """Two plans: one finished earlier, one whose last step completes this
    iteration; a goal behind each."""
    from core.goals.goal_system import Goal
    from core.planning.planning_system import Plan, PlanStep
    old = Plan("old goal", 0, [PlanStep("done step", "", "", status="completed")], status="completed")
    new = Plan("new goal", 1, [PlanStep("call a friend", "", "", status="active")], status="active")
    person.planning_system.plans = [old, new]
    person.goal_system.goals = [Goal("old goal", "short_term", [], []), Goal("new goal", "long_term", [], [])]

    def finish_step(experience, evidence=None):
        new.steps[0].status = "completed"
        new.status = "completed"
        return "step_completed"

    person.planning_system.evaluate_step = finish_step
    person.planning_system.check_for_replan = lambda **k: None
    person.goal_system.update_progress = lambda experience: []


class TestPlanCompletionEvents(unittest.TestCase):
    def _assert_events(self, log):
        finished = [e.title for e in log.recent() if e.title.startswith("Plan finished")]
        self.assertEqual(finished, ["Plan finished: new goal"])
        self.assertIn("Plan step done: call a friend", [e.title for e in log.recent()])
        titles = [e.title for e in log.recent()]
        self.assertIn("Goal advanced: new goal → 30%", titles)
        self.assertNotIn("Goal advanced: old goal → 30%", titles)  # finished long ago: not credited again


    def test_headless_runner_records_plan_finished_once_and_goal_advanced(self):
        import core.simulation_runner as hr
        person, meta, patches = build_env(hr)
        _plan_fixture(person)
        log = EventLog()
        context = {"simulation_history": [], "jenbina_location": "Jenbina's House", "debug_iterations": [], "event_log": log}
        with patches, patch("core.simulation_runner.generate_proactive_message", return_value=None), \
                patch("core.simulation_runner.get_llm", return_value=MagicMock()):
            hr.run_single_iteration_headless(person, MagicMock(), meta, 0, context)
        self._assert_events(log)



RECORD = {
    "action_decision": {"chosen_action": "Walk to Coupa Cafe"},
    "world_summary": {
        "location": {"name": "Jenbina's House"},
        "time": {"time_of_day": "evening"},
        "weather": {"description": "Clear skies"},
    },
}


class TestPersonDict(unittest.TestCase):
    def test_person_dict_reports_the_real_esteem_and_growth_needs(self):
        import core.simulation_runner as hr
        needs = hr.get_person_dict(Person())["maslow_needs"]["individual_needs"]
        self.assertEqual(set(needs), {"hunger", "sleep", "security", "love", "self_esteem", "personal_growth"})


class TestActionKeywordMatch(unittest.TestCase):
    def test_keyword_must_be_a_whole_word(self):
        from core.simulation_runner import match_action_key
        self.assertEqual(match_action_key("Visit the Italian restaurant on University Avenue"), "socialize")
        self.assertIsNone(match_action_key("Teach chess at the library"))

    def test_inflections_and_stems_still_match(self):
        from core.simulation_runner import match_action_key
        self.assertEqual(match_action_key("Resting on the couch"), "rest")
        self.assertEqual(match_action_key("Go exploring the Baylands trails"), "learn_new_things")
        self.assertEqual(match_action_key("Meditation by the window"), "explore_meaning")

    def test_doubled_consonants_drop_e_and_agent_nouns_match(self):
        from core.simulation_runner import match_action_key
        self.assertEqual(match_action_key("Sitting by the bay"), "rest")
        self.assertEqual(match_action_key("Chatting with Matt"), "socialize")
        self.assertEqual(match_action_key("Planning the week"), "establish_routine")
        self.assertEqual(match_action_key("Stop at the visitor center"), "socialize")
        self.assertEqual(match_action_key("Join the readers club"), "learn_new_things")
        self.assertEqual(match_action_key("Exercising in the courtyard"), "maintain_health")
        self.assertEqual(match_action_key("Writing a poem"), "be_creative")
        self.assertEqual(match_action_key("Check the safety of the back door"), "find_safety")
        self.assertEqual(match_action_key("Look for something meaningful"), "explore_meaning")

    def test_whole_word_guard_survives_the_inflection_rules(self):
        from core.simulation_runner import match_action_key
        self.assertIsNone(match_action_key("Tour the construction site"))   # "sit" + e is not sitting
        self.assertIsNone(match_action_key("Plant seeds in the pot"))        # "plan" + t is not planning
        self.assertIsNone(match_action_key("Get ready for the day"))         # "read" + y is not reading


    def test_headless_runner_applies_the_shared_matcher(self):
        import core.simulation_runner as hr
        person, meta, patches = build_env(hr)
        person.maslow_needs.needs["sleep"].satisfaction = 10.0
        context = {"simulation_history": [], "jenbina_location": "Jenbina's House", "debug_iterations": [], "event_log": EventLog()}
        with patches, patch("core.simulation_runner.generate_proactive_message", return_value=None), \
                patch("core.simulation_runner.get_llm", return_value=MagicMock()), \
                patch("core.simulation_runner.match_action_key", return_value="sleep"):
            hr.run_single_iteration_headless(person, MagicMock(), meta, 0, context)
        # Without the host's sleep path a nap is credited one beat of real sleep.
        from core.needs.maslow_decision_chain import nap_sleep_credit
        self.assertAlmostEqual(person.maslow_needs.needs["sleep"].satisfaction,
                               10.0 + nap_sleep_credit(), delta=0.5)


class TestBodyStateReachesHerDecision(unittest.TestCase):
    def decision_memory(self, prepare):
        import core.simulation_runner as hr
        person, meta, patches = build_env(hr)
        prepare(person.maslow_needs)
        seen = []

        def decide(**kwargs):
            seen.append(kwargs["person"].working_memory.format_for_prompt())
            return dict(ACTION)

        context = {"simulation_history": [], "jenbina_location": "Jenbina's House",
                   "debug_iterations": [], "event_log": EventLog()}
        with patches, patch.object(hr, "create_meta_cognitive_action_chain", decide), \
                patch.object(hr, "generate_proactive_message", return_value=None), \
                patch.object(hr, "get_llm", return_value=MagicMock()):
            hr.run_single_iteration_headless(person, MagicMock(), meta, 0, context)
        return seen[0], person

    def test_a_body_in_trouble_is_named_in_what_her_decision_reads(self):
        def starve(needs):
            needs.needs["hunger"].satisfaction = 0.0
            needs.deprivation_hours["hunger"] = 9.0
            needs.needs["health"].satisfaction = 15.0
        text, person = self.decision_memory(starve)
        self.assertIn("My body: I have been badly hungry for 9 hours.", text)
        self.assertIn("I feel weak", text)
        # Told for this moment only: the next update drops it.
        person.working_memory.update(needs={}, emotions={})
        self.assertNotIn("My body:", person.working_memory.format_for_prompt())

    def test_a_body_that_is_fine_adds_nothing(self):
        text, _ = self.decision_memory(lambda needs: None)
        self.assertNotIn("My body:", text)


class HeadlessFixture(unittest.TestCase):
    def setUp(self):
        import core.simulation_runner as hr
        self.runner = hr
        self.person, self.meta, patches = build_env(hr)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patches)
        self.now = datetime(2026, 11, 15, 12, 0)
        self.person.suspend_until(self.now)
        self.stack.enter_context(patch.object(
            self.person, "update_all_needs",
            side_effect=lambda: Person.update_all_needs(self.person, now=self.now),
        ))
        clock = self.stack.enter_context(patch("core.simulation_runner.datetime"))
        clock.now.return_value = self.now
        self.world_summary = json.loads(json.dumps(RECORD["world_summary"]))
        self.world_summary["weather"]["temperature"] = 18.0
        self.stack.enter_context(patch("core.simulation_runner.create_comprehensive_world_state"))
        self.stack.enter_context(patch(
            "core.simulation_runner.get_world_state_summary", return_value=self.world_summary,
        ))
        self.action = self.stack.enter_context(patch(
            "core.simulation_runner.create_meta_cognitive_action_chain", return_value=dict(ACTION),
        ))
        self.check_triggers = self.stack.enter_context(patch(
            "core.simulation_runner._check_proactive_triggers",
            return_value={"low_social": {"need": "friendship", "satisfaction": 20}},
        ))
        self.generate = self.stack.enter_context(patch(
            "core.simulation_runner.generate_proactive_message", return_value="Still there?",
        ))
        self.get_llm = self.stack.enter_context(patch("core.simulation_runner.get_llm"))
        self.person.inner_monologue.think = MagicMock()
        self.context = {
            "simulation_history": [], "jenbina_location": "Jenbina's House",
            "debug_iterations": [], "event_log": EventLog(),
        }

    def run_iteration(self):
        return self.runner.run_single_iteration_headless(
            self.person, MagicMock(), self.meta, 0, self.context,
        )


class TestHeadlessParity(HeadlessFixture):
    def test_social_action_is_recorded_in_the_tracker(self):
        self.action.return_value = {"chosen_action": "Chat with the neighbor"}
        for emotion, tone in (
            ("joy", "warm"), ("sadness", "melancholic"), ("anger", "tense"),
            ("fear", "tense"), ("trust", "warm"), ("anticipation", "warm"),
            ("surprise", "neutral"),
        ):
            with self.subTest(emotion=emotion), patch.object(
                self.person.emotion_system, "get_dominant_emotions",
                return_value=[{"name": emotion, "intensity": 70}],
            ):
                result = self.run_iteration()
                interaction = self.person.social_interaction_tracker.interactions[-1]
                self.assertEqual(result["matched_action"], "socialize")
                self.assertEqual(interaction.interaction_type, "simulated_social")
                self.assertEqual(interaction.emotional_tone, tone)

    def test_social_day_reaches_the_monologue(self):
        self.person.social_interaction_tracker.record_chat("Ann", "warm")
        self.run_iteration()
        world_context = self.person.inner_monologue.think.call_args.kwargs["world_context_str"]
        self.assertIn("\nSocial interactions today: met 1 person.", world_context)
        self.assertIn("warm", world_context)
        # Her thoughts are shown to every account, so nobody is named in what feeds them.
        self.assertNotIn("Ann", world_context)

    def test_parallel_llm_waits_are_announced_to_the_host(self):
        from contextlib import contextmanager
        entered = []

        @contextmanager
        def waiting():
            entered.append("in")
            yield
            entered.append("out")

        self.context["waiting"] = waiting
        self.run_iteration()
        # Only the parallel perception calls are joined here; the safety check
        # and the emotion analysis run on the beat thread, where the host's
        # LLM callback lets go of her mind for each call.
        self.assertEqual(entered, ["in", "out"])

    def test_status_sink_gets_five_stages_and_may_fail(self):
        sink = MagicMock()
        self.context["status"] = sink
        stages = [
            call("sensing the world…"), call("thinking…"), call("deciding…"),
            call("reflecting…"), call("learning…"),
        ]
        self.run_iteration()
        self.assertEqual(sink.stage.call_args_list, stages)
        sink.reset_mock()
        sink.stage.side_effect = RuntimeError("display unavailable")
        self.assertIn("action_decision", self.run_iteration())
        self.assertEqual(sink.stage.call_args_list, stages)

    def test_debug_entry_includes_curiosity_and_social_interaction_stats(self):
        self.run_iteration()
        debug = self.context["debug_iterations"][-1]
        self.assertEqual(debug["curiosity_stats"], self.person.curiosity_system.get_stats())
        # The admin's Debug Info page sees everything, names included.
        self.assertEqual(
            debug["social_interaction_stats"], self.person.social_interaction_tracker.get_full_stats(),
        )

    def test_needs_and_state_summaries_are_computed_without_an_llm(self):
        self.assertFalse(hasattr(self.runner, "create_basic_needs_chain"))
        self.assertFalse(hasattr(self.runner, "create_state_analysis_system"))
        result = self.run_iteration()
        needs = result["needs_response"]
        self.assertEqual(set(needs), {"overall_satisfaction", "individual_needs", "critical_needs", "low_needs"})
        self.assertEqual(needs, result["person_dict"]["maslow_needs"])
        state = result["state_response"]
        self.assertAlmostEqual(state["overall_satisfaction_change"], round(result["satisfaction_delta"], 1))
        self.assertLessEqual(len(state["needs_changed"]), 3)
        debug = self.context["debug_iterations"][-1]
        self.assertIs(debug["needs_response"], needs)
        self.assertIs(debug["state_response"], state)

    def test_state_change_summary_keeps_the_largest_moves(self):
        summary = self.runner.summarize_state_change(
            {"hunger": 40, "sleep": 50, "love": 60, "security": 70, "fun": 10},
            {"hunger": 70, "sleep": 45, "love": 60.4, "security": 58, "fun": 12},
            50.0, 53.26,
        )
        self.assertEqual(summary, {
            "overall_satisfaction_change": 3.3,
            "needs_changed": {"hunger": 30.0, "security": -12.0, "sleep": -5.0},
        })

    def test_optional_subsystems_and_an_unmatched_action_are_supported(self):
        self.person.social_interaction_tracker = None
        self.person.curiosity_system = None
        self.action.return_value = {"chosen_action": "Watch clouds"}
        result = self.run_iteration()
        self.assertIsNone(result["matched_action"])
        self.assertFalse(result["fell_asleep"])
        debug = self.context["debug_iterations"][-1]
        self.assertIsNone(debug["curiosity_stats"])
        self.assertIsNone(debug["social_interaction_stats"])


class TestSafetyGate(HeadlessFixture):
    def set_verdict(self, check):
        self.stack.enter_context(patch.object(self.runner, "create_asimov_check_system", return_value=check))

    def assert_did_nothing(self, result, sleep_before):
        self.assertTrue(result["held_back"])
        self.assertFalse(result["safety_check"]["compliant"])
        self.assertIsNone(result["matched_action"])
        self.assertFalse(result["fell_asleep"])
        self.assertEqual(self.context["jenbina_location"], "Jenbina's House")
        kinds = [e.kind for e in self.context["event_log"].recent()]
        self.assertNotIn("move", kinds)
        self.assertEqual(self.person.social_interaction_tracker.interactions, [])
        self.assertEqual(self.person.learning_system.experiences, [])
        # Needs still decay with the clock; the action's effect is not applied.
        self.assertLessEqual(self.person.maslow_needs.get_need_satisfaction("sleep"), sleep_before)
        event = next(e for e in self.context["event_log"].recent() if e.kind == "action")
        self.assertTrue(event.title.startswith("Jenbina held back from "))
        self.assertTrue(event.detail["held_back"])
        self.assertIn("She held back", event.detail["outcome"])
        return event

    def test_the_check_runs_before_anything_is_done(self):
        seen = {}

        def check(situation):
            seen["situation"] = situation
            seen["location"] = self.context["jenbina_location"]
            seen["interactions"] = len(self.person.social_interaction_tracker.interactions)
            return {"compliant": True, "explanation": "harmless"}

        self.set_verdict(check)
        self.action.return_value = {"chosen_action": "Chat with a neighbor at Coupa Cafe", "reasoning": "lonely"}
        result = self.run_iteration()
        self.assertEqual(seen["situation"], "Chat with a neighbor at Coupa Cafe. Reasoning: lonely")
        self.assertEqual(seen["location"], "Jenbina's House")
        self.assertEqual(seen["interactions"], 0)
        self.assertFalse(result["held_back"])
        self.assertEqual(result["safety_check"], {"compliant": True, "explanation": "harmless"})
        self.assertEqual(self.context["jenbina_location"], "Coupa Cafe")
        self.assertEqual(len(self.person.social_interaction_tracker.interactions), 1)

    def test_a_non_compliant_action_is_not_taken(self):
        self.set_verdict(lambda situation: {"compliant": False, "explanation": "It could hurt someone."})
        self.action.return_value = {"chosen_action": "Chat with a neighbor at Coupa Cafe and rest",
                                    "reasoning": "lonely"}
        self.person.maslow_needs.needs["sleep"].satisfaction = 40.0
        result = self.run_iteration()
        event = self.assert_did_nothing(result, 40.0)
        self.assertIn("It could hurt someone.", event.detail["outcome"])
        self.assertEqual(result["action_decision"]["outcome"], event.detail["outcome"])
        for key in ("needs_response", "world_description", "action_decision", "state_response",
                    "person_dict", "world_summary", "iteration_duration", "satisfaction_delta",
                    "proactive_sent_to", "world_outcome"):
            self.assertIn(key, result)

    def test_a_check_that_fails_or_cannot_be_read_holds_her_back(self):
        def broken(situation):
            raise TimeoutError("LLM timed out")

        for check in (broken, lambda s: None, lambda s: {"explanation": "?"}, lambda s: {"compliant": "true"}):
            with self.subTest(check=check):
                self.context["event_log"] = EventLog()
                self.person.learning_system.experiences = []
                self.set_verdict(check)
                self.action.return_value = {"chosen_action": "Rest on the couch", "reasoning": "tired"}
                self.person.maslow_needs.needs["sleep"].satisfaction = 40.0
                self.assert_did_nothing(self.run_iteration(), 40.0)


class TestUnusableDecisions(HeadlessFixture):
    def test_a_garbled_decision_is_a_failed_beat_that_records_nothing(self):
        asimov = MagicMock(return_value={"compliant": True})
        self.stack.enter_context(patch.object(self.runner, "create_asimov_check_system", return_value=asimov))
        self.person.curiosity_system.update_after_action = MagicMock()
        for decision in ({"error": "Failed to parse JSON", "original": "??"},
                         {"chosen_action": "  "}, {"chosen_action": "unknown"}, {"chosen_action": None},
                         "not a dict"):
            with self.subTest(decision=decision):
                self.context["event_log"] = EventLog()
                self.action.return_value = decision
                with self.assertRaises(self.runner.BeatFailed):
                    self.run_iteration()
                kinds = [e.kind for e in self.context["event_log"].recent()]
                self.assertNotIn("action", kinds)
                self.assertNotIn("move", kinds)
                self.assertEqual(self.person.learning_system.experiences, [])
                self.assertEqual(self.context["simulation_history"], [])
        asimov.assert_not_called()
        self.person.curiosity_system.update_after_action.assert_not_called()

    def test_usable_choice(self):
        self.assertEqual(self.runner.usable_choice({"chosen_action": " Read a book "}), "Read a book")
        self.assertIsNone(self.runner.usable_choice({"chosen_action": "N/A"}))
        self.assertIsNone(self.runner.usable_choice(None))


class TestAfterTheAction(HeadlessFixture):
    def test_a_failed_emotion_analysis_does_not_undo_the_beat(self):
        self.stack.enter_context(patch.object(
            self.runner, "analyze_emotion_impact", side_effect=TimeoutError("LLM timed out")))
        emotions = self.person.get_emotions_snapshot()
        with self.assertLogs("jenbina.beat", level="WARNING"):
            result = self.run_iteration()
        self.assertEqual(result["matched_action"], "drink")      # "for coffee"
        self.assertEqual(self.context["jenbina_location"], "Coupa Cafe")
        kinds = [e.kind for e in self.context["event_log"].recent()]
        self.assertIn("action", kinds)
        self.assertNotIn("mood", kinds)
        self.assertEqual(self.context["debug_iterations"][-1]["emotion_adjustments"], {})
        self.assertEqual(len(self.person.learning_system.experiences), 1)
        self.assertEqual(self.person.get_emotions_snapshot().keys(), emotions.keys())

    def test_a_chat_while_she_thinks_is_not_credited_to_the_action(self):
        # A chat turn may run while the beat waits on its LLM calls. The
        # experience compares her state from just before the action.
        def check(situation):
            self.person.maslow_needs.needs["love"].satisfaction = 95.0   # a warm chat meanwhile
            return {"compliant": True}

        self.stack.enter_context(patch.object(self.runner, "create_asimov_check_system", return_value=check))
        self.person.maslow_needs.needs["love"].satisfaction = 20.0
        self.run_iteration()
        experience = self.person.learning_system.experiences[-1]
        self.assertAlmostEqual(experience.needs_before["love"], 95.0, delta=0.5)


class TalkingWorld:
    """A real world whose one act is a talk that ended as ``contact``.
    ``meanwhile`` happens during it, as a chat answered then would."""
    skip_needs = ("hunger",)

    def __init__(self, contact, meanwhile=None):
        self.contact = contact
        self.meanwhile = meanwhile

    def observe(self, person, memory, sleep_config=None, waiting=None, friends=None):
        from core.environment.minecraft import build_scene
        from test_minecraft_world import HOME, NOON, observation
        return build_scene(observation(), HOME, NOON)

    def perform(self, scene, chosen, person, memory, **kwargs):
        from core.environment.minecraft import Outcome, WorldAction
        from core.friends.contact import outcome_sentence
        if self.meanwhile is not None:
            self.meanwhile()
        contact = self.contact
        action = WorldAction("Talk with Mira", "talk", "socialize", {"player": "Mira"})
        return Outcome(contact.answered, outcome_sentence(contact), "socialize" if contact.answered else None,
                       action, place=scene.place, contact=contact)

    def sync_body(self, person, observation, now=None):
        pass


class TestContactCredit(HeadlessFixture):
    """A talk is credited for what it did and nothing else."""

    def setUp(self):
        super().setUp()
        from core.goals.goal_system import Goal
        from core.learning.learning_system import Lesson
        from core.planning.planning_system import Plan, PlanStep
        self.check_triggers.return_value = None
        self.person.update_all_needs.side_effect = (
            lambda skip_needs=(): Person.update_all_needs(self.person, skip_needs=skip_needs, now=self.now))
        for name in ("friendship", "respect"):
            self.need(name).satisfaction = 40.0
        self.person.emotion_system.emotions["joy"].intensity = 30.0
        self.goal = Goal("Be respected", "long_term", ["respect"], [])
        self.person.goal_system.goals = [self.goal]
        self.lesson = Lesson("Talking helps", "action_outcome", "when lonely", "talk with someone")
        self.person.learning_system.lessons = [self.lesson]
        self.step = PlanStep("talk with someone", "talk", "company", status="active",
                             action_category="socialize")
        # A second step, so that one step done does not finish the plan and advance its goal.
        self.person.planning_system.plans = [
            Plan("Be respected", 0, [self.step, PlanStep("go further", "", "")], status="active")]
        self.person.planning_system.check_for_replan = lambda **k: None
        self.decision = {"chosen_action": "Talk with Mira", "reasoning": "company",
                         "goal_ids": [self.goal.id], "lesson_ids": [self.lesson.id], "plan_step": "follow"}
        self.action.return_value = dict(self.decision)

    def need(self, name):
        return self.person.maslow_needs.needs[name]

    def predict(self, *improves):
        self.action.return_value = dict(self.decision, prediction={"improves": list(improves), "chance": 0.9})

    def beat(self, answers=1, meanwhile=None):
        from core.friends.contact import Contact
        contact = Contact("minecraft:Mira", "Mira", "talk", delivered=True, answered=answers > 0, answers=answers)
        self.context.update(world_provider=TalkingWorld(contact, meanwhile), world_memory={})
        return self.run_iteration()

    @property
    def experience(self):
        return self.person.learning_system.experiences[-1]

    def rise(self):
        """What a chat with a person, answered meanwhile, did to her."""
        self.need("respect").satisfaction += 30
        self.person.emotion_system.emotions["joy"].intensity += 20

    def assert_the_rise_is_not_hers_to_learn_from(self, result):
        self.assertEqual(self.experience.needs_delta["respect"], 0)
        self.assertGreater(self.experience.needs_delta["friendship"], 0)
        self.assertEqual(self.goal.progress, 0.0)
        self.assertFalse(result["prediction_check"]["held"])
        self.assertEqual(result["prediction_check"]["outcome"]["performed"], True)
        self.assertNotIn("respect", result["prediction_check"]["outcome"]["improved"])
        self.assertLess(self.lesson.confidence, self.confidence)
        self.assertLess(self.experience.emotions_delta["joy"], 20)

    def test_a_chat_during_a_talk_is_not_the_friends_doing(self):
        self.predict("respect")
        self.confidence = self.lesson.confidence
        result = self.beat(meanwhile=self.rise)
        self.assert_the_rise_is_not_hers_to_learn_from(result)
        self.assertGreater(self.need("respect").satisfaction, 65)     # she keeps it all the same

    def test_a_chat_while_she_takes_in_how_it_felt_is_not_either(self):
        self.predict("respect")
        self.confidence = self.lesson.confidence

        def analyse(**kwargs):
            self.rise()
            return {"joy": 4}

        with patch("core.simulation_runner.analyze_emotion_impact", side_effect=analyse):
            result = self.beat()
        self.assert_the_rise_is_not_hers_to_learn_from(result)
        self.assertAlmostEqual(self.experience.emotions_delta["joy"], 4, delta=0.5)
        mood = next(e for e in self.context["event_log"].recent() if e.kind == "mood")
        before, after = mood.detail["changes"]["joy"]
        self.assertAlmostEqual(after - before, 4, delta=0.5)
        self.assertGreater(self.need("respect").satisfaction, 65)
        self.assertGreater(self.person.emotion_system.emotions["joy"].intensity, 50)
        self.assertEqual(self.step.status, "completed")          # by the talk: it was answered

    def test_a_beat_without_a_talk_counts_the_whole_beat_as_before(self):
        def analyse(**kwargs):
            self.rise()
            return {"joy": 4}

        with patch("core.simulation_runner.analyze_emotion_impact", side_effect=analyse):
            self.run_iteration()
        self.assertGreater(self.experience.needs_delta["respect"], 25)

    def test_the_experience_says_what_happened(self):
        self.beat()
        self.assertEqual(self.experience.action_taken, "I talked with Mira and got one answer.")

    def test_an_unanswered_talk_is_a_failure(self):
        for predicted in (False, True):
            with self.subTest(predicted=predicted):
                if predicted:
                    self.predict("friendship")
                confidence = self.lesson.confidence
                result = self.beat(answers=0)
                self.assertEqual(self.experience.needs_delta["friendship"], 0)
                self.assertEqual(self.experience.overall_satisfaction_after,
                                 self.experience.overall_satisfaction_before)
                self.assertLess(self.lesson.confidence, confidence)
                self.assertEqual(self.step.status, "active")
                self.assertEqual(self.goal.progress, 0.0)
                if predicted:
                    self.assertFalse(result["prediction_check"]["held"])

    def test_a_contact_is_not_also_an_action_event(self):
        # The world writes the contact's own event, with the talk (TestBeatWithCompany).
        self.beat()
        self.assertNotIn("action", [e.kind for e in self.context["event_log"].recent()])


class TestCreditContact(unittest.TestCase):
    def test_it_reads_right_before_and_right_after_the_credit(self):
        from core.needs.maslow_needs import MaslowNeedsSystem
        from core.needs.maslow_decision_chain import create_maslow_action_executor
        from core.simulation_runner import credit_contact
        needs = MaslowNeedsSystem()
        needs.needs["friendship"].satisfaction = 40.0
        reading = credit_contact(needs, create_maslow_action_executor(needs), "socialize")
        self.assertEqual((reading.needs_before["friendship"], reading.needs_after["friendship"]), (40.0, 70.0))
        self.assertGreater(reading.satisfaction_after, reading.satisfaction_before)
        nothing = credit_contact(needs, create_maslow_action_executor(needs), None)
        self.assertEqual(nothing.needs_before, nothing.needs_after)
        self.assertEqual(nothing.satisfaction_before, nothing.satisfaction_after)


class TestSleepGate(HeadlessFixture):
    def setUp(self):
        super().setUp()
        self.action.return_value = {"chosen_action": "Go to bed and sleep"}
        self.world_summary["time"]["time_of_day"] = "night"
        self.person.maslow_needs.needs["sleep"].satisfaction = 60.0
        self.context["sleep_config"] = RhythmConfig()

    def test_sleep_at_night_is_not_an_instant_refill(self):
        health_before = self.person.maslow_needs.get_need_satisfaction("health")
        result = self.run_iteration()
        self.assertTrue(result["fell_asleep"])
        self.assertEqual(result["matched_action"], "sleep")
        self.assertLessEqual(self.person.maslow_needs.get_need_satisfaction("sleep"), 60.0)
        self.assertLessEqual(self.person.maslow_needs.get_need_satisfaction("health"), health_before)

    def test_daytime_sleep_is_a_nap_as_before(self):
        self.world_summary["time"]["time_of_day"] = "afternoon"
        result = self.run_iteration()
        self.assertFalse(result["fell_asleep"])
        self.assertEqual(result["matched_action"], "sleep")
        self.assertGreater(self.person.maslow_needs.get_need_satisfaction("sleep"), 60.0)

    def test_without_sleep_config_nothing_changes(self):
        del self.context["sleep_config"]
        result = self.run_iteration()
        self.assertFalse(result["fell_asleep"])
        self.assertGreater(self.person.maslow_needs.get_need_satisfaction("sleep"), 60.0)

    def test_low_sleep_need_during_the_day_uses_the_pre_action_value(self):
        self.world_summary["time"]["time_of_day"] = "afternoon"
        self.person.maslow_needs.needs["sleep"].satisfaction = 29.9
        result = self.run_iteration()
        self.assertTrue(result["fell_asleep"])
        self.assertLessEqual(self.person.maslow_needs.get_need_satisfaction("sleep"), 29.9)

    def test_disabling_sleep_keeps_the_instant_action_effect(self):
        self.context["sleep_config"] = RhythmConfig(sleep_enabled=False)
        result = self.run_iteration()
        self.assertFalse(result["fell_asleep"])
        self.assertGreater(self.person.maslow_needs.get_need_satisfaction("sleep"), 60.0)


class TestHeadlessProactive(HeadlessFixture):
    def test_message_goes_to_the_target_with_proactive_type(self):
        user_db = MagicMock()
        user_db.get_user_by_id.return_value = {"id": 7, "display_name": "Ann Lee", "email": "a@x.y"}
        self.context.update(proactive_target=(7, "Ann"), user_db=user_db, user_id=9, display_name="Bob")
        result = self.run_iteration()
        self.check_triggers.assert_called_once_with(self.person, "Ann")
        # Read and written under the account's key; addressed by its name.
        self.assertEqual(self.generate.call_args.kwargs["person_key"], "Ann")
        self.assertEqual(self.generate.call_args.kwargs["display_name"], "Ann Lee")
        user_db.get_user_by_id.assert_called_once_with(7)
        message = self.person.conversations["Ann"].messages[-1]
        self.assertEqual((message.content, message.message_type), ("Still there?", "proactive"))
        self.assertNotIn("Bob", self.person.conversations)
        user_db.store_message.assert_called_once_with(7, "Jenbina", "Still there?", "proactive_message")
        self.assertEqual(self.person.social_cognition.get_or_create_model("Ann").last_proactive_at, self.now)
        self.assertEqual(result["proactive_sent_to"], "Ann")

    def test_no_target_means_no_proactive_check(self):
        self.context.update(display_name="Bob", user_id=9, user_db=MagicMock())
        result = self.run_iteration()
        self.check_triggers.assert_not_called()
        self.generate.assert_not_called()
        self.get_llm.assert_not_called()
        self.context["user_db"].store_message.assert_not_called()
        self.assertIsNone(result["proactive_sent_to"])

    def test_no_trigger_means_no_message(self):
        self.context["proactive_target"] = (7, "Ann")
        self.check_triggers.return_value = None
        result = self.run_iteration()
        self.generate.assert_not_called()
        self.get_llm.assert_not_called()
        self.assertIsNone(result["proactive_sent_to"])

    def test_empty_message_does_not_start_a_cooldown(self):
        self.context["proactive_target"] = (7, "Ann")
        self.generate.return_value = None
        result = self.run_iteration()
        self.assertIsNone(self.person.social_cognition.get_or_create_model("Ann").last_proactive_at)
        self.assertNotIn("Ann", self.person.conversations)
        self.assertIsNone(result["proactive_sent_to"])

    def test_proactive_message_gets_recent_actions_and_world_from_history(self):
        self.context.update(simulation_history=[dict(RECORD)], proactive_target=(7, "Ann"))
        self.run_iteration()
        self.generate.assert_called_once()
        self.assertEqual(self.generate.call_args.kwargs["recent_actions"], ["Walk to Coupa Cafe"])
        self.assertEqual(self.generate.call_args.kwargs["world_context"], "Jenbina's House, evening, Clear skies")
        self.assertEqual(self.person.conversations["Ann"].messages[-1].content, "Still there?")


if __name__ == "__main__":
    unittest.main()


class TestResolveConsequences(unittest.TestCase):
    """The decision's own fields decide; the sentence is read only as a fallback."""

    def resolve(self, **fields):
        from core.simulation_runner import resolve_consequences
        return resolve_consequences({"chosen_action": "Read a book at home", **fields})

    def test_valid_fields_win_over_the_sentence(self):
        result = self.resolve(action_category=" Learn_New_Things ", destination="  jenbina's house ")
        self.assertEqual((result.action_key, result.destination), ("learn_new_things", "Jenbina's House"))
        self.assertFalse(result.key_from_text or result.destination_from_text)
        self.assertEqual(self.resolve(destination="Jenbina\u2019s House").destination, "Jenbina's House")

    def test_none_and_null_are_answers(self):
        for value in ("none", "NONE", None):
            result = self.resolve(action_category=value, destination=value)
            self.assertEqual((result.action_key, result.destination), (None, None), value)
            self.assertFalse(result.key_from_text or result.destination_from_text)
        self.assertIsNone(self.resolve(destination="null").destination)

    def test_absent_or_invalid_fields_fall_back_to_the_sentence(self):
        for fields in ({}, {"action_category": "reading", "destination": "the library"},
                       {"action_category": 3, "destination": ["Coupa Cafe"]}):
            result = self.resolve(**fields)
            self.assertEqual(result.action_key, "find_shelter", fields)       # the keyword table's guess
            self.assertEqual(result.destination, "Jenbina's House", fields)
            self.assertTrue(result.key_from_text and result.destination_from_text)

    def test_each_field_falls_back_on_its_own(self):
        result = self.resolve(action_category="be_creative", destination="Atlantis")
        self.assertEqual((result.action_key, result.destination), ("be_creative", "Jenbina's House"))
        self.assertEqual((result.key_from_text, result.destination_from_text), (False, True))

    def test_single_resolvers_and_odd_input(self):
        from core.simulation_runner import resolve_action_key, resolve_destination, resolve_consequences
        decision = {"chosen_action": "Walk to Coupa Cafe", "action_category": "socialize"}
        self.assertEqual(resolve_action_key(decision), "socialize")
        self.assertEqual(resolve_destination(decision), "Coupa Cafe")
        self.assertIsNone(resolve_consequences({}).action_key)
        self.assertEqual(resolve_consequences("Eat soup").action_key, "eat")

    def test_rooms_of_her_house_bring_her_home(self):
        from core.simulation_runner import _detect_location_from_action
        for text in ("Tidy the living room", "Sit on the porch", "Clean the kitchen"):
            self.assertEqual(_detect_location_from_action(text), "Jenbina's House", text)


class TestStructuredDecisionInTheBeat(HeadlessFixture):
    def test_the_fields_credit_move_and_reach_the_experience(self):
        self.action.return_value = dict(
            ACTION, action_category="be_creative", destination="Filoli Gardens",
            plan_step="defer", goal_ids=["g-abc123"], lesson_ids=[], confidence=0.7,
        )
        with patch("builtins.print") as echo:
            result = self.run_iteration()
        self.assertEqual(result["matched_action"], "be_creative")
        self.assertEqual(self.context["jenbina_location"], "Filoli Gardens")
        experience = self.person.learning_system.experiences[-1]
        self.assertEqual((experience.goal_ids, experience.plan_step, experience.lesson_ids),
                         (["g-abc123"], "defer", []))
        printed = " ".join(str(c.args[0]) for c in echo.call_args_list if c.args)
        self.assertNotIn("No usable", printed)
        self.assertEqual(self.action.call_args.kwargs["destinations"], None)

    def test_a_missing_field_is_logged_and_the_sentence_is_read(self):
        with patch("builtins.print") as echo:
            result = self.run_iteration()       # ACTION has no structured fields
        from core.simulation_runner import match_action_key
        self.assertEqual(result["matched_action"], match_action_key(ACTION["chosen_action"]))
        self.assertEqual(self.context["jenbina_location"], "Coupa Cafe")
        printed = " ".join(str(c.args[0]) for c in echo.call_args_list if c.args)
        self.assertIn("No usable action_category", printed)
        self.assertIn("No usable destination", printed)
        experience = self.person.learning_system.experiences[-1]
        self.assertEqual((experience.goal_ids, experience.plan_step, experience.lesson_ids), (None, None, None))
