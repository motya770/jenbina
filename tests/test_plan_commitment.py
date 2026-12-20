"""Plans as commitments: structured steps, following and completion judged
from what happened, honest deferral and finishing that counts."""

import json
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

from core.goals.goal_system import Goal, GoalSystem
from core.learning.learning_system import Experience
from core.needs.maslow_decision_chain import ACTION_KEYS
from core.needs.maslow_needs import MaslowNeedsSystem
from core.planning.planning_system import (
    DEFER_REASONS, PLAN_GENERATION_PROMPT, REPLAN_PROMPT, Plan, PlanningSystem, PlanStep, StepEvidence,
    defer_reason, urgent_needs, valid_category, valid_place,
)
from core.simulation_runner import credit_completed_plan, plan_evidence

PLACES = ("Jenbina's House", "Coupa Cafe", "Stanford Shopping Center")


def llm_answering(*answers):
    llm = MagicMock()
    llm.invoke.side_effect = [SimpleNamespace(content=json.dumps(a)) for a in answers]
    return llm


def experience(action="Do something", plan_step=None, before=50.0, after=50.0):
    return Experience(
        action_taken=action, action_reasoning="", needs_before={}, needs_after={}, needs_delta={},
        emotions_before={}, emotions_after={}, emotions_delta={}, world_context={},
        overall_satisfaction_before=before, overall_satisfaction_after=after, plan_step=plan_step,
    )


def structured_plan(*steps, horizon="short_term"):
    plan = Plan("Eat well", 0, goal_horizon=horizon)
    plan.steps = [PlanStep(d, d.lower(), "", action_category=c, destination=p) for d, c, p in steps]
    plan.steps[0].status = "active"
    return plan


def system_with(plan):
    system = PlanningSystem(MagicMock())
    system.plans.append(plan)
    return system


class TestStructuredSteps(unittest.TestCase):
    def test_the_planner_is_told_the_categories_and_places_and_fields_are_checked(self):
        llm = llm_answering({"steps": [
            {"description": "Go to Coupa", "action_hint": "walk to coupa", "expected_outcome": "there",
             "estimated_cycles": 1, "action_category": "none", "destination": " coupa cafe "},
            {"description": "Have lunch", "action_hint": "eat", "expected_outcome": "fed",
             "estimated_cycles": 1, "action_category": "EAT", "destination": None},
            {"description": "Bake", "action_hint": "bake", "expected_outcome": "bread",
             "action_category": "baking", "destination": "the moon"},
        ]})
        system = PlanningSystem(llm)
        plan = system.create_plan("Eat well", 0, {}, {}, {}, [], places=PLACES, goal_horizon="short_term")
        prompt = llm.invoke.call_args.args[0][0].content
        self.assertIn("- eat: a meal or snack", prompt)
        self.assertIn("Places: Jenbina's House; Coupa Cafe", prompt)
        self.assertIn('"action_category"', prompt)
        self.assertEqual([(s.action_category, s.destination) for s in plan.steps],
                         [(None, "Coupa Cafe"), ("eat", None), (None, None)])
        self.assertEqual([s.has_structure for s in plan.steps], [True, True, False])
        self.assertEqual(plan.steps[2].action_hint, "bake")   # the text stays the fallback
        self.assertEqual(plan.goal_horizon, "short_term")

    def test_a_real_world_offers_only_its_own_keys_and_no_places(self):
        llm = llm_answering({"steps": [
            {"description": "Chop wood", "action_hint": "chop", "action_category": "work_on_goals",
             "destination": "Coupa Cafe"},
            {"description": "Paint", "action_hint": "paint", "action_category": "be_creative"},
        ]})
        plan = PlanningSystem(llm).create_plan("Build a hut", 0, {}, {}, {"possible_actions": "Chop wood"}, [],
                                              categories=["rest", "work_on_goals"], places=())
        prompt = llm.invoke.call_args.args[0][0].content
        self.assertIn("Places: none here", prompt)
        self.assertNotIn("- be_creative", prompt)
        self.assertEqual([(s.action_category, s.destination) for s in plan.steps],
                         [("work_on_goals", None), (None, None)])

    def test_validators(self):
        self.assertEqual(valid_category(" Eat ", ACTION_KEYS), "eat")
        self.assertIsNone(valid_category("none", ACTION_KEYS))
        self.assertIsNone(valid_category(3, ACTION_KEYS))
        self.assertEqual(valid_place("coupa  cafe", PLACES), "Coupa Cafe")
        self.assertIsNone(valid_place("null", PLACES))
        self.assertEqual(defer_reason("Urgent need"), "urgent_need")
        self.assertIsNone(defer_reason("because"))
        self.assertEqual(DEFER_REASONS, ("urgent_need", "not_possible", "plan_obsolete"))

    def test_prompts_keep_their_markers_and_ask_for_the_fields(self):
        for template in (PLAN_GENERATION_PROMPT, REPLAN_PROMPT):
            self.assertIn("action_categories", template.input_variables)
            self.assertIn("places", template.input_variables)
            self.assertIn('"destination"', template.template)

    def test_old_saved_plans_load_and_keep_working(self):
        old = {"plans": [{
            "goal_description": "Get food", "goal_id": 0, "current_step_index": 0, "status": "active",
            "times_replanned": 0, "created_at": 1.0, "consecutive_overrides": 1,
            "steps": [{"description": "Walk to store", "action_hint": "walk to store", "expected_outcome": "",
                       "estimated_cycles": 2, "actual_cycles": 0, "status": "active", "failure_reason": ""}],
        }]}
        system = PlanningSystem.from_dict(old, MagicMock())
        plan = system.plans[0]
        self.assertEqual((plan.goal_horizon, plan.suspended, plan.deferrals), (None, False, {}))
        self.assertFalse(plan.steps[0].has_structure)
        # The old rules still apply to a step without structure, evidence or not.
        evidence = StepEvidence(attempted_key="eat", credited_key="eat")
        self.assertEqual(system.evaluate_step(experience("walk to store", None, 50, 51), evidence),
                         "step_completed")
        self.assertEqual(plan.status, "completed")
        again = PlanningSystem.from_dict(system.to_dict(), MagicMock())
        self.assertEqual(again.plans[0].to_dict(), plan.to_dict())

    def test_a_step_saved_with_an_unknown_field_still_loads(self):
        step = PlanStep.from_dict({"description": "d", "action_hint": "h", "expected_outcome": "",
                                   "some_future_field": 1})
        self.assertEqual(step.description, "d")


