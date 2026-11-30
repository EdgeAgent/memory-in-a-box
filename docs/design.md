# Memory in a Box — Design Note

*Edge Agency, 2026-11-28. This note is the basis for our own paper/post:
our architecture, our measured numbers, our wording.*

## The problem we built against

An agent with no memory layer re-reads everything, every session: the
same files, the same conclusions, the same tokens — and still forgets
yesterday's correction. The fix is not a bigger context window. It is a
memory that is **cheaper to consult than to rebuild**, with rules that
keep it honest as it grows.

## Our architecture — five layers

1. **Working memory — the context packer.** Given a task and a hard
   token budget, it assembles the smallest sufficient context and
   prints the cost of what it packed against the cost of dumping the
   whole store. Every pack is measured; there is no silent truncation.
2. **Episodic memory.** An append-only, dated log of what happened,
   what was decided, and what failed. The story, never rewritten.
3. **Semantic memory.** Typed facts — entity, claim, **source**, date,
   salience — in SQLite. A fact without a source is refused at the
   door. Corrections *supersede*: the old claim stays on record, marked,
   pointing at its replacement. Claims never pile up as near-duplicates.
4. **Procedural memory.** Skills as files, registered under trigger
   keywords and loaded **only** when a task matches. Loading every
   skill every time is the quiet token leak in most agent setups.
5. **The Forgetting Engine.** A consolidation pass that merges exact
   duplicates, decays salience by age and non-use (half-life decay with
   a use boost), and archives what falls below threshold — with the
   reason logged. Archiving is never deletion.

Design constraints: local only, no network, no LLM dependency (ranking
is keyword/recency/salience — deterministic, so the same box + task +
budget always produces the same pack, and the whole thing is testable).
Everything on disk is human-readable or queryable with stock tools.

## Our measured numbers (2026-11-28, from the code in the repo)

**Standalone demo** (fictional one-person roofing business: 33 facts,
12 episodes, 5 skills; one real weekly task; 450-token budget):

- Packed context: **442 tokens** vs naive full-store dump **1,723**
- **Saved 1,281 tokens — 74.3%**

**Company OS integration** (the C-suite running SquaresUp; Proof Vault
claims seeded as facts, one full executive cycle written back, then one
context pack per executive at a 600-token budget):

- Five executive packs: **2,946 tokens** vs **5,545** naive
- **Saved 2,599 tokens — 46.9%**, after a single day of accumulated memory

**The honest caveat, which is also the point:** during that first cycle
itself, the packer saved ~0% — the store held only seven seeded facts,
small enough that everything fit every prompt anyway. The saving is not
a property of the packer alone; it is a property of *memory that grows*.
By end of day one the store had already outgrown the per-prompt budget,
and the measured saving was 46.9%. A memory system's economics should
be reported that way: measured on the store you actually have, growing
the way yours actually grows.

Token counts use a 4-chars-per-token estimator applied identically to
both sides of every comparison. The ratios are the claims; absolute
counts are estimates.

## Verified behaviour (tests, all passing 2026-11-28)

- Memory in a Box suite: **16/16** — source rule enforced, corrections
  supersede (and packs return the correction, never the stale claim),
  skills load on match only, packs respect budget, forgetting archives
  with reasons and never deletes, dedupe keeps the newest.
- Company OS suite with integration tests: **66/66** (60 existing +
  6 new) — a full C-suite cycle runs on the memory layer with the
  approval gate untouched (every proposal still lands *pending*); a
  fact written by the CFO is recalled in the CRO's pack with its source
  intact; a superseded pricing fact returns the correction.

## How it drops in (integration points)

The whole surface is one class:

```python
from memorybox import MemoryBox

mem = MemoryBox.open("~/state/<host>-memory")
mem.remember(entity, claim, source=...)   # semantic
mem.log(kind, text, source=...)           # episodic
pack = mem.pack(task, budget=600)         # working
mem.consolidate()                         # forgetting
```

- **Company OS** (done 2026-11-28): `company_os/memory_box.py` —
  `CompanyMemory.for_state(state_path)` puts the box beside the state
  file; the Proof Vault seeds the semantic store; an LLM wrapper
  precedes every executive prompt with its own pack (same pattern as
  the existing context wrapper); `sync_run` writes the day back and
  consolidates. The old `memory.jsonl` is still written — it is the
  audit story; the box is the working memory. Gate rules untouched:
  memory informs prompts, it has no act surface.
- **Roboto / Jarvis** (future): same pattern — one box per host, the
  wake-word/voice layer calls `pack()` for the task it heard; episodic
  entries are the conversation's durable story.
- **Any host with a flat JSONL log today**: `log()` replaces the write
  side, `pack()` replaces "read the whole file into the prompt."

## Launch surfaces

1. **Its own GitHub repo** — `memory-in-a-box`, public, pro README with
   the measured demo numbers (push pending Kevin's signed-in session;
   the repo is committed locally).
2. **Company OS integration** — shipped in the Company OS repo as the
   worked example: the second system is the proof the module drops in.
3. **The Automation Legends paper/post** — built from this note: the
   five layers, the rules, and *our* measured numbers (74.3% on the
   demo store, 46.9% after one real day in Company OS, ~0% on day zero
   with the reason why). The contrast writes itself: vendor decks quote
   other people's percentages; we publish the ones our own code printed,
   including the unflattering one.

*Addendum, later on 2026-11-28: Company OS gained a sixth seat (Chief
Engineer) the same day. Re-running the identical cycle with all six
executives measured **3,538 packed vs 6,909 naive — 48.8% saved**. The
46.9% figure above stands as the five-executive measurement from the
integration run itself.*

## Known limits (v1, stated in the README too)

- Token counts are estimates (4 chars/token), consistent on both sides.
- Keyword ranking misses paraphrases a vector search would catch;
  embeddings are a v2 question, deliberately excluded from v1.
- The forgetting engine prunes facts; episodes are append-only in v1.
- Salience is only as good as whoever writes the fact — the source rule
  is the real guard.
