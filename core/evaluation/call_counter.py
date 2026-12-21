"""Count the calls a replay makes to a model that does not count them itself.

The scripted LLM keeps its own counts (``ScriptedLLM.call_counts``). A real
LangChain model does not, so ``attach`` adds a callback handler to the
model's own ``callbacks``: every call the model starts is counted, whichever
way a chain reaches it (``invoke``, ``LLMChain`` in ``fix_llm_json``), and the
model object itself is left as it is, so nothing it does changes. A call is
counted by prompt kind when one of the markers in
``scripted_llm.PROMPT_KINDS`` recognises it, else as ``other``.

When neither is possible (an object with no counts and no ``callbacks``),
the counts are unavailable: ``None``, never zero.
"""

from __future__ import annotations

import threading
from collections import Counter
from typing import Any, Optional

from langchain_core.callbacks import BaseCallbackHandler

from .scripted_llm import classify, prompt_text

OTHER = "other"


def kind_of(text: str) -> str:
    """The prompt kind of a call: a known marker's kind, else ``other``."""
    return classify(text) or OTHER


class CallCounter(BaseCallbackHandler):
    """A callback handler that counts the model calls it sees, by prompt kind."""

    def __init__(self) -> None:
        super().__init__()
        self._counts: Counter = Counter()
        self._lock = threading.Lock()

    def _count(self, text: str) -> None:
        with self._lock:
            self._counts[kind_of(text)] += 1

    def on_chat_model_start(self, serialized: Any, messages: list, **kwargs: Any) -> None:
        for batch in messages:
            self._count(prompt_text(list(batch)))

    def on_llm_start(self, serialized: Any, prompts: list, **kwargs: Any) -> None:
        for prompt in prompts:
            self._count(prompt_text(prompt))

    def call_counts(self) -> dict[str, int]:
        with self._lock:
            return dict(self._counts)


class Attached:
    """How a replay reads the calls of its model; ``detach`` undoes ``attach``."""

    def __init__(self, llm: Any, counter: Optional[CallCounter] = None, previous: Any = None):
        self.llm, self.counter, self._previous = llm, counter, previous

    @property
    def available(self) -> bool:
        return self.counter is not None or callable(getattr(self.llm, "call_counts", None))

    def call_counts(self) -> Optional[dict[str, int]]:
        """Calls so far by prompt kind, or ``None`` when they cannot be known."""
        own = getattr(self.llm, "call_counts", None)
        if callable(own):
            return own()
        return self.counter.call_counts() if self.counter is not None else None

    def detach(self) -> None:
        if self.counter is not None:
            try:
                self.llm.callbacks = self._previous
            except Exception:  # noqa: BLE001 - leaving a counter attached is harmless
                pass


def attach(llm: Any) -> Attached:
    """Start counting ``llm``'s calls when it does not count them itself.

    A model with ``call_counts`` (the scripted one) is read as it is. A model
    with a ``callbacks`` attribute (any LangChain model) gets a
    ``CallCounter`` added to its callbacks. Anything else cannot be counted.
    """
    if callable(getattr(llm, "call_counts", None)) or not hasattr(llm, "callbacks"):
        return Attached(llm)
    previous = llm.callbacks
    counter = CallCounter()
    if previous is None:
        handlers: list = [counter]
    elif isinstance(previous, list):
        handlers = list(previous) + [counter]
    else:
        # A callback manager: leave it as it is and count nothing rather than replace it.
        return Attached(llm)
    try:
        llm.callbacks = handlers
    except Exception:  # noqa: BLE001 - a model that refuses it cannot be counted
        return Attached(llm)
    return Attached(llm, counter, previous)
