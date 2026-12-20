"""Tests for core/cognition/action_decision_chain.py."""

import json
import unittest
from unittest.mock import MagicMock, patch

from core.cognition.action_decision_chain import (
    _invoke_and_parse,
    create_action_decision_chain,
    ASSESS_PROMPT,
    DELIBERATE_PROMPT,
    DECIDE_PROMPT,
)


def _make_mock_llm(response_content: str = "{}"):
    mock = MagicMock()
    mock.invoke.return_value = MagicMock(content=response_content)
    return mock


class TestStripControlCharacters(unittest.TestCase):
    def test_c0_and_del_go_and_normal_whitespace_and_letters_stay(self):
        from core.cognition.action_decision_chain import strip_control_characters
        self.assertEqual(strip_control_characters("caf\u0000e9 and morning\u0014open\u007f"),
                         "cafe9 and morningopen")
        self.assertEqual(strip_control_characters("a\tb\nc\rd é ☕"), "a\tb\nc\rd é ☕")
        self.assertEqual(strip_control_characters("\x01\x08\x0b\x0c\x0e\x1f"), "")
        self.assertIsNone(strip_control_characters(None))
        self.assertEqual(strip_control_characters(3), 3)


class TestPromptTemplates(unittest.TestCase):
    """Tests for the prompt template definitions."""

    def test_assess_prompt_has_required_variables(self):
        expected_vars = {
            "needs_text", "overall_satisfaction", "emotional_state", "world_state_info",
            "current_plan_step", "learned_lessons", "current_goals",
            "working_memory", "inner_monologue", "self_narrative",
            "curiosity_context", "recent_actions", "self_reflection", "remembered",
        }
        self.assertEqual(set(ASSESS_PROMPT.input_variables), expected_vars)

    def test_deliberate_prompt_has_required_variables(self):
        expected = {"assessment", "actions", "descriptions"}
        self.assertEqual(set(DELIBERATE_PROMPT.input_variables), expected)

    def test_decide_prompt_has_required_variables(self):
        expected = {"assessment", "deliberation", "current_plan_step", "current_goals",
                    "learned_lessons", "action_categories", "destinations",
                    "prediction_record", "need_names", "needs_text"}
        self.assertEqual(set(DECIDE_PROMPT.input_variables), expected)


class TestInvokeAndParse(unittest.TestCase):
    """Tests for the _invoke_and_parse helper."""

    def test_parses_valid_json_from_llm(self):
        llm = _make_mock_llm('{"key": "value"}')
        result = _invoke_and_parse(llm, "prompt text")
        self.assertEqual(result, {"key": "value"})

    @patch("core.cognition.action_decision_chain.fix_llm_json")
    def test_calls_fix_llm_json(self, mock_fix):
        llm = _make_mock_llm("broken json")
        mock_fix.return_value = {"fixed": True}
        result = _invoke_and_parse(llm, "prompt text")
        mock_fix.assert_called_once()
        self.assertEqual(result, {"fixed": True})

    @patch("core.cognition.action_decision_chain.fix_llm_json")
    def test_handles_string_response_from_fix(self, mock_fix):
        llm = _make_mock_llm("raw text")
        mock_fix.return_value = '{"parsed": true}'
        result = _invoke_and_parse(llm, "prompt text")
        self.assertEqual(result, {"parsed": True})

    def test_handles_response_without_content_attr(self):
        llm = MagicMock()
        # Return something without .content — will fall through to str()
        llm.invoke.return_value = "plain string response"
        with patch("core.cognition.action_decision_chain.fix_llm_json") as mock_fix:
            mock_fix.return_value = {"result": "ok"}
            result = _invoke_and_parse(llm, "prompt")
            self.assertEqual(result, {"result": "ok"})


class TestCreateActionDecisionChain(unittest.TestCase):
    """Tests for create_action_decision_chain."""

    def test_returns_callable(self):
        llm = _make_mock_llm()
        chain_fn = create_action_decision_chain(llm)
        self.assertTrue(callable(chain_fn))



