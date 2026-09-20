"""تسجيل حكم المدقّق بأمرٍ لا بتحرير JSON، وملخّصٌ يقرؤه الإنسان (M3.7)."""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import audit

HEAD = {"_audit": "faraid", "seed": 1, "n": 2, "population": 40, "threshold": 0.98, "created": "2026-09-20"}
ITEMS = [
    {"claim": "claim:a", "question": "هل يرث الجدّ؟", "statement": "نسبة القول",
     "excerpt": "نصّ المقتطف الأول", "source": "src:x", "page": 12, "verdict": ""},
    {"claim": "claim:b", "question": "ما حكم كذا؟", "statement": "نسبة أخرى",
     "excerpt": "نصّ المقتطف الثاني", "source": "src:x", "page": 13, "verdict": ""},
]


class AuditVerdictTest(unittest.TestCase):
    def sheet(self, tmp):
        p = Path(tmp) / "faraid.s1.jsonl"
        p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in [HEAD] + ITEMS), encoding="utf-8")
        return p

    def test_verdict_is_recorded_with_a_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self.sheet(tmp)
            res = audit.verdict(p, "claim:a", "correct", by="فلان")
            self.assertEqual(1, res["left"])
            rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
            self.assertEqual("correct", rows[1]["verdict"])
            self.assertEqual("فلان", rows[1]["by"])

    def test_no_verdict_without_a_name_or_with_unknown_value(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self.sheet(tmp)
            with self.assertRaises(SystemExit):
                audit.verdict(p, "claim:a", "correct", by="")
            with self.assertRaises(SystemExit):
                audit.verdict(p, "claim:a", "maybe", by="فلان")
            with self.assertRaises(SystemExit):
                audit.verdict(p, "claim:zzz", "correct", by="فلان")

    def test_report_counts_recorded_verdicts(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self.sheet(tmp)
            audit.verdict(p, "claim:a", "correct", by="فلان")
            audit.verdict(p, "claim:b", "wrong", by="فلان", note="المقتطف لا يدلّ")
            res = audit.report(p, log=False)
            self.assertEqual(2, res["judged"])
            self.assertEqual(1, res["wrong"])
            self.assertFalse(res["pass"], "عيّنة دون الحدّ ودقّة 50٪ لا تجتاز")

    def test_digest_lists_every_item_with_its_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self.sheet(tmp)
            out = audit.digest(p)
            text = out.read_text(encoding="utf-8")
            self.assertIn("نصّ المقتطف الأول", text)
            self.assertIn("audit verdict", text)
            self.assertIn("claim:b", text)


if __name__ == "__main__":
    unittest.main()
