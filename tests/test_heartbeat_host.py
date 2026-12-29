"""The host owns one live mind; its clock, runner and database are local fakes."""

import json
import os
import sqlite3
import sys
import tempfile
import threading
import unittest
from copy import deepcopy
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

from core.auth.user_db import UserDatabase
from core.friends.store import OwnedFriends
from core.heartbeat.being import BeingStateError
from core.heartbeat.host import (
    _PROCESS_HOST, PULSE_THREAD, ChatRefused, JenbinaHost, NotHostingError, process_host,
)
from core.heartbeat.rhythm import (
    ASLEEP, AWAKE, BEAT, FALL_ASLEEP, SLEEP_TICK, WAIT, WAKE, RhythmConfig, Step,
)
from core.person.person import Message, Person
from core.heartbeat.store import BeingStore
from core.timeline import TimelineEvent


NOW = datetime(2026, 11, 15, 12, 0)
ANN = {"id": 1, "display_name": "Ann"}
BOB = {"id": 2, "display_name": "Bob"}
STALE = timedelta(seconds=120)


class HostCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.db_path = os.path.join(temporary.name, "users.db")
        self.user_db = UserDatabase(self.db_path)
        self.store = BeingStore(self.db_path)
        for user in (ANN, BOB):
            created = self.user_db.create_or_update_user(
                firebase_uid=f"user-{user['id']}", email=f"user-{user['id']}@example.test",
                display_name=user["display_name"],
            )
            self.assertEqual(created["id"], user["id"])
        self.now = NOW
        self.owner = "test:1:aa"
        self.llm, self.llm_json_mode, self.insight_llm = MagicMock(), MagicMock(), MagicMock()
        self.calls = []
        self.failures_left = 0
        self.overrides = {}
        self.location = None
        self.host = self.make_host()
        self.assertTrue(self.host.start(threads=False))
        self.host.person.suspend_until(self.now)

    def make_host(self, **kwargs):
        options = dict(
            clock=lambda: self.now, iteration_fn=self.iteration,
            meta_cognitive_system=MagicMock(), owner=self.owner,
        )
        options.update(kwargs)
        host = JenbinaHost(self.store, self.user_db, self.llm, self.llm_json_mode,
                           self.insight_llm, **options)
        self.addCleanup(host.stop)
        return host

    def iteration(self, **kwargs):
        self.calls.append(kwargs)
        if self.failures_left:
            self.failures_left -= 1
            raise RuntimeError("fake beat failed")
        person, context = kwargs["person"], kwargs["context"]
        person.update_all_needs(now=self.now)
        context["status"].stage("deciding…")
        context["debug_iterations"].append({"iteration": kwargs["iteration"] + 1})
        if self.location is not None:
            context["jenbina_location"] = self.location
        result = dict(
            needs_response={"raw": "assessment"}, world_description={"weather": "clear"},
            action_decision={"chosen_action": "Read a book"}, state_response={"mood": "content"},
            person_dict={"maslow_needs": {"overall_satisfaction": 70}, "emotions": {"joy": 30}},
            world_summary={"location": {"name": "Home"}, "time": {"time_of_day": "afternoon"}},
            iteration_duration=2.5, satisfaction_delta=3.0, matched_action="read",
            fell_asleep=False, proactive_sent_to=None,
        )
        result.update(self.overrides)
        self.overrides = {}
        return result

    def advance(self, **delta):
        self.now += timedelta(**delta)

    def live(self, hours=0, minutes=0, until=None):
        until = until or self.now + timedelta(hours=hours, minutes=minutes)
        steps = []
        while self.now < until:
            self.now = min(until, self.now + timedelta(minutes=5))
            steps.append(self.host.tick())
        return steps

    def put_to_sleep(self, at, sleep_need=None, hunger=None):
        self.now = at
        # Establish a live pass at the setup time before entering sleep.
        self.host.tick()
        self.host.person.suspend_until(at)
        for name, value in (("sleep", sleep_need), ("hunger", hunger)):
            if value is not None:
                self.host.person.maslow_needs.needs[name].satisfaction = value
        with self.host.lock:
            self.host._fall_asleep(at, "chose")

    def next_result(self, **overrides):
        self.overrides = overrides

    def fail_next(self, n):
        self.failures_left = n

    def event_kinds(self):
        return [event["kind"] for event in self.store.get_events()]


