import json
from datetime import datetime
from langchain.schema import HumanMessage, SystemMessage
from ..memory.conversation_memory import ChromaMemoryManager
from .guardrails import (
    BLOCKED_MESSAGE_TYPE,
    check_injection,
    build_system_message,
    make_refusal_response,
    JENBINA_SYSTEM_PROMPT,
)

# The conversation shown to her on each turn: the newest messages with this
# person, at most this many, and at most this many characters in all (the
# oldest are dropped first and a message is never cut).
RECENT_CONTEXT_MESSAGES = 30
RECENT_CONTEXT_CHARS = 8000
# How many older messages with this person she recalls because they relate
# to the new one (searched by meaning, outside the recent window).
RECALLED_MEMORIES = 3


def recent_conversation_window(messages, max_messages=RECENT_CONTEXT_MESSAGES,
                               max_chars=RECENT_CONTEXT_CHARS):
    """``"sender: content"`` lines for the newest stored messages, oldest first.

    ``messages`` are SQLite rows, oldest first. Blocked messages are left
    out. At most ``max_messages`` lines are kept, then the oldest are dropped
    until the lines (joined by newlines) fit in ``max_chars``. A line is
    never cut, and the newest one is always kept.
    """
    lines = [
        f"{msg['sender']}: {msg['content']}"
        for msg in (messages or [])
        if msg.get("message_type") != BLOCKED_MESSAGE_TYPE
    ][-max_messages:] if max_messages > 0 else []
    kept, used = [], 0
    for line in reversed(lines):
        cost = len(line) + (1 if kept else 0)
        if kept and used + cost > max_chars:
            break
        kept.append(line)
        used += cost
    kept.reverse()
    return kept


def _when_said(timestamp, now=None):
    """Roughly how long ago an ISO timestamp was, in words."""
    try:
        then = datetime.fromisoformat(str(timestamp))
    except (TypeError, ValueError):
        return "some time ago"
    hours = ((now or datetime.now()) - then).total_seconds() / 3600
    if hours < 1:
        return "less than an hour ago"
    if hours < 24:
        n = int(hours)
        return f"about {n} hour{'s' if n != 1 else ''} ago"
    days = int(hours / 24)
    if days < 2:
        return "yesterday"
    if days < 14:
        return f"{days} days ago"
    if days < 60:
        return f"about {days // 7} weeks ago"
    months = days // 30
    return f"about {months} month{'s' if months != 1 else ''} ago"


def recalled_memories(docs, conversation_context, limit=RECALLED_MEMORIES):
    """The recalled docs not already shown in the recent conversation."""
    shown = conversation_context or ""
    fresh = []
    for doc in docs or []:
        content = (doc.get("content") or "").strip()
        if content and content not in shown:
            fresh.append(doc)
        if len(fresh) == limit:
            break
    return fresh


def format_recalled_memories(docs, now=None):
    """One line per recalled memory: when, who said it, and what."""
    speakers = {"user_message": "They said", "jenbina_response": "I said"}
    lines = []
    for doc in docs:
        metadata = doc.get("metadata") or {}
        who = speakers.get(metadata.get("message_type"), "Said")
        when = _when_said(metadata.get("timestamp"), now)
        lines.append(f"- ({when}) {who}: {doc['content']}")
    return "\n".join(lines)


def basic_needs_to_json(basic_needs):
    """Convert BasicNeeds object to JSON-serializable format"""
    if not basic_needs:
        return None
    
    needs_json = {
        "overall_satisfaction": basic_needs.get_overall_satisfaction(),
        "needs": {}
    }
    
    # Convert each need to a simple dict
    for need_name, need_obj in basic_needs.needs.items():
        needs_json["needs"][need_name] = {
            "name": need_obj.name,
            "satisfaction": need_obj.satisfaction,
            "decay_rate": need_obj.decay_rate
        }
    
    return json.dumps(needs_json)

