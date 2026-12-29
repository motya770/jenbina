"""Jenbina's memory of her own life, read from the life events she already has.

Every beat writes her life to the timeline (``core/timeline/``): what she did
and what came of it, where she went, what she held back from, her moods, her
goals and plans, her sleep and her body. This module reads those events back
as *episodes* she can remember, without keeping a second copy of them:

* ``episode_from_event`` turns one life event into a one-sentence first-person
  episode with its place, an importance score derived from what was recorded
  and the keywords used to find it again;
* ``Autobiography.recall`` ranks the episodes of a bounded window of recent
  events by recency, importance and relevance to a query;
* each night (``consolidation_prompt`` / ``parse_consolidation``) one LLM call
  turns the day's episodes into a short summary, kept as that day's entry in
  a ``DayBook`` (the being's store, or ``MemoryDayBook`` in a replay).

Privacy: one Jenbina is shared by every account and her timeline is visible
to all of them, so this memory holds only her own life. It reads nothing but
life events: never ``person.conversations``, the chat tables, ChromaDB or a
person model. Quoted speech is dropped from every episode, so what a player
said in her Minecraft world never becomes a memory; that she talked, and with
whom, does. A query (a chat message, the moment of a beat) is only read, never
written.

Pure Python: no Streamlit, and no LLM except the one consolidation call that
the caller makes.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Iterable, Optional, Sequence

from core.timeline.events import (
    ACTION, BODY, CONTACT, GAP, GOAL, MOOD, MOVE, PLAN, SLEEP, SURPRISE, THOUGHT, WAKE, TimelineEvent, shorten,
)


# --------------------------------------------------------------------------
# Constants
# --------------------------------------------------------------------------

# Her day runs from 04:00 to 04:00: falling asleep at 01:00 still closes the
# day before.
DAY_STARTS_AT_HOUR = 4

# Recall reads at most this many of the newest life events (a few days).
RECALL_WINDOW_EVENTS = 1500

# score = RECENCY_WEIGHT * 0.5 ** (age / RECALL_HALF_LIFE)
#       + IMPORTANCE_WEIGHT * importance            (0..1)
#       + RELEVANCE_WEIGHT * relevance               (0..1, idf-weighted overlap)
RECALL_HALF_LIFE = timedelta(hours=24)
RECENCY_WEIGHT = 1.0
IMPORTANCE_WEIGHT = 1.0
RELEVANCE_WEIGHT = 2.0

# What a beat and a chat are given.
BEAT_RECALL_K = 5
CHAT_RECALL_K = 3
SKIP_RECENT_ACTIONS = 6          # the beat's prompt already lists her last six actions
BEAT_DAYS = 2
CHAT_DAYS = 2
MEMORY_SECTION_CHARS = 1200
CHAT_SECTION_CHARS = 900
NOTHING_REMEMBERED = "Nothing from before comes to mind yet."

# A night's sleep summarises the day only when there is enough to look back on.
MIN_EPISODES_TO_CONSOLIDATE = 10
# The most episodes the consolidation prompt shows (the most important ones).
CONSOLIDATION_EPISODES = 60
# The most life events one look back reads (the oldest not yet summarised).
# After nights that could not be summarised the backlog can exceed it: the
# summary then covers these, and the rest is carried into the next one.
PENDING_EVENTS_LIMIT = 5000
SUMMARY_LIMIT = 800
LEARNED_LIMIT = 3
LEARNED_ITEM_LIMIT = 200
MOOD_LIMIT = 40

# The thought mode of the timeline entry written when she looks back on a day.
DAY_REVIEW_MODE = "day_review"
DAY_REVIEW_TITLE = "Jenbina looked back on her day."

HOME = "Jenbina's House"
EPISODE_TEXT_LIMIT = 200

_STOPWORDS = frozenset("""
a about above after again against all am an and any are as at be because been before being
below between both but by can could did do does doing down during each few for from further
had has have having he her here hers herself him himself his how i i'm if in into is it its
itself just me more most my myself no nor not now of off on once only or other our ours out
over own same she should so some such than that the their theirs them then there these they
this those through to too under until up very was we were what when where which while who
whom why will with would you your yours yourself jenbina jenbina's decided felt feel
""".split())
_WORD = re.compile(r"[a-z][a-z']+")
# Anything quoted: speech, whoever said it, never becomes a memory.
_QUOTED = re.compile(r"[\"\u201c\u201d][^\"\u201c\u201d]*[\"\u201c\u201d]?")
_TALKED = re.compile(r"^(I talked with [^.]{1,60}\.)")


# --------------------------------------------------------------------------
# Data
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Episode:
    """One remembered moment of her life."""

    at: datetime
    kind: str
    text: str
    place: str
    importance: float
    keywords: frozenset
    event_id: Optional[int] = None


@dataclass
class DaySummary:
    """What she made of one day, written when she fell asleep."""

    day: str                       # ISO date of her day (see ``life_day``)
    summary: str
    learned: list = field(default_factory=list)
    mood: str = ""
    episodes: int = 0
    through_at: Optional[datetime] = None   # the newest episode it covers
    created_at: Optional[datetime] = None


@dataclass(frozen=True)
class PendingDay:
    """A day ready to be looked back on: its key and its episodes."""

    day: str
    episodes: tuple
    until: datetime


class MemoryDayBook:
    """Day summaries kept in memory (tests and the evaluation replay)."""

    def __init__(self):
        self._days: dict[str, DaySummary] = {}

    def save_day_summary(self, summary: DaySummary, owner: Optional[str] = None) -> bool:
        if summary.day in self._days:
            return False
        self._days[summary.day] = summary
        return True

    def get_day_summaries(self, limit: int = 7) -> list[DaySummary]:
        days = sorted(self._days.values(), key=lambda s: s.day)
        return days[-limit:] if limit else []

    def has_day_summary(self, day: str) -> bool:
        return day in self._days


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------

def life_day(when: datetime) -> str:
    """The day ``when`` belongs to, as an ISO date; days start at 04:00."""
    return (when - timedelta(hours=DAY_STARTS_AT_HOUR)).date().isoformat()


def day_start(day: str) -> datetime:
    """When the day ``day`` (ISO date) began."""
    return datetime.combine(date.fromisoformat(day), datetime.min.time()) + timedelta(hours=DAY_STARTS_AT_HOUR)


def ago(delta: timedelta) -> str:
    """How long ago, in words."""
    minutes = max(0, int(delta.total_seconds() // 60))
    if minutes < 10:
        return "just now"
    if minutes < 60:
        return f"{minutes} minutes ago"
    hours = minutes // 60
    if hours < 24:
        return "about an hour ago" if hours == 1 else f"about {hours} hours ago"
    days = hours // 24
    return "about a day ago" if days == 1 else f"{days} days ago"


def tokens(text: str) -> list[str]:
    """Lower-case content words, with a plural ``s`` dropped."""
    words = []
    for word in _WORD.findall((text or "").lower().replace("\u2019", "'")):
        word = word.strip("'")
        if word.endswith("'s"):
            word = word[:-2]
        if len(word) > 4 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        if len(word) >= 3 and word not in _STOPWORDS:
            words.append(word)
    return words


def unquoted(text: str) -> str:
    """``text`` without anything in quotation marks, on one line."""
    return " ".join(_QUOTED.sub("", str(text or "")).split())


def _sentence(text: str) -> str:
    text = shorten(" ".join(str(text or "").split()), EPISODE_TEXT_LIMIT)
    if text and text[-1] not in ".!?…":
        text += "."
    return text


def _lower_first(text: str) -> str:
    text = str(text or "").strip()
    return text[:1].lower() + text[1:] if text else text


def _number(value, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def _need_words(names) -> str:
    words = [str(name).replace("_", " ") for name in names or () if str(name).strip()]
    if not words:
        return ""
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def _outcome_text(outcome: str) -> str:
    """What came of an action, without anything anyone said.

    A talk in her Minecraft world keeps only who it was with; any other
    outcome loses its quoted parts.
    """
    outcome = str(outcome or "").strip()
    talked = _TALKED.match(outcome)
    if talked:
        return talked.group(1)
    return unquoted(outcome)


# --------------------------------------------------------------------------
# Episodes from life events
# --------------------------------------------------------------------------

def episode_from_event(event: TimelineEvent, place: str = "",
                       first_visit: bool = False) -> Optional[Episode]:
    """The episode a life event is remembered as, ``None`` for none.

    ``place`` is where she was (the event's own place wins when it has one);
    ``first_visit`` marks a move to a place she had never been to before.
    """
    detail = event.detail if isinstance(event.detail, dict) else {}
    kind = event.kind
    importance = 0.1
    text = ""
    if kind == ACTION:
        action = unquoted(detail.get("action") or "")
        # Where she was: after a move this beat, the move's place wins over
        # the place the decision was taken in.
        place = str(place or detail.get("location") or "")
        change = _number(detail.get("satisfaction_after")) - _number(detail.get("satisfaction_before"))
        outcome = _outcome_text(detail.get("outcome", ""))
        if detail.get("held_back"):
            text = f"I wanted to {_lower_first(action).rstrip('.')} but held back"
            importance = 0.6
        else:
            text = f"I decided to {_lower_first(action).rstrip('.')}"
            importance = 0.2 + min(0.5, abs(change) / 20.0)
            if abs(change) >= 1.0:
                text += f", and felt {'better' if change > 0 else 'worse'} ({change:+.0f})"
            if outcome:
                text += f". {outcome}"
            if outcome.startswith("I talked with"):
                importance += 0.3
    elif kind == CONTACT:
        # A fixed sentence about who it was and whether they answered.
        text = unquoted(detail.get("sentence") or "")
        place = str(detail.get("location") or place or "")
        importance = 0.6 if detail.get("answered") else 0.3
    elif kind == MOVE:
        place = str(detail.get("to") or place or "")
        text = f"I went from {detail.get('from') or 'somewhere'} to {place}"
        if first_visit:
            text += ", the first time I had been there"
        importance = 0.6 if first_visit else 0.15
    elif kind == THOUGHT:
        if detail.get("mode") == DAY_REVIEW_MODE:
            return None              # a day summary is remembered as a day, not an episode
        thought = unquoted(detail.get("text") or event.title)
        if not thought:
            return None
        text = f"I thought: {thought}"
        importance = 0.1
    elif kind == MOOD:
        changes = detail.get("changes") if isinstance(detail.get("changes"), dict) else {}
        total = 0.0
        for pair in changes.values():
            if isinstance(pair, (list, tuple)) and len(pair) == 2:
                total += abs(_number(pair[1]) - _number(pair[0]))
        text = "My " + _lower_first(event.title)
        importance = 0.1 + min(0.3, total / 50.0)
    elif kind == GOAL:
        what = detail.get("event")
        description = unquoted(detail.get("description") or "")
        if what == "created":
            text, importance = f"I set myself a goal: {description}", 0.35
        elif what == "completed":
            text, importance = f"I reached my goal: {description}", 0.8
        elif what == "abandoned":
            text, importance = f"I gave up my goal: {description}", 0.6
        else:
            text = f"I moved closer to my goal: {description} ({_number(detail.get('progress')):.0%})"
            importance = 0.15
    elif kind == PLAN:
        what = detail.get("event")
        goal = unquoted(detail.get("goal") or "")
        step = unquoted(detail.get("step") or "")
        if what == "completed":
            text, importance = f"I finished my plan for: {goal}", 0.6
        elif what == "step_completed":
            text, importance = f"I finished a step of my plan: {step}", 0.25
        elif what == "replanned":
            text, importance = f"I changed my plan for: {goal}", 0.3
        elif what == "suspended":
            text, importance = "I set my plan aside for something more urgent", 0.15
        else:
            text, importance = "I set my plan aside", 0.15
    elif kind == SLEEP:
        collapsed = detail.get("reason") == "collapsed"
        text = "I collapsed from exhaustion" if collapsed else "I fell asleep"
        importance = 0.7 if collapsed else 0.1
    elif kind == WAKE:
        text = f"I woke after {event.title.rsplit(' after ', 1)[-1]}" if " after " in event.title else "I woke"
        importance = 0.05
    elif kind == GAP:
        text = f"I {_lower_first(event.title)}; that time passed without me"
        importance = 0.3
    elif kind == BODY:
        text = f"My body: {_lower_first(event.title)}"
        importance = 0.7 if detail.get("started") else 0.5
    elif kind == SURPRISE:
        # Her own action against what she expected of it; the bigger the
        # surprise, the more it stays with her.
        action = _lower_first(unquoted(detail.get("action") or "")).rstrip(".")
        expected = _need_words(detail.get("expected"))
        improved = _need_words(detail.get("improved"))
        if not detail.get("performed"):
            got = "it did not happen"
        else:
            got = f"it helped {improved}" if improved else "nothing improved"
        sure = ""
        if detail.get("chance") is not None:
            sure = f" (I was {_number(detail.get('chance')):.0%} sure)"
        text = f"I was surprised: I expected {action} to help {expected or 'me'}{sure}, but {got}"
        importance = 0.3 + 0.6 * _clamp(_number(detail.get("surprise")))
    else:
        return None
    text = _sentence(text)
    if not text:
        return None
    return Episode(
        at=event.created_at, kind=kind, text=text, place=place, importance=round(_clamp(importance), 3),
        keywords=frozenset(tokens(text + " " + place)), event_id=event.id,
    )


def episodes_from_events(events: Iterable[TimelineEvent], first_arrivals: Optional[dict] = None,
                         start_place: str = "", cache: Optional[dict] = None) -> list[Episode]:
    """Episodes of ``events`` (oldest first), with where she was at each.

    ``first_arrivals`` maps a place to when she first arrived there; it is
    extended by the moves seen here. A move is a first visit when it is that
    first arrival (her home never is). ``cache`` (optional) keeps the
    episodes made here, keyed by event, and is cut back to these events.
    """
    first = first_arrivals if first_arrivals is not None else {}
    place = start_place
    episodes = []
    kept = {}
    for event in events:
        detail = event.detail if isinstance(event.detail, dict) else {}
        first_visit = False
        if event.kind == MOVE and detail.get("to"):
            target = str(detail["to"])
            known = first.setdefault(target, event.created_at)
            first_visit = target != HOME and known == event.created_at
        key = (("id", event.id) if event.id is not None else ("obj", id(event)), place, first_visit)
        if cache is not None and key in cache:
            episode = cache[key]
        else:
            episode = episode_from_event(event, place, first_visit)
        kept[key] = episode
        if episode is not None:
            episodes.append(episode)
            place = episode.place or place
    if cache is not None:
        cache.clear()
        cache.update(kept)
    return episodes


# --------------------------------------------------------------------------
# The memory
# --------------------------------------------------------------------------

class Autobiography:
    """Her memory of her own life over a life-event log and a day book.

    ``events`` is an ``EventLog`` (``LifeEventLog`` for the live being): its
    ``recent`` is read for recall, and a day's look back reads the life events
    since the last summary by time (its store's ``get_events_between``). ``days`` keeps the day summaries (``BeingStore``
    or ``MemoryDayBook``). ``clock`` gives "now" for a chat's recall.
    """

    def __init__(self, events, days, clock=datetime.now, window: int = RECALL_WINDOW_EVENTS):
        self.events = events
        self.days = days
        self.clock = clock
        self.window = window
        self._first_arrivals: Optional[dict] = None
        self._cache: dict = {}

    # -- reading -----------------------------------------------------------

    def _arrivals(self) -> dict:
        if self._first_arrivals is None:
            store = getattr(self.events, "store", None)
            loader = getattr(store, "first_arrivals", None)
            if callable(loader):
                self._first_arrivals = dict(loader())
            else:
                self._first_arrivals = {}
                for event in self.events.recent(10 ** 9):
                    to = (event.detail or {}).get("to") if event.kind == MOVE else None
                    if to:
                        self._first_arrivals.setdefault(str(to), event.created_at)
        return self._first_arrivals

    def episodes(self, limit: Optional[int] = None) -> list[Episode]:
        """Episodes of the newest ``limit`` life events (the window), oldest first."""
        events = self.events.recent(limit or self.window)
        return episodes_from_events(events, self._arrivals(), cache=self._cache)

    def recall(self, query_text: str, now: datetime, k: int = BEAT_RECALL_K,
               skip_recent_actions: int = 0) -> list[tuple[Episode, float]]:
        """The ``k`` best episodes for ``query_text`` at ``now``, best first.

        score = RECENCY_WEIGHT * 0.5 ** (age / RECALL_HALF_LIFE)
              + IMPORTANCE_WEIGHT * importance
              + RELEVANCE_WEIGHT * relevance

        relevance is the share of the query's idf weight that the episode's
        keywords cover (idf over the window, so words common in her days
        count for little). The newest ``skip_recent_actions`` actions are left
        out (a beat's prompt already lists them), as are episodes after
        ``now``. Ties go to the newer episode. Deterministic.
        """
        return rank(self.episodes(), query_text, now, k, skip_recent_actions)

    def recent_days(self, n: int = BEAT_DAYS) -> list[DaySummary]:
        """The latest ``n`` day summaries, oldest first."""
        if n <= 0:
            return []
        return list(self.days.get_day_summaries(limit=n))

    # -- prompt sections ---------------------------------------------------

    def section(self, query_text: str, now: datetime, k: int, days: int, limit: int,
                skip_recent_actions: int = 0) -> tuple[str, int]:
        """The remembered moments and recent days as prompt text, capped at
        ``limit`` characters, and how many episodes it holds."""
        recalled = self.recall(query_text, now, k, skip_recent_actions)
        return format_memories(recalled, self.recent_days(days), now, limit), len(recalled)

    def beat_section(self, query_text: str, now: datetime) -> tuple[str, int]:
        return self.section(query_text, now, BEAT_RECALL_K, BEAT_DAYS, MEMORY_SECTION_CHARS,
                            SKIP_RECENT_ACTIONS)

    def chat_section(self, message: str) -> str:
        """For a chat reply: her last days and the moments the message calls
        up. The message is only the query; nothing of it is kept."""
        text, _ = self.section(message, self.clock(), CHAT_RECALL_K, CHAT_DAYS, CHAT_SECTION_CHARS)
        return text

    # -- the day -----------------------------------------------------------

    def last_through(self) -> Optional[datetime]:
        latest = self.days.get_day_summaries(limit=1)
        return latest[-1].through_at if latest else None

    def pending_day(self, day: str, until: datetime) -> Optional[PendingDay]:
        """The day ``day`` with its new episodes up to ``until``, or ``None``
        when it was already summarised or there is too little to look back on.

        New means after the newest episode the last summary covered, so a
        day that could not be summarised is carried into the next one.
        """
        if self.days.has_day_summary(day):
            return None
        since = self.last_through()
        events = self._events_between(since, until, PENDING_EVENTS_LIMIT)
        # Each event becomes an episode by itself (a fresh place context,
        # and not the recall cache, which keeps the window's episodes).
        episodes = tuple(e for e in episodes_from_events(events, self._arrivals())
                         if e.at <= until and (since is None or e.at > since))
        if len(episodes) < MIN_EPISODES_TO_CONSOLIDATE:
            return None
        return PendingDay(day, episodes, until)

    def _events_between(self, since: Optional[datetime], until: datetime,
                        limit: int) -> list[TimelineEvent]:
        """Life events after ``since`` up to ``until``, oldest first, read by
        time rather than from the recall window (which holds only the newest
        events, so a long backlog of unsummarised days would fall out of it).

        At most ``limit`` of the oldest are returned. When the limit cuts the
        backlog, events sharing the last one's time are left for the next
        read too, so the summary's ``through_at`` never passes an unread one.
        """
        store = getattr(self.events, "store", None)
        loader = getattr(store, "get_events_between", None)
        if callable(loader):
            events = [
                TimelineEvent(row["kind"], row["title"], row.get("detail") or {},
                              row["created_at"], row.get("id"))
                for row in loader(since, until, limit=limit + 1)
            ]
        else:                     # an in-memory log (tests, the evaluation replay)
            events = [e for e in self.events.recent(10 ** 9)
                      if e.created_at <= until and (since is None or e.created_at > since)]
        if len(events) > limit:
            events = events[:limit]
            last = events[-1].created_at
            trimmed = [e for e in events if e.created_at != last]
            events = trimmed or events
        return events

    def keep(self, summary: DaySummary, owner: Optional[str] = None) -> bool:
        """Store a day summary once; False when the day already has one or
        the store refused (lease lost)."""
        return bool(self.days.save_day_summary(summary, owner=owner))


def rank(episodes: Sequence[Episode], query_text: str, now: datetime, k: int,
         skip_recent_actions: int = 0) -> list[tuple[Episode, float]]:
    """``Autobiography.recall`` over a given list of episodes (oldest first)."""
    if k <= 0:
        return []
    candidates = [e for e in episodes if e.at <= now]
    if skip_recent_actions > 0:
        # A talk is an action of hers too, recorded as a contact.
        recent = [i for i, e in enumerate(candidates) if e.kind in (ACTION, CONTACT)][-skip_recent_actions:]
        skipped = set(recent)
        candidates = [e for i, e in enumerate(candidates) if i not in skipped]
    if not candidates:
        return []
    df: Counter = Counter()
    for episode in candidates:
        df.update(episode.keywords)
    total = len(candidates)
    query = set(tokens(query_text))
    weights = {word: math.log((total + 1) / (df.get(word, 0) + 1)) + 0.05 for word in query}
    query_weight = sum(weights.values())
    half_life = RECALL_HALF_LIFE.total_seconds()
    scored = []
    for index, episode in enumerate(candidates):
        age = max(0.0, (now - episode.at).total_seconds())
        recency = 0.5 ** (age / half_life)
        relevance = (sum(weights[w] for w in query & episode.keywords) / query_weight) if query_weight else 0.0
        score = RECENCY_WEIGHT * recency + IMPORTANCE_WEIGHT * episode.importance + RELEVANCE_WEIGHT * relevance
        scored.append((round(score, 6), episode.at, index, episode))
    scored.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
    return [(episode, score) for score, _, _, episode in scored[:k]]


def format_memories(recalled: Sequence[tuple[Episode, float]], days: Sequence[DaySummary],
                    now: datetime, limit: int) -> str:
    """Remembered moments (oldest first), then recent days, within ``limit`` characters.

    Says so in a few words when there is nothing to remember.
    """
    lines = []
    if recalled:
        lines.append("Moments I remember:")
        for episode, _ in sorted(recalled, key=lambda item: item[0].at):
            where = f", {episode.place}" if episode.place else ""
            lines.append(f"- ({ago(now - episode.at)}{where}) {episode.text}")
    if days:
        lines.append("My last days:")
        for summary in days:
            label = date.fromisoformat(summary.day).strftime("%A %d %B")
            mood = f" Mood: {summary.mood}." if summary.mood else ""
            lines.append(f"- {label}: {summary.summary}{mood}")
    if not lines:
        return NOTHING_REMEMBERED
    text = ""
    for line in lines:
        candidate = (text + "\n" if text else "") + line
        if len(candidate) > limit:
            room = limit - len(text) - 1
            if room > 40:
                text += "\n" + shorten(line, room)
            break
        text = candidate
    return text or NOTHING_REMEMBERED


# --------------------------------------------------------------------------
# Consolidation: one LLM call when she falls asleep
# --------------------------------------------------------------------------

CONSOLIDATION_PROMPT = """You are helping Jenbina look back on her day before she sleeps.
These are moments of her own life today, in order (time, then what happened, in her words):

{episodes}

Write, in the first person as Jenbina:
- summary: three or four sentences about how her day went
- learned: one to three short things she learned about her world or herself
- mood: one or two words for the mood of the day

Use only what the moments above say. Respond in JSON:
{{"summary": "...", "learned": ["..."], "mood": "..."}}"""


def consolidation_prompt(pending: PendingDay) -> str:
    """The prompt for one day: its most important episodes, in order.

    However long the backlog carried into it, the prompt holds at most
    ``CONSOLIDATION_EPISODES`` episodes; when they span more than one day
    each line also says which day.
    """
    chosen = sorted(pending.episodes, key=lambda e: (e.importance, e.at), reverse=True)[:CONSOLIDATION_EPISODES]
    chosen.sort(key=lambda e: e.at)
    several_days = len({life_day(e.at) for e in chosen}) > 1
    stamp = "%a %H:%M" if several_days else "%H:%M"
    lines = []
    for episode in chosen:
        where = f" ({episode.place})" if episode.place else ""
        lines.append(f"- {episode.at.strftime(stamp)} {episode.text}{where}")
    return CONSOLIDATION_PROMPT.format(episodes="\n".join(lines))


def parse_consolidation(raw: str, llm, pending: PendingDay, now: datetime) -> Optional[DaySummary]:
    """The day summary in an LLM reply (repaired with ``fix_llm_json``), or
    ``None`` when it has no usable summary."""
    from core.fix_llm_json import fix_llm_json

    parsed = fix_llm_json(broken_json=raw, llm_json_mode=llm)
    if isinstance(parsed, str):
        try:
            parsed = json.loads(parsed)
        except ValueError:
            return None
    if not isinstance(parsed, dict):
        return None
    summary = " ".join(str(parsed.get("summary") or "").split())
    if not summary:
        return None
    learned = parsed.get("learned")
    if isinstance(learned, str):
        learned = [learned]
    if not isinstance(learned, list):
        learned = []
    learned = [shorten(" ".join(str(item).split()), LEARNED_ITEM_LIMIT)
               for item in learned if str(item).strip()][:LEARNED_LIMIT]
    mood = shorten(" ".join(str(parsed.get("mood") or "").split()), MOOD_LIMIT)
    return DaySummary(
        day=pending.day, summary=shorten(summary, SUMMARY_LIMIT), learned=learned, mood=mood,
        episodes=len(pending.episodes), through_at=max(e.at for e in pending.episodes), created_at=now,
    )


def look_back(pending: PendingDay, llm, now: datetime) -> Optional[DaySummary]:
    """The one LLM call of a night: the day's summary, or ``None``.

    Raises whatever the LLM raises; the caller logs it and goes on.
    """
    response = llm.invoke(consolidation_prompt(pending))
    raw = response.content if hasattr(response, "content") else str(response)
    return parse_consolidation(raw, llm, pending, now)


def make_day_review(summary: DaySummary) -> TimelineEvent:
    """The timeline entry for a day she looked back on (an existing kind)."""
    text = f"{DAY_REVIEW_TITLE} {summary.summary}"
    return TimelineEvent(THOUGHT, text, {
        "mode": DAY_REVIEW_MODE, "text": text, "day": summary.day,
        "learned": list(summary.learned), "mood": summary.mood,
    })
