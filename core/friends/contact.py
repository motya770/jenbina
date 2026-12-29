"""What one contact with a friend came to, without a word of what was said.

``Contact`` is all the rest of her mind gets of a talk. Its sentence is made
here from the fields alone, so nothing a friend said can travel in it. Pure.
"""

from __future__ import annotations

from dataclasses import dataclass

_COUNTS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")


@dataclass(frozen=True)
class Contact:
    friend_id: str
    name: str
    tried: str                      # "talk"
    delivered: bool
    answered: bool
    answers: int = 0                # how many of her lines were answered
    feeling: int = 0                # 1, 0, -1 … -3
    message_ids: tuple[int, ...] = ()
    problem: str | None = None      # "not_found" | "no_words" | "lost_touch"


def outcome_sentence(contact: Contact) -> str:
    """What happened, in her words. The only text of a contact outside the
    friend tables."""
    name = contact.name
    if contact.answered:
        count = contact.answers
        number = _COUNTS[count] if 0 <= count < len(_COUNTS) else str(count)
        sentence = f"I talked with {name} and got {number} answer{'' if count == 1 else 's'}."
    elif contact.delivered:
        sentence = f"I spoke to {name} but got no answer."
    elif contact.problem == "not_found":
        sentence = f"I looked for {name} but could not find them in the world."
    elif contact.problem == "lost_touch":
        return f"I wanted to talk with {name} but lost touch with the world."
    else:
        sentence = f"I could not find the words to say to {name}."
    if contact.feeling >= 1:
        sentence += " It felt good."
    elif contact.feeling == -1:
        sentence += " It left me a little uneasy."
    elif contact.feeling <= -2:
        sentence += " It hurt."
    if contact.problem == "lost_touch":
        sentence += " Then I lost touch with the world."
    return sentence
