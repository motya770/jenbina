#!/usr/bin/env python3
"""Tests for Jenbina's Minecraft world. A fake bridge stands in for the Node
process, so nothing here touches the network or a Minecraft server."""

import http.client
import io
import json
import os
import sys
import unittest
import urllib.error
from contextlib import ExitStack
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(os.path.dirname(__file__))

from core.environment.minecraft import (
    MinecraftBridge, MinecraftWorld, WorldUnavailable, build_scene, resolve_action, world_from_env,
)
from core.environment.minecraft.provider import UNCLEAR_CHOICE
from core.environment.minecraft.scene import HOME_PLACE, celsius, place_label, time_of_day
from core.environment.world_state import get_world_state_summary
from core.heartbeat.rhythm import RhythmConfig, Situation
from core.person.person import Person
from core.timeline import EventLog
from core.timeline.events import make_action
from core.ui.rail import env_line_html
from core.ui.timeline import action_details_text
from test_heartbeat_host import HostCase
from test_simulation_runner import ACTION, build_env

NOON = datetime(2026, 11, 17, 12, 0)
MIDNIGHT = datetime(2026, 11, 17, 0, 30)
HOME = [-144, 65, 157]


def observation(**changes):
    base = {
        "position": {"x": -144, "y": 65, "z": 157},
        "biome": "birch_forest", "temperature": 0.6,
        "sky": {"is_day": True, "time_of_day": 2500, "raining": False},
        "health": 20, "food": 20,
        "inventory": {},
        "nearby": {"logs": 0, "stone": False, "water": False, "animals": [], "hostiles": [],
                   "crafting_table": False},
        "craftable": [],
        "sheltered": False,
    }
    for key, value in changes.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            base[key] = {**base[key], **value}
        else:
            base[key] = value
    return base


def labels(obs, home=HOME, can_sleep=False):
    return build_scene(obs, home, NOON, can_sleep).labels


class FakeBridge:
    """Records every call; answers with whatever the test sets."""

    def __init__(self, obs=None):
        self.observation = obs if obs is not None else observation()
        self.result = {"ok": True, "summary": "Chopped wood from the trees. Gained 4 oak logs.",
                       "died": False}
        self.calls = []
        self.fail_start = False
        self.fail_act = False

    def start_session(self):
        self.calls.append("start")
        if self.fail_start:
            raise WorldUnavailable("server is down")
        return self.observation

    def end_session(self):
        self.calls.append("end")

    def act(self, name, args=None, budget_ms=45000):
        self.calls.append(("act", name, dict(args or {})))
        if self.fail_act:
            raise WorldUnavailable("lost the connection")
        result = dict(self.result)
        # Like the bridge: a finished action comes with what the world looks like now.
        result.setdefault("observation", self.observation)
        return result


class TestPlaceAndScene(unittest.TestCase):
    def test_place_is_home_near_home_and_the_biome_elsewhere(self):
        self.assertEqual(place_label(observation(), HOME), HOME_PLACE)
        far = observation(position={"x": -100, "y": 65, "z": 157})
        self.assertEqual(place_label(far, HOME), "Birch forest")
        self.assertEqual(place_label(far, None), "Birch forest")
        self.assertEqual(place_label(observation(biome="unknown"), None), "The wild")

    def test_height_does_not_count_toward_distance_from_home(self):
        deep = observation(position={"x": -144, "y": 20, "z": 157})
        self.assertEqual(place_label(deep, HOME), HOME_PLACE)

    def test_scene_describes_body_inventory_and_surroundings(self):
        obs = observation(
            food=14, inventory={"oak_planks": 12, "wooden_pickaxe": 1},
            nearby={"logs": 5, "water": True, "animals": [{"name": "cow", "distance": 9}]},
        )
        text = " ".join(build_scene(obs, HOME, NOON).descriptions)
        self.assertIn("You are at Home.", text)
        self.assertIn("health 20/20, food 14/20", text)
        self.assertIn("12 oak planks", text)
        self.assertIn("1 wooden pickaxe", text)
        self.assertIn("Trees stand close by.", text)
        self.assertIn("A cow is 9 blocks away.", text)

    def test_scene_says_how_far_home_is_and_when_it_is_dark(self):
        obs = observation(position={"x": -104, "y": 65, "z": 157}, sky={"is_day": False})
        text = " ".join(build_scene(obs, HOME, NOON).descriptions)
        self.assertIn("You are in birch forest. Home is 40 blocks away.", text)
        self.assertIn("It is dark here.", text)

    def test_world_state_reads_like_any_other_world(self):
        scene = build_scene(observation(food=15, health=18), HOME, NOON)
        summary = get_world_state_summary(scene.world_state)
        self.assertEqual(summary["location"]["name"], HOME_PLACE)
        self.assertEqual(summary["time"]["time_of_day"], "afternoon")
        self.assertEqual(summary["weather"]["description"], "clear sky")
        self.assertEqual(summary["weather"]["temperature"], 15.0)
        self.assertEqual(scene.body, {"health": 18, "food": 15})

    def test_time_of_day_is_her_own_clock_not_the_minecraft_sky(self):
        night_sky = observation(sky={"is_day": False})
        scene = build_scene(night_sky, HOME, NOON)
        self.assertEqual(scene.world_state.time_data.time_of_day, "afternoon")
        self.assertEqual(scene.world_state.weather_data.description, "dark sky")
        self.assertEqual(time_of_day(MIDNIGHT), "night")

    def test_temperature_is_nominal_and_bounded(self):
        self.assertEqual(celsius({"temperature": 0.8}), 20.0)
        self.assertEqual(celsius({"temperature": 2.0}), 40.0)
        self.assertEqual(celsius({"temperature": -0.7}), -15.0)
        self.assertEqual(celsius({"temperature": None}), 18.0)

    def test_description_data_has_the_shape_the_decision_chain_reads(self):
        scene = build_scene(observation(), HOME, NOON)
        data = scene.description_data()
        self.assertEqual(data["list_of_actions"], scene.labels)
        self.assertEqual(data["list_of_descriptions"], scene.descriptions)


