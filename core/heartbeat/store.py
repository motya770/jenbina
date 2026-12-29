"""SQLite storage for the single being, separate from private account data."""

from __future__ import annotations

import json
import os
import socket
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Callable, Iterator
from uuid import uuid4

from core.auth.user_db import UserDatabase


# Person keys that start like this are never given to an account: they name
# the inhabitants of her Minecraft world (core/environment/minecraft/conversation.py).
RESERVED_KEY_PREFIX = "minecraft:"
# A new account's person key: this prefix and the account id.
ACCOUNT_KEY_PREFIX = "user:"


def account_key(user_id: int) -> str:
    """The person key a new account is given: its account id, never its name."""
    return f"{ACCOUNT_KEY_PREFIX}{int(user_id)}"


def address_name(user: dict | None) -> str:
    """How she addresses an account: its display name, else "User".

    Only for words in a prompt or on a page; nothing is stored under it.
    """
    name = user.get("display_name") if isinstance(user, dict) else None
    return (name.strip() if isinstance(name, str) else "") or "User"


@dataclass
class Lease:
    acquired: bool
    holder: str
    previous_renewed_at: datetime | None


def _pid_namespace() -> str:
    """Identify the local PID namespace where the platform exposes it."""
    try:
        return os.readlink("/proc/self/ns/pid")
    except OSError:
        return ""


class NotOwner(RuntimeError):
    """A write was asked for by a process that does not own her."""


def make_owner_id() -> str:
    """Identify this host process and this particular attempt to host her."""
    return f"{socket.gethostname()}|{_pid_namespace()}:{os.getpid()}:{uuid4().hex[:8]}"


def owner_is_dead(owner: str) -> bool:
    """Only a missing PID in this machine's namespace proves an owner is dead."""
    try:
        machine, pid_text, _ = owner.rsplit(":", 2)
        pid = int(pid_text)
    except ValueError:
        return False
    if machine != f"{socket.gethostname()}|{_pid_namespace()}" or pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return True
    except (OSError, OverflowError):
        # PermissionError means the process exists; other errors prove nothing.
        return False
    return False