class TestOwnership(HostCase):
    def test_second_host_does_not_host_or_load_state(self):
        with patch("core.heartbeat.store.owner_is_dead", return_value=False):
            other = self.make_host(owner="other:1:zz")
            with patch.object(self.store, "load_state", wraps=self.store.load_state) as load:
                self.assertFalse(other.start(threads=False))
                load.assert_not_called()
        self.assertFalse(other.hosting)
        self.assertEqual(other.status().holder, self.owner)
        self.assertEqual(other.tick(), Step(WAIT, "not_hosting"))
        self.assertEqual(other.step_once(), "not_hosting")

    def test_losing_the_lease_stops_the_heart(self):
        self.store.release_lease(self.owner)
        self.store.acquire_lease("other:1:zz", self.now, STALE)
        self.assertFalse(self.host.pulse())
        self.assertFalse(self.host.hosting)
        self.assertEqual(self.host.tick(), Step(WAIT, "not_hosting"))

    def test_a_tick_checks_ownership_before_starting_a_new_beat(self):
        self.store.release_lease(self.owner)
        self.store.acquire_lease("other:1:zz", self.now, STALE)
        self.assertEqual(self.host.tick(), Step(WAIT, "not_hosting"))
        self.assertFalse(self.host.hosting)
        self.assertEqual(self.calls, [])

    def test_a_manual_beat_checks_ownership_before_starting(self):
        self.store.release_lease(self.owner)
        self.store.acquire_lease("other:1:zz", self.now, STALE)
        self.assertEqual(self.host.step_once(), "not_hosting")
        self.assertEqual(self.calls, [])

    def test_a_chat_checks_ownership_before_exposing_the_mind(self):
        self.store.release_lease(self.owner)
        self.store.acquire_lease("other:1:zz", self.now, STALE)
        with self.assertRaisesRegex(RuntimeError, "not living in this process"):
            with self.host.chat_turn(ANN):
                self.fail("A host without a lease must not begin a chat")
        self.assertIsNone(self.host.situation.last_chat_at)

    def test_a_greeting_checks_ownership_before_exposing_the_mind(self):
        self.store.release_lease(self.owner)
        self.store.acquire_lease("other:1:zz", self.now, STALE)
        with self.host.greeting_turn(ANN) as turn:
            self.assertIsNone(turn)
        self.assertFalse(self.host.hosting)

    def test_save_is_fenced_after_another_owner_takes_over(self):
        self.host.save()
        before = self.store.load_state()
        self.store.release_lease(self.owner)
        self.store.acquire_lease("other:1:zz", self.now, STALE)
        self.host.person.name = "Must not overwrite her"
        self.host.save()
        self.assertFalse(self.host.hosting)
        self.host.stop()
        self.assertEqual(self.store.load_state(), before)

    def test_a_storage_error_while_renewing_does_not_stop_the_heart(self):
        with patch.object(self.store, "renew_lease", side_effect=sqlite3.OperationalError("database is locked")):
            self.assertTrue(self.host.pulse())
        self.assertTrue(self.host.hosting)
        self.assertEqual(self.host.tick(), Step(BEAT))

    def test_an_impatient_stop_abandons_a_beat_in_flight_and_frees_the_lease(self):
        self.host.tick()
        saved = self.store.load_state()
        holding, release = threading.Event(), threading.Event()

        def hold_the_mind():
            with self.host.lock:
                self.host.person.name = "changed mid-beat"
                holding.set()
                release.wait()

        thread = threading.Thread(target=hold_the_mind)
        thread.start()
        try:
            holding.wait()
            self.host.stop(patience=0)
            self.assertFalse(self.host.hosting)
            self.assertEqual(self.store.load_state(), saved)
            with patch("core.heartbeat.store.owner_is_dead", return_value=False):
                other = self.store.acquire_lease("other:1:zz", self.now, timedelta(seconds=120))
            self.assertTrue(other.acquired)
        finally:
            release.set()
            thread.join()
        self.host.save()                                      # the abandoned beat's save is a no-op
        self.assertEqual(self.store.load_state(), saved)

    def test_stop_saves_renews_and_releases_the_lease_only_once(self):
        self.host.person.name = "Saved Jenbina"
        self.advance(minutes=2)
        self.host.stop()
        saved = self.store.load_state()
        self.assertEqual(Person.deserialize(saved[0]).name, "Saved Jenbina")
        self.assertFalse(self.host.hosting)
        self.advance(minutes=1)
        self.host.stop()
        lease = self.store.acquire_lease("other:1:zz", self.now, STALE)
        self.assertTrue(lease.acquired)
        self.assertEqual(lease.previous_renewed_at, NOW + timedelta(minutes=2))
        self.assertEqual(self.store.load_state(), saved)

    def test_only_one_caller_at_a_time_is_inside_start(self):
        # Two tabs reconnecting at once: the second caller must not be able to
        # stop the threads the first one has just started.
        seen = []
        with patch.object(self.host, "_start", side_effect=lambda threads: seen.append(
                self.host._start_lock.locked()) or True):
            self.assertTrue(self.host.start())
        self.assertEqual(seen, [True])
        self.assertFalse(self.host._start_lock.locked())

    def test_the_process_has_one_host_however_often_it_is_asked_for(self):
        import sys
        saved = sys.__dict__.pop(_PROCESS_HOST, None)
        try:
            build = MagicMock(side_effect=lambda: object())
            first = process_host(build)
            self.assertIs(process_host(build), first)
            self.assertEqual(build.call_count, 1)
        finally:
            sys.__dict__.pop(_PROCESS_HOST, None)
            if saved is not None:
                sys.__dict__[_PROCESS_HOST] = saved

    def test_a_chat_on_a_host_that_lost_her_raises_the_named_error(self):
        self.host.stop()
        with self.assertRaises(NotHostingError):
            with self.host.chat_turn(ANN):
                pass

    def test_start_is_idempotent_and_can_retry_after_refusal(self):
        person = self.host.person
        self.assertTrue(self.host.start(threads=False))
        self.assertIs(self.host.person, person)
        other = self.make_host(owner="other:1:zz")
        self.assertFalse(other.start(threads=False))
        self.host.stop()
        self.assertTrue(other.start(threads=False))
        self.assertIsNone(other.status().holder)

    def test_start_and_stop_manage_two_daemon_threads(self):
        self.host.stop()
        host = self.make_host()
        with patch("core.heartbeat.host.threading.Thread") as thread:
            self.assertTrue(host.start())
            host.start()
            self.assertEqual(thread.call_count, 2)
            self.assertTrue(all(call.kwargs["daemon"] for call in thread.call_args_list))
            self.assertEqual(thread.return_value.start.call_count, 2)
            host.stop()
            self.assertEqual(thread.return_value.join.call_count, 2)

    def test_run_forever_runs_the_heart_in_the_caller_and_stops(self):
        with patch("core.heartbeat.host.threading.Thread") as thread:
            def tick_and_stop():
                self.host.stop()
                return Step(WAIT)
            with patch.object(self.host, "tick", side_effect=tick_and_stop) as tick, \
                    patch.object(self.host._tenure.stop, "wait", side_effect=[False, True]):
                self.host.run_forever()
            tick.assert_called_once()
            self.assertEqual(thread.call_count, 1)
            self.assertTrue(thread.call_args.kwargs["daemon"])
            thread.return_value.join.assert_called_once()
        self.assertFalse(self.host.hosting)


class TestBeats(HostCase):
    def test_first_tick_beats_and_saves_her_situation(self):
        self.assertEqual(self.host.tick(), Step(BEAT))
        self.assertEqual(len(self.calls), 1)
        call = self.calls[0]
        self.assertEqual(call["iteration"], 0)
        self.assertIs(call["person"], self.host.person)
        self.assertIs(call["llm_json_mode"], self.llm_json_mode)
        self.assertIs(call["meta_cognitive_system"], self.host.meta_cognitive_system)
        context = call["context"]
        self.assertIs(context["event_log"], self.host.event_log)
        self.assertIs(context["simulation_history"], self.host.situation.history)
        self.assertIs(context["debug_iterations"], self.host.debug_iterations)
        self.assertIs(context["user_db"], self.user_db)
        self.assertEqual(context["sleep_config"], RhythmConfig())
        # The friend tables, written as the owner this beat began with.
        self.assertIsInstance(context["friends"], OwnedFriends)
        self.assertEqual((context["friends"].owner, context["friends"].being), (self.owner, self.store))
        self.host.stop()
        again = self.make_host()
        self.assertTrue(again.start(threads=False))
        self.assertEqual(again.situation.beat_index, 1)
        self.assertEqual(again.situation.beats_count, 1)
        self.assertEqual(again.situation.history[-1], {
            "iteration": 1, "timestamp": NOW.isoformat(), "duration_seconds": 2.5,
            "action_decision": {"chosen_action": "Read a book"},
            "needs_state": {"overall_satisfaction": 70}, "emotions_state": {"joy": 30},
            "world_summary": {"location": {"name": "Home"}, "time": {"time_of_day": "afternoon"}},
            "satisfaction_delta": 3.0,
        })
        self.assertEqual(again.situation.last_responses, {
            "needs_response": {"overall_satisfaction": 70}, "world_description": {"weather": "clear"},
            "action_decision": {"chosen_action": "Read a book"}, "state_response": {"mood": "content"},
        })

    def test_her_note_about_her_own_thinking_survives_a_restart(self):
        from core.cognition.meta_cognition import MetaCognitiveSystem
        self.host.stop()
        first = self.make_host(meta_cognitive_system=MetaCognitiveSystem(MagicMock()))
        self.assertTrue(first.start(threads=False))
        self.assertEqual(first.meta_cognitive_system.last_reflection, "")   # old saves have none

        def reflecting(**kwargs):
            kwargs["meta_cognitive_system"].restore_reflection("I rushed; slow down next time.")
            return self.iteration(**kwargs)

        first.iteration_fn = reflecting
        first.tick()
        self.assertEqual(first.situation.reflection, "I rushed; slow down next time.")
        first.stop()
        again = self.make_host(meta_cognitive_system=MetaCognitiveSystem(MagicMock()))
        self.assertTrue(again.start(threads=False))
        self.assertEqual(again.meta_cognitive_system.last_reflection, "I rushed; slow down next time.")
        self.assertEqual(again.meta_cognitive_system.format_reflection_for_prompt(),
                         "I rushed; slow down next time.")

    def test_a_beat_with_no_usable_decision_counts_as_a_failure(self):
        from core.simulation_runner import BeatFailed

        def undecided(**kwargs):
            raise BeatFailed("Her decision had no usable chosen action.")

        self.host.iteration_fn = undecided
        self.host.tick()
        self.assertEqual(self.host.situation.consecutive_failures, 1)
        self.assertEqual(self.host.situation.history, [])
        self.assertEqual(self.host.situation.beat_index, 0)

    def test_no_second_beat_before_the_interval(self):
        self.host.tick()
        self.advance(minutes=14)
        self.assertEqual(self.host.tick(), Step(WAIT, "interval"))
        self.advance(minutes=1)
        self.assertEqual(self.host.tick(), Step(BEAT))
        self.assertEqual(len(self.calls), 2)

    def test_a_failing_beat_does_not_stop_the_loop_and_backs_off(self):
        self.fail_next(3)
        with self.assertLogs("jenbina.heartbeat", level="ERROR"):
            for _ in range(3):
                self.assertEqual(self.host.tick(), Step(BEAT))
                self.advance(minutes=15)
        self.assertTrue(self.host.hosting)
        self.assertEqual(self.host.situation.consecutive_failures, 3)
        self.assertEqual(self.host.situation.beats_count, 3)
        self.assertEqual(self.store.load_state()[1]["consecutive_failures"], 3)
        self.assertEqual(self.host.status().note, "backoff")
        self.assertEqual(self.host.tick(), Step(WAIT, "backoff"))
        self.advance(minutes=15)
        self.assertEqual(self.host.tick(), Step(BEAT))
        self.assertEqual(self.host.situation.consecutive_failures, 0)
        self.assertEqual(self.host.status().note, "")

    def test_history_and_debug_are_bounded(self):
        self.host.tick()
        self.live(hours=3, minutes=30)
        self.assertEqual(len(self.calls), 15)
        self.assertEqual(len(self.host.situation.history), 12)
        self.assertEqual(self.host.situation.history[0]["iteration"], 4)
        self.live(hours=2, minutes=30)
        self.assertEqual(len(self.calls), 25)
        self.assertEqual(len(self.host.debug_iterations), 20)
        self.assertEqual(self.host.debug_iterations[0]["iteration"], 6)

    def test_location_survives_a_restart(self):
        self.location = "Coupa Cafe"
        self.host.tick()
        self.host.stop()
        again = self.make_host()
        again.start(threads=False)
        self.assertEqual(again.situation.location, "Coupa Cafe")

    def test_status_reports_progress_without_taking_the_mind_lock(self):
        original = self.host.iteration_fn
        seen = []
        def iteration(**kwargs):
            kwargs["context"]["status"].stage("thinking…")
            seen.append(self.host.status())
            return original(**kwargs)
        self.host.iteration_fn = iteration
        self.host.tick()
        self.assertTrue(seen[0].busy)
        self.assertEqual(seen[0].stage, "thinking…")
        status = self.host.status()
        self.assertFalse(status.busy)
        self.assertEqual(status.stage, "idle")
        self.assertEqual(status.next_beat_at, NOW + timedelta(minutes=15))

    def test_unexpected_pass_error_is_logged_and_the_next_tick_can_run(self):
        with patch("core.heartbeat.host.decide", side_effect=ValueError("bad pass")):
            with self.assertLogs("jenbina.heartbeat", level="ERROR"):
                self.assertEqual(self.host.tick(), Step(WAIT, "error"))
        self.assertEqual(self.host.tick(), Step(BEAT))

    def test_daily_counter_resets_on_the_next_calendar_day(self):
        self.host.situation.beats_day = (NOW - timedelta(days=1)).date().isoformat()
        self.host.situation.beats_count = 80
        self.assertEqual(self.host.tick(), Step(BEAT))
        self.assertEqual(self.host.situation.beats_count, 1)
        self.assertEqual(self.host.situation.beats_day, "2026-11-15")


