"""Her friends: the few who stay, and what is kept of them.

What a friend says is kept in the friend tables (``store``) and nowhere else;
the rest of her mind gets a ``Contact``, which holds facts and no words.

Nothing here imports from ``core.environment.minecraft``: that package loads
its conversation and provider at once, and both import this one. Only the pure
modules are loaded with the package, so ``core.timeline`` can use them.
"""

from .closeness import closeness_word
from .contact import Contact, outcome_sentence

__all__ = ["Contact", "closeness_word", "outcome_sentence"]
