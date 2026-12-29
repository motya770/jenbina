# Lasting Friends, Part 1: Company That Stays — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Mira and Tobin are in Jenbina's Minecraft world whenever she is, also after the machine slept, within a soft limit on what they spend.

**Architecture:** `WorldLauncher` keeps starting an unmodified Mindcraft, but two new small files take over what it did badly: `call_meter.py` counts their LLM calls in real time and survives restarts, `inhabitant_files.py` looks after their saved memory. Nothing stops them for good any more: a limit, a crash or a damaged file only delays the next start.

**Tech Stack:** Python 3.10+ (`unittest` under pytest), Mindcraft at the pinned commit, Minecraft Java server 1.21.4.

**Spec:** `docs/plans/2026-12-22-lasting-friends-design.md`, "Part 1". Parts 2 to 4 have their own plans, dated 2026-12-29, and are built in order. This part does not need the others.

## Global Constraints

- Branch `claude/lasting-friends-1` from `main`; one pull request for this part.
- Mindcraft's code is never edited or committed; `allow_insecure_coding` stays `false`. The launcher may write only `minecraft/mindcraft/bots/<Name>/memory.json`.
- Limits, exact: 60 text-writing calls in an hour, 400 in a day; stop at once when either is exceeded; start again only when both counts are below their limit. Pause between two starts 10 minutes, doubling up to 60, back to 10 once they stayed for an hour. Memory renewed every minute. Missing company is a warning after 24 hours, then once a day.
- Limits and pauses go by the wall clock (`time.time`). Only "stayed for an hour" goes by `time.monotonic`.
- No file of an inhabitant is changed while any process of their group is alive. Reading it is allowed.
- No test ever signals a process it did not start itself (Task 4).
- With `JENBINA_WORLD` unset or inhabitants not set up, nothing changes.
- Our own code never logs what is said in the world, nor an API key. Mindcraft's own output (`minecraft/logs/inhabitants.log`, ignored by git) and its memory files do hold what is said; that stays as it is.
- `PYTEST` below means `.venv/bin/python -m pytest -p no:cacheprovider`, from the worktree root (Task 1 makes that environment). The full suite is `PYTEST tests/test_*.py -q`.

## Review Focus

1. **The machine slept through an hour.** The hour has passed for the limit too; they are not stopped for calls made before the sleep. (Task 5, the simulated night.)
2. **Mindcraft's main process died but its agents live on.** They are ended before files are touched, and never run twice. (Task 4.)
3. **`memory.json` is read while Mindcraft is writing it.** A half-written file never replaces the last good memory, and is not reported as damage. (Task 3.)
4. **The clock is set back.** Calls stamped in the future still count and still age out. (Task 2.)
5. **Her mind crashes, or is started again and again with `--once`.** Whoever a crash left running is ended by the next start, and the count, the pause and the "missing since" date survive. (Tasks 2, 4, 5 and 6.)

## Files

| File | Responsibility |
|---|---|
| `core/environment/minecraft/call_meter.py` (new) | Reads the inhabitants' log, counts calls, knows whether there is room. No processes. |
| `core/environment/minecraft/inhabitant_files.py` (new) | Reads, checks, prepares and checkpoints `memory.json`. No processes. |
| `core/environment/minecraft/launcher.py` | Starts and stops; uses the two above. |
| `core/environment/minecraft/provider.py` | Tells the launcher who is there. |
| `tests/test_minecraft_company.py` (new) | Tests for the two new files. |
| `tests/test_minecraft_launcher.py` | Launcher tests; `InhabitantsCase` grows the helpers named below. |

---

### Task 1: An environment that runs the tests

The main checkout's `.venv` cannot start: its Python 3.11.0 needs `/opt/homebrew/opt/openssl@1.1`, which is no longer installed. Do not repair or delete that environment here; it is the owner's.

- [ ] **Step 1: Make one in this worktree** (downloads the packages in `requirements-dev.txt` from PyPI)