class TestMalformedWorldDescription(unittest.TestCase):
    def test_chain_survives_an_unparseable_world_description(self):
        import json
        from core.person.person import Person

        step_outputs = [
            json.dumps({"pressing_needs": [], "conflicts": []}),
            json.dumps({"candidates": [{"action": "rest"}]}),
            json.dumps({"chosen_action": "rest", "reasoning": "tired"}),
        ]
        llm = MagicMock()
        llm.invoke.side_effect = [MagicMock(content=text) for text in step_outputs]

        def parse_or_error(broken_json, llm_json_mode):
            try:
                return json.loads(broken_json)
            except json.JSONDecodeError:
                return {"error": "Failed to parse JSON", "original": broken_json}

        with patch("core.cognition.action_decision_chain.fix_llm_json", side_effect=parse_or_error), \
                patch("builtins.print") as echo:
            decision = create_action_decision_chain(llm)(Person(), "The cafe hums. (not JSON)", llm, None)
        self.assertEqual(decision["chosen_action"], "rest")
        self.assertEqual(len(decision["reasoning_trace"]), 3)
        printed = " ".join(str(c.args[0]) for c in echo.call_args_list if c.args)
        self.assertIn("world description", printed.lower())   # the degraded run leaves a trace

    def test_missing_world_description_is_not_sent_for_repair(self):
        import json
        from core.person.person import Person

        step_outputs = [
            json.dumps({"pressing_needs": []}),
            json.dumps({"candidates": []}),
            json.dumps({"chosen_action": "rest", "reasoning": "tired"}),
        ]
        llm = MagicMock()
        llm.invoke.side_effect = [MagicMock(content=text) for text in step_outputs]
        with patch("core.cognition.action_decision_chain.fix_llm_json", side_effect=lambda broken_json, llm_json_mode: json.loads(broken_json)) as fixer:
            decision = create_action_decision_chain(llm)(Person(), None, llm, None)
        self.assertEqual(decision["chosen_action"], "rest")
        self.assertNotIn(None, [c.kwargs.get("broken_json") for c in fixer.call_args_list])
        self.assertNotIn("", [c.kwargs.get("broken_json") for c in fixer.call_args_list])


class TestSelfReflectionInTheAssessment(unittest.TestCase):
    def _run(self, **kwargs):
        import json
        from core.person.person import Person

        step_outputs = [
            json.dumps({"pressing_needs": []}),
            json.dumps({"candidates": []}),
            json.dumps({"chosen_action": "rest", "reasoning": "tired"}),
        ]
        llm = MagicMock()
        llm.invoke.side_effect = [MagicMock(content=text) for text in step_outputs]
        create_action_decision_chain(llm)(Person(), None, llm, None, **kwargs)
        return llm.invoke.call_args_list[0].args[0]

    def test_last_reflection_reaches_the_assess_step(self):
        prompt = self._run(self_reflection="I keep picking rest; try something social.")
        self.assertIn("What I noticed about my own thinking last time:\n"
                      "I keep picking rest; try something social.", prompt)

    def test_without_a_reflection_the_section_says_so(self):
        self.assertIn("What I noticed about my own thinking last time:\nNothing noted yet.", self._run())

    def test_a_long_reflection_is_cut_short(self):
        from core.cognition.action_decision_chain import SELF_REFLECTION_LIMIT
        prompt = self._run(self_reflection="x" * 5000)
        section = prompt.split("What I noticed about my own thinking last time:\n", 1)[1].split("\n", 1)[0]
        self.assertEqual(len(section), SELF_REFLECTION_LIMIT)
        self.assertTrue(section.endswith("…"))


