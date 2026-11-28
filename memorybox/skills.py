"""Procedural layer: a skills registry.

Skills are markdown files registered with trigger keywords. They are
loaded ONLY when a trigger matches the task at hand -- never all at
once. That discipline is half the token saving.
"""

import json
import os
import re
import shutil


class SkillRegistry:
    def __init__(self, box_dir):
        self.dir = box_dir / "skills"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.index_path = box_dir / "skills.json"
        if not self.index_path.exists():
            self._save([])

    def _load(self):
        with open(self.index_path, encoding="utf-8") as fh:
            return json.load(fh)

    def _save(self, entries):
        with open(self.index_path, "w", encoding="utf-8") as fh:
            json.dump(entries, fh, indent=2, ensure_ascii=False)

    def add(self, name, source_file, triggers):
        if not triggers:
            raise ValueError("a skill needs at least one trigger keyword")
        dest = self.dir / f"{name}.md"
        if os.path.abspath(source_file) != os.path.abspath(dest):
            shutil.copyfile(source_file, dest)
        entries = [e for e in self._load() if e["name"] != name]
        entries.append({
            "name": name,
            "file": dest.name,
            "triggers": [t.lower() for t in triggers],
        })
        self._save(entries)
        return dest

    def all(self):
        return self._load()

    def text(self, entry):
        with open(self.dir / entry["file"], encoding="utf-8") as fh:
            return fh.read()

    def match(self, task):
        """Return only the skills whose triggers fire for this task."""
        words = set(re.findall(r"[a-z0-9]+", task.lower()))
        hits = []
        for entry in self._load():
            for trig in entry["triggers"]:
                if trig in words or trig in task.lower():
                    hits.append(entry)
                    break
        return hits
