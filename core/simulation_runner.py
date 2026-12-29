"""Headless simulation runner — no Streamlit dependency.

Provides run_single_iteration_headless(), a pure-Python version of the
simulation loop that can be called from a standalone scheduler or test.
"""

from datetime import datetime
import logging
import time
import json
import re
import sqlite3
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
from types import SimpleNamespace
from concurrent.futures import ThreadPoolExecutor

from core.needs.maslow_decision_chain import ACTION_KEYS, create_maslow_action_executor
from core.needs.needs_prompt import need_ceilings
from core.cognition.asimov_check_chain import create_asimov_check_system
from core.environment.world_state import (
    create_world_description_system,
    create_comprehensive_world_state,
    get_world_state_summary,
)
from core.environment.location_system import PaloAltoLocationSystem, known_location_names
from core.friends.contact import outcome_sentence
from core.cognition.enhanced_action_decision_chain import create_meta_cognitive_action_chain
from core.emotions.emotion_analysis_chain import analyze_emotion_impact
from core.interaction.chat_handler import generate_proactive_message, history_context
from core.connect import get_llm
from core.planning.planning_system import StepEvidence, defer_reason, urgent_needs
from core.heartbeat.rhythm import should_fall_asleep
from core.heartbeat.store import NotOwner, address_name
from core.learning.prediction import (
    NOTABLE_SURPRISE, Outcome as SeenOutcome, compare, full_needs, improved_needs, parse_prediction,
)
from core.timeline import (
    EventLog,
    record_action,
    record_goal_changes,
    record_mood,
    record_move,
    record_plan_finished,
    record_plan_step,
    record_replan,
    record_surprise,
    record_thought,
    snapshot_goals,
)
from core.timeline.recording import next_step_description


# ---------------------------------------------------------------------------
# Pure-Python helpers (copied from core/ui/simulation.py — no streamlit)
# ---------------------------------------------------------------------------

# One representative need per level, by its real name in MaslowNeedsSystem.
HEADLINE_NEEDS = ("hunger", "sleep", "security", "love", "self_esteem", "personal_growth")

_SOCIAL_ACTION_KEYS = {"socialize", "make_friends", "seek_love", "join_community", "build_relationships"}
_tone_map = {
    "joy": "warm", "sadness": "melancholic", "anger": "tense",
    "fear": "tense", "trust": "warm", "anticipation": "warm",
}


logger = logging.getLogger("jenbina.beat")


class BeatAbandoned(RuntimeError):
    """Her host stopped hosting her in the middle of this beat."""


class BeatFailed(RuntimeError):
    """The beat produced no decision she could act on; the host counts it as
    a failed beat."""


@contextmanager
def _keeping_friends():
    """A real world writes what is said to the friend tables. A write that
    cannot be made ends the beat: nothing may claim a talk that is not there."""
    try:
        yield
    except NotOwner as err:
        raise BeatAbandoned("Her host stopped hosting her during this beat.") from err
    except sqlite3.Error as err:
        # Only the kind: the database's own message is not ours to vouch for.
        raise BeatFailed(f"What was said could not be saved ({type(err).__name__}).") from None


def usable_choice(action_response) -> str | None:
    """The chosen action as text, or ``None`` when the decision has none.

    A reply that could not be parsed comes back as an error dict without a
    ``chosen_action``; an empty or placeholder choice is no choice either.
    """
    if not isinstance(action_response, dict):
        return None
    chosen = action_response.get("chosen_action")
    if not isinstance(chosen, str):
        return None
    chosen = chosen.strip()
    if not chosen or chosen.lower() in ("unknown", "none", "n/a", "?"):
        return None
    return chosen


def check_before_acting(asimov_check, chosen: str, reasoning: str) -> dict:
    """The safety verdict on what she is about to do; it fails closed.

    Anything but a dict whose ``compliant`` is exactly ``True`` (an error, an
    unreadable reply, a missing verdict) means she does not act.
    """
    try:
        verdict = asimov_check(f"{chosen}. Reasoning: {reasoning}" if reasoning else chosen)
    except Exception as err:
        logger.warning("The safety check failed; she holds back: %s", err)
        return {"compliant": False, "explanation": f"The safety check could not be made ({err})."}
    if not isinstance(verdict, dict) or verdict.get("compliant") is not True:
        explanation = verdict.get("explanation") if isinstance(verdict, dict) else None
        return {"compliant": False,
                "explanation": str(explanation or "The safety check gave no clear verdict.")}
    return verdict


def held_back_outcome(verdict: dict) -> str:
    """What the timeline shows for an action she did not take."""
    explanation = str(verdict.get("explanation") or "").strip()
    return "She held back and did not do it." + (f" {explanation}" if explanation else "")


def get_person_dict(person):
    """Get person state as dictionary."""
    return {
        "name": person.name,
        "maslow_needs": {
            "overall_satisfaction": person.maslow_needs.get_overall_satisfaction(),
            "individual_needs": {
                need_name: person.maslow_needs.get_need_satisfaction(need_name)
                for need_name in HEADLINE_NEEDS
            },
            "critical_needs": person.maslow_needs.get_critical_needs(),
            "low_needs": person.maslow_needs.get_low_needs()
        },
        "emotions": person.emotion_system.get_emotional_state_summary()
    }


def summarize_state_change(needs_before: dict, needs_after: dict, satisfaction_before: float,
                           satisfaction_after: float, limit: int = 3) -> dict:
    """What this beat did to her, computed from her needs rather than asked of an LLM.

    The overall change and the ``limit`` needs that moved most (by at least
    one point), each as a signed change in points.
    """
    changes = []
    for name, before in (needs_before or {}).items():
        after = (needs_after or {}).get(name)
        try:
            delta = float(after) - float(before)
        except (TypeError, ValueError):
            continue
        if abs(delta) >= 1.0:
            changes.append((abs(delta), name, round(delta, 1)))
    changes.sort(key=lambda item: item[0], reverse=True)
    return {
        "overall_satisfaction_change": round(satisfaction_after - satisfaction_before, 1),
        "needs_changed": {name: delta for _, name, delta in changes[:limit]},
    }


def _detect_location_from_action(chosen_action: str) -> str | None:
    """Detect if the chosen action moves Jenbina to a known location."""
    if not chosen_action:
        return None

    action_lower = chosen_action.lower()

    location_system = PaloAltoLocationSystem()
    location_names = sorted(location_system.locations.keys(), key=len, reverse=True)

    for name in location_names:
        if name.lower() in action_lower:
            return name

    _aliases = {
        "home": "Jenbina's House",
        "go back home": "Jenbina's House",
        "return home": "Jenbina's House",
        "head home": "Jenbina's House",
        # rooms of her house
        "living room": "Jenbina's House",
        "kitchen": "Jenbina's House",
        "porch": "Jenbina's House",
        "backyard": "Jenbina's House",
        "coupa": "Coupa Cafe",
        "baylands": "Baylands Nature Preserve",
        "stanford campus": "Stanford University",
        "shopping center": "Stanford Shopping Center",
        "shopping mall": "Stanford Shopping Center",
        "computer museum": "Computer History Museum",
        "history museum": "Computer History Museum",
        "filoli": "Filoli Gardens",
        "half moon": "Half Moon Bay",
        "santana": "Santana Row",
        "university ave": "University Avenue",
        "downtown": "University Avenue",
    }
    for alias, loc_name in _aliases.items():
        if alias in action_lower:
            return loc_name

    return None


