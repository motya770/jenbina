#!/usr/bin/env python3
"""Tests for the launcher that starts and stops her Minecraft world's
processes. Nothing here opens a real port, and the only real processes are two
that one test starts itself, to see that a whole group of them ends.

No test may signal a process it did not start: ``os.killpg`` is replaced for
the whole module, every launcher is given a fake one by ``LauncherCase.launcher``,
and the fake process numbers are above what a real system can assign."""

import fcntl
import json
import os
import signal
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from core.environment.minecraft import WorldUnavailable
from core.environment.minecraft import launcher as launcher_module
from core.environment.minecraft.call_meter import CALLS_PER_HOUR
from core.environment.minecraft.inhabitant_files import ERROR_MEMORIES
from core.environment.minecraft.launcher import (
    DEFAULT_MINDSERVER_PORT, INHABITANTS_LONGEST_RETRY_SECONDS, WorldLauncher, inhabitant_settings,
    is_local, server_port,
)

FIRST_FAKE_PID = 1_000_000_000      # above anything macOS or Linux assigns
_real_killpg = os.killpg


class StrayKill(BaseException):
    """Not an ``Exception``, so that no ``except`` in the launcher swallows it."""


def _no_killpg(pgid, sig):
    raise StrayKill(f"a test tried to send signal {sig} to process group {pgid}")


def setUpModule():
    os.killpg = _no_killpg


def tearDownModule():
    os.killpg = _real_killpg


class Gate:
    """Holds one call made off the main thread until the test lets it go."""

    def __init__(self):
        self.reached = threading.Event()
        self.go = threading.Event()
        self.used = False

    def once(self, function):
        def held(*args, **kwargs):
            if not self.used and threading.current_thread() is not threading.main_thread():
                self.used = True
                self.reached.set()
                self.go.wait(5)
            return function(*args, **kwargs)
        return held


class FakeProcess:
    def __init__(self, command):
        self.command = command
        self.returncode = None
        self.signals = []
        self.stubborn = False
        self.stopped = []

    def poll(self):
        return self.returncode

    def terminate(self):
        self.signals.append("terminate")
        self.stopped.append(self)
        if not self.stubborn:
            self.returncode = 0

    def kill(self):
        self.signals.append("kill")
        self.returncode = -9

    def wait(self, timeout=None):
        if self.returncode is None:
            raise subprocess.TimeoutExpired(self.command, timeout)
        return self.returncode


class FakeBridge:
    base_url = "http://127.0.0.1:3010"

    def __init__(self):
        self.alive = False

    def health(self):
        if not self.alive:
            raise WorldUnavailable("connection refused")
        return {"ok": True}


class LauncherCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.server_dir = self.root / "minecraft" / "server"
        self.bridge_dir = self.root / "minecraft" / "bridge"
        self.server_dir.mkdir(parents=True)
        (self.bridge_dir / "node_modules").mkdir(parents=True)
        (self.server_dir / "server.jar").write_bytes(b"jar")
        (self.server_dir / "eula.txt").write_text("#Mojang\neula=true\n")
        (self.server_dir / "server.properties").write_text("server-ip=127.0.0.1\nserver-port=25570\n")
        self.bridge = FakeBridge()
        self.server_up = False
        self.inhabitants_up = False
        self.stopped = []
        self.spawned = []
        self.installed = {"java", "node"}
        self.time = 0.0
        self.on_sleep = lambda: None

    def spawn(self, command, **kwargs):
        process = FakeProcess(command)
        process.kwargs = kwargs
        process.stopped = self.stopped
        self.spawned.append(process)
        return process

    def sleep(self, seconds):
        self.time += seconds
        self.on_sleep()

    def launcher(self, env=None, **changes):
        options = dict(
            env=env or {}, spawn=self.spawn, is_port_open=self.port_open,
            which=lambda name: f"/usr/bin/{name}" if name in self.installed else None,
            sleep=self.sleep, clock=lambda: self.time, watch_seconds=None, killpg=self.killpg,
        )
        options.update(changes)
        launcher = WorldLauncher(self.root, self.bridge, **options)
        self.addCleanup(launcher.stop)
        return launcher

    def killpg(self, pgid, sig):
        _no_killpg(pgid, sig)       # without inhabitants there is no group to signal

    def in_thread(self, function):
        """Run ``function`` beside the test; returns the thread and what it raised."""
        errors = []

        def run():
            try:
                function()
            except Exception as error:
                errors.append(error)

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return thread, errors

    def port_open(self, host, port):
        return self.inhabitants_up if port == DEFAULT_MINDSERVER_PORT else self.server_up

    def commands(self):
        return [Path(p.command[-1]).name for p in self.spawned]


class TestStart(LauncherCase):
    def test_starts_the_server_and_the_bridge_when_neither_is_running(self):
        launcher = self.launcher()
        launcher.start()
        self.assertEqual(self.commands(), ["run_server.sh", "bridge.js"])
        server, bridge = self.spawned
        self.assertEqual(bridge.command[0], "node")
        # The bridge is told where the server and its own port are.
        self.assertEqual(bridge.kwargs["env"]["MC_PORT"], "25570")
        self.assertEqual(bridge.kwargs["env"]["BRIDGE_PORT"], "3010")
        for process in self.spawned:
            self.assertTrue(process.kwargs["start_new_session"])
            self.assertEqual(process.kwargs["stdin"], subprocess.DEVNULL)
        self.assertTrue((self.root / "minecraft" / "logs" / "server.log").exists())
        self.assertTrue((self.root / "minecraft" / "logs" / "bridge.log").exists())

    def test_what_is_already_running_is_left_alone(self):
        self.server_up = True
        launcher = self.launcher()
        launcher.start()
        self.assertEqual(self.commands(), ["bridge.js"])
        self.bridge.alive = True
        other = self.launcher()
        other.start()
        self.assertEqual(self.commands(), ["bridge.js"])

    def test_starting_twice_starts_nothing_twice(self):
        launcher = self.launcher()
        launcher.start()
        launcher.start()
        self.assertEqual(len(self.spawned), 2)

    def test_a_process_that_died_is_started_again(self):
        launcher = self.launcher()
        launcher.start()
        self.spawned[0].returncode = 1
        launcher.start()
        self.assertEqual(self.commands(), ["run_server.sh", "bridge.js", "run_server.sh"])

    def test_a_server_that_is_not_set_up_is_explained_and_nothing_starts(self):
        (self.server_dir / "server.jar").unlink()
        with self.assertRaises(WorldUnavailable) as raised:
            self.launcher().start()
        self.assertIn("setup_server.sh --accept-eula", str(raised.exception))
        self.assertEqual(self.spawned, [])

    def test_the_eula_is_never_accepted_here(self):
        (self.server_dir / "eula.txt").write_text("eula=false\n")
        with self.assertRaises(WorldUnavailable) as raised:
            self.launcher().start()
        self.assertIn("EULA is not accepted", str(raised.exception))
        self.assertEqual((self.server_dir / "eula.txt").read_text(), "eula=false\n")
        self.assertEqual(self.spawned, [])

    def test_missing_packages_or_programs_are_explained(self):
        (self.bridge_dir / "node_modules").rmdir()
        self.installed = set()
        with self.assertRaises(WorldUnavailable) as raised:
            self.launcher().start()
        message = str(raised.exception)
        self.assertIn("npm install", message)
        self.assertIn("Java is not installed", message)
        self.assertIn("Node is not installed", message)

    def test_a_server_on_another_machine_is_not_started_here(self):
        launcher = self.launcher({"MC_HOST": "10.0.0.5"})
        launcher.start()
        self.assertEqual(self.commands(), ["bridge.js"])


