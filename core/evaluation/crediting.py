"""Score any resolver of a chosen action against the labelled cases.

A resolver maps a chosen action to a label: an action key, a destination, or
``None``. Today the beat uses two text heuristics (``match_action_key`` and
``_detect_location_from_action``); a later resolver may read the whole
decision dict instead. Both plug in here: pass ``takes="decision"`` for a
resolver that is given ``{"chosen_action": text, ...}``.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Literal, Optional

from .action_cases import ACTION_CASES, LabelledAction

Resolver = Callable[[Any], Optional[str]]
Target = Literal["key", "destination"]
NONE_LABEL = "None"


def _label(value: Optional[str]) -> str:
    return NONE_LABEL if value is None else str(value)


@dataclass(frozen=True)
class Miss:
    text: str
    expected: Optional[str]
    got: Optional[str]
    note: str = ""

    def to_dict(self) -> dict:
        return {"text": self.text, "expected": self.expected, "got": self.got, "note": self.note}


@dataclass
class CreditingScore:
    """How well one resolver labels the cases for one target."""
    target: str
    total: int
    correct: int
    # expected label -> {"total": n, "correct": n, "got": {label: count}}
    confusion: dict[str, dict[str, Any]] = field(default_factory=dict)
    misses: list[Miss] = field(default_factory=list)

    @property
    def accuracy(self) -> float:
        return self.correct / self.total if self.total else 0.0

    def to_dict(self) -> dict:
        return {
            "target": self.target, "total": self.total, "correct": self.correct,
            "accuracy": round(self.accuracy, 4), "confusion": self.confusion,
            "misses": [miss.to_dict() for miss in self.misses],
        }


def score(
    resolver: Resolver,
    target: Target = "key",
    cases: Iterable[LabelledAction] = ACTION_CASES,
    takes: Literal["text", "decision"] = "text",
) -> CreditingScore:
    """Run ``resolver`` on every case and compare with its ``target`` label.

    A resolver that raises is scored as answering ``None`` for that case,
    so one bad sentence cannot hide the rest of the result.
    """
    if target not in ("key", "destination"):
        raise ValueError(f"Unknown target {target!r}: use 'key' or 'destination'.")
    total = correct = 0
    confusion: dict[str, dict[str, Any]] = {}
    misses: list[Miss] = []
    for case in cases:
        expected = getattr(case, target)
        argument = case.decision if takes == "decision" else case.text
        try:
            got = resolver(argument)
        except Exception:  # noqa: BLE001 - a crashing resolver is a wrong answer
            got = None
        total += 1
        row = confusion.setdefault(_label(expected), {"total": 0, "correct": 0, "got": Counter()})
        row["total"] += 1
        row["got"][_label(got)] += 1
        if got == expected:
            correct += 1
            row["correct"] += 1
        else:
            misses.append(Miss(case.text, expected, got, case.note))
    for row in confusion.values():
        row["got"] = dict(row["got"].most_common())
    return CreditingScore(target, total, correct, dict(sorted(confusion.items())), misses)


def current_resolvers() -> tuple[Resolver, Resolver]:
    """The heuristics the beat uses today: (action key, destination)."""
    from core.simulation_runner import _detect_location_from_action, match_action_key
    return match_action_key, _detect_location_from_action


def score_current() -> tuple[CreditingScore, CreditingScore]:
    """Key and destination scores of today's heuristics on all cases."""
    keys, places = current_resolvers()
    return score(keys, "key"), score(places, "destination")


def format_score(result: CreditingScore, show_misses: int = 0) -> str:
    """A few lines for a terminal: accuracy, the worst keys, and some misses."""
    lines = [f"{result.target:<12} {result.correct}/{result.total} = {result.accuracy:.1%}"]
    worst = sorted(
        ((name, row) for name, row in result.confusion.items() if row["correct"] < row["total"]),
        key=lambda item: (item[1]["correct"] / item[1]["total"], item[0]),
    )
    for name, row in worst[:5]:
        wrong = {got: n for got, n in row["got"].items() if got != name}
        lines.append(f"  {name}: {row['correct']}/{row['total']} right; instead {wrong}")
    for miss in result.misses[:show_misses]:
        lines.append(f"  miss: {miss.text!r} expected {miss.expected}, got {miss.got}")
    return "\n".join(lines)
