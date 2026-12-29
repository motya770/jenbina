"""The friend tables: the one place where what a friend says is kept.

They live in ``users.db`` beside her state, so one file is still the whole
backup. Only the process that owns her writes to them: every write is one
transaction that first checks ``being_lease`` inside it
(``BeingStore.owned``). A friend has its own id (``minecraft:Mira``); it is
never a person key, so it cannot collide with an account.

Nothing here prints or logs, and no transaction is held over an LLM or a
bridge call.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Sequence

from core.friends.contact import Contact
from core.friends.names import plain_name
from core.heartbeat.store import BeingStore
from core.timeline import make_contact

INHABITANT_PREFIX = "minecraft:"
# What a new friend starts with.
START_CLOSENESS = 35.0
START_TRUST = 50.0
# The last lines of an exchange a view holds.
LAST_MESSAGES = 10
# Overheard lines waiting for her voice, for each friend, and their length.
OVERHEARD_LIMIT = 20
OVERHEARD_LENGTH = 256

_MESSAGE_COLUMNS = 'id, friend_id, "by", form, text, at, exchange'


@dataclass(frozen=True)
class Message:
    id: int
    friend_id: str
    by: str                          # "her" | "friend"
    form: str                        # "said" | "overheard" | "letter"
    text: str
    at: datetime
    exchange: int | None = None


@dataclass(frozen=True)
class FriendView:
    friend_id: str
    name: str
    closeness: float
    trust: float
    highest: float
    met_at: datetime | None
    last_contact_at: datetime | None
    last: tuple[Message, ...]           # the last ten, without what was overheard
    overheard: tuple[Message, ...]      # not yet shown to her voice


def _storable(text: str) -> str:
    """``text`` as SQLite can hold it: half of a pair, which JSON can carry,
    becomes ``?``."""
    return text.encode("utf-8", "replace").decode("utf-8")


def inhabitant_id(name: str) -> str:
    """The friend id of someone in her Minecraft world."""
    if plain_name(name) is None:
        raise ValueError("Only someone with a plain name can be a friend.")
    return f"{INHABITANT_PREFIX}{name}"


def _date(value) -> datetime | None:
    try:
        return datetime.fromisoformat(value) if value else None
    except (TypeError, ValueError):
        return None


def _message(row: sqlite3.Row) -> Message:
    return Message(row["id"], row["friend_id"], row["by"], row["form"], row["text"],
                   _date(row["at"]) or datetime.min, row["exchange"])


class FriendStore:
    """Reading the friend tables; writing is done through ``as_owner``."""

    def __init__(self, being: BeingStore):
        self.being = being
        with being._connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS friends (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    closeness REAL NOT NULL,
                    trust REAL NOT NULL,
                    highest REAL NOT NULL,
                    met_at TEXT,
                    last_contact_at TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS friend_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    friend_id TEXT NOT NULL,
                    "by" TEXT NOT NULL,
                    form TEXT NOT NULL,
                    text TEXT NOT NULL,
                    at TEXT NOT NULL,
                    exchange INTEGER,
                    shown INTEGER NOT NULL DEFAULT 0
                );
                CREATE INDEX IF NOT EXISTS idx_friend_messages_friend
                    ON friend_messages(friend_id, id);

                CREATE TABLE IF NOT EXISTS friend_marks (
                    name TEXT PRIMARY KEY,
                    at TEXT NOT NULL
                );
            """)

    def as_owner(self, owner: str) -> "OwnedFriends":
        return OwnedFriends(self.being, owner)

    # -- reading -----------------------------------------------------------

    def view(self, friend_id: str) -> FriendView | None:
        with self.being._connection() as conn:
            row = conn.execute("SELECT * FROM friends WHERE id = ?", (friend_id,)).fetchone()
            return None if row is None else self._view(conn, row)

    def friends(self) -> list[FriendView]:
        """Everyone, in the order she came to know of them."""
        with self.being._connection() as conn:
            rows = conn.execute("SELECT * FROM friends ORDER BY created_at, id").fetchall()
            return [self._view(conn, row) for row in rows]

    def messages(self, friend_id: str, before: int | None = None, limit: int = 30) -> list[Message]:
        """The newest ``limit`` messages older than message ``before``, oldest first."""
        sql = f"SELECT {_MESSAGE_COLUMNS} FROM friend_messages WHERE friend_id = ?"
        params: list = [friend_id]
        if before is not None:
            sql += " AND id < ?"
            params.append(before)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(max(0, int(limit)))
        with self.being._connection() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [_message(row) for row in reversed(rows)]

    def messages_by_id(self, ids: Sequence[int]) -> list[Message]:
        wanted = [i for i in ids if isinstance(i, int)]
        if not wanted:
            return []
        marks = ",".join("?" * len(wanted))
        with self.being._connection() as conn:
            rows = conn.execute(
                f"SELECT {_MESSAGE_COLUMNS} FROM friend_messages WHERE id IN ({marks}) ORDER BY id",
                wanted).fetchall()
        return [_message(row) for row in rows]

    @staticmethod
    def _view(conn: sqlite3.Connection, row: sqlite3.Row) -> FriendView:
        last = conn.execute(
            f"""SELECT {_MESSAGE_COLUMNS} FROM friend_messages
                WHERE friend_id = ? AND form != 'overheard' ORDER BY id DESC LIMIT ?""",
            (row["id"], LAST_MESSAGES)).fetchall()
        overheard = conn.execute(
            f"""SELECT {_MESSAGE_COLUMNS} FROM friend_messages
                WHERE friend_id = ? AND form = 'overheard' AND shown = 0 ORDER BY id""",
            (row["id"],)).fetchall()
        return FriendView(
            friend_id=row["id"], name=row["name"], closeness=row["closeness"], trust=row["trust"],
            highest=row["highest"], met_at=_date(row["met_at"]),
            last_contact_at=_date(row["last_contact_at"]),
            last=tuple(_message(m) for m in reversed(last)),
            overheard=tuple(_message(m) for m in overheard),
        )

    @staticmethod
    def _insert_message(conn: sqlite3.Connection, friend_id: str, by: str, form: str, text: str,
                        at: datetime) -> int:
        cursor = conn.execute(
            'INSERT INTO friend_messages (friend_id, "by", form, text, at) VALUES (?, ?, ?, ?, ?)',
            (friend_id, by, form, _storable(text), at.isoformat()))
        return cursor.lastrowid


