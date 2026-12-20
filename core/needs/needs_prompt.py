"""Her needs as a prompt shows them: every need, by level, full ones marked.

Pure: reads the needs system and nothing else. "Full" is the notion the
prediction check uses (``full_needs`` with ``need_ceilings``): a need with less
than a point of room below its ceiling cannot rise, so a prediction is not
held to it. The most pressing needs are the lowest ones, with the urgent needs
(``core/planning/planning_system.urgent_needs``, passed in by the caller) first.
"""

from __future__ import annotations

from typing import Mapping, Optional

from ..learning.prediction import full_needs
from .maslow_needs import NeedLevel

PRESSING_COUNT = 3

LEVEL_LABELS = {
    NeedLevel.PHYSIOLOGICAL: "Physiological",
    NeedLevel.SAFETY: "Safety",
    NeedLevel.SOCIAL: "Social",
    NeedLevel.ESTEEM: "Esteem",
    NeedLevel.SELF_ACTUALIZATION: "Self-actualization",
}


def need_ceilings(maslow_needs) -> dict:
    """The most each need can reach: 100, or more for the growth needs."""
    return {name: max(100.0, float(getattr(need, "max_satisfaction", 100.0)))
            for name, need in maslow_needs.needs.items()}


def _satisfactions(maslow_needs) -> dict:
    return {name: float(need.satisfaction) for name, need in maslow_needs.needs.items()}


def pressing_needs(maslow_needs, urgent: Optional[Mapping[str, float]] = None,
                   count: int = PRESSING_COUNT) -> list:
    """``[(name, satisfaction)]``: the urgent needs, then the lowest of the rest,
    lowest first within each, at least ``count`` long when there are enough
    needs that are not full. Ties keep the needs system's order."""
    values = _satisfactions(maslow_needs)
    order = {name: index for index, name in enumerate(values)}
    full = set(full_needs(values, need_ceilings(maslow_needs)))
    rank = lambda name: (values[name], order[name])  # noqa: E731
    first = sorted((name for name in (urgent or {}) if name in values), key=rank)
    rest = sorted((name for name in values if name not in full and name not in first), key=rank)
    chosen = first + rest[:max(0, count - len(first))]
    return [(name, values[name]) for name in chosen]


def format_pressing_needs(maslow_needs, urgent: Optional[Mapping[str, float]] = None,
                          count: int = PRESSING_COUNT) -> str:
    """``"meaning 15, purpose 20 (urgent)"``, lowest first; ``"none"`` when all are full."""
    urgent = urgent or {}
    entries = [f"{name} {value:.0f}" + (" (urgent)" if name in urgent else "")
               for name, value in pressing_needs(maslow_needs, urgent, count)]
    return ", ".join(entries) or "none"


def format_needs_for_prompt(maslow_needs, urgent: Optional[Mapping[str, float]] = None) -> str:
    """One line per Maslow level with every need and its rounded satisfaction,
    ``(full)`` after the needs that cannot rise, then the most pressing ones."""
    values = _satisfactions(maslow_needs)
    ceilings = need_ceilings(maslow_needs)
    full = set(full_needs(values, ceilings))
    lines = []
    for level in NeedLevel:
        names = [name for name, need in maslow_needs.needs.items() if need.level == level]
        if not names:
            continue
        label = LEVEL_LABELS.get(level, level.name.title())
        if any(ceilings[name] > 100.0 for name in names):
            label += " (can grow past 100)"
        entries = [f"{name} {values[name]:.0f}" + (" (full)" if name in full else "") for name in names]
        lines.append(f"{label}: " + ", ".join(entries))
    lines.append("Most pressing (lowest first): " + format_pressing_needs(maslow_needs, urgent))
    return "\n".join(lines)