def create_metadata_from_person_state(person_state, world_description=None, action_decision=None):
    """Create metadata dictionary from person state and other context"""
    metadata = {}
    
    if person_state:
        # Store needs state (current schema uses "maslow_needs")
        if "maslow_needs" in person_state and person_state["maslow_needs"]:
            metadata["basic_needs_json"] = json.dumps(person_state["maslow_needs"])
        # Backward compatibility with older schema
        elif "needs" in person_state and person_state["needs"]:
            needs = person_state["needs"][0] if isinstance(person_state["needs"], list) else person_state["needs"]
            try:
                metadata["basic_needs_json"] = basic_needs_to_json(needs)
            except Exception:
                pass
        
        # Add other person state info
        metadata["person_name"] = person_state.get("name", "Unknown")
        comm = person_state.get("communication", {}) if isinstance(person_state, dict) else {}
        metadata["conversations"] = comm.get("total_conversations", person_state.get("conversations", 0))
        metadata["messages"] = comm.get("total_messages", person_state.get("messages", 0))
    
    if world_description:
        metadata["world_description"] = str(world_description)[:500]  # Truncate if too long
    
    if action_decision:
        metadata["action_taken"] = str(action_decision)[:500]  # Truncate if too long
    
    return metadata


def _build_subsystem_context(person, needs=None, emotions=None, partner=None):
    """Extract formatted context from all person subsystems.

    ``partner`` is the key of the person the prompt is for: the only one
    the social day may name. Returns a list of (label, text) tuples,
    skipping any subsystem that is missing or returns a default/empty output.
    """
    parts = []

    _DEFAULTS = {
        "No inner thoughts at the moment.",
        "No goals set yet.",
        "No active plan.",
        "No lessons learned yet.",
        "Mind is clear — no particular focus.",
    }

    def _add(label, text):
        if text and text not in _DEFAULTS:
            parts.append((label, text))

    if getattr(person, "inner_monologue", None) is not None:
        _add("Inner monologue", person.inner_monologue.format_for_prompt())

    if getattr(person, "goal_system", None) is not None:
        _add("Goals", person.goal_system.format_goals_for_prompt())

    if getattr(person, "planning_system", None) is not None:
        _add("Current plan", person.planning_system.format_plan_for_prompt())

    if getattr(person, "learning_system", None) is not None:
        _add("Lessons learned", person.learning_system.format_lessons_for_prompt(
            needs=needs, emotions=emotions,
        ))

    if getattr(person, "working_memory", None) is not None:
        _add("Working memory", person.working_memory.format_for_prompt())

    if getattr(person, "social_interaction_tracker", None) is not None:
        _add("Social day", person.social_interaction_tracker.format_for_prompt(partner=partner))

    return parts


def _summary_field(section, key):
    """``section[key]`` for the nested world-summary shape, the value itself
    for a flat string, ``""`` otherwise."""
    if isinstance(section, dict):
        return section.get(key, "") or ""
    return section or ""


def history_context(sim_history, limit=6):
    """``(recent_actions, world_context)`` read from the records the runners
    append to ``simulation_history``: the last ``limit`` chosen actions, oldest
    first, and the latest record's place, time of day and weather on one line
    (``None`` when that record carries no world summary)."""
    records = [r for r in (sim_history or []) if isinstance(r, dict)]
    recent_actions = []
    for record in records[-limit:]:
        decision = record.get("action_decision")
        action = decision.get("chosen_action") if isinstance(decision, dict) else None
        if action:
            recent_actions.append(str(action))
    world_context = None
    if records:
        summary = records[-1].get("world_summary") or {}
        if isinstance(summary, dict):
            parts = [
                _summary_field(summary.get("location"), "name"),
                _summary_field(summary.get("time"), "time_of_day"),
                _summary_field(summary.get("weather"), "description"),
            ]
            parts = [str(p) for p in parts if p]
            world_context = ", ".join(parts) if parts else None
    return recent_actions, world_context


