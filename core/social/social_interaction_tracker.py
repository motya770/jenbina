"""Social interaction tracker for Jenbina.

Records each social interaction (chat, simulated social action) with metadata
about who was involved and the general emotional tone of the exchange.

IMPORTANT: This module never stores message content. Only the tone/sentiment
of the interaction is persisted.

Provides a ``describe_day`` helper that produces a first-person narrative
Jenbina can use when reflecting on her day.
"""

import time
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class SocialInteraction:
    """A single recorded social interaction.

    Only stores *who* Jenbina talked to, *how* it felt, and *when*.
    No message content is ever persisted here.
    """

    person_name: str  # who Jenbina interacted with
    interaction_type: str  # "chat", "simulated_social", "greeting", etc.
    emotional_tone: str  # e.g. "warm", "tense", "joyful", "neutral"
    sentiment: str  # short generated feeling summary (never raw message text)
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "person_name": self.person_name,
            "interaction_type": self.interaction_type,
            "emotional_tone": self.emotional_tone,
            "sentiment": self.sentiment,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SocialInteraction":
        return cls(
            person_name=data.get("person_name", "unknown"),
            interaction_type=data.get("interaction_type", "chat"),
            emotional_tone=data.get("emotional_tone", "neutral"),
            sentiment=data.get("sentiment", ""),
            timestamp=float(data.get("timestamp", time.time())),
        )


# ---------------------------------------------------------------------------
# Emotional-tone inference helpers (lightweight, no LLM needed)
# ---------------------------------------------------------------------------

_POSITIVE_CUES = [
    "thank", "happy", "great", "glad", "love", "awesome", "wonderful",
    "appreciate", "enjoy", "fun", "exciting", "nice", "kind", "warm",
]

_NEGATIVE_CUES = [
    "angry", "sad", "upset", "frustrated", "hate", "annoyed", "hurt",
    "worried", "anxious", "stressed", "scared", "lonely", "depressed",
]


def infer_emotional_tone(text: str) -> str:
    """Return a simple emotional-tone label from message text.

    This is a *stateless* helper — it reads the text, returns a label,
    and the text is never stored anywhere.
    """
    lower = text.lower()
    pos = sum(1 for w in _POSITIVE_CUES if w in lower)
    neg = sum(1 for w in _NEGATIVE_CUES if w in lower)
    if pos > neg:
        return "warm"
    if neg > pos:
        return "tense"
    return "neutral"


# ---------------------------------------------------------------------------
# Tracker
# ---------------------------------------------------------------------------