```bash
uv venv .venv --python /opt/homebrew/bin/python3.10
uv pip install --python .venv/bin/python -r requirements-dev.txt
```

- [ ] **Step 2: Record the baseline**

Run: `PYTEST tests/test_*.py -q`
Expected: all pass. Write the number of tests into the pull request. If anything fails, stop and report it before changing code.

- [ ] **Step 3: Check nothing is added to git**

Run: `git status --short`
Expected: `.venv` is not listed.

### Task 2: Count their calls in real time

**Files:** Create `core/environment/minecraft/call_meter.py`; test `tests/test_minecraft_company.py`.

**Interfaces — Produces:**

```python
CALLS_PER_HOUR = 60
CALLS_PER_DAY = 400

class CallMeter:
    def __init__(self, log: Path, state: Path, call_mark: bytes, wall: Callable[[], float] = time.time): ...
    def begin(self) -> None            # before a start, with the log already opened for it; the very first one skips what the log holds
    def read(self) -> list[bytes] | None   # new whole lines, counted and saved; None: the calls can no longer be accounted for
    def over(self) -> str | None       # "hour" | "day" | None: more calls than the limit
    def room(self) -> bool             # readable, and both counts below their limit
```

`state` is `{"file": [device, inode], "offset": int, "calls": [epoch seconds, …]}`, written with a temporary file in the same directory and `os.replace`.

Mindcraft keeps writing into the file it was given, also after that was deleted or replaced. So after `begin()`, a log that is missing, is another file than the one noted, or whose count cannot be saved gives `None`, and the launcher stops them. Before the first `begin()`, `read()` returns `[]`. When `begin()` finds another file than the one noted, what was printed in between is unknown: the same as a damaged count.

- [ ] **Step 1: Write the failing tests** (`TestCallMeter`; `self.now` is the wall clock, `CALL = b"Awaiting openai api response from model x\n"`)

```python
def test_calls_count_for_an_hour_and_for_a_day(self):
    self.meter.begin(); self.say(CALL * 61)
    self.assertEqual(len(self.meter.read()), 61)
    self.assertEqual(self.meter.over(), "hour")
    self.now += 3601
    self.assertIsNone(self.meter.over()); self.assertTrue(self.meter.room())

def test_the_day_limit(self):
    self.meter.begin()
    for _ in range(8):                       # 51 an hour: never over the hour's limit
        self.say(CALL * 51); self.meter.read(); self.now += 3601
    self.assertEqual(self.meter.over(), "day")          # 408
    self.now += 86400
    self.assertTrue(self.meter.room())

def test_a_new_meter_goes_on_counting_and_reads_what_was_printed_last(self):
    self.meter.begin(); self.say(CALL * 40); self.meter.read()
    self.say(CALL * 21)                      # printed on the way out, nobody read it
    again = self.new_meter(); again.begin(); again.read()
    self.assertEqual(again.over(), "hour")

def test_a_clock_set_back_neither_frees_nor_freezes_the_count(self):
    self.meter.begin(); self.say(CALL * 61); self.meter.read()
    self.now -= 86400
    self.assertEqual(self.meter.over(), "hour")
    self.now += 3601
    self.assertIsNone(self.meter.over())

def test_a_damaged_count_waits_an_hour(self):
    self.meter.begin(); self.state.write_text("{")
    again = self.new_meter(); again.begin()
    self.assertFalse(again.room()); self.now += 3601; self.assertTrue(again.room())
```

Move these from `TestInhabitantsWatch`, now against the meter: a line still being written is counted once; words said in the world are not a record; a log that was emptied is read from its start; what was there before the first start is not counted. Add, each after `begin()`: a log that was deleted, one that was replaced by a new file, a directory in its place, and a state file that cannot be written (`os.replace` raising `OSError`) all make `read()` return `None` and `room()` `False`; a new `begin()` after a replaced log waits an hour, as after a damaged count.