def _print_json(label: str, data):
    """Pretty-print an LLM response to console."""
    try:
        if isinstance(data, dict):
            formatted = json.dumps(data, indent=2, default=str)
        elif isinstance(data, str):
            formatted = data
        else:
            formatted = json.dumps(str(data), indent=2)
        print(f"  {label}:")
        for line in formatted.splitlines():
            print(f"    {line}")
    except Exception:
        print(f"  {label}: {data}")


def _display_name(user_db, user_id) -> str:
    """How she addresses an account in a message she starts, "User" when it
    cannot be read."""
    try:
        return address_name(user_db.get_user_by_id(user_id) if user_db is not None else None)
    except Exception:
        return address_name(None)


def _check_proactive_triggers(person, display_name="User"):
    """Check if Jenbina should initiate a message based on her current state.

    Returns a trigger context dict or None. Headless version of
    core/ui/chat.py:check_proactive_message.
    """
    # Cooldown: skip if last interaction was < 5 minutes ago
    conv = person.conversations.get(display_name)
    if conv and conv.messages:
        last_msg_time = conv.messages[-1].timestamp
        if (datetime.now() - last_msg_time).total_seconds() < 300:
            return None

    triggers = {}

    # Trigger 1: Low social needs (< 40%)
    social_needs = ["social_connection", "friendship", "belonging"]
    for need_name in social_needs:
        sat = person.maslow_needs.get_need_satisfaction(need_name)
        if sat < 40:
            triggers["low_social"] = {
                "need": need_name,
                "satisfaction": sat,
            }
            break

    # Trigger 2: Dominant emotion intensity > 60
    dominant = person.emotion_system.get_dominant_emotions(1)
    if dominant and dominant[0]["intensity"] > 60:
        triggers["strong_emotion"] = {
            "emotion": dominant[0]["name"],
            "intensity": dominant[0]["intensity"],
        }

    # Trigger 3: High curiosity/boredom
    if getattr(person, "curiosity_system", None) is not None:
        stats = person.curiosity_system.get_stats()
        if stats.get("boredom_level", 0) > 0.6 or stats.get("curiosity_level", 0) > 0.7:
            triggers["curiosity"] = {
                "boredom": stats.get("boredom_level", 0),
                "curiosity": stats.get("curiosity_level", 0),
            }

    return triggers if triggers else None


# Action keyword → need-satisfaction mapping
_ACTION_KEY_MAP = {
    # Physiological
    "eat": "eat", "food": "eat", "cook": "eat", "meal": "eat",
    "breakfast": "eat", "lunch": "eat", "dinner": "eat", "kitchen": "eat", "snack": "eat",
    "drink": "drink", "water": "drink", "coffee": "drink", "tea": "drink",
    "sleep": "sleep", "nap": "sleep", "bed": "sleep",
    "rest": "rest", "relax": "rest", "sit": "rest", "lounge": "rest",
    "shelter": "find_shelter", "home": "find_shelter", "house": "find_shelter", "inside": "find_shelter",
    "health": "maintain_health", "exercise": "maintain_health", "walk": "maintain_health",
    "outside": "maintain_health", "courtyard": "maintain_health", "stroll": "maintain_health",
    "fresh air": "maintain_health", "stretch": "maintain_health", "garden": "maintain_health",
    "step out": "maintain_health",
    # Safety
    "safe": "find_safety", "security": "find_safety", "lock": "find_safety",
    "routine": "establish_routine", "plan": "establish_routine", "schedule": "establish_routine",
    "order": "create_order", "clean": "create_order", "organize": "create_order", "tidy": "create_order",
    "protect": "seek_protection", "check": "seek_protection",
    # Social
    "socialize": "socialize", "talk": "socialize", "chat": "socialize",
    "conversation": "socialize", "greet": "socialize", "visit": "socialize",
    "neighbor": "socialize", "call": "socialize",
    "friend": "make_friends",
    "love": "seek_love",
    "community": "join_community", "gather": "join_community", "market": "join_community",
    "relationship": "build_relationships",
    # Esteem
    "goal": "work_on_goals", "work": "work_on_goals", "task": "work_on_goals", "chore": "work_on_goals",
    "confidence": "build_confidence",
    "recognition": "seek_recognition",
    "skill": "develop_skills", "practice": "develop_skills", "study": "develop_skills", "train": "develop_skills",
    # Self-actualization
    "learn": "learn_new_things", "read": "learn_new_things", "book": "learn_new_things",
    "explor": "learn_new_things", "observ": "learn_new_things", "discover": "learn_new_things",
    "investigat": "learn_new_things", "inspect": "learn_new_things", "surround": "learn_new_things",
    "creative": "be_creative", "paint": "be_creative", "write": "be_creative", "art": "be_creative",
    "sing": "be_creative", "music": "be_creative", "draw": "be_creative",
    "purpose": "find_purpose", "pray": "find_purpose",
    "meaning": "explore_meaning", "reflect": "explore_meaning", "meditat": "explore_meaning",
    "think": "explore_meaning", "contemplate": "explore_meaning",
    "philosoph": "philosophical_exploration",
}

# Keywords kept as stems so every inflection matches ("exploring", "meditation").
_STEM_KEYWORDS = {"explor", "observ", "investigat", "meditat", "philosoph"}
# Endings a whole-word keyword may carry: plurals, tenses, agent nouns and a
# few derived forms ("visitor", "readers", "chatty", "meaningful").
_ENDINGS = r"s|es|ed|ing|er|ers|or|ors|ty|ful"


def _keyword_pattern(keyword):
    if keyword in _STEM_KEYWORDS:
        return re.compile(r"\b" + re.escape(keyword))
    if keyword.endswith("e"):
        # keep the e for safe -> safety, purpose -> purposeful, home -> homes;
        # drop it for exercise -> exercising, write -> writer
        core = re.escape(keyword[:-1]) + r"(?:e(?:s|ty|ful)?|ed|ing|er|ers|or|ors)"
    else:
        # an optional doubled final consonant: sit -> sitting, plan -> planning
        core = re.escape(keyword) + r"(?:" + re.escape(keyword[-1]) + r")?(?:" + _ENDINGS + r")?"
    return re.compile(r"\b" + core + r"\b")