class TestAvailableActions(unittest.TestCase):
    def test_a_bare_world_still_offers_exploring_looking_and_resting(self):
        offered = labels(observation())
        for direction in ("north", "east", "south", "west"):
            self.assertIn(f"Explore to the {direction}", offered)
        self.assertIn("Look around and take in the surroundings", offered)
        self.assertIn("Rest for a while", offered)
        self.assertEqual(len(offered), len(set(offered)))

    def test_eating_needs_food_carried_and_an_empty_enough_stomach(self):
        full = observation(inventory={"beef": 2})
        hungry = observation(inventory={"beef": 2, "cooked_beef": 1}, food=12)
        self.assertNotIn("Eat the beef you are carrying", labels(full))
        self.assertIn("Eat the cooked beef you are carrying", labels(hungry))
        self.assertFalse(any(label.startswith("Eat") for label in labels(observation(food=5))))

    def test_wood_water_and_animals_are_offered_only_when_present(self):
        nothing = labels(observation())
        for label in ("Chop wood from the trees nearby", "Drink from the water nearby"):
            self.assertNotIn(label, nothing)
        offered = labels(observation(nearby={
            "logs": 3, "water": True, "animals": [{"name": "sheep", "distance": 6}]}))
        self.assertIn("Chop wood from the trees nearby", offered)
        self.assertIn("Drink from the water nearby", offered)
        self.assertIn("Hunt the sheep nearby for food", offered)

    def test_at_most_four_crafts_are_offered_best_first(self):
        obs = observation(craftable=["planks", "stick", "crafting_table", "wooden_axe",
                                     "wooden_sword", "stone_pickaxe"])
        crafts = [a for a in build_scene(obs, HOME, NOON).actions if a.name == "craft"]
        self.assertEqual([a.args["item"] for a in crafts],
                         ["stone_pickaxe", "planks", "crafting_table", "stick"])
        self.assertEqual([a.label for a in crafts], [
            "Craft a stone pickaxe", "Turn your logs into planks", "Craft a crafting table", "Craft sticks"])

    def test_mining_needs_a_pickaxe_and_stone(self):
        label = "Mine stone with your pickaxe"
        self.assertNotIn(label, labels(observation(nearby={"stone": True})))
        self.assertNotIn(label, labels(observation(inventory={"wooden_pickaxe": 1})))
        self.assertIn(label, labels(observation(inventory={"wooden_pickaxe": 1}, nearby={"stone": True})))

    def test_walking_home_is_offered_only_far_from_a_known_home(self):
        far = observation(position={"x": -100, "y": 70, "z": 157})
        self.assertNotIn("Walk back home", labels(observation()))
        self.assertNotIn("Walk back home", labels(far, home=None))
        scene = build_scene(far, HOME, NOON)
        action = next(a for a in scene.actions if a.name == "go_home")
        self.assertEqual(action.args, {"x": -144, "y": 65, "z": 157})

    def test_shelter_is_offered_only_when_a_monster_is_near_and_she_is_exposed(self):
        label = "Dig a burrow and shelter in it"
        monster = {"hostiles": [{"name": "zombie", "distance": 10}]}
        self.assertNotIn(label, labels(observation(sky={"is_day": False})))
        self.assertIn(label, labels(observation(nearby=monster)))
        self.assertNotIn(label, labels(observation(nearby=monster, sheltered=True)))

    def test_sleep_is_offered_only_when_the_caller_says_she_can(self):
        label = "Go to sleep for the night"
        self.assertNotIn(label, labels(observation()))
        self.assertIn(label, labels(observation(), can_sleep=True))

    def test_every_action_has_a_need_key_the_executor_knows(self):
        from core.needs.maslow_decision_chain import create_maslow_action_executor
        obs = observation(
            food=10, inventory={"beef": 1, "wooden_pickaxe": 1}, position={"x": -100, "y": 65, "z": 157},
            nearby={"logs": 2, "stone": True, "water": True, "animals": [{"name": "pig", "distance": 4}],
                    "hostiles": [{"name": "zombie", "distance": 9}]},
            craftable=["stick"],
        )
        person = Person()
        executor = create_maslow_action_executor(person.maslow_needs)
        for action in build_scene(obs, HOME, NOON, can_sleep=True).actions:
            with self.subTest(action=action.label):
                self.assertTrue(executor(action.need_key).get("satisfied_needs"))


class TestResolveAction(unittest.TestCase):
    def setUp(self):
        self.actions = build_scene(
            observation(nearby={"logs": 3, "water": True}, craftable=["stick"]), HOME, NOON).actions

    def resolve(self, text):
        action = resolve_action(self.actions, text)
        return action.label if action is not None else None

    def test_exact_label_ignoring_case_and_punctuation(self):
        self.assertEqual(self.resolve("chop wood from the trees nearby."), "Chop wood from the trees nearby")

    def test_label_inside_a_longer_sentence(self):
        self.assertEqual(self.resolve("I will explore to the north, carefully"), "Explore to the north")

    def test_a_shortened_choice_inside_a_label(self):
        self.assertEqual(self.resolve("Drink from the water"), "Drink from the water nearby")

    def test_a_close_paraphrase(self):
        self.assertEqual(self.resolve("Rest for a little while"), "Rest for a while")

    def test_something_the_world_does_not_offer(self):
        self.assertIsNone(self.resolve("Walk to Coupa Cafe for coffee"))
        self.assertIsNone(self.resolve(""))
        self.assertIsNone(self.resolve(None))


class ProviderCase(unittest.TestCase):
    def setUp(self):
        self.bridge = FakeBridge()
        self.now = NOON
        self.world = MinecraftWorld(self.bridge, clock=lambda: self.now)
        self.person = Person()
        self.memory = {}
        self.config = RhythmConfig()


class TestObserve(ProviderCase):
    def test_she_logs_in_looks_and_logs_out(self):
        scene = self.world.observe(self.person, self.memory)
        self.assertEqual(self.bridge.calls, ["start", "end"])
        self.assertEqual(scene.place, HOME_PLACE)

    def test_staying_online_skips_the_logout(self):
        MinecraftWorld(self.bridge, stay_online=True).observe(self.person, self.memory)
        self.assertEqual(self.bridge.calls, ["start"])

    def test_first_observation_becomes_home_and_later_ones_do_not_move_it(self):
        self.world.observe(self.person, self.memory)
        self.assertEqual(self.memory["minecraft"]["home"], HOME)
        self.bridge.observation = observation(position={"x": 5, "y": 70, "z": 5})
        scene = self.world.observe(self.person, self.memory)
        self.assertEqual(self.memory["minecraft"]["home"], HOME)
        self.assertEqual(scene.place, "Birch forest")

    def test_hunger_follows_the_food_bar(self):
        self.bridge.observation = observation(food=5)
        self.world.observe(self.person, self.memory)
        self.assertEqual(self.person.maslow_needs.get_need_satisfaction("hunger"), 25.0)

    def test_an_unreachable_world_raises_and_still_logs_out(self):
        self.bridge.fail_start = True
        with self.assertRaises(WorldUnavailable):
            self.world.observe(self.person, self.memory)
        self.assertEqual(self.bridge.calls, ["start", "end"])
        self.assertEqual(self.memory, {})

    def test_sleep_is_offered_exactly_when_she_would_fall_asleep(self):
        label = "Go to sleep for the night"
        rested = self.person.maslow_needs.needs["sleep"]
        rested.satisfaction = 90.0
        self.assertNotIn(label, self.world.observe(self.person, self.memory, self.config).labels)
        self.assertNotIn(label, self.world.observe(self.person, self.memory, None).labels)
        rested.satisfaction = self.config.low_sleep_need - 1
        self.assertIn(label, self.world.observe(self.person, self.memory, self.config).labels)
        rested.satisfaction = 90.0
        self.now = MIDNIGHT
        self.assertIn(label, self.world.observe(self.person, self.memory, self.config).labels)
        awake = RhythmConfig(sleep_enabled=False)
        self.assertNotIn(label, self.world.observe(self.person, self.memory, awake).labels)