- [ ] **Step 2: Run** `PYTEST tests/test_minecraft_company.py -q` — Expected: FAIL, no module `call_meter`.
- [ ] **Step 3: Implement `CallMeter`.** Calls stamped later than now are re-stamped to now when they are looked at, which is what lets them age out after the clock was set back. A state file that exists but is unusable starts at the end of the log with 60 calls stamped now. The reading code comes from `_new_log_lines` in `launcher.py`, which stays there until Task 5 replaces it.
- [ ] **Step 4: Run** the same command — Expected: PASS.
- [ ] **Step 5: Commit** `feat: count the inhabitants' LLM calls in real time`

### Task 3: Look after their saved memory

**Files:** Create `core/environment/minecraft/inhabitant_files.py`; test `tests/test_minecraft_company.py`.

**Interfaces — Produces:**

```python
ERROR_MEMORIES = ("My brain disconnected, try again.", "Vision is only supported by certain models.")   # src/models/gpt.js
class UnreadableMemory(Exception): ...
def profile_name(profile: Path) -> str                      # the profile's "name"; ValueError unless plain_name accepts it
def read_memory(path: Path) -> dict | None                  # None: no file yet. Raises UnreadableMemory
def prepare(bots: Path, name: str, last_good: str) -> None  # raises UnreadableMemory; writes only when something changes
class GoodMemories:
    def __init__(self, path: Path, wall: Callable[[], float] = time.time): ...
    def renew(self, bots: Path, names: Iterable[str]) -> None    # never raises
    def get(self, name: str) -> str                              # "" when there is none
```

A readable memory is a JSON object whose `memory` is a string, `null` or absent and whose `turns` is absent or a list of objects, each with a `role` of `system`, `user` or `assistant` and a string `content` (Mindcraft fails on anything else when it next speaks). Everything else is `UnreadableMemory`. `GoodMemories` checks what it reads from its own file too: an entry that is not a string, or is an error line, counts as none.

- [ ] **Step 1: Write the failing tests** (`TestInhabitantFiles`)

```python
def test_a_standing_goal_is_cleared_and_the_rest_stays(self):
    self.save("Mira", memory="Jenbina likes fog.", turns=[{"role": "user", "content": "Hi"}],
              self_prompt="dig forever", self_prompting_state=1, last_sender="Jenbina")
    prepare(self.bots, "Mira", "")
    self.assertEqual(self.load("Mira"), {
        "memory": "Jenbina likes fog.", "turns": [{"role": "user", "content": "Hi"}],
        "self_prompt": "", "self_prompting_state": 0, "last_sender": "Jenbina"})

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
    self.save("Mira", memory="Jenbina likes fog."); self.good.renew(self.bots, ["Mira"])
    for poor in ("", "  ", *ERROR_MEMORIES, None):
        self.save("Mira", memory=poor); self.good.renew(self.bots, ["Mira"])
    self.path("Mira").write_text('{"memory": "Jenbina li')      # caught while it is being written
    self.good.renew(self.bots, ["Mira"])
    self.assertEqual(GoodMemories(self.good_path).get("Mira"), "Jenbina likes fog.")

def test_unreadable_is_not_the_same_as_not_there_yet(self):
    self.assertIsNone(read_memory(self.path("Mira")))
    for text in ("", "{", "[]", '{"memory": 7}', '{"turns": "x"}', '{"turns": [null]}',
                 '{"turns": [{"role": "user"}]}', '{"turns": [{"role": "x", "content": "Hi"}]}'):
        self.path("Mira").parent.mkdir(parents=True, exist_ok=True); self.path("Mira").write_text(text)
        with self.assertRaises(UnreadableMemory): read_memory(self.path("Mira"))

def test_a_failed_write_leaves_the_old_file_whole(self):
    self.save("Mira", memory="A", self_prompt="dig", self_prompting_state=1)
    before = self.path("Mira").read_bytes()
    with patch("os.replace", side_effect=OSError):
        with self.assertRaises(OSError): prepare(self.bots, "Mira", "")
    self.assertEqual(self.path("Mira").read_bytes(), before)
```