class TestEnsureReady(LauncherCase):
    def test_costs_nothing_when_everything_is_up(self):
        self.server_up = self.bridge.alive = True
        self.launcher().ensure_ready()
        self.assertEqual(self.spawned, [])
        self.assertEqual(self.time, 0.0)

    def test_waits_until_both_answer(self):
        def come_up():
            if self.time >= 3:
                self.bridge.alive = True
            if self.time >= 20:
                self.server_up = True

        self.on_sleep = come_up
        self.launcher().ensure_ready()
        self.assertEqual(self.commands(), ["run_server.sh", "bridge.js"])
        self.assertEqual(self.time, 20.0)

    def test_gives_up_when_the_world_does_not_come_up_in_time(self):
        with self.assertRaises(WorldUnavailable) as raised:
            self.launcher().ensure_ready(timeout=30)
        self.assertIn("still starting", str(raised.exception))
        self.assertGreaterEqual(self.time, 30.0)

    def test_a_server_that_exits_while_starting_is_reported_at_once(self):
        def crash():
            self.spawned[0].returncode = 1

        self.on_sleep = crash
        with self.assertRaises(WorldUnavailable) as raised:
            self.launcher().ensure_ready()
        self.assertIn("minecraft/logs/server.log", str(raised.exception))
        self.assertLess(self.time, 5.0)

    def test_a_world_that_went_down_is_started_again(self):
        launcher = self.launcher()
        self.on_sleep = lambda: setattr(self, "server_up", True) or setattr(self.bridge, "alive", True)
        launcher.ensure_ready()
        # The server crashes later.
        self.spawned[0].returncode = 1
        self.server_up = False
        launcher.ensure_ready()
        self.assertEqual(self.commands(), ["run_server.sh", "bridge.js", "run_server.sh"])


class TestStop(LauncherCase):
    def test_stops_what_it_started_bridge_first(self):
        launcher = self.launcher()
        launcher.start()
        server, bridge = self.spawned
        order = []
        server.terminate = lambda: (order.append("server"), setattr(server, "returncode", 0))
        bridge.terminate = lambda: (order.append("bridge"), setattr(bridge, "returncode", 0))
        launcher.stop()
        self.assertEqual(order, ["bridge", "server"])
        launcher.stop()
        self.assertEqual(order, ["bridge", "server"])

    def test_does_not_stop_what_it_did_not_start(self):
        self.server_up = self.bridge.alive = True
        launcher = self.launcher()
        launcher.start()
        launcher.stop()
        self.assertEqual(self.spawned, [])

    def test_a_process_that_ignores_the_request_is_killed(self):
        launcher = self.launcher()
        launcher.start()
        self.spawned[1].stubborn = True
        launcher.stop()
        self.assertEqual(self.spawned[1].signals, ["terminate", "kill"])
        self.assertEqual(self.spawned[0].signals, ["terminate"])

    def test_stop_never_raises(self):
        launcher = self.launcher()
        launcher.start()

        def explode():
            raise PermissionError("not yours")

        self.spawned[0].terminate = explode
        launcher.stop()

    def test_work_already_under_way_starts_no_world_after_a_stop(self):
        launcher = self.launcher()
        gate = Gate()
        self.bridge.health = gate.once(self.bridge.health)
        thread, errors = self.in_thread(launcher.ensure_ready)
        self.assertTrue(gate.reached.wait(5))
        launcher.stop()
        gate.go.set()
        thread.join(5)
        self.assertEqual(self.spawned, [])
        self.assertIsInstance(errors[0], WorldUnavailable)
        with self.assertRaisesRegex(WorldUnavailable, "was stopped"):
            launcher.ensure_ready()
        self.assertEqual(self.spawned, [])

    def test_it_can_start_again_after_stopping(self):
        launcher = self.launcher()
        launcher.start()
        launcher.stop()
        launcher.start()
        self.assertEqual(len(self.spawned), 4)


class TestHelpers(unittest.TestCase):
    def test_local_hosts(self):
        for host in ("127.0.0.1", "localhost", " LOCALHOST ", "::1"):
            self.assertTrue(is_local(host))
        for host in ("10.0.0.5", "example.org", "", None):
            self.assertFalse(is_local(host))

    def test_server_port_comes_from_the_environment_then_the_properties(self):
        with tempfile.TemporaryDirectory() as folder:
            properties = Path(folder) / "server.properties"
            self.assertEqual(server_port(properties, {}), 25565)
            properties.write_text("motd=hi\nserver-port = 25570\n")
            self.assertEqual(server_port(properties, {}), 25570)
            self.assertEqual(server_port(properties, {"MC_PORT": "25580"}), 25580)
            self.assertEqual(server_port(properties, {"MC_PORT": "nonsense"}), 25565)