class TestSleep(HostCase):
    def test_choosing_sleep_at_night_puts_her_to_sleep_and_stops_llm_work(self):
        self.now = datetime(2026, 11, 15, 23, 40)
        self.next_result(fell_asleep=True)
        self.host.tick()
        self.assertEqual(self.host.situation.phase, ASLEEP)
        self.assertEqual(self.store.get_events()[-1]["kind"], "sleep")
        steps = self.live(hours=6)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual({step.kind for step in steps}, {WAIT, SLEEP_TICK})
        for llm in (self.llm, self.llm_json_mode, self.insight_llm):
            llm.invoke.assert_not_called()

    def test_sleep_recovers_twelve_points_an_hour_and_she_wakes_hungry(self):
        self.put_to_sleep(datetime(2026, 11, 15, 23, 0), sleep_need=20.0, hunger=80.0)
        self.live(hours=2)
        needs = self.host.person.maslow_needs
        self.assertAlmostEqual(needs.get_need_satisfaction("sleep"), 44.0, delta=0.5)
        self.assertAlmostEqual(needs.get_need_satisfaction("hunger"), 64.0, delta=3.5)

    def test_morning_wake_is_recorded_with_its_length_and_saved(self):
        self.put_to_sleep(datetime(2026, 11, 15, 22, 20))
        steps = self.live(until=datetime(2026, 11, 16, 6, 0))
        self.assertEqual(steps[-1], Step(WAKE, "morning"))
        self.assertNotIn(WAKE, [step.kind for step in steps[:-1]])
        self.assertEqual(self.store.get_events()[-1]["title"], "Woke after 7h 40m")
        self.assertEqual(self.host.situation.phase, AWAKE)
        self.assertEqual(self.store.load_state()[1]["phase"], AWAKE)

    def test_nine_hours_wakes_her_at_night(self):
        self.put_to_sleep(datetime(2026, 11, 15, 13, 0))
        # Every pass is at night for this deliberately unusual sleep schedule.
        with patch("core.heartbeat.rhythm.is_night", return_value=True):
            steps = self.live(hours=9)
        self.assertEqual(steps[-1], Step(WAKE, "slept_enough"))

    def test_twenty_hours_awake_forces_sleep_without_a_beat(self):
        self.host.situation.awake_since = self.now - timedelta(hours=20)
        self.assertEqual(self.host.tick(), Step(FALL_ASLEEP, "exhausted"))
        self.assertEqual(self.calls, [])
        self.assertEqual(self.store.get_events()[-1]["detail"]["reason"], "exhausted")

    def test_a_message_wakes_her_and_resleep_within_the_hour_is_the_same_sleep(self):
        start = datetime(2026, 11, 15, 23, 0)
        self.put_to_sleep(start)
        self.live(until=datetime(2026, 11, 16, 2, 10))
        with self.host.chat_turn(ANN) as turn:
            self.assertTrue(turn.woken)
        self.assertEqual(self.store.get_events()[-1]["title"], "Woken by a message after 3h 10m")
        self.assertIn("a message just woke me", self.host.person.working_memory.format_for_prompt())
        events_before = len(self.store.get_events())
        self.advance(minutes=20)
        self.next_result(fell_asleep=True)
        self.host.tick()
        self.assertEqual(self.host.situation.phase, ASLEEP)
        self.assertEqual(self.host.situation.phase_since, start)
        self.assertNotIn("sleep", [e["kind"] for e in self.store.get_events()[events_before:]])
        self.live(until=datetime(2026, 11, 16, 6, 0))
        self.assertEqual(self.store.get_events()[-1]["title"], "Woke after 7h 0m")

    def test_sleep_after_the_resleep_window_is_a_new_sleep(self):
        self.put_to_sleep(datetime(2026, 11, 15, 23, 0))
        with self.host.chat_turn(ANN):
            pass
        self.live(hours=1)
        self.advance(minutes=1)
        self.next_result(fell_asleep=True)
        self.host.step_once()
        self.assertEqual(self.host.situation.phase_since, self.now)
        self.assertEqual(self.event_kinds().count("sleep"), 2)

    def test_a_greeting_never_wakes_her_or_changes_state(self):
        self.put_to_sleep(datetime(2026, 11, 15, 23, 0))
        before = (self.host.person.serialize(), deepcopy(self.host.situation.to_dict()),
                  self.store.people(), self.store.get_events())
        with self.host.greeting_turn(ANN) as turn:
            self.assertIsNone(turn)
        self.assertEqual((self.host.person.serialize(), self.host.situation.to_dict(),
                          self.store.people(), self.store.get_events()), before)

    def test_message_wake_accounts_for_the_partial_sleep_interval(self):
        self.put_to_sleep(self.now, sleep_need=20.0)
        self.advance(minutes=10)
        with self.host.chat_turn(ANN):
            pass
        self.assertAlmostEqual(self.host.person.maslow_needs.get_need_satisfaction("sleep"), 22.0)
        self.assertEqual(self.host.situation.awake_since, self.now)


