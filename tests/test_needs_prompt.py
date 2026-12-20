"""Tests for her needs as a prompt shows them (core/needs/needs_prompt.py)."""

import os
import sys
import unittest
from unittest.mock import MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core.learning.prediction import full_needs
from core.needs import format_needs_for_prompt, format_pressing_needs, need_ceilings, pressing_needs
from core.needs.maslow_needs import MaslowNeedsSystem
from core.needs.needs_prompt import LEVEL_LABELS


def needs(**values):
    system = MaslowNeedsSystem()
    for name, value in values.items():
        system.needs[name].satisfaction = value
    return system


class TestFormatNeedsForPrompt(unittest.TestCase):
    def test_a_fresh_being(self):
        self.assertEqual(format_needs_for_prompt(MaslowNeedsSystem()), "\n".join([
            "Physiological: hunger 100 (full), thirst 100 (full), sleep 100 (full), shelter 100 (full), "
            "health 100 (full)",
            "Safety: security 100 (full), stability 100 (full), protection 100 (full), order 100 (full)",
            "Social: friendship 70, love 60, belonging 65, social_connection 75",
            "Esteem: self_esteem 50, confidence 45, achievement 40, respect 55",
            "Self-actualization (can grow past 100): personal_growth 30, creativity 25, purpose 20, meaning 15",
            "Most pressing (lowest first): meaning 15, purpose 20, creativity 25",
        ]))

    def test_every_need_appears_once_under_its_level(self):
        system = MaslowNeedsSystem()
        text = format_needs_for_prompt(system)
        for name, need in system.needs.items():
            lines = [l for l in text.splitlines()[:-1] if f" {name} " in f" {l.split(': ', 1)[1]}"]
            self.assertEqual(len(lines), 1, name)
            self.assertTrue(lines[0].startswith(LEVEL_LABELS[need.level]), name)

    def test_values_are_rounded(self):
        text = format_needs_for_prompt(needs(hunger=42.6, love=59.4))
        self.assertIn("hunger 43,", text)
        self.assertIn("love 59,", text)

    def test_full_marking_agrees_with_the_prediction_check(self):
        system = needs(hunger=99.2, thirst=99.0, personal_growth=149.5, creativity=120.0)
        values = {name: need.satisfaction for name, need in system.needs.items()}
        full = set(full_needs(values, need_ceilings(system)))
        text = format_needs_for_prompt(system)
        for name in system.needs:
            marked = f"{name} " in text and any(
                part.startswith(f"{name} ") and part.endswith("(full)")
                for line in text.splitlines()[:-1] for part in line.split(": ", 1)[1].split(", "))
            self.assertEqual(marked, name in full, name)
        self.assertIn("hunger 99 (full)", text)
        self.assertIn("thirst 99,", text)                 # exactly a point of room can still rise
        self.assertIn("personal_growth 150 (full)", text)
        self.assertIn("creativity 120,", text)            # a growth need above 100 is not full

    def test_deterministic(self):
        system = needs(love=20.0, belonging=20.0)
        self.assertEqual(format_needs_for_prompt(system), format_needs_for_prompt(system))


class TestPressingNeeds(unittest.TestCase):
    def test_lowest_first_ties_in_the_systems_order(self):
        system = needs(love=10.0, belonging=10.0, meaning=50.0, purpose=50.0, creativity=50.0,
                       personal_growth=50.0, achievement=60.0)
        self.assertEqual([name for name, _ in pressing_needs(system)], ["love", "belonging", "confidence"])

    def test_urgent_needs_come_first_and_are_marked(self):
        system = needs(sleep=12.0, hunger=42.0)
        urgent = {"sleep": 12.0, "hunger": 42.0}
        self.assertEqual(format_pressing_needs(system, urgent), "sleep 12 (urgent), hunger 42 (urgent), meaning 15")
        many = {name: 10.0 for name in ("hunger", "thirst", "sleep", "shelter")}
        self.assertEqual(len(pressing_needs(needs(**many), many)), 4)    # every urgent need is shown

    def test_full_needs_are_never_pressing(self):
        system = MaslowNeedsSystem()
        for need in system.needs.values():
            need.satisfaction = need.max_satisfaction
        self.assertEqual(format_pressing_needs(system), "none")
        self.assertIn("Most pressing (lowest first): none", format_needs_for_prompt(system))


class TestTheNarratorIsToldHerLowestNeeds(unittest.TestCase):
    def test_pressing_needs_in_the_needs_section(self):
        from core.environment.world_state import WorldState, create_world_description_system
        from core.person.person import Person
        llm = MagicMock()
        llm.invoke.return_value = MagicMock(content="{}")
        person = Person()
        person.maslow_needs.needs["belonging"].satisfaction = 12.4
        create_world_description_system(llm)(person, WorldState())
        prompt = llm.invoke.call_args.args[0]
        section = prompt.split("=== PERSON'S NEEDS", 1)[1].split("===\n", 1)[1].split("\n\n", 1)[0]
        self.assertIn("Hunger: 100.0%  |  Sleep: 100.0%  |  Safety: 100.0%  |  Overall: ", section)
        self.assertIn("Lowest needs (lowest first): belonging 12, meaning 15, purpose 20", section)
        self.assertIn("do NOT describe feelings", prompt)


if __name__ == "__main__":
    unittest.main()
