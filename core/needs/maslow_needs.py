from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import random
import json
from enum import Enum
from langchain.prompts import PromptTemplate


# ---------------------------------------------------------------------------
# Real stakes: what going without costs her body. A being whose physiological
# needs never stay critical is untouched by every rule below.
# ---------------------------------------------------------------------------

# Hours a physiological need may stay critical before it starts costing health.
DEPRIVATION_GRACE_HOURS = 2.0
# Extra health lost per hour, per deprived need, as soon as its grace runs out.
DEPRIVATION_DRAIN_PER_HOUR = 1.0
# How much that rate grows (per hour) for every further hour the need stays critical.
DEPRIVATION_DRAIN_RAMP_PER_HOUR = 0.1
# The most health one deprived need can cost in an hour.
DEPRIVATION_DRAIN_MAX_PER_HOUR = 3.0
# Health regained per hour, once nothing is critical, until the deprivation cost is repaid.
HEALTH_RECOVERY_PER_HOUR = 2.0
# Health never falls below this: she becomes very weak, she does not die.
HEALTH_FLOOR = 5.0
# Gains to needs above the safety level are multiplied by this while her health is critical.
WEAK_GROWTH_FACTOR = 0.5
# Hours with her sleep need at zero after which she collapses into sleep.
COLLAPSE_AFTER_HOURS = 2.0

# Body conditions reported on her timeline when they start and end.
DEPRIVED, WEAK = "deprived", "weak"

# How her body state line names each physiological need that has gone critical.
_DEPRIVATION_WORDS = {
    "hunger": "badly hungry",
    "thirst": "badly thirsty",
    "sleep": "badly short of sleep",
    "shelter": "without proper shelter",
}


def _drain_between(start: float, end: float) -> float:
    """Health a single deprived need costs between ``start`` and ``end`` hours past its grace."""
    if end <= start:
        return 0.0
    # The rate climbs linearly until it reaches its cap at ``knee`` hours past grace.
    knee = (DEPRIVATION_DRAIN_MAX_PER_HOUR - DEPRIVATION_DRAIN_PER_HOUR) / DEPRIVATION_DRAIN_RAMP_PER_HOUR

    def integral(t: float) -> float:
        ramp = min(t, knee)
        cost = DEPRIVATION_DRAIN_PER_HOUR * ramp + DEPRIVATION_DRAIN_RAMP_PER_HOUR * ramp * ramp / 2
        return cost + DEPRIVATION_DRAIN_MAX_PER_HOUR * max(0.0, t - knee)

    return integral(end) - integral(start)


def _hours_text(hours: float) -> str:
    whole = int(round(hours))
    if whole < 1:
        return "less than an hour"
    return "1 hour" if whole == 1 else f"{whole} hours"


class NeedLevel(Enum):
    """Maslow's hierarchy levels"""
    PHYSIOLOGICAL = 1
    SAFETY = 2
    SOCIAL = 3
    ESTEEM = 4
    SELF_ACTUALIZATION = 5


class NeedCategory(Enum):
    """Categories within each need level"""
    # Physiological needs
    FOOD = "food"
    WATER = "water"
    SLEEP = "sleep"
    SHELTER = "shelter"
    CLOTHING = "clothing"
    HEALTH = "health"
    
    # Safety needs
    SECURITY = "security"
    STABILITY = "stability"
    PROTECTION = "protection"
    ORDER = "order"
    LAW = "law"
    FREEDOM_FROM_FEAR = "freedom_from_fear"
    
    # Social needs
    FRIENDSHIP = "friendship"
    LOVE = "love"
    BELONGING = "belonging"
    FAMILY = "family"
    INTIMACY = "intimacy"
    SOCIAL_CONNECTION = "social_connection"
    
    # Esteem needs
    SELF_ESTEEM = "self_esteem"
    CONFIDENCE = "confidence"
    ACHIEVEMENT = "achievement"
    RESPECT = "respect"
    RECOGNITION = "recognition"
    INDEPENDENCE = "independence"
    
    # Self-actualization needs
    PERSONAL_GROWTH = "personal_growth"
    CREATIVITY = "creativity"
    PURPOSE = "purpose"
    MEANING = "meaning"
    POTENTIAL = "potential"
    TRANSCENDENCE = "transcendence"