class TestLostTime(HostCase):
    def test_a_long_gap_is_noticed_and_costs_her_nothing(self):
        self.host.tick()
        hunger = self.host.person.maslow_needs.get_need_satisfaction("hunger")
        self.advance(hours=5)
        self.host.tick()
        gaps = [event for event in self.store.get_events() if event["kind"] == "gap"]
        self.assertEqual([event["title"] for event in gaps], ["Was away for 5h 0m"])
        self.assertEqual(gaps[0]["created_at"], self.now)
        self.assertAlmostEqual(self.host.person.maslow_needs.get_need_satisfaction("hunger"), hunger, delta=3.0)
        self.assertIn("I was away for 5h 0m", self.host.person.working_memory.format_for_prompt())

    def test_lost_time_does_not_count_as_time_awake(self):
        self.host.tick()
        self.host.situation.awake_since = self.now - timedelta(hours=10)
        self.advance(hours=30)
        step = self.host.tick()
        self.assertNotEqual(step.kind, FALL_ASLEEP)
        self.assertEqual(self.host.situation.phase, AWAKE)
        self.assertEqual(self.host.situation.awake_since, self.now - timedelta(hours=10))

    def test_backoff_and_the_daily_cap_are_not_lost_time(self):
        self.host.situation.beats_day = self.now.date().isoformat()
        self.host.situation.beats_count = 80
        self.live(hours=5)
        self.assertEqual(len(self.calls), 0)
        self.assertNotIn("gap", self.event_kinds())
        self.host.situation.beats_count = 0
        self.fail_next(8)
        with self.assertLogs("jenbina.heartbeat", level="ERROR"):
            self.live(hours=5)
        self.assertNotIn("gap", self.event_kinds())

    def test_gap_on_restart_is_measured_from_the_last_pulse(self):
        self.host.pulse()
        self.host.stop()
        self.advance(hours=2)
        again = self.make_host()
        again.start(threads=False)
        again.tick()
        self.assertEqual(self.store.get_events()[-1]["title"], "Was away for 2h 0m")

    def test_a_pulse_before_the_first_tick_does_not_hide_a_restart_gap(self):
        self.host.stop()
        self.advance(hours=2)
        again = self.make_host()
        again.start(threads=False)
        again.pulse()
        again.tick()
        self.assertEqual(self.event_kinds().count("gap"), 1)

    def test_pulses_during_a_long_conversation_are_not_lost_time(self):
        with self.host.chat_turn(ANN):
            for _ in range(60):
                self.advance(minutes=5)
                self.assertTrue(self.host.pulse())
        self.assertEqual(self.host.tick(), Step(WAIT, "attention"))
        self.assertNotIn("gap", self.event_kinds())

    def test_a_pulse_notices_a_runtime_gap_before_the_next_tick(self):
        self.advance(hours=5)
        self.host.pulse()
        self.host.tick()
        self.host.tick()
        self.assertEqual([event["title"] for event in self.store.get_events()
                          if event["kind"] == "gap"], ["Was away for 5h 0m"])

    def test_a_message_after_downtime_absorbs_the_gap_before_waking(self):
        self.put_to_sleep(datetime(2026, 11, 15, 23, 0), sleep_need=20.0, hunger=80.0)
        self.advance(hours=2)
        with self.host.chat_turn(ANN) as turn:
            self.assertTrue(turn.woken)
        self.assertEqual(self.host.person.maslow_needs.get_need_satisfaction("sleep"), 20.0)
        self.assertEqual(self.host.person.maslow_needs.get_need_satisfaction("hunger"), 80.0)
        self.assertEqual(self.event_kinds()[-2:], ["gap", "wake"])

    def test_a_manual_beat_after_downtime_absorbs_the_gap_before_decay(self):
        self.host.tick()
        hunger = self.host.person.maslow_needs.get_need_satisfaction("hunger")
        self.advance(hours=5)
        self.assertEqual(self.host.step_once(), "done")
        self.assertEqual(self.host.person.maslow_needs.get_need_satisfaction("hunger"), hunger)
        self.assertEqual(self.event_kinds(), ["gap"])

    def test_asleep_through_a_gap_longer_than_nine_hours_wakes_her(self):
        self.put_to_sleep(datetime(2026, 11, 15, 23, 0), sleep_need=20.0, hunger=80.0)
        self.advance(hours=10)
        self.host.tick()
        self.assertEqual(self.host.situation.phase, AWAKE)
        self.assertEqual(self.host.situation.awake_since, self.now)
        self.assertNotIn("wake", self.event_kinds())
        self.assertEqual(self.store.get_events()[-1]["title"], "Was away for 10h 0m")
        self.assertAlmostEqual(self.host.person.maslow_needs.get_need_satisfaction("hunger"), 80.0)

    def test_a_shorter_sleep_gap_keeps_her_asleep_without_recovery(self):
        self.put_to_sleep(datetime(2026, 11, 15, 23, 0), sleep_need=20.0, hunger=80.0)
        self.advance(hours=2)
        self.assertEqual(self.host.tick(), Step(WAIT, "asleep"))
        self.assertEqual(self.host.situation.last_sleep_tick_at, self.now)
        self.assertEqual(self.host.person.maslow_needs.get_need_satisfaction("sleep"), 20.0)
        self.assertEqual(self.host.person.maslow_needs.get_need_satisfaction("hunger"), 80.0)


