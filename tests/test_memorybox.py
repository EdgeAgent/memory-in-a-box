"""Memory in a Box -- test suite (stdlib unittest, no dependencies)."""

import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from memorybox import MemoryBox
from memorybox.engine import effective_salience


class BoxTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.mem = MemoryBox.open(Path(self.tmp) / "box")

    def tearDown(self):
        self.mem.close()


class TestSemantic(BoxTestCase):
    def test_fact_requires_source(self):
        with self.assertRaises(ValueError):
            self.mem.remember("Pricing", "Flat rate", source="")
        with self.assertRaises(ValueError):
            self.mem.remember("Pricing", "Flat rate", source="   ")

    def test_remember_and_recall_fact(self):
        self.mem.remember("Pricing", "Deposit is 30 percent",
                          source="owner decision")
        facts = self.mem.facts()
        self.assertEqual(len(facts), 1)
        self.assertEqual(facts[0]["source"], "owner decision")

    def test_correction_supersedes(self):
        old = self.mem.remember("Pricing", "Deposit is 20 percent",
                                source="owner decision", date="2026-11-01")
        new = self.mem.correct("Pricing", "Deposit is 30 percent",
                               source="owner decision", date="2026-11-20")
        active = self.mem.facts()
        self.assertEqual(len(active), 1)
        self.assertEqual(active[0]["id"], new)
        self.assertIn("30 percent", active[0]["claim"])
        superseded = self.mem.facts(status="superseded")
        self.assertEqual(len(superseded), 1)
        self.assertEqual(superseded[0]["id"], old)
        self.assertEqual(superseded[0]["superseded_by"], new)

    def test_pack_returns_correction_not_old_claim(self):
        self.mem.remember("Pricing", "Deposit is 20 percent",
                          source="owner", date="2026-11-01")
        self.mem.correct("Pricing", "Deposit is 30 percent",
                         source="owner", date="2026-11-20")
        result = self.mem.pack("What deposit do we charge on pricing?",
                               budget=500)
        self.assertIn("30 percent", result.context)
        self.assertNotIn("20 percent", result.context)


class TestEpisodic(BoxTestCase):
    def test_log_requires_source_and_valid_kind(self):
        with self.assertRaises(ValueError):
            self.mem.log("decided", "Something", source="")
        with self.assertRaises(ValueError):
            self.mem.log("bogus-kind", "Something", source="owner")

    def test_log_appends(self):
        self.mem.log("failed", "Email bounced", source="mail system")
        eps = self.mem.episodes()
        self.assertEqual(len(eps), 1)
        self.assertEqual(eps[0]["kind"], "failed")


class TestSkills(BoxTestCase):
    def _skill_file(self, name, body):
        p = Path(self.tmp) / f"{name}.md"
        p.write_text(body, encoding="utf-8")
        return str(p)

    def test_skills_load_by_match_only(self):
        self.mem.register_skill(
            "quote-follow-up",
            self._skill_file("qf", "# follow up rules\nrestated price never changes"),
            ["quote", "follow-up"])
        self.mem.register_skill(
            "storm-response",
            self._skill_file("sr", "# storm rules\ntarp first photograph everything"),
            ["storm", "adjuster"])
        matched = self.mem.matching_skills("write the quote follow-up email")
        self.assertEqual([m["name"] for m in matched], ["quote-follow-up"])
        result = self.mem.pack("write the quote follow-up email", budget=900)
        self.assertIn("restated price", result.context)
        self.assertNotIn("tarp first", result.context)


