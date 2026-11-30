"""Ontology mapping tests -- drafts, dedupe, and the optional live link."""

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from memorybox import MemoryBox
from memorybox.ontology import (
    AutoOntologyClient,
    OntologyNotConfigured,
    draft_facts,
)

SCHEMA = [
    {"name": "customer", "comment": "A person or company that buys",
     "columns": [
         {"name": "id", "type": "integer", "primary_key": True,
          "nullable": False},
         {"name": "email", "type": "text"},
     ]},
    {"name": "invoice",
     "columns": [
         {"name": "id", "type": "integer", "primary_key": True},
         {"name": "customer_id", "type": "integer",
          "references": {"table": "customer", "column": "id"}},
         {"name": "total", "type": "numeric"},
     ]},
]


class OntologyTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.mem = MemoryBox.open(Path(self.tmp) / "box")

    def tearDown(self):
        self.mem.close()


class TestDraftFacts(unittest.TestCase):
    def test_drafts_cover_tables_columns_and_references(self):
        drafts = dict()
        for entity, claim in draft_facts(SCHEMA):
            drafts.setdefault(entity, []).append(claim)
        self.assertIn("Table customer: A person or company that buys",
                      drafts["customer"])
        self.assertTrue(any("primary key" in c and "required" in c
                            for c in drafts["customer"]))
        self.assertTrue(any("references customer" in c
                            for c in drafts["invoice"]))

    def test_table_without_name_is_refused(self):
        with self.assertRaises(ValueError):
            draft_facts([{"columns": []}])


class TestMapMetadata(OntologyTestCase):
    def test_drafts_are_labelled_low_salience_and_sourced(self):
        report = self.mem.map_metadata(SCHEMA, source="crm schema dump")
        self.assertEqual(len(report["drafted"]), 7)
        self.assertEqual(report["skipped"], 0)
        fact = self.mem.facts()[0]
        self.assertIn("auto-ontology draft", fact["source"])
        self.assertIn("crm schema dump", fact["source"])
        self.assertEqual(fact["salience"], 0.3)

    def test_mapping_requires_a_source(self):
        with self.assertRaises(ValueError):
            self.mem.map_metadata(SCHEMA, source="  ")

    def test_remapping_never_duplicates(self):
        self.mem.map_metadata(SCHEMA, source="crm schema dump")
        report = self.mem.map_metadata(SCHEMA, source="crm schema dump")
        self.assertEqual(report["drafted"], [])
        self.assertEqual(report["skipped"], 7)
        self.assertEqual(len(self.mem.facts()), 7)

    def test_a_draft_can_be_certified_by_correction(self):
        self.mem.map_metadata(SCHEMA, source="crm schema dump")
        self.mem.correct("customer",
                         "Table customer: a paying client of the shop",
                         source="owner review")
        active = [f for f in self.mem.facts()
                  if f["entity"] == "customer"
                  and "paying client" in f["claim"]]
        self.assertEqual(len(active), 1)
        self.assertEqual(active[0]["source"], "owner review")


class TestLiveLink(OntologyTestCase):
    def test_unconfigured_client_raises_plainly(self):
        client = AutoOntologyClient(base_url=None, api_key=None)
        import os
        if "MEMORYBOX_AUTO_ONTOLOGY_URL" not in os.environ:
            self.assertFalse(client.configured)
            with self.assertRaises(OntologyNotConfigured):
                client.check_readiness()

    def test_import_terms_maps_definitions_to_drafts(self):
        def fake_opener(path):
            self.assertIn("terms", path)
            return {"terms": [
                {"name": "revenue", "definition": "Money in from sales"},
                {"name": "churn", "table": "subscriptions"},
                {"name": "revenue", "definition": "Money in from sales"},
            ]}

        client = AutoOntologyClient(base_url="http://ao.example:3000",
                                    opener=fake_opener)
        report = self.mem.import_ontology_terms("rev", client=client)
        self.assertEqual(len(report["drafted"]), 2)
        facts = {(f["entity"], f["claim"]) for f in self.mem.facts()}
        self.assertIn(("revenue", "Term revenue: Money in from sales"),
                      facts)
        self.assertIn(("churn", "Term churn maps to table subscriptions"),
                      facts)
        for f in self.mem.facts():
            self.assertIn("auto-ontology draft", f["source"])


if __name__ == "__main__":
    unittest.main()
