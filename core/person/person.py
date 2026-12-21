from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from ..needs.maslow_needs import MaslowNeedsSystem
from ..emotions.emotion_system import EmotionSystem
from ..working_memory.working_memory_system import WorkingMemorySystem
from datetime import datetime
import json


@dataclass
class Message:
    """Represents a single message in a conversation"""
    timestamp: datetime
    sender: str  # "person" or "outsider"
    content: str
    message_type: str = "text"  # text, action, system, etc.


@dataclass
class Conversation:
    """Represents a conversation with a specific outsider"""
    outsider_name: str
    messages: List[Message] = field(default_factory=list)
    last_interaction: datetime = field(default_factory=datetime.now)
    
    def add_message(self, sender: str, content: str, message_type: str = "text"):
        """Add a new message to the conversation"""
        message = Message(
            timestamp=datetime.now(),
            sender=sender,
            content=content,
            message_type=message_type
        )
        self.messages.append(message)
        self.last_interaction = datetime.now()
    
    def get_recent_messages(self, count: int = 10) -> List[Message]:
        """Get the most recent messages from the conversation"""
        return self.messages[-count:] if self.messages else []
    
    def get_messages_by_type(self, message_type: str) -> List[Message]:
        """Get all messages of a specific type"""
        return [msg for msg in self.messages if msg.message_type == message_type]
    
    def __str__(self):
        return f"Conversation with {self.outsider_name} ({len(self.messages)} messages, last: {self.last_interaction.strftime('%Y-%m-%d %H:%M')})"


