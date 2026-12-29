"""How close a friend is, in words. Pure."""

from __future__ import annotations


def closeness_word(closeness: float) -> str:
    """Closeness (0 to 100) as she and her owner read it."""
    if closeness < 40:
        return "new"
    if closeness < 50:
        return "getting to know each other"
    if closeness < 70:
        return "friend"
    return "close friend"
