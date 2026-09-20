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


if __name__ == "__main__":
    unittest.main()
