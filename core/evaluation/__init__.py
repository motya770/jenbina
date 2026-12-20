"""Behavioural evaluation: measure how she behaves so changes can be compared.

* Part A (``action_cases``, ``crediting``): labelled action sentences and a
  scorer for any resolver of the action key or the destination, from the
  sentence or from the whole decision.
* Part B (``scripted_llm``, ``world``, ``replay``, ``metrics``): a seeded
  replay of N steps of her life with a scripted LLM, and metrics over it.

``run_eval.py`` at the project root prints both. Nothing here imports
Streamlit.
"""

from .action_cases import ACTION_CASES, LabelledAction
from .crediting import (
    CreditingScore, Miss, current_resolvers, decision_resolvers, format_score, score, score_current,
    score_decisions,
)
from .call_counter import CallCounter
from .metrics import ReplayMetrics, average, compute_metrics, format_table, unavailable_notes
from .replay import DEFAULT_START, BeatRecord, Replay, replay
from .scripted_llm import PROMPT_KINDS, ScriptedLLM, UnknownPromptError

__all__ = [
    "ACTION_CASES", "LabelledAction",
    "CreditingScore", "Miss", "current_resolvers", "decision_resolvers", "format_score", "score",
    "score_current", "score_decisions",
    "CallCounter", "ReplayMetrics", "average", "compute_metrics", "format_table", "unavailable_notes",
    "DEFAULT_START", "BeatRecord", "Replay", "replay",
    "PROMPT_KINDS", "ScriptedLLM", "UnknownPromptError",
]
