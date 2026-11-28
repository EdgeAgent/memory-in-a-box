"""Command-line interface.

    memorybox --box ./mem init
    memorybox --box ./mem remember --entity "Pricing" --claim "..." --source "..."
    memorybox --box ./mem correct  --entity "Pricing" --claim "..." --source "..."
    memorybox --box ./mem log --kind decided --text "..." --source "..."
    memorybox --box ./mem skill add --name quote-follow-up --file f.md --triggers quote,email
    memorybox --box ./mem pack --task "..." --budget 800 [--report-only]
    memorybox --box ./mem consolidate [--dry-run]
    memorybox --box ./mem stats
    memorybox demo [--path ./demo-box]
"""

import argparse
import json
import sys

from .api import MemoryBox
from .packer import format_report


def _open(args):
    return MemoryBox.open(args.box)


def cmd_init(args):
    mem = _open(args)
    print(f"Memory box ready at {mem.path}")
    mem.close()
    return 0


def cmd_remember(args):
    mem = _open(args)
    try:
        fid = mem.remember(args.entity, args.claim, source=args.source,
                           date=args.date, salience=args.salience)
    except ValueError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    print(f"stored fact #{fid}")
    mem.close()
    return 0


def cmd_correct(args):
    mem = _open(args)
    try:
        fid = mem.correct(args.entity, args.claim, source=args.source,
                          date=args.date, replaces=args.replaces)
    except ValueError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    print(f"correction stored as fact #{fid} (previous claim superseded)")
    mem.close()
    return 0


def cmd_log(args):
    mem = _open(args)
    try:
        mem.log(args.kind, args.text, source=args.source)
    except ValueError as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    print("episode logged")
    mem.close()
    return 0


def cmd_skill_add(args):
    mem = _open(args)
    triggers = [t.strip() for t in args.triggers.split(",") if t.strip()]
    try:
        dest = mem.register_skill(args.name, args.file, triggers)
    except (ValueError, OSError) as exc:
        print(f"refused: {exc}", file=sys.stderr)
        return 2
    print(f"skill '{args.name}' registered ({dest})")
    mem.close()
    return 0


def cmd_pack(args):
    mem = _open(args)
    result = mem.pack(args.task, budget=args.budget)
    if not args.report_only:
        print(result.context)
        print("---")
    print(format_report(result.report))
    mem.close()
    return 0


def cmd_consolidate(args):
    mem = _open(args)
    report = mem.consolidate(half_life_days=args.half_life,
                             threshold=args.threshold, dry_run=args.dry_run)
    print(json.dumps(report, indent=2))
    mem.close()
    return 0


def cmd_stats(args):
    mem = _open(args)
    print(json.dumps(mem.stats(), indent=2))
    mem.close()
    return 0


def cmd_demo(args):
    from .demo import run_demo
    result = run_demo(args.path)
    print(result.context)
    print("---")
    print(format_report(result.report))
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="memorybox",
                                description="Memory in a Box -- token-saving agent memory")
    p.add_argument("--box", default="./memory-box",
                   help="path to the memory box directory (default ./memory-box)")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="create/open a memory box").set_defaults(fn=cmd_init)

    r = sub.add_parser("remember", help="store a fact (source required)")
    r.add_argument("--entity", required=True)
    r.add_argument("--claim", required=True)
    r.add_argument("--source", required=True)
    r.add_argument("--date")
    r.add_argument("--salience", type=float, default=0.5)
    r.set_defaults(fn=cmd_remember)

    c = sub.add_parser("correct", help="store a correction (supersedes the old claim)")
    c.add_argument("--entity", required=True)
    c.add_argument("--claim", required=True)
    c.add_argument("--source", required=True)
    c.add_argument("--date")
    c.add_argument("--replaces", type=int,
                   help="fact id to supersede (default: latest active fact for the entity)")
    c.set_defaults(fn=cmd_correct)

    lg = sub.add_parser("log", help="append an episode")
    lg.add_argument("--kind", required=True,
                    choices=["happened", "decided", "failed", "note"])
    lg.add_argument("--text", required=True)
    lg.add_argument("--source", required=True)
    lg.set_defaults(fn=cmd_log)

    sk = sub.add_parser("skill", help="procedural layer")
    sksub = sk.add_subparsers(dest="skill_command", required=True)
    sa = sksub.add_parser("add", help="register a skill file")
    sa.add_argument("--name", required=True)
    sa.add_argument("--file", required=True)
    sa.add_argument("--triggers", required=True, help="comma-separated keywords")
    sa.set_defaults(fn=cmd_skill_add)

    for name in ("pack", "recall"):
        pk = sub.add_parser(name, help="assemble a context pack for a task")
        pk.add_argument("--task", required=True)
        pk.add_argument("--budget", type=int, default=1000)
        pk.add_argument("--report-only", action="store_true")
        pk.set_defaults(fn=cmd_pack)

    co = sub.add_parser("consolidate", help="run the forgetting engine")
    co.add_argument("--half-life", type=float, default=30.0)
    co.add_argument("--threshold", type=float, default=0.05)
    co.add_argument("--dry-run", action="store_true")
    co.set_defaults(fn=cmd_consolidate)

    sub.add_parser("stats", help="box statistics").set_defaults(fn=cmd_stats)

    d = sub.add_parser("demo", help="seed a demo box and measure the packer")
    d.add_argument("--path", default="./demo-box")
    d.set_defaults(fn=cmd_demo)
    return p


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