class TestPacker(BoxTestCase):
    def test_pack_respects_budget(self):
        for i in range(30):
            self.mem.remember(f"Entity {i}", f"Claim number {i} about roofing pricing deposits",
                              source="test", salience=0.5)
        result = self.mem.pack("roofing pricing deposits", budget=200)
        self.assertLessEqual(result.report["packed_tokens"], 200)

    def test_pack_saves_vs_naive(self):
        for i in range(30):
            self.mem.remember(f"Entity {i}", f"Unrelated claim {i} about topic {i}",
                              source="test", salience=0.5)
        self.mem.remember("Pricing", "Deposit is 30 percent on roofing jobs",
                          source="owner", salience=0.9)
        result = self.mem.pack("roofing deposit pricing", budget=300)
        self.assertLess(result.report["packed_tokens"],
                        result.report["naive_tokens"])
        self.assertGreater(result.report["savings_pct"], 0)
        self.assertIn("30 percent", result.context)

    def test_pack_marks_facts_used(self):
        fid = self.mem.remember("Pricing", "Deposit is 30 percent",
                                source="owner", salience=0.9)
        self.mem.pack("deposit pricing", budget=300)
        fact = self.mem.box.store.get(fid)
        self.assertEqual(fact["uses"], 1)
        self.assertIsNotNone(fact["last_used"])

    def test_pack_rejects_bad_budget(self):
        with self.assertRaises(ValueError):
            self.mem.pack("anything", budget=0)


class TestForgetting(BoxTestCase):
    def test_decay_formula(self):
        today = date(2026, 12, 1)
        fresh = {"salience": 0.8, "date": "2026-12-01", "last_used": None, "uses": 0}
        old = {"salience": 0.8, "date": "2026-09-02", "last_used": None, "uses": 0}
        self.assertAlmostEqual(effective_salience(fresh, today), 0.8)
        self.assertLess(effective_salience(old, today),
                        effective_salience(fresh, today))

    def test_consolidate_archives_stale_keeps_fresh(self):
        today = date.today()
        old_date = (today - timedelta(days=200)).isoformat()
        self.mem.remember("Old", "A stale low-value fact", source="test",
                          date=old_date, salience=0.2)
        keep = self.mem.remember("Pricing", "Deposit is 30 percent",
                                 source="owner", salience=0.9)
        report = self.mem.consolidate()
        self.assertEqual(report["archived_count"], 1)
        active_ids = [f["id"] for f in self.mem.facts()]
        self.assertEqual(active_ids, [keep])
        archived = self.mem.facts(status="archived")
        self.assertEqual(len(archived), 1)
        self.assertIn("decayed", archived[0]["archive_reason"])
        # archived, never deleted: the record is still in the store
        self.assertEqual(len(self.mem.box.store.all_facts()), 2)
        self.assertEqual(len(self.mem.box.archived_records()), 1)

    def test_consolidate_merges_duplicates(self):
        self.mem.remember("Pricing", "Deposit is 30 percent", source="a",
                          date="2026-11-01", salience=0.9)
        newer = self.mem.remember("Pricing", "Deposit is 30 percent",
                                  source="b", date="2026-11-20", salience=0.9)
        report = self.mem.consolidate()
        self.assertEqual(report["archived_count"], 1)
        active = self.mem.facts()
        self.assertEqual([f["id"] for f in active], [newer])

    def test_consolidate_dry_run_changes_nothing(self):
        today = date.today()
        old_date = (today - timedelta(days=200)).isoformat()
        self.mem.remember("Old", "A stale low-value fact", source="test",
                          date=old_date, salience=0.2)
        report = self.mem.consolidate(dry_run=True)
        self.assertEqual(report["archived_count"], 1)
        self.assertEqual(len(self.mem.facts()), 1)
        self.assertEqual(len(self.mem.box.archived_records()), 0)


class TestDemo(unittest.TestCase):
    def test_demo_pack_saves_and_stays_on_budget(self):
        from memorybox.demo import run_demo, DEMO_BUDGET
        with tempfile.TemporaryDirectory() as tmp:
            result = run_demo(Path(tmp) / "demo-box")
        r = result.report
        self.assertLessEqual(r["packed_tokens"], DEMO_BUDGET)
        self.assertLess(r["packed_tokens"], r["naive_tokens"])
        self.assertGreater(r["savings_pct"], 50)
        # the relevant skill and facts made the pack; an irrelevant one didn't
        self.assertIn("quote follow-up", result.context.lower())
        self.assertIn("Maple St", result.context)
        self.assertNotIn("storm damage response", result.context.lower())


if __name__ == "__main__":
    unittest.main()