_ACTION_KEY_PATTERNS = [(_keyword_pattern(k), v) for k, v in _ACTION_KEY_MAP.items()]


def match_action_key(action_text):
    """The need-satisfaction action key for a chosen action, or ``None``.

    Keywords match as whole words with their usual inflections (sitting,
    visitor, exercising, safety), so a restaurant is not a rest and teaching
    is not tea; the stems in ``_STEM_KEYWORDS`` match any ending. The first
    keyword in table order wins.
    """
    text = (action_text or "").lower()
    for pattern, action_key in _ACTION_KEY_PATTERNS:
        if pattern.search(text):
            return action_key
    return None


# The answers a decision may give for what it means, checked against the
# closed sets: the executor's action keys and the described world's places.
_NO_CATEGORY = "none"
_NO_PLACE = ("none", "null")


def _canonical(value: str) -> str:
    return " ".join(value.replace("\u2019", "'").split()).lower()


def _structured_key(decision: dict):
    """``(True, key or None)`` when ``action_category`` is a valid answer, else ``(False, None)``."""
    if "action_category" not in decision:
        return False, None
    value = decision["action_category"]
    if value is None:
        return True, None
    if not isinstance(value, str):
        return False, None
    value = _canonical(value)
    if value == _NO_CATEGORY:
        return True, None
    return (True, value) if value in ACTION_KEYS else (False, None)


def _structured_destination(decision: dict):
    """``(True, place or None)`` when ``destination`` is a valid answer, else ``(False, None)``."""
    if "destination" not in decision:
        return False, None
    value = decision["destination"]
    if value is None:
        return True, None
    if not isinstance(value, str):
        return False, None
    value = _canonical(value)
    if value in _NO_PLACE:
        return True, None
    places = {_canonical(name): name for name in known_location_names()}
    return (True, places[value]) if value in places else (False, None)


@dataclass(frozen=True)
class Consequences:
    """What a decision in the described world does: the need-satisfaction
    key to credit and where she ends up, and whether either was guessed
    from the sentence because the decision's own field was missing or invalid."""
    action_key: str | None
    destination: str | None
    key_from_text: bool = False
    destination_from_text: bool = False


def resolve_consequences(decision) -> Consequences:
    """The action key and destination of a decision (pure).

    ``action_category`` and ``destination`` are used when present and valid
    against the closed sets (case and surrounding whitespace do not matter;
    ``"none"`` or null mean no need and no move). Only when a field is absent
    or invalid is the sentence read instead, with ``match_action_key`` or
    ``_detect_location_from_action``.
    """
    decision = decision if isinstance(decision, dict) else {"chosen_action": str(decision or "")}
    text = decision.get("chosen_action")
    text = text if isinstance(text, str) else ""
    key_ok, key = _structured_key(decision)
    place_ok, place = _structured_destination(decision)
    return Consequences(
        action_key=key if key_ok else match_action_key(text),
        destination=place if place_ok else _detect_location_from_action(text),
        key_from_text=not key_ok,
        destination_from_text=not place_ok,
    )


def resolve_action_key(decision) -> str | None:
    """The action key a decision's consequences credit."""
    return resolve_consequences(decision).action_key


def resolve_destination(decision) -> str | None:
    """Where a decision's consequences take her, ``None`` for nowhere new."""
    return resolve_consequences(decision).destination


def moment_query(world_ctx: dict, needs: dict, goals: list, plan_step) -> str:
    """What this moment is about, as a recall query: her place and time of
    day, her three lowest needs, her active goals and the current plan step."""
    parts = [str(world_ctx.get("location") or ""), str(world_ctx.get("time_of_day") or "")]
    lowest = sorted((needs or {}).items(), key=lambda item: item[1])[:3]
    parts += [str(name).replace("_", " ") for name, _ in lowest]
    parts += [str(goal.get("description") or "") for goal in goals or [] if isinstance(goal, dict)]
    if isinstance(plan_step, dict):
        parts.append(str(plan_step.get("description") or ""))
    return " ".join(part for part in parts if part)


def remember_moment(person, now: datetime, query: str):
    """``(text, episodes recalled, seconds)`` of what she remembers now;
    ``(None, 0, seconds)`` without a memory or when recall fails. No LLM."""
    memory = getattr(person, "autobiography", None)
    if memory is None:
        return None, 0, 0.0
    started = time.perf_counter()
    try:
        text, count = memory.beat_section(query, now)
    except Exception as err:  # noqa: BLE001 - a memory failure must not stop a beat
        logger.warning("Recalling her own days failed; she decides without them: %s", err)
        return None, 0, time.perf_counter() - started
    return text, count, time.perf_counter() - started


@dataclass(frozen=True)
class Reading:
    """Her needs on both sides of what an action did."""
    needs_before: dict
    needs_after: dict
    satisfaction_before: float
    satisfaction_after: float


@dataclass(frozen=True)
class Felt:
    """Her emotions on both sides of what an action made her feel."""
    before: dict
    after: dict


def credit_contact(needs, executor, action_key: str | None) -> Reading:
    """Credit a contact with a friend and read her needs right before and right
    after, with no wait in between, so that nothing else that happened to her
    meanwhile is counted as the friend's doing."""
    def read():
        return {name: need.satisfaction for name, need in needs.needs.items()}, needs.get_overall_satisfaction()

    needs_before, satisfaction_before = read()
    if action_key:
        executor(action_key)
    needs_after, satisfaction_after = read()
    return Reading(needs_before, needs_after, satisfaction_before, satisfaction_after)


def check_prediction(prediction, needs_at_action: dict, needs_after_action: dict, performed: bool,
                     credited: bool, ceilings: dict):
    """``(outcome, comparison)`` of a prediction against what happened (pure).

    ``needs_after_action`` are read right after the action is credited and
    before decay, so only what the action did is compared. ``(None, None)``
    without a prediction.
    """
    if prediction is None:
        return None, None
    seen = SeenOutcome(bool(performed), bool(credited), tuple(improved_needs(needs_at_action, needs_after_action)))
    return seen, compare(prediction, seen, full_needs(needs_at_action, ceilings))


# How far finishing a plan takes its goal, by the goal's horizon: a
# short-term goal is reached; a longer one is only advanced (its next plan
# carries on).
PLAN_FINISH_ADVANCE = {"mid_term": 0.5, "long_term": 0.3}


def credit_completed_plan(plan, goal_system, amount=None):
    """Finishing a plan advances the goal it was made for, once, and reaches a
    short-term goal. ``amount`` overrides the advance. Returns the goal."""
    if plan is None or goal_system is None or getattr(plan, "goal_id", None) is None:
        return None
    for goal in getattr(goal_system, "goals", []):
        if goal.description == plan.goal_description and goal.is_active():
            if amount is None and goal.horizon == "short_term":
                goal.advance(1.0)
                goal.complete()
            else:
                goal.advance(amount if amount is not None else PLAN_FINISH_ADVANCE.get(goal.horizon, 0.3))
            return goal
    return None