class TestTalkingDuringAMoment(HostCase):
    """A beat is mostly waiting on LLMs. A message must not wait for all of it."""

    def in_another_thread(self, work):
        result = []
        thread = threading.Thread(target=lambda: result.append(work()))
        thread.start()
        thread.join()
        return result[0]

    def try_the_lock(self):
        def attempt():
            got = self.host.lock.acquire(blocking=False)
            if got:
                self.host.lock.release()
            return got
        return self.in_another_thread(attempt)

    def test_the_mind_is_free_while_the_beat_waits_for_an_llm(self):
        seen = {}

        def during_the_beat(**kwargs):
            seen["before"] = self.try_the_lock()
            self.host._llm_wait.on_chat_model_start({}, [])
            seen["waiting"] = self.try_the_lock()
            self.host._llm_wait.on_llm_end(None)
            seen["after"] = self.try_the_lock()
            return self.iteration(**kwargs)

        self.host.iteration_fn = during_the_beat
        self.assertEqual(self.host.tick(), Step(BEAT))
        self.assertEqual(seen, {"before": False, "waiting": True, "after": False})
        self.assertTrue(self.try_the_lock())

    def test_a_message_is_answered_in_the_middle_of_a_beat(self):
        def chat():
            with self.host.chat_turn(ANN) as turn:
                self.host.person.receive_message(turn.person_key, "are you there?")
                self.host.person.send_message(turn.person_key, "yes")
            return True

        def during_the_beat(**kwargs):
            with kwargs["context"]["waiting"]():              # her parallel LLM calls
                self.assertTrue(self.in_another_thread(chat))
            return self.iteration(**kwargs)

        self.host.iteration_fn = during_the_beat
        self.assertEqual(self.host.tick(), Step(BEAT))
        messages = [m.content for m in self.host.person.conversations["user:1"].messages]
        self.assertEqual(messages, ["are you there?", "yes"])
        self.assertEqual(self.host.situation.beats_count, 1)
        self.assertEqual(self.host.situation.last_chat_at, self.now)
        again = self.make_host()
        self.host.stop()
        self.assertTrue(again.start(threads=False))
        self.assertEqual(len(again.person.conversations["user:1"].messages), 2)     # the beat's save kept the chat

    def test_a_second_beat_cannot_start_inside_the_first(self):
        results = []

        def during_the_beat(**kwargs):
            with kwargs["context"]["waiting"]():
                results.append(self.in_another_thread(self.host.step_once))
            return self.iteration(**kwargs)

        self.host.iteration_fn = during_the_beat
        self.host.tick()
        self.assertEqual(results, ["busy"])
        self.assertEqual(len(self.calls), 1)

    def test_only_the_beat_thread_lets_go(self):
        # A chat turn that calls the same LLM keeps her mind for the whole turn.
        with self.host.chat_turn(ANN):
            self.host._llm_wait.on_chat_model_start({}, [])
            self.assertFalse(self.try_the_lock())
            self.host._llm_wait.on_llm_end(None)
        self.assertTrue(self.try_the_lock())

    def test_the_lock_is_taken_back_after_an_llm_error_or_a_missing_end(self):
        def llm_fails(**kwargs):
            self.host._llm_wait.on_llm_start({}, [])
            self.host._llm_wait.on_llm_error(RuntimeError("timeout"))
            self.assertFalse(self.try_the_lock())
            self.host._llm_wait.on_chat_model_start({}, [])       # and this one never reports back
            raise RuntimeError("fake beat failed")

        self.host.iteration_fn = llm_fails
        self.assertEqual(self.host.tick(), Step(BEAT))
        self.assertEqual(self.host.situation.consecutive_failures, 1)
        self.assertTrue(self.try_the_lock())                      # released exactly once by tick
        self.assertIsNone(self.host._beat_thread)
        self.advance(minutes=15)
        self.host.iteration_fn = self.iteration
        self.assertEqual(self.host.tick(), Step(BEAT))

    def test_a_real_langchain_model_frees_her_mind_while_it_generates(self):
        # The wiring itself, with a real LangChain chat model (no network).
        from typing import ClassVar
        from langchain_core.language_models.fake_chat_models import FakeListChatModel

        case = self

        class Probe(FakeListChatModel):
            seen: ClassVar[list] = []

            def _generate(self, *args, **kwargs):
                Probe.seen.append(case.try_the_lock())
                return super()._generate(*args, **kwargs)

        model = Probe(responses=["a thought", "a reply"])
        self.host.stop()
        host = self.make_host(owner="test:1:bb")
        host.llm_json_mode = model
        host._watch(model)
        self.assertTrue(host.start(threads=False))
        self.host = host
        self.assertIn(host._llm_wait, model.callbacks)

        def during_the_beat(**kwargs):
            self.assertEqual(model.invoke("what now?").content, "a thought")
            return self.iteration(**kwargs)

        host.iteration_fn = during_the_beat
        self.assertEqual(host.tick(), Step(BEAT))
        self.assertEqual(Probe.seen, [True])                      # free during the beat's call

        with host.chat_turn(ANN):
            self.assertEqual(model.invoke("hello").content, "a reply")
        self.assertEqual(Probe.seen, [True, False])               # kept during a chat turn's call


class TestTurnsAndStepOnce(HostCase):
    def test_chat_holds_her_attention_until_three_minutes_after_the_turn(self):
        self.host.tick()
        self.advance(minutes=20)
        with self.host.chat_turn(ANN) as turn:
            self.assertEqual((turn.person_key, turn.user_id, turn.woken), ("user:1", 1, False))
            self.advance(minutes=10)
        self.assertEqual(self.host.situation.last_chat_at, self.now)
        self.assertEqual(self.host.tick(), Step(WAIT, "attention"))
        self.advance(minutes=3)
        self.assertEqual(self.host.tick(), Step(BEAT))

    def test_chat_turn_carries_the_last_beat_and_saves_on_exception(self):
        self.host.tick()
        with self.assertRaisesRegex(ValueError, "chat failed"):
            with self.host.chat_turn(BOB) as turn:
                self.assertEqual(turn.last_responses["action_decision"], {"chosen_action": "Read a book"})
                self.assertEqual(turn.history[-1]["iteration"], 1)
                self.assertIs(turn.event_log, self.host.event_log)
                self.host.person.receive_message(turn.person_key, "saved even on failure")
                raise ValueError("chat failed")
        saved = Person.deserialize(self.store.load_state()[0])
        self.assertEqual(saved.conversations["user:2"].messages[-1].content, "saved even on failure")

    def test_greeting_turn_yields_none_while_the_mind_is_busy_and_pulse_keeps_running(self):
        acquired, release = threading.Event(), threading.Event()
        def hold_mind():
            with self.host.lock:
                acquired.set()
                release.wait(timeout=5)
        thread = threading.Thread(target=hold_mind)
        thread.start()
        try:
            self.assertTrue(acquired.wait(timeout=2))
            with self.host.greeting_turn(ANN) as turn:
                self.assertIsNone(turn)
            self.advance(minutes=1)
            self.assertTrue(self.host.pulse())
            self.assertEqual(self.store.people(), {})
        finally:
            release.set()
            thread.join(timeout=2)
        self.assertFalse(thread.is_alive())

    def test_greeting_turn_saves_without_taking_attention(self):
        with self.host.greeting_turn(ANN) as turn:
            self.assertEqual((turn.person_key, turn.user_id, turn.woken), ("user:1", 1, False))
            self.host.person.send_message(turn.person_key, "hello", "greeting")
        self.assertIsNone(self.host.situation.last_chat_at)
        saved = Person.deserialize(self.store.load_state()[0])
        self.assertEqual(saved.conversations["user:1"].messages[-1].message_type, "greeting")

    def test_step_once_ignores_interval_attention_and_backoff_but_not_cap_or_sleep(self):
        self.host.tick()
        self.host.situation.last_chat_at = self.now
        self.host.situation.consecutive_failures = 4
        self.assertEqual(self.host.step_once(), "done")
        self.assertEqual(len(self.calls), 2)
        self.host.situation.beats_count = 80
        self.assertEqual(self.host.step_once(), "daily_cap")
        self.assertEqual(self.host.status().note, "daily_cap")
        self.assertIsNone(self.host.status().next_beat_at)
        self.put_to_sleep(self.now)
        self.assertEqual(self.host.step_once(), "asleep")

    def test_a_requested_step_runs_on_the_next_pass_without_blocking_the_asker(self):
        self.host.tick()
        self.assertEqual(len(self.calls), 1)
        self.advance(minutes=1)
        with self.host.chat_turn(ANN):
            pass                                              # attention window is open
        self.assertEqual(self.host.request_step(), "requested")
        self.assertEqual(len(self.calls), 1)                  # asking does not beat
        self.assertTrue(self.host.status().step_requested)
        self.assertEqual(self.host.request_step(), "requested")   # asked twice, one moment
        self.assertEqual(self.host.tick(), Step(BEAT, "requested"))
        self.assertEqual(len(self.calls), 2)
        self.assertFalse(self.host.status().step_requested)
        self.assertEqual(self.host.situation.beats_count, 2)  # counts toward the daily cap
        self.assertEqual(self.host.tick().kind, WAIT)

    def test_a_step_cannot_be_requested_asleep_or_at_the_cap(self):
        self.host.situation.beats_day = self.now.date().isoformat()
        self.host.situation.beats_count = 80
        self.assertEqual(self.host.request_step(), "daily_cap")
        self.host.situation.beats_count = 0
        self.assertEqual(self.host.request_step(), "requested")
        calls = len(self.calls)
        with self.host.lock:                                  # she fell asleep before the heart got to it
            self.host._fall_asleep(self.now, "chose")
        self.host.tick()
        self.assertEqual(len(self.calls), calls)
        self.assertFalse(self.host.status().step_requested)
        self.assertEqual(self.host.request_step(), "asleep")
        self.host.stop()
        self.assertEqual(self.host.request_step(), "not_hosting")

    def test_step_once_reports_a_failure_and_counts_the_attempt(self):
        self.fail_next(1)
        with self.assertLogs("jenbina.heartbeat", level="ERROR"):
            self.assertEqual(self.host.step_once(), "failed")
        self.assertEqual(self.host.situation.beats_count, 1)
        self.assertEqual(self.host.status().stage, "idle")
        self.assertFalse(self.host.status().busy)

    def test_proactive_target_is_offered_to_the_beat(self):
        with self.host.chat_turn(ANN) as turn:
            self.host.person.add_conversation(turn.person_key).messages.append(
                Message(self.now, "outsider", "hello"),
            )
        self.advance(minutes=3)
        self.host.tick()
        self.assertEqual(self.calls[-1]["context"]["proactive_target"], (1, "user:1"))

    def test_person_keys_are_cached_per_account_and_names_stay_distinct(self):
        with patch.object(self.store, "person_key", wraps=self.store.person_key) as key:
            self.assertEqual(self.host.person_key(ANN), "user:1")
            self.assertEqual(self.host.person_key({"id": 1, "display_name": "Anne"}), "user:1")
            key.assert_called_once()
        self.assertEqual(self.host.person_key({"id": 2, "display_name": "Ann"}), "user:2")

    def test_a_new_account_never_gets_a_key_that_holds_her_data(self):
        # Something of hers is still kept under "user:3" (say, from an older save).
        self.host.person.receive_message("user:3", "NOT-YOURS")
        key = self.host.person_key({"id": 3, "display_name": "Ann"})
        self.assertNotEqual(key, "user:3")
        self.assertNotIn(key, self.host.person.conversations)

    def test_a_turn_refused_by_admit_neither_wakes_her_nor_takes_attention(self):
        self.put_to_sleep(self.now)
        with self.assertRaises(ChatRefused) as refused:
            with self.host.chat_turn(ANN, admit=lambda: "Come back later"):
                self.fail("a refused turn must not run")
        self.assertEqual(refused.exception.notice, "Come back later")
        self.assertEqual(self.host.situation.phase, ASLEEP)
        self.assertIsNone(self.host.situation.last_chat_at)
        with self.host.chat_turn(ANN, admit=lambda: None) as turn:
            self.assertTrue(turn.woken)

    def test_two_pages_with_one_message_left_cannot_both_pass_the_limit(self):
        kept = []                                       # the messages stored inside a turn
        admit = lambda: "limit" if len(kept) >= 1 else None
        inside, release = threading.Event(), threading.Event()
        outcomes = []

        def first():
            with self.host.chat_turn(ANN, admit=admit):
                inside.set()
                release.wait(5)
                kept.append("one")
            outcomes.append("first sent")

        def second():
            try:
                with self.host.chat_turn(ANN, admit=admit):
                    kept.append("two")
                outcomes.append("second sent")
            except ChatRefused:
                outcomes.append("second refused")

        a = threading.Thread(target=first)
        a.start()
        self.assertTrue(inside.wait(5))
        b = threading.Thread(target=second)
        b.start()                                       # passed the early check; waits for the lock
        release.set()
        a.join(5)
        b.join(5)
        self.assertEqual(kept, ["one"])
        self.assertCountEqual(outcomes, ["first sent", "second refused"])

    def test_a_turn_carries_how_she_addresses_the_person(self):
        with self.host.chat_turn({"id": 2, "display_name": "  Ann "}) as turn:
            self.assertEqual((turn.person_key, turn.display_name), ("user:2", "Ann"))