@dataclass
class MaslowNeed:
    """Represents a single need in Maslow's hierarchy"""
    name: str
    category: NeedCategory
    level: NeedLevel
    satisfaction: float = 100.0  # 0-100 scale
    decay_rate: float = 10.0  # How much satisfaction decreases per update
    importance: float = 1.0  # Relative importance within the level (0-1)
    last_updated: datetime = field(default_factory=datetime.now)
    growth_rate: float = 0.0  # How much satisfaction can grow beyond 100 (for self-actualization)
    max_satisfaction: float = 100.0  # Maximum possible satisfaction
    
    def update(self, time_delta: timedelta = None, now: datetime | None = None) -> float:
        """Update need satisfaction over time.

        Returns the decay drawn for the interval, before the floor at zero
        cuts it: how fast the need actually fell (see ``_advance_body``)."""
        if time_delta is None:
            time_delta = timedelta(minutes=1)  # Default 1 minute update
        
        # Calculate decay based on time passed
        hours_passed = max(0.0, time_delta.total_seconds() / 3600)
        decay_amount = self.decay_rate * hours_passed * random.uniform(0.8, 1.2)
        
        # Apply decay
        self.satisfaction = max(0, self.satisfaction - decay_amount)
        self.last_updated = now or datetime.now()
        
        # For self-actualization needs, allow growth beyond 100
        if self.level == NeedLevel.SELF_ACTUALIZATION and self.satisfaction < self.max_satisfaction:
            growth_amount = self.growth_rate * hours_passed * random.uniform(0.5, 1.5)
            self.satisfaction = min(self.max_satisfaction, self.satisfaction + growth_amount)
        return decay_amount
    
    def satisfy(self, amount: float, source: str = "unknown"):
        """Increase satisfaction by given amount"""
        old_satisfaction = self.satisfaction
        
        # For self-actualization, allow growth beyond 100
        if self.level == NeedLevel.SELF_ACTUALIZATION:
            self.satisfaction = min(self.max_satisfaction, self.satisfaction + amount)
        else:
            self.satisfaction = min(100, self.satisfaction + amount)
        
        self.last_updated = datetime.now()
        return self.satisfaction - old_satisfaction  # Return actual amount satisfied
    
    def threshold_critical(self) -> float:
        """The satisfaction below which this need is critical."""
        if self.level == NeedLevel.PHYSIOLOGICAL:
            return 20
        elif self.level == NeedLevel.SAFETY:
            return 30
        else:
            return 40

    def is_critical(self) -> bool:
        """Check if need is critically low"""
        return self.satisfaction < self.threshold_critical()
    
    def is_low(self) -> bool:
        """Check if need is low"""
        if self.level == NeedLevel.PHYSIOLOGICAL:
            return self.satisfaction < 50
        elif self.level == NeedLevel.SAFETY:
            return self.satisfaction < 60
        else:
            return self.satisfaction < 70
    
    def is_met(self) -> bool:
        """Check if need is adequately met"""
        return self.satisfaction >= 70
    
    def get_priority_score(self) -> float:
        """Calculate priority score based on level, satisfaction, and importance"""
        # Lower levels have higher priority
        level_priority = 6 - self.level.value  # 5 for physiological, 1 for self-actualization
        
        # Lower satisfaction increases priority
        satisfaction_priority = (100 - self.satisfaction) / 100
        
        # Combine with importance
        return level_priority * satisfaction_priority * self.importance


