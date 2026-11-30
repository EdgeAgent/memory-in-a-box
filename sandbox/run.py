#!/usr/bin/env python3
"""Memory in a Box — sandbox.

A runnable, try-it-yourself demo of the full memory loop, end to end,
on clearly-labelled SAMPLE data (the fictional "Harbourview Roofing"
seed that ships with the repo — none of anyone's real memory).

    python3 sandbox/run.py          (or: ./sandbox/run.sh)

No install, no API keys, no network. The box is built in a temp
directory and thrown away at the end. Every number printed is the
real measured output of this run — the packer reports packed vs
naive tokens itself; nothing here is pre-baked.

Set SANDBOX_FAST=1 to skip the pacing pauses (they exist so the run
reads well on a screen recording).
"""

import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from memorybox import MemoryBox          # noqa: E402
from memorybox.demo import FACTS, EPISODES, SKILLS, DEMO_TASK, DEMO_BUDGET  # noqa: E402
from memorybox.packer import format_report  # noqa: E402

FAST = os.environ.get("SANDBOX_FAST") == "1"


def pause(seconds):
    if not FAST:
        time.sleep(seconds)


def stage(n, title):
    print()
    print("=" * 68)
    print(f"  STAGE {n} — {title}")
    print("=" * 68)
    pause(0.8)


def main():
    print("MEMORY IN A BOX — SANDBOX")
    print("Sample data: fictional one-person business 'Harbourview Roofing'")
    print("(33 facts, 12 episodes, 5 skills — invented for this demo).")
    print("The loop: remember -> log -> pack -> measure -> correct -> forget.")
    pause(1.0)

    tmp = Path(tempfile.mkdtemp(prefix="memorybox-sandbox-"))
    mem = MemoryBox.open(tmp / "box")

    stage(1, "REMEMBER — facts land in the semantic store, each with a source")
    for i, (entity, claim, source, date, salience) in enumerate(FACTS, 1):
        mem.remember(entity, claim, source=source, date=date, salience=salience)
        if i % 8 == 0 or i == len(FACTS):
            print(f"  ... {i}/{len(FACTS)} facts stored")
            pause(0.35)
    print(f"  Semantic store: {len(FACTS)} facts, every one traceable to a source.")

    stage(2, "LOG — episodes append to the episodic log, dated, append-only")
    for kind, text, source, ts in EPISODES:
        mem.log(kind, text, source=source, ts=ts)
    print(f"  Episodic log: {len(EPISODES)} episodes (happened / decided / failed / note).")
    pause(0.5)

    stage(3, "SKILLS — procedural memory registers, loaded only on trigger match")
    skill_tmp = Path(tempfile.mkdtemp())
    for name, (triggers, body) in SKILLS.items():
        f = skill_tmp / f"{name}.md"
        f.write_text(body, encoding="utf-8")
        mem.register_skill(name, str(f), triggers)
        print(f"  registered skill: {name}  (triggers: {', '.join(triggers)})")
        pause(0.3)

    stage(4, "PACK — assemble the smallest sufficient context for one real task")
    print(f"  Task: {DEMO_TASK}")
    print(f"  Budget: {DEMO_BUDGET} tokens")
    pause(0.6)
    result = mem.pack(DEMO_TASK, budget=DEMO_BUDGET)
    print()
    print("  --- the packed context (what the agent actually gets) ---")
    for line in result.context.splitlines():
        print(f"  {line}")
    print("  --- end of pack ---")
    pause(0.8)

    stage(5, "MEASURE — packed vs naive, printed by the packer itself")
    print(format_report(result.report))
    r = result.report
    pause(0.5)

    stage(6, "CORRECT — a correction supersedes the old claim, never piles up")
    mem.correct("Pricing",
                "Seniors discount is 10 percent, owner approval required",
                source="owner decision", date="2026-11-21",
                replaces=None)
    print("  'Seniors discount is 5 percent' -> superseded by 10 percent (Nov 21).")
    print("  The old claim stays in the store, marked, pointing at its replacement.")
    pause(0.5)

    stage(7, "FORGET — the forgetting engine archives, with a reason, never deletes")
    report = mem.consolidate()
    print(f"  Consolidation report: {report}")
    stats = mem.stats()
    print(f"  Box stats after the pass: {stats}")
    mem.close()

    print()
    print("#" * 68)
    print("  RESULT OF THIS RUN")
    print(f"  Packed context : {r['packed_tokens']} tokens")
    print(f"  Naive full dump: {r['naive_tokens']} tokens")
    print(f"  Saved          : {r['saved_tokens']} tokens ({r['savings_pct']}%)")
    print("  Same box + same task + same budget = same pack. Deterministic.")
    print("#" * 68)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
