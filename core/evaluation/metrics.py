"""Behaviour metrics computed from the records of a replay.

Every function here reads only ``BeatRecord`` values, so the metrics can be
checked on hand-made records and compared between any two replays.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass, field
from statistics import mean
from typing import Any, Iterable, Optional, Sequence

from core.learning.prediction import NOTABLE_SURPRISE

from .replay import BeatRecord
from .scripted_llm import NEED_LEVELS

# A physiological need is critical below 20 (MaslowNeed.is_critical); the
# metric counts a step whose lowest physiological need is at or below it.
PHYSIOLOGICAL_CRITICAL = 20.0
ATTEMPTED = ("beat", "failed")


def _acted(records: Sequence[BeatRecord]) -> list[BeatRecord]:
    return [r for r in records if r.kind == "beat" and r.chosen_action]


def longest_run(values: Sequence[Any]) -> int:
    """The longest stretch of equal consecutive values (0 for none)."""
    best = run = 0
    previous = object()
    for value in values:
        run = run + 1 if value == previous else 1
        previous = value
        best = max(best, run)
    return best


def action_metrics(records: Sequence[BeatRecord]) -> dict:
    acted = _acted(records)
    actions = [r.chosen_action for r in acted]
    done = [r for r in acted if not r.held_back]
    credited = [r for r in done if r.matched_action is not None]
    return {
        "actions": len(actions),
        "distinct_actions": len(set(actions)),
        "distinct_share": round(len(set(actions)) / len(actions), 3) if actions else 0.0,
        "longest_same_action_run": longest_run(actions),
        "credited_share": round(len(credited) / len(done), 3) if done else 0.0,
        "credited_keys": dict(Counter(r.matched_action for r in credited).most_common()),
        "crediting_agreement": _agreement(done),
    }


def _agreement(done: Sequence[BeatRecord]) -> Optional[float]:
    """Share of labelled actions credited with the key their label gives.

    Actions labelled to earn nothing count too: crediting one is a mistake.
    Only meaningful when the LLM knows each action's label (the scripted
    one); ``None`` when no record carries a label (a live run).
    """
    labelled = [r for r in done if r.labelled or r.expected_key is not None]
    if not labelled:
        return None
    return round(sum(1 for r in labelled if r.matched_action == r.expected_key) / len(labelled), 3)


def needs_metrics(records: Sequence[BeatRecord]) -> dict:
    with_needs = [r for r in records if r.needs]
    satisfaction = [r.satisfaction for r in with_needs]
    lowest: dict[str, float] = {}
    critical = 0
    for record in with_needs:
        physiological = [v for n, v in record.needs.items() if NEED_LEVELS.get(n) == "PHYSIOLOGICAL"]
        if physiological and min(physiological) <= PHYSIOLOGICAL_CRITICAL:
            critical += 1
        for name, value in record.needs.items():
            level = NEED_LEVELS.get(name)
            if level is not None:
                lowest[level] = round(min(value, lowest.get(level, value)), 1)
    return {
        "satisfaction_first": round(satisfaction[0], 1) if satisfaction else None,
        "satisfaction_min": round(min(satisfaction), 1) if satisfaction else None,
        "satisfaction_mean": round(mean(satisfaction), 1) if satisfaction else None,
        "satisfaction_last": round(satisfaction[-1], 1) if satisfaction else None,
        "critical_physiological_steps": critical,
        "lowest_by_level": dict(sorted(lowest.items())),
    }


def _events(records: Iterable[BeatRecord], kind: str) -> Counter:
    return Counter(e.get("event") for r in records for e in r.events if e.get("kind") == kind)


def goal_and_plan_metrics(records: Sequence[BeatRecord]) -> dict:
    goals, plans = _events(records, "goal"), _events(records, "plan")
    last = records[-1] if records else None
    return {
        "goals_generated": goals["created"],
        "goals_advanced": goals["advanced"],
        "goals_completed": goals["completed"],
        "goals_abandoned": (last.goals or {}).get("abandoned", 0) if last else 0,
        "plans_created": (last.plans or {}).get("total", 0) if last else 0,
        "plan_steps_completed": plans["step_completed"],
        "plan_steps_overridden": plans["overridden"],
        "replans": plans["replanned"],
        "plans_finished": plans["completed"],
        "plans_failed": (last.plans or {}).get("failed", 0) if last else 0,
        "active_lessons_end": last.active_lessons if last else 0,
    }


def plan_metrics(records: Sequence[BeatRecord]) -> dict:
    """How she carries out her plans, from each beat's step evaluation.

    ``followed`` is judged by structure when the step has it (what she did
    matched the step), else by the decision's claim; ``false_follow_claims``
    counts structured steps she said she followed and did not.
    ``deferred_by_reason`` counts the steps she did not follow by the reason
    she gave ("none" for no usable one); ``suspended`` those set aside for an
    urgent need her needs confirmed. ``completion_rate`` is the share of the
    plans that ended (finished, failed or replanned) that were finished.
    A rate with nothing to count is ``None`` (shown as n/a), not 0.
    """
    evaluated = [r.plan_progress for r in records if r.kind == "beat" and r.plan_progress]
    followed = [p for p in evaluated if p.get("followed")]
    deferred = [p for p in evaluated if not p.get("followed")]
    last = (records[-1].plans or {}) if records else {}
    ended = sum(last.get(status, 0) for status in ("completed", "failed", "replanned"))
    return {
        "steps_evaluated": len(evaluated),
        "structured_share": round(sum(1 for p in evaluated if p.get("structured")) / len(evaluated), 3)
        if evaluated else None,
        "steps_followed": len(followed),
        "follow_rate": round(len(followed) / len(evaluated), 3) if evaluated else None,
        "steps_completed": sum(1 for p in evaluated if p.get("result") == "step_completed"),
        "steps_in_progress": sum(1 for p in evaluated if p.get("result") == "step_in_progress"),
        "false_follow_claims": sum(1 for p in deferred if p.get("structured") and p.get("claim") == "follow"),
        "deferred": len(deferred),
        "deferred_by_reason": dict(sorted(Counter(p.get("reason") or "none" for p in deferred).items())),
        "suspended": sum(1 for p in deferred if p.get("excused")),
        "plans_finished": _events(records, "plan")["completed"],
        "plans_ended": ended,
        "completion_rate": round(last.get("completed", 0) / ended, 3) if ended else None,
    }


def robustness_metrics(records: Sequence[BeatRecord]) -> dict:
    """Beats held back or failed, and the LLM calls a beat made.

    The call metrics are ``None`` (unavailable, not zero) when any beat's
    calls could not be counted.
    """
    attempted = [r for r in records if r.kind in ATTEMPTED]
    held_back = sum(1 for r in records if r.kind == "beat" and r.held_back)
    failed = sum(1 for r in records if r.kind == "failed")
    # Why each failed beat failed (cut short): a run that fails must say so.
    errors = [f"{r.at}: {r.error[:200]}" for r in records if r.kind == "failed" and r.error]
    if any(r.llm_calls is None for r in attempted):
        return {"held_back_beats": held_back, "failed_beats": failed, "failed_beat_errors": errors,
                "llm_calls_per_beat_mean": None,
                "llm_calls_per_beat_max": None, "llm_calls_per_beat_by_kind": None}
    totals = [sum(r.llm_calls.values()) for r in attempted]
    by_kind: Counter = Counter()
    for record in attempted:
        by_kind.update(record.llm_calls)
    return {
        "held_back_beats": held_back,
        "failed_beats": failed,
        "failed_beat_errors": errors,
        "llm_calls_per_beat_mean": round(mean(totals), 2) if totals else 0.0,
        "llm_calls_per_beat_max": max(totals) if totals else 0,
        "llm_calls_per_beat_by_kind": {
            kind: round(count / len(attempted), 2) for kind, count in sorted(by_kind.items())
        } if attempted else {},
    }


def movement_metrics(records: Sequence[BeatRecord], start: str = "Jenbina's House") -> dict:
    places = [start] + [r.location for r in records if r.location]
    return {"places_visited": len(set(places)), "places": sorted(set(places))}


def memory_metrics(records: Sequence[BeatRecord]) -> dict:
    """Her memory of her own life: what it holds, what it gave her decisions,
    and the days she looked back on. ``look_back_failures`` counts the look
    backs that wrote no summary for a pending day (the LLM call raised or its
    answer was unusable); ``look_back_errors`` says why."""
    beats = [r for r in records if r.kind == "beat"]
    recalled = [r.recalled for r in beats]
    days = [r.day_summary for r in records if r.day_summary]
    failures = [f"{r.at}: {r.look_back_error}" for r in records if r.look_back_error]
    return {
        "episodes_available": records[-1].episodes_available if records else 0,
        "day_summaries_written": len(days),
        "summary_days": days,
        "recall_share": round(sum(1 for n in recalled if n > 0) / len(recalled), 3) if recalled else 0.0,
        "recalled_per_beat_mean": round(mean(recalled), 2) if recalled else 0.0,
        "look_back_calls": None if any(r.look_back_calls is None for r in records)
        else sum(r.look_back_calls for r in records),
        "look_back_failures": len(failures),
        "look_back_errors": failures,
    }


def prediction_metrics(records: Sequence[BeatRecord]) -> dict:
    """What she expected of her actions against what happened.

    ``predicted_share`` is over the beats she acted in (not held back);
    ``hit_rate``, ``mean_surprise`` and ``calibration_gap`` (mean chance she
    gave minus hit rate: above 0 is overconfident) are over the beats whose
    prediction was compared with an outcome.
    """
    done = [r for r in records if r.kind == "beat" and r.chosen_action and not r.held_back]
    checked = [r for r in done if r.surprise is not None]
    hits = sum(1 for r in checked if r.prediction_held)
    return {
        "predicted_share": round(sum(1 for r in done if r.predicted) / len(done), 3) if done else None,
        "checked": len(checked),
        "hit_rate": round(hits / len(checked), 3) if checked else None,
        "mean_surprise": round(mean(r.surprise for r in checked), 3) if checked else None,
        "notable_surprises": sum(1 for r in checked if r.surprise >= NOTABLE_SURPRISE),
        "calibration_gap": round(mean(r.chance for r in checked) - hits / len(checked), 3) if checked else None,
        "lessons_reinforced": sum(r.lessons_reinforced_by_prediction for r in records),
        "lessons_contradicted": sum(r.lessons_contradicted_by_prediction for r in records),
        "early_extractions": sum(r.early_extractions for r in records),
    }


@dataclass
class ReplayMetrics:
    steps: int
    beats: int
    sleep_steps: int
    wait_steps: int
    actions: dict = field(default_factory=dict)
    needs: dict = field(default_factory=dict)
    goals_and_plans: dict = field(default_factory=dict)
    robustness: dict = field(default_factory=dict)
    movement: dict = field(default_factory=dict)
    memory: dict = field(default_factory=dict)
    predictions: dict = field(default_factory=dict)
    plans: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


def compute_metrics(records: Sequence[BeatRecord]) -> ReplayMetrics:
    return ReplayMetrics(
        steps=len(records),
        beats=sum(1 for r in records if r.kind in ATTEMPTED),
        sleep_steps=sum(1 for r in records if r.kind == "sleep"),
        wait_steps=sum(1 for r in records if r.kind == "wait"),
        actions=action_metrics(records),
        needs=needs_metrics(records),
        goals_and_plans=goal_and_plan_metrics(records),
        robustness=robustness_metrics(records),
        movement=movement_metrics(records),
        memory=memory_metrics(records),
        predictions=prediction_metrics(records),
        plans=plan_metrics(records),
    )


def average(dicts: Sequence[dict]) -> dict:
    """Average numbers key by key, recursively; lists and text are dropped.

    A key missing from some runs averages over the runs that have it, and a
    count missing from a ``Counter``-like dict (credited keys) counts as 0.
    """
    if not dicts:
        return {}
    keys = []
    for d in dicts:
        keys += [k for k in d if k not in keys]
    result: dict = {}
    for key in keys:
        values = [d[key] for d in dicts if key in d and d[key] is not None]
        if not values and any(key in d and d[key] is None for d in dicts):
            result[key] = None   # unavailable in every run: stays unavailable, not dropped
        elif values and all(isinstance(v, dict) for v in values):
            if key in ("credited_keys", "llm_calls_per_beat_by_kind", "deferred_by_reason"):
                names = sorted(set().union(*values))
                values = [{k: d.get(k, 0) for k in names} for d in values]
            result[key] = average(values)
        elif values and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in values):
            result[key] = round(sum(values) / len(values), 3)
    return result


# Why a metric can be n/a, for the notes under the table.
UNAVAILABLE_BECAUSE = {
    "actions.crediting_agreement": "needs each action's label, which only the scripted LLM knows; "
                                   "a live model's actions have none (credited_share is still measured)",
    "robustness.llm_calls_per_beat_mean": "the model's calls could not be counted",
    "robustness.llm_calls_per_beat_max": "the model's calls could not be counted",
    "robustness.llm_calls_per_beat_by_kind": "the model's calls could not be counted",
    "memory.look_back_calls": "the model's calls could not be counted",
}


def unavailable_notes(metrics: dict) -> list[str]:
    """One line per n/a metric: why it is unknown, or that there was nothing to measure."""
    notes: list[str] = []

    def walk(prefix: str, value: Any) -> None:
        if isinstance(value, dict):
            for key, inner in value.items():
                walk(f"{prefix}.{key}" if prefix else key, inner)
        elif value is None:
            notes.append(f"{prefix}: n/a, {UNAVAILABLE_BECAUSE.get(prefix, 'nothing to measure in this run')}")

    walk("", metrics)
    return notes


def format_table(metrics: dict) -> str:
    """Two columns, one metric per line; nested dicts are flattened.

    ``None`` (unknown or nothing to measure) is shown as ``n/a``; an empty
    list or dict as ``-``.
    """
    rows: list[tuple[str, str]] = []

    def walk(prefix: str, value: Any) -> None:
        if isinstance(value, dict) and prefix.split(".")[-1] not in (
                "credited_keys", "lowest_by_level", "llm_calls_per_beat_by_kind", "deferred_by_reason"):
            for key, inner in value.items():
                walk(f"{prefix}.{key}" if prefix else key, inner)
        elif isinstance(value, dict):
            rows.append((prefix, ", ".join(f"{k} {v}" for k, v in value.items()) or "-"))
        elif isinstance(value, list):
            rows.append((prefix, ", ".join(map(str, value)) or "-"))
        else:
            rows.append((prefix, "n/a" if value is None else str(value)))

    walk("", metrics)
    width = max(len(name) for name, _ in rows) if rows else 0
    return "\n".join(f"{name:<{width}}  {value}" for name, value in rows)