class TestMalformedStepTexts(unittest.TestCase):
    """A planner answer or a saved step with unusable texts never breaks a beat."""

    def test_a_planner_answer_with_unusable_texts_is_cleaned(self):
        llm = llm_answering({"steps": [
            {"description": "Walk to the store", "action_hint": None, "expected_outcome": None},
            {"description": None, "action_hint": "eat"},
            {"description": "   ", "action_hint": "eat"},
            {"description": 7, "action_hint": "eat"},
            {"description": "Eat", "action_hint": ["eat"], "expected_outcome": 3},
        ]})
        plan = PlanningSystem(llm).create_plan("Eat well", 0, {}, {}, {}, [], places=PLACES)
        self.assertEqual([(s.description, s.action_hint, s.expected_outcome) for s in plan.steps],
                         [("Walk to the store", "Walk to the store", ""), ("Eat", "Eat", "")])

    def test_a_restored_step_with_unusable_texts_cannot_break_a_beat(self):
        saved = {"plans": [{
            "goal_description": "Get food", "goal_id": 0, "current_step_index": 2, "status": "active",
            "steps": [
                {"description": "Done before", "action_hint": "x", "status": "completed"},
                {"description": None, "action_hint": "lost", "status": "completed"},
                {"description": "Walk to store", "action_hint": None, "expected_outcome": None,
                 "status": "active"},
            ],
        }]}
        system = PlanningSystem.from_dict(saved, MagicMock())
        plan = system.plans[0]
        self.assertEqual([s.description for s in plan.steps], ["Done before", "Walk to store"])
        self.assertEqual(plan.current_step_index, 1)
        step = plan.steps[1]
        self.assertEqual((step.action_hint, step.expected_outcome), ("Walk to store", ""))
        self.assertIn("Suggested action: Walk to store", system.format_plan_for_prompt(urgent={}))
        self.assertIn("Walk to store", system.format_intention())
        # The text fallback (no claim, no evidence) reads the hint.
        self.assertEqual(system.evaluate_step(experience("walk to store", None, 50, 51)), "step_completed")

    def test_a_plan_whose_current_step_has_no_text_moves_on_or_fails(self):
        saved = {"goal_description": "Get food", "goal_id": 0, "current_step_index": 0, "status": "active",
                 "steps": [{"description": None, "action_hint": "h", "status": "active"},
                           {"description": "Eat", "action_hint": "eat", "status": "pending"}]}
        plan = Plan.from_dict(saved)
        self.assertEqual((plan.current_step_index, plan.get_current_step().description), (0, "Eat"))
        self.assertEqual(plan.steps[0].status, "active")
        nothing = Plan.from_dict(dict(saved, steps=[{"description": "", "action_hint": None}]))
        self.assertEqual((nothing.steps, nothing.status), ([], "failed"))

    def test_a_step_made_directly_always_has_text(self):
        step = PlanStep("Eat", None, None)
        self.assertEqual((step.action_hint, step.expected_outcome), ("Eat", ""))