class TestRealStakesInMinecraft(ProviderCase):
    """Her body owns hunger there: its clock follows the food bar and nothing is counted twice."""

    def test_deprivation_follows_the_food_bar_and_costs_health_once(self):
        from core.needs.maslow_needs import DEPRIVATION_GRACE_HOURS, _drain_between
        needs = self.person.maslow_needs
        self.person.suspend_until(NOON)
        self.world.sync_body(self.person, observation(food=2), NOON)
        hours = DEPRIVATION_GRACE_HOURS + 3
        with patch("core.needs.maslow_needs.random.uniform", return_value=1.0):
            for quarter in range(1, int(hours * 4) + 1):
                self.person.update_all_needs(now=NOON + timedelta(minutes=15 * quarter),
                                             skip_needs=self.world.skip_needs)
        self.assertEqual(needs.get_need_satisfaction("hunger"), 10.0)     # the body's value, untouched
        self.assertAlmostEqual(needs.deprivation_hours["hunger"], hours)
        self.assertAlmostEqual(needs.health_debt, _drain_between(0, 3))   # one need, counted once
        self.assertAlmostEqual(needs.get_need_satisfaction("health"), 100 - 2 * hours - needs.health_debt)

        # Once the body has eaten, the clock stops and her health starts to come back.
        later = NOON + timedelta(hours=hours)
        self.world.sync_body(self.person, observation(food=20), later)
        with patch("core.needs.maslow_needs.random.uniform", return_value=1.0):
            self.person.update_all_needs(now=later + timedelta(hours=1), skip_needs=self.world.skip_needs)
        self.assertNotIn("hunger", needs.deprivation_hours)
        self.assertEqual(needs.get_need_satisfaction("hunger"), 100.0)

    def test_her_health_need_is_not_read_from_the_game(self):
        # Only hunger is synced from the body; her health need stays hers, so the
        # deprivation cost to it is not a second copy of the game's own damage.
        self.assertEqual(MinecraftWorld.skip_needs, ("hunger",))