class TestStructuredDecision(unittest.TestCase):
    """The decide step is asked for structure next to the sentence."""

    def _decide_prompt(self, person=None, **kwargs):
        from core.person.person import Person
        step_outputs = [json.dumps({"pressing_needs": []}), json.dumps({"candidates": []}),
                        json.dumps({"chosen_action": "rest", "action_category": "rest"})]
        llm = MagicMock()
        llm.invoke.side_effect = [MagicMock(content=text) for text in step_outputs]
        decision = create_action_decision_chain(llm)(person or Person(), None, llm, None, **kwargs)
        self.assertEqual(decision["action_category"], "rest")
        return llm.invoke.call_args_list[2].args[0]

    def test_every_executor_key_and_place_is_offered(self):
        from core.environment.location_system import known_location_names
        from core.needs.maslow_decision_chain import ACTION_KEYS, ACTION_MEANINGS
        self.assertEqual(set(ACTION_MEANINGS), set(ACTION_KEYS))
        prompt = self._decide_prompt()
        for key in ACTION_KEYS:
            self.assertIn(f"- {key}: ", prompt)
        self.assertIn("Places: " + "; ".join(known_location_names()), prompt)
        for field in ("action_category", "destination", "plan_step", "goal_ids", "lesson_ids", "confidence"):
            self.assertIn(f"- {field}: ", prompt)

    def test_a_world_without_places_says_so(self):
        self.assertIn("Places: none here", self._decide_prompt(destinations=()))

    def test_goal_and_lesson_ids_and_the_plan_step_are_shown(self):
        from core.goals.goal_system import Goal, GoalSystem
        from core.learning.learning_system import LearningSystem, Lesson
        from core.person.person import Person
        from core.planning.planning_system import Plan, PlanningSystem, PlanStep
        person = Person()
        person.goal_system = GoalSystem(MagicMock())
        goal = Goal("Eat well", "short_term", ["hunger"], ["eat"])
        person.goal_system.goals.append(goal)
        person.learning_system = LearningSystem(MagicMock())
        lesson = Lesson("Tea calms me", "action_outcome", "c", "drink tea")
        person.learning_system.lessons.append(lesson)
        person.planning_system = PlanningSystem(MagicMock())
        plan = Plan("Eat well", 0, steps=[PlanStep("Cook", "cook lunch", "fed", status="active")])
        person.planning_system.plans.append(plan)
        prompt = self._decide_prompt(person)
        self.assertIn(f"[{goal.id}] [short_term] Eat well", prompt)
        self.assertIn(f"[{lesson.id}] [action_outcome] Tea calms me", prompt)
        self.assertIn("Suggested action: cook lunch", prompt)

    def test_the_prompt_asks_for_no_more_needs_than_the_parser_keeps(self):
        from core.learning.prediction import MAX_PREDICTED_NEEDS
        prompt = self._decide_prompt()
        line = next(l for l in prompt.splitlines() if l.startswith("- prediction:"))
        self.assertIn(f"at most {MAX_PREDICTED_NEEDS} needs", line)
        self.assertIn("none marked (full)", line)

    def _prompts(self, person):
        step_outputs = [json.dumps({"pressing_needs": []}), json.dumps({"candidates": []}),
                        json.dumps({"chosen_action": "Walk to Jenbina\u0019s House\u0000 at dawn\u007f",
                                    "action_category": "rest"})]
        llm = MagicMock()
        llm.invoke.side_effect = [MagicMock(content=text) for text in step_outputs]
        decision = create_action_decision_chain(llm)(person, None, llm, None)
        return [call.args[0] for call in llm.invoke.call_args_list], decision

    def test_assess_and_decide_show_every_need_by_level(self):
        from core.needs.needs_prompt import format_needs_for_prompt
        from core.person.person import Person
        person = Person()
        person.maslow_needs.needs["confidence"].satisfaction = 33.0
        person.maslow_needs.needs["hunger"].satisfaction = 100.0
        (assess, _, decide), _ = self._prompts(person)
        text = format_needs_for_prompt(person.maslow_needs)
        for prompt in (assess, decide):
            self.assertIn(text.split("\n")[0], prompt)
            self.assertIn("Esteem: self_esteem 50, confidence 33,", prompt)
            self.assertIn("hunger 100 (full)", prompt)
            self.assertIn("Most pressing (lowest first): ", prompt)
        self.assertIn("- Overall satisfaction: ", assess)
        self.assertNotIn("Hunger satisfaction", assess)

    def test_control_characters_are_stripped_from_the_chosen_action(self):
        from core.person.person import Person
        _, decision = self._prompts(Person())
        self.assertEqual(decision["chosen_action"], "Walk to Jenbinas House at dawn")

    def test_a_prediction_is_asked_for_with_her_needs_and_her_record(self):
        from core.learning.learning_system import LearningSystem
        from core.person.person import Person
        prompt = self._decide_prompt()
        self.assertIn('- prediction: what the chosen action_category will do to my needs, not what I hope '
                      'for, {"improves": [at most 3 needs this kind of action raises', prompt)
        self.assertIn('most certain first, none marked (full), [] if nothing will rise, '
                      'names from: hunger, thirst, sleep,', prompt)
        self.assertIn('"chance": 0.0 to 1.0, how likely it is to work as intended}', prompt)
        self.assertIn("How my predictions have turned out: No predictions checked yet.\n", prompt)
        person = Person()
        person.learning_system = LearningSystem(MagicMock())
        person.learning_system.calibration.add(0.9, False)
        record = self._decide_prompt(person).split("How my predictions have turned out: ", 1)[1].split("\n")[0]
        self.assertEqual(record, "of my last 1 predictions 0% came true, while I gave them 90% on average; "
                                 "when I was 70%+ sure, 0 of 1 came true.")


if __name__ == "__main__":
    unittest.main()
