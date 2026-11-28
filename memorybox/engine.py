"""The Forgetting Engine: consolidate + prune.

Memory that only grows is a cost, not an asset. A consolidate pass:

  1. merges exact duplicates (same entity + same claim text), keeping
     the newest and archiving the rest;
  2. decays each fact's effective salience by age since it was last
     used (half-life decay), with a small boost for facts that get used;
  3. archives facts whose effective salience falls below the threshold.

Archiving is never deletion: the row stays in the store marked
'archived', and a record with the reason is appended to archive.jsonl.
"""

import re
from datetime import date

from .episodes import append as log_episode


def effective_salience(fact, today, half_life_days=30.0):
    anchor = fact.get("last_used") or fact["date"]
    try:
        d = date.fromisoformat(str(anchor)[:10])
    except ValueError:
        d = today
    age = max(0, (today - d).days)
    decay = 0.5 ** (age / half_life_days)
    use_boost = 1.0 + 0.1 * min(fact.get("uses", 0), 5)
    return fact["salience"] * decay * use_boost


def _normalize(claim):
    return re.sub(r"\s+", " ", claim.strip().lower())


def consolidate(box, today=None, half_life_days=30.0, threshold=0.05,
                dry_run=False):
    today = today or date.today()
    archived = []

    def _archive(fact, reason):
        archived.append({"id": fact["id"], "entity": fact["entity"],
                         "claim": fact["claim"], "reason": reason})
        if not dry_run:
            box.store.archive(fact["id"], reason)
            box.archive_log({
                "ts": today.isoformat(), "fact_id": fact["id"],
                "entity": fact["entity"], "claim": fact["claim"],
                "source": fact["source"], "reason": reason,
            })

    # 1. exact duplicates: same entity, same normalized claim
    groups = {}
    for f in box.store.facts(status="active"):
        groups.setdefault((f["entity"].lower(), _normalize(f["claim"])), []).append(f)
    for group in groups.values():
        if len(group) < 2:
            continue
        group.sort(key=lambda f: (f["date"], f["id"]))
        keeper = group[-1]
        for dup in group[:-1]:
            _archive(dup, f"exact duplicate of fact #{keeper['id']}")

    # 2 + 3. decay and prune
    for f in box.store.facts(status="active"):
        eff = effective_salience(f, today, half_life_days)
        if eff < threshold:
            _archive(f, f"salience decayed to {eff:.3f} "
                        f"(threshold {threshold}, half-life {half_life_days:g}d)")

    report = {
        "date": today.isoformat(),
        "dry_run": dry_run,
        "archived": archived,
        "archived_count": len(archived),
        "remaining_active": len(box.store.facts(status="active")),
    }
    if not dry_run:
        log_episode(box.episodes_path, "note",
                    f"Consolidation pass: archived {len(archived)} fact(s), "
                    f"{report['remaining_active']} active.",
                    source="forgetting-engine")
    return report
