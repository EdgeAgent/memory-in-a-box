"""The context packer -- the token saver, and the piece that pays first.

Given a task and a hard token budget, it assembles the smallest
sufficient context from the box:

  * facts are ranked by keyword relevance + salience + use history
  * episodes are ranked by keyword relevance + recency
  * skills are included ONLY when a trigger matches the task

It then reports packed tokens vs the naive cost of dumping the whole
store into the prompt, measured with the same estimator on both sides.
Ranking is deterministic: same box + same task + same budget = same pack.
"""

import re
from datetime import date

from .tokens import count_tokens

STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "for", "in", "on", "is",
    "are", "was", "were", "be", "with", "this", "that", "it", "as", "at",
    "by", "from", "our", "your", "we", "you", "what", "when", "how",
}


def _words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower())
            if len(w) >= 3 and w not in STOPWORDS}


def _age_days(iso, today):
    try:
        d = date.fromisoformat(str(iso)[:10])
    except ValueError:
        return 0
    return max(0, (today - d).days)


def render_fact(f):
    return f"FACT [{f['entity']}] {f['claim']} (source: {f['source']}, {f['date']})"


def render_episode(e):
    return f"EPISODE [{e['ts'][:10]} {e['kind']}] {e['text']}"


def render_skill(entry, text):
    return f"SKILL [{entry['name']}]\n{text.rstrip()}"


def naive_count(box):
    """Token cost of dumping the whole store into a prompt, unfiltered."""
    parts = [render_fact(f) for f in box.store.facts(status="active")]
    parts += [render_episode(e) for e in box.episodes()]
    parts += [render_skill(e, box.skills.text(e)) for e in box.skills.all()]
    return count_tokens("\n".join(parts) + "\n") if parts else 0


class PackResult:
    def __init__(self, context, report, fact_ids):
        self.context = context
        self.report = report
        self.fact_ids = fact_ids

    def __str__(self):
        return self.context


def pack(box, task, budget, today=None):
    """Assemble a context pack for `task` within `budget` tokens."""
    if budget <= 0:
        raise ValueError("budget must be a positive token count")
    today = today or date.today()
    task_words = _words(task)

    facts = box.store.facts(status="active")
    episodes = box.episodes()
    all_skills = box.skills.all()
    matched_skills = box.skills.match(task)

    candidates = []  # (score, kind_order, tiebreak, kind, ref, rendered)

    for f in facts:
        overlap = len(task_words & _words(f["entity"] + " " + f["claim"]))
        score = overlap * 2.0 + f["salience"] + 0.1 * min(f["uses"], 5)
        candidates.append((score, 0, -f["id"], "fact", f["id"], render_fact(f)))

    for i, e in enumerate(episodes):
        overlap = len(task_words & _words(e["text"]))
        recency = 1.0 / (1.0 + _age_days(e["ts"], today) / 30.0)
        score = overlap * 2.0 + recency
        candidates.append((score, 1, -i, "episode", i, render_episode(e)))

    for entry in matched_skills:
        text = box.skills.text(entry)
        overlap = len(task_words & _words(text))
        score = 3.0 + overlap  # a matched skill is presumed relevant
        candidates.append((score, 2, entry["name"], "skill",
                           entry["name"], render_skill(entry, text)))

    candidates.sort(key=lambda c: (-c[0], c[1], c[2]))

    header = f"# Context pack for task: {task}\n"
    used = count_tokens(header)
    lines = [header]
    included = {"fact": 0, "episode": 0, "skill": 0}
    fact_ids = []
    for _score, _ko, _tb, kind, ref, rendered in candidates:
        cost = count_tokens(rendered + "\n")
        if used + cost > budget:
            continue
        lines.append(rendered)
        used += cost
        included[kind] += 1
        if kind == "fact":
            fact_ids.append(ref)

    context = "\n".join(lines) + "\n"
    packed_tokens = count_tokens(context)

    # Naive baseline: dump EVERYTHING -- all active facts, all episodes,
    # all skills in full -- the way an agent with no memory layer works.
    naive_parts = [header]
    naive_parts += [render_fact(f) for f in facts]
    naive_parts += [render_episode(e) for e in episodes]
    naive_parts += [render_skill(e, box.skills.text(e)) for e in all_skills]
    naive_tokens = count_tokens("\n".join(naive_parts) + "\n")

    saved = naive_tokens - packed_tokens
    report = {
        "task": task,
        "budget": budget,
        "packed_tokens": packed_tokens,
        "naive_tokens": naive_tokens,
        "saved_tokens": saved,
        "savings_pct": round(100.0 * saved / naive_tokens, 1) if naive_tokens else 0.0,
        "included": included,
        "available": {
            "fact": len(facts),
            "episode": len(episodes),
            "skill": len(all_skills),
            "skill_matched": len(matched_skills),
        },
    }
    if fact_ids:
        box.store.mark_used(fact_ids)
    return PackResult(context, report, fact_ids)


def format_report(report):
    inc, av = report["included"], report["available"]
    return (
        f"Task: {report['task']}\n"
        f"Budget: {report['budget']} tokens\n"
        f"Packed context: {report['packed_tokens']} tokens "
        f"({inc['fact']}/{av['fact']} facts, {inc['episode']}/{av['episode']} episodes, "
        f"{inc['skill']}/{av['skill']} skills -- {av['skill_matched']} matched)\n"
        f"Naive full dump: {report['naive_tokens']} tokens\n"
        f"Saved: {report['saved_tokens']} tokens ({report['savings_pct']}%)"
    )