class SocialInteractionTracker:
    """Tracks all of Jenbina's social interactions during the session.

    Only the general tone is stored — message content is never saved.
    """

    MAX_HISTORY = 200  # keep last N interactions

    def __init__(self) -> None:
        self.interactions: List[SocialInteraction] = []

    # -- recording ----------------------------------------------------------

    def record_chat(
        self,
        person_name: str,
        emotional_tone: str = "neutral",
        sentiment: Optional[str] = None,
    ) -> SocialInteraction:
        """Record a chat-based interaction.

        Only the tone is stored — no message content is saved.
        Callers should use ``infer_emotional_tone(text)`` beforehand
        if they want the tone derived from a message, then pass the
        resulting label here.
        """
        feel = sentiment or self._auto_sentiment(person_name, emotional_tone)
        interaction = SocialInteraction(
            person_name=person_name,
            interaction_type="chat",
            emotional_tone=emotional_tone,
            sentiment=feel,
        )
        self._store(interaction)
        return interaction

    def record_social_action(
        self,
        action_description: str,
        emotional_tone: str = "neutral",
        sentiment: Optional[str] = None,
    ) -> SocialInteraction:
        """Record a simulated social action (e.g. 'talk to neighbor').

        The action_description is only used to extract the person name;
        it is never stored.
        """
        person_name = self._extract_person_from_action(action_description)
        feel = sentiment or self._auto_sentiment(person_name, emotional_tone)
        interaction = SocialInteraction(
            person_name=person_name,
            interaction_type="simulated_social",
            emotional_tone=emotional_tone,
            sentiment=feel,
        )
        self._store(interaction)
        return interaction

    # -- querying -----------------------------------------------------------

    def get_today_interactions(self, day_start_ts: Optional[float] = None) -> List[SocialInteraction]:
        """Return interactions from today (or since *day_start_ts*)."""
        if day_start_ts is None:
            import datetime as _dt
            now = _dt.datetime.now()
            day_start_ts = _dt.datetime(now.year, now.month, now.day).timestamp()
        return [i for i in self.interactions if i.timestamp >= day_start_ts]

    def get_unique_people_today(self, day_start_ts: Optional[float] = None) -> List[str]:
        """Return unique person names encountered today."""
        today = self.get_today_interactions(day_start_ts)
        seen = []
        for i in today:
            if i.person_name not in seen:
                seen.append(i.person_name)
        return seen

    def people_met_count(self, day_start_ts: Optional[float] = None) -> int:
        """How many distinct people Jenbina interacted with today."""
        return len(self.get_unique_people_today(day_start_ts))

    # -- day description ----------------------------------------------------

    @staticmethod
    def _dominant_tone(interactions: List[SocialInteraction]) -> str:
        tones = [i.emotional_tone for i in interactions]
        return max(set(tones), key=tones.count) if tones else "neutral"

    @staticmethod
    def _people_word(n: int) -> str:
        return "person" if n == 1 else "people"

    def describe_day(self, day_start_ts: Optional[float] = None, partner: Optional[str] = None) -> str:
        """A first-person summary of her social day, told to ``partner``.

        Only ``partner`` is named (as "you"), with how it went with them;
        everyone else she met is an anonymous count. Without a partner nobody
        is named.

        Example (partner "Alice"):
            "Today I met 3 people: you and 2 others. I had a conversation
             with you — it felt warm."
        """
        today = self.get_today_interactions(day_start_ts)
        if not today:
            return "I didn't really talk to anyone today."

        count = self.people_met_count(day_start_ts)
        first = f"Today I met {count} {self._people_word(count)}"
        mine = [i for i in today if partner is not None and i.person_name == partner]
        if not mine:
            return first + "."
        others = count - 1
        first += f": you and {others} {'other' if others == 1 else 'others'}." if others else ": you."
        n = len(mine)
        exchange = "a brief exchange" if n == 1 else "a conversation" if n <= 3 else "a long conversation"
        tone = self._dominant_tone(mine)
        return f"{first} I had {exchange} with you" + (f" — it felt {tone}." if tone != "neutral" else ".")

    def format_for_prompt(self, day_start_ts: Optional[float] = None, partner: Optional[str] = None) -> str:
        """Short context block suitable for injection into LLM prompts.

        Nobody is ever named but ``partner``, the person the prompt is for,
        and only as "you": everyone else she met today is an anonymous count.
        Without a partner (her own thoughts, which every account can read)
        nobody is named at all and the tone is that of the whole day.
        """
        count = self.people_met_count(day_start_ts)
        if count == 0:
            return "Social interactions today: none so far."
        today = self.get_today_interactions(day_start_ts)
        text = f"Social interactions today: met {count} {self._people_word(count)}"
        if partner is None:
            return f"{text}. Overall tone: {self._dominant_tone(today)}."
        mine = [i for i in today if i.person_name == partner]
        if not mine:
            return f"{text}, not counting you."
        others = count - 1
        text += f" (you and {others} other {self._people_word(others)})" if others else " (only you)"
        # The tone is only ever theirs: another person's tone is part of their conversation.
        return f"{text}. With you it has felt {self._dominant_tone(mine)}."

    # -- stats & serialization ----------------------------------------------

    def get_stats(self, partner: Optional[str] = None) -> Dict[str, Any]:
        """Counts anyone may see, and ``partner``'s own recent interactions.

        Nobody else's name, tone or feeling is included.
        """
        stats: Dict[str, Any] = {
            "total_interactions": len(self.interactions),
            "people_met_today": self.people_met_count(),
        }
        if partner is not None:
            stats["with_you"] = [
                {k: v for k, v in i.to_dict().items() if k != "person_name"}
                for i in self.interactions if i.person_name == partner
            ][-5:]
        return stats

    def get_full_stats(self) -> Dict[str, Any]:
        """Everything, names included: for the admin's Debug Info page only,
        never for a prompt or a page another account sees."""
        return {
            "total_interactions": len(self.interactions),
            "people_met_today": self.people_met_count(),
            "unique_people_today": self.get_unique_people_today(),
            "recent_interactions": [
                i.to_dict() for i in self.interactions[-5:]
            ],
        }

    def to_dict(self) -> Dict[str, Any]:
        return {
            "interactions": [i.to_dict() for i in self.interactions],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SocialInteractionTracker":
        tracker = cls()
        raw_interactions = data.get("interactions", []) if isinstance(data, dict) else []
        tracker.interactions = [
            SocialInteraction.from_dict(r) for r in raw_interactions
        ]
        return tracker

    # -- private helpers ----------------------------------------------------

    def _store(self, interaction: SocialInteraction) -> None:
        self.interactions.append(interaction)
        if len(self.interactions) > self.MAX_HISTORY:
            self.interactions = self.interactions[-self.MAX_HISTORY:]

    @staticmethod
    def _auto_sentiment(person_name: str, tone: str) -> str:
        """Generate a simple automatic sentiment string."""
        # Nameless, so a feeling never says who it was about.
        if tone == "warm":
            return "I felt good about that conversation"
        elif tone == "tense":
            return "That conversation left me feeling uneasy"
        return ""

    @staticmethod
    def _extract_person_from_action(action: str) -> str:
        """Try to extract a person/entity name from a simulated action string.

        The action string is only inspected for a name — it is not stored.
        """
        lower = action.lower()

        # Generic role nouns — if the action mentions one, use it directly
        _GENERIC_ROLES = [
            "neighbor", "friend", "stranger", "barista", "shopkeeper",
            "coworker", "colleague", "acquaintance", "cashier", "waiter",
            "waitress", "passerby",
        ]
        for role in _GENERIC_ROLES:
            if role in lower:
                return f"a {role}"

        # Common patterns: "talk to <person>", "chat with <person>", "greet <person>"
        import re as _re
        for prefix in ["talk to ", "chat with ", "speak to ", "speak with ",
                        "greet ", "visit ", "call "]:
            if prefix in lower:
                idx = lower.index(prefix) + len(prefix)
                rest = action[idx:].strip()
                # Take the next 1-3 words as the name (stop at prepositions/punctuation)
                stop_words = {"about", "at", "in", "on", "for", "and", "the", "to", "from", "during"}
                words = _re.split(r"[\s,\.!]+", rest)
                name_parts = []
                for w in words:
                    if w.lower() in stop_words or not w:
                        break
                    name_parts.append(w)
                    if len(name_parts) >= 3:
                        break
                if name_parts:
                    return " ".join(name_parts).title()

        return "someone"
