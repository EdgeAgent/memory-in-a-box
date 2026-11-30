# Sandbox

A runnable demo of the whole Memory in a Box loop, on sample data.

```bash
python3 sandbox/run.py     # or: ./sandbox/run.sh
```

That's the only command. No install, no API keys, no network — the
box is built in a temp directory and discarded when the run ends.

What you watch, in seven stages:

1. **Remember** — 33 facts land in the semantic store, each with a source.
2. **Log** — 12 episodes append to the episodic log.
3. **Skills** — 5 procedural skills register (loaded only on trigger match).
4. **Pack** — the packer assembles context for one real task at a hard budget.
5. **Measure** — the packer prints packed vs naive tokens for *this* run.
6. **Correct** — one correction supersedes an old claim instead of piling up.
7. **Forget** — the forgetting engine archives stale memory, with reasons.

The sample data is the fictional "Harbourview Roofing" business that
ships in `memorybox/demo.py` — invented for the demo, nobody's real
memory. The numbers in stage 6 are measured live by the packer; on
this seed they come out at 442 packed vs 1,723 naive (74.3% saved).

Pacing pauses make the run readable on a screen recording; set
`SANDBOX_FAST=1` to skip them.
