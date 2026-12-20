"""Real stakes: what going without food, drink or sleep costs her body."""

import json
import os
import random
import sys
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from core.needs.maslow_needs import (
    COLLAPSE_AFTER_HOURS, DEPRIVATION_DRAIN_MAX_PER_HOUR, DEPRIVATION_DRAIN_PER_HOUR,
    DEPRIVATION_GRACE_HOURS, DEPRIVED, HEALTH_FLOOR, HEALTH_RECOVERY_PER_HOUR, WEAK,
    WEAK_GROWTH_FACTOR, MaslowNeed, MaslowNeedsSystem, _drain_between,
)
from core.person.person import Person

START = datetime(2026, 11, 15, 8, 0)
STEP = timedelta(minutes=15)


def steady():
    """Decay at exactly the nominal rate."""
    return patch("core.needs.maslow_needs.random.uniform", return_value=1.0)


def fresh(at=START):
    needs = MaslowNeedsSystem()
    needs.last_comprehensive_update = at
    for need in needs.needs.values():
        need.last_updated = at
    return needs


def live(needs, hours, start=START, each=None, skip=()):
    """Advance ``needs`` in 15-minute steps, calling ``each(needs, now)`` first."""
    now = start
    for _ in range(int(hours * 4)):
        now += STEP
        if each is not None:
            each(needs, now)
        needs.update_all_needs(now=now, skip=skip)
    return now


class TestDeprivationClock(unittest.TestCase):
    def test_a_need_starts_counting_when_it_turns_critical(self):
        needs = fresh()
        needs.needs["hunger"].satisfaction = 21.0
        with steady():
            needs.update_all_needs(time_delta=timedelta(hours=1), now=START + timedelta(hours=1))
        # Hunger decays 8 an hour: it crossed 20 after 1/8 hour, so 7/8 of the hour was critical.
        self.assertAlmostEqual(needs.deprivation_hours["hunger"], 0.875)
        with steady():
            needs.update_all_needs(time_delta=timedelta(hours=2), now=START + timedelta(hours=3))
        self.assertAlmostEqual(needs.deprivation_hours["hunger"], 2.875)

    def test_meeting_the_need_resets_its_clock(self):
        needs = fresh()
        needs.needs["hunger"].satisfaction = 5.0
        with steady():
            live(needs, 3)
        self.assertGreater(needs.deprivation_hours["hunger"], 2.9)
        needs.satisfy_need("hunger", 60.0)
        with steady():
            live(needs, 0.25, start=START + timedelta(hours=3))
        self.assertNotIn("hunger", needs.deprivation_hours)

    def test_sleep_at_zero_has_its_own_clock(self):
        needs = fresh()
        needs.needs["sleep"].satisfaction = 0.0
        with steady():
            live(needs, COLLAPSE_AFTER_HOURS - 0.25)
        self.assertFalse(needs.collapsed)
        with steady():
            live(needs, 0.25, start=START + timedelta(hours=COLLAPSE_AFTER_HOURS - 0.25))
        self.assertTrue(needs.collapsed)

    def test_an_interrupted_deprivation_starts_a_new_clock(self):
        needs = fresh()
        needs.needs["hunger"].satisfaction = 5.0
        with steady():
            live(needs, 3)
        self.assertGreater(needs.deprivation_hours["hunger"], 2.9)
        health = needs.get_need_satisfaction("health")
        # An action lifts hunger just above critical; by the next update decay
        # has taken it below again. The old three hours are not carried on.
        needs.needs["hunger"].satisfaction = 21.0
        with steady():
            needs.update_all_needs(time_delta=timedelta(hours=1), now=START + timedelta(hours=4))
        self.assertAlmostEqual(needs.deprivation_hours["hunger"], 0.875)
        # A new grace period: no health drained for this hunger this hour
        # (only the health need's own ordinary decay).
        self.assertGreaterEqual(needs.get_need_satisfaction("health"), health - 2.0 - 1e-9)

    def test_an_interrupted_empty_sleep_starts_a_new_clock(self):
        needs = fresh()
        needs.needs["sleep"].satisfaction = 0.0
        with steady():
            live(needs, COLLAPSE_AFTER_HOURS - 0.25)
        needs.needs["sleep"].satisfaction = 0.5          # a nap lifts it off zero
        with steady():
            needs.update_all_needs(time_delta=STEP, now=START + timedelta(hours=COLLAPSE_AFTER_HOURS))
        self.assertEqual(needs.get_need_satisfaction("sleep"), 0.0)
        self.assertFalse(needs.collapsed)
        self.assertAlmostEqual(needs.sleep_empty_hours, 0.25 - 0.5 / 4.0)

    def test_the_crossing_follows_the_decay_actually_drawn(self):
        # Sleep decays 4 an hour nominally; this hour it fell 20% faster, so
        # from 4.0 it reached zero after 50 minutes, not at the hour's end.
        needs = fresh()
        needs.needs["sleep"].satisfaction = 4.0
        with patch("core.needs.maslow_needs.random.uniform", return_value=1.2):
            needs.update_all_needs(time_delta=timedelta(hours=1), now=START + timedelta(hours=1))
        self.assertEqual(needs.get_need_satisfaction("sleep"), 0.0)
        self.assertAlmostEqual(needs.sleep_empty_hours, 1.0 / 6.0)
        # Hunger from 21 at 0.8 x 8 = 6.4 an hour: below 20 after 1/6.4 hour.
        needs = fresh()
        needs.needs["hunger"].satisfaction = 21.0
        with patch("core.needs.maslow_needs.random.uniform", return_value=0.8):
            needs.update_all_needs(time_delta=timedelta(hours=1), now=START + timedelta(hours=1))
        self.assertAlmostEqual(needs.deprivation_hours["hunger"], 1.0 - 1.0 / 6.4)

    def test_a_skipped_need_is_judged_by_the_value_it_has(self):
        """A need a real world's body owns keeps its value and its clock follows it."""
        needs = fresh()
        needs.needs["hunger"].satisfaction = 10.0
        with steady():
            needs.update_all_needs(time_delta=timedelta(hours=1), now=START + timedelta(hours=1),
                                   skip=("hunger",))
        self.assertEqual(needs.needs["hunger"].satisfaction, 10.0)
        self.assertAlmostEqual(needs.deprivation_hours["hunger"], 1.0)