class TestFollowingIsCheckedByStructure(unittest.TestCase):
    def test_doing_the_step_completes_it_whatever_the_claim(self):
        plan = structured_plan(("Have lunch", "eat", None), ("Rest", "rest", None))
        system = system_with(plan)
        result = system.evaluate_step(experience(plan_step="defer", before=60, after=40),
                                      StepEvidence("eat", "eat", "Jenbina's House"))
        self.assertEqual(result, "step_completed")          # satisfaction fell: no matter
        self.assertEqual(plan.current_step_index, 1)
        self.assertTrue(system.last_evaluation["followed"])

    def test_a_follow_claim_that_does_not_match_is_not_a_follow(self):
        plan = structured_plan(("Have lunch", "eat", None), ("Rest", "rest", None))
        system = system_with(plan)
        result = system.evaluate_step(experience(plan_step="follow"),
                                      StepEvidence("be_creative", "be_creative", "Jenbina's House",
                                                   defer_reason="urgent_need", urgent={"hunger": 30}))
        self.assertEqual(result, "step_overridden")
        self.assertEqual(plan.consecutive_overrides, 1)
        self.assertEqual(plan.deferrals, {"none": 1})
        self.assertEqual(plan.steps[0].actual_cycles, 0)

    def test_a_movement_step_is_done_when_she_is_there(self):
        plan = structured_plan(("Go to Coupa", None, "Coupa Cafe"), ("Have lunch", "eat", "Coupa Cafe"))
        system = system_with(plan)
        self.assertEqual(system.evaluate_step(experience(), StepEvidence("rest", "rest", "Jenbina's House")),
                         "step_overridden")
        self.assertEqual(system.evaluate_step(experience(), StepEvidence("drink", "drink", "Coupa Cafe")),
                         "step_completed")
        # Category and place both count for the second step.
        self.assertEqual(system.evaluate_step(experience(), StepEvidence("eat", "eat", "Jenbina's House")),
                         "step_overridden")
        self.assertEqual(system.evaluate_step(experience(), StepEvidence("eat", "eat", "Coupa Cafe")),
                         "step_completed")
        self.assertEqual(plan.status, "completed")

    def test_an_attempt_the_world_did_not_credit_is_in_progress_not_done(self):
        plan = structured_plan(("Chop wood", "work_on_goals", None))
        system = system_with(plan)
        self.assertEqual(system.evaluate_step(experience(), StepEvidence("work_on_goals", None, "Forest")),
                         "step_in_progress")
        self.assertEqual((plan.current_step_index, plan.consecutive_overrides), (0, 0))
        self.assertEqual(plan.steps[0].actual_cycles, 1)
        self.assertEqual(system.evaluate_step(experience(), StepEvidence("work_on_goals", "work_on_goals", "Forest")),
                         "step_completed")

    def test_without_evidence_the_claim_decides_as_before(self):
        plan = structured_plan(("Have lunch", "eat", None))
        system = system_with(plan)
        self.assertEqual(system.evaluate_step(experience(plan_step="follow", before=50, after=55)),
                         "step_completed")