- [ ] **Step 2: Run** `PYTEST tests/test_minecraft_company.py -q` — Expected: FAIL, no module `inhabitant_files`.
- [ ] **Step 3: Implement.** One private `_write_whole(path, data)` does the temporary file, `fsync` and `os.replace`; `CallMeter` uses it too.
- [ ] **Step 4: Run** the same command — Expected: PASS.
- [ ] **Step 5: Commit** `feat: keep the inhabitants' memory safe between starts`

### Task 4: Stop all of them, one change at a time

**Files:** Modify `core/environment/minecraft/launcher.py` (`__init__`, `_open_log`, `_launch`, `_end`, `start`, `ensure_ready`, `check_inhabitants`, `start_inhabitants`, `_look_after_inhabitants`, `stop`); test `tests/test_minecraft_launcher.py`.

**Interfaces — Produces:**

- `WorldLauncher(..., killpg: Callable[[int, int], None] | None = None)`; without one, `os.killpg` is looked up when it is needed.
- `WorldLauncher._end_inhabitants(self) -> bool`: `True` when nobody of the group is left.
- `self._company_lock`, held for every start, check and stop of the inhabitants from beginning to end and always taken before `self._lock`. `_look_after_inhabitants` holds it once around check *and* start; both use inner methods that expect it to be held.
- **Stopped stays stopped.** `stop()` first sets `self._closed`, and only the public `start()` clears it. While it is set, `ensure_ready()` raises `WorldUnavailable("Her Minecraft world was stopped.")` and nothing is launched, neither server, bridge nor inhabitants. The host calls `start()` through `MinecraftWorld.start` whenever it takes her over, so nothing else changes for it.
- **The log is the proof that they are gone.** Before a start the launcher opens `inhabitants.log` and takes `fcntl.flock(LOCK_EX | LOCK_NB)` on it; that handle becomes their output, and the launcher closes its own copy right after the launch. Mindcraft's agents inherit the output (`stdio: 'inherit'` in `src/process/agent_process.js`), so the lock is held as long as any of them lives, whatever happened to the launcher. This was tried on macOS on 2026-12-29.
- **`minecraft/logs/inhabitants-run.json`** holds `{"pgid": int | null}` (Task 5 adds to it). `null` is written once the lock is taken, before the launch, and the group's number right after it. So when the log is locked and a number is recorded, that group still has members and its number cannot have been given to anyone else: only then may a launcher that did not start them signal it. A locked log without a number is reported as an error and nobody is started.

**Tests must be unable to signal strangers.** `setUpModule` in `tests/test_minecraft_launcher.py` replaces `os.killpg` with a function that fails the test. Fake process numbers start at 1,000,000,000, above what macOS and Linux can assign. Every launcher in the file, also the ones made in `TestInhabitantsWatcher.watched` and `test_a_node_that_cannot_be_run_fails_nothing`, comes from `self.launcher(env, **changes)`, which passes `killpg=self.killpg`.

`InhabitantsCase` gains: `self.groups: dict[int, set[str]]` (who is alive in each group), `self.stubborn: bool` (ignores `SIGTERM`), `self.immortal: bool` (ignores `SIGKILL` too), `self.signals` (all signals sent, in order, without the probes with 0) and `self.killpg(pgid, sig)`, which raises `ProcessLookupError` for an empty group and appends the group's process to `self.stopped` on its first `SIGTERM`. A fake group keeps an `os.dup` of the output it was given until its last member is gone, so the real lock is tested.

- [ ] **Step 1: Write the failing tests**