def plan_evidence(decision: dict, matched_action, outcome, location, urgent) -> StepEvidence:
    """What a beat shows about her plan step (pure).

    In the described world what she attempted is what was credited
    (``matched_action``). In a real world the attempt is the key of the
    action the world ran and the credit only what the bridge says happened
    (``outcome.need_key``, ``None`` when it failed), and ``world_ok`` says
    whether it happened at all (``outcome.ok``); ``None`` in the described world.
    """
    world_ok = None
    if outcome is not None:
        action = getattr(outcome, "action", None)
        attempted = getattr(action, "need_key", None) if action is not None else None
        credited = outcome.need_key
        ok = getattr(outcome, "ok", None)
        world_ok = bool(ok) if ok is not None else credited is not None
    else:
        attempted = credited = matched_action
    return StepEvidence(
        attempted_key=attempted, credited_key=credited, location=location,
        defer_reason=defer_reason((decision or {}).get("plan_defer_reason")),
        urgent=dict(urgent or {}), world_ok=world_ok,
    )


# ---------------------------------------------------------------------------
# Main headless iteration
# ---------------------------------------------------------------------------

def run_single_iteration_headless(person, llm_json_mode, meta_cognitive_system, iteration, context):
    """Run a single simulation iteration without any Streamlit dependency.

    Args:
        person: Person instance.
        llm_json_mode: JSON-mode LLM for chains.
        meta_cognitive_system: MetaCognitiveSystem instance.
        iteration: Zero-based iteration index.
        context: Mutable dict replacing st.session_state. Keys:
            simulation_history (list), jenbina_location (str),
            debug_iterations (list), user_db, event_log (provided by the host).
            waiting: optional context-manager factory entered while this thread
            only waits for the LLM calls it runs in parallel, so the host can
            let a chat message be answered meanwhile.
            Optional: status (stage sink), sleep_config (RhythmConfig),
            proactive_target ((user_id, person_key)), world_provider (a real
            world such as MinecraftWorld) with world_memory (its saved dict);
            its perform is given her voice for a talk and still_hosting,
            still_hosting (callable; when it returns False the beat raises
            BeatAbandoned instead of acting in a real world), friends (the friend
            tables as this owner writes them; without them she is offered no
            talk there), world_state_factory
            (callable taking person_location and returning a WorldState, used
            instead of create_comprehensive_world_state; an evaluation replay
            passes one that reads its simulated clock), clock (callable giving
            "now" for recalling her own days; datetime.now by default). Without an event_log,
            user_db and user_id provide the legacy event-log fallback.

    Returns:
        Dict with needs_response, world_description, action_decision,
        state_response, person_dict, world_summary, iteration_duration,
        satisfaction_delta, matched_action, fell_asleep, proactive_sent_to,
        world_outcome (``None`` without a world provider), safety_check (the
        verdict taken before acting), held_back (True when that verdict
        stopped her: nothing was done and ``matched_action`` is ``None``),
        prediction (what the decision expected, ``None`` without a usable
        one) and prediction_check (how the outcome compared, with surprise;
        ``None`` when held back, asleep, unseen or without a prediction),
        recalled_episodes and recall_seconds (what she remembered before
        deciding, and how long recalling it took), plan_progress (what the
        plan step's evaluation found, ``None`` without one).

    Raises:
        BeatFailed: the decision had no usable chosen action. Nothing is
            recorded or credited.
        BeatAbandoned: her host stopped hosting her before she acted in a
            real world.
    """
    event_log = context.get("event_log")
    if event_log is None:
        event_log = EventLog(context.get("user_db"), context.get("user_id"))
        context["event_log"] = event_log

    def stage(text):
        sink = context.get("status")
        if sink is not None:
            try:
                sink.stage(text)
            except Exception:
                pass

    waiting = context.get("waiting") or nullcontext

    iteration_start_time = datetime.now()
    iter_num = iteration + 1

    # A real world, when the host supplies one, is looked at before anything
    # else: if it cannot be reached the beat stops here, before any LLM call.
    provider = context.get("world_provider")
    scene = None
    if provider is not None:
        stage("arriving in the world…")
        with _keeping_friends():
            scene = provider.observe(
                person, context.setdefault("world_memory", {}), context.get("sleep_config"),
                waiting=waiting, friends=context.get("friends"),
            )
    print(f"{'='*60}")
    print(f"  ITERATION {iter_num}")
    print(f"{'='*60}")

    # ── SNAPSHOT BEFORE ────────────────────────────────────────────
    needs_before = person.get_needs_snapshot()
    emotions_before = person.get_emotions_snapshot()
    satisfaction_before = person.maslow_needs.get_overall_satisfaction()
    print(f"  Snapshot | Satisfaction: {satisfaction_before:.1f}%")

    # ==================================================================
    # Stage 1: Environment
    # ==================================================================
    stage("sensing the world…")
    print(f"{'─'*40}")
    print(f"  Stage 1: Environment")
    print(f"{'─'*40}")
    person_dict = get_person_dict(person)
    current_location = context.get("jenbina_location", "Jenbina's House")
    if scene is not None:
        world = scene.world_state
    else:
        # A replay passes its own factory to see the world at simulated time.
        make_world = context.get("world_state_factory") or create_comprehensive_world_state
        world = make_world(person_location=current_location)
    world_summary = get_world_state_summary(world)
    if scene is not None:
        world_summary["body"] = scene.body
    print(f"  Person: {person.name} | Satisfaction: {satisfaction_before:.1f}%")
    print(f"  Location: {world_summary['location']['name']}")
    print(f"  Time: {world_summary['time']['time_of_day']}")
    print(f"  Weather: {world_summary['weather']['description']} ({world_summary['weather']['temperature']:.0f}C)")

    # ==================================================================
    # Stage 2: Perception & Context
    # ==================================================================
    stage("thinking…")
    print(f"{'─'*40}")
    print(f"  Stage 2: Perception & Context")
    print(f"{'─'*40}")

    # Prepare recent actions string for world chain
    prev_actions_list = []
    for record in context.get("simulation_history", [])[-6:]:
        action = (record.get("action_decision", {}) or {}).get("chosen_action")
        if action:
            prev_actions_list.append(action)
    recent_actions_str = "\n".join(f"- {a}" for a in prev_actions_list) or "None yet."
    # A real world describes itself: no LLM is asked to imagine the scene.
    world_chain = create_world_description_system(llm_json_mode) if scene is None else None

    # Plan, goals, working memory
    active_plan_step = None
    intention = "Nothing in particular."
    if person.planning_system is not None:
        result = person.planning_system.get_current_step()
        if result:
            _, step = result
            active_plan_step = {"description": step.description, "action_hint": step.action_hint}
            # The described world is told what she means to do, so it can offer a way to do it.
            intention = person.planning_system.format_intention()

    active_goals_data = []
    if person.goal_system is not None:
        goal_stats = person.goal_system.get_goal_stats()
        active_goals_data = goal_stats.get("goals", [])

    world_ctx_wm = {
        "location": world_summary.get("location", {}).get("name", ""),
        "time_of_day": world_summary.get("time", {}).get("time_of_day", ""),
        "weather": world_summary.get("weather", {}).get("description", ""),
    }

    needs_with_levels = {}
    for name, need in person.maslow_needs.needs.items():
        needs_with_levels[name] = {"satisfaction": need.satisfaction, "level": need.level.value}

    person.working_memory.update(
        needs=needs_with_levels,
        emotions=emotions_before,
        active_plan_step=active_plan_step,
        active_goals=active_goals_data,
        recent_experience=None,
        world_context=world_ctx_wm,
        sleep_satisfaction=person.maslow_needs.get_need_satisfaction("sleep"),
    )
    # When her body is in trouble she is told so plainly, for this moment only:
    # the working memory reaches every step of her decision.
    body_line = person.maslow_needs.body_state_line()
    if body_line:
        person.working_memory.add_note(body_line, cycles=1)

    wm_text = person.working_memory.format_for_prompt()

    # What she remembers of her own life, called up by what this moment is
    # about. Read from her life events only; no LLM call.
    clock = context.get("clock") or datetime.now
    remembered, recalled_count, recall_seconds = remember_moment(
        person, clock(), moment_query(world_ctx_wm, needs_before, active_goals_data, active_plan_step),
    )
    plan_text = person.planning_system.format_plan_for_prompt() if person.planning_system is not None else "No active plan."
    goals_text = person.goal_system.format_goals_for_prompt() if person.goal_system is not None else "No goals set yet."
    lessons_text = "No lessons learned yet."
    if person.learning_system is not None:
        lessons_text = person.learning_system.format_lessons_for_prompt(
            needs=needs_before, emotions=emotions_before
        )

    recent_actions = []
    for record in context.get("simulation_history", [])[-6:]:
        action = (record.get("action_decision", {}) or {}).get("chosen_action")
        if action:
            recent_actions.append(action)

    # Prepare inner monologue kwargs
    monologue_kwargs = None
    if person.inner_monologue is not None:
        recent_exp_list = None
        recent_exp_str = "No notable recent experiences."
        if person.learning_system is not None:
            stats = person.learning_system.get_learning_stats()
            recent_exp_list = stats.get("recent_experiences", [])
            if recent_exp_list:
                recent_exp_str = "\n".join(
                    f"- {e.get('action_taken', 'unknown')}: satisfaction "
                    f"{e.get('overall_satisfaction_before', 0):.0f}->{e.get('overall_satisfaction_after', 0):.0f}"
                    for e in recent_exp_list[-3:]
                )
        if remembered:
            recent_exp_str += "\n\nWhat I remember:\n" + remembered

        emotional_state_str = ", ".join(
            f"{name}: {val}" for name, val in emotions_before.items()
        )
        needs_summary_str = ", ".join(
            f"{name}: {sat:.0f}%" for name, sat in needs_before.items()
        )
        world_context_str = (
            f"Location: {world_summary.get('location', {}).get('name', 'Unknown')}, "
            f"Time: {world_summary.get('time', {}).get('time_of_day', 'unknown')}, "
            f"Weather: {world_summary.get('weather', {}).get('description', 'unknown')}"
        )
        if getattr(person, "social_interaction_tracker", None) is not None:
            # Without names: her thoughts land on the timeline every account sees.
            world_context_str += "\n" + person.social_interaction_tracker.format_for_prompt()

        last_action = "Nothing in particular."
        sim_history = context.get("simulation_history")
        if sim_history:
            prev = sim_history[-1].get("action_decision", {})
            if isinstance(prev, dict):
                last_action = prev.get("chosen_action", last_action)

        monologue_kwargs = dict(
            needs=needs_before,
            emotions=emotions_before,
            working_memory_str=wm_text,
            needs_summary_str=needs_summary_str,
            emotional_state_str=emotional_state_str,
            world_context_str=world_context_str,
            recent_action_str=last_action,
            recent_experiences_list=recent_exp_list,
            recent_experiences_str=recent_exp_str,
            lessons_learned_str=lessons_text,
            goals_str=goals_text,
        )

    # Her needs as they are, computed here: no LLM is asked to restate them.
    needs_response = person_dict["maslow_needs"]

    # ── Parallel LLM calls (world + monologue) ────────────────────
    print(f"  [2] Running world, monologue in parallel...")
    with ThreadPoolExecutor(max_workers=2) as executor:
        world_future = (
            executor.submit(world_chain, person, world, recent_actions=recent_actions_str, intention=intention)
            if world_chain is not None else None
        )
        if monologue_kwargs is not None:
            monologue_future = executor.submit(person.inner_monologue.think, **monologue_kwargs)
        else:
            monologue_future = None

        with waiting():
            world_response = (
                world_future.result() if world_future is not None else json.dumps(scene.description_data())
            )
            if monologue_future is not None:
                monologue_future.result()
    record_thought(event_log, person.inner_monologue)

    print(f"  World description complete")
    _print_json("World Description", world_response)
    print(f"  Recent actions for context ({len(recent_actions)}): {recent_actions}")

    # Curiosity system observation
    curiosity_text = "Curiosity is low; prioritize practical actions."
    if getattr(person, "curiosity_system", None) is not None:
        available_actions = []
        try:
            world_data = json.loads(world_response) if isinstance(world_response, str) else {}
            available_actions = world_data.get("list_of_actions", []) if isinstance(world_data, dict) else []
        except Exception:
            available_actions = []

        person.curiosity_system.observe_cycle(
            needs=needs_before,
            world_context=world_ctx_wm,
            available_actions=available_actions,
            recent_actions=recent_actions,
        )
        curiosity_text = person.curiosity_system.format_for_prompt()

    inner_voice_text = "No inner thoughts at the moment."
    if person.inner_monologue is not None:
        inner_voice_text = person.inner_monologue.format_for_prompt()
        print(f"  Inner monologue generated")

    # ==================================================================
    # Stage 3: Action Decision
    # ==================================================================
    stage("deciding…")
    print(f"{'─'*40}")
    print(f"  Stage 3: Action Decision")
    print(f"{'─'*40}")
    print(f"  Running meta-cognitive action chain...")

    action_response = create_meta_cognitive_action_chain(
        llm=llm_json_mode,
        person=person,
        world_description=world_response,
        meta_cognitive_system=meta_cognitive_system,
        world_state=world,
        # A real world offers about a dozen fixed actions: forbidding the last
        # six would forbid most of them, so only the latest counts as recent.
        recent_actions=recent_actions[-1:] if scene is not None else recent_actions,
        # A real world is moved through by its own actions, not by naming a place.
        destinations=() if scene is not None else None,
        remembered=remembered,
    )
    chosen = usable_choice(action_response)
    _print_json("Action Response", action_response)
    if chosen is None:
        # An unreadable or empty decision is a failed beat, not an action:
        # nothing is recorded or credited, and the host counts the failure.
        raise BeatFailed("Her decision had no usable chosen action.")
    print(f"  Action chosen: {chosen}")
    reasoning = str(action_response.get("reasoning", "") or "")

    # ── Safety gate: checked before anything is done ───────────────
    # An LLM call on this thread, like the decision's: the host lets go of
    # her mind while it waits. A failed or unreadable check fails closed.
    asimov_response = check_before_acting(create_asimov_check_system(llm_json_mode), chosen, reasoning)
    held_back = not asimov_response["compliant"]
    print(f"  Safety check: {'held back' if held_back else 'compliant'}")
    _print_json("Asimov Response", asimov_response)

    # What her needs and mood were just before acting: after the last wait
    # that precedes the action, so a chat answered while she was thinking is
    # not credited to what she does.
    needs_at_action = person.get_needs_snapshot()
    emotions_at_action = person.get_emotions_snapshot()
    satisfaction_at_action = person.maslow_needs.get_overall_satisfaction()

    action_executor = create_maslow_action_executor(person.maslow_needs, context.get("sleep_config"))
    # What she expects the action to do, checked against her real needs;
    # ``None`` when the decision gave no usable prediction.
    prediction = parse_prediction(action_response.get("prediction"), person.maslow_needs.needs)
    seen_outcome = prediction_check = None
    outcome = None
    consequences = None
    matched_action = None
    fell_asleep = False
    # A talk with a friend in a real world, and what it alone did to her. Both
    # stay ``None`` for everything else, which is judged by the whole beat.
    contact = None
    reading = felt = None
    if held_back:
        action_response["held_back"] = True
        action_response["outcome"] = held_back_outcome(asimov_response)
        print(f"  Held back from: {chosen}")
    elif scene is not None:
        # In a real world she is credited for what happened, not for what she said.
        stage("acting in the world…")
        still_hosting = context.get("still_hosting")
        if still_hosting is not None and not still_hosting():
            # Her host stopped while this beat was thinking. She is no longer
            # this process's to move, so nothing more is done in the world.
            raise BeatAbandoned("Her host stopped hosting her during this beat.")
        # Should she choose to talk with someone there, her lines are hers:
        # written by a voice that reads nothing told to her in private.
        from .environment.minecraft.conversation import Voice
        with _keeping_friends():
            outcome = provider.perform(
                scene, chosen, person, context["world_memory"], waiting=waiting,
                voice=Voice(person, llm_json_mode), keep_going=still_hosting,
                friends=context.get("friends"),
            )
        print(f"  World outcome ({'ok' if outcome.ok else 'not ok'}): {outcome.summary}")
        action_response["outcome"] = outcome.summary
        action_response["outcome_ok"] = outcome.ok
        matched_action = outcome.need_key
        contact = getattr(outcome, "contact", None)
    else:
        # The decision says what it means; the sentence is read only when it does not.
        consequences = resolve_consequences(action_response)
        matched_action = consequences.action_key
        if consequences.key_from_text:
            print(f"  No usable action_category ({action_response.get('action_category')!r}); "
                  f"matched the sentence instead: {matched_action}")
        if consequences.destination_from_text:
            print(f"  No usable destination ({action_response.get('destination')!r}); "
                  f"read the sentence instead: {consequences.destination}")

    if not held_back:
        if getattr(person, "curiosity_system", None) is not None:
            person.curiosity_system.update_after_action(chosen)
        sleep_config = context.get("sleep_config")
        fell_asleep = sleep_config is not None and should_fall_asleep(
            matched_action,
            world_summary.get("time", {}).get("time_of_day", ""),
            person.maslow_needs.get_need_satisfaction("sleep"),
            sleep_config,
        )
        def credit(key):
            effect_result = action_executor(key)
            print(f"  Action effect applied: {key} -> satisfied {effect_result.get('satisfied_needs', {})}")
            if outcome is not None:
                # Some effects carry a little hunger; in a real world only her body decides that.
                provider.sync_body(person, outcome.observation or scene.observation)

        effect_key = None if fell_asleep else matched_action
        if fell_asleep:
            print("  Falling asleep; sleep recovery will follow the clock")
        elif not matched_action:
            print(f"  No need-satisfaction mapping for action: {chosen}")
        if contact is not None:
            reading = credit_contact(person.maslow_needs, credit, effect_key)
        elif effect_key:
            credit(effect_key)

        # A talk in a real world was already recorded by the world, once, with who it was.
        talked_in_world = (outcome is not None and outcome.action is not None
                           and outcome.action.name == "talk")
        if (matched_action in _SOCIAL_ACTION_KEYS and not talked_in_world
                and getattr(person, "social_interaction_tracker", None) is not None):
            dominant = person.emotion_system.get_dominant_emotions(1)
            emotion = dominant[0]["name"].lower() if dominant else "neutral"
            person.social_interaction_tracker.record_social_action(
                action_description=chosen,
                emotional_tone=_tone_map.get(emotion, "neutral"),
            )

        # Detect location change
        new_location = outcome.place if outcome is not None else consequences.destination
        if new_location:
            old_location = context.get("jenbina_location", "Jenbina's House")
            if new_location != old_location:
                context["jenbina_location"] = new_location
                print(f"  Location changed: {old_location} -> {new_location}")
                record_move(event_log, old_location, new_location)

        # What she expected against what happened, before anything else moves
        # her needs. No comparison when she fell asleep (sleep is credited by
        # the clock later) or when a real world did not show her the result.
        if prediction is not None and not fell_asleep and not (outcome is not None and outcome.unseen):
            seen_outcome, prediction_check = check_prediction(
                prediction,
                reading.needs_before if reading else needs_at_action,
                reading.needs_after if reading else person.get_needs_snapshot(),
                performed=outcome.ok if outcome is not None else True,
                credited=matched_action is not None,
                ceilings=need_ceilings(person.maslow_needs),
            )
            print(f"  Prediction {'held' if prediction_check.held else 'failed'}: expected "
                  f"{list(prediction.improves)}, improved {list(seen_outcome.improved)}, "
                  f"surprise {prediction_check.surprise:.2f}")
            if getattr(person, "curiosity_system", None) is not None:
                person.curiosity_system.notice_surprise(chosen, prediction_check.surprise)

    # ==================================================================
    # Stage 4: How it felt
    # ==================================================================
    stage("reflecting…")
    print(f"{'─'*40}")
    print(f"  Stage 4: Analysis")
    print(f"{'─'*40}")
    if held_back:
        action_situation = (f"I wanted to: {chosen}. Reasoning: {reasoning} "
                            f"I held back and did not do it: {asimov_response.get('explanation', '')}")
    else:
        action_situation = f"Action taken: {chosen}. Reasoning: {reasoning}"
        if outcome is not None and outcome.summary:
            action_situation += f" What happened: {outcome.summary}"

    # After the action: a failure here must not undo the beat, whose effects
    # (and anything done in a real world) have already happened.
    try:
        emotion_adjustments = analyze_emotion_impact(
            llm=llm_json_mode,
            situation=action_situation,
            emotion_system=person.emotion_system,
            maslow_needs=person.maslow_needs,
        )
    except Exception as err:
        logger.warning("Emotion analysis failed after the action; no emotion adjustment this beat: %s", err)
        emotion_adjustments = {}

    if contact is not None:
        # Read around the adjustments alone, with nothing waited for between.
        felt_before = person.get_emotions_snapshot()
        person.emotion_system.apply_adjustments(emotion_adjustments or {})
        felt = Felt(felt_before, person.get_emotions_snapshot())
    elif emotion_adjustments:
        person.emotion_system.apply_adjustments(emotion_adjustments)

    if emotion_adjustments:
        record_mood(event_log, felt.before if felt else emotions_at_action,
                    felt.after if felt else person.get_emotions_snapshot(), "action")
        print(f"  Emotions: " + ", ".join(f"{k}: {v:+.0f}" for k, v in emotion_adjustments.items()))
        _print_json("Emotion Adjustments", emotion_adjustments)
    else:
        print(f"  No significant emotional changes")

    # ==================================================================
    # Stage 5: Learning & Updates
    # ==================================================================
    stage("learning…")
    print(f"{'─'*40}")
    print(f"  Stage 5: Learning & Updates")
    print(f"{'─'*40}")
    print(f"  Updating needs & decaying emotions...")
    if scene is not None:
        person.update_all_needs(skip_needs=provider.skip_needs)
    else:
        person.update_all_needs()

    needs_after = person.get_needs_snapshot()
    emotions_after = person.get_emotions_snapshot()
    satisfaction_after = person.maslow_needs.get_overall_satisfaction()
    sat_delta = satisfaction_after - satisfaction_at_action
    state_response = summarize_state_change(needs_at_action, needs_after, satisfaction_at_action, satisfaction_after)
    chosen_action = chosen
    # A contact put its own event on the timeline, together with the talk.
    if contact is None:
        record_action(event_log, action_response, satisfaction_at_action, satisfaction_after, world_summary)
    # What the action did, as learning, goals and plans see it.
    if reading is None:
        reading = Reading(needs_at_action, needs_after, satisfaction_at_action, satisfaction_after)
    if felt is None:
        felt = Felt(emotions_at_action, emotions_after)
    done = chosen_action if contact is None else outcome_sentence(contact)
    record_surprise(event_log, chosen, prediction, seen_outcome, prediction_check, NOTABLE_SURPRISE)
    world_ctx = {
        "location": world_summary.get("location", {}).get("name", "unknown"),
        "time_of_day": world_summary.get("time", {}).get("time_of_day", "unknown"),
        "weather": world_summary.get("weather", {}).get("description", "unknown"),
    }
    # The planner is told what this world offers, so plan steps are doable here:
    # in a real world a step's category is one of the keys its scene offers and
    # it names no place; in the described world any key and any known place.
    plan_ctx = dict(world_ctx, possible_actions="; ".join(scene.labels)) if scene is not None else world_ctx
    plan_categories = sorted({a.need_key for a in scene.actions}) if scene is not None else None
    plan_places = () if scene is not None else None

    lesson_stats = {}
    experience = None
    plan_progress = None
    goals_before = snapshot_goals(person.goal_system)

    # Held back, she did nothing: there is no experience to learn from, no
    # plan step taken and no goal advanced.
    if person.learning_system is not None and not held_back:
        print(f"  Recording experience...")
        experience = person.learning_system.record_experience(
            action_taken=done,
            action_reasoning=reasoning,
            needs_before=reading.needs_before,
            needs_after=reading.needs_after,
            emotions_before=felt.before,
            emotions_after=felt.after,
            world_context=world_ctx,
            overall_satisfaction_before=reading.satisfaction_before,
            overall_satisfaction_after=reading.satisfaction_after,
            goal_ids=action_response.get("goal_ids"),
            plan_step=action_response.get("plan_step"),
            lesson_ids=action_response.get("lesson_ids"),
            prediction=prediction if prediction_check is not None else None,
            outcome=seen_outcome,
            comparison=prediction_check,
            failed=contact is not None and not contact.answered,
        )

        delta_icon = "UP" if sat_delta >= 0 else "DOWN"
        print(f"  {delta_icon} Satisfaction: {satisfaction_at_action:.1f}% -> {satisfaction_after:.1f}% ({sat_delta:+.1f}%)")
        stats = person.learning_system.get_learning_stats()
        print(f"  Lessons: {stats['active_lessons']} active | {stats['total_experiences']} total experiences")

        if person.goal_system is not None:
            print(f"  Updating goal progress...")
            person.goal_system.set_experiences(person.learning_system.experiences)
            advanced_goals = person.goal_system.update_progress(experience)
            if advanced_goals:
                for g in advanced_goals:
                    print(f"  Goal advanced: {g.description} -> {g.progress:.0%}")

            if person.goal_system.should_generate():
                person.goal_system.reset_generation_counter()
                needs_dict = {name: need.satisfaction for name, need in person.maslow_needs.needs.items()}
                emotions_dict = person.get_emotions_snapshot()
                personality = person.maslow_needs.personality_traits
                lesson_stats = person.learning_system.get_learning_stats()
                person.goal_system.generate_goals(
                    needs=needs_dict,
                    emotions=emotions_dict,
                    personality_traits=personality,
                    lessons=lesson_stats.get("lessons", []),
                )

        if person.planning_system is not None:
            print(f"  Evaluating plan progress...")
            step_before = person.planning_system.get_current_step()
            step_result = person.planning_system.evaluate_step(
                experience, plan_evidence(action_response, matched_action, outcome,
                                          context.get("jenbina_location"),
                                          urgent_needs(person.maslow_needs, reading.needs_before)),
            )
            plan_progress = person.planning_system.last_evaluation
            if step_before:
                plan_before, step_obj = step_before
                record_plan_step(event_log, step_result, plan_before.goal_description, step_obj.description)
                if plan_before.status == "completed":
                    record_plan_finished(event_log, plan_before)
                    credit_completed_plan(plan_before, person.goal_system)
                    print(f"  Plan completed: {plan_before.goal_description}")
            if step_result == "step_completed":
                print(f"  Plan step completed!")
                current = person.planning_system.get_current_step()
                if current:
                    _, next_step = current
                    print(f"  Next step: {next_step.description}")
            elif step_result == "step_overridden":
                print(f"  Plan step set aside ({(plan_progress or {}).get('reason') or 'no reason'}).")
            elif step_result == "step_suspended":
                print(f"  Plan step set aside for an urgent need; the plan waits.")

            replan_result = person.planning_system.check_for_replan(
                needs=needs_after, world_context=plan_ctx, categories=plan_categories, places=plan_places,
            )
            if replan_result is not None:
                record_replan(event_log, replan_result)
                print(f"  Replanned: {replan_result.goal_description}")
                print(f"  Next step: {next_step_description(replan_result)}")

            if person.goal_system is not None:
                for idx, goal in enumerate(person.goal_system.goals):
                    if not goal.is_active():
                        continue
                    if person.planning_system.get_plan_for_goal(idx) is not None:
                        continue
                    should_plan = goal.horizon == "short_term"
                    if not should_plan:
                        low_source = any(
                            needs_after.get(n, 100) < 50
                            for n in goal.source_needs
                        )
                        should_plan = low_source
                    if should_plan:
                        person.planning_system.create_plan(
                            goal_description=goal.description,
                            goal_id=idx,
                            needs=needs_after,
                            emotions=emotions_after,
                            world_context=plan_ctx,
                            lessons=lesson_stats.get("lessons", []),
                            categories=plan_categories,
                            places=plan_places,
                            goal_horizon=goal.horizon,
                        )

    # Identity updates
    # Goal events once, after plans had their say (finishing a plan advances its goal)
    record_goal_changes(event_log, goals_before, snapshot_goals(person.goal_system))

    if getattr(person, "self_narrative", None) is not None and not held_back:
        if experience is None:
            experience = SimpleNamespace(
                action_taken=done,
                action_reasoning=reasoning,
                overall_satisfaction_before=reading.satisfaction_before,
                overall_satisfaction_after=reading.satisfaction_after,
                timestamp=time.time(),
            )
            lessons_for_identity = []
        else:
            lessons_for_identity = person.learning_system.lessons if person.learning_system is not None else []
        person.self_narrative.integrate_experience(experience, lessons_for_identity)

    # ==================================================================
    # Debug data storage
    # ==================================================================
    debug_entry = {
        "iteration": iter_num,
        "timestamp": datetime.now().isoformat(),
        "needs_response": needs_response,
        "world_response": world_response,
        "action_response": action_response,
        "asimov_response": asimov_response,
        "state_response": state_response,
        "emotion_adjustments": emotion_adjustments,
        "meta_cognitive_stats": meta_cognitive_system.get_meta_cognitive_stats(),
        "working_memory_stats": person.working_memory.get_stats(),
        "identity_stats": person.self_narrative.get_stats() if getattr(person, "self_narrative", None) else None,
        "learning_stats": person.learning_system.get_learning_stats() if person.learning_system else None,
        "person_dict": person_dict,
        "world_summary": world_summary,
        "curiosity_stats": person.curiosity_system.get_stats() if getattr(person, "curiosity_system", None) else None,
        "social_interaction_stats": (
            # Names included: shown only on the admin's Debug Info page.
            person.social_interaction_tracker.get_full_stats()
            if getattr(person, "social_interaction_tracker", None) else None
        ),
    }
    context.setdefault("debug_iterations", []).append(debug_entry)

    # ==================================================================
    # Proactive message check (headless)
    # ==================================================================
    proactive_sent_to = None
    still_hosting = context.get("still_hosting")

    def make_sure_she_is_still_ours():
        # The beat may have outlived its host's claim on her; then she is not
        # this process's to speak for.
        if still_hosting is not None and not still_hosting():
            raise BeatAbandoned("Her host stopped hosting her during this beat.")

    try:
        target = context.get("proactive_target")
        triggers = _check_proactive_triggers(person, target[1]) if target is not None else None
        if triggers:
            make_sure_she_is_still_ours()
            user_id, person_key = target
            recent_actions_for_msg, world_context_for_msg = history_context(
                context.get("simulation_history", [])
            )

            proactive_llm = context.get("_proactive_llm")
            if proactive_llm is None:
                proactive_llm = get_llm(provider="openai", temperature=1)
                context["_proactive_llm"] = proactive_llm

            # Built only from her own state and this person's own data.
            user_db = context.get("user_db")
            message = generate_proactive_message(
                person, proactive_llm, triggers,
                display_name=_display_name(user_db, user_id),
                person_key=person_key,
                recent_actions=recent_actions_for_msg,
                world_context=world_context_for_msg,
            )
            if message:
                make_sure_she_is_still_ours()
                person.send_message(person_key, message, "proactive")
                if person.social_cognition is not None:
                    person.social_cognition.get_or_create_model(person_key).last_proactive_at = datetime.now()
                proactive_sent_to = person_key
                # Store in SQLite if available
                if user_db is not None:
                    user_db.store_message(user_id, "Jenbina", message, "proactive_message")
                print(f"  Proactive message sent ({len(message)} chars)")
    except BeatAbandoned:
        raise
    except Exception as e:
        print(f"  Proactive message check failed: {e}")

    if outcome is not None and outcome.observation is not None:
        # What the rail shows until the next beat is where she is and how her
        # body is now, after the action, not what she saw before it.
        after = provider.scene_after(outcome.observation, context["world_memory"])
        world_summary = get_world_state_summary(after.world_state)
        world_summary["body"] = after.body
    elif outcome is not None and outcome.unseen:
        # She did not see how the action ended; this is the world from before it.
        world_summary["last_seen"] = True

    iteration_duration = (datetime.now() - iteration_start_time).total_seconds()
    print(f"{'='*60}")
    print(f"  ITERATION {iter_num} COMPLETE — {iteration_duration:.2f}s")
    print(f"{'='*60}")

    return {
        "needs_response": needs_response,
        "world_description": world_response,
        "action_decision": action_response,
        "state_response": state_response,
        "person_dict": person_dict,
        "world_summary": world_summary,
        "iteration_duration": iteration_duration,
        "satisfaction_delta": sat_delta,
        "matched_action": matched_action,
        "fell_asleep": fell_asleep,
        "proactive_sent_to": proactive_sent_to,
        "world_outcome": outcome.to_dict() if outcome is not None else None,
        "safety_check": asimov_response,
        "held_back": held_back,
        "prediction": prediction.to_dict() if prediction is not None else None,
        "prediction_check": (dict(prediction_check.to_dict(), outcome=seen_outcome.to_dict())
                             if prediction_check is not None else None),
        "recalled_episodes": recalled_count,
        "recall_seconds": recall_seconds,
        "plan_progress": plan_progress,
    }
