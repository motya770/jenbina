"""Planning system for Jenbina — decomposes goals into multi-step plans.

A plan step carries the same structure a decision does: an
``action_category`` (an executor action key, or in a real world one of the
keys its scene offers) and a ``destination`` (a known place). The planner is
told the valid values; an invalid or missing one is stored as ``None`` and
the step's text hint stays the fallback, as with the decide contract.

How a step is judged (``evaluate_step``):

* With structure and evidence of what happened (``StepEvidence``), the step
  counts as followed when what she actually did matches it (the category she
  attempted, and being at the destination when it names one), whatever the
  decision claimed. It is completed when the world credited that category
  (and she is at the destination), not when satisfaction merely did not drop.
* Without structure (or without evidence) the decision's ``plan_step`` claim,
  else the text hint, decides as before, and a followed step is completed
  when overall satisfaction did not drop and, when a real world reported an
  outcome (``StepEvidence.world_ok``), the world says the action happened.

A step she did not follow is a deferral with a reason from ``DEFER_REASONS``.
An ``urgent_need`` deferral confirmed by her needs (``urgent_needs``, and
what she did serves one of them) suspends the plan without counting against
it, and its cycles do not count toward being stuck; it resumes when she
follows the step again. Every other deferral counts toward
``OVERRIDE_THRESHOLD``, and ``plan_obsolete`` asks for a replan at
once. A replan keeps the completed steps.
"""
import time
from dataclasses import dataclass, field, fields, replace
from typing import Dict, List, Any, Optional, Sequence

from langchain.prompts import PromptTemplate
from langchain.schema import HumanMessage

from ..fix_llm_json import fix_llm_json
from ..needs.maslow_decision_chain import ACTION_KEYS, ACTION_MEANINGS, action_effects
from ..needs.maslow_needs import NeedLevel


# Why a decision may set the current plan step aside.
URGENT_NEED, NOT_POSSIBLE, PLAN_OBSOLETE = "urgent_need", "not_possible", "plan_obsolete"
DEFER_REASONS = (URGENT_NEED, NOT_POSSIBLE, PLAN_OBSOLETE)

# The order in which plans are worked on: the goal's horizon, then age.
HORIZON_ORDER = {"short_term": 0, "mid_term": 1, "long_term": 2}


def _canonical(value: str) -> str:
    return " ".join(str(value).replace("\u2019", "'").split()).lower()


def step_text(value) -> Optional[str]:
    """``value`` as a step's text when it is a non-empty string, else ``None``
    (null, a number, a list and blank text alike)."""
    if not isinstance(value, str):
        return None
    value = value.strip()
    return value or None


def valid_category(value, categories: Sequence[str]) -> Optional[str]:
    """The category a step names when it is one of ``categories``, else ``None``
    ("none", null and anything unknown alike)."""
    if not isinstance(value, str):
        return None
    value = _canonical(value)
    return value if value in categories else None


def valid_place(value, places: Sequence[str]) -> Optional[str]:
    """The place a step names, spelt as in ``places``, else ``None``."""
    if not isinstance(value, str):
        return None
    known = {_canonical(name): name for name in places}
    return known.get(_canonical(value))


def defer_reason(value) -> Optional[str]:
    """A decision's ``plan_defer_reason`` when it is one of ``DEFER_REASONS``."""
    if not isinstance(value, str):
        return None
    value = _canonical(value).replace(" ", "_")
    return value if value in DEFER_REASONS else None


def urgent_needs(maslow_needs, satisfactions: Optional[Dict[str, float]] = None) -> Dict[str, float]:
    """The needs that may come before a plan: ``{name: satisfaction}``.

    Read from her needs' own notions: a physiological need that is low
    (``MaslowNeed.is_low``), a safety need that is critical
    (``is_critical``), and any need her body is deprived of
    (``deprived_needs``). Higher needs never interrupt a plan. ``satisfactions``
    (a snapshot) replaces the live values when given.
    """
    if maslow_needs is None:
        return {}
    urgent: Dict[str, float] = {}
    try:
        for name, need in maslow_needs.needs.items():
            if satisfactions and name in satisfactions:
                need = replace(need, satisfaction=float(satisfactions[name]))
            if ((need.level == NeedLevel.PHYSIOLOGICAL and need.is_low())
                    or (need.level == NeedLevel.SAFETY and need.is_critical())):
                urgent[name] = float(need.satisfaction)
        for name in maslow_needs.deprived_needs(include_grace=True):
            if name in maslow_needs.needs:
                urgent.setdefault(name, float((satisfactions or {}).get(name, maslow_needs.needs[name].satisfaction)))
    except Exception:  # noqa: BLE001 - a stand-in without needs has nothing urgent
        return {}
    return urgent