```python
def test_agents_left_behind_by_a_dead_main_process_are_ended_before_a_new_start(self):
    launcher = self.ready()
    first = self.inhabitants()[0]
    first.returncode = 1                                   # the main process; its two agents live on
    self.time = 601.0
    launcher.ensure_ready()
    self.assertEqual(self.groups[first.pid], set())
    self.assertEqual(len(self.inhabitants()), 2)

def test_while_one_of_them_cannot_be_ended_nobody_is_started(self):
    launcher = self.ready(); self.immortal = True
    self.inhabitants()[0].returncode = 1; self.time = 601.0
    with self.assertLogs("jenbina.minecraft", level="ERROR"):
        launcher.ensure_ready()
    self.assertEqual(self.signals, [signal.SIGTERM, signal.SIGKILL])
    self.assertEqual(len(self.inhabitants()), 1)

def test_those_a_crashed_launcher_left_are_ended_by_the_next_one(self):
    # The first launcher is dropped without stop(), before their port answers. A second one on the same root:
    # the first group is ended, then a second one started; never two groups alive at once.

def test_a_locked_log_without_a_number_is_left_alone(self):
    # The run file says null: nobody is signalled, nobody is started, one error is logged.

def test_work_already_under_way_starts_nothing_after_a_stop(self):
    # ensure_ready on another thread is held between its check and its start until stop() has returned:
    # no process at all is spawned afterwards. The same for the watcher thread, and for the server and the bridge.

def test_they_come_back_when_her_host_starts_again(self):     # replaces test_they_come_back_with_her_after_a_stop
    launcher = self.ready(); launcher.stop(); self.time = 601.0
    with self.assertRaises(WorldUnavailable): launcher.ensure_ready()
    launcher.start(); launcher.ensure_ready()
    self.assertEqual(len(self.inhabitants()), 2)
```

and one with real processes, `TestRealGroup.test_a_child_that_ignores_sigterm_is_gone_too`: with the real `os.killpg`, spawn `sys.executable -c` with `start_new_session=True`; the parent starts a child, and the child prints its number only after it has installed its handler that ignores `SIGTERM`. Call `_end_inhabitants` with `INHABITANTS_STOP_SECONDS` patched to 1, then poll up to 5 seconds until `os.kill(child, 0)` raises `ProcessLookupError`. A cleanup kills the group in any case.

- [ ] **Step 2: Run** `PYTEST tests/test_minecraft_launcher.py -q` — Expected: the new tests FAIL.
- [ ] **Step 3: Implement `_end_inhabitants`.** `SIGTERM` to the group, then poll every 0.1 s: reap the main process with `poll()`, then `killpg(pgid, 0)`. `ProcessLookupError` means gone. `PermissionError` means not yet: macOS answers so for a group of processes that ended and were not collected. After `INHABITANTS_STOP_SECONDS`, `SIGKILL` and 5 more seconds. The group stays remembered until it is gone, also when the main process ended by itself. The server and the bridge keep `_end`. `test_each_start_has_its_own_watcher` calls `start()` after each `stop()`.
- [ ] **Step 4: Run** the same command — Expected: PASS.
- [ ] **Step 5: Commit** `fix: end every process of the inhabitants before starting them again`

### Task 5: They come back

**Files:** Modify `core/environment/minecraft/launcher.py`; test `tests/test_minecraft_launcher.py`.

**Interfaces — Consumes:** `CallMeter`, `prepare`, `GoodMemories`, `profile_name`, `_end_inhabitants`. **Produces:** `WorldLauncher(..., wall: Callable[[], float] = time.time)`; `INHABITANTS_LONGEST_RETRY_SECONDS = 3600`. Removed: `_inhabitants_stopped_for_good`, `_inhabitants_started`, `_llm_calls`, `_log_offset`, `_new_log_lines`, `INHABITANT_CALLS_PER_HOUR`.

`inhabitants-run.json` becomes `{"pgid": int | null, "started": epoch seconds, "pause": seconds}`. The pause counts from the last start whoever made it and however they stopped, also after `stop()` and in a new process: starting them costs more than 100 embedding calls that the meter cannot see. A `started` in the future counts as now.

`InhabitantsCase` passes `clock=lambda: self.time` and `wall=lambda: 1_000_000.0 + self.time + self.asleep`; `self.asleep` is how long the machine has slept. `self.counted_calls()` reads the calls in `inhabitants-calls.json`.

