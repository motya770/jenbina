"""Start and stop the processes her Minecraft world needs.

Besides her mind, the world is a Minecraft server and the Node bridge that is
her body (see ``minecraft/README.md``). When she starts, whichever of the two
is not already running is started here; when she stops, the ones started here
are stopped, and the ones somebody else started are left alone.

A third process is optional: the inhabitants, an unmodified Mindcraft checkout
that plays the others who live in her world. It is started once the server
answers, watched while it runs, and stopped first. Without it she lives alone
and nothing else changes. They are stopped as a whole: Mindcraft's main process
starts one process per character, and all of them belong to one process group.

Nothing stops them for good. A limit on what they spend (``call_meter``), a
crash or a damaged memory file (``inhabitant_files``) only delays the next start.

Nothing is downloaded and the Minecraft EULA is never accepted here: setting
the world up stays a step its owner takes with ``minecraft/setup_server.sh``
and ``minecraft/setup_inhabitants.sh``.
"""

from __future__ import annotations

import atexit
import fcntl
import json
import logging
import math
import os
import shutil
import signal
import socket
import subprocess
import threading
import time
from pathlib import Path
from typing import Callable, Collection, Mapping
from urllib.parse import urlsplit

from .bridge_client import MinecraftBridge, WorldUnavailable
from .call_meter import CALLS_PER_DAY, CALLS_PER_HOUR, CallMeter
from .inhabitant_files import GoodMemories, UnreadableMemory, _write_whole, prepare, profile_name, read_memory

logger = logging.getLogger("jenbina.minecraft")

LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")
DEFAULT_SERVER_PORT = 25565
DEFAULT_BRIDGE_PORT = 3010
# A server that has to make a new world can take a minute or two to listen.
READY_TIMEOUT_SECONDS = 150.0
POLL_SECONDS = 1.0
# The server saves the world on the way out; the bridge only logs her out.
SERVER_STOP_SECONDS = 30.0
BRIDGE_STOP_SECONDS = 5.0
SETUP_HINT = "Run ./minecraft/setup_server.sh --accept-eula once (see minecraft/README.md)."
BRIDGE_HINT = "Run `npm install` in minecraft/bridge once (see minecraft/README.md)."

# The inhabitants: Mindcraft agents, each its own child of one main process.
DEFAULT_MINDSERVER_PORT = 3011
INHABITANTS_HINT = "Run ./minecraft/setup_inhabitants.sh once (see minecraft/README.md)."
INHABITANTS_LOG = "inhabitants.log"
# Which process group they are, when they were last started and how long after
# that they may be started again: ``{"pgid", "started", "pause"}``. A pause of 0
# means they have stayed since, and the doubling starts over.
INHABITANTS_RUN_FILE = "inhabitants-run.json"
# Their calls of the last day, and the last good memory of each of them.
INHABITANTS_CALLS_FILE = "inhabitants-calls.json"
INHABITANTS_MEMORY_FILE = "inhabitants-memory.json"
# Since when each of them has been missing, and when that was last warned of.
INHABITANTS_MISSING_FILE = "inhabitants-missing.json"
MISSING_WARNING_SECONDS = 86400.0
# Started again no sooner than this after the last start, so a crash on
# start-up cannot become a loop. It doubles with each start, up to the longest,
# until they have stayed for STAYED_SECONDS.
INHABITANTS_RETRY_SECONDS = 600.0
INHABITANTS_LONGEST_RETRY_SECONDS = 3600
INHABITANTS_STAYED_SECONDS = 3600.0
INHABITANTS_STOP_SECONDS = 10.0
# How long after SIGKILL, and how often it is looked whether they are gone.
INHABITANTS_KILL_SECONDS = 5.0
GONE_POLL_SECONDS = 0.1
STOPPED_MESSAGE = "Her Minecraft world was stopped."
WATCH_SECONDS = 60.0
# What Mindcraft prints for each request to its LLM, and when it gives up on
# an agent that keeps leaving the world. Both belong to the pinned commit.
# A record is recognised by how its line begins, so the words can never be
# put there by something said in the world (Mindcraft logs what is said).
LLM_CALL_MARK = b"Awaiting openai api response"
DROPPED_MARK = b"Agent process exited too quickly"
# Written by setup_inhabitants.sh as its last step.
READY_MARK = ".jenbina-ready"
# Mindcraft's own defaults, then what an inhabitant of her world must never do:
# start talks by itself, attack her, write code, forget what it remembers or
# restart itself. (`!goal` cannot be blocked.)
BLOCKED_ACTIONS = (
    "!checkBlueprint", "!checkBlueprintLevel", "!getBlueprint", "!getBlueprintLevel",
    "!startConversation", "!attackPlayer", "!newAction", "!clearChat", "!restart",
)
# All that is handed to Mindcraft from her environment: it is someone else's
# code, and needs her OpenAI key and nothing else of hers.
INHABITANT_ENV = ("PATH", "HOME", "USER", "LOGNAME", "SHELL", "LANG", "LC_ALL", "LC_CTYPE", "TMPDIR",
                  "OPENAI_API_KEY", "OPENAI_ORG_ID")


def repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def is_local(host: str | None) -> bool:
    return (host or "").strip().lower() in LOCAL_HOSTS


def port_open(host: str, port: int, timeout: float = 0.5) -> bool:
    """True when something accepts connections there."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def server_port(properties: Path, env: Mapping[str, str]) -> int:
    """The port the server listens on: ``MC_PORT``, else ``server.properties``."""
    try:
        if env.get("MC_PORT"):
            return int(env["MC_PORT"])
        for line in properties.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == "server-port" and value.strip():
                return int(value.strip())
    except (OSError, ValueError):
        pass
    return DEFAULT_SERVER_PORT


def inhabitant_settings(server_port: int, mindserver_port: int) -> dict:
    """Mindcraft's settings for her world, passed to it as ``SETTINGS_JSON``.

    Everything stays on this machine, no code is ever written or run by an
    agent, and an agent speaks only when it is spoken to.
    """
    return {
        "host": "127.0.0.1",
        "port": server_port,
        "auth": "offline",
        "minecraft_version": "1.21.4",
        "base_profile": "survival",
        "allow_insecure_coding": False,
        "allow_vision": False,
        "only_chat_with": [],
        "init_message": "",
        "narrate_behavior": False,
        "load_memory": True,
        "max_commands": 3,
        "auto_open_ui": False,
        "mindserver_port": mindserver_port,
        "blocked_actions": list(BLOCKED_ACTIONS),
    }


class WorldLauncher:
    """Owns the server, bridge and inhabitants processes this process started."""

    def __init__(
        self, root: Path, bridge: MinecraftBridge, *,
        env: Mapping[str, str] | None = None,
        spawn: Callable[..., subprocess.Popen] = subprocess.Popen,
        is_port_open: Callable[[str, int], bool] = port_open,
        which: Callable[[str], str | None] = shutil.which,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        watch_seconds: float | None = WATCH_SECONDS,
        killpg: Callable[[int, int], None] | None = None,
        wall: Callable[[], float] = time.time,
    ):
        self.root = Path(root)
        self.bridge = bridge
        self.env = dict(os.environ if env is None else env)
        self._spawn = spawn
        self._is_port_open = is_port_open
        self._which = which
        self._sleep = sleep
        self._clock = clock
        # Limits and pauses go by the wall clock: a machine that slept through
        # an hour has had that hour.
        self._wall = wall
        # ``None``: ``os.killpg``, looked up when it is needed.
        self._killpg = killpg
        # Held for every start, check and stop of the inhabitants from beginning
        # to end, and always taken before ``_lock``. Both can be re-entered,
        # because a signal handler that stops her world runs on the thread it
        # interrupted.
        self._company_lock = threading.RLock()
        self._lock = threading.RLock()
        # Stopped stays stopped: set by ``stop``, cleared only by ``start``.
        self._closed = False
        self._server: subprocess.Popen | None = None
        self._bridge: subprocess.Popen | None = None
        self._inhabitants: subprocess.Popen | None = None
        # Their process group, remembered until nobody of it is left.
        self._group: int | None = None
        # When this process started them, by ``clock``; ``None`` once it is
        # noted that they stayed. Who was started, and who was left out because
        # their memory could not be read.
        self._started_at: float | None = None
        self._names: list[str] = []
        self._unreadable: list[str] = []
        self._said: set[str] = set()
        # How often the inhabitants are checked between beats; ``None`` leaves
        # the checking to ``ensure_ready``.
        self._watch_seconds = watch_seconds
        self._watch_stop = threading.Event()
        self._watcher: threading.Thread | None = None
        self._logs: list = []
        self._atexit = False
        self.server_dir = self.root / "minecraft" / "server"
        self.bridge_dir = self.root / "minecraft" / "bridge"
        self.log_dir = self.root / "minecraft" / "logs"
        self.server_host = self.env.get("MC_HOST") or "127.0.0.1"
        self.server_port = server_port(self.server_dir / "server.properties", self.env)
        self.bridge_port = urlsplit(bridge.base_url).port or DEFAULT_BRIDGE_PORT
        self.mindcraft_dir = self.root / "minecraft" / "mindcraft"
        self.profiles_dir = self.root / "minecraft" / "inhabitants"
        # The Node that setup_inhabitants.sh installs when the machine's own does not suit.
        self.private_node = self.root / "minecraft" / "mindcraft-node" / "node_modules" / "node" / "bin" / "node"
        self.mindserver_port = DEFAULT_MINDSERVER_PORT
        self.bots_dir = self.mindcraft_dir / "bots"
        self._meter = CallMeter(self.log_dir / INHABITANTS_LOG, self.log_dir / INHABITANTS_CALLS_FILE,
                                LLM_CALL_MARK, wall=wall)
        self._good = GoodMemories(self.log_dir / INHABITANTS_MEMORY_FILE, wall=wall)

    # -- what is running ----------------------------------------------------

    def server_running(self) -> bool:
        return self._is_port_open(self.server_host, self.server_port)

    def bridge_running(self) -> bool:
        try:
            self.bridge.health()
            return True
        except WorldUnavailable:
            return False

    def _server_problems(self) -> list[str]:
        problems = []
        if not (self.server_dir / "server.jar").is_file():
            problems.append(f"Her Minecraft server is not set up. {SETUP_HINT}")
        else:
            try:
                eula = (self.server_dir / "eula.txt").read_text(encoding="utf-8")
            except OSError:
                eula = ""
            if not any(line.strip() == "eula=true" for line in eula.splitlines()):
                problems.append(f"The Minecraft EULA is not accepted yet. {SETUP_HINT}")
        if self._which("java") is None:
            problems.append("Java is not installed; the Minecraft server needs Java 21 or newer.")
        return problems

    def _bridge_problems(self) -> list[str]:
        problems = []
        if not (self.bridge_dir / "node_modules").is_dir():
            problems.append(f"The bridge's packages are not installed. {BRIDGE_HINT}")
        if self._which("node") is None:
            problems.append("Node is not installed; the bridge needs Node 18 or newer.")
        return problems

    # -- starting -----------------------------------------------------------

    def _open_log(self, name: str):
        self.log_dir.mkdir(parents=True, exist_ok=True)
        handle = open(self.log_dir / name, "ab")
        self._logs.append(handle)
        return handle

    def _launch(self, command: list[str], log_name: str, env: dict,
                cwd: Path | None = None, output=None) -> subprocess.Popen:
        if not self._atexit:
            # A crash on the way out must not leave a server running for nobody.
            atexit.register(self.stop)
            self._atexit = True
        return self._spawn(
            command, cwd=str(cwd or self.root), env=env, stdin=subprocess.DEVNULL,
            stdout=output if output is not None else self._open_log(log_name), stderr=subprocess.STDOUT,
            # Its own session: Ctrl-C reaches her mind first, which logs her
            # out and then stops these in order.
            start_new_session=True,
        )

    @staticmethod
    def _exited(process: subprocess.Popen | None) -> bool:
        return process is not None and process.poll() is not None

    def start(self) -> None:
        """Start whichever of the server and the bridge is not running.

        Returns as soon as they are launched, not when they are ready; see
        ``ensure_ready``. Raises ``WorldUnavailable`` when something they need
        is missing, with what to do about it. Only this undoes ``stop``.
        """
        with self._lock:
            self._closed = False
            self._start_world()

    def _refuse_when_closed(self) -> None:
        if self._closed:
            raise WorldUnavailable(STOPPED_MESSAGE)

    def _start_world(self) -> None:
        """``start`` without reopening a stopped world. With ``_lock`` held."""
        self._refuse_when_closed()
        if self._exited(self._server):
            self._server = None
        if self._exited(self._bridge):
            self._bridge = None
        need_server = (self._server is None and is_local(self.server_host)
                       and not self.server_running())
        need_bridge = self._bridge is None and not self.bridge_running()
        problems = (self._server_problems() if need_server else []) + \
                   (self._bridge_problems() if need_bridge else [])
        if problems:
            raise WorldUnavailable(" ".join(problems))
        if need_server:
            self._refuse_when_closed()     # a stop may have come while it was looked
            logger.info("Starting her Minecraft server on port %s.", self.server_port)
            self._server = self._launch(
                [str(self.root / "minecraft" / "run_server.sh")], "server.log", dict(self.env))
        if need_bridge:
            self._refuse_when_closed()
            logger.info("Starting the bridge on port %s.", self.bridge_port)
            env = dict(self.env)
            env.setdefault("MC_PORT", str(self.server_port))
            env["BRIDGE_PORT"] = str(self.bridge_port)
            self._bridge = self._launch(
                ["node", str(self.bridge_dir / "bridge.js")], "bridge.log", env)

    def ensure_ready(self, timeout: float = READY_TIMEOUT_SECONDS) -> None:
        """Start what is missing and wait until the world can be joined.

        Costs two quick local checks when everything is already up. Raises
        ``WorldUnavailable`` if the world is not ready within ``timeout``, or
        was stopped.
        """
        self._refuse_when_closed()
        if self.bridge_running() and (not is_local(self.server_host) or self.server_running()):
            self._look_after_inhabitants()
            self._refuse_when_closed()
            return
        with self._lock:
            self._start_world()
        deadline = self._clock() + timeout
        while True:
            self._refuse_when_closed()
            if self._exited(self._server):
                raise WorldUnavailable(
                    "Her Minecraft server stopped while starting; see minecraft/logs/server.log.")
            if self._exited(self._bridge):
                raise WorldUnavailable(
                    "The bridge stopped while starting; see minecraft/logs/bridge.log.")
            if (not is_local(self.server_host) or self.server_running()) and self.bridge_running():
                # They are not waited for: she can look at once, and sees them when they arrive.
                self._look_after_inhabitants()
                self._refuse_when_closed()
                return
            if self._clock() >= deadline:
                raise WorldUnavailable("Her Minecraft world is still starting.")
            self._sleep(POLL_SECONDS)

    # -- the inhabitants ----------------------------------------------------

    def inhabitants_set_up(self) -> bool:
        """Mindcraft is installed and there is at least one character to play."""
        return ((self.mindcraft_dir / "main.js").is_file()
                and (self.mindcraft_dir / "node_modules").is_dir()
                # A setup that stopped half-way leaves the first two behind.
                and (self.mindcraft_dir / READY_MARK).is_file()
                and any(self.profiles_dir.glob("*.json")))

    def inhabitants_running(self) -> bool:
        """Something answers on Mindcraft's own port (it binds ``localhost`` only)."""
        return self._is_port_open("localhost", self.mindserver_port)

    def _say_once(self, key: str, message: str, level: int = logging.INFO) -> None:
        if key not in self._said:
            self._said.add(key)
            logger.log(level, message)

    def _inhabitant_node(self) -> str | None:
        if self.env.get("MINDCRAFT_NODE"):
            return self.env["MINDCRAFT_NODE"]
        if self.private_node.is_file():
            return str(self.private_node)
        return "node" if self._which("node") is not None else None

    def start_inhabitants(self) -> bool:
        """Start the others who live in her world, if they can be. Never raises.

        Returns whether they were launched now. When something they need is
        missing she simply lives alone; what is missing is logged once.
        """
        try:
            with self._company_lock:
                return self._start_inhabitants()
        except Exception:
            logger.exception("Could not start the inhabitants of her Minecraft world.")
            return False

    def _start_inhabitants(self) -> bool:
        """With ``_company_lock`` held."""
        if self._closed or self.env.get("JENBINA_MINECRAFT_INHABITANTS", "1") == "0":
            return False
        if not is_local(self.server_host):
            return False
        if self._group is not None:
            if self._inhabitants is not None and self._inhabitants.poll() is None:
                return False
            if not self._end_remains():
                return False
        if not self.server_running():
            return False
        if not self.inhabitants_set_up():
            self._say_once("setup", f"She lives alone in her world: Mindcraft is not set up. {INHABITANTS_HINT}")
            return False
        # Before anything else: whoever an earlier run left behind is ended.
        output = self._take_log()
        if output is None:
            return False
        try:
            return self._launch_inhabitants(output)
        finally:
            output.close()      # theirs now: whoever of them lives holds the lock

    def _launch_inhabitants(self, output) -> bool:
        """With nobody of theirs alive and their log held by ``output``."""
        if self.inhabitants_running():
            # Somebody else's; used and left running.
            self._say_once("unlimited", "Mindcraft that was not started here is running; its LLM calls "
                                        "are not limited.", logging.WARNING)
            return False
        if not self.env.get("OPENAI_API_KEY"):
            self._say_once("key", "She lives alone in her world: the inhabitants need OPENAI_API_KEY "
                                  "in the environment her mind is started with.")
            return False
        node = self._inhabitant_node()
        if node is None:
            self._say_once("node", "She lives alone in her world: Node is not installed.")
            return False
        self._meter.begin()
        if self._meter.read() is None:
            self._say_once("count", "The inhabitants are not started: their LLM calls cannot be accounted "
                                    "for; see minecraft/logs/.", logging.WARNING)
            return False
        if not self._meter.room():
            self._say_once("room", "The inhabitants wait until there is room under the limit on their "
                                   "LLM calls.")
            return False
        now = self._wall()
        last = self._last_start()
        pause = INHABITANTS_RETRY_SECONDS
        if last is not None:
            started, waited = last
            wait = min(max(waited, INHABITANTS_RETRY_SECONDS), INHABITANTS_LONGEST_RETRY_SECONDS)
            if now - started < wait:
                return False
            if waited:
                pause = min(wait * 2, INHABITANTS_LONGEST_RETRY_SECONDS)
        chosen = self._prepare_memories()
        if not chosen:
            return False
        env = {key: self.env[key] for key in INHABITANT_ENV if self.env.get(key)}
        env["SETTINGS_JSON"] = json.dumps(inhabitant_settings(self.server_port, self.mindserver_port))
        self._write_run(None, now, pause)
        if self._closed:
            return False
        logger.info("Starting the inhabitants of her world (%s).", ", ".join(self._names))
        process = self._launch(
            [node, "main.js", "--profiles", *chosen], INHABITANTS_LOG, env,
            cwd=self.mindcraft_dir, output=output)
        # Its own session, so the group bears the main process's number.
        self._inhabitants, self._group = process, process.pid
        self._started_at = self._clock()
        if self._closed:        # stopped from a signal handler while they were starting
            self._end_inhabitants()
            return False
        self._watch(process)
        self._write_run(process.pid, now, pause)
        return True

    def _prepare_memories(self) -> list[str]:
        """The profiles of those who can be started, their memories made ready.

        Only while nobody of theirs is alive.
        """
        found = []
        for profile in sorted(self.profiles_dir.glob("*.json")):
            try:
                found.append((profile_name(profile), str(profile)))
            except (OSError, ValueError):
                self._say_once(f"profile {profile.name}", f"{profile.name} does not give a plain Minecraft "
                               "name; that one is left out.", logging.ERROR)
        self._good.renew(self.bots_dir, [name for name, _ in found])
        chosen, self._names, unreadable = [], [], []
        for name, profile in found:
            try:
                prepare(self.bots_dir, name, self._good.get(name))
            except UnreadableMemory as error:
                unreadable.append(name)
                if name not in self._unreadable:        # said once, until it was fine again
                    logger.error("%s is left out until their saved memory is repaired or removed: %s.",
                                 name, error)
                continue
            except OSError:
                logger.exception("%s is left out: their saved memory cannot be written.", name)
                continue
            chosen.append(profile)
            self._names.append(name)
        self._unreadable = unreadable
        return chosen

    def _repaired(self) -> list[str]:
        """Who was left out for a memory that can be read again."""
        repaired = []
        for name in self._unreadable:
            try:
                read_memory(self.bots_dir / name / "memory.json")
            except UnreadableMemory:
                continue
            repaired.append(name)
        return repaired

    # -- who of them is alive -------------------------------------------------

    def _take_log(self):
        """Their log, opened and locked for the next start; ``None`` while any
        of the last ones may still live.

        Mindcraft's agents inherit its output, so the lock on it lasts as long
        as one of them does, whatever happened to whoever started them.
        """
        self.log_dir.mkdir(parents=True, exist_ok=True)
        handle = open(self.log_dir / INHABITANTS_LOG, "ab")
        try:
            if self._lock_log(handle):
                return handle
            # Locked, so the group written down still has members and its number
            # cannot have been given to anyone else.
            pgid = self._recorded_group()
            ended = True
            if pgid is not None:
                logger.warning("The inhabitants an earlier run left behind are still alive; ending them.")
                self._group = pgid
                ended = self._end_inhabitants()
                if ended and self._lock_log(handle):
                    return handle
            if ended:       # one that would not end has been reported already
                self._say_once("held", "Somebody still writes to minecraft/logs/inhabitants.log and cannot be "
                                       "ended from here; nobody is started while they live. End them with: "
                                       'pkill -f "main.js --profiles"', logging.ERROR)
        except BaseException:
            handle.close()
            raise
        handle.close()
        return None

    @staticmethod
    def _lock_log(handle) -> bool:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return False
        return True

    # -- what is written down about the last start ----------------------------

    def _read_run(self) -> dict:
        try:
            data = json.loads((self.log_dir / INHABITANTS_RUN_FILE).read_bytes())
        except (OSError, ValueError, RecursionError):
            return {}
        return data if isinstance(data, dict) else {}

    def _write_run(self, pgid: int | None, started: float, pause: float) -> None:
        data = {"pgid": pgid, "started": started, "pause": pause}
        _write_whole(self.log_dir / INHABITANTS_RUN_FILE, json.dumps(data).encode())

    def _last_start(self) -> tuple[float, float] | None:
        """When they were last started, by anyone, and the pause that followed."""
        data = self._read_run()
        started, pause = data.get("started"), data.get("pause")
        if not all(type(value) in (int, float) and math.isfinite(value) for value in (started, pause)):
            return None
        now = self._wall()
        if started > now:       # the clock was set back: it counts as now
            started = now
            self._write_run(data.get("pgid"), started, pause)
        return started, pause

    def _recorded_group(self) -> int | None:
        """The group written down at the last start, if it is one to signal."""
        pgid = self._read_run().get("pgid")
        # 0 and 1 stand for more than one group, and ours is never theirs.
        if type(pgid) is not int or pgid <= 1 or pgid == os.getpgrp():
            return None
        return pgid

    def _note_stayed(self) -> None:
        """After an hour of running time the pauses start over."""
        if self._started_at is None or self._clock() - self._started_at < INHABITANTS_STAYED_SECONDS:
            return
        try:
            last = self._last_start()
            if last is not None:
                self._write_run(self._group, last[0], 0)
        except OSError:
            logger.exception("Could not note that the inhabitants have stayed.")
            return              # tried again at the next check
        self._started_at = None

    # -- ending them ----------------------------------------------------------

    def _end_remains(self) -> bool:
        """End what is left of a start whose main process is gone."""
        if self._inhabitants is not None and self._inhabitants.poll() is not None:
            logger.warning("The inhabitants of her world stopped; see minecraft/logs/%s.", INHABITANTS_LOG)
        return self._end_inhabitants()

    def _end_inhabitants(self) -> bool:
        """End every process of their group. ``True`` when nobody of it is left.

        With ``_company_lock`` held. The group stays remembered until it is gone.
        """
        pgid, process = self._group, self._inhabitants
        if pgid is None:
            return True
        killpg = self._killpg or os.killpg

        def send(sig: int) -> bool:
            """Signal the group; ``False`` when nobody of it is left."""
            try:
                killpg(pgid, sig)
            except ProcessLookupError:
                return False
            except PermissionError:
                pass        # macOS says this of processes that ended and were not collected
            return True

        for sig, patience in ((signal.SIGTERM, INHABITANTS_STOP_SECONDS),
                              (signal.SIGKILL, INHABITANTS_KILL_SECONDS)):
            alive = send(sig)
            deadline = self._clock() + patience
            while alive:
                if process is not None:
                    process.poll()      # collect the main process, or it counts as a member
                alive = send(0)
                if not alive or self._clock() >= deadline:
                    break
                self._sleep(GONE_POLL_SECONDS)
            if not alive:
                self._group = self._inhabitants = self._started_at = None
                self._meter.read()      # nothing printed on the way out is missed
                return True
        logger.error("Some of the inhabitants of her world could not be ended (process group %d); "
                     "nobody is started while they live.", pgid)
        return False

    def _watch(self, process) -> None:
        """Check on this start of the inhabitants every so often.

        Each start has a watcher of its own, which ends when that process is
        no longer the one running, so none is ever left unwatched.
        """
        if self._watch_seconds is None:
            return
        self._watch_stop.set()
        self._watch_stop = stop = threading.Event()

        def watch() -> None:
            while not stop.wait(self._watch_seconds):
                if self._inhabitants is not process:
                    return
                self.check_inhabitants()

        self._watcher = threading.Thread(target=watch, name="jenbina-inhabitants-watch", daemon=True)
        self._watcher.start()

    def check_inhabitants(self) -> None:
        """Stop the inhabitants when they cost too much or one has dropped out.

        Called every minute while they run, and before each look at the world.
        Never raises.
        """
        try:
            with self._company_lock:
                self._check_inhabitants()
        except Exception:
            logger.exception("Could not check on the inhabitants of her Minecraft world.")

    def _check_inhabitants(self) -> bool:
        """With ``_company_lock`` held. ``False`` when some could not be ended."""
        if self._group is None:
            return True
        if self._inhabitants is None or self._inhabitants.poll() is not None:
            return self._end_remains()
        self._note_stayed()
        lines = self._meter.read()
        over = self._meter.over()
        if lines is None:
            # Unwatched, nothing would bound what they spend.
            logger.error("The inhabitants of her world can no longer be watched (their log cannot be read, "
                         "or the count cannot be saved) and were stopped. They come back when it can; "
                         "see minecraft/logs/%s.", INHABITANTS_LOG)
        elif over:
            logger.warning("The inhabitants of her world made more than %s and were stopped. "
                           "They come back when there is room.",
                           f"{CALLS_PER_HOUR} LLM calls in an hour" if over == "hour"
                           else f"{CALLS_PER_DAY} LLM calls in a day")
        elif any(line.startswith(DROPPED_MARK) for line in lines):
            logger.warning("An inhabitant dropped out of her world; they will all be started again.")
        elif repaired := self._repaired():
            logger.info("The saved memory of %s can be read again; the inhabitants will all be started again.",
                        ", ".join(repaired))
        else:
            self._good.renew(self.bots_dir, self._names)
            return True
        ended = self._end_inhabitants()
        if ended and lines is None:
            self._note_log_again()
        return ended

    def _note_log_again(self) -> None:
        """Start counting in the log as it is now, so that the hour of waiting
        for what was not seen begins when they stopped."""
        try:
            with open(self.log_dir / INHABITANTS_LOG, "ab"):
                self._meter.begin()
        except OSError:
            pass        # the next start tries again

    def _look_after_inhabitants(self) -> None:
        with self._company_lock:
            try:
                if self._check_inhabitants():
                    self._start_inhabitants()
            except Exception:
                logger.exception("Could not look after the inhabitants of her Minecraft world.")

    # -- who is missing -----------------------------------------------------

    def note_company(self, present: Collection[str]) -> None:
        """Note who of the inhabitants is not in her world. Never raises.

        ``present`` holds the names she saw when she looked. Who is missing is
        logged, and after a day warned of, once a day.
        """
        try:
            self._note_company(present)
        except Exception:
            logger.exception("Could not note who is missing from her world.")

    def _expected_company(self) -> list[str]:
        """Who should be there: nobody until they were started at least once."""
        if (self.env.get("JENBINA_MINECRAFT_INHABITANTS", "1") == "0" or not is_local(self.server_host)
                or not self.inhabitants_set_up() or "started" not in self._read_run()):
            return []
        names = []
        for profile in sorted(self.profiles_dir.glob("*.json")):
            try:
                names.append(profile_name(profile))
            except (OSError, ValueError):
                continue        # reported when they are started
        return names

    def _note_company(self, present: Collection[str]) -> None:
        expected = self._expected_company()
        if not expected:
            return
        path = self.log_dir / INHABITANTS_MISSING_FILE
        try:
            kept = json.loads(path.read_bytes())
        except (OSError, ValueError, RecursionError):
            kept = {}
        if not isinstance(kept, dict):
            kept = {}
        now = self._wall()

        def moment(value) -> float | None:
            if type(value) not in (int, float) or not math.isfinite(value):
                return None
            return min(value, now)      # a clock set back must not put the warning off

        missing = {}
        for name in expected:
            if name in present:
                continue
            entry = kept.get(name) if isinstance(kept.get(name), dict) else {}
            since, warned = moment(entry.get("since")), moment(entry.get("warned"))
            since = now if since is None else since
            if now - since >= MISSING_WARNING_SECONDS and (
                    warned is None or now - warned >= MISSING_WARNING_SECONDS):
                logger.warning("%s has been missing from her world for more than a day; "
                               "see minecraft/logs/%s.", name, INHABITANTS_LOG)
                warned = now
            else:
                logger.info("%s is missing from her world.", name)
            missing[name] = {"since": since, "warned": warned}
        if missing != kept:
            _write_whole(path, json.dumps(missing).encode())

    # -- stopping -----------------------------------------------------------

    @staticmethod
    def _end(process: subprocess.Popen | None, patience: float) -> None:
        if process is None or process.poll() is not None:
            return
        try:
            process.terminate()
            try:
                process.wait(timeout=patience)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        except Exception:
            logger.exception("Could not stop a process of her Minecraft world.")

    def stop(self) -> None:
        """Stop the processes started here. Never raises; safe to call twice.

        Nothing is started afterwards, also not by work already under way,
        until ``start`` is called again.
        """
        self._closed = True
        # The inhabitants first, then the bridge, so everyone has left before
        # the world closes. Taking their lock waits for a start in progress.
        with self._company_lock:
            with self._lock:
                bridge, server = self._bridge, self._server
                self._bridge = self._server = None
                logs, self._logs = self._logs, []
                self._watch_stop.set()
            if bridge is not None or server is not None or self._group is not None:
                logger.info("Stopping her Minecraft world.")
            try:
                self._end_inhabitants()
            except Exception:
                logger.exception("Could not stop the inhabitants of her Minecraft world.")
        self._end(bridge, BRIDGE_STOP_SECONDS)
        self._end(server, SERVER_STOP_SECONDS)
        for handle in logs:
            try:
                handle.close()
            except Exception:
                pass
