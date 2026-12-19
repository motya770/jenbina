"""Replay her life for N steps of simulated time and record each step.

``replay`` builds a fresh being the way the host does (``build_person`` and a
``MetaCognitiveSystem``), then walks a simulated clock forward one interval
at a time. At each step the host's own rhythm (``decide``) says whether she
takes a beat, sleeps, wakes or waits; a beat is
``run_single_iteration_headless`` with the context the host would give it in
the described world (no world provider).

Time is passed explicitly, never read from the wall clock:

* the world is built for the simulated time by a ``world_state_factory``
  the beat's context carries (``core/evaluation/world.py``);
* her decay is driven by the simulated time: this Person's
  ``update_all_needs`` is bound to the replay clock, so the call the beat
  makes without arguments decays her needs, emotions, lessons and goals by
  the simulated interval;
* the global ``random`` module (used by need decay and her inner voice) is
  seeded with the replay seed and restored afterwards.
"""

from __future__ import annotations

import io
import random
from contextlib import nullcontext, redirect_stdout
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from typing import Any, Callable, Optional

from core.cognition.meta_cognition import MetaCognitiveSystem
from core.heartbeat.being import build_person
from core.heartbeat.rhythm import (
    ASLEEP, AWAKE, BEAT, FALL_ASLEEP, SLEEP_TICK, WAKE, RhythmConfig, Situation, decide,
)
from core.person.person import Person
from core.simulation_runner import BeatFailed, run_single_iteration_headless
from core.timeline import EventLog

from .scripted_llm import ScriptedLLM, UnknownPromptError
from .world import world_state_factory

# A Monday morning: the replay never reads the wall clock.
DEFAULT_START = datetime(2026, 11, 16, 7, 0)


@dataclass
class BeatRecord:
    """What one step of simulated time did to her.

    ``kind`` is ``beat`` (she acted or held back), ``failed`` (the beat
    raised), ``sleep`` (asleep: a sleep tick, falling asleep or waking) or
    ``wait`` (awake, but the rhythm gave no beat, e.g. the daily cap).
    """
    step: int
    at: str
    kind: str
    chosen_action: Optional[str] = None
    matched_action: Optional[str] = None
    # The labelled key of the chosen action, when the LLM knows it (scripted).
    expected_key: Optional[str] = None
    held_back: bool = False
    fell_asleep: bool = False
    error: str = ""
    location: str = "Jenbina's House"
    satisfaction: float = 0.0
    needs: dict[str, float] = field(default_factory=dict)
    llm_calls: dict[str, int] = field(default_factory=dict)
    # Timeline events of the step: {"kind": ..., "event": ...} (event for goals and plans).
    events: list[dict] = field(default_factory=list)
    goals: dict[str, int] = field(default_factory=dict)
    plans: dict[str, int] = field(default_factory=dict)
    active_lessons: int = 0

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Replay:
    seed: int
    minutes_per_beat: int
    start: str
    records: list[BeatRecord]
    person: Any = None

    def to_dict(self) -> dict:
        return {"seed": self.seed, "minutes_per_beat": self.minutes_per_beat, "start": self.start,
                "records": [record.to_dict() for record in self.records]}


class SimClock:
    def __init__(self, start: datetime):
        self.now = start

    def __call__(self) -> datetime:
        return self.now

    def advance(self, delta: timedelta) -> None:
        self.now += delta


def new_being(llm, start: datetime) -> Person:
    """A new being as the host builds one, with her clocks set to ``start``.

    A fresh Person is serialised with her decay clocks at ``start`` and
    restored through ``build_person``, so no wall-clock time leaks into her.
    """
    fresh = Person()
    fresh.suspend_until(start)
    person = build_person(fresh.serialize(), llm, llm, llm)
    person.suspend_until(start)
    return person


def bind_decay_to(person: Person, clock: Callable[[], datetime]) -> None:
    """Make ``person.update_all_needs()`` decay her up to the replay clock."""
    def update_all_needs(now: Optional[datetime] = None, skip_needs: tuple[str, ...] = ()) -> None:
        Person.update_all_needs(person, now=now or clock(), skip_needs=skip_needs)
    person.update_all_needs = update_all_needs


def _counts(person: Person) -> tuple[dict, dict, int]:
    goals = person.goal_system.goals if person.goal_system is not None else []
    plans = person.planning_system.plans if person.planning_system is not None else []
    lessons = person.learning_system.lessons if person.learning_system is not None else []
    goal_counts = {"total": len(goals), "active": sum(1 for g in goals if g.is_active()),
                   "completed": sum(1 for g in goals if g.status == "completed"),
                   "abandoned": sum(1 for g in goals if g.status == "abandoned")}
    plan_counts = {status: sum(1 for p in plans if p.status == status)
                   for status in ("active", "completed", "failed", "replanned")}
    plan_counts["total"] = len(plans)
    return goal_counts, plan_counts, sum(1 for lesson in lessons if lesson.is_active())


def _event_summary(event) -> dict:
    summary = {"kind": event.kind}
    if isinstance(event.detail, dict) and "event" in event.detail:
        summary["event"] = event.detail["event"]
    return summary


