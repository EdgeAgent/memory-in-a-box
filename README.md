![Memory in a Box](assets/banner.webp)

# Memory in a Box

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Tests](https://img.shields.io/badge/tests-16%20passing-brightgreen)
![Dependencies](https://img.shields.io/badge/dependencies-0%20(stdlib%20only)-brightgreen)
![Network](https://img.shields.io/badge/network-none-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)
![Memory in a Box — real demo run: 442 tokens packed vs 1,723 naive, 74.3% saved](assets/demo.png)

**A token-saving memory system for AI agents.** Your agent re-reads the same
files every morning, reaches the same conclusions, and pays for the same
tokens. Memory in a Box gives it a memory that is *cheaper to consult than
to rebuild*: five layers, one hard rule — nothing is stored without a
source — and a context packer that assembles the smallest sufficient
context for each task instead of dumping the whole store into the prompt.

Local only. No network calls. No LLM dependency. Everything it remembers
is human-readable on disk.

## Measured, not marketed

On the bundled demo (a fictional one-person roofing business: 33 facts,
12 episodes, 5 skills), packing context for one real weekly task —
*"Write the follow-up email to Diane about the Maple St quote, including
the designer shingle upgrade as a separate line"* — at a 450-token budget:

| | Tokens |
|---|---|
| Packed context | **442** |
| Naive full-store dump | 1,723 |
| **Saved** | **1,281 (74.3%)** |

That number comes out of `memorybox demo` on the seed data in this repo —
run it and check. Token counts use a 4-chars-per-token estimator applied
identically to both sides; the *ratio* is the claim, and it grows with the
store: the bigger the memory, the more a full dump wastes.

## The five layers

```
                    ┌─────────────────────────────────────────────┐
   task ──────────► │  1. WORKING MEMORY — the context packer     │
                    │     ranks + packs to a hard token budget,   │
                    │     prints packed vs naive every time       │
                    └───────▲──────────────────────┬──────────────┘
                            │ retrieves            │ marks used
        ┌───────────────────┼──────────────────────┼───────────────┐
        │                   │                      │               │
 ┌──────┴───────┐  ┌────────┴────────┐  ┌──────────┴─────┐  ┌──────┴────────┐
 │ 2. EPISODIC  │  │  3. SEMANTIC    │  │ 4. PROCEDURAL  │  │ 5. FORGETTING │
 │ what happened│  │ what is true    │  │ how to do it   │  │ what to drop  │
 │ JSONL, dated │  │ SQLite facts:   │  │ skill files,   │  │ decay, dedupe,│
 │ append-only  │  │ entity · claim  │  │ loaded ONLY on │  │ archive with  │
 │              │  │ source · date · │  │ trigger match  │  │ reason logged │
 │              │  │ salience        │  │                │  │ (never delete)│
 └──────────────┘  └─────────────────┘  └────────────────┘  └───────────────┘
        corrections SUPERSEDE the old claim — they never pile up beside it
```

A box on disk is just a directory:

```
memory-box/
  memory.db       semantic store (SQLite — query it with stock tools)
  episodes.jsonl  episodic log, one JSON object per line
  skills.json     procedural registry index
  skills/         the skill files themselves (markdown)
  archive.jsonl   everything the forgetting engine pruned, with reasons
```

## Quick start

```bash
# no install needed — run it from the repo
python3 -m memorybox --box ./mem init
python3 -m memorybox --box ./mem remember \
    --entity "Pricing" --claim "Deposit is 30 percent before materials are ordered" \
    --source "owner decision"
python3 -m memorybox --box ./mem log --kind decided \
    --text "Follow-ups go out three days after a quote with no reply" --source "owner"
python3 -m memorybox --box ./mem pack \
    --task "Write the follow-up email for the Maple St quote" --budget 800
python3 -m memorybox --box ./mem consolidate     # forgetting pass
python3 -m memorybox --box ./mem stats
python3 -m memorybox demo                        # seeded demo + measured report
```

Or install it (`pip install .`) and use the `memorybox` command.

## Drop it into your own system

Memory in a Box is built to **live everywhere**: it is a module first and
a CLI second. The whole integration surface is one class:

```python
from memorybox import MemoryBox

mem = MemoryBox.open("~/state/my-agent-memory")
mem.remember("SquaresUp pricing", "Flat $79 CAD/month", source="owner decision, 2026-11-27")
mem.log("decided", "PayPal is the selling rail, not Stripe", source="owner, voice call")

pack = mem.pack("Draft today's post", budget=800)
prompt_context = pack.context        # hand this to the model
print(pack.report["savings_pct"])    # what the packer saved you

mem.consolidate()                    # forgetting pass, on your schedule
```

Integration points, by design:

- **One directory per host.** A box is a folder; hosts keep their own
  layout and lifecycles. Two hosts never share a box by accident.
- **No framework coupling.** Stdlib only, no network, no LLM calls —
  ranking is keyword/recency/salience, deterministic and testable.
- **Replaces a flat log cleanly.** If your system today keeps a JSONL
  memory log, the swap is: `log()` writes episodes, `remember()` writes
  facts, `pack()` replaces "read the whole file into the prompt."
  (Company OS made exactly this swap — its executives now run on a
  MemoryBox; see the integration tests in that repo.)
- **Gate-safe.** Memory only *informs* a prompt. It has no send/post/pay
  surface, so it cannot bypass a host's approval gate.

## Rules baked in

1. **Nothing stored without a source.** Facts and episodes are refused
   without one. Every claim in a pack can be traced.
2. **Corrections replace, never pile up.** `correct()` supersedes the old
   fact: it stays in the store, marked, pointing at its replacement.
3. **Hard budget, printed report.** Every pack states packed vs naive
   tokens. No silent truncation.
4. **Forgetting is archiving.** Pruned items keep their row and gain a
   reason in `archive.jsonl`. Nothing is hard-deleted.
5. **Deterministic.** Same box + same task + same budget = same pack.

## Honest limits (v1)

- Token counts are a 4-chars/token **estimate**, not a model tokenizer.
  Consistent on both sides of every comparison, but an estimate.
- Ranking is keyword-based. It will miss a paraphrase a vector search
  would catch; embeddings are a v2 question, deliberately not in v1.
- The forgetting engine prunes *facts*. Episodes are append-only in v1;
  episode summarisation is future work.
- Salience is set by whoever writes the fact (default 0.5). Garbage
  salience in, garbage ranking out — the source rule is the real guard.

## Tests

```bash
python3 -m unittest discover -s tests   # 16 tests
```

## License

MIT.
