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
                     '{"file": [1, 2], "offset": 0, "calls": [NaN]}'):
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


if __name__ == "__main__":
    unittest.main()
