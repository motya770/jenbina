"""A plain Minecraft name: the only kind of name that is ever shown to her,
put in a prompt or made into a friend. Pure."""

from __future__ import annotations

import re

PLAIN_NAME = re.compile(r"[A-Za-z0-9_]{3,16}")


def plain_name(name) -> str | None:
    """The name if it is a plain Minecraft name, else ``None``.

    Only a plain name can never carry other text.
    """
    return name if isinstance(name, str) and PLAIN_NAME.fullmatch(name) else None