class TestHonestDeferral(unittest.TestCase):
    def setUp(self):
        self.plan = structured_plan(("Paint", "be_creative", None), ("Write", "be_creative", None))
        self.system = system_with(self.plan)

    def defer(self, reason, attempted="eat", urgent=None):
        return self.system.evaluate_step(
            experience(plan_step="defer"),
            StepEvidence(attempted, attempted, "Jenbina's House", defer_reason=reason, urgent=urgent or {}))

    def test_a_confirmed_urgent_need_suspends_without_counting(self):
        for _ in range(5):
            self.assertEqual(self.defer("urgent_need", "eat", {"hunger": 30.0}), "step_suspended")
        self.assertTrue(self.plan.suspended)
        self.assertEqual((self.plan.consecutive_overrides, self.plan.interruptions), (0, 5))
        self.assertIsNone(self.system.check_for_replan({}, {}))
        self.assertEqual(self.plan.status, "active")
        # Following the step again resumes it.
        self.system.evaluate_step(experience(), StepEvidence("be_creative", "be_creative", "Jenbina's House"))
        self.assertFalse(self.plan.suspended)
        self.assertEqual(self.plan.current_step_index, 1)

    def test_an_urgent_claim_her_needs_do_not_confirm_counts(self):
        self.assertEqual(self.defer("urgent_need", "eat", {}), "step_overridden")             # nothing urgent
        self.assertEqual(self.defer("urgent_need", "socialize", {"hunger": 30.0}), "step_overridden")  # not served
        self.assertEqual(self.plan.consecutive_overrides, 2)
        self.assertEqual(self.plan.deferrals, {"urgent_need": 2})

    def test_other_reasons_count_and_lead_to_a_replan(self):
        self.system.llm = llm_answering({"steps": [{"description": "Sketch", "action_hint": "sketch",
                                                    "action_category": "be_creative"}]})
        for _ in range(PlanningSystem.OVERRIDE_THRESHOLD):
            self.assertEqual(self.defer("not_possible"), "step_overridden")
        new = self.system.check_for_replan({}, {})
        self.assertIsNotNone(new)
        self.assertIn("repeatedly set aside", self.system.llm.invoke.call_args.args[0][0].content)

    def test_an_obsolete_plan_is_replanned_at_once(self):
        self.system.llm = llm_answering({"steps": [{"description": "Sketch", "action_hint": "sketch"}]})
        self.assertEqual(self.defer("plan_obsolete"), "step_overridden")
        new = self.system.check_for_replan({}, {})
        self.assertIsNotNone(new)
        self.assertEqual(self.plan.status, "replanned")
        self.assertIn("no longer makes sense", self.system.llm.invoke.call_args.args[0][0].content)
        self.assertEqual(new.replan_reason, "")

    def test_a_replan_keeps_the_completed_steps(self):
        self.system.evaluate_step(experience(), StepEvidence("be_creative", "be_creative", "Jenbina's House"))
        self.system.llm = llm_answering({"steps": [{"description": "Sing", "action_hint": "sing",
                                                    "action_category": "be_creative"}]})
        new = self.system.replan(self.plan, "the plan no longer makes sense", {}, {})
        self.assertEqual([(s.description, s.status) for s in new.steps], [("Paint", "completed"), ("Sing", "active")])
        self.assertEqual(new.current_step_index, 1)
        self.assertEqual(new.goal_horizon, "short_term")
        self.assertEqual(self.system.get_current_step(), (new, new.steps[1]))

    def test_an_excused_suspension_never_makes_an_unstructured_step_stuck(self):
        plan = Plan("Get food", 0)
        plan.steps = [PlanStep("Walk to store", "walk to store", "", estimated_cycles=1, status="active")]
        system = system_with(plan)
        urgent = StepEvidence("eat", "eat", "Jenbina's House", defer_reason="urgent_need", urgent={"hunger": 30.0})
        for _ in range(5):
            self.assertEqual(system.evaluate_step(experience("eat soup", "defer"), urgent), "step_suspended")
        self.assertEqual(plan.steps[0].actual_cycles, 0)
        self.assertIsNone(system.check_for_replan({}, {}))
        system.llm.invoke.assert_not_called()
        self.assertEqual(plan.status, "active")
        # A deferral that is not excused still counts, as before.
        system.evaluate_step(experience("eat soup", "defer"),
                             StepEvidence("eat", "eat", "Jenbina's House", defer_reason="not_possible"))
        self.assertEqual(plan.steps[0].actual_cycles, 1)

    def test_urgent_needs_come_from_her_own_needs(self):
        needs = MaslowNeedsSystem()
        for need in needs.needs.values():
            need.satisfaction = 90.0
        self.assertEqual(urgent_needs(needs), {})
        needs.needs["hunger"].satisfaction = 45.0       # physiological and low
        needs.needs["security"].satisfaction = 50.0     # safety, low but not critical
        needs.needs["purpose"].satisfaction = 5.0       # higher needs never interrupt a plan
        self.assertEqual(urgent_needs(needs), {"hunger": 45.0})
        self.assertEqual(urgent_needs(needs, {"hunger": 80.0, "security": 20.0}), {"security": 20.0})
        self.assertEqual(urgent_needs(None), {})