class TestHeartLoop(HostCase):
    def test_an_exception_from_a_pass_does_not_end_the_heart(self):
        self.host.config = RhythmConfig(loop_period_seconds=0)
        tenure = self.host._tenure
        passes = []

        def tick():
            passes.append(1)
            if len(passes) == 1:
                raise sqlite3.OperationalError("database is locked")
            if len(passes) == 3:
                self.host._tenure.stop.set()             # a stop request still ends it
            return Step(WAIT)

        with patch.object(self.host, "tick", side_effect=tick):
            with self.assertLogs("jenbina.heartbeat", level="ERROR") as logs:
                self.host._heart_loop(tenure)
        self.assertEqual(len(passes), 3)
        self.assertIn("Traceback", "\n".join(logs.output))

    def test_a_lost_lease_still_ends_the_heart(self):
        self.host.config = RhythmConfig(loop_period_seconds=0)
        tenure = self.host._tenure
        passes = []

        def tick():
            passes.append(1)
            self.host._lost_lease()
            raise RuntimeError("after the lease was lost")

        with patch.object(self.host, "tick", side_effect=tick):
            with self.assertLogs("jenbina.heartbeat", level="ERROR"):
                self.host._heart_loop(tenure)
        self.assertEqual(len(passes), 1)
        self.assertFalse(self.host.hosting)


class TestRealStakes(HostCase):
    def test_collapse_puts_her_to_sleep_without_a_beat_and_she_wakes_by_the_usual_rules(self):
        needs = self.host.person.maslow_needs
        needs.needs["sleep"].satisfaction = 0.0
        needs.sleep_empty_hours = 2.0
        self.host.situation.last_beat_at = self.now - timedelta(minutes=1)
        self.assertEqual(self.host.tick(), Step(FALL_ASLEEP, "collapsed"))
        self.assertEqual(self.calls, [])
        event = self.store.get_events()[-1]
        self.assertEqual((event["kind"], event["title"]), ("sleep", "Collapsed from exhaustion"))
        self.assertEqual(event["detail"]["reason"], "collapsed")
        steps = self.live(hours=7)
        self.assertIn(Step(WAKE, "morning"), steps)
        self.assertEqual(self.host.situation.phase, AWAKE)
        self.assertFalse(needs.collapsed)
        self.assertGreater(needs.get_need_satisfaction("sleep"), 60.0)

    def test_disabled_sleep_keeps_her_awake_even_collapsed(self):
        host = self.host
        host.config = RhythmConfig(sleep_enabled=False)
        host.person.maslow_needs.needs["sleep"].satisfaction = 0.0
        host.person.maslow_needs.sleep_empty_hours = 5.0
        self.assertEqual(host.tick(), Step(BEAT))
        self.assertEqual(host.situation.phase, AWAKE)

    def test_disabled_sleep_runs_a_requested_step_even_collapsed(self):
        host = self.host
        host.config = RhythmConfig(sleep_enabled=False)
        host.tick()
        calls = len(self.calls)
        host.person.maslow_needs.needs["sleep"].satisfaction = 0.0
        host.person.maslow_needs.sleep_empty_hours = 5.0
        self.advance(minutes=1)
        self.assertEqual(host.request_step(), "requested")
        self.assertEqual(host.tick(), Step(BEAT, "requested"))
        self.assertEqual(len(self.calls), calls + 1)
        self.assertFalse(host.status().step_requested)

    def test_with_sleep_a_collapse_still_overrides_a_requested_step(self):
        host = self.host
        host.tick()
        calls = len(self.calls)
        needs = host.person.maslow_needs
        needs.needs["sleep"].satisfaction = 0.0
        needs.sleep_empty_hours = 2.0
        self.advance(minutes=1)
        self.assertEqual(host.request_step(), "requested")
        self.assertEqual(host.tick(), Step(FALL_ASLEEP, "collapsed"))
        self.assertEqual(len(self.calls), calls)

    def test_step_once_on_a_collapsed_body_falls_asleep_instead_of_acting(self):
        needs = self.host.person.maslow_needs
        needs.needs["sleep"].satisfaction = 0.0
        needs.sleep_empty_hours = 2.0
        self.assertEqual(self.host.step_once(), "asleep")
        self.assertEqual(self.calls, [])
        self.assertEqual(self.host.situation.phase, ASLEEP)
        event = self.store.get_events()[-1]
        self.assertEqual((event["kind"], event["detail"]["reason"]), ("sleep", "collapsed"))
        self.assertEqual(self.host.step_once(), "asleep")       # repeated steps do not wake her to act
        self.assertEqual(self.calls, [])

    def test_step_once_on_a_collapsed_body_acts_when_sleep_is_disabled(self):
        self.host.config = RhythmConfig(sleep_enabled=False)
        needs = self.host.person.maslow_needs
        needs.needs["sleep"].satisfaction = 0.0
        needs.sleep_empty_hours = 2.0
        self.assertEqual(self.host.step_once(), "done")
        self.assertEqual(len(self.calls), 1)

    def test_consequences_reach_her_timeline_when_they_begin_and_end(self):
        needs = self.host.person.maslow_needs
        needs.needs["hunger"].satisfaction = 0.0
        self.live(hours=3)
        body = [e for e in self.store.get_events() if e["kind"] == "body"]
        self.assertEqual(len(body), 1)
        self.assertEqual(body[0]["detail"]["condition"], "deprived")
        self.assertTrue(body[0]["detail"]["started"])
        self.assertIn("hunger", body[0]["title"])
        needs.needs["hunger"].satisfaction = 100.0
        self.live(minutes=20)
        body = [e for e in self.store.get_events() if e["kind"] == "body"]
        self.assertEqual(len(body), 2)
        self.assertFalse(body[1]["detail"]["started"])