class InhabitantsCase(LauncherCase):
    """A world that is up, with Mindcraft set up beside it."""

    ENV = {"OPENAI_API_KEY": "test-key", "PATH": "/usr/bin", "SERPAPI_API_KEY": "other-secret"}

    def setUp(self):
        super().setUp()
        self.server_up = self.bridge.alive = True
        self.mindcraft = self.root / "minecraft" / "mindcraft"
        self.profiles = self.root / "minecraft" / "inhabitants"
        self.log = self.root / "minecraft" / "logs" / "inhabitants.log"
        self.run_file = self.log.with_name("inhabitants-run.json")
        self.set_up_inhabitants()
        self.groups: dict[int, set[str]] = {}       # who is alive in each group
        self.leaders = {}                           # pgid -> its main process
        self.outputs = {}                           # pgid -> the output the group holds open
        self.stubborn = False                       # ignores SIGTERM
        self.immortal = False                       # ignores SIGKILL too
        self.signals = []                           # all sent, in order, without the probes
        self.alive_at_start = []                    # groups alive at each start of the inhabitants
        self.next_pid = FIRST_FAKE_PID
        self.asleep = 0.0                           # how long the machine has slept
        self.addCleanup(self.close_outputs)

    def wall(self):
        return 1_000_000.0 + self.time + self.asleep

    def launcher(self, env=None, **changes):
        changes.setdefault("wall", self.wall)
        return super().launcher(env, **changes)

    def counted_calls(self):
        return json.loads(self.log.with_name("inhabitants-calls.json").read_text())["calls"]

    def memory(self, name):
        path = self.mindcraft / "bots" / name / "memory.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def save_memory(self, name, **data):
        self.memory(name).write_text(json.dumps(data))

    def saved_memory(self, name):
        return json.loads(self.memory(name).read_text())

    def profiles_of(self, process):
        return [Path(part).name for part in process.command[3:]]

    def spawn(self, command, **kwargs):
        process = super().spawn(command, **kwargs)
        if "main.js" in command:
            self.alive_at_start.append(sum(bool(members) for members in self.groups.values()))
            process.pid = self.next_pid
            self.next_pid += 1
            self.leaders[process.pid] = process
            self.groups[process.pid] = {"main", "Mira", "Tobin"}
            self.outputs[process.pid] = os.dup(kwargs["stdout"].fileno())
        return process

    def killpg(self, pgid, sig):
        members = self.groups.get(pgid, set())
        process = self.leaders.get(pgid)
        if process is not None and process.returncode is not None:
            members.discard("main")
        if not members:
            self.release(pgid)
            raise ProcessLookupError(pgid)
        if not sig:
            return
        self.signals.append(sig)
        if sig == signal.SIGTERM and process not in self.stopped:
            self.stopped.append(process)
        if self.immortal or (self.stubborn and sig == signal.SIGTERM):
            return
        members.clear()
        if process.returncode is None:
            process.returncode = -int(sig)
        self.release(pgid)

    def release(self, pgid):
        """The last member is gone: the group no longer holds its output."""
        if pgid in self.outputs:
            os.close(self.outputs.pop(pgid))
            self.inhabitants_up = False

    def close_outputs(self):
        for handle in self.outputs.values():
            os.close(handle)
        self.outputs.clear()

    def set_up_inhabitants(self):
        (self.mindcraft / "node_modules").mkdir(parents=True)
        (self.mindcraft / "main.js").write_text("// mindcraft")
        (self.mindcraft / ".jenbina-ready").write_text("e1c1fc3\n")
        self.profiles.mkdir(parents=True)
        for name in ("tobin", "mira"):
            (self.profiles / f"{name}.json").write_text(json.dumps({"name": name.capitalize()}))

    def inhabitants(self):
        return [p for p in self.spawned if "main.js" in p.command]

    def ready(self, env=None, launcher=None):
        launcher = launcher or self.launcher(dict(self.ENV) if env is None else env)
        launcher.ensure_ready()
        return launcher

    def say_in_log(self, text):
        with open(self.log, "ab") as handle:
            handle.write(text.encode())


