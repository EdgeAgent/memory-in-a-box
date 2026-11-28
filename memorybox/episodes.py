"""Episodic log: append-only JSONL of what happened / was decided / failed.

Entries are never edited in place. Each entry carries a source, like
everything else in the box.
"""

import json
from datetime import datetime

KINDS = ("happened", "decided", "failed", "note")


def append(path, kind, text, source, ts=None):
    if kind not in KINDS:
        raise ValueError(f"episode kind must be one of {KINDS}")
    if not source or not str(source).strip():
        raise ValueError("an episode cannot be stored without a source")
    entry = {
        "ts": ts or datetime.now().isoformat(timespec="seconds"),
        "kind": kind,
        "text": text,
        "source": source,
    }
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def read_all(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]
    except FileNotFoundError:
        return []
