"""مصالحة الطابور والمدوّنة: لا دعوى مختلفاً فيها بلا بند، ولا بندَ لقولٍ غائب (2026-09-29)."""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import review


class ReconcileTest(unittest.TestCase):
    def test_adds_missing_and_drops_stale_idempotently(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "claims").mkdir()
            (d / "claims" / "x.jsonl").write_text(
                json.dumps({"entity": "Qawl", "id": "qawl:faraid.a"}) + "\n" +
                json.dumps({"entity": "Claim", "id": "claim:1", "subject_ref": "qawl:faraid.a",
                            "status": "disputed", "verifier": {"agree": False}}) + "\n", encoding="utf-8")
            q = d / "q.jsonl"
            q.write_text(json.dumps({"why": review.DISPUTE, "qawl": "qawl:faraid.gone"}) + "\n", encoding="utf-8")
            log = d / "log.jsonl"
            self.assertEqual(review.reconcile("faraid", d / "claims", q, log), {"added": 1, "stale": 1})
            self.assertEqual([r["qawl"] for r in review._rows(q)], ["qawl:faraid.a"])
            self.assertEqual(json.loads(log.read_text(encoding="utf-8"))["verdict"], "stale")
            self.assertEqual(review.reconcile("faraid", d / "claims", q, log), {"added": 0, "stale": 0})


if __name__ == "__main__":
    unittest.main()
