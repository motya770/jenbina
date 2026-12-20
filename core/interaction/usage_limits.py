"""Usage limits for the shared Jenbina: who may sign in and how much they may say.

Read once per process from the environment:

- ``JENBINA_MAX_MESSAGE_CHARS`` (default 4000): longest chat message accepted.
- ``JENBINA_MAX_MESSAGES_PER_USER_PER_DAY`` (default 200, ``0`` = unlimited):
  messages one account may send in 24 hours. The admin is exempt.
- ``JENBINA_ALLOWED_EMAILS`` (default empty = everyone): comma-separated,
  case-insensitive list of the Google accounts that may sign in.
"""

import os
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Mapping

DEFAULT_MAX_MESSAGE_CHARS = 4000
DEFAULT_MAX_MESSAGES_PER_DAY = 200

TOO_LONG_NOTICE = (
    "That message is a little long for me ({length} characters). "
    "Could you keep it under {limit} characters?"
)
DAILY_LIMIT_NOTICE = (
    "We've talked a lot today: you've reached the limit of {limit} messages "
    "in 24 hours. Come back a little later and we can carry on."
)
# The daily limit could not be checked (the message count could not be read).
COUNT_UNAVAILABLE_NOTICE = (
    "I can't take new messages for a moment. Please try again in a minute."
)


@dataclass(frozen=True)
class UsageLimits:
    max_message_chars: int = DEFAULT_MAX_MESSAGE_CHARS
    max_messages_per_day: int = DEFAULT_MAX_MESSAGES_PER_DAY  # 0 = unlimited
    allowed_emails: frozenset[str] = field(default_factory=frozenset)  # empty = everyone


def _int(environ: Mapping[str, str], name: str, default: int) -> int:
    try:
        value = int(str(environ.get(name, "")).strip())
    except ValueError:
        return default
    return value if value >= 0 else default


def load_limits(environ: Mapping[str, str] | None = None) -> UsageLimits:
    """Build the limits from ``environ`` (the process environment by default)."""
    environ = os.environ if environ is None else environ
    emails = frozenset(
        part.strip().lower()
        for part in str(environ.get("JENBINA_ALLOWED_EMAILS", "")).split(",")
        if part.strip()
    )
    max_chars = _int(environ, "JENBINA_MAX_MESSAGE_CHARS", DEFAULT_MAX_MESSAGE_CHARS)
    return UsageLimits(
        max_message_chars=max_chars or DEFAULT_MAX_MESSAGE_CHARS,
        max_messages_per_day=_int(environ, "JENBINA_MAX_MESSAGES_PER_USER_PER_DAY",
                                  DEFAULT_MAX_MESSAGES_PER_DAY),
        allowed_emails=emails,
    )


@lru_cache(maxsize=1)
def get_limits() -> UsageLimits:
    """The process-wide limits, read from the environment on first use."""
    return load_limits()


def email_allowed(email: str | None, limits: UsageLimits | None = None) -> bool:
    """Whether this account may sign in. Everyone may when no list is set."""
    limits = limits or get_limits()
    if not limits.allowed_emails:
        return True
    return bool(email) and email.strip().lower() in limits.allowed_emails


def message_refusal(text: str, messages_today: int, exempt: bool = False,
                    limits: UsageLimits | None = None) -> str | None:
    """A friendly notice when this message must not reach her, else ``None``.

    ``messages_today`` is how many messages the account has already sent in
    the last 24 hours. ``exempt`` (the admin) skips the daily limit only.
    """
    limits = limits or get_limits()
    if len(text) > limits.max_message_chars:
        return TOO_LONG_NOTICE.format(length=len(text), limit=limits.max_message_chars)
    if (not exempt and limits.max_messages_per_day
            and messages_today >= limits.max_messages_per_day):
        return DAILY_LIMIT_NOTICE.format(limit=limits.max_messages_per_day)
    return None