@dataclass
class MaslowNeedsSystem:
    """Complete Maslow's hierarchy of needs system"""
    needs: Dict[str, MaslowNeed] = field(default_factory=dict)
    personality_traits: Dict[str, float] = field(default_factory=dict)
    growth_stage: int = 1  # Current stage of personal development (1-5)
    last_comprehensive_update: datetime = field(default_factory=datetime.now)
    # Hours each physiological need has been continuously critical, by need name.
    deprivation_hours: Dict[str, float] = field(default_factory=dict)
    # Hours her sleep need has been continuously at zero.
    sleep_empty_hours: float = 0.0
    # Health taken by deprivation and not yet regained.
    health_debt: float = 0.0
    # Body conditions already put on her timeline (see take_body_changes).
    reported_conditions: List[str] = field(default_factory=list)

    def __post_init__(self):
        """Initialize all needs in Maslow's hierarchy"""
        if not self.needs:
            self._initialize_all_needs()
    
    def _initialize_all_needs(self):
        """Initialize all needs across all five levels"""
        
        # Physiological Needs (Level 1)
        self.needs.update({
            'hunger': MaslowNeed('hunger', NeedCategory.FOOD, NeedLevel.PHYSIOLOGICAL, 
                               satisfaction=100.0, decay_rate=8.0, importance=1.0),
            'thirst': MaslowNeed('thirst', NeedCategory.WATER, NeedLevel.PHYSIOLOGICAL, 
                               satisfaction=100.0, decay_rate=6.0, importance=1.0),
            'sleep': MaslowNeed('sleep', NeedCategory.SLEEP, NeedLevel.PHYSIOLOGICAL, 
                              satisfaction=100.0, decay_rate=4.0, importance=1.0),
            'shelter': MaslowNeed('shelter', NeedCategory.SHELTER, NeedLevel.PHYSIOLOGICAL, 
                                satisfaction=100.0, decay_rate=1.0, importance=0.8),
            'health': MaslowNeed('health', NeedCategory.HEALTH, NeedLevel.PHYSIOLOGICAL, 
                               satisfaction=100.0, decay_rate=2.0, importance=0.9),
        })
        
        # Safety Needs (Level 2)
        self.needs.update({
            'security': MaslowNeed('security', NeedCategory.SECURITY, NeedLevel.SAFETY, 
                                 satisfaction=100.0, decay_rate=3.0, importance=0.9),
            'stability': MaslowNeed('stability', NeedCategory.STABILITY, NeedLevel.SAFETY, 
                                  satisfaction=100.0, decay_rate=2.0, importance=0.8),
            'protection': MaslowNeed('protection', NeedCategory.PROTECTION, NeedLevel.SAFETY, 
                                   satisfaction=100.0, decay_rate=2.5, importance=0.9),
            'order': MaslowNeed('order', NeedCategory.ORDER, NeedLevel.SAFETY, 
                              satisfaction=100.0, decay_rate=1.5, importance=0.7),
        })
        
        # Social Needs (Level 3)
        self.needs.update({
            'friendship': MaslowNeed('friendship', NeedCategory.FRIENDSHIP, NeedLevel.SOCIAL, 
                                   satisfaction=70.0, decay_rate=2.0, importance=0.8),
            'love': MaslowNeed('love', NeedCategory.LOVE, NeedLevel.SOCIAL, 
                             satisfaction=60.0, decay_rate=1.5, importance=0.9),
            'belonging': MaslowNeed('belonging', NeedCategory.BELONGING, NeedLevel.SOCIAL, 
                                  satisfaction=65.0, decay_rate=1.8, importance=0.8),
            'social_connection': MaslowNeed('social_connection', NeedCategory.SOCIAL_CONNECTION, 
                                          NeedLevel.SOCIAL, satisfaction=75.0, decay_rate=2.2, importance=0.7),
        })
        
        # Esteem Needs (Level 4)
        self.needs.update({
            'self_esteem': MaslowNeed('self_esteem', NeedCategory.SELF_ESTEEM, NeedLevel.ESTEEM, 
                                    satisfaction=50.0, decay_rate=1.0, importance=0.8),
            'confidence': MaslowNeed('confidence', NeedCategory.CONFIDENCE, NeedLevel.ESTEEM, 
                                   satisfaction=45.0, decay_rate=1.2, importance=0.9),
            'achievement': MaslowNeed('achievement', NeedCategory.ACHIEVEMENT, NeedLevel.ESTEEM, 
                                    satisfaction=40.0, decay_rate=0.8, importance=0.8),
            'respect': MaslowNeed('respect', NeedCategory.RESPECT, NeedLevel.ESTEEM, 
                                satisfaction=55.0, decay_rate=1.0, importance=0.7),
        })
        
        # Self-Actualization Needs (Level 5)
        self.needs.update({
            'personal_growth': MaslowNeed('personal_growth', NeedCategory.PERSONAL_GROWTH, 
                                        NeedLevel.SELF_ACTUALIZATION, satisfaction=30.0, 
                                        decay_rate=0.5, importance=0.9, growth_rate=0.2, max_satisfaction=150.0),
            'creativity': MaslowNeed('creativity', NeedCategory.CREATIVITY, 
                                   NeedLevel.SELF_ACTUALIZATION, satisfaction=25.0, 
                                   decay_rate=0.6, importance=0.8, growth_rate=0.3, max_satisfaction=150.0),
            'purpose': MaslowNeed('purpose', NeedCategory.PURPOSE, 
                                NeedLevel.SELF_ACTUALIZATION, satisfaction=20.0, 
                                decay_rate=0.3, importance=1.0, growth_rate=0.1, max_satisfaction=200.0),
            'meaning': MaslowNeed('meaning', NeedCategory.MEANING, 
                                NeedLevel.SELF_ACTUALIZATION, satisfaction=15.0, 
                                decay_rate=0.4, importance=0.9, growth_rate=0.15, max_satisfaction=180.0),
        })
    
    def update_all_needs(
        self, time_delta: timedelta = None, skip: tuple[str, ...] = (),
        now: datetime | None = None,
    ):
        """Update all needs based on time passed"""
        now = now or datetime.now()
        if time_delta is None:
            time_delta = now - self.last_comprehensive_update

        before = {name: need.satisfaction for name, need in self.needs.items()}
        decayed = {}
        for name, need in self.needs.items():
            if name not in skip:
                decayed[name] = need.update(time_delta, now=now)
            else:
                need.last_updated = now

        self._advance_body(max(0.0, time_delta.total_seconds() / 3600), before, skip, decayed)
        self.last_comprehensive_update = max(self.last_comprehensive_update, now)
        self._update_growth_stage()

    # -- real stakes ---------------------------------------------------------

    def _advance_body(self, hours: float, before: Dict[str, float], skip: tuple[str, ...],
                      decayed: Optional[Dict[str, float]] = None) -> None:
        """Advance the deprivation clocks by ``hours`` and let them cost or return health.

        ``before`` holds each need's value at the start of the interval (after
        whatever she did since the last update) and ``decayed`` how much the
        clock actually took from it over the interval (``MaslowNeed.update``).
        A need the clock decays is critical for the part of the interval after
        it crossed its threshold, at the rate it actually fell. A clock only
        runs on while the need stayed below its threshold: one that was above
        it at the start of the interval (an action lifted it) starts again from
        zero. A need the clock skips (one a real world's body owns) is judged by
        the value it has now, as that body reported it.
        """
        decayed = decayed or {}
        previous = dict(self.deprivation_hours)
        started = {}       # the hours each clock had at the start of this interval
        for name, need in self.needs.items():
            if need.level != NeedLevel.PHYSIOLOGICAL:
                continue
            if not need.is_critical():
                self.deprivation_hours.pop(name, None)
                continue
            threshold = need.threshold_critical()
            start = before.get(name, need.satisfaction)
            started[name] = previous.get(name, 0.0) if start < threshold else 0.0
            self.deprivation_hours[name] = started[name] + self._hours_below(
                need, start, threshold, hours, name in skip, decayed.get(name))
        sleep = self.needs.get("sleep")
        if sleep is not None and sleep.satisfaction <= 0:
            start = before.get("sleep", 0.0)
            so_far = self.sleep_empty_hours if start <= 0 else 0.0
            self.sleep_empty_hours = so_far + self._hours_below(
                sleep, start, 0.0, hours, "sleep" in skip, decayed.get("sleep"), inclusive=True)
        else:
            self.sleep_empty_hours = 0.0

        health = self.needs.get("health")
        if health is None or "health" in skip:
            return
        drain = sum(
            _drain_between(max(0.0, started.get(name, 0.0) - DEPRIVATION_GRACE_HOURS),
                           max(0.0, critical_for - DEPRIVATION_GRACE_HOURS))
            for name, critical_for in self.deprivation_hours.items() if name != "health"
        )
        if drain > 0:
            taken = max(0.0, min(drain, health.satisfaction - HEALTH_FLOOR))
            health.satisfaction -= taken
            self.health_debt += taken
        elif self.health_debt > 0 and not self.deprived_needs(include_grace=True):
            regained = min(self.health_debt, HEALTH_RECOVERY_PER_HOUR * hours, 100.0 - health.satisfaction)
            health.satisfaction += max(0.0, regained)
            # Once nothing is critical the debt is settled at this rate, even if health is full.
            self.health_debt = max(0.0, self.health_debt - HEALTH_RECOVERY_PER_HOUR * hours)
        # Neither deprivation nor the ordinary decay takes her below the floor.
        health.satisfaction = max(HEALTH_FLOOR, health.satisfaction)

    @staticmethod
    def _hours_below(need: 'MaslowNeed', start: float, threshold: float, hours: float,
                     body_owned: bool, decayed: Optional[float] = None,
                     inclusive: bool = False) -> float:
        """The part of ``hours`` the need spent below ``threshold`` (at it, if ``inclusive``).

        It fell from ``start`` by ``decayed`` over the interval (the decay
        actually drawn, which the floor at zero may have cut short), at an
        even pace; without ``decayed`` the drop from ``start`` to its value
        now is used.
        """
        was_below = start <= threshold if inclusive else start < threshold
        if body_owned or was_below:
            return hours
        fell = decayed if decayed is not None else start - need.satisfaction
        if fell <= 0 or hours <= 0:
            return hours
        return max(0.0, hours * (1.0 - (start - threshold) / fell))

    def deprived_needs(self, include_grace: bool = False) -> List[str]:
        """Physiological needs (other than health) that are critical; by default
        only those past their grace, which are costing her health."""
        grace = 0.0 if include_grace else DEPRIVATION_GRACE_HOURS
        return [name for name, hours in self.deprivation_hours.items()
                if name != "health" and name in self.needs and self.needs[name].is_critical()
                and (hours > grace or include_grace)]

    @property
    def is_weak(self) -> bool:
        """Her health is critical: the body is failing."""
        health = self.needs.get("health")
        return health is not None and health.is_critical()

    @property
    def growth_factor(self) -> float:
        """What gains to needs above the safety level are multiplied by now."""
        return WEAK_GROWTH_FACTOR if self.is_weak else 1.0

    @property
    def collapsed(self) -> bool:
        """She has had no sleep left for long enough that her body takes over."""
        return self.sleep_empty_hours >= COLLAPSE_AFTER_HOURS

    def body_conditions(self) -> List[str]:
        conditions = []
        if self.deprived_needs():
            conditions.append(DEPRIVED)
        if self.is_weak:
            conditions.append(WEAK)
        return conditions

    def take_body_changes(self) -> List[tuple]:
        """``(condition, started)`` for every condition that began or ended since
        the last call; remembers what was reported so each change is told once."""
        now, before = set(self.body_conditions()), set(self.reported_conditions)
        changes = [(c, True) for c in sorted(now - before)] + [(c, False) for c in sorted(before - now)]
        self.reported_conditions = sorted(now)
        return changes

    def body_state_line(self) -> str:
        """One plain first-person line about her body when it is in trouble, else ``""``."""
        parts = [
            f"{_DEPRIVATION_WORDS.get(name, 'without ' + name)} for {_hours_text(self.deprivation_hours[name])}"
            for name in self.needs
            if name in self.deprivation_hours and name in self.deprived_needs(include_grace=True)
        ]
        sentences = []
        if parts:
            listed = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
            sentences.append(f"I have been {listed}.")
            if self.deprived_needs():
                sentences.append("It is wearing down my health.")
        if self.is_weak:
            sentences.append("I feel weak; my body is failing and nothing else grows well until I recover.")
        if self.collapsed:
            sentences.append("I cannot stay awake any longer.")
        return ("My body: " + " ".join(sentences)) if sentences else ""

    def _update_growth_stage(self):
        """Update the current growth stage based on need satisfaction"""
        # Calculate average satisfaction for each level
        level_satisfactions = {}
        for level in NeedLevel:
            level_needs = [need for need in self.needs.values() if need.level == level]
            if level_needs:
                avg_satisfaction = sum(need.satisfaction for need in level_needs) / len(level_needs)
                level_satisfactions[level] = avg_satisfaction
        
        # The stage is the first level whose needs are not met: the one being
        # worked on. It falls back whenever a lower level collapses.
        if level_satisfactions.get(NeedLevel.PHYSIOLOGICAL, 0) < 70:
            self.growth_stage = 1  # Survival Mode
        elif level_satisfactions.get(NeedLevel.SAFETY, 0) < 70:
            self.growth_stage = 2  # Safety Seeking
        elif level_satisfactions.get(NeedLevel.SOCIAL, 0) < 60:
            self.growth_stage = 3  # Social Connection
        elif level_satisfactions.get(NeedLevel.ESTEEM, 0) < 50:
            self.growth_stage = 4  # Achievement & Recognition
        else:
            self.growth_stage = 5  # Self-Actualization
    
    def satisfy_need(self, need_name: str, amount: float, source: str = "unknown") -> float:
        """Satisfy a specific need"""
        if need_name not in self.needs:
            raise ValueError(f"Unknown need: {need_name}")

        need = self.needs[need_name]
        if amount > 0 and need.level.value > NeedLevel.SAFETY.value:
            # Higher needs barely grow while the body is failing.
            amount *= self.growth_factor
        return need.satisfy(amount, source)
    
    def get_need_satisfaction(self, need_name: str) -> float:
        """Get satisfaction level for a specific need"""
        return self.needs.get(need_name, MaslowNeed(need_name, NeedCategory.FOOD, NeedLevel.PHYSIOLOGICAL, 0.0)).satisfaction
    
    def get_level_satisfaction(self, level: NeedLevel) -> float:
        """Get average satisfaction for a specific level"""
        level_needs = [need for need in self.needs.values() if need.level == level]
        if not level_needs:
            return 0.0
        return sum(need.satisfaction for need in level_needs) / len(level_needs)
    
    def get_overall_satisfaction(self) -> float:
        """Calculate weighted overall satisfaction across all levels"""
        if not self.needs:
            return 0.0
        
        # Weight by level importance (lower levels more important)
        total_weighted_satisfaction = 0
        total_weight = 0
        
        for need in self.needs.values():
            weight = (6 - need.level.value) * need.importance  # Higher weight for lower levels
            total_weighted_satisfaction += need.satisfaction * weight
            total_weight += weight
        
        return total_weighted_satisfaction / total_weight if total_weight > 0 else 0
    
    def get_critical_needs(self) -> List[str]:
        """Get list of needs that are critically low, prioritized by level"""
        critical_needs = [need for need in self.needs.values() if need.is_critical()]
        critical_needs.sort(key=lambda x: x.get_priority_score(), reverse=True)
        return [need.name for need in critical_needs]
    
    def get_low_needs(self) -> List[str]:
        """Get list of needs that are low, prioritized by level"""
        low_needs = [need for need in self.needs.values() if need.is_low()]
        low_needs.sort(key=lambda x: x.get_priority_score(), reverse=True)
        return [need.name for need in low_needs]
    
    def get_priority_needs(self, top_k: int = 5) -> List[Dict[str, Any]]:
        """Get the most urgent needs to address"""
        all_needs = list(self.needs.values())
        all_needs.sort(key=lambda x: x.get_priority_score(), reverse=True)
        
        priority_needs = []
        for need in all_needs[:top_k]:
            priority_needs.append({
                'name': need.name,
                'category': need.category.value,
                'level': need.level.value,
                'satisfaction': need.satisfaction,
                'priority_score': need.get_priority_score(),
                'is_critical': need.is_critical(),
                'is_low': need.is_low()
            })
        
        return priority_needs
    
    def get_growth_insights(self) -> Dict[str, Any]:
        """Get insights about personal growth and development"""
        insights = {
            'current_stage': self.growth_stage,
            'stage_name': self._get_stage_name(self.growth_stage),
            'level_satisfactions': {},
            'next_priorities': [],
            'growth_opportunities': []
        }
        
        # Level satisfactions
        for level in NeedLevel:
            insights['level_satisfactions'][level.name] = self.get_level_satisfaction(level)
        
        # Next priorities
        insights['next_priorities'] = self.get_priority_needs(3)
        
        # Growth opportunities (needs that can grow beyond 100)
        growth_needs = [need for need in self.needs.values() 
                       if need.level == NeedLevel.SELF_ACTUALIZATION and need.satisfaction < need.max_satisfaction]
        insights['growth_opportunities'] = [
            {
                'name': need.name,
                'current': need.satisfaction,
                'potential': need.max_satisfaction,
                'growth_room': need.max_satisfaction - need.satisfaction
            }
            for need in growth_needs
        ]
        
        return insights
    
    def _get_stage_name(self, stage: int) -> str:
        """Get human-readable name for growth stage"""
        stage_names = {
            1: "Survival Mode",
            2: "Safety Seeking",
            3: "Social Connection",
            4: "Achievement & Recognition",
            5: "Self-Actualization"
        }
        return stage_names.get(stage, "Unknown Stage")
    
    def add_need(self, name: str, category: NeedCategory, level: NeedLevel, 
                initial_satisfaction: float = 100.0, decay_rate: float = 10.0, 
                importance: float = 1.0, growth_rate: float = 0.0, max_satisfaction: float = 100.0):
        """Add a new need to the system"""
        self.needs[name] = MaslowNeed(
            name=name,
            category=category,
            level=level,
            satisfaction=initial_satisfaction,
            decay_rate=decay_rate,
            importance=importance,
            growth_rate=growth_rate,
            max_satisfaction=max_satisfaction
        )
    
    def remove_need(self, name: str):
        """Remove a need from the system"""
        if name in self.needs:
            del self.needs[name]
    
    def get_needs_summary(self) -> Dict[str, Any]:
        """Get a comprehensive summary of all needs"""
        summary = {
            'overall_satisfaction': self.get_overall_satisfaction(),
            'growth_stage': self.growth_stage,
            'stage_name': self._get_stage_name(self.growth_stage),
            'critical_needs_count': len(self.get_critical_needs()),
            'low_needs_count': len(self.get_low_needs()),
            'level_summaries': {},
            'priority_needs': self.get_priority_needs(5)
        }
        
        # Summarize each level
        for level in NeedLevel:
            level_needs = [need for need in self.needs.values() if need.level == level]
            if level_needs:
                summary['level_summaries'][level.name] = {
                    'average_satisfaction': sum(need.satisfaction for need in level_needs) / len(level_needs),
                    'need_count': len(level_needs),
                    'critical_count': len([need for need in level_needs if need.is_critical()]),
                    'low_count': len([need for need in level_needs if need.is_low()])
                }
        
        return summary
    
    def __str__(self):
        """String representation of the needs system"""
        summary = self.get_needs_summary()
        needs_str = ", ".join([f"{name}: {need.satisfaction:.1f}" for name, need in self.needs.items()])
        return f"MaslowNeeds(stage: {summary['stage_name']}, overall: {summary['overall_satisfaction']:.1f}%, {needs_str})"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'needs': {name: {
                'name': need.name,
                'category': need.category.value,
                'level': need.level.value,
                'satisfaction': need.satisfaction,
                'decay_rate': need.decay_rate,
                'importance': need.importance,
                'growth_rate': need.growth_rate,
                'max_satisfaction': need.max_satisfaction,
                'last_updated': need.last_updated.isoformat()
            } for name, need in self.needs.items()},
            'growth_stage': self.growth_stage,
            'last_comprehensive_update': self.last_comprehensive_update.isoformat(),
            'personality_traits': self.personality_traits,
            'deprivation_hours': dict(self.deprivation_hours),
            'sleep_empty_hours': self.sleep_empty_hours,
            'health_debt': self.health_debt,
            'reported_conditions': list(self.reported_conditions),
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'MaslowNeedsSystem':
        """Create from dictionary"""
        system = cls()
        system.growth_stage = data.get('growth_stage', 1)
        system.last_comprehensive_update = datetime.fromisoformat(data.get('last_comprehensive_update', datetime.now().isoformat()))
        system.personality_traits = data.get('personality_traits', {})
        # Saved before real stakes existed: no deprivation, nothing owed, nothing reported.
        hours = data.get('deprivation_hours')
        if isinstance(hours, dict):
            system.deprivation_hours = {
                str(name): float(value) for name, value in hours.items()
                if isinstance(value, (int, float)) and value >= 0
            }
        for name in ('sleep_empty_hours', 'health_debt'):
            value = data.get(name)
            if isinstance(value, (int, float)) and value >= 0:
                setattr(system, name, float(value))
        reported = data.get('reported_conditions')
        if isinstance(reported, list):
            system.reported_conditions = [c for c in reported if c in (DEPRIVED, WEAK)]

        # Reconstruct needs
        for name, need_data in data.get('needs', {}).items():
            need = MaslowNeed(
                name=need_data['name'],
                category=NeedCategory(need_data['category']),
                level=NeedLevel(need_data['level']),
                satisfaction=need_data['satisfaction'],
                decay_rate=need_data['decay_rate'],
                importance=need_data['importance'],
                growth_rate=need_data.get('growth_rate', 0.0),
                max_satisfaction=need_data.get('max_satisfaction', 100.0),
                last_updated=datetime.fromisoformat(need_data['last_updated'])
            )
            system.needs[name] = need
        
        return system


