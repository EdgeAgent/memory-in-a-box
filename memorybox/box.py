"""A Box is one memory directory on disk:

    <box>/
      memory.db       semantic store (SQLite)
      episodes.jsonl  episodic log (append-only)
      skills.json     procedural registry index
      skills/         skill files (markdown)
      archive.jsonl   forgetting-engine archive log (nothing hard-deleted)

Everything in it is human-readable or queryable with stock tools.
"""

import json
from pathlib import Path

from . import episodes as _episodes
from .skills import SkillRegistry
from .store import SemanticStore


class Box:
    def __init__(self, path):
        self.path = Path(path)
        self.path.mkdir(parents=True, exist_ok=True)
        self.db_path = self.path / "memory.db"
        self.episodes_path = self.path / "episodes.jsonl"
        self.archive_path = self.path / "archive.jsonl"
        for p in (self.episodes_path, self.archive_path):
            p.touch(exist_ok=True)
        self.store = SemanticStore(self.db_path)
        self.skills = SkillRegistry(self.path)

    # -- episodic -------------------------------------------------------
    def log(self, kind, text, source, ts=None):
        return _episodes.append(self.episodes_path, kind, text, source, ts=ts)

    def episodes(self):
        return _episodes.read_all(self.episodes_path)

    # -- archive log ----------------------------------------------------
    def archive_log(self, record):
        with open(self.archive_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

    def archived_records(self):
        out = []
        with open(self.archive_path, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    out.append(json.loads(line))
        return out

    def close(self):
        self.store.close()