class TestPerform(ProviderCase):
    def setUp(self):
        super().setUp()
        self.bridge.observation = observation(nearby={"logs": 4})
        self.scene = self.world.observe(self.person, self.memory, self.config)
        self.bridge.calls.clear()

    def notes(self):
        return " ".join(note["content"] for note in self.person.working_memory.notes)

    def test_a_successful_action_runs_in_one_short_session(self):
        outcome = self.world.perform(self.scene, "Chop wood from the trees nearby", self.person, self.memory)
        self.assertEqual(self.bridge.calls, ["start", ("act", "gather_wood", {}), "end"])
        self.assertTrue(outcome.ok)
        self.assertEqual(outcome.need_key, "work_on_goals")
        self.assertEqual(outcome.summary, "Chopped wood from the trees. Gained 4 oak logs.")
        self.assertIn("Gained 4 oak logs", self.notes())

    def test_the_host_may_answer_chat_only_while_she_waits_for_the_bridge(self):
        from contextlib import contextmanager

        @contextmanager
        def waiting():
            self.bridge.calls.append("wait begins")
            notes_before = len(self.person.working_memory.notes)
            yield
            # Nothing of hers changed while the mind lock was let go.
            self.assertEqual(len(self.person.working_memory.notes), notes_before)
            self.bridge.calls.append("wait ends")

        self.world.perform(self.scene, "Chop wood from the trees nearby", self.person, self.memory,
                           waiting=waiting)
        self.assertEqual(self.bridge.calls, [
            "wait begins", "start", ("act", "gather_wood", {}), "end", "wait ends"])
        self.assertIn("Gained 4 oak logs", self.notes())
        self.bridge.calls.clear()
        self.world.observe(self.person, self.memory, self.config, waiting=waiting)
        self.assertEqual(self.bridge.calls, ["wait begins", "start", "end", "wait ends"])

    def test_action_arguments_reach_the_bridge(self):
        self.world.perform(self.scene, "Explore to the east", self.person, self.memory)
        self.assertIn(("act", "explore", {"direction": "east"}), self.bridge.calls)

    def test_a_failed_action_earns_nothing(self):
        self.bridge.result = {"ok": False, "summary": "Could not reach any wood.", "died": False}
        outcome = self.world.perform(self.scene, "Chop wood from the trees nearby", self.person, self.memory)
        self.assertFalse(outcome.ok)
        self.assertIsNone(outcome.need_key)
        self.assertIn("Could not reach any wood.", self.notes())

    def test_a_choice_the_world_does_not_offer_is_not_sent(self):
        outcome = self.world.perform(self.scene, "Walk to Coupa Cafe", self.person, self.memory)
        self.assertEqual(self.bridge.calls, [])
        self.assertFalse(outcome.ok)
        self.assertIsNone(outcome.need_key)
        self.assertEqual(outcome.summary, UNCLEAR_CHOICE)
        self.assertEqual(outcome.place, HOME_PLACE)

    def test_choosing_sleep_sends_nothing_to_the_world(self):
        # Her host logs her out when she really falls asleep, with her mind free.
        self.now = MIDNIGHT
        scene = self.world.observe(self.person, self.memory, self.config)
        self.bridge.calls.clear()
        outcome = self.world.perform(scene, "Go to sleep for the night", self.person, self.memory)
        self.assertEqual(self.bridge.calls, [])
        self.assertTrue(outcome.ok)
        self.assertEqual(outcome.need_key, "sleep")
        self.assertFalse(outcome.unseen)

    def test_an_action_that_ran_out_of_time_reports_nothing_she_did_not_see(self):
        self.bridge.result = {"ok": False, "summary": "Ran out of time trying to explore, and left the world.",
                              "died": False, "timed_out": True, "observation": None}
        hunger = self.person.maslow_needs.needs["hunger"]
        hunger.satisfaction = 33.0
        outcome = self.world.perform(self.scene, "Explore to the east", self.person, self.memory)
        self.assertFalse(outcome.ok)
        self.assertIsNone(outcome.need_key)
        # Not the snapshot from before the action dressed up as the result.
        self.assertIsNone(outcome.observation)
        self.assertTrue(outcome.unseen)
        self.assertEqual(outcome.place, self.scene.place)
        self.assertEqual(hunger.satisfaction, 33.0)

    def test_an_answer_without_an_observation_is_never_a_success(self):
        self.bridge.result = {"ok": True, "summary": "Chopped wood.", "died": False, "observation": None}
        outcome = self.world.perform(self.scene, "Chop wood from the trees nearby", self.person, self.memory)
        self.assertFalse(outcome.ok)
        self.assertIsNone(outcome.need_key)

    def test_losing_the_world_mid_action_is_marked_as_unseen(self):
        self.bridge.fail_act = True
        outcome = self.world.perform(self.scene, "Chop wood from the trees nearby", self.person, self.memory)
        self.assertFalse(outcome.ok)
        self.assertTrue(outcome.unseen)
        self.assertIsNone(outcome.observation)

    def test_a_seen_result_is_not_marked_unseen(self):
        outcome = self.world.perform(self.scene, "Chop wood from the trees nearby", self.person, self.memory)
        self.assertFalse(outcome.unseen)
        self.assertEqual(outcome.observation, self.bridge.observation)

    def test_close_always_logs_her_out_and_never_raises(self):
        world = MinecraftWorld(self.bridge, stay_online=True)
        world.close()
        self.assertEqual(self.bridge.calls, ["end"])
        self.bridge.end_session = MagicMock(side_effect=RuntimeError("bridge exploded"))
        world.close()

    def test_scene_after_describes_where_she_ended_up(self):
        after = self.world.scene_after(
            observation(food=8, health=9, biome="plains", position={"x": -90, "y": 65, "z": 157}), self.memory)
        self.assertEqual(after.place, "Plains")
        self.assertEqual(after.body, {"health": 9, "food": 8})

    def test_losing_the_world_mid_action_is_a_failed_outcome_not_an_error(self):
        self.bridge.fail_act = True
        outcome = self.world.perform(self.scene, "Rest for a while", self.person, self.memory)
        self.assertFalse(outcome.ok)
        self.assertIsNone(outcome.need_key)
        self.assertEqual(self.bridge.calls[-1], "end")

    def test_dying_costs_security_is_counted_and_earns_nothing(self):
        security = self.person.maslow_needs.needs["security"]
        security.satisfaction = 80.0
        self.bridge.result = {"ok": False, "summary": "Died and woke up again at the spawn point.",
                              "died": True, "observation": observation(position={"x": 0, "y": 80, "z": 0})}
        outcome = self.world.perform(self.scene, "Rest for a while", self.person, self.memory)
        self.assertTrue(outcome.died)
        self.assertIsNone(outcome.need_key)
        self.assertEqual(security.satisfaction, 50.0)
        self.assertEqual(self.memory["minecraft"]["deaths"], 1)
        self.assertEqual(outcome.place, "Birch forest")
        self.assertIn("I died in the world", self.notes())

    def test_the_body_and_place_come_from_the_observation_after_the_action(self):
        self.bridge.result = {"ok": True, "summary": "Walked 40 blocks east.", "died": False,
                              "observation": observation(food=8, biome="plains",
                                                         position={"x": -104, "y": 65, "z": 157})}
        outcome = self.world.perform(self.scene, "Explore to the east", self.person, self.memory)
        self.assertEqual(outcome.place, "Plains")
        self.assertEqual(self.person.maslow_needs.get_need_satisfaction("hunger"), 40.0)


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class TestBridgeClient(unittest.TestCase):
    def client(self, payload=None, error=None):
        self.requests = []

        def opener(request, timeout):
            self.requests.append((request.get_method(), request.full_url, request.data, timeout))
            if error is not None:
                raise error
            return FakeResponse(json.dumps(payload).encode())

        return MinecraftBridge("http://127.0.0.1:3010/", opener=opener)

    def test_start_session_returns_the_observation(self):
        bridge = self.client({"ok": True, "observation": {"food": 20}})
        self.assertEqual(bridge.start_session(), {"food": 20})
        method, url, _, _ = self.requests[0]
        self.assertEqual((method, url), ("POST", "http://127.0.0.1:3010/session/start"))

    def test_a_session_without_an_observation_is_unavailable(self):
        with self.assertRaises(WorldUnavailable):
            self.client({"ok": True}).start_session()

    def test_act_sends_the_routine_and_waits_past_its_budget(self):
        bridge = self.client({"ok": True, "summary": "Rested for a while."})
        bridge.act("rest", {"a": 1}, budget_ms=20000)
        method, url, data, timeout = self.requests[0]
        self.assertEqual((method, url), ("POST", "http://127.0.0.1:3010/act"))
        self.assertEqual(json.loads(data), {"name": "rest", "args": {"a": 1}, "budget_ms": 20000})
        self.assertEqual(timeout, 50.0)

    def test_a_refusal_carries_the_bridge_message(self):
        refusal = urllib.error.HTTPError(
            "http://x", 409, "Conflict", None,
            io.BytesIO(json.dumps({"message": "She is already in the middle of something."}).encode()))
        with self.assertRaises(WorldUnavailable) as raised:
            self.client(error=refusal).observe()
        self.assertIn("already in the middle of something", str(raised.exception))

    def test_no_bridge_at_all_is_unavailable(self):
        for error in (urllib.error.URLError("connection refused"), TimeoutError("timed out")):
            with self.subTest(error=error), self.assertRaises(WorldUnavailable):
                self.client(error=error).health()

    def test_an_answer_that_is_not_json_is_unavailable(self):
        bridge = MinecraftBridge(opener=lambda request, timeout: FakeResponse(b"<html>"))
        with self.assertRaises(WorldUnavailable):
            bridge.observe()

    def test_ending_a_session_never_raises(self):
        self.client(error=urllib.error.URLError("gone")).end_session()
        self.client(error=http.client.IncompleteRead(b"{")).end_session()

    def test_an_answer_cut_off_mid_body_is_unavailable(self):
        # A bridge restart during a response raises IncompleteRead, not URLError.
        bridge = self.client(error=http.client.IncompleteRead(b'{"ok": tr'))
        for call in (bridge.observe, bridge.start_session, lambda: bridge.act("rest")):
            with self.subTest(call=call), self.assertRaises(WorldUnavailable):
                call()


