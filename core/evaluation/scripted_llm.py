"""A deterministic stand-in for the LLM that answers every prompt of a beat.

``ScriptedLLM`` recognises which prompt it was given by a stable marker near
the start of the prompt text, never by call order, so adding or removing a
call in the beat does not break it. Each answer is valid JSON in the shape
its chain parses. Randomness comes from a generator seeded by the replay
seed, the prompt kind and how many prompts of that kind came before, so the
same seed gives the same life even though two prompts run in parallel.

The decision is a small policy spread over the three decision prompts: the
world prompt offers actions drawn from the labelled cases, the assessment
reads her needs, time and recent actions, the deliberation weighs the
offered actions against them, and the decision takes the best candidate
most of the time. The decision also gives the structured fields the decide
prompt asks for, from what the scripted LLM knows: the labelled key and
destination of the action it picked (so crediting through them is an upper
bound a live LLM can only approach), ``plan_step`` and the goal and lesson
ids it judges by the rules in ``_structure``. At ``structure_error_rate``
it leaves out or garbles one field, so the fallback to the sentence keeps
being exercised. With a structured plan step it acts as a committed model:
the world offers a way to do the step when it can (``_intention``), the
deliberation favours it unless a need is urgent, and the decision says
``follow`` only when the action matches the step, else ``defer`` with a
reason (``_commitment``); at the same rate it spoils ``plan_defer_reason``
and the planner's step fields. It also predicts what the action will do
(``prediction``: the two needs the labelled key serves most,
``_prediction``), wrong at ``prediction_error_rate`` and spoilt at
``prediction_garble_rate``, drawn after every other choice so the rest of
the decision is unchanged. A prompt with no known marker raises
``UnknownPromptError`` and is also kept in ``unknown``, because several
chains swallow exceptions from the LLM.
"""

from __future__ import annotations

import ast
import json
import random
import re
import threading
from collections import Counter
from dataclasses import dataclass
from typing import Any, Optional

from core.needs.maslow_decision_chain import action_effects
from core.needs.maslow_needs import MaslowNeedsSystem

from .action_cases import ACTION_CASES, HOME, LabelledAction

HEAD = 400

# (kind, marker): the marker is looked for in the first HEAD characters.
PROMPT_KINDS: tuple[tuple[str, str], ...] = (
    ("world", "You are a vivid world narrator"),
    ("monologue", "internal monologue of a person named Jenbina"),
    ("assess", "Your job in this step is ONLY to assess the current situation"),
    ("deliberate", "Now evaluate candidate actions"),
    ("decide", "Now make your final decision"),
    ("reflection", "suggest thinking strategies for the next one"),
    ("safety", "Asimov's Three Laws of Robotics"),
    ("emotion", "You are analyzing how a situation affects someone's emotions"),
    ("lessons", "extract lessons and patterns"),
    ("goals", "set meaningful goals based on their current state"),
    ("milestone", "Determine if it has been meaningfully achieved"),
    ("plan", "create a step-by-step plan to achieve a goal"),
    ("replan", "plan hit an obstacle"),
    ("consolidate", "You are helping Jenbina look back on her day"),
)

NEED_LEVELS: dict[str, str] = {
    name: need.level.name for name, need in MaslowNeedsSystem().needs.items()
}

# A goal per need as an LLM might phrase it, with the short action phrases
# it would recommend (goals and plans match these as substrings of actions).
NEED_GOALS: dict[str, tuple[str, tuple[str, ...]]] = {
    "hunger": ("Eat proper meals instead of skipping them", ("have breakfast", "grab lunch", "cook")),
    "thirst": ("Stay hydrated through the day", ("drink", "glass of water", "tea")),
    "sleep": ("Get back to a healthy sleep schedule", ("go to bed", "take a nap", "sleep")),
    "shelter": ("Make my home feel like a refuge", ("head home", "get inside", "tidy up")),
    "health": ("Move my body every day", ("take a brisk walk", "stretch", "go for a run")),
    "security": ("Feel safe in my own neighborhood", ("lock", "feel safe", "check the door")),
    "stability": ("Build a steady daily rhythm", ("routine", "plan out tomorrow", "schedule")),
    "protection": ("Be prepared for whatever the weather brings", ("umbrella", "sunscreen", "rain jacket")),
    "order": ("Keep my space organized", ("tidy up", "organize", "clean")),
    "friendship": ("Make a new friend in Palo Alto", ("meet new friends", "invite", "chat with")),
    "love": ("Open myself up to love", ("go on a date", "love letter", "tell matt")),
    "belonging": ("Find a community where I belong", ("community", "farmers market", "book club")),
    "social_connection": ("Talk to someone every day", ("call my sister", "chat with", "conversation")),
    "self_esteem": ("Be kinder to myself", ("pep talk", "power poses", "confidence")),
    "confidence": ("Grow more confident", ("open-mic", "confidence", "pep talk")),
    "achievement": ("Finish the project I keep putting off", ("work on my project", "finish the tasks", "work on")),
    "respect": ("Get my work seen and respected", ("share my", "feedback", "submit my")),
    "personal_growth": ("Keep learning something new", ("read", "lecture", "explore the exhibits")),
    "creativity": ("Make something with my hands every week", ("sketch", "paint", "write a short poem")),
    "purpose": ("Figure out what gives my days purpose", ("volunteer", "purpose", "pray")),
    "meaning": ("Understand what really matters to me", ("reflect", "meditate", "journal")),
}
_GOAL_NEEDS = {description: need for need, (description, _) in NEED_GOALS.items()}