class TestInhabitants(InhabitantsCase):
    def test_settings_never_allow_code_and_stay_local(self):
        settings = inhabitant_settings(25570, 3011)
        self.assertIs(settings["allow_insecure_coding"], False)
        self.assertIs(settings["allow_vision"], False)
        self.assertIs(settings["auto_open_ui"], False)
        self.assertIs(settings["narrate_behavior"], False)
        self.assertIs(settings["load_memory"], True)
        self.assertEqual((settings["host"], settings["port"], settings["auth"]), ("127.0.0.1", 25570, "offline"))
        self.assertEqual((settings["minecraft_version"], settings["base_profile"]), ("1.21.4", "survival"))
        self.assertEqual((settings["only_chat_with"], settings["init_message"]), ([], ""))
        self.assertEqual((settings["max_commands"], settings["mindserver_port"]), (3, 3011))
        for command in ("!startConversation", "!attackPlayer", "!newAction", "!clearChat", "!restart",
                        "!checkBlueprint", "!checkBlueprintLevel", "!getBlueprint", "!getBlueprintLevel"):
            self.assertIn(command, settings["blocked_actions"])

    def test_inhabitants_start_only_after_the_server_answers(self):
        self.server_up = self.bridge.alive = False
        launcher = self.launcher(dict(self.ENV))
        launcher.start()
        self.assertEqual(self.inhabitants(), [])
        self.server_up = self.bridge.alive = True
        launcher.ensure_ready()
        (process,) = self.inhabitants()
        self.assertEqual(process.command, [
            "node", "main.js", "--profiles",
            str(self.profiles / "mira.json"), str(self.profiles / "tobin.json")])
        self.assertEqual(process.kwargs["cwd"], str(self.mindcraft))
        self.assertEqual(json.loads(process.kwargs["env"]["SETTINGS_JSON"]), inhabitant_settings(25570, 3011))
        self.assertTrue(process.kwargs["start_new_session"])
        self.assertTrue(self.log.exists())

    def test_they_are_given_her_openai_key_and_no_other_secret(self):
        self.ready()
        env = self.inhabitants()[0].kwargs["env"]
        self.assertEqual(env["OPENAI_API_KEY"], "test-key")
        self.assertEqual(env["PATH"], "/usr/bin")
        self.assertNotIn("SERPAPI_API_KEY", env)

    def test_a_world_that_is_already_up_gets_them_too(self):
        self.ready()
        self.assertEqual(len(self.spawned), 1)
        self.assertEqual(len(self.inhabitants()), 1)

    def test_looking_twice_starts_them_once(self):
        launcher = self.ready()
        launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 1)

    def test_not_set_up_means_she_lives_alone_and_nothing_fails(self):
        (self.mindcraft / "main.js").unlink()
        with self.assertLogs("jenbina.minecraft", level="INFO") as logs:
            launcher = self.ready()
            launcher.ensure_ready()
        self.assertEqual(self.inhabitants(), [])
        said = [line for line in logs.output if "setup_inhabitants.sh" in line]
        self.assertEqual(len(said), 1)

    def test_a_setup_that_did_not_finish_means_alone(self):
        # The script writes this file last; without it the checkout may be half installed.
        (self.mindcraft / ".jenbina-ready").unlink()
        with self.assertLogs("jenbina.minecraft", level="INFO") as logs:
            self.ready()
        self.assertEqual(self.inhabitants(), [])
        self.assertIn("setup_inhabitants.sh", " ".join(logs.output))

    def test_no_profiles_means_alone(self):
        for profile in self.profiles.glob("*.json"):
            profile.unlink()
        self.ready()
        self.assertEqual(self.inhabitants(), [])

    def test_no_key_means_alone(self):
        with self.assertLogs("jenbina.minecraft", level="INFO") as logs:
            launcher = self.ready(env={"PATH": "/usr/bin"})
            launcher.ensure_ready()
        self.assertEqual(self.inhabitants(), [])
        self.assertEqual(len([line for line in logs.output if "OPENAI_API_KEY" in line]), 1)
        self.assertNotIn("test-key", " ".join(logs.output))

    def test_switched_off_means_alone(self):
        with self.assertNoLogs("jenbina.minecraft", level="INFO"):
            self.ready(env={**self.ENV, "JENBINA_MINECRAFT_INHABITANTS": "0"})
        self.assertEqual(self.inhabitants(), [])

    def test_no_node_means_alone(self):
        self.installed = {"java"}
        self.ready()
        self.assertEqual(self.inhabitants(), [])

    def test_already_running_inhabitants_are_used_and_left_running(self):
        self.inhabitants_up = True
        launcher = self.ready()
        self.assertEqual(self.inhabitants(), [])
        launcher.stop()
        self.assertEqual(self.stopped, [])

    def test_a_crashing_inhabitants_process_is_not_restarted_in_a_loop(self):
        launcher = self.ready()
        self.inhabitants()[0].returncode = 1
        self.time = 60.0
        launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 1)
        self.time = 601.0
        launcher.ensure_ready()
        launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 2)

    def test_a_chosen_node_runs_them(self):
        self.ready(env={**self.ENV, "MINDCRAFT_NODE": "/opt/node20/bin/node"})
        self.assertEqual(self.inhabitants()[0].command[0], "/opt/node20/bin/node")

    def test_the_node_the_setup_installed_is_used_before_the_machines_own(self):
        private = self.root / "minecraft" / "mindcraft-node" / "node_modules" / "node" / "bin" / "node"
        private.parent.mkdir(parents=True)
        private.write_text("")
        self.ready()
        self.assertEqual(self.inhabitants()[0].command[0], str(private))

    def test_a_node_that_cannot_be_run_fails_nothing(self):
        def broken(command, **kwargs):
            if "main.js" in command:
                raise FileNotFoundError(command[0])
            return self.spawn(command, **kwargs)

        launcher = self.launcher(dict(self.ENV), spawn=broken)
        launcher.ensure_ready()
        launcher.ensure_ready()
        self.assertEqual(self.inhabitants(), [])

    def test_they_are_stopped_first(self):
        self.server_up = self.bridge.alive = False
        launcher = self.launcher(dict(self.ENV))
        self.on_sleep = lambda: setattr(self, "server_up", True) or setattr(self.bridge, "alive", True)
        launcher.ensure_ready()
        self.assertEqual(self.commands(), ["run_server.sh", "bridge.js", "tobin.json"])
        launcher.stop()
        self.assertEqual([Path(p.command[-1]).name for p in self.stopped],
                         ["tobin.json", "bridge.js", "run_server.sh"])

    def test_they_come_back_when_her_host_starts_again(self):
        launcher = self.ready()
        launcher.stop()
        self.time = 601.0
        with self.assertRaises(WorldUnavailable):
            launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 1)
        launcher.start()
        launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 2)

    def test_a_remote_server_gets_no_inhabitants(self):
        self.ready(env={**self.ENV, "MC_HOST": "10.0.0.5"})
        self.assertEqual(self.inhabitants(), [])


class TestMissingCompany(InhabitantsCase):
    def test_someone_missing_is_logged_then_a_warning_once_a_day(self):
        launcher = self.ready()
        with self.assertLogs("jenbina.minecraft", level="INFO") as logs:
            launcher.note_company(["Tobin"])
        self.assertTrue(any("Mira" in line and "INFO" in line for line in logs.output))
        self.assertFalse(any("Tobin" in line for line in logs.output))
        self.asleep += 86400 + 1
        launcher = self.launcher(dict(self.ENV))            # her mind was started again meanwhile
        with self.assertLogs("jenbina.minecraft", level="WARNING") as logs:
            launcher.note_company(["Tobin"])
            launcher.note_company(["Tobin"])
        self.assertEqual(len(logs.output), 1)
        self.assertIn("Mira", logs.output[0])
        self.asleep += 86400 - 10
        with self.assertNoLogs("jenbina.minecraft", level="WARNING"):
            launcher.note_company(["Tobin"])
        self.asleep += 20
        with self.assertLogs("jenbina.minecraft", level="WARNING"):
            launcher.note_company(["Tobin"])

    def test_someone_who_is_back_is_no_longer_missing(self):
        launcher = self.ready()
        launcher.note_company(["Tobin"])
        self.asleep += 86400 - 10
        launcher.note_company(["Tobin", "Mira"])       # seen once: the 24 hours start anew
        self.asleep += 100
        with self.assertNoLogs("jenbina.minecraft", level="WARNING"):
            launcher.note_company(["Tobin"])
        self.asleep += 86400 + 1
        with self.assertLogs("jenbina.minecraft", level="WARNING"):
            launcher.note_company(["Tobin"])

    def test_nobody_is_missed_who_is_not_expected(self):
        with self.assertNoLogs("jenbina.minecraft", level="INFO"):
            self.launcher(dict(self.ENV)).note_company([])          # never started
        self.ready().stop()
        with self.assertNoLogs("jenbina.minecraft", level="INFO"):
            self.launcher({**self.ENV, "JENBINA_MINECRAFT_INHABITANTS": "0"}).note_company([])
            (self.mindcraft / ".jenbina-ready").unlink()
            self.launcher(dict(self.ENV)).note_company([])          # not set up
        self.assertFalse(self.log.with_name("inhabitants-missing.json").exists())

    def test_a_clock_set_back_does_not_put_the_warning_off(self):
        launcher = self.ready()
        launcher.note_company(["Tobin"])
        self.asleep -= 7 * 86400
        launcher.note_company(["Tobin"])
        self.asleep += 86400 + 1
        with self.assertLogs("jenbina.minecraft", level="WARNING"):
            launcher.note_company(["Tobin"])

    def test_noting_who_is_there_never_raises(self):
        launcher = self.ready()
        kept = self.log.with_name("inhabitants-missing.json")
        for text in ("{", "[]", '{"Mira": 7}', '{"Mira": {"since": "then"}}'):
            kept.write_text(text)
            with self.assertLogs("jenbina.minecraft", level="INFO"):
                launcher.note_company(["Tobin"])
            self.assertIn("Mira", json.loads(kept.read_text()))
        with patch("os.replace", side_effect=OSError):
            with self.assertLogs("jenbina.minecraft", level="ERROR"):
                launcher.note_company([])