class TestHealthCost(unittest.TestCase):
    def test_nothing_is_taken_within_the_grace_period(self):
        needs = fresh()
        needs.needs["hunger"].satisfaction = 5.0
        with steady():
            live(needs, DEPRIVATION_GRACE_HOURS)
        self.assertAlmostEqual(needs.needs["health"].satisfaction, 100 - 2 * DEPRIVATION_GRACE_HOURS)
        self.assertEqual(needs.health_debt, 0.0)
        self.assertEqual(needs.body_conditions(), [])

    def test_past_grace_health_drains_faster_the_longer_it_lasts(self):
        needs = fresh()
        needs.needs["hunger"].satisfaction = 0.0
        with steady():
            live(needs, DEPRIVATION_GRACE_HOURS + 1)
        first_hour = needs.health_debt
        self.assertAlmostEqual(first_hour, _drain_between(0, 1))
        self.assertGreaterEqual(first_hour, DEPRIVATION_DRAIN_PER_HOUR)
        with steady():
            live(needs, 1, start=START + timedelta(hours=DEPRIVATION_GRACE_HOURS + 1))
        self.assertGreater(needs.health_debt - first_hour, first_hour)

    def test_more_deprived_needs_cost_more(self):
        one, two = fresh(), fresh()
        one.needs["hunger"].satisfaction = 0.0
        two.needs["hunger"].satisfaction = two.needs["thirst"].satisfaction = 0.0
        with steady():
            live(one, 5)
            live(two, 5)
        self.assertAlmostEqual(two.health_debt, 2 * one.health_debt)

    def test_the_rate_is_capped(self):
        self.assertAlmostEqual(_drain_between(100, 101), DEPRIVATION_DRAIN_MAX_PER_HOUR)

    def test_health_never_falls_below_the_floor(self):
        needs = fresh()
        for name in ("hunger", "thirst", "sleep"):
            needs.needs[name].satisfaction = 0.0
        with steady():
            live(needs, 72)
        self.assertEqual(needs.needs["health"].satisfaction, HEALTH_FLOOR)
        self.assertTrue(needs.is_weak)

    def test_recovery_repays_only_what_deprivation_took(self):
        needs = fresh()
        needs.needs["hunger"].satisfaction = 0.0
        with steady():
            end = live(needs, 6)
        debt = needs.health_debt
        self.assertGreater(debt, 0)
        needs.satisfy_need("hunger", 100.0)
        health = needs.needs["health"].satisfaction
        with steady():
            live(needs, 1, start=end)
        # One hour of ordinary decay (2) and one hour of recovery.
        self.assertAlmostEqual(needs.needs["health"].satisfaction,
                               health - 2.0 + min(debt, HEALTH_RECOVERY_PER_HOUR))
        with steady():
            live(needs, 24, start=end + timedelta(hours=1),
                 each=lambda n, now: [n.needs[k].satisfy(100.0) for k in ("hunger", "thirst", "sleep")])
        self.assertEqual(needs.health_debt, 0.0)

    def test_a_skipped_health_is_never_touched(self):
        needs = fresh()
        needs.needs["hunger"].satisfaction = 0.0
        needs.needs["health"].satisfaction = 50.0
        with steady():
            live(needs, 10, skip=("health",))
        self.assertEqual(needs.needs["health"].satisfaction, 50.0)
        self.assertEqual(needs.health_debt, 0.0)


