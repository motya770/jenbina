"""The vocabulary of Jenbina's life events, their one-line titles, and the
``EventLog`` that persists them per user.

This module has no Streamlit dependency so the headless runner can record
the same events as the UI.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from typing import Optional

from core.friends.contact import Contact, outcome_sentence

THOUGHT = "thought"
ACTION = "action"
MOOD = "mood"
GOAL = "goal"
PLAN = "plan"
MOVE = "move"
SLEEP = "sleep"
WAKE = "wake"
GAP = "gap"
BODY = "body"
SURPRISE = "surprise"
CONTACT = "contact"
KINDS = (THOUGHT, ACTION, MOOD, GOAL, PLAN, MOVE, SLEEP, WAKE, GAP, BODY, SURPRISE, CONTACT)

ACTION_TITLE_LIMIT = 90
MOOD_MIN_DELTA = 1.0


@dataclass
class TimelineEvent:
    """One entry of Jenbina's day. ``title`` is the line the timeline shows."""

    kind: str
    title: str
    detail: dict = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    id: Optional[int] = None


# --------------------------------------------------------------------------
# Text helpers
# --------------------------------------------------------------------------

def format_duration(td: timedelta) -> str:
    """Whole elapsed minutes, with hours when needed and no negative time."""
    minutes = max(0, int(td.total_seconds() // 60))
    hours, minutes = divmod(minutes, 60)
    return f"{hours}h {minutes}m" if hours else f"{minutes}m"


def shorten(text: str, limit: int = ACTION_TITLE_LIMIT) -> str:
    """Cut ``text`` to at most ``limit`` characters, at a word boundary when
    there is one, ending with an ellipsis."""
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    head = text[: limit - 1]
    cut = head.rfind(" ")
    if cut > 0:
        head = head[:cut]
    return head.rstrip() + "…"


def lessons_text(lessons) -> str:
    """Lessons as one line: lists joined with '; ', strings as they are."""
    if not lessons:
        return ""
    if isinstance(lessons, (list, tuple)):
        return "; ".join(str(item) for item in lessons if str(item).strip())
    return str(lessons)


def mood_changes(before: dict, after: dict, limit: int = 3) -> dict:
    """``{emotion: (before, after)}`` for the ``limit`` largest changes of at
    least one point, for emotions present on both sides."""
    deltas = []
    for name, old in (before or {}).items():
        if name not in (after or {}):
            continue
        new = after[name]
        try:
            if abs(float(new) - float(old)) >= MOOD_MIN_DELTA:
                deltas.append((abs(float(new) - float(old)), name, old, new))
        except (TypeError, ValueError):
            continue
    deltas.sort(key=lambda item: item[0], reverse=True)
    return {name: (old, new) for _, name, old, new in deltas[:limit]}


# --------------------------------------------------------------------------
# Builders: one per kind, titles computed here and only here
# --------------------------------------------------------------------------

def make_thought(mode: str, text: str) -> TimelineEvent:
    return TimelineEvent(THOUGHT, text, {"mode": mode, "text": text})


def make_action(action: str, reasoning: str, lessons, satisfaction_before: float,
                satisfaction_after: float, location: str, time_of_day: str,
                weather: str, temperature: float, outcome: str = "",
                held_back: bool = False) -> TimelineEvent:
    if isinstance(lessons, str):
        lessons_list = [lessons] if lessons.strip() else []
    else:
        lessons_list = [str(item) for item in (lessons or [])]
    # An action she chose and then did not take (it failed her safety check).
    lead = "Jenbina held back from " if held_back else "Jenbina decided to "
    title = lead + shorten(str(action or "").lower(), ACTION_TITLE_LIMIT)
    detail = {
        "action": action,
        "reasoning": reasoning or "",
        "lessons": lessons_list,
        "satisfaction_before": satisfaction_before,
        "satisfaction_after": satisfaction_after,
        "location": location,
        "time_of_day": time_of_day,
        "weather": weather,
        "temperature": temperature,
    }
    if outcome:
        # A real world reports what actually happened; holding back says why.
        detail["outcome"] = str(outcome)
    if held_back:
        detail["held_back"] = True
    return TimelineEvent(ACTION, title, detail)


def make_mood(changes: dict, source: str) -> Optional[TimelineEvent]:
    if not changes:
        return None
    total = sum(float(new) - float(old) for old, new in changes.values())
    word = "lifted" if total > 0 else "dipped"
    parts = ", ".join(f"{name} {float(old):.0f} → {float(new):.0f}" for name, (old, new) in changes.items())
    return TimelineEvent(MOOD, f"Mood {word}: {parts}", {
        "source": source,
        "changes": {name: [old, new] for name, (old, new) in changes.items()},
    })


def make_goal(event: str, description: str, progress: float) -> TimelineEvent:
    if event == "created":
        title = f"New goal: {description}"
    elif event == "completed":
        title = f"Goal reached: {description}"
    else:
        title = f"Goal advanced: {description} → {float(progress):.0%}"
    return TimelineEvent(GOAL, title, {"event": event, "description": description, "progress": progress})


def make_plan(event: str, goal: str, step: str) -> TimelineEvent:
    if event == "step_completed":
        title = f"Plan step done: {step}"
    elif event == "replanned":
        title = f"Replanned: {goal}, first step {step}"
    elif event == "completed":
        title = f"Plan finished: {goal}"
    elif event == "suspended":
        title = "Plan step set aside for an urgent need"
    else:
        title = "Plan step set aside"
    return TimelineEvent(PLAN, title, {"event": event, "goal": goal, "step": step})


def make_move(src: str, dst: str) -> TimelineEvent:
    return TimelineEvent(MOVE, f"Walked from {src} to {dst}", {"from": src, "to": dst})


def make_sleep(reason: str) -> TimelineEvent:
    title = "Collapsed from exhaustion" if reason == "collapsed" else "Fell asleep"
    return TimelineEvent(SLEEP, title, {"reason": reason})


def make_wake(slept: timedelta, reason: str) -> TimelineEvent:
    prefix = "Woken by a message after" if reason == "message" else "Woke after"
    return TimelineEvent(WAKE, f"{prefix} {format_duration(slept)}", {
        "reason": reason, "seconds": slept.total_seconds(),
    })


# What her body's conditions read like when they begin and when they end.
_BODY_TITLES = {
    ("deprived", True): "Going without {needs} began to cost her health",
    ("deprived", False): "Her body is no longer going without; her health can recover",
    ("weak", True): "Became weak: her health is failing",
    ("weak", False): "Recovered her strength",
}


def make_body(condition: str, started: bool, needs=(), health: float | None = None) -> TimelineEvent:
    """A consequence of unmet needs beginning (``started``) or ending."""
    words = [str(name).replace("_", " ") for name in needs] or ["what she needs"]
    listed = words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]
    template = _BODY_TITLES.get((condition, started), "Her body changed")
    detail = {"condition": condition, "started": started, "needs": list(needs)}
    if health is not None:
        detail["health"] = round(float(health), 1)
    return TimelineEvent(BODY, template.format(needs=listed), detail)


def _needs_words(needs) -> str:
    words = [str(name).replace("_", " ") for name in needs or ()]
    if not words:
        return ""
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def make_surprise(action: str, expected, improved, missed, performed: bool, held: bool,
                  chance: float, surprise: float) -> TimelineEvent:
    """An outcome of her own action that differed from what she expected."""
    what = shorten(str(action or "").lower().rstrip("."), ACTION_TITLE_LIMIT - 30)
    if not performed:
        title = f"Surprised: {what} did not happen"
    elif not held and missed:
        title = f"Surprised: {what} did nothing for {_needs_words(missed)}"
    elif not held:
        title = f"Surprised: {what} did not work as expected"
    else:
        title = f"Surprised by how {what} turned out"
    return TimelineEvent(SURPRISE, title, {
        "action": str(action or ""),
        "expected": list(expected or ()),
        "improved": list(improved or ()),
        "missed": list(missed or ()),
        "performed": bool(performed),
        "held": bool(held),
        "chance": round(float(chance), 3),
        "surprise": round(float(surprise), 3),
    })


def make_contact(contact: Contact, location: str) -> TimelineEvent:
    """A contact with a friend: its facts and the fixed sentence about it. The
    words stay in the friend tables; ``message_ids`` name them."""
    sentence = outcome_sentence(contact)
    first = sentence.split(". ")[0].rstrip(".") + "."
    title = "Jenbina " + first[2:] if first.startswith("I ") else first
    detail = asdict(contact)
    detail["message_ids"] = list(contact.message_ids)
    detail["location"] = location
    detail["sentence"] = sentence
    return TimelineEvent(CONTACT, title, detail)


def make_gap(gone: timedelta) -> TimelineEvent:
    return TimelineEvent(GAP, f"Was away for {format_duration(gone)}", {"seconds": gone.total_seconds()})


# --------------------------------------------------------------------------
# The log
# --------------------------------------------------------------------------

class EventLog:
    """Persists events through ``UserDatabase`` when it has a user, otherwise
    keeps them in memory (tests, sessions without a user)."""

    def __init__(self, user_db=None, user_id=None):
        self.user_db = user_db
        self.user_id = user_id
        self._memory: list[TimelineEvent] = []

    @property
    def persistent(self) -> bool:
        return self.user_db is not None and self.user_id is not None

    def record(self, event: TimelineEvent) -> TimelineEvent:
        """Store ``event`` and return it. Never raises: a storage failure is
        printed and the event is dropped so an iteration keeps going."""
        if event is None:
            return None
        if not self.persistent:
            self._memory.append(event)
            return event
        try:
            event.id = self.user_db.store_event(
                self.user_id, event.kind, event.title, event.detail, event.created_at
            )
        except Exception as exc:  # noqa: BLE001 - storage must never break the runner
            print(f"EventLog: could not store {event.kind} event: {exc}")
        return event

    def recent(self, limit: int = 200) -> list[TimelineEvent]:
        """The most recent ``limit`` events, oldest first."""
        if not self.persistent:
            return list(self._memory[-limit:]) if limit else []
        try:
            rows = self.user_db.get_events(self.user_id, limit=limit)
        except Exception as exc:  # noqa: BLE001
            print(f"EventLog: could not read events: {exc}")
            return []
        return [
            TimelineEvent(row["kind"], row["title"], row.get("detail") or {}, row["created_at"], row.get("id"))
            for row in rows
        ]


class LifeEventLog(EventLog):
    """Her shared life stream, persisted without a per-account owner.

    With the ``owner`` id of a host's tenure it writes only while that tenure
    still holds her: afterwards nothing is written.
    """

    def __init__(self, store, owner: Optional[str] = None):
        super().__init__()
        self.store = store
        self.owner = owner

    @property
    def persistent(self) -> bool:
        return True

    def record(self, event: TimelineEvent) -> TimelineEvent:
        if event is None:
            return None
        try:
            event.id = self.store.store_event(event.kind, event.title, event.detail, event.created_at,
                                              owner=self.owner)
        except Exception as exc:  # noqa: BLE001 - logging must never break her life
            print(f"LifeEventLog: could not store {event.kind} event: {exc}")
        return event

    def recent(self, limit: int = 200) -> list[TimelineEvent]:
        try:
            rows = self.store.get_events(limit=limit)
            return [
                TimelineEvent(row["kind"], row["title"], row.get("detail") or {}, row["created_at"], row.get("id"))
                for row in rows
            ]
        except Exception as exc:  # noqa: BLE001
            print(f"LifeEventLog: could not read events: {exc}")
            return []