def replay(
    beats: int,
    seed: int,
    minutes_per_beat: int = 15,
    *,
    llm=None,
    start: datetime = DEFAULT_START,
    sleep: bool = True,
    quiet: bool = True,
) -> Replay:
    """Walk ``beats`` steps of ``minutes_per_beat`` simulated minutes.

    ``llm`` defaults to ``ScriptedLLM(seed)``; any object with ``invoke``
    works (``run_eval.py --live`` passes the real one). With ``sleep=False``
    she never sleeps and every step is a beat until the daily cap.
    """
    llm = llm if llm is not None else ScriptedLLM(seed)
    clock = SimClock(start)
    interval = timedelta(minutes=minutes_per_beat)
    config = RhythmConfig(beat_interval=interval, sleep_enabled=sleep)
    saved_random = random.getstate()
    random.seed(seed)
    records: list[BeatRecord] = []
    try:
        with redirect_stdout(io.StringIO()) if quiet else nullcontext():
            person = new_being(llm, start)
            bind_decay_to(person, clock)
            meta = MetaCognitiveSystem(llm)
            situation = Situation.fresh(start)
            event_log = EventLog()
            debug: list = []
            make_world = world_state_factory(clock, seed)
            for step in range(beats):
                now = clock()
                calls_before = _call_counts(llm)
                events_before = len(event_log.recent(10 ** 9))
                record = BeatRecord(step=step, at=now.isoformat(), kind="wait")
                kind = decide(situation, now, config).kind
                if kind == BEAT:
                    _beat(person, llm, meta, situation, config, event_log, debug, make_world, now, record)
                elif kind == SLEEP_TICK:
                    _sleep_tick(person, situation, config, now)
                    record.kind = "sleep"
                elif kind == WAKE:
                    _sleep_tick(person, situation, config, now)
                    situation.phase, situation.phase_since, situation.awake_since = AWAKE, now, now
                    record.kind = "sleep"
                elif kind == FALL_ASLEEP:
                    _fall_asleep(situation, now)
                    record.kind = "sleep"
                elif situation.phase == ASLEEP:
                    record.kind = "sleep"
                unknown = getattr(llm, "unknown", None)
                if unknown:
                    raise UnknownPromptError(f"ScriptedLLM has no answer for this prompt: {unknown[0]!r}")
                record.location = situation.location
                record.needs = {name: round(value, 3) for name, value in person.get_needs_snapshot().items()}
                record.satisfaction = round(person.maslow_needs.get_overall_satisfaction(), 3)
                calls_after = _call_counts(llm)
                record.llm_calls = {k: calls_after[k] - calls_before.get(k, 0)
                                    for k in calls_after if calls_after[k] - calls_before.get(k, 0)}
                record.events = [_event_summary(e) for e in event_log.recent(10 ** 9)[events_before:]]
                record.goals, record.plans, record.active_lessons = _counts(person)
                records.append(record)
                clock.advance(interval)
    finally:
        random.setstate(saved_random)
    return Replay(seed, minutes_per_beat, start.isoformat(), records, person)


def _call_counts(llm) -> dict[str, int]:
    counts = getattr(llm, "call_counts", None)
    return counts() if callable(counts) else {}


def _beat(person, llm, meta, situation: Situation, config: RhythmConfig, event_log, debug,
          make_world, now: datetime, record: BeatRecord) -> None:
    """One beat as ``JenbinaHost._beat`` takes it, without storage or a lock."""
    situation.last_beat_at = now
    today = now.date().isoformat()
    if situation.beats_day != today:
        situation.beats_day, situation.beats_count = today, 0
    situation.beats_count += 1
    context = {
        "simulation_history": situation.history, "jenbina_location": situation.location,
        "debug_iterations": debug, "event_log": event_log, "sleep_config": config,
        "world_state_factory": make_world,
    }
    record.kind = "beat"
    try:
        result = run_single_iteration_headless(
            person=person, llm_json_mode=llm, meta_cognitive_system=meta,
            iteration=situation.beat_index, context=context,
        )
    except UnknownPromptError:
        raise
    except Exception as err:  # noqa: BLE001 - the host counts any exception as a failed beat
        situation.consecutive_failures += 1
        record.kind = "failed"
        record.error = f"{type(err).__name__}: {err}" if not isinstance(err, BeatFailed) else "BeatFailed"
        return
    decision = result["action_decision"]
    record.chosen_action = decision.get("chosen_action")
    record.matched_action = result["matched_action"]
    record.held_back = bool(result["held_back"])
    record.fell_asleep = bool(result["fell_asleep"])
    label_for = getattr(llm, "label_for", None)
    if callable(label_for):
        record.expected_key = label_for(record.chosen_action)
    situation.consecutive_failures = 0
    situation.beat_index += 1
    situation.history.append({
        "iteration": situation.beat_index, "timestamp": now.isoformat(),
        "action_decision": decision, "needs_state": result["person_dict"]["maslow_needs"],
        "world_summary": result["world_summary"], "satisfaction_delta": result["satisfaction_delta"],
    })
    del situation.history[:-config.history_limit]
    del debug[:-config.debug_limit]
    situation.location = context["jenbina_location"]
    if record.fell_asleep:
        _fall_asleep(situation, now)


def _fall_asleep(situation: Situation, now: datetime) -> None:
    situation.phase, situation.phase_since, situation.last_sleep_tick_at = ASLEEP, now, now


def _sleep_tick(person: Person, situation: Situation, config: RhythmConfig, now: datetime) -> None:
    """``JenbinaHost._sleep_tick``: sleep recovers by the clock, the rest decays."""
    since = situation.last_sleep_tick_at or situation.phase_since
    hours = max(0.0, (now - since).total_seconds() / 3600)
    person.maslow_needs.satisfy_need("sleep", config.sleep_recovery_per_hour * hours, source="sleeping")
    person.update_all_needs(now=now, skip_needs=("sleep",))
    situation.last_sleep_tick_at = now