def serves(action_key: Optional[str], needs: Sequence[str]) -> bool:
    """Whether the executor's effect of ``action_key`` reaches any of ``needs``."""
    if not action_key:
        return False
    effects = action_effects(1.0).get(action_key, {})
    return any(name in effects for name in needs)


@dataclass(frozen=True)
class StepEvidence:
    """What a beat shows about the current step.

    ``attempted_key``: the category of what she tried (the decision's
    resolved key; in a real world the key of the action the world ran).
    ``credited_key``: the category the world credited (in a real world
    only what the bridge says happened). ``location``: where she is after
    acting. ``defer_reason``: the decision's reason for setting the step
    aside. ``urgent``: her urgent needs when she decided (``urgent_needs``).
    ``world_ok``: in a real world, whether the world says the action
    happened; ``None`` in the described world (no world reports an outcome).
    """
    attempted_key: Optional[str] = None
    credited_key: Optional[str] = None
    location: Optional[str] = None
    defer_reason: Optional[str] = None
    urgent: Dict[str, float] = field(default_factory=dict)
    world_ok: Optional[bool] = None


# ---------------------------------------------------------------------------
# Data structures
# ---------------------------------------------------------------------------

@dataclass
class PlanStep:
    """A single step in a plan."""
    description: str
    action_hint: str
    expected_outcome: str
    estimated_cycles: int = 2
    actual_cycles: int = 0
    status: str = "pending"  # "pending" | "active" | "completed" | "failed"
    failure_reason: str = ""
    # What the step means, checked against the closed sets; None when the
    # planner gave nothing usable (the text hint is the fallback).
    action_category: Optional[str] = None
    destination: Optional[str] = None

    def __post_init__(self):
        # The texts are always strings: a hint without usable text falls back
        # to the description (and the other way round), so nothing that reads
        # them (evaluate_step, the prompts) can fail on them. Builders drop a
        # step without a usable description before it gets here
        # (``PlanStep.restore``, ``PlanningSystem._build_steps``).
        description = step_text(self.description)
        hint = step_text(self.action_hint)
        self.description = description or hint or ""
        self.action_hint = hint or description or ""
        self.expected_outcome = step_text(self.expected_outcome) or ""

    @property
    def has_structure(self) -> bool:
        return bool(self.action_category or self.destination)

    def to_dict(self) -> dict:
        return {
            "description": self.description,
            "action_hint": self.action_hint,
            "expected_outcome": self.expected_outcome,
            "estimated_cycles": self.estimated_cycles,
            "actual_cycles": self.actual_cycles,
            "status": self.status,
            "failure_reason": self.failure_reason,
            "action_category": self.action_category,
            "destination": self.destination,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PlanStep":
        # A step saved before a field existed gets its default.
        # A missing hint or outcome is filled in like an unusable one.
        known = {f.name for f in fields(cls)}
        values = {k: v for k, v in data.items() if k in known}
        values.setdefault("action_hint", None)
        values.setdefault("expected_outcome", "")
        return cls(**values)

    @classmethod
    def restore(cls, data) -> Optional["PlanStep"]:
        """A saved step, or ``None`` when it has no usable description."""
        if not isinstance(data, dict) or step_text(data.get("description")) is None:
            return None
        return cls.from_dict(data)


@dataclass
class Plan:
    """An ordered sequence of steps to achieve a goal."""
    goal_description: str
    goal_id: int
    steps: List[PlanStep] = field(default_factory=list)
    current_step_index: int = 0
    status: str = "active"  # "active" | "completed" | "failed" | "replanned"
    times_replanned: int = 0
    created_at: float = field(default_factory=time.time)
    consecutive_overrides: int = 0  # deferrals in a row that count against the plan
    goal_horizon: Optional[str] = None
    # Set aside for an urgent need; cleared when she follows the step again.
    suspended: bool = False
    interruptions: int = 0
    # Deferrals by reason ("none" for a deferral without a usable reason).
    deferrals: Dict[str, int] = field(default_factory=dict)
    # A replan the plan asked for (the plan no longer makes sense); "" for none.
    replan_reason: str = ""

    MAX_REPLANS = 3

    def get_current_step(self) -> Optional[PlanStep]:
        if self.status != "active":
            return None
        if 0 <= self.current_step_index < len(self.steps):
            return self.steps[self.current_step_index]
        return None

    def advance(self):
        """Mark current step completed and move to next."""
        step = self.get_current_step()
        if step:
            step.status = "completed"
        self.current_step_index += 1
        self.consecutive_overrides = 0
        self.suspended = False
        if self.current_step_index >= len(self.steps):
            self.status = "completed"
        else:
            self.steps[self.current_step_index].status = "active"

    def fail_current_step(self, reason: str):
        step = self.get_current_step()
        if step:
            step.status = "failed"
            step.failure_reason = reason

    def get_completed_steps(self) -> List[PlanStep]:
        return [s for s in self.steps if s.status == "completed"]

    def to_dict(self) -> dict:
        return {
            "goal_description": self.goal_description,
            "goal_id": self.goal_id,
            "steps": [s.to_dict() for s in self.steps],
            "current_step_index": self.current_step_index,
            "status": self.status,
            "times_replanned": self.times_replanned,
            "created_at": self.created_at,
            "consecutive_overrides": self.consecutive_overrides,
            "goal_horizon": self.goal_horizon,
            "suspended": self.suspended,
            "interruptions": self.interruptions,
            "deferrals": dict(self.deferrals),
            "replan_reason": self.replan_reason,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Plan":
        plan = cls(
            goal_description=data["goal_description"],
            goal_id=data["goal_id"],
            current_step_index=data.get("current_step_index", 0),
            status=data.get("status", "active"),
            times_replanned=data.get("times_replanned", 0),
            created_at=data.get("created_at", time.time()),
            consecutive_overrides=data.get("consecutive_overrides", 0),
            goal_horizon=data.get("goal_horizon"),
            suspended=bool(data.get("suspended", False)),
            interruptions=data.get("interruptions", 0),
            deferrals=dict(data.get("deferrals") or {}),
            replan_reason=data.get("replan_reason", "") or "",
        )
        # A saved step without a usable description is dropped; the index
        # keeps pointing at the same step (or at the one after a dropped one).
        steps, dropped = [], False
        for position, saved in enumerate(data.get("steps") or []):
            step = PlanStep.restore(saved)
            if step is not None:
                steps.append(step)
                continue
            dropped = True
            if position < plan.current_step_index:
                plan.current_step_index -= 1
        plan.steps = steps
        if dropped and plan.status == "active":
            if not 0 <= plan.current_step_index < len(steps):
                # Nothing usable is left to do: the plan cannot go on.
                plan.status = "failed"
            elif steps[plan.current_step_index].status == "pending":
                steps[plan.current_step_index].status = "active"
        return plan


# ---------------------------------------------------------------------------
# LLM prompts
# ---------------------------------------------------------------------------

_STEP_FIELDS = """Return ONLY a JSON object with a "steps" array. Each step must have:
- "description": what to do
- "action_hint": a short action phrase the person should take
- "expected_outcome": what success looks like
- "estimated_cycles": how many simulation cycles this step should take (1-5)
- "action_category": exactly one category name from the list above that the step's action falls under, or "none"
- "destination": exactly one name from Places if the step means being there, or null"""

PLAN_GENERATION_PROMPT = PromptTemplate(
    input_variables=["goal_description", "needs_summary", "emotions_summary", "world_context", "learned_lessons",
                     "action_categories", "places"],
    template="""You are helping a virtual person create a step-by-step plan to achieve a goal.

Goal: {goal_description}

Current Needs (name: satisfaction%):
{needs_summary}

Current Emotions:
{emotions_summary}

World Context:
{world_context}

Lessons Learned:
{learned_lessons}

Action categories (the need an action mainly serves):
{action_categories}

Places: {places}

Decompose this goal into 2-6 sequential steps. Each step should be a concrete action.
Think about prerequisites: what needs to happen first before later steps can succeed.
For example, "eat food" might require "go to store" which requires "earn money" which requires "find work".

""" + _STEP_FIELDS + """

Example:
{{"steps": [{{"description": "Go to the grocery store", "action_hint": "walk to grocery store", "expected_outcome": "be at the store", "estimated_cycles": 1, "action_category": "none", "destination": null}}]}}

Return the JSON:""",
)

REPLAN_PROMPT = PromptTemplate(
    input_variables=["goal_description", "completed_steps", "failed_step", "failure_reason", "needs_summary",
                     "world_context", "action_categories", "places"],
    template="""A virtual person's plan hit an obstacle. Help them replan from their current state.

Original Goal: {goal_description}

Steps Completed So Far:
{completed_steps}

Failed Step: {failed_step}
Failure Reason: {failure_reason}

Current Needs (name: satisfaction%):
{needs_summary}

World Context:
{world_context}

Action categories (the need an action mainly serves):
{action_categories}

Places: {places}

Generate a NEW plan starting from the current state (after completed steps).
The new plan should work around the obstacle that caused the failure.
Use 2-6 steps.

""" + _STEP_FIELDS + """

Return the JSON:""",
)


def format_categories(categories: Sequence[str]) -> str:
    """One line per category with its meaning."""
    return "\n".join(
        f"- {key}: {ACTION_MEANINGS[key]}" if key in ACTION_MEANINGS else f"- {key}" for key in categories
    ) or "- none"


def format_places(places: Sequence[str]) -> str:
    return "; ".join(places) if places else "none here (destination is always null)"


def _default_places() -> tuple:
    from ..environment.location_system import known_location_names
    return known_location_names()


# ---------------------------------------------------------------------------
# PlanningSystem
# ---------------------------------------------------------------------------

class PlanningSystem:
    """Decomposes goals into plans and tracks execution across cycles."""

    MAX_ACTIVE_PLANS = 3
    STUCK_MULTIPLIER = 2.0
    OVERRIDE_THRESHOLD = 3

    def __init__(self, llm):
        self.llm = llm
        self.plans: List[Plan] = []
        # What the last evaluate_step found (not saved): result, followed,
        # claim, reason, excused, structured.
        self.last_evaluation: Optional[Dict[str, Any]] = None

    # -- plan creation ------------------------------------------------------

    @staticmethod
    def _closed_sets(categories, places) -> tuple:
        categories = tuple(ACTION_KEYS if categories is None else categories)
        places = tuple(_default_places() if places is None else places)
        return categories, places

    def _build_steps(self, steps_data: list, categories: Sequence[str], places: Sequence[str]) -> List[PlanStep]:
        steps = []
        for item in steps_data[:6]:
            description = step_text(item.get("description")) if isinstance(item, dict) else None
            if description is None:
                continue
            try:
                cycles = max(1, min(5, int(item.get("estimated_cycles", 2))))
            except (TypeError, ValueError):
                cycles = 2
            steps.append(PlanStep(
                description=description,
                action_hint=step_text(item.get("action_hint")) or description,
                expected_outcome=step_text(item.get("expected_outcome")) or "",
                estimated_cycles=cycles,
                action_category=valid_category(item.get("action_category"), categories),
                destination=valid_place(item.get("destination"), places),
            ))
        return steps

    def create_plan(
        self,
        goal_description: str,
        goal_id: int,
        needs: Dict[str, float],
        emotions: Dict[str, float],
        world_context: Dict[str, str],
        lessons: List[dict],
        categories: Optional[Sequence[str]] = None,
        places: Optional[Sequence[str]] = None,
        goal_horizon: Optional[str] = None,
    ) -> Optional[Plan]:
        """Use LLM to decompose a goal into steps.

        ``categories`` are the action categories a step may name (the
        executor's keys by default; in a real world the keys its scene
        offers) and ``places`` the destinations (the described world's places
        by default; none in a real world).
        """
        # Don't create if goal already has a plan
        if self.get_plan_for_goal(goal_id) is not None:
            return None

        # Don't exceed max active plans
        active_count = len([p for p in self.plans if p.status == "active"])
        if active_count >= self.MAX_ACTIVE_PLANS:
            return None

        categories, places = self._closed_sets(categories, places)
        needs_summary = "\n".join(f"- {k}: {v:.1f}%" for k, v in needs.items())
        emotions_summary = "\n".join(f"- {k}: {v}" for k, v in emotions.items())
        world_str = "\n".join(f"- {k}: {v}" for k, v in world_context.items()) or "No context."
        lessons_str = "\n".join(
            f"- {l.get('description', '')} (confidence: {l.get('confidence', 0):.2f})"
            for l in lessons
        ) or "None yet."

        prompt_text = PLAN_GENERATION_PROMPT.format(
            goal_description=goal_description,
            needs_summary=needs_summary,
            emotions_summary=emotions_summary,
            world_context=world_str,
            learned_lessons=lessons_str,
            action_categories=format_categories(categories),
            places=format_places(places),
        )

        try:
            response = self.llm.invoke([HumanMessage(content=prompt_text)])
            response_text = response.content if hasattr(response, "content") else str(response)
            parsed = fix_llm_json(broken_json=response_text, llm_json_mode=self.llm)

            steps_data = self._extract_steps(parsed)
            if not steps_data:
                return None

            plan = Plan(goal_description=goal_description, goal_id=goal_id, goal_horizon=goal_horizon)
            plan.steps = self._build_steps(steps_data, categories, places)

            if not plan.steps:
                return None

            # Activate first step
            plan.steps[0].status = "active"
            self.plans.append(plan)
            return plan
        except Exception:
            return None

    def _extract_steps(self, parsed) -> Optional[list]:
        """Extract steps array from various LLM response formats."""
        if isinstance(parsed, dict):
            for key in ("steps", "plan", "results"):
                if key in parsed and isinstance(parsed[key], list):
                    return parsed[key]
            return None
        if isinstance(parsed, list):
            return parsed
        return None

    # -- current step -------------------------------------------------------

    def get_current_step(self) -> Optional[tuple]:
        """Return (plan, step) for the highest-priority active plan: the
        nearest goal horizon first (a plan saved without one after them),
        then the oldest plan."""
        active_plans = [p for p in self.plans if p.status == "active"]
        if not active_plans:
            return None

        active_plans.sort(key=lambda p: (HORIZON_ORDER.get(p.goal_horizon, len(HORIZON_ORDER)), p.created_at))

        for plan in active_plans:
            step = plan.get_current_step()
            if step:
                return (plan, step)
        return None

    # -- step evaluation ----------------------------------------------------

    def evaluate_step(self, experience, evidence: Optional[StepEvidence] = None) -> Optional[str]:
        """Evaluate current step after a cycle. Returns status string or None:
        ``step_completed``, ``step_in_progress``, ``step_overridden`` (set
        aside, counted against the plan) or ``step_suspended`` (set aside for
        a confirmed urgent need, not counted).

        With ``evidence`` and a structured step, following and completing
        are judged from what happened (see the module docstring). Otherwise
        the decision's answer (``experience.plan_step``: ``"follow"`` or
        ``"defer"``) says whether it followed the step; without that answer,
        the step counts as followed when its action hint and the action's text
        contain each other, and a followed step completes when satisfaction
        did not drop.
        """
        self.last_evaluation = None
        result = self.get_current_step()
        if result is None:
            return None

        plan, step = result
        claim = getattr(experience, "plan_step", None)
        structured = evidence is not None and step.has_structure
        if structured:
            location_ok = step.destination is None or evidence.location == step.destination
            action_matched = location_ok and (
                step.action_category is None or evidence.attempted_key == step.action_category)
        elif claim == "follow":
            action_matched = True
        elif claim == "defer":
            action_matched = False
        else:
            action_lower = experience.action_taken.lower()
            hint_lower = step.action_hint.lower()
            action_matched = hint_lower in action_lower or action_lower in hint_lower

        reason = None
        excused = False
        if action_matched:
            plan.consecutive_overrides = 0
            plan.suspended = False
            if structured:
                done = location_ok and (
                    step.action_category is None or evidence.credited_key == step.action_category)
            else:
                sat_delta = experience.overall_satisfaction_after - experience.overall_satisfaction_before
                # In a real world only what the world says happened completes it.
                done = sat_delta >= 0 and (evidence is None or evidence.world_ok is not False)
            if done:
                plan.advance()
                status = "step_completed"
            else:
                # Tried, but it did not happen (or the outcome was negative) — keep trying
                status = "step_in_progress"
        elif evidence is None:
            # Without evidence every deferral counts, as before.
            plan.consecutive_overrides += 1
            status = "step_overridden"
        else:
            # A "follow" claim that does not match what she did is no reason.
            reason = evidence.defer_reason if claim != "follow" else None
            plan.deferrals[reason or "none"] = plan.deferrals.get(reason or "none", 0) + 1
            excused = (reason == URGENT_NEED and bool(evidence.urgent)
                       and serves(evidence.attempted_key, list(evidence.urgent)))
            if excused:
                plan.suspended = True
                plan.interruptions += 1
                status = "step_suspended"
            else:
                plan.consecutive_overrides += 1
                if reason == PLAN_OBSOLETE:
                    plan.replan_reason = "the plan no longer makes sense"
                status = "step_overridden"

        # A followed step counts the cycle; an unstructured step also counts
        # the ones set aside (as before), except an excused suspension, which
        # never counts toward being stuck.
        if action_matched or (not structured and not excused):
            step.actual_cycles += 1

        self.last_evaluation = {
            "result": status, "followed": bool(action_matched), "claim": claim, "reason": reason,
            "excused": excused, "structured": structured,
        }
        return status

    def check_for_replan(
        self,
        needs: Dict[str, float],
        world_context: Dict[str, str],
        categories: Optional[Sequence[str]] = None,
        places: Optional[Sequence[str]] = None,
    ) -> Optional[Plan]:
        """Check if any active plan needs replanning. Returns replanned Plan or None."""
        result = self.get_current_step()
        if result is None:
            return None

        plan, step = result
        stuck = (
            step.estimated_cycles > 0
            and step.actual_cycles > step.estimated_cycles * self.STUCK_MULTIPLIER
        )
        overridden = plan.consecutive_overrides >= self.OVERRIDE_THRESHOLD

        if plan.replan_reason or stuck or overridden:
            if plan.replan_reason:
                reason = plan.replan_reason
            elif stuck:
                reason = "stuck — exceeded time estimate"
            else:
                reason = "repeatedly set aside"
            return self.replan(plan, reason, needs, world_context, categories, places)

        return None

    # -- replanning ---------------------------------------------------------

    def replan(
        self,
        plan: Plan,
        failure_reason: str,
        needs: Dict[str, float],
        world_context: Dict[str, str],
        categories: Optional[Sequence[str]] = None,
        places: Optional[Sequence[str]] = None,
    ) -> Optional[Plan]:
        """Generate a new plan from current state; the steps already completed
        stay at its start."""
        plan.replan_reason = ""
        if plan.times_replanned >= Plan.MAX_REPLANS:
            plan.fail_current_step(f"max replans reached: {failure_reason}")
            plan.status = "failed"
            return None

        plan.fail_current_step(failure_reason)
        categories, places = self._closed_sets(categories, places)

        completed_str = "\n".join(
            f"- {s.description} (completed)" for s in plan.get_completed_steps()
        ) or "None yet."

        failed_step_desc = ""
        for s in plan.steps:
            if s.status == "failed":
                failed_step_desc = s.description
                break

        needs_summary = "\n".join(f"- {k}: {v:.1f}%" for k, v in needs.items())
        world_str = "\n".join(f"- {k}: {v}" for k, v in world_context.items()) or "No context."

        prompt_text = REPLAN_PROMPT.format(
            goal_description=plan.goal_description,
            completed_steps=completed_str,
            failed_step=failed_step_desc,
            failure_reason=failure_reason,
            needs_summary=needs_summary,
            world_context=world_str,
            action_categories=format_categories(categories),
            places=format_places(places),
        )

        try:
            response = self.llm.invoke([HumanMessage(content=prompt_text)])
            response_text = response.content if hasattr(response, "content") else str(response)
            parsed = fix_llm_json(broken_json=response_text, llm_json_mode=self.llm)

            steps_data = self._extract_steps(parsed)
            if not steps_data:
                plan.status = "failed"
                return None

            new_steps = self._build_steps(steps_data, categories, places)
            if not new_steps:
                plan.status = "failed"
                return None

            # Replace remaining steps with new ones
            plan.status = "replanned"

            done = [PlanStep.from_dict(s.to_dict()) for s in plan.get_completed_steps()]
            new_plan = Plan(
                goal_description=plan.goal_description,
                goal_id=plan.goal_id,
                times_replanned=plan.times_replanned + 1,
                goal_horizon=plan.goal_horizon,
                steps=done + new_steps,
                current_step_index=len(done),
                interruptions=plan.interruptions,
                deferrals=dict(plan.deferrals),
            )
            new_plan.steps[new_plan.current_step_index].status = "active"
            self.plans.append(new_plan)
            return new_plan
        except Exception:
            plan.status = "failed"
            return None

    # -- formatting for prompt ----------------------------------------------

    def format_plan_for_prompt(self, urgent: Optional[Dict[str, float]] = None) -> str:
        """The current step for a decision. ``urgent`` (``urgent_needs``)
        says whether following the step is the default: with no urgent need
        it is, and setting it aside needs a reason; with urgent needs she may
        set it aside and the plan waits. ``None`` (unknown) gives the
        general rule."""
        result = self.get_current_step()
        if result is None:
            return "No active plan."

        plan, step = result
        total_steps = len(plan.steps)
        step_num = plan.current_step_index + 1
        lines = [
            "Current Plan Step (my commitment):",
            f"Goal: \"{plan.goal_description}\"",
            f"Step {step_num} of {total_steps}: \"{step.description}\"",
            f"Suggested action: {step.action_hint}",
        ]
        if step.action_category:
            lines.append(f"Step category: {step.action_category}")
        if step.destination:
            lines.append(f"Step place: {step.destination}")
        if urgent is None:
            lines.append("Follow this step unless an urgent need comes first.")
        elif urgent:
            needs = ", ".join(f"{name} {value:.0f}%" for name, value in
                              sorted(urgent.items(), key=lambda item: item[1]))
            lines.append(f"Urgent needs: {needs}. I may set the step aside to see to one of them; "
                         f"the plan waits and I resume it afterwards.")
        else:
            if plan.suspended:
                lines.append("I set this step aside for an urgent need; that need is seen to, so I resume it now.")
            lines.append("No need is urgent: carrying out this step is what I do now, unless it is not "
                         "possible here and now or the plan no longer makes sense.")
        return "\n".join(lines)

    def format_intention(self) -> str:
        """What she means to do next, for whoever describes her world: the
        current step's words and structure, or "Nothing in particular."."""
        result = self.get_current_step()
        if result is None:
            return "Nothing in particular."
        _, step = result
        lines = [f"Step: {step.description} ({step.action_hint})"]
        if step.action_category:
            lines.append(f"Category: {step.action_category}")
        if step.destination:
            lines.append(f"Place: {step.destination}")
        return "\n".join(lines)

    # -- query helpers ------------------------------------------------------

    def get_plan_for_goal(self, goal_id: int) -> Optional[Plan]:
        """Get active plan for a given goal id."""
        for plan in self.plans:
            if plan.goal_id == goal_id and plan.status == "active":
                return plan
        return None

    def get_active_plans(self) -> List[Plan]:
        return [p for p in self.plans if p.status == "active"]

    # -- stats --------------------------------------------------------------

    def get_planning_stats(self) -> Dict[str, Any]:
        active = [p for p in self.plans if p.status == "active"]
        completed = [p for p in self.plans if p.status == "completed"]
        failed = [p for p in self.plans if p.status == "failed"]
        return {
            "total_plans": len(self.plans),
            "active_plans": len(active),
            "completed_plans": len(completed),
            "failed_plans": len(failed),
            "plans": [p.to_dict() for p in active],
            "completed": [p.to_dict() for p in completed[-5:]],
        }

    # -- serialization ------------------------------------------------------

    def to_dict(self) -> dict:
        return {
            "plans": [p.to_dict() for p in self.plans],
        }

    @classmethod
    def from_dict(cls, data: dict, llm) -> "PlanningSystem":
        system = cls(llm)
        system.plans = [Plan.from_dict(p) for p in data.get("plans", [])]
        return system
