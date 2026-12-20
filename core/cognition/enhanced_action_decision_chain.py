from .action_decision_chain import create_action_decision_chain
from .meta_cognition import MetaCognitiveSystem
from typing import Dict, Any, Optional
import json
from ..environment.world_state import WorldState

DEFAULT_CONFIDENCE = 0.5


def decision_confidence(decision) -> float:
    """The confidence the decision gave itself, within 0..1; 0.5 without one."""
    value = decision.get("confidence") if isinstance(decision, dict) else None
    if isinstance(value, bool):
        return DEFAULT_CONFIDENCE
    try:
        value = float(value)
    except (TypeError, ValueError):
        return DEFAULT_CONFIDENCE
    if value != value:  # NaN
        return DEFAULT_CONFIDENCE
    return min(1.0, max(0.0, value))


def create_meta_cognitive_action_chain(llm, person, world_description, meta_cognitive_system: MetaCognitiveSystem, world_state: Optional[WorldState] = None, recent_actions=None, destinations=None, remembered=None):
    """Enhanced action decision with meta-cognitive monitoring.

    ``destinations`` are the places the decision may name (the described
    world's by default; a real world passes none). ``remembered`` is what
    she recalls of her own life, given to the assess step.
    """

    # Get original decision with world state information. What she noticed
    # about her own thinking last time is part of what it assesses.
    action_chain = create_action_decision_chain(llm)
    original_decision = action_chain(
        person, world_description, llm, world_state, recent_actions=recent_actions,
        self_reflection=meta_cognitive_system.format_reflection_for_prompt(),
        destinations=destinations, remembered=remembered,
    )

    chosen = original_decision.get("chosen_action") if isinstance(original_decision, dict) else None
    if not isinstance(chosen, str) or not chosen.strip():
        # Nothing was decided (an unreadable reply): there is no reasoning to
        # reflect on, and the beat will not act on it.
        return {
            **(original_decision if isinstance(original_decision, dict) else {}),
            "meta_cognitive_insights": {
                "reflection": None, "suggested_improvements": [], "bias_mitigation": "",
                "confidence_calibration": "", "world_state_considered": world_state is not None,
            },
        }
    
    # Use the real chain-of-thought reasoning trace produced by the 3-step
    # action decision chain (assess -> deliberate -> decide).
    reasoning_chain = original_decision.get("reasoning_trace", [
        f"Selected action: {original_decision.get('chosen_action', 'unknown')}"
    ])
    
    # Prepare input data including world state and emotions
    input_data = {
        "needs": {name: need.satisfaction for name, need in person.maslow_needs.needs.items()},
        "emotions": person.emotion_system.get_emotional_state_summary(),
        "world_description": world_description
    }
    
    # Add world state information if available
    if world_state:
        input_data["world_state"] = {
            "location": world_state.current_location_info.name if world_state.current_location_info else "Unknown location",
            "time_of_day": world_state.time_data.time_of_day if world_state.time_data else "unknown",
            "weather": world_state.weather_data.description if world_state.weather_data else "unknown",
            "nearby_locations_count": len(world_state.nearby_locations),
            "open_locations_count": len(world_state.open_locations),
            "current_events_count": len(world_state.current_events),
            "mood_factors": world_state.mood_factors
        }
    
    # Monitor the cognitive process
    cognitive_process = meta_cognitive_system.monitor_cognitive_process(
        process_type="action_decision",
        input_data=input_data,
        output_data=original_decision,
        reasoning_chain=reasoning_chain,
        confidence=decision_confidence(original_decision),
    )
    
    # Reflect on the process and get thinking strategies, in one LLM call
    current_situation = {
        "needs": {name: need.satisfaction for name, need in person.maslow_needs.needs.items()},
        "emotions": person.emotion_system.get_emotional_state_summary(),
        "decision_context": "action_selection",
        "world_state_available": world_state is not None
    }
    
    reflection, strategies = meta_cognitive_system.reflect_and_suggest(cognitive_process, current_situation)
    
    # Enhanced decision with meta-cognitive insights
    enhanced_decision = {
        **original_decision,
        "meta_cognitive_insights": {
            "reflection": reflection.description if reflection else None,
            "suggested_improvements": strategies.get("strategies", []),
            "bias_mitigation": strategies.get("bias_mitigation", ""),
            "confidence_calibration": strategies.get("confidence_calibration", ""),
            "world_state_considered": world_state is not None,
            "note_to_self": meta_cognitive_system.last_reflection or None,
        }
    }
    
    return enhanced_decision 