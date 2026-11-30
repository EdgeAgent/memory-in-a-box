# Positioning — Memory in a Box

**What it is.** A token-saving memory system for AI agents: five layers
(working-memory packer, episodic log, semantic store, procedural skills,
forgetting engine) in one dependency-free Python package. Local only, no
network calls, no LLM dependency, everything human-readable on disk.

**The problem.** Agents that work from flat files or full-history prompts
re-read everything, every session. Context cost compounds daily, and the
waste grows with the memory itself. Most "agent memory" products answer
with a hosted vector database — a subscription, a network dependency,
and memory you cannot open and read.

**Who it is for.**
- Builders running persistent AI agents (assistants, agent crews,
  automation backends) who feel the daily token bill.
- AI automation agencies shipping agent systems to clients, who need
  memory that is auditable — every fact traceable to a source.
- Solo operators running a one-person business on agents, who need the
  system to remember decisions correctly (corrections supersede, never
  pile up) without a platform bill.

**Why it wins.**
1. **Measured, not marketed.** The headline numbers (74.3% on the demo,
   48.8% in production inside Company OS) are printed by the tool itself
   and reproducible from this repo in one command.
2. **The source rule.** Nothing is stored without a source. Agent memory
   that cannot show its receipts is a liability in client work; this one
   can.
3. **Deterministic.** Same box + same task + same budget = same pack.
   No embeddings roulette, no hosted black box.
4. **Zero dependencies.** Python standard library only. It runs anywhere
   Python runs, offline, forever, at $0.
5. **Gate-safe by design.** Memory informs prompts; it has no send,
   post, or pay surface, so it composes with a human approval gate
   instead of bypassing one.

**Proof on the table.**
- The sandbox (`../sandbox/`) runs the whole loop in one command.
- Production integration: Company OS's executive crew runs on a
  MemoryBox (48.8% measured saving on a full working cycle).
- 24 passing tests, MIT licence, full design note in `../docs/`.

**Where it sits.** Memory in a Box is the memory layer of Edge Agency's
In-a-Box family: it ships inside Business in a Box: C-Suite (Company
OS), is taught in the Automation Legends classroom, and is the reference
implementation behind the done-for-you installs (see `offer.md`).