class TestWorldFromEnv(unittest.TestCase):
    def test_palo_alto_is_the_default(self):
        self.assertIsNone(world_from_env({}))
        self.assertIsNone(world_from_env({"JENBINA_WORLD": "palo_alto"}))

    def test_minecraft_builds_a_world_with_the_configured_bridge(self):
        world = world_from_env({"JENBINA_WORLD": " Minecraft ",
                                "JENBINA_MINECRAFT_BRIDGE_URL": "http://127.0.0.1:4000"})
        self.assertIsInstance(world, MinecraftWorld)
        self.assertEqual(world.bridge.base_url, "http://127.0.0.1:4000")
        self.assertFalse(world.stay_online)

    def test_her_world_starts_with_her_unless_switched_off_or_remote(self):
        self.assertIsNotNone(world_from_env({"JENBINA_WORLD": "minecraft"}).launcher)
        off = world_from_env({"JENBINA_WORLD": "minecraft", "JENBINA_MINECRAFT_AUTOSTART": "0"})
        self.assertIsNone(off.launcher)
        remote = world_from_env({"JENBINA_WORLD": "minecraft",
                                 "JENBINA_MINECRAFT_BRIDGE_URL": "http://10.0.0.5:3010"})
        self.assertIsNone(remote.launcher)

    def test_the_launcher_uses_the_configured_bridge_port(self):
        world = world_from_env({"JENBINA_WORLD": "minecraft",
                                "JENBINA_MINECRAFT_BRIDGE_URL": "http://localhost:4000"})
        self.assertEqual(world.launcher.bridge_port, 4000)

    def test_stay_online_is_opt_in(self):
        world = world_from_env({"JENBINA_WORLD": "minecraft", "JENBINA_MINECRAFT_STAY_ONLINE": "1"})
        self.assertTrue(world.stay_online)
        self.assertEqual(world.bridge.base_url, "http://127.0.0.1:3010")