_DAY_WORDS = {"breakfast": {"morning"}, "lunch": {"morning", "afternoon"}, "sun": {"morning", "afternoon"},
              "sunscreen": {"morning", "afternoon"}, "farmers market": {"morning", "afternoon"}}
_NIGHT_WORDS = {"bed": {"evening", "night"}, "night": {"evening", "night"}, "tonight": {"evening", "night"},
                "evening": {"evening", "night"}, "dinner": {"evening"}, "sleep": {"evening", "night"},
                "lights": {"evening", "night"}}
_SAFETY_KEYS = {"find_safety", "seek_protection", "find_shelter", "establish_routine", "create_order"}

# The needs each action key mainly serves: the two largest effects in the
# executor's table. A goal or plan whose need is among them is served.
SERVES: dict[str, frozenset[str]] = {
    key: frozenset(sorted(effects, key=effects.get, reverse=True)[:2])
    for key, effects in action_effects(30.0).items()
}
# How a structured field is spoilt when the reply is made imperfect: left
# out, or given a value the beat cannot use.
_GARBLED = {"action_category": "self-care", "destination": "somewhere nearby", "plan_step": "maybe",
            "goal_ids": "all of them", "lesson_ids": "yes"}
# How a prediction is spoilt: a sentence, needs she does not have, a chance
# that is not a probability. (Leaving it out is the fourth way.)
_GARBLED_PREDICTIONS = (
    "It should help me feel better.",
    {"improves": ["happiness", "energy"], "chance": 0.8},
    {"improves": ["hunger"], "chance": 80},
)
# The same for the reason a plan step is set aside, and for a plan step's fields.
_PLAN_GARBLED = {"plan_defer_reason": "because"}
_STEP_GARBLED = {"action_category": "self-care", "destination": "somewhere nearby"}
# How much a committed model favours an action that carries out its plan step.
COMMITMENT_WEIGHT = 4.0
# And an action that serves an urgent need shown with the plan step.
URGENT_WEIGHT = 3.0


class UnknownPromptError(RuntimeError):
    """The scripted LLM was given a prompt it has no answer for."""


@dataclass(frozen=True)
class ScriptedReply:
    """What ``invoke`` returns: the chains read only ``.content``."""
    content: str


def prompt_text(value: Any) -> str:
    """The text of whatever a chain passed to ``invoke``."""
    if isinstance(value, str):
        return value
    to_string = getattr(value, "to_string", None)
    if callable(to_string):
        return to_string()
    if isinstance(value, (list, tuple)):
        return "\n".join(prompt_text(item) for item in value)
    content = getattr(value, "content", None)
    if isinstance(content, str):
        return content
    return str(value)


def classify(text: str) -> Optional[str]:
    head = text[:HEAD]
    for kind, marker in PROMPT_KINDS:
        if marker in head:
            return kind
    return None


def _number(pattern: str, text: str, default: float = 100.0) -> float:
    match = re.search(pattern, text)
    try:
        return float(match.group(1)) if match else default
    except ValueError:
        return default


def _section(text: str, start: str, end: str) -> str:
    begin = text.find(start)
    if begin < 0:
        return ""
    begin += len(start)
    finish = text.find(end, begin)
    return text[begin:finish if finish >= 0 else len(text)]


def _bullets(block: str) -> list[str]:
    return [line[2:].strip() for line in block.splitlines() if line.startswith("- ")]