- [ ] **Step 1: Write the failing tests.** Tests of today that contradict the new rules change with them:

| Test | Change |
|---|---|
| the import and uses of `INHABITANT_CALLS_PER_HOUR` | `CALLS_PER_HOUR` from `call_meter` |
| `test_too_many_calls_by_ones_that_already_died_keeps_them_stopped`, every test named "for good" | replaced by the tests below |
| `test_calls_made_before_a_restart_still_count` | at 9000 seconds the calls have aged out: 3 launches, not 2 |
| `test_a_log_that_cannot_be_read_stops_them` | after 9000 seconds they are back: 2 launches |
| `test_each_start_has_its_own_watcher`, `test_they_come_back_when_her_host_starts_again` | `self.time` moves past the pause before each new start |

```python
def test_over_the_limit_they_are_stopped_and_come_back_when_there_is_room(self):
    launcher = self.ready()
    self.say_in_log(self.CALL * 61); launcher.check_inhabitants()
    self.assertEqual(self.stopped, self.inhabitants())
    self.time = 3000.0; launcher.ensure_ready(); self.assertEqual(len(self.inhabitants()), 1)
    self.time = 3700.0; launcher.ensure_ready(); self.assertEqual(len(self.inhabitants()), 2)

def test_the_night_of_2026_11_19(self):
    launcher = self.ready()
    calls = []                                  # (wall, monotonic) of each call
    for _ in range(36):                         # an hour's restarts look like minutes to a clock that sleeps
        self.asleep += 900.0; self.time += 60.0
        self.say_in_log(self.CALL * 2); calls += [(self.asleep + self.time, self.time)] * 2
        launcher.ensure_ready()
    self.assertTrue(self.old_rule_stops_them([at for _, at in calls]))   # > 60 within 3600 s of monotonic time
    self.assertEqual(self.stopped, [])
    self.assertEqual(len(self.counted_calls()), 72)      # the meter did see them
    self.assertTrue(self.groups[self.inhabitants()[0].pid])

def test_the_pause_doubles_until_they_stay(self):
    # Starts that die at once happen at 0, 600, 1800, 4200, 7800, 11400 seconds; after one that
    # stays 3600 s the next pause is 600 again.

def test_a_new_process_keeps_the_pause(self):
    self.ready().stop(); self.time = 300.0
    again = self.launcher(dict(self.ENV)); again.start(); again.ensure_ready()
    self.assertEqual(len(self.inhabitants()), 1)
    self.time = 601.0; again.ensure_ready(); self.assertEqual(len(self.inhabitants()), 2)

def test_a_damaged_memory_keeps_out_only_its_owner_until_it_is_repaired(self):
    self.memory("Mira").write_text("{")
    with self.assertLogs("jenbina.minecraft", level="ERROR") as logs: launcher = self.ready()
    self.assertEqual(self.profiles_of(self.inhabitants()[0]), ["tobin.json"])
    self.assertIn("Mira", " ".join(logs.output))
    self.memory("Mira").write_text('{"memory": "", "turns": []}')
    launcher.check_inhabitants(); self.time = 601.0; launcher.ensure_ready()
    self.assertEqual(self.profiles_of(self.inhabitants()[1]), ["mira.json", "tobin.json"])

def test_no_file_is_touched_while_one_of_them_is_alive(self):
    # spawn and killpg note the bytes of memory.json: unchanged at every moment a group is alive.

def test_a_good_memory_from_before_the_first_start_is_kept(self):
    # Mira's file holds a good memory; she starts, and her first summary fails before a minute is over (the file then
    # holds an error line). After the next start the good memory is back.
```

Also: a file that cannot be written (`OSError` for Mira only) leaves out only Mira; with every memory damaged nobody is started and both are reported; a log that cannot be read stops them, and they start again once it can; Mindcraft that was not started here is logged once as a warning that says its calls are not limited; the count survives a new `WorldLauncher` on the same root; the watcher renews the last good memory; a stop reads what was printed last; `"!clearChat"` and `"!restart"` are in `blocked_actions`.

