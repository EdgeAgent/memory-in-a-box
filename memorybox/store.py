"""Semantic store: typed facts in SQLite.

Every fact is (entity, claim, source, date, salience). A fact with no
source is refused. Corrections supersede: the old row is kept, marked
'superseded', and points at its replacement -- history is never rewritten
and claims never pile up as duplicates.
"""

import sqlite3
from datetime import date as _date

SCHEMA = """
CREATE TABLE IF NOT EXISTS facts (
    id            INTEGER PRIMARY KEY,
    entity        TEXT NOT NULL,
    claim         TEXT NOT NULL,
    source        TEXT NOT NULL,
    date          TEXT NOT NULL,
    salience      REAL NOT NULL DEFAULT 0.5,
    status        TEXT NOT NULL DEFAULT 'active',
    supersedes    INTEGER,
    superseded_by INTEGER,
    uses          INTEGER NOT NULL DEFAULT 0,
    last_used     TEXT,
    archive_reason TEXT
);
"""


def _today():
    return _date.today().isoformat()


class SemanticStore:
    def __init__(self, db_path):
        self.conn = sqlite3.connect(str(db_path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    # -- writes ---------------------------------------------------------
    def add_fact(self, entity, claim, source, date=None, salience=0.5,
                 supersedes=None):
        if not source or not str(source).strip():
            raise ValueError("a fact cannot be stored without a source")
        if not entity or not claim:
            raise ValueError("a fact needs an entity and a claim")
        date = date or _today()
        salience = min(1.0, max(0.0, float(salience)))
        cur = self.conn.execute(
            "INSERT INTO facts (entity, claim, source, date, salience, supersedes)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (entity, claim, source, date, salience, supersedes),
        )
        new_id = cur.lastrowid
        if supersedes is not None:
            self.conn.execute(
                "UPDATE facts SET status='superseded', superseded_by=?"
                " WHERE id=? AND status='active'",
                (new_id, supersedes),
            )
        self.conn.commit()
        return new_id

    def correct(self, entity, claim, source, date=None, salience=None,
                replaces=None):
        """Store a correction. The fact it replaces is superseded, not edited.

        `replaces` names the fact id to supersede; without it, the most
        recent active fact for the entity is superseded.
        """
        target = replaces
        if target is None:
            row = self.conn.execute(
                "SELECT id FROM facts WHERE lower(entity)=lower(?)"
                " AND status='active' ORDER BY date DESC, id DESC LIMIT 1",
                (entity,),
            ).fetchone()
            target = row["id"] if row else None
        old = self.get(target) if target else None
        if salience is None:
            salience = old["salience"] if old else 0.5
        return self.add_fact(entity, claim, source, date=date,
                             salience=salience, supersedes=target)

    def mark_used(self, fact_ids, date=None):
        date = date or _today()
        self.conn.executemany(
            "UPDATE facts SET uses=uses+1, last_used=? WHERE id=?",
            [(date, fid) for fid in fact_ids],
        )
        self.conn.commit()

    def archive(self, fact_id, reason):
        self.conn.execute(
            "UPDATE facts SET status='archived', archive_reason=? WHERE id=?",
            (reason, fact_id),
        )
        self.conn.commit()

    # -- reads ----------------------------------------------------------
    def get(self, fact_id):
        row = self.conn.execute(
            "SELECT * FROM facts WHERE id=?", (fact_id,)).fetchone()
        return dict(row) if row else None

    def facts(self, status="active"):
        rows = self.conn.execute(
            "SELECT * FROM facts WHERE status=? ORDER BY date, id",
            (status,)).fetchall()
        return [dict(r) for r in rows]

    def all_facts(self):
        rows = self.conn.execute("SELECT * FROM facts ORDER BY id").fetchall()
        return [dict(r) for r in rows]

    def counts(self):
        out = {}
        for status in ("active", "superseded", "archived"):
            out[status] = self.conn.execute(
                "SELECT COUNT(*) c FROM facts WHERE status=?",
                (status,)).fetchone()["c"]
        return out

    def close(self):
        self.conn.close()