class TestWeakness(unittest.TestCase):
    def test_growth_factor_follows_health(self):
        needs = fresh()
        self.assertEqual(needs.growth_factor, 1.0)
        needs.needs["health"].satisfaction = 19.0
        self.assertTrue(needs.is_weak)
        self.assertEqual(needs.growth_factor, WEAK_GROWTH_FACTOR)

    def test_gains_above_safety_are_dampened_while_weak(self):
        needs = fresh()
        needs.needs["health"].satisfaction = 10.0
        needs.needs["friendship"].satisfaction = 10.0
        needs.needs["security"].satisfaction = 10.0
        needs.needs["hunger"].satisfaction = 10.0
        self.assertAlmostEqual(needs.satisfy_need("friendship", 20.0), 20.0 * WEAK_GROWTH_FACTOR)
        self.assertAlmostEqual(needs.satisfy_need("security", 20.0), 20.0)
        self.assertAlmostEqual(needs.satisfy_need("hunger", 20.0), 20.0)

    def test_losses_are_not_dampened(self):
        needs = fresh()
        needs.needs["health"].satisfaction = 10.0
        before = needs.needs["meaning"].satisfaction
        needs.satisfy_need("meaning", -5.0)
        self.assertAlmostEqual(needs.needs["meaning"].satisfaction, before - 5.0)


class TestBodyChangesAndLine(unittest.TestCase):
    def test_each_change_is_reported_once(self):
        needs = fresh()
        needs.needs["hunger"].satisfaction = 0.0
        with steady():
            end = live(needs, DEPRIVATION_GRACE_HOURS + 0.25)
        self.assertEqual(needs.take_body_changes(), [(DEPRIVED, True)])
        self.assertEqual(needs.take_body_changes(), [])
        needs.needs["health"].satisfaction = 15.0
        self.assertEqual(needs.take_body_changes(), [(WEAK, True)])
        needs.satisfy_need("hunger", 100.0)
        needs.needs["health"].satisfaction = 60.0
        with steady():
            live(needs, 0.25, start=end)
        self.assertEqual(sorted(needs.take_body_changes()), [(DEPRIVED, False), (WEAK, False)])

    def test_the_line_is_empty_for_a_body_that_is_fine(self):
        self.assertEqual(fresh().body_state_line(), "")

    def test_the_line_says_plainly_what_is_wrong(self):
        needs = fresh()
        needs.needs["hunger"].satisfaction = 0.0
        with steady():
            live(needs, 9)
        line = needs.body_state_line()
        self.assertIn("badly hungry for 9 hours", line)
        self.assertIn("wearing down my health", line)
        needs.needs["health"].satisfaction = 10.0
        self.assertIn("I feel weak", needs.body_state_line())


