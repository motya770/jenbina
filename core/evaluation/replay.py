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
  seeded with the replay seed and restored afterwards;
* her life events are stamped with the simulated time, so her memory of her
  own life (``core/memory/autobiography.py``) recalls and summarises by it.

Falling asleep is followed by the host's look back on the day
(``JenbinaHost._look_back_if_asked``); with ``sleep=False`` she looks back
once per day at the day boundary, as a host kept awake does.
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
from core.memory.autobiography import (
    Autobiography, MemoryDayBook, day_start, episode_from_event, life_day, look_back, make_day_review,
)
from core.person.person import Person
from core.simulation_runner import BeatFailed, run_single_iteration_headless
from core.timeline import EventLog

from .call_counter import attach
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
    # The labelled key of the chosen action, when the LLM knows it (scripted),
    # and whether it knows it: ``labelled`` with ``expected_key`` None is an
    # action that should earn nothing; unlabelled means the label is unknown.
    expected_key: Optional[str] = None
    labelled: bool = False
    held_back: bool = False
    fell_asleep: bool = False
    error: str = ""
    location: str = "Jenbina's House"
    satisfaction: float = 0.0
    needs: dict[str, float] = field(default_factory=dict)
    # LLM calls of the step by prompt kind; ``None`` when they cannot be counted.
    llm_calls: Optional[dict[str, int]] = field(default_factory=dict)
    # Timeline events of the step: {"kind": ..., "event": ...} (event for goals and plans).
    events: list[dict] = field(default_factory=list)
    goals: dict[str, int] = field(default_factory=dict)
    plans: dict[str, int] = field(default_factory=dict)
    active_lessons: int = 0
    # Her memory: episodes recalled before deciding (beats), episodes her life
    # events amount to so far, the day she looked back on in this step (ISO
    # date, "" for none) and the LLM calls that took (not counted in llm_calls;
    # ``None`` when calls cannot be counted).
    recalled: int = 0
    episodes_available: int = 0
    day_summary: str = ""
    look_back_calls: Optional[int] = 0
    # Why the look back of this step wrote no summary for a day that had one
    # pending ("" when it did, or had nothing to summarise): the exception the
    # LLM call raised, or that its answer was unusable. The host logs it and
    # carries the day into the next summary; the replay keeps it visible.
    look_back_error: str = ""
    # What she expected of the action and how it compared (beats): whether
    # the decision carried a usable prediction, its chance, whether it held
    # and the surprise (``None`` without a comparison); lessons reinforced or
    # contradicted through the prediction, and lesson extractions a surprise
    # brought forward.
    predicted: bool = False
    chance: Optional[float] = None
    prediction_held: Optional[bool] = None
    surprise: Optional[float] = None
    lessons_reinforced_by_prediction: int = 0
    lessons_contradicted_by_prediction: int = 0
    early_extractions: int = 0
    # What the plan step's evaluation found in a beat ({} without a step):
    # result, followed, claim, reason, excused, structured.
    plan_progress: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Replay:
    seed: int
    minutes_per_beat: int
    start: str
    records: list[BeatRecord]
    person: Any = None
    # Seconds each beat spent recalling (wall-clock time, so not in records).
    recall_seconds: list = field(default_factory=list)
    memory: Any = None

    def to_dict(self) -> dict:
        return {"seed": self.seed, "minutes_per_beat": self.minutes_per_beat, "start": self.start,
                "records": [record.to_dict() for record in self.records]}