class TestRunnerInMinecraft(unittest.TestCase):
    """The real runner with every LLM chain mocked and a fake bridge for a world."""

    def setUp(self):
        import core.simulation_runner as runner
        self.runner = runner
        self.person, self.meta, patches = build_env(runner)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patches)
        self.world_chain = self.stack.enter_context(patch.object(runner, "create_world_description_system"))
        self.decide = self.stack.enter_context(patch.object(
            runner, "create_meta_cognitive_action_chain",
            return_value={"chosen_action": "Chop wood from the trees nearby", "reasoning": "need wood"},
        ))
        self.emotion = self.stack.enter_context(patch.object(
            runner, "analyze_emotion_impact", return_value={"joy": 4}))
        self.stack.enter_context(patch.object(runner, "get_llm"))
        self.bridge = FakeBridge(observation(food=16, nearby={"logs": 4}))
        self.world = MinecraftWorld(self.bridge, clock=lambda: NOON)
        self.situation_world = {}
        self.context = {
            "simulation_history": [], "jenbina_location": "Jenbina's House", "debug_iterations": [],
            "event_log": EventLog(), "sleep_config": RhythmConfig(),
            "world_provider": self.world, "world_memory": self.situation_world,
        }

    def run_beat(self):
        return self.runner.run_single_iteration_headless(self.person, MagicMock(), self.meta, 0, self.context)

    def action_event(self):
        return next(e for e in self.context["event_log"].recent() if e.kind == "action")

    def test_the_scene_comes_from_the_world_not_from_an_llm(self):
        result = self.run_beat()
        self.world_chain.assert_not_called()
        scene = json.loads(result["world_description"])
        self.assertIn("Chop wood from the trees nearby", scene["list_of_actions"])
        self.assertEqual(self.decide.call_args.kwargs["world_description"], result["world_description"])
        self.assertEqual(result["world_summary"]["location"]["name"], HOME_PLACE)
        self.assertEqual(result["world_summary"]["body"], {"health": 20, "food": 16})

    def test_she_is_credited_for_what_happened(self):
        esteem_before = self.person.maslow_needs.get_need_satisfaction("self_esteem")
        result = self.run_beat()
        self.assertEqual(result["matched_action"], "work_on_goals")
        self.assertEqual(result["world_outcome"]["ok"], True)
        self.assertEqual(result["action_decision"]["outcome"],
                         "Chopped wood from the trees. Gained 4 oak logs.")
        self.assertGreater(self.person.maslow_needs.get_need_satisfaction("self_esteem"), esteem_before)
        self.assertEqual(self.bridge.calls, ["start", "end", "start", ("act", "gather_wood", {}), "end"])

    def test_a_failed_action_credits_nothing(self):
        self.bridge.result = {"ok": False, "summary": "Could not reach any wood.", "died": False}
        result = self.run_beat()
        self.assertIsNone(result["matched_action"])
        self.assertEqual(result["world_outcome"]["ok"], False)

    def test_keywords_in_her_words_earn_nothing_in_a_real_world(self):
        self.decide.return_value = {"chosen_action": "Eat a big dinner and sleep", "reasoning": "hungry"}
        result = self.run_beat()
        self.assertIsNone(result["matched_action"])
        self.assertEqual(result["action_decision"]["outcome"], UNCLEAR_CHOICE)
        self.assertNotIn(("act", "eat", {}), self.bridge.calls)

    def test_a_held_back_action_is_never_performed_in_the_world(self):
        self.stack.enter_context(patch.object(
            self.runner, "create_asimov_check_system",
            return_value=lambda situation: {"compliant": False, "explanation": "It could hurt someone."}))
        result = self.run_beat()
        self.assertTrue(result["held_back"])
        self.assertIsNone(result["matched_action"])
        self.assertIsNone(result["world_outcome"])
        self.assertEqual(self.bridge.calls, ["start", "end"])      # she looked, and did not act
        event = self.action_event()
        self.assertTrue(event.title.startswith("Jenbina held back from "))
        self.assertEqual(self.context["jenbina_location"], "Jenbina's House")

    def test_hunger_is_the_bodys_and_is_not_decayed_by_the_clock(self):
        self.run_beat()
        self.assertEqual(self.person.maslow_needs.get_need_satisfaction("hunger"), 80.0)

    def test_a_starving_body_is_tracked_by_its_food_bar_not_by_the_clock(self):
        self.bridge.observation = observation(food=2, nearby={"logs": 4})
        self.run_beat()
        needs = self.person.maslow_needs
        self.assertEqual(needs.get_need_satisfaction("hunger"), 10.0)
        self.assertIn("hunger", needs.deprivation_hours)

    def test_a_credited_action_cannot_feed_her(self):
        # The "drink" effect carries a little hunger; her body's food bar must win.
        self.bridge.observation = observation(food=10, nearby={"water": True})
        self.bridge.result = {"ok": True, "summary": "Drank from the water.", "died": False}
        self.decide.return_value = {"chosen_action": "Drink from the water nearby", "reasoning": "thirsty"}
        result = self.run_beat()
        self.assertEqual(result["matched_action"], "drink")
        self.assertEqual(self.person.maslow_needs.get_need_satisfaction("hunger"), 50.0)

    def test_the_outcome_reaches_the_timeline_and_the_emotion_analysis(self):
        self.run_beat()
        self.assertEqual(self.action_event().detail["outcome"],
                         "Chopped wood from the trees. Gained 4 oak logs.")
        self.assertIn("What happened: Chopped wood from the trees.",
                      self.emotion.call_args.kwargs["situation"])

    def test_her_location_becomes_the_place_she_stands_in(self):
        self.run_beat()
        self.assertEqual(self.context["jenbina_location"], HOME_PLACE)
        moves = [e for e in self.context["event_log"].recent() if e.kind == "move"]
        self.assertEqual(len(moves), 1)

    def test_the_returned_summary_is_where_she_is_after_acting(self):
        self.decide.return_value = {"chosen_action": "Explore to the east", "reasoning": "curious"}
        self.bridge.result = {"ok": True, "summary": "Walked 40 blocks east.", "died": False,
                              "observation": observation(food=8, health=9, biome="plains",
                                                         position={"x": -104, "y": 65, "z": 157})}
        result = self.run_beat()
        self.assertEqual(result["world_summary"]["location"]["name"], "Plains")
        self.assertEqual(result["world_summary"]["body"], {"health": 9, "food": 8})
        # The action itself is still recorded where it was taken.
        self.assertEqual(self.action_event().detail["location"], HOME_PLACE)

    def test_the_runner_hands_the_hosts_wait_to_the_world(self):
        from contextlib import contextmanager
        entered = []

        @contextmanager
        def waiting():
            entered.append(list(self.bridge.calls))
            yield

        self.context["waiting"] = waiting
        self.run_beat()
        # Once around looking, once around acting (and around the parallel LLM joins).
        self.assertIn([], entered)
        self.assertIn(["start", "end"], entered)

    def test_only_her_latest_action_counts_as_recent(self):
        self.context["simulation_history"] = [
            {"action_decision": {"chosen_action": name}}
            for name in ("Explore to the north", "Rest for a while", "Chop wood from the trees nearby")
        ]
        self.run_beat()
        self.assertEqual(self.decide.call_args.kwargs["recent_actions"], ["Chop wood from the trees nearby"])

    def test_the_planner_is_told_what_this_world_offers(self):
        with patch.object(self.person.planning_system, "check_for_replan", return_value=None) as replan:
            self.run_beat()
        offered = replan.call_args.kwargs["world_context"]["possible_actions"]
        self.assertIn("Chop wood from the trees nearby", offered)
        self.assertIn("Rest for a while", offered)
        # A step may name only a key this scene offers, and no place.
        self.assertIn("work_on_goals", replan.call_args.kwargs["categories"])
        self.assertIn("rest", replan.call_args.kwargs["categories"])
        self.assertNotIn("seek_love", replan.call_args.kwargs["categories"])
        self.assertEqual(replan.call_args.kwargs["places"], ())

    def test_a_plan_step_counts_only_what_the_bridge_says_happened(self):
        from core.planning.planning_system import Plan, PlanStep
        plan = Plan("Build a hut", 0, goal_horizon="short_term")
        plan.steps = [PlanStep("Chop wood", "chop wood", "", status="active", action_category="work_on_goals")]
        self.person.planning_system.plans = [plan]
        self.bridge.result = {"ok": False, "summary": "The tree was too far.", "died": False,
                              "observation": None}
        result = self.run_beat()
        self.assertEqual(result["plan_progress"]["result"], "step_in_progress")   # tried, not done
        self.assertEqual(plan.current_step_index, 0)

    def test_a_beat_whose_host_has_stopped_does_nothing_in_the_world(self):
        from core.simulation_runner import BeatAbandoned
        self.context["still_hosting"] = lambda: False
        with self.assertRaises(BeatAbandoned):
            self.run_beat()
        # She looked before the host stopped, and never logged in again to act.
        self.assertEqual(self.bridge.calls, ["start", "end"])

    def test_a_beat_whose_host_still_has_her_acts_as_usual(self):
        self.context["still_hosting"] = lambda: True
        result = self.run_beat()
        self.assertTrue(result["world_outcome"]["ok"])
        self.assertNotIn("last_seen", result["world_summary"])

    def test_an_action_she_did_not_see_end_leaves_the_summary_marked_as_last_seen(self):
        self.bridge.result = {"ok": False, "summary": "Ran out of time trying to gather wood, and left the world.",
                              "died": False, "timed_out": True, "observation": None}
        result = self.run_beat()
        self.assertFalse(result["world_outcome"]["ok"])
        self.assertTrue(result["world_outcome"]["unseen"])
        self.assertTrue(result["world_summary"]["last_seen"])
        self.assertEqual(result["world_summary"]["location"]["name"], HOME_PLACE)

    def test_an_unreachable_world_stops_the_beat_before_any_llm_call(self):
        self.bridge.fail_start = True
        with self.assertRaises(WorldUnavailable):
            self.run_beat()
        self.world_chain.assert_not_called()
        self.decide.assert_not_called()
        self.assertEqual(self.context["event_log"].recent(), [])

    def test_choosing_sleep_at_night_falls_asleep_without_acting_in_the_world(self):
        self.world.clock = lambda: MIDNIGHT
        clock = self.stack.enter_context(patch("core.environment.minecraft.scene.datetime"))
        clock.now.return_value = MIDNIGHT
        self.decide.return_value = {"chosen_action": "Go to sleep for the night", "reasoning": "tired"}
        result = self.run_beat()
        self.assertTrue(result["fell_asleep"])
        self.assertFalse(any(isinstance(call, tuple) for call in self.bridge.calls))
        self.assertEqual(self.bridge.calls[-1], "end")

    def test_without_a_provider_the_runner_is_the_palo_alto_runner(self):
        del self.context["world_provider"]
        self.world_chain.return_value = lambda person, world, recent_actions="", **k: json.dumps(
            {"list_of_descriptions": [], "list_of_actions": ["Walk to Coupa Cafe"]})
        self.decide.return_value = dict(ACTION)
        result = self.run_beat()
        self.world_chain.assert_called_once()
        self.assertIsNone(result["world_outcome"])
        self.assertEqual(self.bridge.calls, [])
        self.assertNotIn("outcome", result["action_decision"])


