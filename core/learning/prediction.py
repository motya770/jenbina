"""What she expects an action to do, and how far the outcome differs from it.

The decide step may return a ``prediction``: the needs she expects the action
to improve and how likely she thinks it is to work as intended::

    "prediction": {"improves": ["hunger", "health"], "chance": 0.8}

``parse_prediction`` checks it against her real need names; anything absent
or unusable is ``None`` ("no prediction"), never a guess. After the outcome is
known, ``compare`` measures it against what actually happened and gives a
surprise score in [0, 1]. Everything here is pure: no LLM, no clock.

Surprise, with P the predicted needs that could still rise (a need with less
than ``IMPROVED_EPSILON`` of room below its ceiling is left out: it could not
rise by that much whatever she did), A the needs that rose by at least ``IMPROVED_EPSILON``
and c the chance she gave:

* ``missed`` = |P - A| / |P| (0 when P is empty): what she expected that did
  not happen;
* ``unexpected`` = |A - P_all| / |A| (0 when A is empty), with P_all every
  need she named: what happened that she did not expect;
* the prediction *held* when the action was performed and ``missed`` <= 0.5
  (at least half of what she expected came true; with nothing scoreable
  expected, being performed is enough);
* surprise = c when it did not hold: a failure she was sure would not happen
  (c near 1) is the largest surprise, one she half expected is small;
* surprise = max(missed, UNEXPECTED_WEIGHT * unexpected, (1 - c) / 2) when it
  held: a success is surprising only as far as the needs differed from what
  she named, or as far as she doubted it (at most 0.5).

``IMPROVED_EPSILON`` is 1 point. Within a beat the comparison reads her needs
right after the action is credited and before decay is applied, so decay does
not enter it; the smallest gain crediting gives is about 2.5 points (a nap's
3 points of sleep at a 15-minute beat, or a 5-point secondary effect halved
while her body is weak), so 1 point separates a real gain from rounding.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Mapping, Optional, Sequence

IMPROVED_EPSILON = 1.0
UNEXPECTED_WEIGHT = 0.3
HELD_MISSED_AT_MOST = 0.5
# A surprise at least this large is a life event and is shown to lesson extraction.
NOTABLE_SURPRISE = 0.5
# A surprise at least this large brings the next lesson extraction forward.
STRONG_SURPRISE = 0.75
# At most this many predicted needs are kept: one action is credited to one
# category, which raises a few needs, so a longer list would mostly miss.
MAX_PREDICTED_NEEDS = 3


def _need_name(value) -> Optional[str]:
    if not isinstance(value, str):
        return None
    name = "_".join(value.strip().lower().replace("-", " ").split())
    return name or None


def _chance(value) -> Optional[float]:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number != number or not 0.0 <= number <= 1.0:   # NaN, or not a probability
        return None
    return number


@dataclass(frozen=True)
class Prediction:
    """The needs she expects an action to improve and the chance it works."""

    improves: tuple
    chance: float

    def to_dict(self) -> dict:
        return {"improves": list(self.improves), "chance": self.chance}


def parse_prediction(value, need_names: Iterable[str]) -> Optional[Prediction]:
    """The decision's ``prediction`` as a ``Prediction``, ``None`` when unusable.

    ``improves`` must be a list of need names; names that are not her needs
    are dropped, and a non-empty list with no real need left is unusable. An
    empty list is an answer: she expects nothing to improve. Only the first
    ``MAX_PREDICTED_NEEDS`` distinct real needs are kept, in her order; a
    longer list is cut there, not rejected. ``chance`` must be a number from
    0 to 1.
    """
    if not isinstance(value, Mapping):
        return None
    improves = value.get("improves")
    chance = _chance(value.get("chance"))
    if not isinstance(improves, (list, tuple)) or chance is None:
        return None
    known = set(need_names)
    names = []
    for item in improves:
        name = _need_name(item)
        if name in known and name not in names:
            names.append(name)
            if len(names) == MAX_PREDICTED_NEEDS:
                break
    if improves and not names:
        return None
    return Prediction(tuple(names), chance)


def improved_needs(before: Mapping[str, float], after: Mapping[str, float],
                   epsilon: float = IMPROVED_EPSILON) -> list:
    """Needs that rose by at least ``epsilon`` from ``before`` to ``after``."""
    risen = []
    for name, old in (before or {}).items():
        try:
            if float(after[name]) - float(old) >= epsilon:
                risen.append(name)
        except (KeyError, TypeError, ValueError):
            continue
    return sorted(risen)


def full_needs(before: Mapping[str, float], ceilings: Mapping[str, float],
               epsilon: float = IMPROVED_EPSILON) -> list:
    """Needs with less than ``epsilon`` of room below their ceiling: they could
    not rise by ``epsilon`` (what ``improved_needs`` counts as a gain). A need
    with exactly ``epsilon`` of room can still rise, so it is scored."""
    full = []
    for name, value in (before or {}).items():
        try:
            if float(value) + epsilon > float(ceilings.get(name, 100.0)):
                full.append(name)
        except (TypeError, ValueError):
            continue
    return sorted(full)


@dataclass(frozen=True)
class Outcome:
    """What happened: whether she did it, whether it was credited, what rose."""

    performed: bool
    credited: bool
    improved: tuple = ()

    def to_dict(self) -> dict:
        return {"performed": self.performed, "credited": self.credited, "improved": list(self.improved)}


@dataclass(frozen=True)
class Comparison:
    """A prediction measured against its outcome."""

    held: bool
    surprise: float
    missed: tuple = ()          # expected to improve and did not
    unexpected: tuple = ()      # improved without being expected
    scored: tuple = ()          # the expected needs that could have improved

    def to_dict(self) -> dict:
        return {"held": self.held, "surprise": self.surprise, "missed": list(self.missed),
                "unexpected": list(self.unexpected), "scored": list(self.scored)}


def compare(prediction: Prediction, outcome: Outcome, could_not_improve: Sequence[str] = ()) -> Comparison:
    """How far ``outcome`` differs from ``prediction`` (see the module docstring)."""
    blocked = set(could_not_improve)
    actual = set(outcome.improved)
    scored = [name for name in prediction.improves if name not in blocked]
    missed = [name for name in scored if name not in actual]
    unexpected = sorted(actual - set(prediction.improves))
    missed_share = len(missed) / len(scored) if scored else 0.0
    unexpected_share = len(unexpected) / len(actual) if actual else 0.0
    held = bool(outcome.performed) and missed_share <= HELD_MISSED_AT_MOST
    c = prediction.chance
    if held:
        surprise = max(missed_share, UNEXPECTED_WEIGHT * unexpected_share, (1.0 - c) / 2.0)
    else:
        surprise = c
    return Comparison(held, round(min(1.0, max(0.0, surprise)), 3), tuple(missed), tuple(unexpected),
                      tuple(scored))


# --------------------------------------------------------------------------
# Calibration: how often what she expected came true
# --------------------------------------------------------------------------

CALIBRATION_WINDOW = 50
SURE_AT_LEAST = 0.7
NO_CALIBRATION = "No predictions checked yet."


@dataclass
class Calibration:
    """Her last ``CALIBRATION_WINDOW`` checked predictions as (chance, held)."""

    checks: list = field(default_factory=list)

    def add(self, chance: float, held: bool) -> None:
        self.checks.append([round(float(chance), 3), bool(held)])
        del self.checks[:-CALIBRATION_WINDOW]

    def stats(self) -> dict:
        n = len(self.checks)
        if not n:
            return {"checked": 0, "hit_rate": None, "mean_chance": None, "gap": None,
                    "sure": 0, "sure_hits": 0}
        hits = sum(1 for _, held in self.checks if held)
        mean_chance = sum(chance for chance, _ in self.checks) / n
        sure = [held for chance, held in self.checks if chance >= SURE_AT_LEAST]
        return {"checked": n, "hit_rate": round(hits / n, 3), "mean_chance": round(mean_chance, 3),
                "gap": round(mean_chance - hits / n, 3), "sure": len(sure), "sure_hits": sum(sure)}

    def format_for_prompt(self) -> str:
        """One line: how her expectations have compared with what happened."""
        s = self.stats()
        if not s["checked"]:
            return NO_CALIBRATION
        line = (f"of my last {s['checked']} predictions {s['hit_rate']:.0%} came true, "
                f"while I gave them {s['mean_chance']:.0%} on average")
        if s["sure"]:
            line += f"; when I was {SURE_AT_LEAST:.0%}+ sure, {s['sure_hits']} of {s['sure']} came true"
        return line + "."

    def to_dict(self) -> dict:
        return {"checks": [list(check) for check in self.checks]}

    @classmethod
    def from_dict(cls, data) -> "Calibration":
        record = cls()
        for item in (data or {}).get("checks", []) if isinstance(data, Mapping) else []:
            if isinstance(item, (list, tuple)) and len(item) == 2:
                chance = _chance(item[0])
                if chance is not None:
                    record.add(chance, bool(item[1]))
        return record