class BeingStore:
    """Her state, life events, process lease, and stable account identities.

    The existing per-user state, events, and conversations remain untouched.
    All timestamps use the host machine's local clock, like UserDatabase.
    """

    def __init__(self, db_path: str | None = None):
        self.db_path = db_path if db_path is not None else UserDatabase().db_path
        directory = os.path.dirname(self.db_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with self._connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS being_state (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    person_state_json TEXT NOT NULL,
                    situation_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS being_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    kind TEXT NOT NULL,
                    title TEXT NOT NULL,
                    detail_json TEXT,
                    created_at TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_being_events_created_at
                    ON being_events(created_at);

                CREATE TABLE IF NOT EXISTS being_lease (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    owner TEXT NOT NULL,
                    renewed_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS being_people (
                    user_id INTEGER PRIMARY KEY,
                    person_key TEXT UNIQUE NOT NULL
                );

                -- What she made of each day (core/memory/autobiography.py).
                -- Her episodes are read from being_events, never copied.
                CREATE TABLE IF NOT EXISTS being_days (
                    day TEXT PRIMARY KEY,
                    summary TEXT NOT NULL,
                    learned_json TEXT,
                    mood TEXT,
                    episodes INTEGER NOT NULL DEFAULT 0,
                    through_at TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
            """)

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    @contextmanager
    def owned(self, owner: str) -> Iterator[sqlite3.Connection]:
        """One transaction of the process that owns her.

        The lease is checked inside it, under SQLite's writer lock, so nothing
        can take her over before it ends. Raises ``NotOwner`` when ``owner``
        does not have her; any error rolls the whole transaction back.
        """
        with self._connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            lease = conn.execute("SELECT owner FROM being_lease WHERE id = 1").fetchone()
            if not owner or lease is None or lease["owner"] != owner:
                raise NotOwner("Another process has her now.")
            yield conn

    def load_state(self) -> tuple[str, dict] | None:
        with self._connection() as conn:
            row = conn.execute(
                "SELECT person_state_json, situation_json FROM being_state WHERE id = 1"
            ).fetchone()
        if row is None:
            return None
        try:
            situation = json.loads(row["situation_json"])
        except (TypeError, ValueError):
            situation = {}
        if not isinstance(situation, dict):
            situation = {}
        return row["person_state_json"], situation

    def save_state(self, person_state_json: str, situation: dict, owner: str | None = None) -> bool:
        """Save only for the current lease holder when an owner is supplied."""
        with self._connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if owner is not None:
                lease = conn.execute("SELECT owner FROM being_lease WHERE id = 1").fetchone()
                if lease is None or lease["owner"] != owner:
                    return False
            conn.execute(
                """INSERT INTO being_state (id, person_state_json, situation_json, updated_at)
                   VALUES (1, ?, ?, ?)
                   ON CONFLICT(id) DO UPDATE
                   SET person_state_json = excluded.person_state_json,
                       situation_json = excluded.situation_json,
                       updated_at = excluded.updated_at""",
                (person_state_json, json.dumps(situation), datetime.now().isoformat()),
            )
        return True

    @staticmethod
    def insert_event(conn: sqlite3.Connection, kind: str, title: str, detail: dict | None,
                     created_at: datetime | None) -> int:
        """One life event, inside a transaction the caller has open."""
        cursor = conn.execute(
            """INSERT INTO being_events (kind, title, detail_json, created_at)
               VALUES (?, ?, ?, ?)""",
            (kind, title, json.dumps(detail) if detail else None,
             (created_at or datetime.now()).isoformat()),
        )
        return cursor.lastrowid

    def store_event(self, kind: str, title: str, detail: dict | None = None,
                    created_at: datetime | None = None, owner: str | None = None) -> int:
        """With an ``owner``, only the process that has her writes; anyone
        else gets ``NotOwner``."""
        transaction = self._connection() if owner is None else self.owned(owner)
        with transaction as conn:
            return self.insert_event(conn, kind, title, detail, created_at)

    def get_events(self, limit: int = 200) -> list[dict]:
        """The newest events, oldest first, in UserDatabase.get_events format."""
        with self._connection() as conn:
            rows = conn.execute(
                """SELECT id, kind, title, detail_json, created_at FROM being_events
                   ORDER BY created_at DESC, id DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        return self._event_dicts(reversed(rows))

    @staticmethod
    def _event_dicts(rows) -> list[dict]:
        """Rows of ``being_events`` as event dicts; unreadable dates are skipped."""
        events = []
        for row in rows:
            try:
                created_at = datetime.fromisoformat(row["created_at"])
            except (TypeError, ValueError):
                continue
            try:
                detail = json.loads(row["detail_json"]) if row["detail_json"] else {}
                if not isinstance(detail, dict):
                    detail = {}
            except (TypeError, ValueError):
                detail = {}
            events.append({
                "id": row["id"], "kind": row["kind"], "title": row["title"],
                "detail": detail, "created_at": created_at,
            })
        return events

    def get_events_between(self, after: datetime | None, until: datetime,
                           limit: int | None = None) -> list[dict]:
        """Events created after ``after`` (all, if ``None``) and up to
        ``until``, oldest first, at most ``limit`` of the oldest; in
        ``get_events`` format. Unlike ``get_events`` it is bounded by time,
        not by how many newer events there are."""
        clauses, params = ["created_at <= ?"], [until.isoformat()]
        if after is not None:
            clauses.append("created_at > ?")
            params.append(after.isoformat())
        sql = (f"SELECT id, kind, title, detail_json, created_at FROM being_events "
               f"WHERE {' AND '.join(clauses)} ORDER BY created_at, id")
        if limit is not None:
            sql += " LIMIT ?"
            params.append(int(limit))
        with self._connection() as conn:
            rows = conn.execute(sql, params).fetchall()
        return self._event_dicts(rows)

    def import_events(self, rows: list[dict]) -> int:
        """Copy a user's event rows, keeping their timestamps and content."""
        with self._connection() as conn:
            conn.executemany(
                """INSERT INTO being_events (kind, title, detail_json, created_at)
                   VALUES (?, ?, ?, ?)""",
                [(row["kind"], row["title"],
                  json.dumps(row["detail"]) if row.get("detail") else None,
                  row["created_at"].isoformat()) for row in rows],
            )
        return len(rows)

    def first_arrivals(self) -> dict[str, datetime]:
        """``{place: when she first arrived there}`` over all her moves."""
        with self._connection() as conn:
            rows = conn.execute(
                """SELECT json_extract(detail_json, '$.to') AS place, MIN(created_at) AS first_at
                   FROM being_events WHERE kind = 'move' AND detail_json IS NOT NULL
                   GROUP BY place"""
            ).fetchall()
        arrivals = {}
        for row in rows:
            try:
                if row["place"]:
                    arrivals[str(row["place"])] = datetime.fromisoformat(row["first_at"])
            except (TypeError, ValueError):
                continue
        return arrivals

    def save_day_summary(self, summary, owner: str | None = None) -> bool:
        """Keep one day's summary once; only for the lease holder when an
        owner is supplied. False when the day already has one or the lease
        belongs to someone else."""
        with self._connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            if owner is not None:
                lease = conn.execute("SELECT owner FROM being_lease WHERE id = 1").fetchone()
                if lease is None or lease["owner"] != owner:
                    return False
            cursor = conn.execute(
                """INSERT INTO being_days (day, summary, learned_json, mood, episodes, through_at, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(day) DO NOTHING""",
                (summary.day, summary.summary, json.dumps(list(summary.learned or [])),
                 summary.mood or "", int(summary.episodes or 0),
                 (summary.through_at or datetime.now()).isoformat(),
                 (summary.created_at or datetime.now()).isoformat()),
            )
            return cursor.rowcount == 1

    def get_day_summaries(self, limit: int = 7) -> list:
        """The latest ``limit`` day summaries, oldest first."""
        from core.memory.autobiography import DaySummary

        with self._connection() as conn:
            rows = conn.execute(
                """SELECT day, summary, learned_json, mood, episodes, through_at, created_at
                   FROM being_days ORDER BY day DESC LIMIT ?""",
                (limit,),
            ).fetchall()
        summaries = []
        for row in reversed(rows):
            try:
                learned = json.loads(row["learned_json"]) if row["learned_json"] else []
            except (TypeError, ValueError):
                learned = []
            try:
                through_at = datetime.fromisoformat(row["through_at"])
                created_at = datetime.fromisoformat(row["created_at"])
            except (TypeError, ValueError):
                continue
            summaries.append(DaySummary(
                day=row["day"], summary=row["summary"],
                learned=[str(item) for item in learned] if isinstance(learned, list) else [],
                mood=row["mood"] or "", episodes=row["episodes"] or 0,
                through_at=through_at, created_at=created_at,
            ))
        return summaries

    def has_day_summary(self, day: str) -> bool:
        with self._connection() as conn:
            return conn.execute("SELECT 1 FROM being_days WHERE day = ?", (day,)).fetchone() is not None

    def acquire_lease(self, owner: str, now: datetime, stale_after: timedelta) -> Lease:
        """Check and claim ownership while holding SQLite's writer lock."""
        with self._connection() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT owner, renewed_at FROM being_lease WHERE id = 1").fetchone()
            previous = datetime.fromisoformat(row["renewed_at"]) if row else None
            if (row is None or not row["owner"] or row["owner"] == owner
                    or now - previous > stale_after or owner_is_dead(row["owner"])):
                conn.execute(
                    """INSERT INTO being_lease (id, owner, renewed_at) VALUES (1, ?, ?)
                       ON CONFLICT(id) DO UPDATE
                       SET owner = excluded.owner, renewed_at = excluded.renewed_at""",
                    (owner, now.isoformat()),
                )
                return Lease(True, owner, previous)
            return Lease(False, row["owner"], previous)

    def renew_lease(self, owner: str, now: datetime) -> bool:
        with self._connection() as conn:
            cursor = conn.execute(
                "UPDATE being_lease SET renewed_at = ? WHERE id = 1 AND owner = ?",
                (now.isoformat(), owner),
            )
            return cursor.rowcount == 1

    def lease_owner(self) -> str:
        """Who holds her, ``""`` when nobody does."""
        with self._connection() as conn:
            row = conn.execute("SELECT owner FROM being_lease WHERE id = 1").fetchone()
        return row["owner"] if row else ""

    def release_lease(self, owner: str) -> None:
        with self._connection() as conn:
            conn.execute("UPDATE being_lease SET owner = '' WHERE id = 1 AND owner = ?", (owner,))

    def person_key(self, user_id: int, display_name: str | None = None,
                   taken: Callable[[str], bool] | None = None) -> str:
        """The key an account's conversation, person model, dossier and
        insights are kept under: unique to the account and permanent.

        A new account's key is made from its account id, never from its
        name, so no one can be given another account's key or a key that
        still holds someone's data by choosing a name. ``taken`` says whether
        a key already holds data (the being's conversations, models or
        insights); such a key is never given out. Keys registered before this
        rule (made from the display name, kept distinct with a " (2)" suffix)
        stay with their accounts. ``display_name`` is no longer used for the
        key; it is how she addresses the person (``address_name``).
        """
        with self._connection() as conn:
            row = conn.execute(
                "SELECT person_key FROM being_people WHERE user_id = ?", (user_id,)
            ).fetchone()
            if row is not None:
                return row["person_key"]
            conn.execute("BEGIN IMMEDIATE")
            # Another connection may have registered this account after our read.
            row = conn.execute(
                "SELECT person_key FROM being_people WHERE user_id = ?", (user_id,)
            ).fetchone()
            if row is not None:
                return row["person_key"]
            used = {row["person_key"] for row in conn.execute("SELECT person_key FROM being_people")}
            base = account_key(user_id)
            key = base
            suffix = 2
            while key in used or (taken is not None and taken(key)):
                key = f"{base}#{suffix}"
                suffix += 1
            conn.execute("INSERT INTO being_people (user_id, person_key) VALUES (?, ?)", (user_id, key))
            return key

    def people(self) -> dict[int, str]:
        with self._connection() as conn:
            rows = conn.execute("SELECT user_id, person_key FROM being_people ORDER BY user_id").fetchall()
        return {row["user_id"]: row["person_key"] for row in rows}