class OwnedFriends(FriendStore):
    """The friend tables as the process that owns her writes them. Every write
    raises ``NotOwner``, and writes nothing, once somebody else has her."""

    def __init__(self, being: BeingStore, owner: str):
        self.being = being              # its tables were made by the store it came from
        self.owner = owner

    def overheard(self, lines: Sequence[tuple[str, str, bool]], now: datetime) -> None:
        """Keep what was said to or near her, as ``(speaker, text, whisper)``."""
        kept = [(name, text[:OVERHEARD_LENGTH]) for name, text, _whisper in lines
                if plain_name(name) is not None and isinstance(text, str) and text.strip()]
        if not kept:
            return
        with self.being.owned(self.owner) as conn:
            for name, text in kept:
                friend_id = inhabitant_id(name)
                self._ensure_friend(conn, friend_id, name, now)
                self._insert_message(conn, friend_id, "friend", "overheard", text, now)
            for friend_id in {inhabitant_id(name) for name, _ in kept}:
                conn.execute(
                    """DELETE FROM friend_messages
                       WHERE friend_id = ? AND form = 'overheard' AND shown = 0 AND id NOT IN (
                           SELECT id FROM friend_messages
                           WHERE friend_id = ? AND form = 'overheard' AND shown = 0
                           ORDER BY id DESC LIMIT ?)""",
                    (friend_id, friend_id, OVERHEARD_LIMIT))

    def record_talk(self, contact: Contact, lines: Sequence[tuple[str, str]], location: str,
                    now: datetime, heard: Sequence[int] = ()) -> Contact:
        """Save a talk and its timeline event, together or not at all.

        ``lines`` are ``("her" | "friend", text)``; ``heard`` are the ids of
        the overheard messages her voice was given. Returns ``contact`` with
        the ids of the stored lines.
        """
        if any(by not in ("her", "friend") for by, _ in lines):
            raise ValueError("A line is hers or the friend's.")
        with self.being.owned(self.owner) as conn:
            self._ensure_friend(conn, contact.friend_id, contact.name, now)
            ids = tuple(self._insert_message(conn, contact.friend_id, by, "said", text, now)
                        for by, text in lines)
            conn.executemany("UPDATE friend_messages SET shown = 1 WHERE id = ? AND friend_id = ?",
                             [(message_id, contact.friend_id) for message_id in heard])
            if contact.delivered:
                conn.execute("UPDATE friends SET met_at = COALESCE(met_at, ?) WHERE id = ?",
                             (now.isoformat(), contact.friend_id))
            if contact.answered:
                conn.execute("UPDATE friends SET last_contact_at = ? WHERE id = ?",
                             (now.isoformat(), contact.friend_id))
            stored = replace(contact, message_ids=ids)
            event = make_contact(stored, location)
            self.being.insert_event(conn, event.kind, event.title, event.detail, now)
        return stored

    @staticmethod
    def _ensure_friend(conn: sqlite3.Connection, friend_id: str, name: str, now: datetime) -> None:
        conn.execute(
            """INSERT INTO friends (id, name, closeness, trust, highest, created_at)
               VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT(id) DO NOTHING""",
            (friend_id, name, START_CLOSENESS, START_TRUST, START_CLOSENESS, now.isoformat()))
