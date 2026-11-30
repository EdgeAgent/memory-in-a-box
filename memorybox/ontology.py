"""Ontology mapping: draft semantic facts from structured metadata.

Inspired by NVIDIA Auto Ontology (github.com/NVIDIA/auto-ontology,
Apache-2.0): an ontology -- business terms mapped to the data they live
in, plus the relationships between them -- is the context layer that
makes an agent's memory trustworthy. Auto Ontology builds that layer
automatically from enterprise database metadata and serves it to agents
over MCP, CLI and API.

Memory in a Box takes the same idea at box scale, under box rules:

* DRAFTS, NEVER TRUTH. Everything this module produces is a draft fact.
  A draft enters the semantic store clearly labelled in its source and
  at low salience. It becomes trusted the way anything does here: a
  human (or a host application's approval gate) confirms it, and a
  correction supersedes it. Nothing here silently promotes a draft.
* SOURCE OR NOTHING. The store refuses facts without a source; drafts
  are no exception. Every draft names the metadata it was derived from.
* LOCAL FIRST. The built-in mapper is deterministic -- schema metadata
  in, draft facts out, no network, no LLM. A live NVIDIA Auto Ontology
  deployment is an OPTIONAL second source of drafts (see
  AutoOntologyClient); the box works fully without one.
"""

import json
import os
import urllib.request

DRAFT_TAG = "auto-ontology draft"
DRAFT_SALIENCE = 0.3


class OntologyNotConfigured(RuntimeError):
    """Raised when the optional live Auto Ontology link is not set up."""


# -- the local deterministic mapper -------------------------------------

def _claim_for_column(table, column):
    ctype = column.get("type")
    base = f"column {column['name']}"
    if ctype:
        base += f" ({ctype})"
    if column.get("primary_key"):
        base += ", primary key"
    if column.get("nullable") is False:
        base += ", required"
    return f"Table {table} has {base}"


def _claim_for_reference(table, column):
    ref = column["references"]
    return (f"Table {table} references {ref['table']} "
            f"via {column['name']} -> {ref['table']}.{ref['column']}")


def draft_facts(tables):
    """Turn schema metadata into (entity, claim) draft pairs.

    `tables` is a list of dicts:
        {"name": "invoice",
         "comment": "optional human description",
         "columns": [{"name": "id", "type": "integer",
                      "primary_key": True, "nullable": False,
                      "references": {"table": "customer",
                                     "column": "id"}}]}
    Only "name" is required, per table and per column.
    """
    drafts = []
    for table in tables:
        name = table.get("name")
        if not name:
            raise ValueError("every table needs a name")
        if table.get("comment"):
            drafts.append((name, f"Table {name}: {table['comment']}"))
        for column in table.get("columns", []):
            if not column.get("name"):
                raise ValueError(f"a column of table {name} has no name")
            drafts.append((name, _claim_for_column(name, column)))
            if column.get("references"):
                drafts.append((name, _claim_for_reference(name, column)))
    return drafts


def map_metadata(store, tables, source, date=None):
    """Draft facts from schema metadata into a SemanticStore.

    `source` names where the metadata came from (a schema dump, a
    database, a client export). Drafts already present as active facts
    are skipped, so re-running a map never piles up duplicates.
    Returns {"drafted": [fact ids], "skipped": n}.
    """
    if not source or not str(source).strip():
        raise ValueError("mapping needs a source for its drafts")
    labelled = f"{DRAFT_TAG} <- {source}"
    existing = {(f["entity"], f["claim"]) for f in store.facts()}
    drafted, skipped = [], 0
    for entity, claim in draft_facts(tables):
        if (entity, claim) in existing:
            skipped += 1
            continue
        drafted.append(store.add_fact(entity, claim, labelled,
                                      date=date, salience=DRAFT_SALIENCE))
        existing.add((entity, claim))
    return {"drafted": drafted, "skipped": skipped}


# -- the optional live link: NVIDIA Auto Ontology ------------------------

class AutoOntologyClient:
    """Thin read-only client for a live Auto Ontology deployment.

    Auto Ontology serves its ontology over a REST API (and an MCP
    server) once deployed next to a client's databases. This client
    pulls its terms and turns them into draft facts in the box --
    the same draft rules apply: labelled source, low salience,
    duplicates skipped, nothing promoted without review.

    Configuration is environment-only; no key is ever stored in the
    box or in code:

        MEMORYBOX_AUTO_ONTOLOGY_URL       e.g. http://localhost:3000
        MEMORYBOX_AUTO_ONTOLOGY_API_KEY   the deployment's key

    `opener` is injectable for tests; production uses urllib.
    """

    def __init__(self, base_url=None, api_key=None, opener=None):
        self.base_url = (base_url
                         or os.environ.get("MEMORYBOX_AUTO_ONTOLOGY_URL"))
        self.api_key = (api_key
                        or os.environ.get("MEMORYBOX_AUTO_ONTOLOGY_API_KEY"))
        self._opener = opener or self._urllib_opener

    @property
    def configured(self):
        return bool(self.base_url)

    def _urllib_opener(self, path):
        req = urllib.request.Request(self.base_url.rstrip("/") + path)
        if self.api_key:
            req.add_header("Authorization", f"Bearer {self.api_key}")
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _get(self, path):
        if not self.configured:
            raise OntologyNotConfigured(
                "no Auto Ontology deployment configured: set "
                "MEMORYBOX_AUTO_ONTOLOGY_URL (and, if the deployment "
                "requires it, MEMORYBOX_AUTO_ONTOLOGY_API_KEY)")
        return self._opener(path)

    def check_readiness(self):
        """True when the deployment answers its readiness check."""
        data = self._get("/api/readiness")
        return bool(data.get("ready", data.get("ok", False)))

    def search_terms(self, query):
        """Raw term records matching `query` from the deployment."""
        data = self._get(f"/api/terms?search={query}")
        if isinstance(data, dict):
            return data.get("terms", data.get("results", []))
        return data

    def import_terms(self, store, query, date=None):
        """Pull terms for `query` and draft them into the store.

        Each term becomes one draft fact: the entity is the term name,
        the claim is its definition (or its mapped table/columns when
        no definition is published). Returns the map_metadata-style
        report: {"drafted": [ids], "skipped": n}.
        """
        terms = self.search_terms(query)
        labelled = f"{DRAFT_TAG} <- auto-ontology at {self.base_url}"
        existing = {(f["entity"], f["claim"]) for f in store.facts()}
        drafted, skipped = [], 0
        for term in terms:
            name = term.get("name") or term.get("term")
            if not name:
                continue
            definition = term.get("definition") or term.get("description")
            if definition:
                claim = f"Term {name}: {definition}"
            elif term.get("table"):
                claim = f"Term {name} maps to table {term['table']}"
            else:
                claim = f"Term {name} exists in the ontology"
            if (name, claim) in existing:
                skipped += 1
                continue
            drafted.append(store.add_fact(name, claim, labelled,
                                          date=date,
                                          salience=DRAFT_SALIENCE))
            existing.add((name, claim))
        return {"drafted": drafted, "skipped": skipped}
