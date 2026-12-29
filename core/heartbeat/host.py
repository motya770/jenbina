"""Own the single live mind, its process lease, and its continuous rhythm."""

from __future__ import annotations

import atexit
import logging
import sys
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Callable, Iterator

from langchain_core.callbacks import BaseCallbackHandler

from core.friends.move import move_once
from core.friends.store import FriendStore
from core.cognition.meta_cognition import MetaCognitiveSystem
from core.heartbeat.adoption import adopt_existing
from core.heartbeat.being import build_person
from core.heartbeat.outreach import choose_outreach_target
from core.heartbeat.rhythm import (
    ASLEEP, AWAKE, BEAT, FALL_ASLEEP, SLEEP_TICK, WAIT, WAKE,
    RhythmConfig, Situation, Step, beats_today, decide, lost_time, next_beat_at,
)
from core.heartbeat.store import BeingStore, address_name, make_owner_id
from core.memory.autobiography import Autobiography, life_day, day_start, look_back, make_day_review
from core.person.person import Person
from core.simulation_runner import run_single_iteration_headless
from core.timeline import LifeEventLog, format_duration, make_body, make_gap, make_sleep, make_wake


logger = logging.getLogger("jenbina.heartbeat")

# How long interpreter exit waits for the mind lock before abandoning a beat.
EXIT_PATIENCE_SECONDS = 3.0
PULSE_THREAD = "jenbina-pulse"
PULSE_JOIN_SECONDS = 5.0      # the longest stop() waits for a pulse to end
# Renews the lease for one moment taken by a host that runs no threads.
MOMENT_PULSE_THREAD = "jenbina-moment-pulse"


class NotHostingError(RuntimeError):
    """She is not (or no longer) living in this process."""


class ChatRefused(Exception):
    """A message refused under the mind lock; ``notice`` says why, kindly."""

    def __init__(self, notice: str):
        super().__init__(notice)
        self.notice = notice


_PROCESS_HOST = "_jenbina_process_host"


def process_host(build: Callable[[], "JenbinaHost"]) -> "JenbinaHost":
    """The one host of this process, built on first use.

    Kept on ``sys`` rather than in a module global or a Streamlit cache: both
    of those are dropped by a hot reload or a cache clear while the first
    host's threads keep running and holding the lease, which would leave the
    replacement host locked out of its own process.
    """
    lock = sys.__dict__.setdefault(_PROCESS_HOST + "_lock", threading.Lock())
    with lock:
        host = sys.__dict__.get(_PROCESS_HOST)
        if host is None:
            host = build()
            sys.__dict__[_PROCESS_HOST] = host
        return host


@dataclass(frozen=True)
class Tenure:
    """One takeover of her, from winning the lease to losing it. Whatever can
    outlive it is tied to it, not to the host, which may win her again."""
    owner: str
    stop: threading.Event


@dataclass
class ChatTurn:
    person_key: str
    user_id: int
    woken: bool
    last_responses: dict
    history: list
    event_log: LifeEventLog
    # How she addresses this person; their key identifies them.
    display_name: str = "User"


def holds_key(person, key: str) -> bool:
    """Whether ``person`` already keeps anything under ``key``."""
    check = getattr(type(person), "holds_person_key", None)
    return check is not None and check(person, key) is True


@dataclass
class HeartStatus:
    hosting: bool
    holder: str | None
    phase: str
    phase_since: datetime
    last_beat_at: datetime | None
    next_beat_at: datetime | None
    note: str
    busy: bool
    stage: str
    step_requested: bool = False   # an admin asked for a moment; the heart has not started it yet


class _MindLockRelease(BaseCallbackHandler):
    """Lets go of the mind lock while a beat only waits for an LLM.

    A moment of her life is about eight LLM calls and a minute or two, nearly
    all of it waiting on the network. Holding the mind lock through that wait made a
    chat message queue behind the whole moment. The beat thread now releases
    the lock for the length of each LLM wait and takes it back before it
    touches her state again, so a message is answered in between: she thinks
    in steps and can talk between them.

    Attached to the host's LLMs as a LangChain callback. It acts only on the
    thread that is running the beat; a chat turn calling the same LLM keeps
    the lock, so a beat never runs inside someone's conversation.
    """

    def __init__(self, host):
        self.host = host
        self._local = threading.local()

    def release(self) -> None:
        if self.host._beat_thread is not threading.current_thread():
            return
        if getattr(self._local, "released", False):
            return
        try:
            self.host.lock.release()
        except RuntimeError:                      # this thread does not hold it
            return
        self._local.released = True

    def retake(self) -> None:
        if getattr(self._local, "released", False):
            self.host.lock.acquire()
            self._local.released = False

    @contextmanager
    def waiting(self) -> Iterator[None]:
        """For the beat's own waits that are not a single LLM call on its
        thread, such as joining the calls it runs in parallel."""
        self.release()
        try:
            yield
        finally:
            self.retake()

    def on_llm_start(self, serialized, prompts, **kwargs) -> None:
        self.release()

    def on_chat_model_start(self, serialized, messages, **kwargs) -> None:
        self.release()

    def on_llm_end(self, response, **kwargs) -> None:
        self.retake()

    def on_llm_error(self, error, **kwargs) -> None:
        self.retake()


