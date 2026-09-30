"""القولُ المردود لا يقفل الحزمة، والقبولُ بالتحكيم يكتب جدولَ القرار (2026-09-29)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import adjudicate as adj
from fiqhlab_factory.claims import Corpus
from fiqhlab_factory.pack import drop_refuted, table_guard

Q = {"id": "qawl:faraid.m.x", "masala_id": "masala:faraid.m", "madhhab": "other", "rank_in_madhhab": "unknown",
     "ruling": {"hukm": "JAIZ", "conditions": {"var": "var:faraid.v", "op": "eq", "value": True}},
     "trust": "R0", "claims": ["claim:1"]}


class DropRefutedTest(unittest.TestCase):
    def corpus(self, status):
        c = Corpus()
        c.entities = {Q["id"]: dict(Q), "claim:1": {"id": "claim:1", "subject_ref": Q["id"], "status": status},
                      "dt": {"masala_id": "masala:faraid.m", "rows": [{"qawl_id": Q["id"]}]}}
        c.types = {Q["id"]: "Qawl", "claim:1": "Claim", "dt": "DecisionTable"}
        return c

    def test_refuted_qawl_and_its_row_are_not_shipped(self):
        c = self.corpus("retired")
        self.assertEqual(drop_refuted(c), 1)
        self.assertEqual(c.entities, {})

    def test_disputed_qawl_still_blocks(self):
        c = self.corpus("disputed")
        self.assertEqual(drop_refuted(c), 0)
        self.assertIn(Q["id"], c.entities)


class ApplyWritesTableTest(unittest.TestCase):
    def test_accept_adds_decision_table_row(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            f = d / "x.jsonl"
            claim = {"entity": "Claim", "id": "claim:1", "subject_ref": Q["id"], "status": "disputed"}
            f.write_text(json.dumps(dict(Q, entity="Qawl")) + "\n" + json.dumps(claim) + "\n", encoding="utf-8")
            with mock.patch.object(adj, "_claim_files", lambda p: [f]), \
                 mock.patch.object(adj, "LOG", d / "log.jsonl"), \
                 mock.patch.object(adj, "QUEUE", d / "q.jsonl"), \
                 mock.patch.object(adj, "_rows", lambda q: []):
                adj._apply("faraid", [(Q["id"], "accept", "سبب", adj.SHEET_ARBITER)])
            rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines()]
            tables = [r for r in rows if r.get("entity") == "DecisionTable"]
            self.assertEqual(len(tables), 1)
            self.assertEqual(tables[0]["rows"][0]["qawl_id"], Q["id"])
            self.assertEqual(next(r for r in rows if r.get("entity") == "Qawl")["trust"], "R1")


    def run_apply(self, qawl, claim):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            f = d / "x.jsonl"
            f.write_text(json.dumps(dict(qawl, entity="Qawl")) + "\n" + json.dumps(claim) + "\n", encoding="utf-8")
            with mock.patch.object(adj, "_claim_files", lambda p: [f]), \
                 mock.patch.object(adj, "LOG", d / "log.jsonl"), \
                 mock.patch.object(adj, "QUEUE", d / "q.jsonl"), \
                 mock.patch.object(adj, "_rows", lambda q: []):
                adj._apply("faraid", [(Q["id"], "accept", "سبب", adj.SHEET_ARBITER)])
            return [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines()]

    def test_stale_accept_never_downgrades_or_revives(self):
        for status, trust in (("active", "R3"), ("retired", "R0")):
            rows = self.run_apply(dict(Q, trust=trust),
                                  {"entity": "Claim", "id": "claim:1", "subject_ref": Q["id"], "status": status})
            self.assertEqual(next(r for r in rows if r.get("entity") == "Qawl")["trust"], trust)
            self.assertFalse([r for r in rows if r.get("entity") == "DecisionTable"])

    def test_refuted_locus_is_not_shipped(self):
        c = Corpus()
        c.entities = {Q["id"]: dict(Q), "claim:1": {"id": "claim:1", "subject_ref": Q["id"], "status": "retired",
                                                   "locus_ids": ["loc:1"]}, "loc:1": {"id": "loc:1"}}
        c.types = {Q["id"]: "Qawl", "claim:1": "Claim", "loc:1": "Locus"}
        drop_refuted(c)
        self.assertNotIn("loc:1", c.entities)


    def test_table_guard_flags_shipped_qawl_without_row(self):
        c = Corpus()
        c.entities, c.types = {Q["id"]: dict(Q, trust="R1")}, {Q["id"]: "Qawl"}
        self.assertEqual(len(table_guard(c)), 1)
        c.entities["dt"], c.types["dt"] = {"rows": [{"qawl_id": Q["id"]}]}, "DecisionTable"
        self.assertEqual(table_guard(c), [])


if __name__ == "__main__":
    unittest.main()
