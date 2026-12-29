"""Moving what she knew of the inhabitants into the friend tables, once.

Before the friend tables, their scores sat among her person models, their last
lines in her world's memory, and their words in whatever she had just been
thinking about. At the first start after the change, before anything is loaded
or answered, the scores, lines and dates are copied into the tables and every
short-lived place that may quote speech is cleared, in one transaction with
the mark that says it is done.

Her saved row is read and written here directly, so a move that does not
finish leaves it exactly as it was.
"""

from __future__ import annotations

import copy
import json
import math
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Collection

from core.friends.names import plain_name
from core.friends.store import (
    INHABITANT_PREFIX, START_CLOSENESS, START_TRUST, FriendStore, inhabitant_id,
)
from core.heartbeat.store import BeingStore

MARK = "moved"


@dataclass(frozen=True)
class MovedFriend:
    friend_id: str
    name: str
    closeness: float
    trust: float
    met_at: datetime | None
    last_contact_at: datetime | None
    lines: tuple[tuple[str, str], ...]      # ("her" | "friend", text), oldest first
    talked_at: datetime | None = None       # the last talk: the date of every line


def _part(container: dict, key: str, kind: type) -> Any:
    """``container[key]``, replaced by an empty ``kind`` when it is something else."""
    value = container.get(key)
    if key in container and not isinstance(value, kind):
        value = container[key] = kind()
    return value


def _date(value) -> datetime | None:
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def _score(value, default: float) -> float:
    try:
        score = float(value)
    except (TypeError, ValueError, OverflowError):
        return float(default)
    return score if math.isfinite(score) else float(default)


def _lines(name: str, lines) -> tuple[tuple[str, str], ...]:
    """The old ``"me: …"`` and ``"Mira: …"`` lines as who said what."""
    said = []
    for line in lines if isinstance(lines, list) else []:
        if not isinstance(line, str):
            continue
        for prefix, by in (("me: ", "her"), (f"{name}: ", "friend")):
            if line.startswith(prefix):
                said.append((by, line[len(prefix):]))
                break
    return tuple(said)


def move_out(state: dict, situation: dict,
             account_keys: Collection[str]) -> tuple[dict, dict, list[MovedFriend]]:
    """``(state, situation, friends)``: copies of her saved state without the
    inhabitants and without what may quote them, and what moves to the friend
    tables. A person model whose key belongs to an account is left alone."""
    state, situation = copy.deepcopy(state), copy.deepcopy(situation)

    memory = _part(state, "working_memory", dict)
    if memory is not None:
        memory["notes"], memory["buffer"] = [], []
    monologue = _part(state, "inner_monologue", dict)
    if monologue is not None:
        monologue["current_thought"], monologue["thought_history"] = None, []

    models: dict[str, dict] = {}
    social = _part(state, "social_cognition", dict)
    if social is not None:
        known = _part(social, "models", dict) or {}
        for key in list(known):
            name = key[len(INHABITANT_PREFIX):] if key.startswith(INHABITANT_PREFIX) else None
            if name is None or plain_name(name) is None or key in account_keys:
                continue
            model = known.pop(key)
            models[name] = model if isinstance(model, dict) else {}

    situation["history"], situation["last_responses"], situation["reflection"] = [], {}, ""

    people: dict = {}
    world = _part(situation, "world", dict)
    own = _part(world, "minecraft", dict) if world is not None else None
    if own is not None:
        own["heard"] = []
        saved = own.pop("people", None)
        people = saved if isinstance(saved, dict) else {}

    friends = []
    for name in sorted({name for name in people if plain_name(name) is not None} | set(models)):
        known = people.get(name) if isinstance(people.get(name), dict) else {}
        relation = models.get(name, {}).get("relationship")
        relation = relation if isinstance(relation, dict) else {}
        lines = _lines(name, known.get("lines"))
        talked_at = _date(known.get("last"))
        friends.append(MovedFriend(
            friend_id=inhabitant_id(name), name=name,
            closeness=_score(relation.get("closeness"), START_CLOSENESS),
            trust=_score(relation.get("trust"), START_TRUST),
            met_at=_date(known.get("met")),
            # The old date was also set when nobody answered.
            last_contact_at=talked_at if any(by == "friend" for by, _ in lines) else None,
            lines=lines, talked_at=talked_at))
    return state, situation, friends


def _read(text) -> Any:
    try:
        return json.loads(text)
    except (TypeError, ValueError):
        return None


def move_once(being: BeingStore, owner: str, now: datetime) -> bool:
    """Move her saved state over, once. Returns ``False`` when it was done
    before, or when her saved state cannot be read: then nothing is changed and
    nothing is marked, and her start fails as it would have."""
    FriendStore(being)      # the tables must be there before the transaction
    with being.owned(owner) as conn:
        if conn.execute("SELECT 1 FROM friend_marks WHERE name = ?", (MARK,)).fetchone():
            return False
        row = conn.execute(
            "SELECT person_state_json, situation_json FROM being_state WHERE id = 1").fetchone()
        if row is not None:
            state = _read(row["person_state_json"])
            if not (isinstance(state, dict) and isinstance(state.get("maslow_needs"), dict)
                    and isinstance(state.get("emotion_system"), dict)):
                return False
            situation = _read(row["situation_json"])
            accounts = {r["person_key"] for r in conn.execute("SELECT person_key FROM being_people")}
            state, situation, friends = move_out(
                state, situation if isinstance(situation, dict) else {}, accounts)
            for friend in friends:
                _insert(conn, friend, now)
            conn.execute(
                """UPDATE being_state SET person_state_json = ?, situation_json = ?, updated_at = ?
                   WHERE id = 1""",
                (json.dumps(state), json.dumps(situation), now.isoformat()))
        conn.execute("INSERT INTO friend_marks (name, at) VALUES (?, ?)", (MARK, now.isoformat()))
    return True


def _insert(conn, friend: MovedFriend, now: datetime) -> None:
    conn.execute(
        """INSERT INTO friends (id, name, closeness, trust, highest, met_at, last_contact_at, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (friend.friend_id, friend.name, friend.closeness, friend.trust,
         max(friend.closeness, START_CLOSENESS),
         friend.met_at.isoformat() if friend.met_at else None,
         friend.last_contact_at.isoformat() if friend.last_contact_at else None,
         (friend.met_at or now).isoformat()))
    at = (friend.talked_at or now).isoformat()
    conn.executemany(
        """INSERT INTO friend_messages (friend_id, "by", form, text, at) VALUES (?, ?, 'said', ?, ?)""",
        [(friend.friend_id, by, text, at) for by, text in friend.lines])