class TestWhatSheIsTold(unittest.TestCase):
    def test_following_is_the_default_without_an_urgent_need(self):
        plan = structured_plan(("Have lunch", "eat", "Coupa Cafe"))
        system = system_with(plan)
        text = system.format_plan_for_prompt(urgent={})
        self.assertIn("Suggested action: have lunch", text)
        self.assertIn("Step category: eat", text)
        self.assertIn("Step place: Coupa Cafe", text)
        self.assertIn("No need is urgent: carrying out this step is what I do now", text)
        urgent = system.format_plan_for_prompt(urgent={"thirst": 30.0, "hunger": 40.0})
        self.assertIn("Urgent needs: thirst 30%, hunger 40%.", urgent)
        plan.suspended = True
        self.assertIn("I resume it now", system.format_plan_for_prompt(urgent={}))
        self.assertIn("unless an urgent need comes first", system.format_plan_for_prompt())
        self.assertEqual(system.format_intention(), "Step: Have lunch (have lunch)\nCategory: eat\nPlace: Coupa Cafe")
        self.assertEqual(PlanningSystem(MagicMock()).format_intention(), "Nothing in particular.")

    def test_the_nearest_horizon_comes_first(self):
        system = PlanningSystem(MagicMock())
        later = structured_plan(("Paint", "be_creative", None), horizon="long_term")
        later.created_at = 1.0
        sooner = structured_plan(("Eat", "eat", None), horizon="short_term")
        sooner.created_at = 2.0
        old = structured_plan(("Rest", "rest", None), horizon=None)
        old.created_at = 0.0
        system.plans = [old, later, sooner]
        self.assertIs(system.get_current_step()[0], sooner)

    def test_the_decide_prompt_asks_for_a_reason(self):
        from core.cognition.action_decision_chain import DECIDE_PROMPT
        self.assertIn("- plan_defer_reason: ", DECIDE_PROMPT.template)
        for reason in DEFER_REASONS:
            self.assertIn(f'"{reason}"', DECIDE_PROMPT.template)

    def test_the_world_narrator_is_told_her_intention(self):
        from core.environment.world_state import create_world_description_system
        from core.environment.world_state import create_comprehensive_world_state
        from core.person.person import Person
        llm = MagicMock()
        llm.invoke.return_value = SimpleNamespace(content="{}")
        describe = create_world_description_system(llm)
        describe(Person(), create_comprehensive_world_state(), intention="Step: Have lunch\nCategory: eat")
        prompt = llm.invoke.call_args.args[0]
        self.assertIn("=== WHAT SHE MEANS TO DO NEXT", prompt)
        self.assertIn("Category: eat", prompt)