class _StatusSink:
    def __init__(self, host):
        self.host = host

    def stage(self, text: str) -> None:
        self.host._stage = text


class JenbinaHost:
    def __init__(
        self, store: BeingStore, user_db, llm, llm_json_mode, insight_llm, *,
        clock: Callable[[], datetime] = datetime.now,
        iteration_fn: Callable = run_single_iteration_headless,
        meta_cognitive_system=None, config: RhythmConfig | None = None,
        owner: str | None = None, adopt_user_id: int | None = None,
        world_provider=None,
    ):
        self.store = store
        self.user_db = user_db
        self.llm = llm
        self.llm_json_mode = llm_json_mode
        self.insight_llm = insight_llm
        self.clock = clock
        self.iteration_fn = iteration_fn
        self.meta_cognitive_system: Any = (
            MetaCognitiveSystem(llm_json_mode)
            if meta_cognitive_system is None else meta_cognitive_system
        )
        self.config = config if config is not None else RhythmConfig.from_env()
        # ``owner`` names the first takeover only; every later one has a new id.
        self._next_owner = owner if owner is not None else make_owner_id()
        self._tenure: Tenure | None = None
        # Held while a tenure is checked and changed. Reentrant: stop() may run
        # on a thread a Ctrl-C interrupted anywhere.
        self._tenure_lock = threading.RLock()
        self._stopping = 0
        # Held by a whole pass, after-pass work included, and always taken
        # before the mind lock. Never waited for.
        self._pass_lock = threading.Lock()
        self.adopt_user_id = adopt_user_id
        # A real world she lives in (see core/environment/minecraft); None
        # keeps the described Palo Alto world.
        self.world_provider = world_provider
        # The one place a friend's words are kept; a beat writes it as its owner.
        self.friends = FriendStore(store)
        self.person: Person
        self.situation = Situation.fresh(clock())
        self.event_log = LifeEventLog(store)
        # Her memory of her own life: read from her life events, with one
        # summary per day kept in the store.
        self.autobiography = Autobiography(self.event_log, store, clock=clock)
        self.lock = threading.RLock()
        self.hosting = False
        self.debug_iterations = []
        self._holder = None
        self._busy = False
        self._beat_thread = None
        self._llm_wait = _MindLockRelease(self)
        for watched in (llm, llm_json_mode):
            self._watch(watched)
        self._step_requested = False
        self._stage = "idle"
        self._people = {}
        self._threads = []
        self._start_lock = threading.Lock()
        self._atexit_registered = False
        # The pulse must renew even while a beat or chat owns the mind lock.
        self._alive_lock = threading.Lock()
        self._last_alive = None
        self._pending_gap = None
        # Set under the mind lock to the owner id that asked; she is logged out
        # once it has been let go.
        self._leave_asked: str | None = None
        # (day, until) of a day to look back on, asked for under the mind lock
        # and done once it has been let go (see _look_back_if_asked).
        self._look_back_asked = None
        # A sleepless being looks back once per day at the day boundary.
        self._boundary_day_tried = None

    @property
    def owner(self) -> str:
        """The id she is hosted under now, else the one the next start will use."""
        tenure = self._tenure
        return tenure.owner if tenure is not None else self._next_owner

    def _current(self, tenure: Tenure | None) -> bool:
        return tenure is not None and tenure is self._tenure and self.hosting

    def _still_has(self, tenure: Tenure) -> bool:
        """Whether ``tenure`` is current and her lease says so too, so that a
        takeover nobody has noticed yet counts at once."""
        if not self._current(tenure):
            return False
        try:
            holder = self.store.lease_owner()
        except Exception:
            # Not proof that another process has her; writes are fenced anyway.
            logger.exception("Could not read Jenbina's process lease.")
            return True
        if holder == tenure.owner:
            return True
        if holder:
            self._lost_lease(tenure)
        return False

    def _end_tenure(self, tenure: Tenure | None) -> bool:
        """End ``tenure`` if it is the current one."""
        with self._tenure_lock:
            if tenure is None or tenure is not self._tenure:
                return False
            self.hosting = False
            self._tenure = None
            self._next_owner = make_owner_id()
            tenure.stop.set()
            return True

    def _watch(self, llm) -> None:
        """Attach the lock-releasing callback to an LLM the beats use."""
        try:
            callbacks = getattr(llm, "callbacks", None)
            if callbacks is None or isinstance(callbacks, list):
                llm.callbacks = list(callbacks or []) + [self._llm_wait]
        except Exception:
            # Without it a message just waits for the beat, as it used to.
            logger.warning("Could not attach the mind-lock callback to %r.", type(llm).__name__)

    def start(self, threads: bool = True) -> bool:
        # One caller at a time: a second caller that read hosting == False just
        # before the first finished would otherwise stop the threads it started.
        with self._start_lock:
            return self._start(threads)

    def _start(self, threads: bool) -> bool:
        if self.hosting:
            return True
        if self._stopping:
            return False
        if not self._pass_lock.acquire(blocking=False):
            logger.warning("Jenbina's last moment here has not ended yet; not starting until it has.")
            return False
        try:
            return self._take_her(threads)
        finally:
            self._pass_lock.release()

    def _take_her(self, threads: bool) -> bool:
        with self.lock:
            if self.hosting:
                return True
            if self._stopping:
                return False
            now = self.clock()
            owner = self._next_owner
            lease = self.store.acquire_lease(owner, now, self.config.lease_stale_after)
            if not lease.acquired:
                self._holder = lease.holder
                return False
            try:
                # Before she is loaded or anything is answered: what was saved
                # before the friend tables existed is moved into them, once.
                move_once(self.store, owner, now)
                saved = self.store.load_state()
                if saved is None:
                    person, situation, _ = adopt_existing(
                        self.store, self.user_db, self.llm, self.llm_json_mode,
                        self.insight_llm, now, prefer_user_id=self.adopt_user_id,
                    )
                    # The copy she is adopted from may have been idle for days:
                    # her body was suspended for that time, like any lost time.
                    person.suspend_until(now)
                else:
                    person = build_person(saved[0], self.llm, self.llm_json_mode, self.insight_llm)
                    situation = Situation.from_dict(saved[1], now)
            except Exception:
                # A failed restore must never reach save(), including via stop().
                self.store.release_lease(owner)
                raise
            self.person = person
            self.person.autobiography = self.autobiography
            self.situation = situation
            self._restore_reflection()
            self.debug_iterations = []
            self._people = {}
            self._holder = None
            self._last_alive = lease.previous_renewed_at or now
            self._pending_gap = None
            tenure = Tenure(owner, threading.Event())
            # What she records from now on is written only while she is ours.
            self.event_log = LifeEventLog(self.store, owner=owner)
            with self._tenure_lock:
                self._tenure = tenure
                self.hosting = True
            # Threads of an earlier tenure end by themselves.
            self._threads = []
            self._start_world()
            if threads:
                self._register_stop()
                self._start_thread(self._heart_loop, "jenbina-heart", tenure)
                self._start_thread(self._pulse_loop, PULSE_THREAD, tenure)
            return True

    def _register_stop(self) -> None:
        if not self._atexit_registered:
            atexit.register(self.stop, EXIT_PATIENCE_SECONDS)
            self._atexit_registered = True

    def _start_thread(self, target, name: str, tenure: Tenure) -> None:
        thread = threading.Thread(target=target, args=(tenure,), name=name, daemon=True)
        self._threads.append(thread)
        thread.start()

    def _join_threads(self, timeout: float | None = None) -> None:
        for thread in self._threads:
            if thread is threading.current_thread():
                continue
            limit = timeout
            if thread.name == PULSE_THREAD:
                # The pulse may be waiting for a lock that this thread held when
                # a signal interrupted it, so it is never waited for without
                # end. The lease fences whatever it writes afterwards.
                limit = PULSE_JOIN_SECONDS if timeout is None else min(timeout, PULSE_JOIN_SECONDS)
            thread.join(limit)
        self._threads = []

    def stop(self, patience: float | None = None) -> None:
        """Stop the heart, save her and release the lease.

        With ``patience`` (seconds) it does not wait for a beat in flight: that
        beat's unsaved work is abandoned and the lease is still released, so
        quitting the process never hangs behind a minute of LLM calls.

        It may run on a thread a Ctrl-C interrupted, so it waits for no lock
        that thread could hold unless the lock is reentrant, and only so long
        for a pulse that may be waiting for one.
        """
        with self._tenure_lock:
            self._stopping += 1
        try:
            tenure = self._tenure
            if tenure is not None:
                tenure.stop.set()
            # Never join a heart thread while holding the lock it may be waiting for.
            self._join_threads(patience)
            try:
                # Whatever happens below, she is not left standing in a running
                # world. Only a host that still has her may log her out: once this
                # one has stopped, the session there may belong to the next host.
                if self.hosting:
                    self._leave_world()
                self._stop_hosting(patience)
            finally:
                # Last, and every time: only what this process started is stopped.
                self._stop_world()
        finally:
            with self._tenure_lock:
                self._stopping -= 1

    def _stop_hosting(self, patience: float | None) -> None:
        if not self.lock.acquire(timeout=-1 if patience is None else patience):
            tenure = self._tenure
            # Ended first, so the beat in flight cannot save.
            if self._end_tenure(tenure):
                try:
                    self.store.renew_lease(tenure.owner, self.clock())
                finally:
                    self.store.release_lease(tenure.owner)
            return
        try:
            tenure = self._tenure
            if not self._current(tenure):
                return
            try:
                self.save()
                if self._current(tenure):
                    self.store.renew_lease(tenure.owner, self.clock())
            finally:
                try:
                    self.store.release_lease(tenure.owner)
                finally:
                    # Also when that failed: her heart has stopped, so this
                    # host must not go on saying that it has her.
                    self._end_tenure(tenure)
        finally:
            self.lock.release()

    def run_forever(self) -> None:
        tenure = self._tenure
        if not self._current(tenure):
            return
        self._register_stop()
        self._start_thread(self._pulse_loop, PULSE_THREAD, tenure)
        try:
            self._heart_loop(tenure)
        finally:
            if self._tenure is tenure:
                self.stop()

    def _heart_loop(self, tenure: Tenure) -> None:
        # One failed pass must not end her heart. A lost lease or a stop
        # request sets the tenure's event, which this loop still obeys.
        while not tenure.stop.wait(self.config.loop_period_seconds):
            try:
                self.tick()
            except Exception:  # noqa: BLE001 - keep beating; the next pass retries
                logger.exception("Jenbina's heart pass raised; her heart keeps beating.")

    def _pulse_loop(self, tenure: Tenure) -> None:
        while not tenure.stop.wait(self.config.loop_period_seconds):
            self.pulse(tenure)

    @contextmanager
    def _pulsing_for_a_moment(self) -> Iterator[None]:
        """Keep the lease renewed while a host that runs no pulse of its own
        takes a moment."""
        tenure = self._tenure
        if tenure is None or any(t.name == PULSE_THREAD and t.is_alive() for t in list(self._threads)):
            yield
            return
        done = threading.Event()

        def renew() -> None:
            while not done.wait(self.config.loop_period_seconds) and not tenure.stop.is_set():
                self.pulse(tenure)

        thread = threading.Thread(target=renew, name=MOMENT_PULSE_THREAD, daemon=True)
        thread.start()
        try:
            yield
        finally:
            done.set()
            thread.join()

    def _lost_lease(self, tenure: Tenure | None = None) -> None:
        tenure = tenure if tenure is not None else self._tenure
        if self._end_tenure(tenure):
            logger.error("Jenbina's host lost its process lease (%s).", tenure.owner)

    def pulse(self, tenure: Tenure | None = None) -> bool:
        tenure = tenure if tenure is not None else self._tenure
        if not self._current(tenure):
            return False
        now = self.clock()
        try:
            renewed = self.store.renew_lease(tenure.owner, now)
        except Exception:
            # A storage hiccup is not proof that another process owns her. Saves
            # are fenced by the lease, so keep hosting and let the next pulse retry.
            logger.exception("Could not renew Jenbina's process lease; will retry.")
            return True
        if not self._current(tenure):
            return False                  # it ended while the database was asked
        if renewed:
            self._mark_alive(now)
            return True
        self._lost_lease(tenure)
        return False

    def _mark_alive(self, now: datetime) -> None:
        with self._alive_lock:
            gap = lost_time(self._last_alive, now, self.config)
            if gap is not None:
                self._pending_gap = (self._pending_gap or timedelta(0)) + gap
            self._last_alive = now

    def _check_lost_time(self, now: datetime) -> None:
        self._mark_alive(now)
        with self._alive_lock:
            gap, self._pending_gap = self._pending_gap, None
        if gap is not None:
            self._absorb_gap(gap, now)

    def tick(self) -> Step:
        if not self._pass_lock.acquire(blocking=False):
            return Step(WAIT, "busy")
        try:
            try:
                return self._tick()
            finally:
                self._leave_world_if_asked()
                self._look_back_if_asked()
        finally:
            self._pass_lock.release()

    def _tick(self) -> Step:
        try:
            with self.lock:
                if not self.hosting or not self.pulse():
                    return Step(WAIT, "not_hosting")
                now = self.clock()
                try:
                    self._check_lost_time(now)
                    if not self.config.sleep_enabled:
                        self._ask_look_back_at_day_boundary(now)
                    collapsed = self.person.maslow_needs.collapsed
                    # A collapse overrides a requested moment only when she can
                    # sleep; kept awake, decide() never acts on it either.
                    must_sleep = collapsed and self.config.sleep_enabled
                    if not must_sleep and self._take_step_request(now):
                        self._beat(now)
                        return Step(BEAT, "requested")
                    step = decide(self.situation, now, self.config, collapsed=collapsed)
                    if step.kind == BEAT:
                        self._beat(now)
                    elif step.kind == SLEEP_TICK:
                        self._sleep_tick(now)
                    elif step.kind == FALL_ASLEEP:
                        self._fall_asleep(now, step.reason)
                    elif step.kind == WAKE:
                        self._wake(now, step.reason)
                    return step
                finally:
                    with self._alive_lock:
                        self._last_alive = self.clock()
        except Exception:
            logger.exception("Jenbina's heart pass failed; the next pass will retry.")
            return Step(WAIT, "error")

    def _beat(self, now: datetime) -> bool:
        # The beat keeps this tenure to its end, whatever the host does meanwhile.
        tenure = self._tenure
        s = self.situation
        s.last_beat_at = now
        today = now.date().isoformat()
        if s.beats_day != today:
            s.beats_day, s.beats_count = today, 0
        s.beats_count += 1
        self._busy = True
        self._beat_thread = threading.current_thread()
        succeeded = False
        try:
            context = {
                "simulation_history": s.history, "jenbina_location": s.location,
                "debug_iterations": self.debug_iterations, "user_db": self.user_db,
                # The log of this tenure (see _take_her): it writes nothing
                # once somebody else has her.
                "event_log": self.event_log, "status": _StatusSink(self),
                "sleep_config": self.config, "waiting": self._llm_wait.waiting,
                "world_provider": self.world_provider, "world_memory": s.world,
                "friends": self.friends.as_owner(tenure.owner),
                # The mind lock is let go during a beat's waits, so this host
                # can stop in the middle of one; she must not act after that.
                "still_hosting": lambda: self._still_has(tenure),
                "proactive_target": choose_outreach_target(self.person, self.store.people(), now),
                "clock": self.clock,
            }
            result = self.iteration_fn(
                person=self.person, llm_json_mode=self.llm_json_mode,
                meta_cognitive_system=self.meta_cognitive_system,
                iteration=s.beat_index, context=context,
            )
            finished_at = self.clock()
            record = {
                "iteration": s.beat_index + 1, "timestamp": finished_at.isoformat(),
                "duration_seconds": result["iteration_duration"],
                "action_decision": result["action_decision"],
                "needs_state": result["person_dict"]["maslow_needs"],
                "emotions_state": result["person_dict"].get("emotions", {}),
                "world_summary": result["world_summary"],
                "satisfaction_delta": result["satisfaction_delta"],
            }
            s.consecutive_failures = 0
            s.beat_index += 1
            s.history.append(record)
            del s.history[:-self.config.history_limit]
            s.last_responses = {
                "needs_response": record["needs_state"],
                "world_description": result["world_description"],
                "action_decision": result["action_decision"],
                "state_response": result["state_response"],
            }
            s.location = context["jenbina_location"]
            if result.get("fell_asleep") and self._current(tenure):
                self._fall_asleep(finished_at, "chose")
            succeeded = True
        except Exception:
            s.consecutive_failures += 1
            logger.exception("Jenbina's beat failed (%s consecutive failures).", s.consecutive_failures)
        finally:
            # Whatever happened inside, this thread holds her mind again
            # before it saves, and stops being the one allowed to let go.
            self._llm_wait.retake()
            self._beat_thread = None
            self._keep_reflection()
            del self.debug_iterations[:-self.config.debug_limit]
            self._busy, self._stage = False, "idle"
            if self._current(tenure):
                self._note_body(self.clock())
            self.save(tenure)
            if not self._current(tenure):
                # Abandoned mid-beat: a call to the world that was already
                # under way may have left her logged in there.
                self._leave_asked = tenure.owner
        return succeeded

    def _restore_reflection(self) -> None:
        """Give her thinking back the note it left itself before a restart."""
        restore = getattr(self.meta_cognitive_system, "restore_reflection", None)
        if callable(restore):
            restore(self.situation.reflection)

    def _keep_reflection(self) -> None:
        """Save the latest note her thinking left itself, with her situation."""
        latest = getattr(self.meta_cognitive_system, "last_reflection", None)
        if isinstance(latest, str):
            self.situation.reflection = latest

    def _record(self, event, now: datetime) -> None:
        event.created_at = now
        self.event_log.record(event)

    def _note_body(self, now: datetime) -> None:
        """Put on her timeline each consequence of unmet needs that began or ended."""
        needs = self.person.maslow_needs
        for condition, started in needs.take_body_changes():
            health = needs.get_need_satisfaction("health")
            self._record(make_body(condition, started, needs.deprived_needs(), health), now)

    def _start_world(self) -> None:
        """Start a real world's own processes; a described world has none."""
        start = getattr(self.world_provider, "start", None)
        if start is not None:
            try:
                start()
            except Exception as err:
                # Her beats report the world as unreachable until it is there.
                logger.warning("Jenbina's world did not start: %s", err)

    def _stop_world(self) -> None:
        stop = getattr(self.world_provider, "stop", None)
        if stop is not None:
            try:
                stop()
            except Exception:
                logger.exception("Could not stop Jenbina's world.")

    def _leave_world(self) -> None:
        """Log her out of a real world; a described world has nothing to leave.

        It waits on the world, so it is never called with the mind lock held:
        see ``_leave_world_if_asked``.
        """
        close = getattr(self.world_provider, "close", None)
        if close is not None:
            try:
                close()
            except Exception:
                logger.exception("Could not take Jenbina out of her world.")

    def _leave_world_if_asked(self) -> None:
        """Log her out if that was asked for while the mind lock was held.

        Only while nobody else has her: otherwise the session in the world may
        be her next host's.
        """
        asked, self._leave_asked = self._leave_asked, None
        if asked is None:
            return
        try:
            holder = self.store.lease_owner()
        except Exception:
            logger.exception("Could not read Jenbina's process lease.")
            holder = asked if self.hosting else None
        if holder in ("", asked):
            self._leave_world()

    def _fall_asleep(self, now: datetime, reason: str) -> None:
        # Asleep she is not in the world, however she came to fall asleep. The
        # logout itself waits until the mind lock is free, so a stalled world
        # cannot hold up a message to her.
        self._leave_asked = self.owner
        s = self.situation
        same_sleep = (
            s.woken_by_message_at is not None
            and max(timedelta(0), now - s.woken_by_message_at) <= self.config.resleep_window
            and s.interrupted_sleep_started_at is not None
        )
        if same_sleep:
            s.phase_since = s.interrupted_sleep_started_at
        else:
            s.phase_since = now
            self._record(make_sleep(reason), now)
        s.phase = ASLEEP
        s.last_sleep_tick_at = now
        s.interrupted_sleep_started_at = s.woken_by_message_at = None
        # Asleep, she looks back on her day: after the mind lock is let go,
        # so the LLM call it takes can neither delay her sleep nor a message.
        self._look_back_asked = (life_day(now), now)
        self.save()

    def _ask_look_back_at_day_boundary(self, now: datetime) -> None:
        """A being kept awake (JENBINA_DISABLE_SLEEP=1) looks back on each day
        once, at the first pass after it ended (04:00)."""
        yesterday = life_day(day_start(life_day(now)) - timedelta(seconds=1))
        if self._boundary_day_tried != yesterday:
            self._boundary_day_tried = yesterday
            self._look_back_asked = (yesterday, day_start(life_day(now)))

    def _look_back_if_asked(self) -> None:
        """Summarise a day she was asked to look back on, holding no lock
        while the LLM answers. Any failure is logged and the day's episodes
        are carried into the next summary; it never stops her heart."""
        asked, self._look_back_asked = self._look_back_asked, None
        tenure = self._tenure
        if asked is None or not self._current(tenure):
            return
        day, until = asked
        try:
            pending = self.autobiography.pending_day(day, until)
            if pending is None:
                return
            summary = look_back(pending, self.llm_json_mode, self.clock())
        except Exception as err:  # noqa: BLE001 - looking back must never break her life
            logger.warning("Jenbina could not look back on %s; it will be part of the next summary: %s", day, err)
            return
        if summary is None:
            logger.warning("Jenbina's look back on %s had no usable summary; trying again next time.", day)
            return
        with self.lock:
            if not self._current(tenure):
                return
            try:
                kept = self.autobiography.keep(summary, owner=tenure.owner)
            except Exception as err:  # noqa: BLE001 - nothing was kept: the day is carried over
                logger.warning("Jenbina could not keep her look back on %s; it will be part of "
                               "the next summary: %s: %s", day, type(err).__name__, err)
                return
            if not kept:
                return
            try:
                self._record(make_day_review(summary), self.clock())
                narrative = getattr(self.person, "self_narrative", None)
                if narrative is not None and summary.learned:
                    narrative.integrate_reflection(summary.learned)
                self.save(tenure)
            except Exception:  # noqa: BLE001 - the summary itself is kept
                logger.exception("Jenbina kept her look back on %s but could not finish "
                                 "recording it.", day)

    def _sleep_tick(self, now: datetime) -> None:
        s = self.situation
        since = s.last_sleep_tick_at or s.phase_since
        hours = max(0.0, (now - since).total_seconds() / 3600)
        self.person.maslow_needs.satisfy_need(
            "sleep", self.config.sleep_recovery_per_hour * hours, source="sleeping",
        )
        # A real world owns some needs (her body's hunger): the clock must not
        # move them while she is away from it.
        owned = tuple(getattr(self.world_provider, "skip_needs", ()))
        self.person.update_all_needs(now=now, skip_needs=("sleep",) + owned)
        s.last_sleep_tick_at = now
        self._note_body(now)
        self.save()

    def _wake(self, now: datetime, reason: str) -> None:
        s = self.situation
        self._sleep_tick(now)
        self._record(make_wake(max(timedelta(0), now - s.phase_since), reason), now)
        if reason == "message":
            s.interrupted_sleep_started_at = s.phase_since
            s.woken_by_message_at = now
            self.person.working_memory.add_note("I was asleep and a message just woke me.", cycles=2)
        s.phase = AWAKE
        s.phase_since = s.awake_since = now
        self.save()

    def _absorb_gap(self, gap: timedelta, now: datetime) -> None:
        self.person.suspend_until(now)
        s = self.situation
        if s.phase == ASLEEP:
            if gap > self.config.max_sleep:
                s.phase = AWAKE
                s.phase_since = s.awake_since = now
            else:
                s.last_sleep_tick_at = now
        elif s.awake_since is not None:
            # She was not awake through the gap, so it must not count toward
            # the hours-awake limit and send her to bed the moment she returns.
            s.awake_since = min(now, s.awake_since + gap)
        self._record(make_gap(gap), now)
        self.person.working_memory.add_note(
            f"I was away for {format_duration(gap)}. That time passed without me.", cycles=3,
        )
        self.save()

    def _turn(self, user: dict, woken: bool = False) -> ChatTurn:
        return ChatTurn(self.person_key(user), user["id"], woken,
                        self.situation.last_responses, self.situation.history, self.event_log,
                        address_name(user))

    @contextmanager
    def chat_turn(self, user: dict,
                  admit: Callable[[], str | None] | None = None) -> Iterator[ChatTurn]:
        """Her attention for one message, under the mind lock.

        ``admit`` (optional) is asked under the lock, before she is woken or
        anything of the message is kept: a notice it returns refuses the
        message with ``ChatRefused``. Two pages sending at once are checked
        one after the other, so a limit cannot be passed twice.
        """
        with self.lock:
            if not self.hosting or not self.pulse():
                raise NotHostingError("Jenbina is not living in this process.")
            if admit is not None:
                notice = admit()
                if notice:
                    raise ChatRefused(notice)
            now = self.clock()
            self._check_lost_time(now)
            woken = self.situation.phase == ASLEEP
            if woken:
                self._wake(now, "message")
            self.situation.last_chat_at = now
            try:
                yield self._turn(user, woken)
            finally:
                self.situation.last_chat_at = self.clock()
                self.save()

    @contextmanager
    def greeting_turn(self, user: dict) -> Iterator[ChatTurn | None]:
        if not self.lock.acquire(blocking=False):
            yield None
            return
        try:
            if not self.hosting or self.situation.phase == ASLEEP:
                yield None
                return
            if not self.pulse():
                yield None
                return
            self._check_lost_time(self.clock())
            try:
                yield self._turn(user)
            finally:
                self.save()
        finally:
            self.lock.release()

    def request_step(self) -> str:
        """Ask the heart for a moment now, without waiting for it.

        The heart takes it on its next pass (within the loop period), after any
        beat already in flight, ignoring the interval, attention and back-off.
        Several requests before it starts are one request. The caller returns
        at once, so a page never blocks for the length of a beat.
        Returns "requested", "asleep", "daily_cap" or "not_hosting".
        """
        if not self.hosting:
            return "not_hosting"
        if self.situation.phase == ASLEEP:
            return "asleep"
        if beats_today(self.situation, self.clock()) >= self.config.max_beats_per_day:
            return "daily_cap"
        self._step_requested = True
        return "requested"

    def _take_step_request(self, now: datetime) -> bool:
        """Consume a pending request; True when the beat should run now."""
        if not self._step_requested:
            return False
        self._step_requested = False
        # She may have fallen asleep or reached the cap since it was asked for.
        return (self.situation.phase == AWAKE
                and beats_today(self.situation, now) < self.config.max_beats_per_day)

    def step_once(self) -> str:
        """Take one moment now. Returns "done", "failed", "asleep" (she was
        asleep, or her collapsed body fell asleep instead), "daily_cap",
        "busy" or "not_hosting"."""
        if not self._pass_lock.acquire(blocking=False):
            return "busy"
        try:
            with self._pulsing_for_a_moment():
                try:
                    return self._step_once()
                finally:
                    self._leave_world_if_asked()
                    self._look_back_if_asked()
        finally:
            self._pass_lock.release()

    def _step_once(self) -> str:
        with self.lock:
            if not self.hosting or not self.pulse():
                return "not_hosting"
            if self._busy:
                # The mind lock is free during a beat's LLM waits, so holding it
                # no longer proves that no beat is running. One moment at a time.
                return "busy"
            if self.situation.phase == ASLEEP:
                return "asleep"
            now = self.clock()
            self._check_lost_time(now)
            if self.config.sleep_enabled and self.person.maslow_needs.collapsed:
                # The same rule as the scheduled path: a collapsed body falls
                # asleep instead of acting, however the moment was asked for.
                self._fall_asleep(now, "collapsed")
                return "asleep"
            if beats_today(self.situation, now) >= self.config.max_beats_per_day:
                return "daily_cap"
            return "done" if self._beat(now) else "failed"

    def person_key(self, user: dict) -> str:
        """The account's permanent key (see ``BeingStore.person_key``); a key
        that already holds any of her data is never given to a new account."""
        user_id = user["id"]
        if user_id not in self._people:
            self._people[user_id] = self.store.person_key(
                user_id, user.get("display_name"), taken=lambda key: holds_key(self.person, key))
        return self._people[user_id]

    def save(self, tenure: Tenure | None = None) -> None:
        """Save her while she is ours; with ``tenure``, only while that one is."""
        with self.lock:
            current = self._tenure
            if not self._current(current) or (tenure is not None and tenure is not current):
                return
            if not self.store.save_state(
                self.person.serialize(), self.situation.to_dict(), owner=current.owner,
            ):
                self._lost_lease(current)

    def status(self) -> HeartStatus:
        now, s = self.clock(), self.situation
        note = ""
        if beats_today(s, now) >= self.config.max_beats_per_day:
            note = "daily_cap"
        elif s.consecutive_failures >= self.config.failures_before_backoff:
            note = "backoff"
        return HeartStatus(
            self.hosting, self._holder, s.phase, s.phase_since, s.last_beat_at,
            next_beat_at(s, now, self.config), note, self._busy, self._stage,
            self._step_requested,
        )