# Backward compatibility classes and functions
@dataclass
class Need:
    """Legacy Need class for backward compatibility"""
    name: str
    satisfaction: float = 100.0
    decay_rate: float = 10.0
    
    def update(self):
        """Decrease satisfaction over time"""
        self.satisfaction = max(0, self.satisfaction - random.uniform(0.5 * self.decay_rate, 1.5 * self.decay_rate))
        
    def satisfy(self, amount: float):
        """Increase satisfaction by given amount"""
        self.satisfaction = min(100, self.satisfaction + amount)
        
    def is_critical(self) -> bool:
        """Check if need is critically low (below 20)"""
        return self.satisfaction < 20
        
    def is_low(self) -> bool:
        """Check if need is low (below 50)"""
        return self.satisfaction < 50


class BasicNeeds:
    """Legacy BasicNeeds class for backward compatibility - now wraps MaslowNeedsSystem"""
    
    def __init__(self):
        self.maslow_system = MaslowNeedsSystem()
        # Map legacy need names to Maslow needs
        self.legacy_mapping = {
            'hunger': 'hunger',
            'sleep': 'sleep', 
            'safety': 'security'
        }
    
    @property
    def needs(self):
        """Legacy needs property that maps to Maslow needs"""
        legacy_needs = {}
        for legacy_name, maslow_name in self.legacy_mapping.items():
            if maslow_name in self.maslow_system.needs:
                maslow_need = self.maslow_system.needs[maslow_name]
                legacy_needs[legacy_name] = Need(
                    name=legacy_name,
                    satisfaction=maslow_need.satisfaction,
                    decay_rate=maslow_need.decay_rate
                )
        return legacy_needs
    
    def update_needs(self):
        """Update all needs (decrease satisfaction over time)"""
        self.maslow_system.update_all_needs()
    
    def satisfy_need(self, need_name: str, amount: float):
        """Satisfy a specific need"""
        if need_name in self.legacy_mapping:
            maslow_name = self.legacy_mapping[need_name]
            self.maslow_system.satisfy_need(maslow_name, amount)
        else:
            raise ValueError(f"Unknown need: {need_name}")
    
    def get_need_satisfaction(self, need_name: str) -> float:
        """Get satisfaction level for a specific need"""
        if need_name in self.legacy_mapping:
            maslow_name = self.legacy_mapping[need_name]
            return self.maslow_system.get_need_satisfaction(maslow_name)
        return 0.0
    
    def get_overall_satisfaction(self) -> float:
        """Calculate overall satisfaction percentage across all needs"""
        return self.maslow_system.get_overall_satisfaction()
    
    def get_critical_needs(self) -> list:
        """Get list of needs that are critically low"""
        return [need.name for need in self.needs.values() if need.is_critical()]
    
    def get_low_needs(self) -> list:
        """Get list of needs that are low"""
        return [need.name for need in self.needs.values() if need.is_low()]
    
    def add_need(self, name: str, initial_satisfaction: float = 100.0, decay_rate: float = 10.0):
        """Add a new need to the system"""
        # Map to appropriate Maslow category
        if name not in self.legacy_mapping:
            self.legacy_mapping[name] = name
            # Add to Maslow system with default physiological category
            self.maslow_system.add_need(name, NeedCategory.FOOD, NeedLevel.PHYSIOLOGICAL, 
                                      initial_satisfaction, decay_rate)
    
    def remove_need(self, name: str):
        """Remove a need from the system"""
        if name in self.legacy_mapping:
            maslow_name = self.legacy_mapping[name]
            self.maslow_system.remove_need(maslow_name)
            del self.legacy_mapping[name]
    
    def __str__(self):
        needs_str = ", ".join([f"{name}: {need.satisfaction:.1f}" for name, need in self.needs.items()])
        return f"BasicNeeds(overall: {self.get_overall_satisfaction():.1f}%, {needs_str})"


