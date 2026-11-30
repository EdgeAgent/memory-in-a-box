![Memory in a Box](assets/banner.png)

# Memory in a Box

<img align="right" src="assets/icon.png" alt="Memory in a Box icon" width="110">

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Tests](https://img.shields.io/badge/tests-24%20passing-brightgreen)
![Dependencies](https://img.shields.io/badge/dependencies-0%20(stdlib%20only)-brightgreen)
![Network](https://img.shields.io/badge/network-none-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

[![Watch: the commercial cut — the loop running live on the desk](assets/commercial-thumb.png)](assets/commercial.mp4)

*The 60-second cut: a working desk, the sandbox running on the screens for real. Prefer the raw proof? The [plain capture](assets/sandbox-capture.mp4) is the unedited run, numbers landing live.*

**A token-saving memory system for AI agents.** Your agent re-reads the same
files every morning, reaches the same conclusions, and pays for the same
tokens. Memory in a Box gives it a memory that is *cheaper to consult than
to rebuild*: five layers, one hard rule — nothing is stored without a
source — and a context packer that assembles the smallest sufficient
context for each task instead of dumping the whole store into the prompt.

Local only. No network calls. No LLM dependency. Everything it remembers
is human-readable on disk.

## Try it in 60 seconds

```bash
git clone https://github.com/EdgeAgent/memory-in-a-box
cd memory-in-a-box
./sandbox/run.sh
```

One command, no install, no API keys. The sandbox runs the full loop —
remember → log → skills → pack → measure → correct → forget — on a
clearly-labelled fictional business and prints the run's real numbers:
**442 tokens packed vs 1,723 naive (74.3% saved)**. See
[`sandbox/`](sandbox/) for how it is put together.

![The sandbox run, real output: 442 tokens packed vs 1,723 naive, 74.3% saved](assets/terminal-result.png)

## Measured, not marketed

On the bundled demo (a fictional one-person roofing business: 33 facts,
12 episodes, 5 skills), packing context for one real weekly task at a
450-token budget:

| | Tokens |
|---|---|
| Packed context | **442** |
| Naive full-store dump | 1,723 |
| **Saved** | **1,281 (74.3%)** |

Second measurement, from production use: integrated into
[Company OS](https://github.com/EdgeAgent/agent-company-os), a full
C-suite working cycle packed **3,538 tokens against 6,909 naive —
48.8% saved**.

Both numbers come out of the tools in this repo — run them and check.
Token counts use a 4-chars-per-token estimator applied identically to
both sides; the *ratio* is the claim, and it grows with the store: the
bigger the memory, the more a full dump wastes. Full sourcing for every
number: [`business/measured-numbers.md`](business/measured-numbers.md).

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

A box on disk is just a directory: `memory.db` (SQLite semantic store),
`episodes.jsonl` (append-only log), `skills.json` + `skills/` (procedural
registry and files), `archive.jsonl` (everything pruned, with reasons).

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

A module first, a CLI second. The whole integration surface is one class:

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

- **One directory per host.** Hosts keep their own layout and lifecycle;
  two hosts never share a box by accident.
- **No framework coupling.** Stdlib only, no network, no LLM calls —
  ranking is keyword/recency/salience, deterministic and testable.
- **Replaces a flat log cleanly.** `log()` writes episodes, `remember()`
  writes facts, `pack()` replaces "read the whole file into the prompt."
  Company OS made exactly this swap.
- **Gate-safe.** Memory only *informs* a prompt. It has no send/post/pay
  surface, so it cannot bypass a host's approval gate.

## Ontology drafts (optional, v0.2)

Point the box at an existing database and an auto-ontology mapper
(NVIDIA's open-source mapper, Apache-2.0) drafts the semantic store from
the schema — entities and claims proposed, never silently trusted:
every drafted fact still needs a source before it can be stored. Off by
default; the core stays stdlib-only and network-free.

## Rules baked in

1. **Nothing stored without a source.** Every claim in a pack can be traced.
2. **Corrections replace, never pile up.** `correct()` supersedes the old
   fact: it stays in the store, marked, pointing at its replacement.
3. **Hard budget, printed report.** Every pack states packed vs naive
   tokens. No silent truncation.
4. **Forgetting is archiving.** Pruned items keep their row and gain a
   reason in `archive.jsonl`. Nothing is hard-deleted.
5. **Deterministic.** Same box + same task + same budget = same pack.

## Honest limits

- Token counts are a 4-chars/token **estimate**, not a model tokenizer.
  Consistent on both sides of every comparison, but an estimate.
- Ranking is keyword-based. It will miss a paraphrase a vector search
  would catch; embeddings are a v2 question, deliberately not in v1.
- The forgetting engine prunes *facts*. Episodes are append-only in v1;
  episode summarisation is future work.
- Salience is set by whoever writes the fact (default 0.5). Garbage
  salience in, garbage ranking out — the source rule is the real guard.

## If it doesn't work for you

The remedy, in writing — the exit before the entrance:

- **The numbers are the contract.** The sandbox is deterministic: same
  seed, same numbers, on your machine. If `./sandbox/run.sh` does not
  print 442 vs 1,723 (74.3% saved), that is a bug by definition — file
  an issue and it gets fixed, or the figure in this README gets
  corrected to what actually reproduces. No silent numbers.
- **The library is free and MIT.** If it doesn't fit your system, you
  are out the ten minutes it took to run the sandbox — there is nothing
  to refund because there is nothing to buy.
- **Paid work (course, installs)** is scoped in writing before it
  starts, and the same rule applies to it: the memory layer is measured
  against your own current setup with the packer's printed report, and
  the measured result is what you judge it on — see
  [`business/offer.md`](business/offer.md).

## The business side

**Free vs paid — the library itself is never the paid tier:**

| | What it is | Price |
|---|---|---|
| **Memory in a Box (this repo)** | The full library — five layers, packer, CLI, sandbox. MIT. | **Free** |
| **Business in a Box: The Demo Course** | The video course teaching the whole system, Memory in a Box included | **$49** |
| **Done-for-you install** | Company OS + Memory in a Box, wired to your business, scoped in writing first | **from $500** |

There is no hosted/SaaS tier and no paid tier of the library itself. The full offer — and the guarantees actually made, and no others — is [`business/offer.md`](business/offer.md).

Everything about this product lives in this repo:

- **Positioning** — what it is, who it is for, why it wins:
  [`business/positioning.md`](business/positioning.md)
- **Measured numbers, sourced** — every figure and how to reproduce it:
  [`business/measured-numbers.md`](business/measured-numbers.md)
- **The offer** — how Memory in a Box is sold and supported:
  [`business/offer.md`](business/offer.md)
- **Design note** — the architecture in full:
  [`docs/design.md`](docs/design.md)
- **Panel report** — a 300-person simulated buyer panel on this repo:
  [`docs/panel-report-2026-11-28.md`](docs/panel-report-2026-11-28.md)

## Tests

```bash
python3 -m unittest discover -s tests   # 24 tests
```

## License

MIT.