class SimEventLog(EventLog):
    """An in-memory event log that stamps each event with the simulated time."""

    def __init__(self, clock: Callable[[], datetime]):
        super().__init__()
        self.clock = clock

    def record(self, event):
        if event is not None:
            event.created_at = self.clock()
        return super().record(event)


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
    works (``run_eval.py --live`` passes the real one). Its calls are counted
    by its own ``call_counts`` or, for a LangChain model, by a callback
    handler (``call_counter.attach``); an object that allows neither leaves
    the counts ``None``. With ``sleep=False`` she never sleeps and every step
    is a beat until the daily cap.
    """
    llm = llm if llm is not None else ScriptedLLM(seed)
    counting = attach(llm)
    clock = SimClock(start)
    interval = timedelta(minutes=minutes_per_beat)
    config = RhythmConfig(beat_interval=interval, sleep_enabled=sleep)
    saved_random = random.getstate()
    random.seed(seed)
    records: list[BeatRecord] = []
    recall_seconds: list[float] = []
    memory = None
    try:
        with redirect_stdout(io.StringIO()) if quiet else nullcontext():
            person = new_being(llm, start)
            bind_decay_to(person, clock)
            meta = MetaCognitiveSystem(llm)
            situation = Situation.fresh(start)
            event_log = SimEventLog(clock)
            memory = Autobiography(event_log, MemoryDayBook(), clock=clock)
            person.autobiography = memory
            debug: list = []
            make_world = world_state_factory(clock, seed)
            episodes = 0
            boundary_tried = None
            for step in range(beats):
                now = clock()
                calls_before = counting.call_counts()
                events_before = len(event_log.recent(10 ** 9))
                record = BeatRecord(step=step, at=now.isoformat(), kind="wait")
                look_back_asked = None
                if not config.sleep_enabled:
                    # JenbinaHost._ask_look_back_at_day_boundary
                    yesterday = life_day(day_start(life_day(now)) - timedelta(seconds=1))
                    if boundary_tried != yesterday:
                        boundary_tried = yesterday
                        look_back_asked = (yesterday, day_start(life_day(now)))
                kind = decide(situation, now, config).kind
                if kind == BEAT:
                    _beat(person, llm, meta, situation, config, event_log, debug, make_world, now, record,
                          clock, recall_seconds)
                    if record.fell_asleep:
                        look_back_asked = (life_day(now), now)
                elif kind == SLEEP_TICK:
                    _sleep_tick(person, situation, config, now)
                    record.kind = "sleep"
                elif kind == WAKE:
                    _sleep_tick(person, situation, config, now)
                    situation.phase, situation.phase_since, situation.awake_since = AWAKE, now, now
                    record.kind = "sleep"
                elif kind == FALL_ASLEEP:
                    _fall_asleep(situation, now)
                    look_back_asked = (life_day(now), now)
                    record.kind = "sleep"
                elif situation.phase == ASLEEP:
                    record.kind = "sleep"
                unknown = getattr(llm, "unknown", None)
                if unknown:
                    raise UnknownPromptError(f"ScriptedLLM has no answer for this prompt: {unknown[0]!r}")
                record.location = situation.location
                record.needs = {name: round(value, 3) for name, value in person.get_needs_snapshot().items()}
                record.satisfaction = round(person.maslow_needs.get_overall_satisfaction(), 3)
                calls_after = counting.call_counts()
                record.llm_calls = _difference(calls_before, calls_after)
                if look_back_asked is not None:
                    # After the step, as the host does once the mind lock is let go.
                    _look_back(person, llm, memory, event_log, look_back_asked, now, record)
                    looked = _difference(calls_after, counting.call_counts())
                    record.look_back_calls = None if looked is None else sum(looked.values())
                new_events = event_log.recent(10 ** 9)[events_before:]
                episodes += sum(1 for e in new_events if episode_from_event(e) is not None)
                record.episodes_available = episodes
                record.events = [_event_summary(e) for e in new_events]
                record.goals, record.plans, record.active_lessons = _counts(person)
                records.append(record)
                clock.advance(interval)
    finally:
        random.setstate(saved_random)
        counting.detach()
    return Replay(seed, minutes_per_beat, start.isoformat(), records, person, recall_seconds, memory)


def _difference(before: Optional[dict], after: Optional[dict]) -> Optional[dict[str, int]]:
    """The calls made between two counts, by kind; ``None`` if either is unknown."""
    if before is None or after is None:
        return None
    return {k: after[k] - before.get(k, 0) for k in after if after[k] - before.get(k, 0)}


def _beat(person, llm, meta, situation: Situation, config: RhythmConfig, event_log, debug,
          make_world, now: datetime, record: BeatRecord, clock=None, recall_seconds=None) -> None:
    """One beat as ``JenbinaHost._beat`` takes it, without storage or a lock."""
    situation.last_beat_at = now
    today = now.date().isoformat()
    if situation.beats_day != today:
        situation.beats_day, situation.beats_count = today, 0
    situation.beats_count += 1
    context = {
        "simulation_history": situation.history, "jenbina_location": situation.location,
        "debug_iterations": debug, "event_log": event_log, "sleep_config": config,
        "world_state_factory": make_world, "clock": clock,
    }
    record.kind = "beat"
    learning = person.learning_system
    updates_before = dict(learning.lesson_updates) if learning is not None else {}
    early_before = learning.early_extractions if learning is not None else 0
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
    record.recalled = int(result.get("recalled_episodes") or 0)
    prediction, check = result.get("prediction"), result.get("prediction_check")
    record.predicted = prediction is not None
    if check is not None:
        record.chance = prediction["chance"]
        record.prediction_held = bool(check["held"])
        record.surprise = float(check["surprise"])
    if learning is not None:
        updates = learning.lesson_updates
        record.lessons_reinforced_by_prediction = (updates["prediction_reinforced"]
                                                   - updates_before.get("prediction_reinforced", 0))
        record.lessons_contradicted_by_prediction = (updates["prediction_contradicted"]
                                                     - updates_before.get("prediction_contradicted", 0))
        record.early_extractions = learning.early_extractions - early_before
    record.plan_progress = dict(result.get("plan_progress") or {})
    if recall_seconds is not None:
        recall_seconds.append(float(result.get("recall_seconds") or 0.0))
    label_for, offered = getattr(llm, "label_for", None), getattr(llm, "offered", None)
    if callable(label_for) and callable(offered) and offered(record.chosen_action):
        record.expected_key = label_for(record.chosen_action)
        record.labelled = True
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


def _look_back(person, llm, memory, event_log, asked, now: datetime, record: BeatRecord) -> None:
    """``JenbinaHost._look_back_if_asked``, without a lease or a lock."""
    day, until = asked
    try:
        pending = memory.pending_day(day, until)
        summary = look_back(pending, llm, now) if pending is not None else None
    except UnknownPromptError:
        raise
    except Exception as err:  # noqa: BLE001 - the host logs it and summarises the day next time
        record.look_back_error = f"{type(err).__name__}: {err}"[:200]
        return
    if pending is not None and summary is None:
        record.look_back_error = "no usable summary in the answer"
        return
    if summary is None or not memory.keep(summary):
        return
    event_log.record(make_day_review(summary))
    if getattr(person, "self_narrative", None) is not None and summary.learned:
        person.self_narrative.integrate_reflection(summary.learned)
    record.day_summary = summary.day


def _fall_asleep(situation: Situation, now: datetime) -> None:
    situation.phase, situation.phase_since, situation.last_sleep_tick_at = ASLEEP, now, now


def _sleep_tick(person: Person, situation: Situation, config: RhythmConfig, now: datetime) -> None:
    """``JenbinaHost._sleep_tick``: sleep recovers by the clock, the rest decays."""
    since = situation.last_sleep_tick_at or situation.phase_since
    hours = max(0.0, (now - since).total_seconds() / 3600)
    person.maslow_needs.satisfy_need("sleep", config.sleep_recovery_per_hour * hours, source="sleeping")
    person.update_all_needs(now=now, skip_needs=("sleep",))
    situation.last_sleep_tick_at = now
