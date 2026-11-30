# Measured numbers — sources and reproduction

Every number used on the README, the site posts, and the offer traces
to a run of code in this repo or its production host. No borrowed
benchmarks, no vendor figures.

## 1. Demo / sandbox: 74.3% saved

| | Tokens |
|---|---|
| Packed context | 442 |
| Naive full-store dump | 1,723 |
| Saved | 1,281 (74.3%) |

- **What ran:** the bundled seed — a fictional one-person roofing
  business (33 facts, 12 episodes, 5 skills) — packed for the task
  *"Write the follow-up email to Diane about the Maple St quote,
  including the designer shingle upgrade as a separate line"* at a
  450-token budget. Pack contents: 4/33 facts, 5/12 episodes, 1/5 skills.
- **Reproduce:** `./sandbox/run.sh` (full loop, prints the numbers) or
  `python3 -m memorybox demo` (fresh box each time — re-running against
  an existing demo box re-seeds it and changes the totals).
- **Method:** token counts use the packer's own 4-chars-per-token
  estimator, applied identically to the packed context and the naive
  full-store dump. The ratio is the claim.

## 2. Production: 48.8% saved (Company OS)

| | Tokens |
|---|---|
| Packed context | 3,538 |
| Naive full-store dump | 6,909 |
| Saved | 48.8% |

- **What ran:** a full C-suite working cycle in
  [Company OS](https://github.com/EdgeAgent/agent-company-os) after its
  flat memory log was replaced with a MemoryBox (integration commit
  `dea5c51` in that repo, 2026-11-28). Same estimator, same method.

## 3. Engineering facts

- **24 tests**, all passing: `python3 -m unittest discover -s tests`
- **0 dependencies** — Python 3.10+ standard library only.
- **0 network calls** in the core. The optional ontology mapper is the
  only networked piece and is off by default.

## What is NOT claimed

- No latency figures (never measured; not claimed anywhere).
- No accuracy/recall benchmark against vector stores (ranking is
  keyword-based by design; see "Honest limits" in the README).
- The 74.3% is a demo-seed figure. Real savings scale with store size —
  the production figure (48.8%) is the conservative one to quote.