- [ ] **Step 2: Run** `PYTEST tests/test_minecraft_launcher.py -q` — Expected: the new tests FAIL.
- [ ] **Step 3: Implement.** Order of a start: the group is gone and the log's lock taken → meter `begin()`, `read()`, `room()` → pause over → `GoodMemories.renew`, then `prepare` each profile, leaving out those that raise → run file → spawn. When it stops half-way, the lock is given back. The meter reads once more after a group has ended, so nothing printed on the way out is missed. `check_inhabitants`: `read()`, then stop when `over()`, when the log is unreadable, when `DROPPED_MARK` was printed, or when an inhabitant left out before is readable again; otherwise `GoodMemories.renew`. State files: `minecraft/logs/inhabitants-calls.json` and `minecraft/logs/inhabitants-memory.json`. When over a limit, log a warning that names the limit and says they come back when there is room.
- [ ] **Step 4: Run** `PYTEST tests/test_minecraft_launcher.py tests/test_minecraft_company.py -q` — Expected: PASS.
- [ ] **Step 5: Commit** `fix: bring the inhabitants back instead of stopping them for good`

### Task 6: Notice who is missing

**Files:** Modify `core/environment/minecraft/launcher.py`, `core/environment/minecraft/provider.py` (`observe`); test `tests/test_minecraft_launcher.py`, `tests/test_minecraft_world.py`.

**Interfaces — Produces:** `WorldLauncher.note_company(self, present: Collection[str]) -> None` (never raises). It expects every profile's name when inhabitants are switched on, set up, and `inhabitants-run.json` names an earlier start (so a new process knows it too). "Missing since" and "last warned" are kept in `minecraft/logs/inhabitants-missing.json`.

- [ ] **Step 1: Write the failing tests**

```python
def test_someone_missing_is_logged_then_a_warning_once_a_day(self):
    launcher = self.ready()
    with self.assertLogs("jenbina.minecraft", level="INFO") as logs: launcher.note_company(["Tobin"])
    self.assertTrue(any("Mira" in line and "INFO" in line for line in logs.output))
    self.asleep += 86400 + 1
    launcher = self.launcher(dict(self.ENV))            # her mind was started again meanwhile
    with self.assertLogs("jenbina.minecraft", level="WARNING") as logs:
        launcher.note_company(["Tobin"]); launcher.note_company(["Tobin"])
    self.assertEqual(len(logs.output), 1)

def test_someone_who_is_back_is_no_longer_missing(self): ...   # seen once: the 24 hours start anew
```

In `test_minecraft_world.py`: `observe` passes the names from `scene.players(observation)`, near and elsewhere, to the launcher, and works with `launcher=None`.

- [ ] **Step 2: Run** both files — Expected: the new tests FAIL.
- [ ] **Step 3: Implement**, calling `note_company` in `observe` after the bridge has answered.
- [ ] **Step 4: Run** both files — Expected: PASS.
- [ ] **Step 5: Commit** `feat: notice when an inhabitant is missing`

### Task 7: Documents and the sleep check

**Files:** Modify `minecraft/README.md` (the limits near lines 153–173, and that goals are cleared), `CLAUDE.md` (structure; the launcher may write Mindcraft's saved memory, never its code; the plans table gets the design and all four plans).

- [ ] **Step 1:** Update both documents. Remove the advice to delete `memory.json` by hand.
- [ ] **Step 2: Run** the full suite, then `graphify update .` — Expected: all pass, count ≥ the baseline of Task 1.
- [ ] **Step 3: Commit** `docs: describe how the inhabitants are kept` and, separately, `chore: refresh the code graph`
- [ ] **Step 4: With the owner:** start her world, see both inhabitants, put the Mac to sleep for 20 minutes, wake it, take one beat. Both must be in the world again within 15 minutes. This uses a few paid calls and the owner's running world, so ask first. Write the result into the pull request.