class TestStopsAllOfThem(InhabitantsCase):
    def recorded(self):
        return json.loads(self.run_file.read_text())

    def test_agents_left_behind_by_a_dead_main_process_are_ended_before_a_new_start(self):
        launcher = self.ready()
        first = self.inhabitants()[0]
        first.returncode = 1                                   # the main process; its two agents live on
        self.time = 601.0
        launcher.ensure_ready()
        self.assertEqual(self.groups[first.pid], set())
        self.assertEqual(len(self.inhabitants()), 2)
        self.assertEqual(self.alive_at_start, [0, 0])

    def test_the_watcher_ends_the_agents_a_dead_main_process_left(self):
        launcher = self.ready()
        first = self.inhabitants()[0]
        first.returncode = 1
        launcher.check_inhabitants()
        self.assertEqual(self.groups[first.pid], set())
        self.assertEqual(len(self.inhabitants()), 1)

    def test_one_that_ignores_the_request_is_killed(self):
        launcher = self.ready()
        self.stubborn = True
        launcher.stop()
        self.assertEqual(self.signals, [signal.SIGTERM, signal.SIGKILL])
        self.assertEqual(self.groups[self.inhabitants()[0].pid], set())

    def test_while_one_of_them_cannot_be_ended_nobody_is_started(self):
        launcher = self.ready()
        self.immortal = True
        self.inhabitants()[0].returncode = 1
        self.time = 601.0
        with self.assertLogs("jenbina.minecraft", level="ERROR"):
            launcher.ensure_ready()
        self.assertEqual(self.signals, [signal.SIGTERM, signal.SIGKILL])
        self.assertEqual(len(self.inhabitants()), 1)
        self.immortal = False
        launcher.ensure_ready()         # once they can be ended, a new start follows
        self.assertEqual(len(self.inhabitants()), 2)

    def test_the_group_is_written_down_around_each_start(self):
        written = []

        def spawn(command, **kwargs):
            written.append(self.recorded())
            return self.spawn(command, **kwargs)

        self.ready(launcher=self.launcher(dict(self.ENV), spawn=spawn))
        start = {"started": 1_000_000.0, "pause": 600.0}
        self.assertEqual(written, [{"pgid": None, **start}])
        self.assertEqual(self.recorded(), {"pgid": self.inhabitants()[0].pid, **start})

    def test_the_log_is_held_by_them_and_not_by_the_launcher(self):
        self.ready()
        self.assertTrue(self.inhabitants()[0].kwargs["stdout"].closed)
        with open(self.log, "ab") as handle:
            with self.assertRaises(BlockingIOError):
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.close_outputs()
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def test_those_a_crashed_launcher_left_are_ended_by_the_next_one(self):
        for port_answers in (False, True):
            with self.subTest(port_answers=port_answers):
                self.ready()                    # dropped without stop()
                left = self.inhabitants()[-1]
                self.inhabitants_up = port_answers
                self.time += 3601.0
                again = self.ready()
                self.assertEqual(self.groups[left.pid], set())
                self.assertIsNot(self.inhabitants()[-1], left)
                self.assertEqual(set(self.alive_at_start), {0})      # never two groups at once
                again.stop()
                self.time += 3601.0

    def test_a_locked_log_without_a_number_is_left_alone(self):
        self.log.parent.mkdir(parents=True)
        with open(self.log, "ab") as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            for text in ('{"pgid": null}', "{", "[]", '{"pgid": 0}', '{"pgid": 1}', '{"pgid": -7}',
                         '{"pgid": true}', '{"pgid": "1000000000"}', json.dumps({"pgid": os.getpgrp()})):
                with self.subTest(text=text):
                    self.run_file.write_text(text)
                    asked = []
                    launcher = self.launcher(dict(self.ENV), killpg=lambda *args: asked.append(args))
                    with self.assertLogs("jenbina.minecraft", level="ERROR") as logs:
                        launcher.ensure_ready()
                        self.time += 601.0
                        launcher.ensure_ready()
                    self.assertEqual((asked, self.inhabitants()), ([], []))
                    self.assertEqual(len(logs.output), 1)

    def test_a_number_without_a_locked_log_is_old_news(self):
        self.log.parent.mkdir(parents=True)
        self.run_file.write_text(json.dumps({"pgid": FIRST_FAKE_PID + 500}))
        asked = []

        def killpg(pgid, sig):
            asked.append(pgid)
            return self.killpg(pgid, sig)

        self.ready(launcher=self.launcher(dict(self.ENV), killpg=killpg))
        self.assertEqual(len(self.inhabitants()), 1)
        self.assertEqual(asked, [])

    def test_work_already_under_way_starts_nothing_after_a_stop(self):
        launcher = self.launcher(dict(self.ENV))
        gate = Gate()
        self.bridge.health = gate.once(self.bridge.health)
        thread, errors = self.in_thread(launcher.ensure_ready)
        self.assertTrue(gate.reached.wait(5))
        launcher.stop()
        gate.go.set()
        thread.join(5)
        self.assertIsInstance(errors[0], WorldUnavailable)
        self.assertFalse(launcher.start_inhabitants())
        self.assertEqual(self.spawned, [])

    def test_a_watcher_under_way_starts_nothing_after_a_stop(self):
        launcher = self.launcher(dict(self.ENV), watch_seconds=0.01)
        gate = Gate()
        launcher.check_inhabitants = gate.once(launcher.check_inhabitants)
        launcher.ensure_ready()
        self.assertTrue(gate.reached.wait(5))
        watcher = launcher._watcher
        launcher.stop()
        gate.go.set()
        watcher.join(5)
        self.assertFalse(watcher.is_alive())
        self.assertEqual(len(self.spawned), 1)
        self.assertEqual(self.groups[self.inhabitants()[0].pid], set())

    def test_a_stop_waits_for_a_start_in_progress_and_ends_what_it_started(self):
        gate = Gate()
        launcher = self.launcher(dict(self.ENV), spawn=gate.once(self.spawn))
        starting, _ = self.in_thread(launcher.ensure_ready)
        self.assertTrue(gate.reached.wait(5))
        stopping, _ = self.in_thread(launcher.stop)
        stopping.join(0.2)
        self.assertTrue(stopping.is_alive())
        gate.go.set()
        starting.join(5)
        stopping.join(5)
        self.assertEqual(len(self.inhabitants()), 1)
        self.assertEqual(self.groups[self.inhabitants()[0].pid], set())

    def test_a_stop_in_the_middle_of_a_start_on_the_same_thread_leaves_nobody(self):
        # A signal handler runs on the thread it interrupts.
        def spawn(command, **kwargs):
            launcher.stop()
            return self.spawn(command, **kwargs)

        launcher = self.launcher(dict(self.ENV), spawn=spawn)
        with self.assertRaises(WorldUnavailable):
            launcher.ensure_ready()
        self.assertEqual(self.groups[self.inhabitants()[0].pid], set())