def create_basic_needs_chain(llm_json_mode, person: BasicNeeds):
    """Legacy function for backward compatibility - now uses Maslow decision system"""
    from core.needs.maslow_decision_chain import create_maslow_decision_chain
    
    # Convert BasicNeeds to MaslowNeedsSystem for decision making
    if hasattr(person, 'maslow_system'):
        return create_maslow_decision_chain(llm_json_mode, person.maslow_system)
    else:
        # Fallback to basic decision making
        needs_prompt = PromptTemplate(
            input_variables=["needs_status", "overall_satisfaction", "critical_needs", "low_needs"],
            template="""You are an AI making decisions based on basic needs.

Current needs status: {needs_status}
Overall satisfaction: {overall_satisfaction:.1f}%
Critical needs (below 20%): {critical_needs}
Low needs (below 50%): {low_needs}

Based on these needs, what action should be taken? 
Respond in JSON format with two fields:
- action: what to do (eat, sleep, find_safety, find_food, rest, or continue_activities)
- reasoning: brief explanation why

Consider:
- Critical needs (below 20%): Immediate action required
- Low needs (below 50%): Should address soon
- Above 50%: Can continue other activities
- Prioritize the most critical needs first"""
        )

        # Prepare the needs status string
        needs_status = ", ".join([f"{name}: {need.satisfaction:.1f}%" for name, need in person.needs.items()])
        
        # Use the newer invoke method instead of run
        response = llm_json_mode.invoke(
            needs_prompt.format(
                needs_status=needs_status,
                overall_satisfaction=person.get_overall_satisfaction(),
                critical_needs=person.get_critical_needs(),
                low_needs=person.get_low_needs()
            )
        )
        
        # Extract content from the response
        response_content = response.content if hasattr(response, 'content') else str(response)
        
        print(f"Current state: {person}")
        print(f"AI Decision: {response_content}")
        return response_content 