class TestUnreadableState(HostCase):
    def test_corrupt_person_state_stops_the_host_and_is_not_overwritten(self):
        self.host.stop()
        self.store.save_state("{broken", {})
        host = self.make_host()
        with self.assertRaisesRegex(BeingStateError, "saved person state"):
            host.start(threads=False)
        self.assertFalse(host.hosting)
        host.stop()
        self.assertEqual(self.store.load_state()[0], "{broken")
        self.assertTrue(self.store.acquire_lease("other:1:zz", self.now, STALE).acquired)

    def test_old_situation_without_new_fields_loads_with_defaults(self):
        self.host.stop()
        self.store.save_state(Person().serialize(), {"location": "Coupa Cafe"})
        host = self.make_host()
        self.assertTrue(host.start(threads=False))
        self.assertEqual((host.situation.location, host.situation.phase), ("Coupa Cafe", AWAKE))
        self.assertEqual(host.situation.phase_since, self.now)
        self.assertEqual(host.situation.history, [])

    def test_corrupt_situation_keeps_the_existing_person_and_uses_defaults(self):
        self.host.person.name = "Existing Jenbina"
        self.host.stop()
        with sqlite3.connect(self.db_path) as connection:
            connection.execute("UPDATE being_state SET situation_json = ?", ("{broken",))
        host = self.make_host()
        self.assertTrue(host.start(threads=False))
        self.assertEqual(host.person.name, "Existing Jenbina")
        self.assertEqual(host.situation.phase, AWAKE)
        self.assertEqual(host.situation.location, "Jenbina's House")

    def test_existing_user_state_is_adopted_once_and_the_override_is_forwarded(self):
        self.host.stop()
        with sqlite3.connect(self.db_path) as connection:
            connection.execute("DELETE FROM being_state")
        for user in (ANN, BOB):
            self.user_db.save_person_state(user["id"], Person(name=f"From {user['display_name']}").serialize())
        host = self.make_host(adopt_user_id=2)
        self.assertTrue(host.start(threads=False))
        self.assertEqual(host.person.name, "From Bob")
        self.assertEqual(host.person.maslow_needs.last_comprehensive_update, self.now)
        host.stop()
        again = self.make_host(adopt_user_id=1)
        self.assertTrue(again.start(threads=False))
        self.assertEqual(again.person.name, "From Bob")


if __name__ == "__main__":
    unittest.main()


MOMENT_PULSE = "jenbina-moment-pulse"


class BlockedCall:
    """A call that stops where it is until the test lets it go on."""

    def __init__(self):
        self.entered = threading.Event()
        self.release = threading.Event()

    def here(self):
        self.entered.set()
        if not self.release.wait(10):
            raise AssertionError("never released")


class TestOnePassAtATime(HostCase):
    """One pass at a time, and everything that can outlive a tenure is tied to it."""

    def in_the_background(self, work):
        result = []
        thread = threading.Thread(target=lambda: result.append(work()), daemon=True)
        thread.start()
        self.addCleanup(thread.join, 10)
        return thread, result

    def moment_threads(self):
        return [t for t in threading.enumerate() if t.name == MOMENT_PULSE and t.is_alive()]

    def blocked_beat(self, before=None, after=None):
        """An iteration that waits with her mind let go."""
        blocked = BlockedCall()
        self.addCleanup(blocked.release.set)

        def iteration(**kwargs):
            if before:
                before(kwargs)
            with kwargs["context"]["waiting"]():
                blocked.here()
            if after:
                after(kwargs)
            return self.iteration(**kwargs)

        self.host.iteration_fn = iteration
        return blocked

    def take_over(self):
        self.store.release_lease(self.host.owner)
        self.assertTrue(self.store.acquire_lease("other:1:zz", self.now, STALE).acquired)

    def test_a_second_pass_does_nothing_while_one_is_running(self):
        def ask(kwargs):
            self.host._look_back_asked = ("2026-11-14", self.now)     # the running pass asks to look back

        blocked = self.blocked_beat(before=ask)
        with patch.object(self.host.autobiography, "pending_day", return_value=MagicMock()), \
                patch("core.heartbeat.host.look_back", return_value=None) as looked:
            first, _ = self.in_the_background(self.host.tick)
            self.assertTrue(blocked.entered.wait(10))
            self.assertEqual(self.host.tick(), Step(WAIT, "busy"))
            self.assertEqual(self.host.step_once(), "busy")
            looked.assert_not_called()                                # it was not theirs to do
            blocked.release.set()
            first.join(10)
            looked.assert_called_once()
        self.assertEqual(len(self.calls), 1)

    def test_a_host_does_not_start_again_until_its_old_pass_has_ended(self):
        def old_work(kwargs):
            kwargs["context"]["event_log"].record(TimelineEvent("thought", "OLD BEAT", {}, self.now))
            self.next_result(action_decision={"chosen_action": "OLD ACTION"})

        blocked = self.blocked_beat(after=old_work)
        first_owner = self.host.owner
        thread, _ = self.in_the_background(self.host.tick)
        self.assertTrue(blocked.entered.wait(10))
        self.host.stop(patience=0)
        self.assertFalse(self.host.start(threads=False))
        self.assertFalse(self.host.hosting)
        blocked.release.set()
        thread.join(10)
        self.assertTrue(self.host.start(threads=False))
        self.assertNotEqual(self.host.owner, first_owner)
        self.assertNotIn("OLD ACTION", json.dumps(self.store.load_state()[1]))
        self.assertNotIn("OLD ACTION", json.dumps(self.host.situation.to_dict()))
        self.assertNotIn("OLD BEAT", [e["title"] for e in self.store.get_events()])

    def test_a_beat_keeps_the_identity_it_began_with(self):
        self.host.step_once()
        old = self.calls[-1]["context"]["still_hosting"]
        self.assertTrue(old())
        self.host.stop()
        self.assertTrue(self.host.start(threads=False))
        self.assertTrue(self.host.hosting)
        self.assertFalse(old())

    def test_a_beat_learns_of_a_takeover_without_waiting_for_the_pulse(self):
        self.host.step_once()
        still_hosting = self.calls[-1]["context"]["still_hosting"]
        self.take_over()
        self.assertFalse(still_hosting())
        self.assertFalse(self.host.hosting)

    def test_one_moment_without_threads_renews_the_lease_while_it_runs(self):
        self.host.config = RhythmConfig(loop_period_seconds=0.01)
        renewed = threading.Semaphore(0)
        renew = self.store.renew_lease

        def counted(owner, now):
            done = renew(owner, now)
            renewed.release()
            return done

        twice = []

        def slow(**kwargs):
            while renewed.acquire(blocking=False):                    # only what is renewed from here on
                pass
            twice.append(renewed.acquire(timeout=5) and renewed.acquire(timeout=5))
            return self.iteration(**kwargs)

        self.host.iteration_fn = slow
        with patch.object(self.store, "renew_lease", side_effect=counted):
            self.assertEqual(self.host.step_once(), "done")
            self.assertEqual(self.moment_threads(), [])
            self.assertEqual(self.host.step_once(), "done")
        self.assertEqual(twice, [True, True])
        self.assertTrue(self.host.hosting)
        self.assertEqual(self.moment_threads(), [])

    def test_a_stop_during_such_a_moment_ends_it(self):
        self.host.config = RhythmConfig(loop_period_seconds=0.01)
        blocked = self.blocked_beat()
        thread, _ = self.in_the_background(self.host.step_once)
        self.assertTrue(blocked.entered.wait(10))
        pulsing = self.moment_threads()
        self.assertEqual(len(pulsing), 1)
        self.host.stop(patience=0)
        pulsing[0].join(5)
        self.assertFalse(pulsing[0].is_alive())                       # ended while the beat still waits
        blocked.release.set()
        thread.join(10)
        self.assertFalse(thread.is_alive())
        self.assertFalse(self.host.hosting)
        self.assertEqual(self.store.lease_owner(), "")

    def test_an_old_pulse_cannot_stop_the_next_tenure(self):
        old_owner = self.host.owner
        blocked = BlockedCall()
        self.addCleanup(blocked.release.set)
        renew = self.store.renew_lease

        def renew_lease(owner, now):
            if owner == old_owner and not blocked.entered.is_set():
                blocked.here()
                return False
            return renew(owner, now)

        beaten = threading.Semaphore(0)

        def beat(**kwargs):
            result = self.iteration(**kwargs)
            beaten.release()
            return result

        with patch.object(self.store, "renew_lease", side_effect=renew_lease):
            old, answered = self.in_the_background(self.host.pulse)
            self.assertTrue(blocked.entered.wait(10))
            self.host.stop(patience=0)
            self.host.config = RhythmConfig(loop_period_seconds=0.01)
            self.host.iteration_fn = beat
            self.assertTrue(self.host.start())                        # with a heart of its own
            blocked.release.set()
            old.join(10)
            self.assertEqual(answered, [False])
            self.assertTrue(self.host.hosting)
            while beaten.acquire(blocking=False):
                pass
            self.advance(minutes=15)
            self.assertTrue(beaten.acquire(timeout=5))                # and it beats
            self.host.stop()