@dataclass
class Person:
    name: str = "Jenbina"
    maslow_needs: MaslowNeedsSystem = None
    emotion_system: EmotionSystem = None
    learning_system: Any = None  # Initialized separately (needs LLM)
    goal_system: Any = None  # Initialized separately (needs LLM)
    planning_system: Any = None  # Initialized separately (needs LLM)
    working_memory: WorkingMemorySystem = field(default_factory=WorkingMemorySystem)
    inner_monologue: Any = None  # Initialized separately (needs LLM)
    social_cognition: Any = None  # Initialized separately
    self_narrative: Any = None  # Initialized separately
    curiosity_system: Any = None  # Initialized separately
    insight_system: Any = None  # Initialized separately (needs LLM)
    social_interaction_tracker: Any = None  # Initialized separately
    last_visit_time: Optional[datetime] = None
    conversations: Dict[str, Conversation] = field(default_factory=dict)
    last_decay_at: Optional[datetime] = None
    # Her memory of her own life (core/memory/autobiography.py), attached by
    # her host; it reads the life-event store and is never serialised here.
    autobiography: Any = None

    def __post_init__(self):
        if self.maslow_needs is None:
            self.maslow_needs = MaslowNeedsSystem()
        if self.emotion_system is None:
            self.emotion_system = EmotionSystem()
    
    def init_learning_system(self, llm):
        """Initialize the learning system with an LLM instance.
        Called separately because LLM isn't available at Person creation time."""
        from ..learning.learning_system import LearningSystem
        self.learning_system = LearningSystem(llm)

    def init_goal_system(self, llm):
        """Initialize the goal system with an LLM instance.
        Called separately because LLM isn't available at Person creation time."""
        from ..goals.goal_system import GoalSystem
        self.goal_system = GoalSystem(llm)

    def init_planning_system(self, llm):
        """Initialize the planning system with an LLM instance.
        Called separately because LLM isn't available at Person creation time."""
        from ..planning.planning_system import PlanningSystem
        self.planning_system = PlanningSystem(llm)

    def init_inner_monologue(self, llm):
        """Initialize the inner monologue system with an LLM instance.
        Called separately because LLM isn't available at Person creation time."""
        from ..cognition.inner_monologue import InnerMonologueSystem
        self.inner_monologue = InnerMonologueSystem(llm)

    def init_social_cognition(self):
        """Initialize social cognition / theory-of-mind system."""
        from ..social.social_cognition import SocialCognitionSystem
        self.social_cognition = SocialCognitionSystem()

    def init_self_narrative(self):
        """Initialize self-narrative / identity system."""
        from ..identity.self_narrative import SelfNarrativeSystem
        self.self_narrative = SelfNarrativeSystem()

    def init_curiosity_system(self):
        """Initialize curiosity / exploration system."""
        from ..cognition.curiosity_system import CuriositySystem
        self.curiosity_system = CuriositySystem()

    def init_insight_system(self, llm):
        """Initialize the insight system with an LLM instance."""
        from ..insights.insight_system import InsightSystem
        self.insight_system = InsightSystem(llm)

    def init_social_interaction_tracker(self):
        """Initialize social interaction tracker."""
        from ..social.social_interaction_tracker import SocialInteractionTracker
        self.social_interaction_tracker = SocialInteractionTracker()


    def update_all_needs(self, now: datetime | None = None, skip_needs: tuple[str, ...] = ()):
        """Decay needs, emotions, lessons and goals by elapsed real time."""
        now = now or datetime.now()
        self.maslow_needs.update_all_needs(skip=skip_needs, now=now)
        self.emotion_system.update_all(now=now)
        hours = max(0.0, (now - self.last_decay_at).total_seconds() / 3600) if self.last_decay_at else 0.0
        if self.learning_system is not None:
            self.learning_system.decay_all_lessons(hours=hours)
        if self.goal_system is not None:
            self.goal_system.decay_all_goals(hours=hours)
        self.last_decay_at = now

    def suspend_until(self, now: datetime) -> None:
        """Move decay clocks past time when the heart was not running."""
        self.maslow_needs.last_comprehensive_update = now
        for need in self.maslow_needs.needs.values():
            need.last_updated = now
        self.emotion_system.last_update = now
        self.last_decay_at = now
    
    def get_needs_snapshot(self) -> Dict[str, float]:
        """Get current needs as a flat dict (for learning system)"""
        return {
            name: need.satisfaction 
            for name, need in self.maslow_needs.needs.items()
        }
    
    def get_emotions_snapshot(self) -> Dict[str, float]:
        """Get current emotions as a flat dict (for learning system)"""
        summary = self.emotion_system.get_emotional_state_summary()
        return summary.get("emotions", {})
    
    def add_conversation(self, outsider_name: str) -> Conversation:
        """Start a new conversation with an outsider"""
        if outsider_name not in self.conversations:
            self.conversations[outsider_name] = Conversation(outsider_name)
        return self.conversations[outsider_name]
    
    def receive_message(self, outsider_name: str, content: str, message_type: str = "text"):
        """Receive a message from an outsider"""
        conversation = self.add_conversation(outsider_name)
        conversation.add_message("outsider", content, message_type)
    
    def send_message(self, outsider_name: str, content: str, message_type: str = "text"):
        """Send a message to an outsider"""
        conversation = self.add_conversation(outsider_name)
        conversation.add_message("person", content, message_type)
    
    def get_conversation_history(self, outsider_name: str, count: int = None) -> List[Message]:
        """Get conversation history with a specific outsider"""
        if outsider_name not in self.conversations:
            return []
        
        conversation = self.conversations[outsider_name]
        if count is None:
            return conversation.messages
        return conversation.get_recent_messages(count)
    
    def get_all_conversations(self) -> Dict[str, Conversation]:
        """Get all conversations"""
        return self.conversations
    
    def holds_person_key(self, key: str) -> bool:
        """Whether a conversation, person model or insight state is already
        kept under ``key``: a new account must never be given such a key."""
        return (key in self.conversations
                or (self.social_cognition is not None and key in self.social_cognition.models)
                or (self.insight_system is not None and key in getattr(self.insight_system, "people", {}))
                or (self.social_interaction_tracker is not None and any(
                    i.person_name == key for i in list(self.social_interaction_tracker.interactions))))

    def get_conversation_summary(self, outsider_name: str) -> Dict[str, Any]:
        """Get a summary of conversation with a specific outsider"""
        if outsider_name not in self.conversations:
            return {"outsider_name": outsider_name, "message_count": 0, "last_interaction": None}
        
        conversation = self.conversations[outsider_name]
        return {
            "outsider_name": outsider_name,
            "message_count": len(conversation.messages),
            "last_interaction": conversation.last_interaction,
            "recent_messages": [{"sender": msg.sender, "content": msg.content, "timestamp": msg.timestamp} 
                               for msg in conversation.get_recent_messages(5)]
        }
    
    def get_communication_stats(self, partner: str | None = None) -> Dict[str, Any]:
        """How much she talks, told to ``partner`` (a person key).

        Nobody but ``partner`` is ever identified: no names, no keys, no
        per-person counts. Others are a count of people, and the total number
        of messages is given only when it cannot be pinned on one other
        person (with no partner, or with at least two others).
        """
        others = [conv for name, conv in self.conversations.items() if name != partner]
        stats: Dict[str, Any] = {
            "total_conversations": len(self.conversations),
            "other_people": len(others),
        }
        if partner is None or len(others) >= 2:
            stats["total_messages"] = sum(len(conv.messages) for conv in self.conversations.values())
        if partner is not None:
            mine = self.conversations.get(partner)
            stats["messages_with_you"] = len(mine.messages) if mine else 0
        return stats

    def describe_day(self, partner: str | None = None) -> str:
        """Her social day in the first person, told to ``partner``; nobody
        else is named."""
        if self.social_interaction_tracker is not None:
            return self.social_interaction_tracker.describe_day(partner=partner)
        return "I didn't really talk to anyone today."


    def get_current_state(self, partner: str | None = None):
        """A summary of her current state for a prompt built for ``partner``
        (a person key). Only that person is identified; everyone else is an
        anonymous count. Without a partner nobody is identified."""
        state = {"name": self.name}

        # Add Maslow needs state
        state["maslow_needs"] = self.maslow_needs.get_needs_summary()

        # Add emotional state
        state["emotions"] = self.emotion_system.get_emotional_state_summary()

        # Add communication state
        state["communication"] = self.get_communication_stats(partner)

        # Add learning state
        if self.learning_system is not None:
            state["learning"] = self.learning_system.get_learning_stats()

        # Add goal state
        if self.goal_system is not None:
            state["goals"] = self.goal_system.get_goal_stats()

        # Add planning state
        if self.planning_system is not None:
            state["planning"] = self.planning_system.get_planning_stats()

        # Add working memory state
        state["working_memory"] = self.working_memory.get_stats()

        # Add inner monologue state
        if self.inner_monologue is not None:
            state["inner_monologue"] = self.inner_monologue.get_stats()
        # Add social cognition state
        if self.social_cognition is not None:
            state["social_cognition"] = (
                self.social_cognition.get_stats(only=partner) if partner is not None
                else {"tracked_entities": len(self.social_cognition.models), "entities": {}}
            )
        # Add self narrative state
        if self.self_narrative is not None:
            state["self_narrative"] = self.self_narrative.get_stats()
        # Add curiosity state
        if self.curiosity_system is not None:
            state["curiosity"] = self.curiosity_system.get_stats()
        # Add social interaction tracker state
        if self.social_interaction_tracker is not None:
            state["social_interactions"] = self.social_interaction_tracker.get_stats(partner=partner)

        return state
    
    def serialize(self) -> str:
        """Serialize the full Person state to a JSON string."""
        data = {
            "name": self.name,
            "maslow_needs": self.maslow_needs.to_dict(),
            "emotion_system": self.emotion_system.to_dict(),
            "working_memory": self.working_memory.to_dict(),
        }
        if self.learning_system is not None:
            data["learning_system"] = self.learning_system.to_dict()
        if self.goal_system is not None:
            data["goal_system"] = self.goal_system.to_dict()
        if self.planning_system is not None:
            data["planning_system"] = self.planning_system.to_dict()
        if self.inner_monologue is not None:
            data["inner_monologue"] = self.inner_monologue.to_dict()
        if self.social_cognition is not None:
            data["social_cognition"] = self.social_cognition.to_dict()
        if self.self_narrative is not None:
            data["self_narrative"] = self.self_narrative.to_dict()
        if self.curiosity_system is not None:
            data["curiosity_system"] = self.curiosity_system.to_dict()
        if self.insight_system is not None:
            data["insight_system"] = self.insight_system.to_dict()
        if self.social_interaction_tracker is not None:
            data["social_interaction_tracker"] = self.social_interaction_tracker.to_dict()
        data["last_visit_time"] = self.last_visit_time.isoformat() if self.last_visit_time else None
        data["last_decay_at"] = self.last_decay_at.isoformat() if self.last_decay_at else None
        data["conversations"] = {
            name: {
                "outsider_name": conv.outsider_name,
                "last_interaction": conv.last_interaction.isoformat() if conv.last_interaction else None,
                "messages": [
                    {
                        "timestamp": m.timestamp.isoformat() if m.timestamp else None,
                        "sender": m.sender,
                        "content": m.content,
                        "message_type": m.message_type,
                    }
                    for m in conv.messages
                ],
            }
            for name, conv in self.conversations.items()
        }
        return json.dumps(data)

    @classmethod
    def deserialize(cls, json_str: str, llm=None) -> "Person":
        """Reconstruct a Person from a JSON string.

        Args:
            json_str: JSON produced by serialize().
            llm: LLM instance needed by learning/goal/planning systems.
                 If None those systems stay uninitialised.
        """
        data = json.loads(json_str)
        person = cls.__new__(cls)
        person.name = data.get("name", "Jenbina")
        person.maslow_needs = MaslowNeedsSystem.from_dict(data["maslow_needs"])
        person.emotion_system = EmotionSystem.from_dict(data["emotion_system"])
        person.working_memory = WorkingMemorySystem.from_dict(data.get("working_memory", {}))
        person.conversations = {}
        for name, conv_data in data.get("conversations", {}).items():
            conv = Conversation(outsider_name=conv_data.get("outsider_name", name))
            li = conv_data.get("last_interaction")
            if li:
                conv.last_interaction = datetime.fromisoformat(li)
            for m in conv_data.get("messages", []):
                ts = m.get("timestamp")
                conv.messages.append(
                    Message(
                        timestamp=datetime.fromisoformat(ts) if ts else datetime.now(),
                        sender=m.get("sender", ""),
                        content=m.get("content", ""),
                        message_type=m.get("message_type", "text"),
                    )
                )
            person.conversations[name] = conv

        # LLM-dependent systems
        if "learning_system" in data and llm is not None:
            from ..learning.learning_system import LearningSystem
            person.learning_system = LearningSystem.from_dict(data["learning_system"], llm)
        else:
            person.learning_system = None

        if "goal_system" in data and llm is not None:
            from ..goals.goal_system import GoalSystem
            person.goal_system = GoalSystem.from_dict(data["goal_system"], llm)
        else:
            person.goal_system = None

        if "planning_system" in data and llm is not None:
            from ..planning.planning_system import PlanningSystem
            person.planning_system = PlanningSystem.from_dict(data["planning_system"], llm)
        else:
            person.planning_system = None

        if "inner_monologue" in data and llm is not None:
            from ..cognition.inner_monologue import InnerMonologueSystem
            person.inner_monologue = InnerMonologueSystem.from_dict(data["inner_monologue"], llm)
        else:
            person.inner_monologue = None

        if "social_cognition" in data:
            from ..social.social_cognition import SocialCognitionSystem
            person.social_cognition = SocialCognitionSystem.from_dict(data["social_cognition"])
        else:
            person.social_cognition = None

        if "self_narrative" in data:
            from ..identity.self_narrative import SelfNarrativeSystem
            person.self_narrative = SelfNarrativeSystem.from_dict(data["self_narrative"])
        else:
            person.self_narrative = None

        if "curiosity_system" in data:
            from ..cognition.curiosity_system import CuriositySystem
            person.curiosity_system = CuriositySystem.from_dict(data["curiosity_system"])
        else:
            person.curiosity_system = None

        if "insight_system" in data and llm is not None:
            from ..insights.insight_system import InsightSystem
            person.insight_system = InsightSystem.from_dict(data["insight_system"], llm)
        else:
            person.insight_system = None

        if "social_interaction_tracker" in data:
            from ..social.social_interaction_tracker import SocialInteractionTracker
            person.social_interaction_tracker = SocialInteractionTracker.from_dict(data["social_interaction_tracker"])
        else:
            person.social_interaction_tracker = None


        lvt = data.get("last_visit_time")
        person.last_visit_time = datetime.fromisoformat(lvt) if lvt else None
        last_decay = data.get("last_decay_at")
        person.last_decay_at = datetime.fromisoformat(last_decay) if last_decay else None

        return person

    def __str__(self):
        comm_stats = self.get_communication_stats()
        maslow_summary = self.maslow_needs.get_needs_summary()
        dominant = self.emotion_system.get_dominant_emotions(2)
        emotions_str = ", ".join(f"{d['name']}:{d['intensity']}" for d in dominant)
        return f"Person(name={self.name}, maslow_stage={maslow_summary['stage_name']}, emotions=[{emotions_str}], conversations={comm_stats['total_conversations']}, messages={comm_stats['total_messages']})"
