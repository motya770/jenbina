"""Score any resolver of a chosen action against the labelled cases.

A resolver maps a chosen action to a label: an action key, a destination, or
``None``. The text heuristics (``match_action_key`` and
``_detect_location_from_action``) read the sentence; the beat's resolvers
(``resolve_action_key`` and ``resolve_destination``) read the whole decision
dict and use the heuristics only as a fallback. Both plug in here: pass
``takes="decision"`` for a resolver that is given ``{"chosen_action": text,
...}``, and ``decision_of`` to choose which decision each case becomes.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Literal, Optional

from .action_cases import ACTION_CASES, LabelledAction

Resolver = Callable[[Any], Optional[str]]
DecisionOf = Callable[[LabelledAction], dict]
Target = Literal["key", "destination"]
NONE_LABEL = "None"
# What the confusion table shows for a case on which the resolver raised.
ERROR_LABEL = "<error>"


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
    # Cases on which the resolver raised: each is also a miss, whatever its label.
    errors: int = 0

    @property
    def accuracy(self) -> float:
        return self.correct / self.total if self.total else 0.0

    def to_dict(self) -> dict:
        return {
            "target": self.target, "total": self.total, "correct": self.correct,
            "accuracy": round(self.accuracy, 4), "errors": self.errors, "confusion": self.confusion,
            "misses": [miss.to_dict() for miss in self.misses],
        }


def score(
    resolver: Resolver,
    target: Target = "key",
    cases: Iterable[LabelledAction] = ACTION_CASES,
    takes: Literal["text", "decision"] = "text",
    decision_of: Optional[DecisionOf] = None,
) -> CreditingScore:
    """Run ``resolver`` on every case and compare with its ``target`` label.

    With ``takes="decision"`` the resolver is given ``decision_of(case)``,
    by default ``case.decision`` (the sentence alone). A resolver that raises
    on a case misses it, whatever its label (a crash is never right, not even
    where the answer is ``None``), and is counted in ``errors``; one bad
    sentence cannot hide the rest of the result.
    """
    if target not in ("key", "destination"):
        raise ValueError(f"Unknown target {target!r}: use 'key' or 'destination'.")
    total = correct = errors = 0
    confusion: dict[str, dict[str, Any]] = {}
    misses: list[Miss] = []
    for case in cases:
        expected = getattr(case, target)
        if takes == "decision":
            argument = decision_of(case) if decision_of is not None else case.decision
        else:
            argument = case.text
        try:
            got, raised = resolver(argument), None
        except Exception as err:  # noqa: BLE001 - a crashing resolver is a wrong answer
            got, raised = None, err
        total += 1
        row = confusion.setdefault(_label(expected), {"total": 0, "correct": 0, "got": Counter()})
        row["total"] += 1
        if raised is not None:
            errors += 1
            row["got"][ERROR_LABEL] += 1
            note = f"raised {type(raised).__name__}" + (f"; {case.note}" if case.note else "")
            misses.append(Miss(case.text, expected, None, note))
            continue
        row["got"][_label(got)] += 1
        if got == expected:
            correct += 1
            row["correct"] += 1
        else:
            misses.append(Miss(case.text, expected, got, case.note))
    for row in confusion.values():
        row["got"] = dict(row["got"].most_common())
    return CreditingScore(target, total, correct, dict(sorted(confusion.items())), misses, errors)


def current_resolvers() -> tuple[Resolver, Resolver]:
    """The heuristics the beat uses today: (action key, destination)."""
    from core.simulation_runner import _detect_location_from_action, match_action_key
    return match_action_key, _detect_location_from_action


def score_current() -> tuple[CreditingScore, CreditingScore]:
    """Key and destination scores of today's heuristics on all cases."""
    keys, places = current_resolvers()
    return score(keys, "key"), score(places, "destination")


def labelled_decision(case: LabelledAction) -> dict:
    """The case as a decision that names its labelled category and destination."""
    return {"chosen_action": case.text, "action_category": case.key or "none",
            "destination": case.destination}


def invalid_decision(case: LabelledAction) -> dict:
    """The case as a decision whose category and destination are both unusable."""
    return {"chosen_action": case.text, "action_category": "self-care", "destination": "somewhere nearby"}


# The decisions the beat's resolver is scored on: (name, how a case becomes one).
DECISION_VARIANTS: tuple[tuple[str, Optional[DecisionOf]], ...] = (
    ("fields labelled", labelled_decision),
    ("fields missing", None),
    ("fields invalid", invalid_decision),
)


def decision_resolvers() -> tuple[Resolver, Resolver]:
    """The beat's resolvers of a whole decision: (action key, destination)."""
    from core.simulation_runner import resolve_action_key, resolve_destination
    return resolve_action_key, resolve_destination


def score_decisions() -> dict[str, tuple[CreditingScore, CreditingScore]]:
    """Key and destination scores of the beat's resolver for each decision variant.

    With the labelled fields it must be right every time (the plumbing);
    with them missing or invalid it falls back to the text heuristics and
    must score exactly what they do.
    """
    keys, places = decision_resolvers()
    return {
        name: (score(keys, "key", takes="decision", decision_of=make),
               score(places, "destination", takes="decision", decision_of=make))
        for name, make in DECISION_VARIANTS
    }


def format_score(result: CreditingScore, show_misses: int = 0) -> str:
    """A few lines for a terminal: accuracy, the worst keys, and some misses."""
    lines = [f"{result.target:<12} {result.correct}/{result.total} = {result.accuracy:.1%}"
             + (f" ({result.errors} raised)" if result.errors else "")]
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