class TestStopOnAnInterruptedThread(HostCase):
    def test_stop_returns_when_the_pulse_waits_for_a_lock_this_thread_holds(self):
        # run_heartbeat calls stop() from its signal handler, on top of whatever
        # its thread was doing: here, marking her alive.
        self.host.config = RhythmConfig(loop_period_seconds=0.01)
        waiting = threading.Event()
        mark = self.host._mark_alive

        def marking(now):
            if threading.current_thread().name == PULSE_THREAD:
                waiting.set()
            mark(now)

        returned = threading.Event()

        def interrupted():
            with self.host._alive_lock:
                self.host._start_thread(self.host._pulse_loop, PULSE_THREAD, self.host._tenure)
                self.assertTrue(waiting.wait(10))
                self.host.stop()
                returned.set()

        with patch.object(self.host, "_mark_alive", side_effect=marking), \
                patch("core.heartbeat.host.PULSE_JOIN_SECONDS", 0.2, create=True):
            thread = threading.Thread(target=interrupted, daemon=True)
            thread.start()
            stuck = not returned.wait(10)
            if stuck:
                self.host._alive_lock.release()     # or the whole run would hang with it
            thread.join(10)
        self.assertFalse(stuck, "stop() never returned")
        self.assertFalse(self.host.hosting)
        self.assertEqual(self.store.lease_owner(), "")


class TestALeaseThatCannotBeReleased(HostCase):
    def test_hosting_ends_all_the_same(self):
        with patch.object(self.store, "release_lease", side_effect=sqlite3.OperationalError("locked")):
            with self.assertRaises(sqlite3.OperationalError):
                self.host.stop()
        self.assertFalse(self.host.hosting)

    def test_hosting_ends_all_the_same_without_the_mind_lock(self):
        held, done = threading.Event(), threading.Event()

        def hold():
            with self.host.lock:
                held.set()
                done.wait(10)

        thread = threading.Thread(target=hold, daemon=True)
        thread.start()
        self.assertTrue(held.wait(10))
        try:
            with patch.object(self.store, "release_lease", side_effect=sqlite3.OperationalError("locked")):
                with self.assertRaises(sqlite3.OperationalError):
                    self.host.stop(patience=0)
            self.assertFalse(self.host.hosting)
        finally:
            done.set()
            thread.join(10)


class TestAbandonedBeat(HostCase):
    """The real runner, with ScriptedLLM and a fake Minecraft world."""

    def run_a_beat(self, take_over: str | None):
        """``take_over``: when another process takes her, during the "emotion"
        analysis or while the "message" is written; ``None`` for never."""
        import core.simulation_runner as runner
        from core.cognition.meta_cognition import MetaCognitiveSystem
        from core.environment.minecraft import MinecraftWorld
        from core.evaluation.scripted_llm import ScriptedLLM

        sys.path.append(os.path.dirname(__file__))
        from test_minecraft_world import FakeBridge

        self.host.stop()
        llm, bridge = ScriptedLLM(), FakeBridge()
        host = self.make_host(
            iteration_fn=runner.run_single_iteration_headless, owner="test:2:bb",
            meta_cognitive_system=MetaCognitiveSystem(llm),
            world_provider=MinecraftWorld(bridge, clock=lambda: self.now))
        host.llm = host.llm_json_mode = host.insight_llm = llm
        self.assertTrue(host.start(threads=False))
        at = {}

        def taken():
            self.store.release_lease(host.owner)
            self.assertTrue(self.store.acquire_lease("other:1:zz", self.now, STALE).acquired)

        def emotion(**kwargs):
            if take_over == "emotion":
                taken()
            at["events"] = [e["id"] for e in self.store.get_events()]
            at["calls"] = len(bridge.calls)
            at["state"] = self.store.load_state()
            return {"joy": 5}

        def message(*args, **kwargs):
            if take_over == "message":
                taken()
            return "Hello you"

        with patch.object(runner, "analyze_emotion_impact", side_effect=emotion) as analysed, \
                patch("core.heartbeat.host.choose_outreach_target", return_value=(1, "user:1")), \
                patch.object(runner, "_check_proactive_triggers", return_value={"why": "lonely"}), \
                patch.object(runner, "generate_proactive_message", side_effect=message) as write, \
                patch.object(runner, "get_llm"), \
                patch.object(self.user_db, "store_message") as sent:
            host.tick()
        analysed.assert_called_once()
        return host, bridge, at, write, sent

    def test_an_abandoned_beat_leaves_nothing_behind(self):
        host, bridge, at, write, sent = self.run_a_beat(take_over="emotion")
        self.assertEqual([e["id"] for e in self.store.get_events()], at["events"])
        write.assert_not_called()
        sent.assert_not_called()
        self.assertNotIn("user:1", host.person.conversations)
        self.assertEqual(self.store.load_state(), at["state"])
        self.assertNotIn("end", bridge.calls[at["calls"]:])
        self.assertFalse(host.hosting)
        self.assertEqual(self.store.lease_owner(), "other:1:zz")

    def test_a_takeover_while_the_message_is_written_sends_nothing(self):
        host, bridge, at, write, sent = self.run_a_beat(take_over="message")
        write.assert_called_once()
        sent.assert_not_called()
        self.assertNotIn("user:1", host.person.conversations)
        self.assertEqual(self.store.load_state(), at["state"])
        self.assertFalse(host.hosting)

    def test_the_same_beat_left_alone_writes_and_sends(self):
        host, bridge, at, write, sent = self.run_a_beat(take_over=None)
        self.assertGreater(len(self.store.get_events()), len(at["events"]))
        write.assert_called_once()
        sent.assert_called_once()
        self.assertEqual([m.content for m in host.person.conversations["user:1"].messages], ["Hello you"])
        self.assertNotEqual(self.store.load_state(), at["state"])