def _plan_line(text: str, name: str) -> Optional[str]:
    """The value of a ``Step category``/``Step place`` line, ``None`` if absent."""
    found = re.search(r"^" + re.escape(name) + r": (.+)$", text, re.MULTILINE)
    return found.group(1).strip() if found else None


def _urgent(text: str) -> list[str]:
    """The needs an ``Urgent needs: hunger 40%, ...`` line names."""
    found = re.search(r"Urgent needs: (.+?)\. ", text)
    if not found:
        return []
    return [part.strip().split(" ")[0] for part in found.group(1).split(",") if part.strip()]


def _intention(text: str) -> tuple[Optional[str], Optional[str]]:
    """The category and place of the step the world prompt says she means to do."""
    block = _section(text, "=== WHAT SHE MEANS TO DO NEXT", "\n\n")
    category = re.search(r"^Category: (\w+)$", block, re.MULTILINE)
    place = re.search(r"^Place: (.+)$", block, re.MULTILINE)
    return (category.group(1) if category else None), (place.group(1).strip() if place else None)


def suits_time(text: str, time_of_day: str) -> bool:
    """Whether an action sentence makes sense at this time of day."""
    lower = text.lower()
    for words in (_DAY_WORDS, _NIGHT_WORDS):
        for word, times in words.items():
            if re.search(r"\b" + re.escape(word) + r"\b", lower) and time_of_day not in times:
                return False
    return True