class TestEvidenceAndFinishing(unittest.TestCase):
    def test_evidence_in_the_described_world(self):
        evidence = plan_evidence({"plan_defer_reason": "Not possible"}, "eat", None, "Coupa Cafe", {"hunger": 30})
        self.assertEqual((evidence.attempted_key, evidence.credited_key, evidence.location, evidence.defer_reason),
                         ("eat", "eat", "Coupa Cafe", "not_possible"))
        self.assertEqual(evidence.urgent, {"hunger": 30})

    def test_evidence_in_a_real_world_is_what_the_bridge_says(self):
        failed = SimpleNamespace(action=SimpleNamespace(need_key="work_on_goals"), need_key=None)
        evidence = plan_evidence({}, None, failed, "Forest", {})
        self.assertEqual((evidence.attempted_key, evidence.credited_key), ("work_on_goals", None))
        unclear = SimpleNamespace(action=None, need_key=None)
        self.assertIsNone(plan_evidence({"plan_defer_reason": 7}, None, unclear, "Home", {}).attempted_key)

    def test_a_failed_real_world_action_never_completes_an_unstructured_step(self):
        def one_step_plan():
            plan = Plan("Build a hut", 0, goal_horizon="short_term")
            plan.steps = [PlanStep("Chop wood", "chop wood", "", status="active")]   # no structure
            return plan, system_with(plan)

        action = SimpleNamespace(need_key="work_on_goals")
        failed = SimpleNamespace(ok=False, action=action, need_key=None)
        evidence = plan_evidence({"plan_step": "follow"}, None, failed, "Forest", {})
        self.assertIs(evidence.world_ok, False)
        plan, system = one_step_plan()
        # She claims to follow and her satisfaction did not drop, but the bridge says it failed.
        self.assertEqual(system.evaluate_step(experience("chop wood", "follow", 50, 50), evidence),
                         "step_in_progress")
        self.assertEqual((plan.status, plan.current_step_index), ("active", 0))

        done = SimpleNamespace(ok=True, action=action, need_key="work_on_goals")
        plan, system = one_step_plan()
        self.assertEqual(system.evaluate_step(experience("chop wood", "follow", 50, 50),
                                              plan_evidence({}, None, done, "Forest", {})), "step_completed")
        self.assertEqual(plan.status, "completed")

        # The described world reports no outcome: the old rule stands.
        described = plan_evidence({}, None, None, "Jenbina's House", {})
        self.assertIsNone(described.world_ok)
        plan, system = one_step_plan()
        self.assertEqual(system.evaluate_step(experience("chop wood", "follow", 50, 50), described),
                         "step_completed")

    def test_finishing_reaches_a_short_term_goal_and_advances_a_longer_one(self):
        goals = GoalSystem(MagicMock())
        short = Goal("Eat well", "short_term", ["hunger"], [])
        long = Goal("Paint more", "long_term", ["creativity"], [])
        mid = Goal("Make a friend", "mid_term", ["friendship"], [])
        goals.goals = [short, long, mid]
        self.assertIs(credit_completed_plan(Plan("Eat well", 0), goals), short)
        self.assertEqual((short.status, short.progress), ("completed", 1.0))
        credit_completed_plan(Plan("Paint more", 1), goals)
        credit_completed_plan(Plan("Make a friend", 2), goals)
        self.assertEqual((long.status, long.progress, mid.progress), ("active", 0.3, 0.5))
        self.assertIsNone(credit_completed_plan(Plan("Eat well", 0), goals))   # once


class TestTheBeat(unittest.TestCase):
    """A beat in the described world judges the step from what it credited."""

    def run_beat(self, action, plan):
        from unittest.mock import patch
        import core.simulation_runner as hr
        from core.timeline import EventLog
        from tests.test_simulation_runner import build_env
        person, meta, patches = build_env(hr)
        person.planning_system.plans = [plan]
        person.goal_system.goals = [Goal("Eat well", "short_term", ["hunger"], [])]
        log = EventLog()
        context = {"simulation_history": [], "jenbina_location": "Jenbina's House", "debug_iterations": [],
                   "event_log": log}
        with patches, patch.object(hr, "create_meta_cognitive_action_chain", lambda **k: dict(action)), \
                patch.object(hr, "generate_proactive_message", return_value=None), \
                patch.object(hr, "get_llm", return_value=MagicMock()):
            result = hr.run_single_iteration_headless(person, MagicMock(), meta, 0, context)
        return result, [e.title for e in log.recent()], person

    def test_a_step_done_by_structure_finishes_the_plan_and_reaches_the_goal(self):
        plan = structured_plan(("Have lunch at Coupa", "eat", "Coupa Cafe"))
        action = {"chosen_action": "Have lunch at Coupa Cafe", "reasoning": "", "action_category": "eat",
                  "destination": "Coupa Cafe", "plan_step": "defer", "plan_defer_reason": "not_possible"}
        result, titles, person = self.run_beat(action, plan)
        self.assertEqual(result["plan_progress"]["result"], "step_completed")
        self.assertIn("Plan step done: Have lunch at Coupa", titles)
        self.assertIn("Plan finished: Eat well", titles)
        self.assertIn("Goal reached: Eat well", titles)
        self.assertEqual(person.goal_system.goals[0].status, "completed")

    def test_an_unexcused_deferral_is_recorded_as_set_aside(self):
        plan = structured_plan(("Paint", "be_creative", None))
        action = {"chosen_action": "Walk to Coupa Cafe", "reasoning": "", "action_category": "socialize",
                  "destination": "Coupa Cafe", "plan_step": "defer", "plan_defer_reason": "urgent_need"}
        result, titles, _ = self.run_beat(action, plan)
        self.assertEqual(result["plan_progress"]["reason"], "urgent_need")
        self.assertFalse(result["plan_progress"]["excused"])     # socializing serves no urgent need
        self.assertIn("Plan step set aside", titles)


if __name__ == "__main__":
    unittest.main()