class TestSavedWorldMemory(unittest.TestCase):
    def test_situation_world_round_trips_and_defaults_to_empty(self):
        situation = Situation.fresh(NOON)
        self.assertEqual(situation.world, {})
        situation.world = {"minecraft": {"home": HOME, "deaths": 2}}
        restored = Situation.from_dict(json.loads(json.dumps(situation.to_dict())), NOON)
        self.assertEqual(restored.world, {"minecraft": {"home": HOME, "deaths": 2}})
        self.assertEqual(Situation.from_dict({"world": "nonsense"}, NOON).world, {})

    def test_the_host_hands_the_runner_its_world_and_that_worlds_memory(self):
        import threading

        from core.heartbeat.host import JenbinaHost, Tenure
        seen = {}

        def iteration(**kwargs):
            seen.update(kwargs["context"])
            kwargs["context"]["world_memory"]["minecraft"] = {"home": HOME}
            raise RuntimeError("stop after looking")

        store = MagicMock()
        store.people.return_value = []
        world = object()
        host = JenbinaHost(store, MagicMock(), MagicMock(), MagicMock(), MagicMock(),
                           clock=lambda: NOON, iteration_fn=iteration, meta_cognitive_system=MagicMock(),
                           owner="test", world_provider=world)
        host.person = SimpleNamespace()
        host._tenure = Tenure("test", threading.Event())       # a beat belongs to a takeover
        with patch("core.heartbeat.host.choose_outreach_target", return_value=None):
            host._beat(NOON)
        self.assertIs(seen["world_provider"], world)
        self.assertEqual(host.situation.world, {"minecraft": {"home": HOME}})

    def test_a_host_without_a_world_passes_none(self):
        from core.heartbeat.host import JenbinaHost
        host = JenbinaHost(MagicMock(), MagicMock(), MagicMock(), MagicMock(), MagicMock(),
                           meta_cognitive_system=MagicMock(), owner="test")
        self.assertIsNone(host.world_provider)


class TestHostLeavesTheWorld(HostCase):
    """She is never left standing in a running world while asleep or stopped."""

    def setUp(self):
        super().setUp()
        self.world = SimpleNamespace(skip_needs=("hunger",), close=MagicMock(),
                                     start=MagicMock(), stop=MagicMock())
        self.host.world_provider = self.world

    def lock_is_free(self):
        """True when another thread could take her mind right now."""
        import threading
        seen = []

        def probe():
            took = self.host.lock.acquire(timeout=1)
            seen.append(took)
            if took:
                self.host.lock.release()

        thread = threading.Thread(target=probe)
        thread.start()
        thread.join()
        return seen == [True]

    def test_falling_asleep_takes_her_out_of_the_world(self):
        self.host._fall_asleep(self.now, "exhausted")
        self.host._leave_world_if_asked()
        self.world.close.assert_called_once_with()
        self.host._leave_world_if_asked()
        self.world.close.assert_called_once_with()

    def test_the_logout_at_sleep_does_not_hold_her_mind(self):
        from core.heartbeat.rhythm import FALL_ASLEEP, Step
        free = []
        self.world.close.side_effect = lambda: free.append(self.lock_is_free())
        with patch("core.heartbeat.host.decide", return_value=Step(FALL_ASLEEP, "exhausted")):
            self.host.tick()
        self.assertEqual(self.host.situation.phase, "asleep")
        # A stalled world cannot hold up a message to her.
        self.assertEqual(free, [True])

    def test_stopping_the_host_takes_her_out_of_the_world(self):
        self.host.stop()
        self.world.close.assert_called_once_with()

    def test_a_host_that_has_stopped_does_not_log_out_the_next_one(self):
        self.host.stop()
        self.host.stop()
        # The second stop finds her no longer here: the session may be another host's.
        self.world.close.assert_called_once_with()

    def test_a_host_that_lost_her_does_not_log_her_out_when_it_stops(self):
        self.host._lost_lease()
        self.host.stop()
        self.world.close.assert_not_called()

    def test_a_world_that_cannot_be_left_does_not_stop_her_sleeping(self):
        self.world.close.side_effect = RuntimeError("bridge exploded")
        self.host._fall_asleep(self.now, "chose")
        self.host._leave_world_if_asked()
        self.assertEqual(self.host.situation.phase, "asleep")

    def test_a_beat_is_told_whether_its_host_still_has_her(self):
        self.host.step_once()
        still_hosting = self.calls[-1]["context"]["still_hosting"]
        self.assertTrue(still_hosting())
        self.host.hosting = False
        self.assertFalse(still_hosting())
        self.host.hosting = True

    def test_a_beat_abandoned_mid_way_leaves_the_world_when_it_ends(self):
        def abandoned(**kwargs):
            # The host stops while the beat is out thinking.
            self.host.hosting = False
            raise RuntimeError("acted on nothing")

        self.host.iteration_fn = abandoned
        self.host.step_once()
        self.world.close.assert_called_once_with()

    def test_sleep_does_not_decay_the_hunger_her_body_owns(self):
        hunger = self.host.person.maslow_needs.needs["hunger"]
        thirst = self.host.person.maslow_needs.needs["thirst"]
        hunger.satisfaction, thirst.satisfaction = 80.0, 80.0
        self.host._fall_asleep(self.now, "chose")
        self.host._sleep_tick(self.now + timedelta(hours=3))
        self.assertEqual(hunger.satisfaction, 80.0)
        self.assertLess(thirst.satisfaction, 80.0)

    def test_without_a_world_sleep_decays_hunger_as_before(self):
        self.host.world_provider = None
        hunger = self.host.person.maslow_needs.needs["hunger"]
        hunger.satisfaction = 80.0
        self.host._fall_asleep(self.now, "chose")
        self.host._sleep_tick(self.now + timedelta(hours=3))
        self.assertLess(hunger.satisfaction, 80.0)


