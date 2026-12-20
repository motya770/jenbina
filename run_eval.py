#!/usr/bin/env python3
"""Measure how Jenbina behaves, so a change to her mind can be compared.

Part A scores how her chosen actions are credited (action key and
destination) on labelled sentences: first the text heuristics alone, then
the beat's resolver on decisions that carry the labelled fields, none, or
invalid ones (the last two fall back to the heuristics). Part B replays N steps of her life with
a scripted LLM and prints behaviour metrics, plans included (steps followed,
deferred by reason, completed, plans finished, completion rate). Neither
needs an API key.

Usage:
    python run_eval.py                      # 96 steps (one day), seed 0
    python run_eval.py --beats 48 --seeds 0 1 2 --json eval.json
    python run_eval.py --live --beats 4     # real LLMs: costs real API calls

``--live`` uses the LLMs from core/connect.py when OPENAI_API_KEY is set. A
beat makes about ten LLM calls, so a day of 96 steps is several hundred
paid calls. They are counted through the model's callbacks; what a live run
cannot know (crediting agreement needs labelled actions) is shown as n/a
with the reason under the table.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.evaluation import (
    average, compute_metrics, format_score, format_table, replay, score_current, score_decisions,
    unavailable_notes,
)


def live_llm():
    """The JSON-mode LLM the host gives her beats (see run_heartbeat.py)."""
    from dotenv import load_dotenv
    load_dotenv()
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("--live needs OPENAI_API_KEY.")
    from core.connect import get_json_llm
    return get_json_llm(provider="openai", temperature=1)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate Jenbina's behaviour")
    parser.add_argument("--beats", type=int, default=96, help="steps of simulated time (default 96 = one day)")
    parser.add_argument("--seed", type=int, default=0, help="seed of a single run")
    parser.add_argument("--seeds", type=int, nargs="+", help="several seeds; the table shows their average")
    parser.add_argument("--minutes", type=int, default=15, help="simulated minutes per step")
    parser.add_argument("--no-sleep", action="store_true", help="keep her awake: every step is a beat")
    parser.add_argument("--json", metavar="PATH", help="also write the results as JSON")
    parser.add_argument("--misses", type=int, default=0, help="show this many crediting misses")
    parser.add_argument("--live", action="store_true", help="use the real LLMs (costs real API calls)")
    args = parser.parse_args(argv)

    keys, places = score_current()
    print("Part A: crediting of chosen actions")
    print("From the sentence (match_action_key, _detect_location_from_action):")
    print(format_score(keys, args.misses))
    print(format_score(places, args.misses))
    decisions = score_decisions()
    print("\nFrom the decision (resolve_consequences; falls back to the sentence):")
    for name, (key_score, place_score) in decisions.items():
        raised = key_score.errors + place_score.errors
        print(f"  {name:<16} key {key_score.correct}/{key_score.total} = {key_score.accuracy:.1%}   "
              f"destination {place_score.correct}/{place_score.total} = {place_score.accuracy:.1%}"
              f"{f'   ({raised} raised)' if raised else ''}")

    seeds = args.seeds or [args.seed]
    runs = []
    recall_seconds = []
    for seed in seeds:
        llm = live_llm() if args.live else None
        result = replay(args.beats, seed, args.minutes, llm=llm, sleep=not args.no_sleep)
        runs.append({"seed": seed, "metrics": compute_metrics(result.records).to_dict()})
        recall_seconds += result.recall_seconds
    summary = runs[0]["metrics"] if len(runs) == 1 else average([run["metrics"] for run in runs])

    label = f"seed {seeds[0]}" if len(seeds) == 1 else f"average of seeds {', '.join(map(str, seeds))}"
    print(f"\nPart B: replay of {args.beats} steps of {args.minutes} min, {label}"
          f"{' (live LLM)' if args.live else ''}")
    print(format_table(summary))
    for note in unavailable_notes(summary):
        print(f"  {note}")
    if args.live:
        print("  LLM calls are counted per model invocation by prompt kind ('other' when no known marker"
              " matches); a retry inside the API client is not seen.")
    if recall_seconds:
        # Wall-clock time, so kept out of the metrics a seed must reproduce.
        print(f"recall time per beat: mean {1000 * sum(recall_seconds) / len(recall_seconds):.1f} ms, "
              f"max {1000 * max(recall_seconds):.1f} ms")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump({"crediting": {"key": keys.to_dict(), "destination": places.to_dict(),
                                     "decisions": {name: {"key": k.to_dict(), "destination": d.to_dict()}
                                                   for name, (k, d) in decisions.items()}},
                       "replay": {"beats": args.beats, "minutes": args.minutes, "live": args.live,
                                  "runs": runs, "summary": summary}}, handle, indent=2)
        print(f"\nWrote {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
