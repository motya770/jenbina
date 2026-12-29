"""What is said in her Minecraft world, taken out of the bridge's answers.

The provider talks to the bridge through :class:`QuietBridge`, so no answer it
reads holds anyone's words. They travel apart, as :class:`Heard`, to the friend
tables and to her voice for that friend.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable, Sequence

from core.friends.names import plain_name

from .bridge_client import DEFAULT_ANSWER_WAIT_MS, DEFAULT_BUDGET_MS
from .scene import UNREADABLE, safe_speech

# How Mindcraft finds a command in a line. It drops whatever follows one.
COMMAND = re.compile(r"!\w+", re.ASCII)

# The lines the pinned Mindcraft says by itself, whatever it was asked
# (tests/fixtures/mindcraft_lines.json names where each one is written).
FIXED_LINES = tuple(re.compile(pattern, re.ASCII) for pattern in (
    r"My brain disconnected, try again\.",
    r"Vision is only supported by certain models\.",
    r"I thought too hard, sorry, try again\.",
    r"An unexpected error occurred, please try again\.",
    r"No response from Claude\.",
    r"No response received\.",
    r"No response data\.",
    r"Hello world! I am \w+",
    r"Restarting\.",
    r"Exiting\.",
    r"Shutting up\.",
    r"Command '!\w+' does not exist\.",
    r"Agent did not use command in the last \d+ auto-prompts\. Stopping auto-prompting\.",
    r"newAction is disabled\. Enable with allow_insecure_coding=true in settings\.js",
))
# It also writes "*used goal*", or "*sam_k used goal*", where a command ran.
USED_MARK = re.compile(r"\*(?:\w+ )?used \w+\*", re.ASCII)


@dataclass(frozen=True)
class Heard:
    speaker: str
    text: str  # exactly as the bridge gave it
    whisper: bool


def take_speech(answer: dict) -> tuple[dict, list[Heard]]:
    """A copy of one answer of the bridge without ``heard``, also inside its
    ``observation``, and what was in it. Speech without a plain name is
    dropped."""
    quiet = dict(answer)
    entries = quiet.pop("heard", None)
    heard = []
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, dict):
            continue
        speaker, text = plain_name(entry.get("from")), entry.get("text")
        if speaker and isinstance(text, str) and text.strip():
            heard.append(Heard(speaker, text, bool(entry.get("whisper"))))
    if isinstance(quiet.get("observation"), dict):
        quiet["observation"], inside = take_speech(quiet["observation"])
        heard += inside
    return quiet, heard


class QuietBridge:
    """The bridge with what is said taken out of every answer."""

    def __init__(self, bridge: Any, hear: Callable[[list[Heard]], None]):
        self.bridge = bridge
        self.hear = hear

    def _take(self, answer: dict) -> dict:
        quiet, heard = take_speech(answer)
        if heard:
            self.hear(heard)
        return quiet

    def start_session(self) -> dict:
        return self._take(self.bridge.start_session())

    def observe(self) -> dict:
        return self._take(self.bridge.observe())

    def act(self, name: str, args: dict | None = None, budget_ms: int = DEFAULT_BUDGET_MS) -> dict:
        return self._take(self.bridge.act(name, args, budget_ms))

    def say(self, to: str, text: str, wait_ms: int = DEFAULT_ANSWER_WAIT_MS) -> tuple[dict, list[Heard]]:
        """The answer and what ``to`` said; whatever others said goes to ``hear``."""
        reply, heard = take_speech(self.bridge.say(to, text, wait_ms))
        others = [line for line in heard if line.speaker != to]
        if others:
            self.hear(others)
        return reply, [line for line in heard if line.speaker == to]

    def end_session(self) -> None:
        self.bridge.end_session()


def _closes(text: str, in_quote: bool) -> tuple[bool, bool]:
    """Whether a command's bracket closes in ``text``, and, when it does not,
    whether the text ends inside one of its quoted arguments."""
    for char in text:
        if char == '"':
            in_quote = not in_quote
        elif char == ")" and not in_quote:
            return True, False
    return False, in_quote


def _fixed(text: str) -> bool:
    return any(pattern.fullmatch(text) for pattern in FIXED_LINES)


def _is_answer(text: str) -> bool:
    words = USED_MARK.sub(" ", text).strip()
    if not any(char.isalnum() for char in words) or _fixed(words):
        return False
    return safe_speech(words) != UNREADABLE


def answers(lines: Sequence[str]) -> list[str]:
    """The lines of one reply that are really an answer, unchanged.

    A command, and what Mindcraft says by itself, is no answer. A command whose
    bracket is still open goes on in the lines that follow it.
    """
    real = []
    open_quote: bool | None = None  # inside a command's bracket: are we in its quotes
    for line in lines:
        if not isinstance(line, str):
            continue
        if open_quote is not None:
            closed, in_quote = _closes(line, open_quote)
            open_quote = None if closed else in_quote
            continue
        said = line.strip()
        if _fixed(said):
            continue
        command = COMMAND.search(said)
        if command:
            said, rest = said[:command.start()], said[command.end():]
            if rest.startswith("("):
                closed, in_quote = _closes(rest[1:], False)
                open_quote = None if closed else in_quote
        if _is_answer(said):
            real.append(line)
    return real
