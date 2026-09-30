"""تقارير المرحلة تُقاس من الملفات، ولا تعيد أرقام STATE القديمة."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import phase_report


class PhaseReportTest(unittest.TestCase):
    def test_snapshot_counts_truth_and_ignores_void_audits(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "claims/faraid").mkdir(parents=True)
            (root / "qa/audits").mkdir(parents=True)
            rows = [
                {"entity": "Qawl", "id": "qawl:faraid.a", "trust": "R0"},
                {"entity": "Qawl", "id": "qawl:faraid.b", "trust": "R1"},
                {"entity": "Claim", "id": "claim:a", "status": "active"},
            ]
            (root / "claims/faraid/x.jsonl").write_text(
                "".join(json.dumps(x) + "\n" for x in rows), encoding="utf-8")
            audits = [{"pack": "faraid", "pass": True, "void": True},
                      {"pack": "faraid", "pass": False, "date": "2026-09-20"}]
            (root / "qa/audits/log.jsonl").write_text(
                "".join(json.dumps(x) + "\n" for x in audits), encoding="utf-8")
            queue = [{"qawl": "qawl:faraid.a", "why": phase_report.DISPUTE}]
            with mock.patch.object(phase_report, "ROOT", root), \
                 mock.patch.object(phase_report, "QUEUE", root / "queue.jsonl"), \
                 mock.patch.object(phase_report, "_rows", lambda p: queue), \
                 mock.patch.object(phase_report, "blockers", lambda p: {"ready": False, "reasons": ["مانع"]}):
                got = phase_report.snapshot()
            self.assertEqual({"R0": 1, "R1": 1}, got["qawl_trust"])
            self.assertEqual(1, got["queue_disputed"])
            self.assertFalse(got["latest_audit"]["pass"])
            self.assertEqual(["مانع"], got["blockers"])

    def test_snapshot_counts_verified_and_candidate_edges(self):
        """الحوافُّ المحكيّة (M3.12): المتحقَّقُ بأنواعه، والمرشَّحُ بأنواعه كلُّه ومربوطُه — والمحسوبُ لا يُعدّ."""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "claims/faraid").mkdir(parents=True)
            rows = [{"entity": "Edge", "from": "masala:faraid.a", "to": "qaida:faraid.q", "type": "applies_qaida",
                     "claims": ["claim:x"], "origin": "claim"},
                    {"entity": "Edge", "from": "masala:faraid.a", "to": "masala:faraid.b", "type": "similar_to",
                     "claims": [], "origin": "computed"}]
            (root / "claims/faraid/edges.jsonl").write_text("".join(json.dumps(x) + "\n" for x in rows),
                                                            encoding="utf-8")
            cands = [{"kind": "qaida", "scope": "masala", "masala_id": "masala:faraid.a"},
                     {"kind": "qaida", "scope": "unlinked", "masala_id": None},
                     {"kind": "exception", "scope": "masala", "masala_id": "masala:other.z"}]
            with mock.patch.object(phase_report, "ROOT", root), \
                 mock.patch.object(phase_report, "_rows",
                                   lambda p: cands if p.name == "edge_candidates.jsonl" else []), \
                 mock.patch.object(phase_report, "blockers", lambda p: {"ready": False, "reasons": []}):
                got = phase_report.snapshot()
            self.assertEqual({"applies_qaida": 1}, got["edges"])
            self.assertEqual({"all": 2, "linked": 1}, got["edge_candidates"]["qaida"])
            self.assertEqual({"all": 0, "linked": 0}, got["edge_candidates"]["exception"])  # بابٌ آخر لا يُعدّ


if __name__ == "__main__":
    unittest.main()
