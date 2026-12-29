#!/usr/bin/env python3
"""Tests for what keeps her company in the Minecraft world: the count of the
inhabitants' LLM calls and the care of their saved memory. Nothing here starts
a process or reaches the network."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from core.environment.minecraft.call_meter import CALLS_PER_DAY, CALLS_PER_HOUR, CallMeter
from core.environment.minecraft.inhabitant_files import (
    ERROR_MEMORIES, GoodMemories, UnreadableMemory, prepare, profile_name, read_memory,
)
from core.environment.minecraft.launcher import LLM_CALL_MARK

CALL = b"Awaiting openai api response from model x\n"


class TestCallMeter(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.log = self.root / "inhabitants.log"
        self.state = self.root / "inhabitants-calls.json"
        self.log.write_bytes(b"")       # the launcher opens it before every start
        self.now = 1_000_000.0
        self.meter = self.new_meter()

    def new_meter(self):
        return CallMeter(self.log, self.state, LLM_CALL_MARK, wall=lambda: self.now)

    def say(self, text):
        with open(self.log, "ab") as handle:
            handle.write(text)

    def test_the_limits(self):
        self.assertEqual((CALLS_PER_HOUR, CALLS_PER_DAY), (60, 400))

    def test_calls_count_for_an_hour_and_for_a_day(self):
        self.meter.begin()
        self.say(CALL * 61)
        self.assertEqual(len(self.meter.read()), 61)
        self.assertEqual(self.meter.over(), "hour")
        self.now += 3601
        self.assertIsNone(self.meter.over())
        self.assertTrue(self.meter.room())

    def test_at_the_limit_they_are_not_over_it_but_there_is_no_room(self):
        self.meter.begin()
        self.say(CALL * 60)
        self.meter.read()
        self.assertIsNone(self.meter.over())
        self.assertFalse(self.meter.room())

    def test_the_day_limit(self):
        self.meter.begin()
        for _ in range(8):                       # 51 an hour: never over the hour's limit
            self.say(CALL * 51)
            self.meter.read()
            self.now += 3601
        self.assertEqual(self.meter.over(), "day")          # 408
        self.now += 86400
        self.assertTrue(self.meter.room())

    def test_a_new_meter_goes_on_counting_and_reads_what_was_printed_last(self):
        self.meter.begin()
        self.say(CALL * 40)
        self.meter.read()
        self.say(CALL * 21)                      # printed on the way out, nobody read it
        again = self.new_meter()
        again.begin()
        again.read()
        self.assertEqual(again.over(), "hour")

    def test_a_clock_set_back_neither_frees_nor_freezes_the_count(self):
        self.meter.begin()
        self.say(CALL * 61)
        self.meter.read()
        self.now -= 86400
        self.assertEqual(self.meter.over(), "hour")
        self.now += 3601
        self.assertIsNone(self.meter.over())

    def test_a_damaged_count_waits_an_hour(self):
        self.meter.begin()
        self.state.write_text("{")
        again = self.new_meter()
        again.begin()
        self.assertFalse(again.room())
        self.now += 3601
        self.assertTrue(again.room())

    def test_a_count_that_is_not_a_count_is_damaged_too(self):
        for text in ("[]", '{"file": [1, 2], "offset": 0}', '{"file": [1], "offset": 0, "calls": []}',
                     '{"file": [1, 2], "offset": "0", "calls": []}',
                     '{"file": [1, 2], "offset": 0, "calls": [NaN]}', '{"offset": 0, "calls": []}'):
            self.state.write_text(text)
            meter = self.new_meter()
            meter.begin()
            self.assertFalse(meter.room(), text)

    def test_nothing_is_read_before_a_start(self):
        self.say(CALL * 100)
        self.assertEqual(self.meter.read(), [])
        self.assertFalse(self.state.exists())

    def test_what_was_in_the_log_before_the_first_start_is_not_counted(self):
        self.say(CALL * 500)
        self.meter.begin()
        self.assertEqual(self.meter.read(), [])
        self.assertIsNone(self.meter.over())
        self.assertTrue(self.meter.room())

    def test_a_line_still_being_written_is_counted_once(self):
        self.meter.begin()
        self.say(CALL * 60 + b"Awaiting openai api")
        self.assertEqual(len(self.meter.read()), 60)
        self.assertIsNone(self.meter.over())
        self.say(b" response from model x\n")
        self.assertEqual(len(self.meter.read()), 1)
        self.assertEqual(self.meter.over(), "hour")

    def test_what_is_said_in_the_world_is_not_mistaken_for_a_log_record(self):
        self.meter.begin()
        said = b"The world will not be restarted. " + CALL.strip()
        self.say(b"Tobin received message from Jenbina : " + said + b"\n")
        self.say(b'Tobin full response to Jenbina: ""' + said + b'""\n')
        self.say((b"Tobin received message from Jenbina : " + said + b"\n") * 80)
        self.meter.read()
        self.assertIsNone(self.meter.over())
        self.assertTrue(self.meter.room())

    def test_a_log_that_was_emptied_is_read_from_its_start(self):
        self.meter.begin()
        self.say(b"Mode item_collecting finished executing\n" * 500)
        self.meter.read()
        self.log.write_text("")
        self.say(CALL * 61)
        self.assertEqual(len(self.meter.read()), 61)
        self.assertEqual(self.meter.over(), "hour")

    def assertUnaccountable(self):
        self.assertIsNone(self.meter.read())
        self.assertFalse(self.meter.room())

    def test_a_log_that_was_deleted_cannot_be_accounted_for(self):
        self.meter.begin()
        self.log.unlink()
        self.assertUnaccountable()

    def test_a_log_that_was_replaced_cannot_be_accounted_for_and_the_next_start_waits_an_hour(self):
        self.meter.begin()
        other = self.root / "other.log"
        other.write_bytes(CALL)
        os.replace(other, self.log)
        self.assertUnaccountable()
        self.meter.begin()
        self.assertEqual(self.meter.read(), [])
        self.assertFalse(self.meter.room())
        self.now += 3601
        self.assertTrue(self.meter.room())

    def test_a_replaced_log_does_not_free_what_the_day_already_holds(self):
        self.meter.begin()
        for _ in range(8):
            self.say(CALL * 51)
            self.meter.read()
            self.now += 3601
        other = self.root / "other.log"
        other.write_bytes(b"")
        os.replace(other, self.log)
        self.meter.begin()
        self.assertEqual(self.meter.over(), "day")

    def test_a_directory_in_place_of_the_log_cannot_be_accounted_for(self):
        self.meter.begin()
        self.log.unlink()
        self.log.mkdir()
        self.assertUnaccountable()

    def lose_and_put_back(self):
        """The log goes and a new one has its inode, as Linux often gives it."""
        away = self.root / "away.log"
        os.replace(self.log, away)
        self.assertUnaccountable()
        away.write_bytes(b"")
        os.replace(away, self.log)

    def test_a_lost_log_is_not_taken_for_a_new_one_with_its_inode(self):
        for label, next_meter in (("the same meter", lambda: self.meter), ("after a restart", self.new_meter)):
            with self.subTest(label):
                self.setUp()
                self.meter.begin()
                self.say(b"Mode item_collecting finished executing\n")
                self.meter.read()
                self.lose_and_put_back()
                meter = next_meter()
                meter.begin()
                self.assertFalse(meter.room())
                self.assertEqual(json.loads(self.state.read_text())["calls"], [self.now] * 60)
                self.now += 3601
                self.assertTrue(meter.room())

    def test_a_lost_log_does_not_free_what_the_day_already_holds(self):
        self.meter.begin()
        for _ in range(8):
            self.say(CALL * 51)
            self.meter.read()
            self.now += 3601
        self.lose_and_put_back()
        again = self.new_meter()
        again.begin()
        self.assertEqual(again.over(), "day")

    def test_a_count_that_cannot_be_saved_cannot_be_accounted_for(self):
        self.meter.begin()
        self.say(CALL)
        with patch("os.replace", side_effect=OSError):
            self.assertUnaccountable()
        self.assertEqual([path.name for path in self.root.iterdir() if path.suffix == ".tmp"], [])

    def test_the_state_holds_the_log_the_place_and_the_calls(self):
        self.meter.begin()
        self.say(CALL * 2)
        self.meter.read()
        state = json.loads(self.state.read_text())
        stat = self.log.stat()
        self.assertEqual(state, {"file": [stat.st_dev, stat.st_ino], "offset": stat.st_size,
                                 "calls": [self.now, self.now]})


class TestInhabitantFiles(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.bots = self.root / "bots"
        self.good_path = self.root / "inhabitants-memory.json"
        self.good = GoodMemories(self.good_path)

    def path(self, name):
        return self.bots / name / "memory.json"

    def save(self, name, **data):
        self.path(name).parent.mkdir(parents=True, exist_ok=True)
        self.path(name).write_text(json.dumps(data))

    def load(self, name):
        return json.loads(self.path(name).read_text())

    def test_a_standing_goal_is_cleared_and_the_rest_stays(self):
        self.save("Mira", memory="Jenbina likes fog.", turns=[{"role": "user", "content": "Hi"}],
                  self_prompt="dig forever", self_prompting_state=1, last_sender="Jenbina")
        prepare(self.bots, "Mira", "")
        self.assertEqual(self.load("Mira"), {
            "memory": "Jenbina likes fog.", "turns": [{"role": "user", "content": "Hi"}],
            "self_prompt": "", "self_prompting_state": 0, "last_sender": "Jenbina"})

    def test_a_file_with_nothing_to_change_is_not_written(self):
        self.save("Mira", memory="Jenbina likes fog.", turns=[], self_prompt=None, self_prompting_state=0)
        with patch("os.replace", side_effect=AssertionError("written")):
            prepare(self.bots, "Mira", "Something older.")

    def test_no_file_yet_stays_no_file(self):
        prepare(self.bots, "Mira", "Jenbina likes fog.")
        self.assertFalse(self.path("Mira").exists())

    def test_the_error_line_is_replaced_by_the_last_good_memory(self):
        for line in ERROR_MEMORIES:
            self.save("Mira", memory=line)
            prepare(self.bots, "Mira", "Jenbina likes fog.")
            self.assertEqual(self.load("Mira")["memory"], "Jenbina likes fog.")
        self.save("Mira", memory=ERROR_MEMORIES[0])
        with self.assertLogs("jenbina.minecraft", level="WARNING"):      # nothing good to put back
            prepare(self.bots, "Mira", "")
        self.assertEqual(self.load("Mira")["memory"], "")

    def test_the_last_good_memory_is_never_renewed_from_nothing_or_an_error(self):
        self.save("Mira", memory="Jenbina likes fog.")
        self.good.renew(self.bots, ["Mira"])
        for poor in ("", "  ", *ERROR_MEMORIES, None):
            self.save("Mira", memory=poor)
            self.good.renew(self.bots, ["Mira"])
        self.path("Mira").write_text('{"memory": "Jenbina li')      # caught while it is being written
        self.good.renew(self.bots, ["Mira"])
        self.assertEqual(GoodMemories(self.good_path).get("Mira"), "Jenbina likes fog.")

    def test_each_one_keeps_their_own_last_good_memory(self):
        self.save("Mira", memory="Jenbina likes fog.")
        self.save("Tobin", memory="Stone is by the river.")
        self.good.renew(self.bots, ["Mira", "Tobin"])
        self.save("Mira", memory="Jenbina likes rain.")
        self.good.renew(self.bots, ["Mira"])
        again = GoodMemories(self.good_path)
        self.assertEqual((again.get("Mira"), again.get("Tobin")),
                         ("Jenbina likes rain.", "Stone is by the river."))
        self.assertEqual(again.get("Elin"), "")

    def test_its_own_file_is_checked_too(self):
        for text in ("{", "[]", '{"Mira": 7}', '{"Mira": null}', json.dumps({"Mira": ERROR_MEMORIES[0]})):
            self.good_path.write_text(text)
            self.assertEqual(GoodMemories(self.good_path).get("Mira"), "", text)

    def test_renewing_never_raises(self):
        self.save("Mira", memory="Jenbina likes fog.")
        with patch("os.replace", side_effect=OSError):
            with self.assertLogs("jenbina.minecraft", level="ERROR") as logs:
                self.good.renew(self.bots, ["Mira"])
        self.assertNotIn("fog", " ".join(logs.output))

    def test_unreadable_is_not_the_same_as_not_there_yet(self):
        self.assertIsNone(read_memory(self.path("Mira")))
        for text in ("", "{", "[]", '{"memory": 7}', '{"turns": "x"}', '{"turns": [null]}',
                     '{"turns": [{"role": "user"}]}', '{"turns": [{"role": "x", "content": "Hi"}]}',
                     '{"turns": [{"role": [], "content": "Hi"}]}',
                     '{"turns": [{"role": "user", "content": 7}]}'):
            self.path("Mira").parent.mkdir(parents=True, exist_ok=True)
            self.path("Mira").write_text(text)
            with self.assertRaises(UnreadableMemory, msg=text):
                read_memory(self.path("Mira"))
        self.path("Mira").write_bytes(b"\xff\xfe{")
        with self.assertRaises(UnreadableMemory):
            read_memory(self.path("Mira"))
        self.path("Mira").unlink()
        self.path("Mira").mkdir()
        with self.assertRaises(UnreadableMemory):
            read_memory(self.path("Mira"))

    def test_what_mindcraft_saves_is_readable(self):
        for data in ({}, {"memory": None}, {"memory": "", "turns": []},
                     {"turns": [{"role": "system", "content": "a"}, {"role": "assistant", "content": "b"}]}):
            self.save("Mira", **data)
            self.assertEqual(read_memory(self.path("Mira")), data)

    def test_a_failed_write_leaves_the_old_file_whole(self):
        self.save("Mira", memory="A", self_prompt="dig", self_prompting_state=1)
        before = self.path("Mira").read_bytes()
        with patch("os.replace", side_effect=OSError):
            with self.assertRaises(OSError):
                prepare(self.bots, "Mira", "")
        self.assertEqual(self.path("Mira").read_bytes(), before)
        self.assertEqual([path.name for path in self.path("Mira").parent.iterdir()], ["memory.json"])

    def test_the_name_in_a_profile(self):
        profile = self.root / "mira.json"
        profile.write_text(json.dumps({"name": "Mira"}))
        self.assertEqual(profile_name(profile), "Mira")
        for text in ('{"name": "../Mira"}', '{"name": "Mi"}', '{"name": 7}', "{}", "[]", "{"):
            profile.write_text(text)
            with self.assertRaises(ValueError, msg=text):
                profile_name(profile)


if __name__ == "__main__":
    unittest.main()