class TestHostStartsAndStopsTheWorld(HostCase):
    """Her world starts when she does and stops when she does."""

    def setUp(self):
        super().setUp()
        self.host.stop()
        self.world = SimpleNamespace(skip_needs=("hunger",), close=MagicMock(),
                                     start=MagicMock(), stop=MagicMock())

    def test_starting_her_starts_her_world(self):
        host = self.make_host(world_provider=self.world)
        self.world.start.assert_not_called()
        self.assertTrue(host.start(threads=False))
        self.world.start.assert_called_once_with()
        self.world.stop.assert_not_called()

    def test_a_world_that_cannot_start_does_not_stop_her_starting(self):
        self.world.start.side_effect = WorldUnavailable("Her Minecraft server is not set up.")
        host = self.make_host(world_provider=self.world)
        with self.assertLogs("jenbina.heartbeat", level="WARNING") as logs:
            self.assertTrue(host.start(threads=False))
        self.assertIn("not set up", logs.output[0])
        self.assertTrue(host.hosting)

    def test_a_host_refused_the_lease_does_not_start_the_world(self):
        other = self.make_host(owner="someone:else")
        self.assertTrue(other.start(threads=False))
        host = self.make_host(world_provider=self.world)
        self.assertFalse(host.start(threads=False))
        self.world.start.assert_not_called()

    def test_stopping_her_logs_her_out_and_then_stops_her_world(self):
        order = []
        self.world.close.side_effect = lambda: order.append("logout")
        self.world.stop.side_effect = lambda: order.append("stop world")
        host = self.make_host(world_provider=self.world)
        host.start(threads=False)
        host.stop()
        self.assertEqual(order, ["logout", "stop world"])

    def test_a_world_without_processes_of_its_own_is_fine(self):
        host = self.make_host(world_provider=SimpleNamespace(skip_needs=(), close=MagicMock()))
        self.assertTrue(host.start(threads=False))
        host.stop()


class TestWorldWithALauncher(ProviderCase):
    def setUp(self):
        super().setUp()
        self.launcher = MagicMock()
        self.launcher.ensure_ready.side_effect = lambda: self.bridge.calls.append("ensure ready")
        self.world = MinecraftWorld(self.bridge, clock=lambda: self.now, launcher=self.launcher)

    def test_start_and_stop_reach_the_launcher(self):
        self.world.start()
        self.launcher.start.assert_called_once_with()
        self.world.stop()
        self.launcher.stop.assert_called_once_with()
        # Stopping the processes is not a logout; her host decides that.
        self.assertEqual(self.bridge.calls, [])

    def test_stop_never_raises(self):
        self.launcher.stop.side_effect = RuntimeError("could not signal")
        self.world.stop()

    def test_looking_waits_for_the_world_before_logging_in(self):
        from contextlib import contextmanager

        @contextmanager
        def waiting():
            self.bridge.calls.append("wait begins")
            yield
            self.bridge.calls.append("wait ends")

        self.world.observe(self.person, self.memory, self.config, waiting=waiting)
        # The wait for a starting world happens with her mind let go.
        self.assertEqual(self.bridge.calls, ["wait begins", "ensure ready", "start", "end", "wait ends"])

    def test_a_world_that_does_not_come_up_fails_the_look(self):
        self.launcher.ensure_ready.side_effect = WorldUnavailable("Her Minecraft world is still starting.")
        with self.assertRaises(WorldUnavailable):
            self.world.observe(self.person, self.memory, self.config)
        self.assertEqual(self.bridge.calls, [])

    def test_looking_tells_the_launcher_who_is_there(self):
        self.bridge.observation = observation(
            nearby={"players": [{"name": "Mira", "distance": 3}]}, elsewhere=["Tobin", "not a name!"])
        self.world.observe(self.person, self.memory, self.config)
        self.launcher.note_company.assert_called_once_with(["Mira", "Tobin"])

    def test_looking_at_an_empty_world_says_nobody_is_there(self):
        self.world.observe(self.person, self.memory, self.config)
        self.launcher.note_company.assert_called_once_with([])

    def test_a_look_that_failed_says_nothing_of_who_is_there(self):
        self.bridge.fail_start = True
        with self.assertRaises(WorldUnavailable):
            self.world.observe(self.person, self.memory, self.config)
        self.launcher.note_company.assert_not_called()

    def test_looking_works_without_a_launcher(self):
        world = MinecraftWorld(self.bridge, clock=lambda: self.now)
        self.bridge.observation = observation(elsewhere=["Mira"])
        scene = world.observe(self.person, self.memory, self.config)
        self.assertIn("Mira", " ".join(scene.descriptions))

    def test_without_a_launcher_start_and_stop_do_nothing(self):
        world = MinecraftWorld(self.bridge)
        world.start()
        world.stop()
        self.assertEqual(self.bridge.calls, [])


class TestTimelineAndRail(unittest.TestCase):
    def test_an_action_event_carries_an_outcome_only_when_there_is_one(self):
        args = ("Chop wood", "need wood", [], 50.0, 55.0, "Home", "afternoon", "clear sky", 15.0)
        self.assertNotIn("outcome", make_action(*args).detail)
        self.assertEqual(make_action(*args, outcome="Chopped 4 logs.").detail["outcome"], "Chopped 4 logs.")

    def test_action_details_lead_with_what_happened(self):
        self.assertEqual(action_details_text("need wood", []), "need wood")
        self.assertEqual(action_details_text("need wood", [], "Chopped 4 logs."),
                         "What happened: Chopped 4 logs.\nneed wood")
        self.assertEqual(action_details_text("", [], "Chopped 4 logs."), "What happened: Chopped 4 logs.")

    def test_the_rail_shows_her_body_when_the_world_reports_one(self):
        summary = {"location": {"name": "Home"}, "time": {"time_of_day": "afternoon"},
                   "weather": {"description": "clear sky", "temperature": 15.0}}
        self.assertNotIn("Health", env_line_html(summary))
        line = env_line_html({**summary, "body": {"health": 14, "food": 16}})
        self.assertIn("Health 14/20", line)
        self.assertIn("Food 16/20", line)
        self.assertNotIn("Health", env_line_html({**summary, "body": {"health": None}}))

    def test_the_rail_says_when_the_world_is_only_as_last_seen(self):
        summary = {"location": {"name": "Home"}, "time": {"time_of_day": "afternoon"},
                   "weather": {"description": "clear sky", "temperature": 15.0},
                   "body": {"health": 14, "food": 16}}
        self.assertNotIn("as last seen", env_line_html(summary))
        self.assertIn("as last seen", env_line_html({**summary, "last_seen": True}))


if __name__ == "__main__":
    unittest.main()