class TestSerialisation(unittest.TestCase):
    def test_state_saved_before_real_stakes_loads_with_defaults(self):
        old = fresh().to_dict()
        for key in ("deprivation_hours", "sleep_empty_hours", "health_debt", "reported_conditions"):
            old.pop(key)
        restored = MaslowNeedsSystem.from_dict(json.loads(json.dumps(old)))
        self.assertEqual(restored.deprivation_hours, {})
        self.assertEqual(restored.sleep_empty_hours, 0.0)
        self.assertEqual(restored.health_debt, 0.0)
        self.assertEqual(restored.reported_conditions, [])
        self.assertEqual(restored.growth_factor, 1.0)

    def test_an_old_person_loads_unchanged(self):
        person = Person()
        data = json.loads(person.serialize())
        for key in ("deprivation_hours", "sleep_empty_hours", "health_debt", "reported_conditions"):
            data["maslow_needs"].pop(key)
        restored = Person.deserialize(json.dumps(data))
        self.assertEqual(restored.get_needs_snapshot(), person.get_needs_snapshot())

    def test_the_new_state_round_trips(self):
        needs = fresh()
        needs.needs["sleep"].satisfaction = 0.0
        needs.needs["hunger"].satisfaction = 0.0
        with steady():
            live(needs, 5)
        needs.take_body_changes()
        restored = MaslowNeedsSystem.from_dict(json.loads(json.dumps(needs.to_dict())))
        self.assertEqual(restored.deprivation_hours, needs.deprivation_hours)
        self.assertEqual(restored.sleep_empty_hours, needs.sleep_empty_hours)
        self.assertEqual(restored.health_debt, needs.health_debt)
        self.assertEqual(restored.reported_conditions, [DEPRIVED])
        self.assertTrue(restored.collapsed)


class TestAWellFedDay(unittest.TestCase):
    def test_a_being_whose_needs_are_met_behaves_exactly_as_before(self):
        """Over a simulated day of meals, drinks and rest, every need moves as
        plain decay and the same gains would move it: the new rules never act."""
        def care(needs, now):
            if now.minute == 0 and now.hour % 4 == 0:
                for name in ("hunger", "thirst", "sleep", "shelter", "health"):
                    needs.satisfy_need(name, 60.0)
                needs.satisfy_need("friendship", 10.0)

        new = fresh()
        random.seed(7)
        live(new, 24, each=care)

        # The same day by the plain rules: each need decays on its own.
        old = {name: MaslowNeed(n.name, n.category, n.level, satisfaction=n.satisfaction,
                                decay_rate=n.decay_rate, importance=n.importance,
                                growth_rate=n.growth_rate, max_satisfaction=n.max_satisfaction)
               for name, n in fresh().needs.items()}
        random.seed(7)
        now = START
        for _ in range(24 * 4):
            now += STEP
            if now.minute == 0 and now.hour % 4 == 0:
                for name in ("hunger", "thirst", "sleep", "shelter", "health"):
                    old[name].satisfy(60.0)
                old["friendship"].satisfy(10.0)
            for need in old.values():
                need.update(STEP, now=now)

        self.assertEqual({k: v.satisfaction for k, v in new.needs.items()},
                         {k: v.satisfaction for k, v in old.items()})
        self.assertEqual(new.deprivation_hours, {})
        self.assertEqual(new.health_debt, 0.0)
        self.assertEqual(new.take_body_changes(), [])
        self.assertEqual(new.body_state_line(), "")


class TestNapCredit(unittest.TestCase):
    def test_a_nap_is_worth_one_beat_of_real_sleep(self):
        from core.heartbeat.rhythm import RhythmConfig
        from core.needs.maslow_decision_chain import create_maslow_action_executor, nap_sleep_credit
        config = RhythmConfig()
        per_beat = config.sleep_recovery_per_hour * config.beat_interval.total_seconds() / 3600
        self.assertAlmostEqual(nap_sleep_credit(), per_beat)
        self.assertAlmostEqual(nap_sleep_credit(config), per_beat)
        for action in ("sleep", "rest"):
            needs = fresh()
            needs.needs["sleep"].satisfaction = 40.0
            result = create_maslow_action_executor(needs, config)(action)
            self.assertAlmostEqual(result["satisfied_needs"]["sleep"], per_beat)

    def test_the_credit_follows_the_configured_beat(self):
        from core.heartbeat.rhythm import RhythmConfig
        from core.needs.maslow_decision_chain import nap_sleep_credit
        hourly = RhythmConfig(beat_interval=timedelta(hours=1))
        self.assertAlmostEqual(nap_sleep_credit(hourly), hourly.sleep_recovery_per_hour)


class TestANeglectedDay(unittest.TestCase):
    def test_a_day_without_food_or_sleep_leaves_her_low_not_at_the_floor(self):
        needs = fresh()
        with steady():
            live(needs, 24, each=lambda n, now: n.needs["thirst"].satisfy(100.0))
        health = needs.needs["health"]
        self.assertTrue(health.is_low())
        self.assertFalse(health.is_critical())
        self.assertGreater(health.satisfaction, HEALTH_FLOOR)


if __name__ == "__main__":
    unittest.main()