class TestRealGroup(unittest.TestCase):
    """Real processes, started here and only signalled here."""

    PARENT = textwrap.dedent("""
        import subprocess, sys, time
        child = "\\n".join([
            "import os, signal, time",
            "signal.signal(signal.SIGTERM, signal.SIG_IGN)",
            "print(os.getpid(), flush=True)",
            "time.sleep(60)",
        ])
        subprocess.Popen([sys.executable, "-c", child])
        time.sleep(60)
    """)

    def test_a_child_that_ignores_sigterm_is_gone_too(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        process = subprocess.Popen([sys.executable, "-c", self.PARENT], stdout=subprocess.PIPE,
                                   start_new_session=True)
        gone = []

        def cleanup():
            if not gone:        # still ours: a group that is known to be gone is not signalled
                try:
                    _real_killpg(process.pid, signal.SIGKILL)
                except OSError:
                    pass
            process.wait(5)
            process.stdout.close()

        self.addCleanup(cleanup)
        child = int(process.stdout.readline())      # printed once it ignores SIGTERM
        launcher = WorldLauncher(Path(temporary.name), FakeBridge(), env={}, killpg=_real_killpg)
        launcher._inhabitants, launcher._group = process, process.pid
        with patch.object(launcher_module, "INHABITANTS_STOP_SECONDS", 1):
            self.assertTrue(launcher._end_inhabitants())

        def exists():
            try:
                os.kill(child, 0)       # a look, not a signal
            except ProcessLookupError:
                return False
            return True

        deadline = time.monotonic() + 5
        while exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertFalse(exists())
        gone.append(True)


class TestInhabitantsWatch(InhabitantsCase):
    CALL = "Awaiting openai api response from model gpt-5-nano\n"

    def test_ordinary_talk_leaves_them_running(self):
        launcher = self.ready()
        self.say_in_log(self.CALL * CALLS_PER_HOUR)
        launcher.check_inhabitants()
        self.assertEqual(self.stopped, [])

    def test_calls_older_than_an_hour_are_forgotten(self):
        launcher = self.ready()
        self.say_in_log(self.CALL * 40)
        launcher.check_inhabitants()
        self.time = 3700.0
        self.say_in_log(self.CALL * 40)
        launcher.check_inhabitants()
        self.assertEqual(self.stopped, [])

    def test_an_inhabitant_that_dropped_out_brings_a_restart_but_not_at_once(self):
        launcher = self.ready()
        self.say_in_log("Agent process exited too quickly and will not be restarted.\n")
        self.time = 120.0
        launcher.check_inhabitants()
        self.assertEqual(self.stopped, self.inhabitants())
        launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 1)
        self.time = 700.0
        launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 2)

    def test_calls_made_before_a_restart_still_count(self):
        launcher = self.ready()
        self.say_in_log(self.CALL * 40)
        launcher.check_inhabitants()
        self.inhabitants()[0].returncode = 1
        self.say_in_log(self.CALL * 5)          # printed just before it died
        self.time = 601.0
        launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 2)
        self.say_in_log(self.CALL * 16)
        launcher.check_inhabitants()
        # The first one's agents were ended before the second start, the second now.
        self.assertEqual(self.stopped, self.inhabitants())
        self.time = 9000.0                      # the calls have aged out
        launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 3)

    def test_a_log_that_cannot_be_read_stops_them(self):
        # Unwatched, nothing would bound what they spend.
        launcher = self.ready()
        self.log.unlink()
        with self.assertLogs("jenbina.minecraft", level="ERROR"):
            launcher.check_inhabitants()
        self.assertEqual(self.stopped, self.inhabitants())
        self.time = 9000.0
        launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 2)

    def test_they_start_again_once_their_log_can_be_read(self):
        launcher = self.ready()
        self.log.unlink()
        self.log.mkdir()
        with self.assertLogs("jenbina.minecraft", level="ERROR"):
            launcher.check_inhabitants()
            self.time = 9000.0
            launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 1)
        self.log.rmdir()
        launcher.ensure_ready()                 # what was printed meanwhile is unknown: an hour's wait
        self.assertEqual(len(self.inhabitants()), 1)
        self.time += 3601.0
        launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 2)

    def test_over_the_limit_they_are_stopped_and_come_back_when_there_is_room(self):
        launcher = self.ready()
        self.say_in_log(self.CALL * 61)
        with self.assertLogs("jenbina.minecraft", level="WARNING") as logs:
            launcher.check_inhabitants()
        self.assertIn("60 LLM calls in an hour", " ".join(logs.output))
        self.assertIn("when there is room", " ".join(logs.output))
        self.assertEqual(self.stopped, self.inhabitants())
        self.time = 3000.0
        launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 1)
        self.time = 3700.0
        launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 2)

    def test_over_the_days_limit_the_warning_names_it(self):
        launcher = self.ready()
        for _ in range(7):
            self.say_in_log(self.CALL * 57)
            launcher.check_inhabitants()
            self.time += 3601.0
        self.assertEqual(self.stopped, [])
        self.say_in_log(self.CALL * 2)          # 401
        with self.assertLogs("jenbina.minecraft", level="WARNING") as logs:
            launcher.check_inhabitants()
        self.assertIn("400 LLM calls in a day", " ".join(logs.output))
        self.assertEqual(self.stopped, self.inhabitants())

    @staticmethod
    def old_rule_stops_them(times):
        """More than 60 calls within 3600 seconds of a clock that sleeps."""
        return any(sum(0 <= now - at < 3600.0 for at in times) > 60 for now in times)

    def test_the_night_of_2026_11_19(self):
        launcher = self.ready()
        calls = []                                  # (wall, monotonic) of each call
        for _ in range(36):                         # an hour's restarts look like minutes to a clock that sleeps
            self.asleep += 900.0
            self.time += 60.0
            self.say_in_log(self.CALL * 2)
            calls += [(self.asleep + self.time, self.time)] * 2
            launcher.ensure_ready()
        self.assertTrue(self.old_rule_stops_them([at for _, at in calls]))
        self.assertEqual(self.stopped, [])
        self.assertEqual(len(self.counted_calls()), 72)      # the meter did see them
        self.assertTrue(self.groups[self.inhabitants()[0].pid])

    def test_the_count_survives_a_new_launcher(self):
        first = self.ready()
        self.say_in_log(self.CALL * 40)
        first.check_inhabitants()
        first.stop()
        self.time = 601.0
        again = self.ready()
        self.say_in_log(self.CALL * 21)
        again.check_inhabitants()
        self.assertEqual(self.stopped, self.inhabitants())
        self.assertEqual(len(self.inhabitants()), 2)

    def test_a_stop_reads_what_was_printed_last(self):
        launcher = self.ready()
        self.say_in_log(self.CALL * 7)
        launcher.stop()
        self.assertEqual(len(self.counted_calls()), 7)

    def test_the_pause_doubles_until_they_stay(self):
        launcher = self.ready()

        def die_and_look_at(at):
            self.inhabitants()[-1].returncode = 1
            self.time = at
            launcher.ensure_ready()

        starts = 1
        for at in (600.0, 1800.0, 4200.0, 7800.0, 11400.0):
            die_and_look_at(at - 1.0)           # too early
            self.assertEqual(len(self.inhabitants()), starts, at)
            self.time = at
            launcher.ensure_ready()
            starts += 1
            self.assertEqual(len(self.inhabitants()), starts, at)
        self.assertEqual(INHABITANTS_LONGEST_RETRY_SECONDS, 3600)
        self.time = 11400.0 + 3600.0
        launcher.ensure_ready()                 # they have stayed for an hour
        die_and_look_at(self.time + 1.0)        # so a new start is not far off
        self.assertEqual(len(self.inhabitants()), starts + 1)
        again = self.time
        die_and_look_at(again + 599.0)
        self.assertEqual(len(self.inhabitants()), starts + 1)
        self.time = again + 600.0               # and the pause is 10 minutes again
        launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), starts + 2)

    def test_a_sleeping_machine_does_not_count_as_staying(self):
        launcher = self.ready()
        self.asleep = 7200.0
        launcher.check_inhabitants()
        self.inhabitants()[0].returncode = 1
        launcher.ensure_ready()                 # two hours later: a second start
        self.inhabitants()[1].returncode = 1
        self.asleep += 601.0
        launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 2)        # the pause had doubled

    def test_a_new_process_keeps_the_pause(self):
        self.ready().stop()
        self.time = 300.0
        again = self.launcher(dict(self.ENV))
        again.start()
        again.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 1)
        self.time = 601.0
        again.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 2)

    def test_a_start_from_the_future_counts_as_now(self):
        launcher = self.ready()
        self.inhabitants()[0].returncode = 1
        self.asleep = -86400.0                  # the clock was set back
        self.time = 601.0
        launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 1)
        self.time += 600.0
        launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 2)

    def test_a_stay_that_cannot_be_noted_does_not_lift_the_limit(self):
        launcher = self.ready()
        self.time = 3601.0
        self.say_in_log(self.CALL * 61)
        replace = os.replace

        def full_disk(source, target):
            if Path(target) == self.run_file:
                raise OSError("no space left")
            replace(source, target)

        with patch("os.replace", side_effect=full_disk):
            launcher.check_inhabitants()
        self.assertEqual(self.stopped, self.inhabitants())

    def test_waiting_for_room_is_said_once(self):
        first = self.ready()
        self.say_in_log(self.CALL * 61)
        first.stop()
        self.time = 601.0
        with self.assertLogs("jenbina.minecraft", level="INFO") as logs:
            again = self.launcher(dict(self.ENV))
            again.start()
            again.ensure_ready()
            again.ensure_ready()
        self.assertEqual(len([line for line in logs.output if "room" in line]), 1)
        self.assertEqual(len(self.inhabitants()), 1)

    def test_a_damaged_memory_keeps_out_only_its_owner_until_it_is_repaired(self):
        self.memory("Mira").write_text("{")
        with self.assertLogs("jenbina.minecraft", level="ERROR") as logs:
            launcher = self.ready()
            launcher.ensure_ready()
        self.assertEqual(self.profiles_of(self.inhabitants()[0]), ["tobin.json"])
        self.assertIn("Mira", " ".join(logs.output))
        self.assertEqual(len(logs.output), 1)
        launcher.check_inhabitants()
        self.assertEqual(self.stopped, [])
        self.memory("Mira").write_text('{"memory": "", "turns": []}')
        launcher.check_inhabitants()
        self.time = 601.0
        launcher.ensure_ready()
        self.assertEqual(self.profiles_of(self.inhabitants()[1]), ["mira.json", "tobin.json"])

    def test_with_every_memory_damaged_nobody_is_started(self):
        for name in ("Mira", "Tobin"):
            self.memory(name).write_text("{")
        with self.assertLogs("jenbina.minecraft", level="ERROR") as logs:
            self.ready()
        self.assertEqual(self.inhabitants(), [])
        for name in ("Mira", "Tobin"):
            self.assertIn(name, " ".join(logs.output))

    def test_a_memory_that_cannot_be_written_keeps_out_only_its_owner(self):
        self.save_memory("Mira", self_prompt="dig", self_prompting_state=1)
        self.save_memory("Tobin", self_prompt="dig", self_prompting_state=1)
        replace = os.replace

        def full_disk(source, target):
            if Path(target) == self.memory("Mira"):
                raise OSError("no space left")
            replace(source, target)

        with patch("os.replace", side_effect=full_disk):
            with self.assertLogs("jenbina.minecraft", level="ERROR") as logs:
                launcher = self.ready()
        self.assertIn("Mira", " ".join(logs.output))
        self.assertEqual(self.profiles_of(self.inhabitants()[0]), ["tobin.json"])
        self.assertEqual(self.saved_memory("Tobin")["self_prompt"], "")
        launcher.check_inhabitants()            # it can be read, so that is no reason to stop Tobin
        self.assertEqual(self.stopped, [])

    def test_a_profile_without_a_plain_name_is_left_out(self):
        (self.profiles / "mira.json").write_text('{"name": "../Mira"}')
        with self.assertLogs("jenbina.minecraft", level="ERROR") as logs:
            self.ready()
        self.assertIn("mira.json", " ".join(logs.output))
        self.assertEqual(self.profiles_of(self.inhabitants()[0]), ["tobin.json"])

    def test_no_file_is_touched_while_one_of_them_is_alive(self):
        launcher = self.ready()
        self.save_memory("Mira", memory=ERROR_MEMORIES[0], self_prompt="dig", self_prompting_state=1)
        written = self.memory("Mira").read_bytes()
        seen_alive, replaced_while_alive = [], []
        killpg, replace = self.killpg, os.replace

        def look(pgid, sig):
            if self.groups.get(pgid):
                seen_alive.append(self.memory("Mira").read_bytes())
            return killpg(pgid, sig)

        def watched_replace(source, target):
            if "bots" in Path(target).parts and any(self.groups.values()):
                replaced_while_alive.append(target)
            replace(source, target)

        launcher._killpg = look
        self.inhabitants()[0].returncode = 1
        self.time = 601.0
        with patch("os.replace", side_effect=watched_replace):
            self.immortal = True
            with self.assertLogs("jenbina.minecraft", level="ERROR"):
                launcher.ensure_ready()
            launcher.check_inhabitants()
            self.assertEqual(self.memory("Mira").read_bytes(), written)
            self.immortal = False
            launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 2)
        self.assertTrue(seen_alive)
        self.assertEqual(set(seen_alive), {written})
        self.assertEqual(replaced_while_alive, [])
        self.assertEqual(self.saved_memory("Mira")["self_prompt"], "")      # changed, once nobody lived

    def test_a_good_memory_from_before_the_first_start_is_kept(self):
        self.save_memory("Mira", memory="Jenbina likes fog.")
        launcher = self.ready()
        # Her first summary fails before a minute is over.
        self.save_memory("Mira", memory=ERROR_MEMORIES[0])
        self.inhabitants()[0].returncode = 1
        self.time = 601.0
        launcher.ensure_ready()
        self.assertEqual(self.saved_memory("Mira")["memory"], "Jenbina likes fog.")

    def test_mindcraft_somebody_else_started_is_not_limited_and_that_is_said_once(self):
        self.inhabitants_up = True
        with self.assertLogs("jenbina.minecraft", level="WARNING") as logs:
            launcher = self.ready()
            launcher.ensure_ready()
        self.assertEqual(len(logs.output), 1)
        self.assertIn("not limited", logs.output[0])
        self.assertEqual(self.inhabitants(), [])

    def test_checking_never_raises(self):
        self.launcher().check_inhabitants()
        launcher = self.ready()
        self.log.unlink()
        self.log.mkdir()
        launcher.check_inhabitants()