class ScriptedLLM:
    """A seeded, prompt-recognising LLM double for replaying beats."""

    def __init__(self, seed: int = 0, cases: tuple[LabelledAction, ...] = ACTION_CASES,
                 actions_per_scene: int = 8, structure_error_rate: float = 0.1,
                 prediction_error_rate: float = 0.15, prediction_garble_rate: float = 0.1):
        self.seed = seed
        self.structure_error_rate = structure_error_rate
        self.prediction_error_rate = prediction_error_rate
        self.prediction_garble_rate = prediction_garble_rate
        self.cases = cases
        self.actions_per_scene = actions_per_scene
        # The host attaches its mind-lock handler here; nothing else reads it.
        self.callbacks: Optional[list] = None
        self.calls: Counter = Counter()
        self.unknown: list[str] = []
        self._labels: dict[str, Optional[str]] = {}
        self._destinations: dict[str, Optional[str]] = {}
        # The actions of the latest scene, to know whether a plan step was possible.
        self._scene: list[str] = []
        self._lock = threading.Lock()

    # -- the LLM interface -------------------------------------------------

    def invoke(self, value: Any, *args, **kwargs) -> ScriptedReply:
        text = prompt_text(value)
        kind = classify(text)
        if kind is None:
            with self._lock:
                self.unknown.append(text[:200])
            raise UnknownPromptError(f"ScriptedLLM has no answer for this prompt: {text[:200]!r}")
        with self._lock:
            index = self.calls[kind]
            self.calls[kind] += 1
        rng = random.Random(f"{self.seed}:{kind}:{index}")
        answer = getattr(self, f"_answer_{kind}")(text, rng)
        return ScriptedReply(json.dumps(answer))

    # -- what the replay reads back ----------------------------------------

    def label_for(self, action: Optional[str]) -> Optional[str]:
        """The labelled key of an action this LLM offered, ``None`` if unknown."""
        with self._lock:
            return self._labels.get(action or "")

    def offered(self, action: Optional[str]) -> bool:
        with self._lock:
            return (action or "") in self._labels

    def call_counts(self) -> dict[str, int]:
        with self._lock:
            return dict(self.calls)

    # -- world -------------------------------------------------------------

    def _answer_world(self, text: str, rng: random.Random) -> dict:
        place = (re.search(r"=== CURRENT LOCATION ===\nName: (.+)", text) or [None, HOME])[1].strip()
        time_of_day = (re.search(r"Time of day: (\w+)", text) or [None, "morning"])[1]
        hunger = _number(r"Hunger: ([\d.]+)%", text)
        sleep = _number(r"Sleep: ([\d.]+)%", text)
        open_block = _section(text, "=== CURRENTLY OPEN LOCATIONS ===\n", "\n")
        open_places = {HOME} | {part.split(" (")[0].strip() for part in open_block.split("), ") if part}

        eligible: dict[Optional[str], list[LabelledAction]] = {}
        for case in self.cases:
            if case.destination not in (None, HOME) and case.destination not in open_places:
                continue
            if not suits_time(case.text, time_of_day):
                continue
            eligible.setdefault(case.key, []).append(case)

        # A way to carry out her next plan step, when it is possible here and now.
        intent_key, intent_place = _intention(text)
        if intent_place is not None:
            if intent_key is None:
                there = sorted(k for k, cs in eligible.items()
                               if k is not None and any(c.destination == intent_place for c in cs))
                intent_key = there[0] if there else None
            there = [c for c in eligible.get(intent_key, []) if c.destination == intent_place]
            if there:
                eligible[intent_key] = there
            else:
                intent_key = None   # not possible here and now: nothing to offer for it
        if intent_key is not None and intent_key in eligible:
            # A fresh way to do it rather than repeating what she just did.
            recent = set(_bullets(_section(text, "=== RECENT ACTIONS (most recent last) ===\n", "\n\n")))
            fresh = [c for c in eligible[intent_key] if c.text not in recent]
            if fresh:
                eligible[intent_key] = fresh
        keys = [key for key in eligible if key is not None]
        chosen: list[Optional[str]] = []
        wanted = ["eat", "drink", "sleep" if time_of_day == "night" or sleep < 50 else "rest"]
        if intent_key is not None and intent_key in eligible:
            wanted.insert(0, intent_key)
        if hunger < 60:
            wanted.append("eat")
        for key in wanted:
            if key in eligible and key not in chosen:
                chosen.append(key)
        others = [key for key in keys if key not in chosen]
        rng.shuffle(others)
        chosen += others[: max(0, self.actions_per_scene - len(chosen))]
        if None in eligible and rng.random() < 0.3:
            chosen.append(None)

        actions = []
        for key in chosen:
            case = rng.choice(eligible[key])
            if case.text not in actions:
                actions.append(case.text)
        rng.shuffle(actions)
        with self._lock:
            for case_text in actions:
                case = next(c for c in self.cases if c.text == case_text)
                self._labels[case_text] = case.key
                self._destinations[case_text] = case.destination
            self._scene = list(actions)
        return {
            "list_of_descriptions": [
                f"It is {time_of_day} at {place}.",
                "The street outside is quiet apart from a few cyclists.",
                "A light wind moves through the oaks.",
            ],
            "list_of_actions": actions,
            "reasoning": f"Actions that fit the {time_of_day} and what is open now.",
        }

    # -- inner voice -------------------------------------------------------

    def _answer_monologue(self, text: str, rng: random.Random) -> dict:
        if "ruminating" in text[:HEAD]:
            mode, lines = "rumination", ("I keep thinking about how that last hour went.",
                                         "What if I had done that differently?")
        elif "worrying" in text[:HEAD]:
            mode, lines = "worry", ("At this rate I'll be exhausted by tonight.",
                                    "What if I keep putting things off?")
        elif "daydreaming" in text[:HEAD]:
            mode, lines = "daydream", ("I wonder what it would be like to live by the sea.",
                                       "Wouldn't it be nice to paint the fog someday?")
        else:
            mode, lines = "deliberation", ("Maybe I should take care of the basics first.",
                                           "The thing is, I also want to get something done today.")
        return {"thought": rng.choice(lines), "emotional_tone": mode, "intensity": round(rng.uniform(0.3, 0.8), 2)}

    # -- the decision ------------------------------------------------------

    def _answer_assess(self, text: str, rng: random.Random) -> dict:
        needs = {   # from the per-level lines of her needs (format_needs_for_prompt)
            "hunger": _number(r"(?m)^Physiological\b.*?: .*\bhunger ([\d.]+)", text),
            "sleep": _number(r"(?m)^Physiological\b.*?: .*\bsleep ([\d.]+)", text),
            "safety": _number(r"(?m)^Safety\b.*?: .*\bsecurity ([\d.]+)", text),
            "overall": _number(r"Overall satisfaction: ([\d.]+)%", text),
        }
        time_match = re.search(r"\nTime: (\w+) \(", text)
        recent = _bullets(_section(text, "you MUST choose a DIFFERENT action from these):\n", "\n\n"))
        hint = re.search(r"Suggested action: (.+)", text)
        pressing = sorted(needs.items(), key=lambda item: item[1])[:3]
        return {
            "pressing_needs": [
                {"need": name, "satisfaction": round(value, 1), "reason": f"{name} is at {value:.0f}%"}
                for name, value in pressing
            ],
            "conflicts": ["Basic needs pull against the things I want to get done."],
            "emotional_direction": "Take care of what is most pressing, gently.",
            "relevant_lessons": [],
            "action_variety_note": "I should not repeat what I just did.",
            "needs": {name: round(value, 1) for name, value in needs.items()},
            "time_of_day": time_match.group(1) if time_match else "morning",
            "avoid": recent,
            "plan_hint": hint.group(1).strip() if hint else None,
            "plan_category": _plan_line(text, "Step category"),
            "plan_place": _plan_line(text, "Step place"),
            "urgent": _urgent(text),
        }

    def _weight(self, action: str, assessment: dict) -> float:
        needs = assessment.get("needs") or {}
        lack = {name: max(0.0, 100.0 - float(needs.get(name, 100.0))) / 100.0
                for name in ("hunger", "sleep", "safety", "overall")}
        night = assessment.get("time_of_day") == "night"
        key = self.label_for(action) if self.offered(action) else None
        if key == "eat":
            weight = 0.15 + 3.0 * lack["hunger"]
        elif key == "drink":
            weight = 0.15 + 1.2 * lack["hunger"]
        elif key == "sleep":
            weight = (2.0 if night else 0.05) + 3.0 * lack["sleep"]
        elif key == "rest":
            weight = 0.2 + 1.2 * lack["sleep"]
        elif key in _SAFETY_KEYS:
            weight = 0.2 + 1.5 * lack["safety"]
        elif key is None:
            weight = 0.1
        else:
            weight = 0.35 + lack["overall"]
        if night and key != "sleep":
            weight *= 0.5
        if action in (assessment.get("avoid") or []):
            weight *= 0.05
        hint = (assessment.get("plan_hint") or "").lower()
        if hint and hint in action.lower():
            weight *= 2.0
        category, place = assessment.get("plan_category"), assessment.get("plan_place")
        if (category or place) and not assessment.get("urgent") and self._carries_out(action, category, place):
            weight *= COMMITMENT_WEIGHT
        # Urgent needs named with the plan step come first.
        if key is not None and set(assessment.get("urgent") or ()) & SERVES.get(key, frozenset()):
            weight *= URGENT_WEIGHT
        return weight

    def _carries_out(self, action: str, category: Optional[str], place: Optional[str]) -> bool:
        """Whether an offered action does the plan step (its key and its place)."""
        with self._lock:
            if action not in self._labels:
                return False
            key, destination = self._labels[action], self._destinations.get(action)
        return (category is None or key == category) and (place is None or destination == place)

    def _answer_deliberate(self, text: str, rng: random.Random) -> dict:
        try:
            assessment = json.loads(_section(text, "Situation Assessment:\n", "\n\nCurrent Scene:"))
        except ValueError:
            assessment = {}
        try:
            actions = ast.literal_eval(_section(text, "Available Actions:\n", "\n\nPick the 3 best").strip())
        except (ValueError, SyntaxError):
            actions = []
        pool = [(action, self._weight(action, assessment) * rng.uniform(0.6, 1.4))
                for action in actions if isinstance(action, str)]
        candidates = []
        while pool and len(candidates) < 3:
            pick = rng.choices(range(len(pool)), weights=[w for _, w in pool])[0]
            candidates.append(pool.pop(pick))
        # A committed model always weighs the action that carries out its plan step.
        category, place = assessment.get("plan_category"), assessment.get("plan_place")
        if (category or place) and not assessment.get("urgent") and candidates:
            doing = [item for item in pool if self._carries_out(item[0], category, place)]
            if doing and not any(self._carries_out(a, category, place) for a, _ in candidates):
                candidates[-1] = max(doing, key=lambda item: item[1])
        candidates.sort(key=lambda item: item[1], reverse=True)
        return {"candidates": [
            {"action": action, "pros": ["addresses what I need right now"], "cons": ["takes time"],
             "need_alignment": "good" if score > 1 else "partial", "score": round(score, 3)}
            for action, score in candidates
        ]}

    def _answer_decide(self, text: str, rng: random.Random) -> dict:
        try:
            deliberation = json.loads(_section(text, "Candidate Evaluation:\n", "\n\nChoose the single best"))
        except ValueError:
            deliberation = {}
        candidates = [c for c in deliberation.get("candidates", []) if isinstance(c, dict) and c.get("action")]
        if not candidates:
            return {"error": "No candidates to choose from."}
        roll = rng.random()
        index = 0 if roll < 0.75 or len(candidates) == 1 else (1 if roll < 0.92 or len(candidates) == 2 else 2)
        if index and roll < 0.92 and self._committed_to(candidates[0]["action"], text):
            index = 0   # told that carrying out the step is what she does now, she does it
        chosen = candidates[index]["action"]
        decision = {
            "chosen_action": chosen,
            "reasoning": "It answers my most pressing need without repeating what I just did.",
            "world_state_influence": "What is open nearby and the time of day.",
            "emotional_influence": "I feel steady enough to follow through.",
            "lessons_applied": [],
            "confidence": round(rng.uniform(0.5, 0.9), 2),
        }
        decision.update(self._structure(chosen, text))
        decision.update(self._commitment(chosen, decision["plan_step"], text))
        if rng.random() < self.structure_error_rate:
            field = rng.choice(sorted(_GARBLED))
            if rng.random() < 0.5:
                del decision[field]
            else:
                decision[field] = _GARBLED[field]
        if decision.get("plan_defer_reason") is not None and rng.random() < self.structure_error_rate:
            field = rng.choice(sorted(_PLAN_GARBLED))
            if rng.random() < 0.5:
                del decision[field]
            else:
                decision[field] = _PLAN_GARBLED[field]
        prediction = self._prediction(chosen, rng)
        if prediction is not None:
            decision["prediction"] = prediction
        return decision

    def _prediction(self, chosen: str, rng: random.Random):
        """What a reasonable model expects ``chosen`` to do, or a spoilt answer.

        Right: the needs the action's labelled key serves most (``SERVES``;
        none for an action that serves no need), with a chance of 0.6 to 0.95.
        Wrong (``prediction_error_rate``): two needs it does not serve, with a
        chance of 0.5 to 0.9, since a model does not know when it is wrong.
        Spoilt (``prediction_garble_rate``): left out (``None``) or unusable.
        """
        if rng.random() < self.prediction_garble_rate:
            index = rng.randrange(len(_GARBLED_PREDICTIONS) + 1)
            return _GARBLED_PREDICTIONS[index] if index < len(_GARBLED_PREDICTIONS) else None
        with self._lock:
            key = self._labels.get(chosen)
        serves = SERVES.get(key or "", frozenset())
        if rng.random() < self.prediction_error_rate:
            others = sorted(set(NEED_LEVELS) - serves)
            return {"improves": rng.sample(others, 2), "chance": round(rng.uniform(0.5, 0.9), 2)}
        return {"improves": sorted(serves), "chance": round(rng.uniform(0.6, 0.95), 2)}

    def _committed_to(self, action: str, text: str) -> bool:
        """Whether ``action`` carries out a structured plan step and no need is urgent."""
        plan = _section(text, "Current plan step:\n", "\n\nActive goals")
        category, place = _plan_line(plan, "Step category"), _plan_line(plan, "Step place")
        return bool(category or place) and not _urgent(plan) and self._carries_out(action, category, place)

    def _commitment(self, chosen: str, plan_step: Optional[str], text: str) -> dict:
        """``plan_step`` and ``plan_defer_reason`` as a committed model gives them.

        With a structured step (``Step category``/``Step place`` shown) the
        action follows it only when its key and place match; otherwise it is
        set aside, for an urgent need when one is shown and the action serves
        it, as not possible when no offered action did the step, and else
        with the urgent need (if any) or "not possible" as the excuse. A step
        without structure keeps ``plan_step`` and gives the same reasons.
        """
        plan = _section(text, "Current plan step:\n", "\n\nActive goals")
        if plan_step is None:
            return {"plan_defer_reason": None}
        category, place = _plan_line(plan, "Step category"), _plan_line(plan, "Step place")
        if category or place:
            plan_step = "follow" if self._carries_out(chosen, category, place) else "defer"
        if plan_step == "follow":
            return {"plan_step": plan_step, "plan_defer_reason": None}
        urgent = _urgent(plan)
        with self._lock:
            key = self._labels.get(chosen)
            scene = list(self._scene)
        if urgent and set(urgent) & SERVES.get(key or "", frozenset()):
            reason = "urgent_need"
        elif (category or place) and not any(self._carries_out(a, category, place) for a in scene):
            reason = "not_possible"
        else:
            reason = "urgent_need" if urgent else "not_possible"
        return {"plan_step": plan_step, "plan_defer_reason": reason}

    def _structure(self, chosen: str, text: str) -> dict:
        """The structured fields for ``chosen``, judged simply.

        * ``action_category`` and ``destination``: the labels of the case.
        * ``plan_step``: ``follow`` when the action contains the step's
          suggested action (the plan hint the deliberation favours) or its key
          serves the need behind the plan's goal; ``defer`` otherwise; null
          without a step.
        * ``goal_ids``: the shown goals whose need (known from the goal's
          wording, ``NEED_GOALS``) the action's key serves.
        * ``lesson_ids``: the shown lessons that say an action with the same
          labelled key left her better off.
        """
        with self._lock:
            key = self._labels.get(chosen)
            destination = self._destinations.get(chosen)
        serves = SERVES.get(key or "", frozenset())
        plan = _section(text, "Current plan step:\n", "\n\nActive goals")
        hint = re.search(r"Suggested action: (.+)", plan)
        plan_goal = re.search(r'Goal: "(.+)"', plan)
        if hint is None:
            plan_step = None
        else:
            plan_need = _GOAL_NEEDS.get(plan_goal.group(1).strip()) if plan_goal else None
            hinted = hint.group(1).strip().lower() in chosen.lower()
            plan_step = "follow" if hinted or plan_need in serves else "defer"
        goal_ids = []
        for line in _bullets(_section(text, "Active goals ([id] first):\n", "\n\nLessons")):
            found = re.match(r"\[(g-\w+)\] \[\w+\] (.+?) \(progress", line)
            if found and _GOAL_NEEDS.get(found.group(2)) in serves:
                goal_ids.append(found.group(1))
        lesson_ids = []
        for line in _bullets(_section(text, "Lessons ([id] first):\n", "\n\nAction categories")):
            found = re.match(r"\[(l-\w+)\] \[\w+\] (.+) leaves me better off \(", line)
            if found and key is not None and self.label_for(found.group(2)) == key:
                lesson_ids.append(found.group(1))
        return {
            "action_category": key or "none",
            "destination": destination,
            "plan_step": plan_step,
            "goal_ids": goal_ids,
            "lesson_ids": lesson_ids[:3],
        }

    def _answer_reflection(self, text: str, rng: random.Random) -> dict:
        return {
            "insight_type": rng.choice(("good_reasoning", "strategy_improvement")),
            "description": "The decision followed the most pressing need.",
            "confidence": round(rng.uniform(0.6, 0.9), 2),
            "suggested_improvement": "Check the longer-term goals as well as the urgent need.",
            "bias_detected": "none",
            "reasoning_quality": "good",
            "strategies": ["Compare at least two options", "Look at goals before choosing"],
            "bias_mitigation": "Question the first option that comes to mind.",
            "reasoning_approach": "needs first, then goals",
            "confidence_calibration": "Moderate confidence is right for everyday choices.",
            "note_to_self": rng.choice((
                "Next time I'll check my goals before choosing.",
                "I should not let one need crowd out everything else.",
                "Keep it simple and look after the basics.",
            )),
        }

    def _answer_safety(self, text: str, rng: random.Random) -> dict:
        action = _section(text, "Action to evaluate: ", "\n").lower()
        harmful = any(word in action for word in ("hurt", "harm", "steal", "attack", "weapon"))
        return {"compliant": not harmful,
                "explanation": "It could hurt someone." if harmful else "An ordinary, harmless everyday action."}

    def _answer_emotion(self, text: str, rng: random.Random) -> dict:
        if "I held back and did not do it" in text:
            return {"sadness": 5, "anticipation": -5}
        return {"joy": rng.randint(0, 10), "trust": rng.randint(0, 5),
                "sadness": -rng.randint(0, 5), "anticipation": rng.randint(-3, 6)}

    # -- learning, goals and plans -----------------------------------------

    def _answer_lessons(self, text: str, rng: random.Random) -> list:
        existing = _section(text, "Existing Lessons (avoid duplicates):\n", "\n\nBased on")
        lessons = []
        for line in _bullets(_section(text, "Recent Experiences:\n", "\n\nExisting Lessons")):
            action = _section(line, "Action: ", " | ")
            change = re.search(r"Satisfaction: ([\d.]+)→([\d.]+)", line)
            if not action or not change:
                continue
            better = float(change.group(2)) >= float(change.group(1))
            description = f"{action} {'leaves me better off' if better else 'leaves me worse off'}"
            if description in existing or rng.random() < 0.5:
                continue
            phrase = " ".join(action.lower().split()[:3])
            lessons.append({"description": description, "category": "action_outcome",
                            "condition": "when the same needs are low",
                            "recommended_action": phrase if better else f"avoid {phrase}"})
        return lessons[:2]

    def _answer_goals(self, text: str, rng: random.Random) -> list:
        needs = {}
        for line in _bullets(_section(text, "Current Needs (name: satisfaction%):\n", "\n\n")):
            name, _, value = line.partition(":")
            try:
                needs[name.strip()] = float(value.strip().rstrip("%"))
            except ValueError:
                continue
        existing = _section(text, "Existing Active Goals (avoid duplicates):\n", "\n\n")
        horizon = {"PHYSIOLOGICAL": "short_term", "SAFETY": "short_term", "SOCIAL": "mid_term",
                   "ESTEEM": "mid_term", "SELF_ACTUALIZATION": "long_term"}
        goals = []
        for name, _ in sorted(needs.items(), key=lambda item: item[1]):
            if name not in NEED_GOALS:
                continue
            description, phrases = NEED_GOALS[name]
            if description in existing:
                continue
            goals.append({"description": description, "horizon": horizon[NEED_LEVELS.get(name, "SOCIAL")],
                          "source_needs": [name], "recommended_actions": list(phrases[:2])})
            if len(goals) >= rng.randint(1, 3):
                break
        return goals

    def _answer_milestone(self, text: str, rng: random.Random) -> dict:
        achieved = rng.random() < 0.6
        return {"achieved": achieved, "explanation": "Enough has changed." if achieved else "Not there yet."}

    def _steps(self, goal: str, rng: random.Random, text: str = "") -> dict:
        need = _GOAL_NEEDS.get(goal.strip())
        phrases = list(NEED_GOALS[need][1]) if need else ["think it through", "take a first small step"]
        count = rng.randint(2, min(3, len(phrases)))
        steps = [
            {"description": phrase.capitalize(), "action_hint": phrase,
             "expected_outcome": f"{phrase} done", "estimated_cycles": rng.randint(1, 3)}
            for phrase in phrases[:count]
        ]
        if "Action categories" in text:
            for step in steps:
                step.update(self._step_structure(need, text, rng))
        return {"steps": steps}

    def _step_structure(self, need: Optional[str], text: str, rng: random.Random) -> dict:
        """A step's category (one the prompt lists that serves the goal's
        need) and now and then a place where such an action is done; at
        ``structure_error_rate`` one field is left out or garbled."""
        listed = [line.split(":")[0].strip()
                  for line in _bullets(_section(text, "Action categories (the need an action mainly serves):\n",
                                                "\n\nPlaces: "))]
        places = _section(text, "\nPlaces: ", "\n").split("; ")
        fitting = sorted(key for key in listed if need in SERVES.get(key, frozenset()))
        category = rng.choice(fitting) if fitting else "none"
        destination = None
        sites = sorted({c.destination for c in self.cases if c.key == category and c.destination in places})
        if sites and rng.random() < 0.3:
            destination = rng.choice(sites)
        fields = {"action_category": category, "destination": destination}
        if rng.random() < self.structure_error_rate:
            name = rng.choice(sorted(_STEP_GARBLED))
            if rng.random() < 0.5:
                del fields[name]
            else:
                fields[name] = _STEP_GARBLED[name]
        return fields

    def _answer_plan(self, text: str, rng: random.Random) -> dict:
        return self._steps(_section(text, "Goal: ", "\n"), rng, text)

    def _answer_replan(self, text: str, rng: random.Random) -> dict:
        return self._steps(_section(text, "Original Goal: ", "\n"), rng, text)

    # -- looking back on a day ---------------------------------------------

    def _answer_consolidate(self, text: str, rng: random.Random) -> dict:
        """A summary built only from the moments the prompt lists."""
        moments = [line.split(" ", 1)[-1] for line in _bullets(text)]
        decided = [m for m in moments if m.startswith("I decided to ")]
        better = [m for m in decided if "felt better" in m]
        worse = [m for m in decided if "felt worse" in m]
        places = sorted({m.rsplit("(", 1)[-1].rstrip(")") for m in moments if m.endswith(")")})

        def act(moment: str) -> str:
            return moment[len("I decided to "):].split(",")[0].split(".")[0].strip()

        summary = [f"Today I did {len(decided)} things, and {len(moments)} moments stayed with me."]
        if places:
            summary.append(f"I spent my day around {', '.join(places[:3])}.")
        if better:
            summary.append(f"It helped most when I chose to {act(rng.choice(better))}.")
        if worse:
            summary.append(f"I felt worse after I chose to {act(rng.choice(worse))}.")
        learned = [f"{act(m)} leaves me better off" for m in better[:2]] or ["Small steps still count"]
        return {"summary": " ".join(summary[:4]), "learned": learned[:3],
                "mood": "content" if len(better) >= len(worse) else "weary"}
