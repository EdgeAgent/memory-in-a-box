"""MemoryBox -- the drop-in API surface.

This is the ONLY surface host applications need to import. Company OS,
Roboto/Jarvis, or any future build plugs memory in with:

    from memorybox import MemoryBox

    mem = MemoryBox.open("~/state/company-os-memory")
    mem.remember("SquaresUp pricing", "Flat $79 CAD/month",
                 source="owner decision, 2026-11-27")
    mem.log("decided", "PayPal is the selling rail, not Stripe",
            source="owner, voice call")
    pack = mem.pack("Draft today's SquaresUp post", budget=800)
    prompt_context = pack.context          # hand this to the model
    print(pack.report["savings_pct"])      # what the packer saved

Hosts keep their own storage layout; a MemoryBox is just a directory.
Swapping the basic JSONL log in an existing system for a MemoryBox
changes the call sites above and nothing else.
"""

from pathlib import Path

from .box import Box
from .engine import consolidate as _consolidate
from .packer import pack as _pack


class MemoryBox:
    def __init__(self, path):
        self._box = Box(Path(path))

    @classmethod
    def open(cls, path):
        """Open (creating if needed) the memory box at `path`."""
        return cls(path)

    @property
    def path(self):
        return self._box.path

    @property
    def box(self):
        """Escape hatch: the underlying Box (store, skills, paths)."""
        return self._box

    # -- semantic layer -------------------------------------------------
    def remember(self, entity, claim, source, date=None, salience=0.5):
        """Store a fact. Refused without a source. Returns the fact id."""
        return self._box.store.add_fact(entity, claim, source,
                                        date=date, salience=salience)

    def correct(self, entity, claim, source, date=None, replaces=None):
        """Store a correction; the fact it replaces is superseded."""
        return self._box.store.correct(entity, claim, source,
                                       date=date, replaces=replaces)

    def facts(self, status="active"):
        return self._box.store.facts(status=status)

    # -- ontology mapping (optional layer) --------------------------------
    def map_metadata(self, tables, source, date=None):
        """Draft semantic facts from schema metadata (tables/columns).

        Drafts are labelled in their source and stored at low salience;
        they become trusted only when confirmed or corrected like any
        other fact. Deterministic and local -- no network, no LLM.
        Returns {"drafted": [fact ids], "skipped": n}.
        """
        from .ontology import map_metadata as _map_metadata
        return _map_metadata(self._box.store, tables, source, date=date)

    def import_ontology_terms(self, query, client=None, date=None):
        """Draft facts from a live NVIDIA Auto Ontology deployment.

        Optional: needs MEMORYBOX_AUTO_ONTOLOGY_URL set (see
        memorybox.ontology.AutoOntologyClient). Raises
        OntologyNotConfigured when no deployment is configured.
        """
        from .ontology import AutoOntologyClient
        client = client or AutoOntologyClient()
        return client.import_terms(self._box.store, query, date=date)

    # -- episodic layer ---------------------------------------------------
    def log(self, kind, text, source, ts=None):
        """Append an episode: kind is happened | decided | failed | note."""
        return self._box.log(kind, text, source, ts=ts)

    def episodes(self):
        return self._box.episodes()

    # -- procedural layer -------------------------------------------------
    def register_skill(self, name, source_file, triggers):
        """Register a markdown skill file under trigger keywords."""
        return self._box.skills.add(name, source_file, triggers)

    def matching_skills(self, task):
        return self._box.skills.match(task)

    # -- working layer ----------------------------------------------------
    def pack(self, task, budget=1000):
        """Assemble the smallest sufficient context for a task.

        Returns a PackResult: .context is the prompt-ready text,
        .report carries packed vs naive token counts and the savings.
        """
        return _pack(self._box, task, budget)

    # -- forgetting engine --------------------------------------------------
    def consolidate(self, half_life_days=30.0, threshold=0.05, dry_run=False):
        """Run one forgetting pass: dedupe, decay, archive (never delete)."""
        return _consolidate(self._box, half_life_days=half_life_days,
                            threshold=threshold, dry_run=dry_run)

    # -- introspection ------------------------------------------------------
    def stats(self):
        from .packer import naive_count
        counts = self._box.store.counts()
        return {
            "path": str(self._box.path),
            "facts_active": counts["active"],
            "facts_superseded": counts["superseded"],
            "facts_archived": counts["archived"],
            "episodes": len(self.episodes()),
            "skills": len(self._box.skills.all()),
            "full_store_tokens": naive_count(self._box),
        }

    def close(self):
        self._box.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