def generate_proactive_message(person, llm, triggers, display_name="User",
                               recent_actions=None, world_context=None, person_key=None):
    """Generate a 1-3 sentence natural message Jenbina sends on her own.

    Built only from her own state and the recipient's own data: nobody else
    is identified in the prompt.

    Args:
        person: The Person instance.
        llm: LLM instance to generate the message.
        triggers: Dict of trigger contexts from check_proactive_message.
        display_name: Name shown for the user.
        person_key: The recipient's person key (``display_name`` by default).
        recent_actions: Optional list of recent action strings.
        world_context: Optional string like "home, evening, rainy".

    Returns:
        A message string, or None.
    """
    # Build a concise prompt from person state
    dominant = person.emotion_system.get_dominant_emotions(2)
    emotions_str = ", ".join(f"{d['name']} ({d['intensity']})" for d in dominant) if dominant else "neutral"

    needs_snapshot = person.get_needs_snapshot() if hasattr(person, "get_needs_snapshot") else {}
    low_needs = [f"{n}: {v:.0f}%" for n, v in needs_snapshot.items() if v < 50]
    needs_str = ", ".join(low_needs) if low_needs else "all needs adequate"

    trigger_lines = []
    if "low_social" in triggers:
        t = triggers["low_social"]
        trigger_lines.append(f"Feeling lonely — {t['need']} is at {t['satisfaction']:.0f}%")
    if "strong_emotion" in triggers:
        t = triggers["strong_emotion"]
        trigger_lines.append(f"Feeling strong {t['emotion']} ({t['intensity']:.0f})")
    if "curiosity" in triggers:
        t = triggers["curiosity"]
        trigger_lines.append(f"Bored ({t['boredom']:.2f}) and curious ({t['curiosity']:.2f})")
    triggers_str = "; ".join(trigger_lines)

    key = person_key or display_name

    # Social model context
    social_ctx = ""
    if getattr(person, "social_cognition", None) is not None:
        try:
            model = person.social_cognition.get_or_create_model(key)
            rel = model.relationship
            social_ctx = f"Relationship: trust={rel.trust:.0f}, closeness={rel.closeness:.0f}."
        except Exception:
            pass

    # Subsystem context
    needs_snapshot = person.get_needs_snapshot() if hasattr(person, "get_needs_snapshot") else {}
    all_emotions = person.emotion_system.get_emotional_state_summary().get("emotions", {})
    subsystem_lines = ""
    for label, text in _build_subsystem_context(person, needs=needs_snapshot, emotions=all_emotions,
                                                partner=key):
        subsystem_lines += f"- {label}: {text}\n"

    world_line = f"- World: {world_context}\n" if world_context else ""
    actions_line = ""
    if recent_actions:
        actions_line = f"- Recent actions: {' -> '.join(recent_actions)}\n"

    prompt = f"""You are Jenbina, a curious and warm person. You want to start a conversation with the user.

Your current state:
- Emotions: {emotions_str}
- Low needs: {needs_str}
- What's driving you to talk: {triggers_str}
{social_ctx}
{subsystem_lines}{world_line}{actions_line}
Write a natural 1-3 sentence message to initiate conversation. Don't explain your emotions or needs directly — just let them color what you say. Be casual and genuine."""

    try:
        response = llm.invoke([
            SystemMessage(content=JENBINA_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])
        text = response.content.strip()
        return text if text else None
    except Exception as e:
        print(f"LLM proactive message generation failed: {e}")
        return None


def _chat_avatar(role):
    """Avatar for a chat row: Jenbina's portrait, or Streamlit's own user icon.

    Imported lazily: ``core.ui`` imports this module, so a top-level import
    would be circular.
    """
    from core.ui.sprites import USER_AVATAR, avatar_path

    return USER_AVATAR if role == "user" else avatar_path()


def handle_chat_interaction(
    st,
    llm,
    needs_response,
    world_description,
    action_decision,
    state_response=None,
    user_input=None,
    person_state=None,
    conversation_context=None,
    memory_manager: ChromaMemoryManager = None,
    debug_mode=False,
    emotional_state=None,
    user_id=None,
    person=None,
    conversation_partner_name="User",
    recent_actions=None,
    partner_display_name=None,
):
    """Handle chat interactions with Jenbina using Chroma memory.

    ``conversation_partner_name`` is the partner's person key: everything
    about them is read and written under it, and nothing about anyone else
    is read. ``partner_display_name`` is how she addresses them (the key by
    default).
    """
    partner_name = partner_display_name or conversation_partner_name
    if user_input:
        # Display user message
        st.chat_message("user", avatar=_chat_avatar("user")).write(user_input)

        # Scope ChromaDB entries per user
        chroma_person = f"user_{user_id}" if user_id else "User"

        # --- Prompt-injection guard (runs BEFORE persistence to avoid poisoning semantic memory) ---
        should_block, _ = check_injection(user_input)
        if should_block:
            refusal = make_refusal_response()
            st.chat_message("assistant", avatar=_chat_avatar("assistant")).write(refusal)
            # Store only the refusal — do NOT persist the blocked input, or future
            # retrieve_relevant_context() calls could feed it back into prompts.
            if memory_manager:
                metadata = create_metadata_from_person_state(person_state, world_description, action_decision)
                memory_manager.store_conversation(
                    person_name=chroma_person,
                    message_content=refusal,
                    message_type="jenbina_response",
                    metadata=metadata,
                )
            return {
                "user_message": user_input,
                "assistant_response": refusal,
                "social_strategy": "deflect",
                "social_context": None,
                "curiosity_context": None,
                "blocked": True,
            }

        # Store user message in Chroma (only after passing the injection guard)
        embedding_id = None
        if memory_manager:
            print(f"Storing user message in memory ({len(user_input)} chars)")

            # Create metadata with JSON-serialized BasicNeeds
            metadata = create_metadata_from_person_state(person_state, world_description)
            embedding_id = memory_manager.store_conversation(
                person_name=chroma_person,
                message_content=user_input,
                message_type="user_message",
                metadata=metadata
            )
            print(f"Stored with embedding ID: {embedding_id}")
        else:
            print("❌ No memory manager available for storing user message")

        # Recall older messages with this person that relate to this one.
        relevant_context = ""
        relevant_context_docs = []
        if memory_manager:
            print("Recalling related memories for the message")
            try:
                candidates = memory_manager.retrieve_relevant_context(
                    person_name=chroma_person,
                    current_message=user_input,
                    # Room for the ones the recent window already shows.
                    top_k=RECALLED_MEMORIES + RECENT_CONTEXT_MESSAGES,
                    exclude_ids=[embedding_id] if embedding_id else None,
                )
            except Exception as e:
                print(f"Recalling memories failed: {type(e).__name__}")
                candidates = []
            relevant_context_docs = recalled_memories(candidates, conversation_context)
            if relevant_context_docs:
                print(f"Recalled {len(relevant_context_docs)} older memories")
                relevant_context = format_recalled_memories(relevant_context_docs)
            else:
                print("No older memories recalled")
        else:
            print("No memory manager available")
        
        # Build context-aware prompt
        context_parts = []
        
        if person_state:
            context_parts.append(f"Current State: {person_state}")
        
        if relevant_context:
            context_parts.append(
                "Older moments with this person that relate to what they just said "
                f"(not part of the recent conversation):\n{relevant_context}"
            )

            # Show the actual context being used (for debugging)
            if debug_mode:
                recent_msg_count = len(conversation_context.split("\n")) if conversation_context else 0
                with st.expander(f"🔍 Context Being Used — {recent_msg_count} recent messages + {len(relevant_context_docs)} semantically relevant", expanded=False):
                    for i, doc in enumerate(relevant_context_docs):
                        st.write(f"**Context {i+1}** (Relevance: {doc['relevance_score']:.2f}):")
                        st.write(f"*{doc['metadata']['message_type']}* - {doc['content']}")
                        
                        # Show BasicNeeds if available
                        if "basic_needs" in doc['metadata'] and doc['metadata']['basic_needs']:
                            needs = doc['metadata']['basic_needs']
                            st.write(f"**Needs at time:** Overall: {needs.get('overall_satisfaction', 0):.1f}%")
                            if 'needs' in needs:
                                for need_name, need_data in needs['needs'].items():
                                    st.write(f"  - {need_name}: {need_data.get('satisfaction', 0):.1f}%")
                        
                        st.write("---")
        
        if conversation_context:
            context_parts.append(f"Recent Conversation Context:\n{conversation_context}")

        if person is not None and getattr(person, "self_narrative", None) is not None:
            identity_context = person.self_narrative.format_for_prompt()
            context_parts.append(f"Identity / self-narrative:\n{identity_context}")

        # Her own days (never anyone's chat): the message is only the query.
        if person is not None and getattr(person, "autobiography", None) is not None:
            try:
                context_parts.append(
                    f"What I remember of my own days:\n{person.autobiography.chat_section(user_input)}")
            except Exception as err:  # noqa: BLE001 - a memory failure must never break a reply
                print(f"Recalling her own days failed: {err}")

        curiosity_context = None
        if person is not None and getattr(person, "curiosity_system", None) is not None:
            available_actions = []
            try:
                wd = json.loads(world_description) if isinstance(world_description, str) else {}
                if isinstance(wd, dict):
                    available_actions = wd.get("list_of_actions", []) or []
            except Exception:
                available_actions = []

            needs_snapshot = person.get_needs_snapshot() if hasattr(person, "get_needs_snapshot") else {}
            person.curiosity_system.observe_cycle(
                needs=needs_snapshot,
                world_context={"location": "chat_context", "time_of_day": "unknown", "weather": "unknown"},
                available_actions=available_actions,
                recent_actions=person.curiosity_system.recent_actions,
            )
            curiosity_context = person.curiosity_system.format_for_prompt()
            context_parts.append(f"Curiosity and exploration:\n{curiosity_context}")

        social_context = None
        chosen_social_strategy = "polite"
        if person is not None and getattr(person, "social_cognition", None) is not None:
            social = person.social_cognition
            social.observe_entity_message(conversation_partner_name, user_input)
            social_context = social.format_for_prompt(conversation_partner_name, user_input, label=partner_name)
            chosen_social_strategy = social.choose_social_strategy(conversation_partner_name, user_input)
            context_parts.append(f"Social model / theory-of-mind:\n{social_context}")

        # Deep Emotional Mirror: inject user dossier context
        if person is not None and getattr(person, "social_cognition", None) is not None:
            model = person.social_cognition.get_or_create_model(conversation_partner_name)
            if model.user_dossier:
                dossier_lines = "\n".join(
                    f"- {k}: {v}" for k, v in model.user_dossier.items()
                )
                context_parts.append(
                    f"Background understanding of {partner_name}:\n{dossier_lines}\n"
                    f"Use this to inform your responses subtly — never list facts directly."
                )

        # Subsystem context (inner monologue, goals, plans, lessons, working memory)
        if person is not None:
            needs_snap = person.get_needs_snapshot() if hasattr(person, "get_needs_snapshot") else {}
            all_emo = person.emotion_system.get_emotional_state_summary().get("emotions", {}) if hasattr(person, "emotion_system") else {}
            for label, text in _build_subsystem_context(person, needs=needs_snap, emotions=all_emo,
                                                        partner=conversation_partner_name):
                context_parts.append(f"{label}:\n{text}")

        if recent_actions:
            context_parts.append(f"Recent action sequence: {' -> '.join(recent_actions)}")

        context_parts.append(f"Current needs: {needs_response}")
        context_parts.append(f"World state: {world_description}")
        context_parts.append(f"Chosen action: {action_decision}")

        if emotional_state:
            dominant = emotional_state.get("dominant_emotions", [])
            emotions_str = ", ".join(f"{d['name']} ({d['intensity']})" for d in dominant)
            all_emotions = emotional_state.get("emotions", {})
            all_str = ", ".join(f"{k}: {v}" for k, v in all_emotions.items())
            context_parts.append(f"Current emotional state - Dominant: {emotions_str}. All emotions: {all_str}")
            context_parts.append("Let your emotions color your response naturally. For example, if you're feeling joyful, be more upbeat; if fearful, be more cautious in tone.")
        
        if state_response:
            context_parts.append(f"State analysis: {state_response}")
        
        full_context = "\n".join(context_parts)

        # Deep Emotional Mirror: generate insight if conditions are met
        insight_injection = ""
        insight_text = None
        if person is not None and getattr(person, "insight_system", None) is not None:
            dossier = {}
            if getattr(person, "social_cognition", None) is not None:
                model = person.social_cognition.get_or_create_model(conversation_partner_name)
                dossier = model.user_dossier

            print(f"[insight] dossier_present={bool(dossier)}")

            # Mode 1: Bold first impression (fires once per user)
            if person.insight_system.should_generate_first_impression(dossier, person_key=conversation_partner_name):
                insight = person.insight_system.generate_first_impression(
                    dossier=dossier,
                    first_message=user_input,
                    person_key=conversation_partner_name,
                )
                if insight:
                    insight_text = insight
                    insight_injection = (
                        f"\n\nYou have just noticed something striking about this person. "
                        f"Lead with this observation — say it directly and boldly, "
                        f"then naturally continue into your response: "
                        f"\"{insight}\""
                    )
            else:
                # Mode 2: Subtle insight (after 2+ messages)
                conv = person.conversations.get(conversation_partner_name)
                message_count = len(conv.messages) if conv else 0
                if person.insight_system.should_generate_insight(message_count, person_key=conversation_partner_name):
                    recent = []
                    if conv:
                        accepted = [m for m in conv.messages
                                    if getattr(m, "message_type", "text") != BLOCKED_MESSAGE_TYPE]
                        for msg in accepted[-10:]:
                            recent.append({
                                "sender": "user" if msg.sender != "person" else "Jenbina",
                                "content": msg.content,
                            })

                    emotions_snap = person.emotion_system.get_emotional_state_summary().get("emotions", {})
                    narrative = ""
                    if getattr(person, "self_narrative", None) is not None:
                        narrative = person.self_narrative.format_for_prompt()

                    insight = person.insight_system.generate_insight(
                        dossier=dossier,
                        recent_messages=recent,
                        emotional_state=emotions_snap,
                        self_narrative=narrative,
                        person_key=conversation_partner_name,
                    )
                    if insight:
                        insight_text = insight
                        insight_injection = (
                            f"\n\nYou have noticed something about this person. "
                            f"If it fits naturally, weave this observation into your response: "
                            f"\"{insight}\""
                        )

        # Generate and display Jenbina's response
        system_msg = build_system_message(user_input)
        response = llm.invoke([
            SystemMessage(content=system_msg),
            HumanMessage(content=f"""Respond to the following user message: "{user_input}"

Consider your current state and context:
{full_context}

Use this social strategy: {chosen_social_strategy}

Keep the response natural and in-character. Consider your current needs and how they might influence your response. If you have conversation history, reference it appropriately to maintain continuity.{insight_injection}""")
        ])
        
        st.chat_message("assistant", avatar=_chat_avatar("assistant")).write(response.content)

        if person is not None and getattr(person, "social_cognition", None) is not None:
            person.social_cognition.observe_response_effect(
                conversation_partner_name, chosen_social_strategy
            )
        if person is not None and getattr(person, "social_interaction_tracker", None) is not None:
            from ..social.social_interaction_tracker import infer_emotional_tone
            tone = infer_emotional_tone(user_input)
            person.social_interaction_tracker.record_chat(
                person_name=conversation_partner_name,
                emotional_tone=tone,
            )
        if person is not None and getattr(person, "curiosity_system", None) is not None:
            person.curiosity_system.update_after_action("chat_with_user")
        
        # Store Jenbina's response in Chroma
        if memory_manager:
            print(f"Storing Jenbina response in memory ({len(response.content)} chars)")
            
            # Create metadata with JSON-serialized BasicNeeds
            metadata = create_metadata_from_person_state(person_state, world_description, action_decision)
            
            embedding_id = memory_manager.store_conversation(
                person_name=chroma_person,
                message_content=response.content,
                message_type="jenbina_response",
                metadata=metadata
            )
            print(f"Stored Jenbina response with embedding ID: {embedding_id}")
        else:
            print("❌ No memory manager available for storing Jenbina response")
        
        return {
            "user_message": user_input,
            "assistant_response": response.content,
            "social_strategy": chosen_social_strategy,
            "social_context": social_context,
            "curiosity_context": curiosity_context,
            "insight": insight_text,
            "recent_messages_count": len(conversation_context.split("\n")) if conversation_context else 0,
            "semantic_docs_count": len(relevant_context_docs) if relevant_context_docs else 0,
        }
    
    return None


def generate_return_greeting(person, llm, gap_hours: float, display_name: str,
                             person_key: str | None = None) -> str:
    """Generate a dynamic return greeting based on Jenbina's state and relationship.

    Reads only this person's conversation and model, under ``person_key``
    (``display_name`` by default); ``display_name`` is how she greets them.
    """
    key = person_key or display_name
    goals_str = ""
    if getattr(person, "goal_system", None) is not None:
        goals_str = person.goal_system.format_goals_for_prompt()

    narrative_str = ""
    if getattr(person, "self_narrative", None) is not None:
        narrative_str = person.self_narrative.format_for_prompt()

    emotions = person.emotion_system.get_dominant_emotions(2)
    emotions_str = ", ".join(f"{d['name']} ({d['intensity']})" for d in emotions) if emotions else "calm"

    last_topic = ""
    conv = person.conversations.get(key)
    accepted = [m for m in (conv.messages if conv else [])
                if getattr(m, "message_type", "text") != BLOCKED_MESSAGE_TYPE]
    if accepted:
        last_msgs = accepted[-3:]
        last_topic = " | ".join(m.content[:80] for m in last_msgs)

    dossier_hint = ""
    if getattr(person, "social_cognition", None) is not None:
        model = person.social_cognition.get_or_create_model(key)
        if model.user_dossier:
            dossier_hint = f"You know this about them: {json.dumps(model.user_dossier)}"

    if gap_hours < 6:
        time_desc = "a few hours"
    elif gap_hours < 24:
        time_desc = "since earlier today"
    elif gap_hours < 72:
        d = int(gap_hours / 24)
        time_desc = f"about {d} {'day' if d == 1 else 'days'}"
    else:
        d = int(gap_hours / 24)
        time_desc = f"{d} {'day' if d == 1 else 'days'}"

    prompt = f"""You're greeting {display_name} who is returning after {time_desc}.

Your current emotional state: {emotions_str}
What you've been working on (your goals): {goals_str}
Your self-narrative: {narrative_str}
Last conversation topics: {last_topic}
{dossier_hint}

Generate a warm, personal greeting that:
- References what YOU were doing/thinking while they were away
- Optionally references something from the last conversation
- Feels like a real person greeting a friend, not a chatbot
- Is 1-3 sentences max
- Shows your personality and current mood

Return ONLY the greeting, nothing else."""

    try:
        response = llm.invoke([
            SystemMessage(content=JENBINA_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])
        text = response.content.strip()
        if text:
            return text
    except Exception as e:
        print(f"Greeting generation failed: {e}")

    # Fallback static greetings
    if gap_hours < 6:
        return "You're back!"
    elif gap_hours < 24:
        return "I missed you today..."
    elif gap_hours < 72:
        return "It's been a while..."
    else:
        return f"I was worried you forgot about me... it's been {int(gap_hours / 24)} days."


def generate_first_greeting(person, llm, display_name: str, person_key: str | None = None) -> str:
    """Generate a personalized first greeting for a new user, from their own
    model under ``person_key`` (``display_name`` by default)."""
    dossier_str = ""
    if getattr(person, "social_cognition", None) is not None:
        model = person.social_cognition.get_or_create_model(person_key or display_name)
        if model.user_dossier:
            dossier_str = json.dumps(model.user_dossier)

    if not dossier_str:
        prompt = f"""You're meeting {display_name} for the very first time.
You're curious about them. Generate a warm, intriguing greeting that shows
you're genuinely interested in who they are. 1-2 sentences max.
Don't be generic — be distinctly Jenbina.

Return ONLY the greeting."""
    else:
        prompt = f"""You're meeting {display_name} for the very first time.
You've heard things about them:
{dossier_str}

Greet them the way someone would who is genuinely curious about them.
Don't list facts you know. Instead, reference something that intrigued you
or ask a question that shows you're not starting from zero.
1-2 sentences max. Be warm but not creepy.

Return ONLY the greeting."""

    try:
        response = llm.invoke([
            SystemMessage(content=JENBINA_SYSTEM_PROMPT),
            HumanMessage(content=prompt),
        ])
        text = response.content.strip()
        if text:
            return text
    except Exception as e:
        print(f"First greeting generation failed: {e}")
    return "Hey! I'm Jenbina. I've been waiting to meet someone new."
