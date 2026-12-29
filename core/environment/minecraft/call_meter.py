"""How much the inhabitants have asked of their LLM, counted in real time.

Mindcraft prints a line for each request. The count is read from its log and
kept in a small file, so that restarting her mind does not reset it. It goes by
the wall clock: a machine that slept through an hour has had that hour.

This is a soft limit: it counts the calls that write text, when the log is
read, and nothing here ever starts or stops a process.
"""

from __future__ import annotations

import json
import math
import os
import tempfile
import time
from pathlib import Path
from typing import Callable

CALLS_PER_HOUR = 60
CALLS_PER_DAY = 400
HOUR_SECONDS = 3600.0
DAY_SECONDS = 86400.0


def _write_whole(path: Path, data: bytes) -> None:
    """Replace ``path`` with ``data``: whole or not at all. Raises ``OSError``."""
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        try:
            os.chmod(temporary, os.stat(path).st_mode & 0o777)     # keep the file as readable as it was
        except FileNotFoundError:
            pass
        os.replace(temporary, path)
    except BaseException:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def _whole_number(value) -> bool:
    return type(value) is int and value >= 0


class CallMeter:
    """The calls in one log. Mindcraft keeps writing into the file it was given,
    also after that was deleted or replaced, so a log that is not the one noted
    can no longer be accounted for."""

    def __init__(self, log: Path, state: Path, call_mark: bytes, wall: Callable[[], float] = time.time):
        self.log = Path(log)
        self.state = Path(state)
        self.call_mark = call_mark
        self._wall = wall
        self._begun = False
        self._file: list[int] | None = None     # device and inode of the log being read
        self._offset = 0
        self._calls: list[float] = []

    # -- the state file -----------------------------------------------------

    def _load(self) -> str:
        """Take the saved count. ``"ok"``, ``"none"`` or ``"damaged"``."""
        try:
            state = json.loads(self.state.read_bytes())
        except FileNotFoundError:
            return "none"
        except (OSError, ValueError, RecursionError):
            return "damaged"
        if not isinstance(state, dict):
            return "damaged"
        noted, offset, calls = state.get("file"), state.get("offset"), state.get("calls")
        if not (isinstance(noted, list) and len(noted) == 2 and all(map(_whole_number, noted))
                and _whole_number(offset) and isinstance(calls, list)
                and all(type(at) in (int, float) and math.isfinite(at) for at in calls)):
            return "damaged"
        self._file, self._offset, self._calls = noted, offset, [float(at) for at in calls]
        return "ok"

    def _save(self) -> bool:
        data = {"file": self._file, "offset": self._offset, "calls": self._calls}
        try:
            _write_whole(self.state, json.dumps(data).encode())
        except OSError:
            return False
        return True

    # -- counting -----------------------------------------------------------

    def _counts(self) -> tuple[int, int]:
        """The calls of the last hour and of the last day."""
        now = self._wall()
        # A call from the future means the clock was set back. It counts as made
        # now, and so ages out like any other.
        ahead = any(at > now for at in self._calls)
        self._calls = [min(at, now) for at in self._calls if now - at < DAY_SECONDS]
        if ahead:
            self._save()
        return sum(now - at < HOUR_SECONDS for at in self._calls), len(self._calls)

    def _log_stat(self) -> os.stat_result | None:
        try:
            with open(self.log, "rb") as handle:
                return os.fstat(handle.fileno())
        except OSError:
            return None

    def begin(self) -> None:
        """Before each start, with the log already opened for it."""
        found = "ok" if self._begun else self._load()
        stat = self._log_stat()
        self._begun = True
        if stat is None:
            self._file = None       # nothing to read: ``read`` and ``room`` say so
            return
        here = [stat.st_dev, stat.st_ino]
        if found == "ok" and self._file == here:
            return
        if found != "none":
            # What was printed, or counted, is unknown: taken to be an hour's
            # worth, so that nothing starts for an hour.
            made_this_hour, _ = self._counts()
            self._calls += [self._wall()] * max(0, CALLS_PER_HOUR - made_this_hour)
        self._file, self._offset = here, stat.st_size
        self._save()

    def read(self) -> list[bytes] | None:
        """The new whole lines of the log, their calls counted and saved.

        ``None`` when the calls can no longer be accounted for.
        """
        if not self._begun:
            return []
        try:
            with open(self.log, "rb") as handle:
                stat = os.fstat(handle.fileno())
                if [stat.st_dev, stat.st_ino] != self._file:
                    return None
                if stat.st_size < self._offset:
                    self._offset = 0        # the log was emptied: read it from its start
                handle.seek(self._offset)
                data = handle.read()
        except OSError:
            return None
        data = data[:data.rfind(b"\n") + 1]
        lines = data.splitlines()
        self._offset += len(data)
        # A record is recognised by how its line begins, so the words can never
        # be put there by something said in the world.
        self._calls += [self._wall()] * sum(line.startswith(self.call_mark) for line in lines)
        return lines if self._save() else None

    def over(self) -> str | None:
        """``"hour"`` or ``"day"`` when more calls were made than that allows."""
        hour, day = self._counts()
        if hour > CALLS_PER_HOUR:
            return "hour"
        return "day" if day > CALLS_PER_DAY else None

    def room(self) -> bool:
        """The calls can be accounted for, and both counts are below their limit."""
        stat = self._log_stat()
        if not self._begun or stat is None or [stat.st_dev, stat.st_ino] != self._file:
            return False
        hour, day = self._counts()
        return hour < CALLS_PER_HOUR and day < CALLS_PER_DAY and self._save()