class TestInhabitantsWatcher(InhabitantsCase):
    """The real watcher thread, ticking fast, against fake processes."""

    CALL = TestInhabitantsWatch.CALL

    def watched(self):
        launcher = self.launcher(dict(self.ENV), watch_seconds=0.01)
        launcher.ensure_ready()
        return launcher

    def wait_for(self, condition, seconds=3.0):
        deadline = time.monotonic() + seconds
        while not condition() and time.monotonic() < deadline:
            time.sleep(0.01)
        return condition()

    def test_the_watcher_keeps_the_last_good_memory(self):
        launcher = self.watched()
        self.save_memory("Mira", memory="Jenbina likes fog.")
        kept = self.log.with_name("inhabitants-memory.json")
        self.assertTrue(self.wait_for(lambda: kept.exists() and "fog" in kept.read_text()))

    def test_they_are_watched_between_her_looks(self):
        self.watched()
        self.say_in_log(self.CALL * 61)
        self.assertTrue(self.wait_for(lambda: self.stopped == self.inhabitants()))

    def test_each_start_has_its_own_watcher(self):
        launcher = self.watched()
        for _ in range(2):
            launcher.stop()
            self.time += 3601.0                 # past the pause
            launcher.start()
            launcher.ensure_ready()
        self.assertEqual(len(self.inhabitants()), 3)
        self.stopped.clear()
        self.say_in_log(self.CALL * 61)
        self.assertTrue(self.wait_for(lambda: self.stopped == [self.inhabitants()[2]]))

    def test_stopping_her_world_ends_the_watching(self):
        launcher = self.watched()
        watcher = launcher._watcher
        launcher.stop()
        watcher.join(timeout=3.0)
        self.assertFalse(watcher.is_alive())


if __name__ == "__main__":
    unittest.main()
