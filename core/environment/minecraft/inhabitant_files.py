"""The inhabitants' saved memory: read, checked, prepared and kept.

Mindcraft keeps what each of them remembers in ``bots/<Name>/memory.json``.
Nothing here starts or stops a process. Whoever changes a file must first be
sure that nobody of theirs is still alive; reading is safe at any time.

What is said in the world is never logged.
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
import time
from pathlib import Path
from typing import Callable, Iterable

from .scene import plain_name

logger = logging.getLogger("jenbina.minecraft")

# What Mindcraft stores as the whole memory when the call that sums it up fails
# (src/models/gpt.js).
ERROR_MEMORIES = ("My brain disconnected, try again.", "Vision is only supported by certain models.")
TURN_ROLES = ("system", "user", "assistant")


class UnreadableMemory(Exception):
    """A memory file is there, and Mindcraft would fail on it."""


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


def _memory_path(bots: Path, name: str) -> Path:
    return Path(bots) / name / "memory.json"


def _worth_keeping(memory) -> bool:
    """A memory that says something: not empty and not an error line."""
    return isinstance(memory, str) and bool(memory.strip()) and memory.strip() not in ERROR_MEMORIES


def profile_name(profile: Path) -> str:
    """The name a profile gives its character. ``ValueError`` unless it is a
    plain Minecraft name, which also makes it safe as a folder name."""
    data = json.loads(Path(profile).read_text(encoding="utf-8"))
    name = plain_name(data.get("name")) if isinstance(data, dict) else None
    if name is None:
        raise ValueError(f"{Path(profile).name} does not give a plain Minecraft name")
    return name


def read_memory(path: Path) -> dict | None:
    """What one of them saved; ``None`` when there is no file yet."""
    try:
        data = json.loads(Path(path).read_bytes().decode("utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError, RecursionError) as error:
        raise UnreadableMemory(f"{path} cannot be read ({type(error).__name__})") from None
    if not isinstance(data, dict):
        raise UnreadableMemory(f"{path} does not hold a JSON object")
    memory, turns = data.get("memory"), data.get("turns", [])
    if memory is not None and not isinstance(memory, str):
        raise UnreadableMemory(f"{path} holds a memory that is not text")
    # Mindcraft fails on anything else the next time this one speaks.
    if not (isinstance(turns, list) and all(
            isinstance(turn, dict) and turn.get("role") in TURN_ROLES and isinstance(turn.get("content"), str)
            for turn in turns)):
        raise UnreadableMemory(f"{path} holds messages Mindcraft cannot use")
    return data


def prepare(bots: Path, name: str, last_good: str) -> None:
    """Make one saved memory fit for the next start.

    A standing goal is cleared, so a runaway one does not resume; an error line
    in place of the memory gives way to ``last_good``. The rest stays. The file
    is written only when something changes. Raises ``UnreadableMemory``, and
    ``OSError`` when it cannot be written.
    """
    path = _memory_path(bots, name)
    data = read_memory(path)
    if data is None:
        return
    changed = dict(data)
    if changed.get("self_prompt"):
        changed["self_prompt"] = ""
    if changed.get("self_prompting_state"):
        changed["self_prompting_state"] = 0
    memory = changed.get("memory")
    if isinstance(memory, str) and memory.strip() in ERROR_MEMORIES:
        changed["memory"] = last_good if _worth_keeping(last_good) else ""
        if not changed["memory"]:
            logger.warning("%s's memory was lost to a failed LLM call, and there is no earlier one to put back.",
                           name)
    if changed != data:
        _write_whole(path, json.dumps(changed, indent=2).encode())


class GoodMemories:
    """The last good memory of each of them, in a file of its own."""

    def __init__(self, path: Path, wall: Callable[[], float] = time.time):
        self.path = Path(path)
        self._wall = wall

    def _load(self) -> dict:
        """What is saved; empty when there is nothing usable. Raises ``OSError``."""
        try:
            data = json.loads(self.path.read_bytes())
        except (FileNotFoundError, ValueError, RecursionError):
            return {}
        return data if isinstance(data, dict) else {}

    def renew(self, bots: Path, names: Iterable[str]) -> None:
        """Take over every memory that is worth keeping. Never raises."""
        try:
            kept = self._load()
            changed = False
            for name in names:
                try:
                    data = read_memory(_memory_path(bots, name))
                except UnreadableMemory:
                    continue        # being written, or damaged: what is kept stays
                memory = (data or {}).get("memory")
                if _worth_keeping(memory) and kept.get(name) != memory:
                    kept[name] = memory
                    changed = True
            if changed:
                _write_whole(self.path, json.dumps(kept, indent=2).encode())
        except Exception:
            logger.exception("Could not keep the inhabitants' last good memory.")

    def get(self, name: str) -> str:
        """The last good memory of ``name``, or ``""``."""
        try:
            memory = self._load().get(name)
        except OSError:
            return ""
        return memory if _worth_keeping(memory) else ""
