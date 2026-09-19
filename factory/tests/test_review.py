"""M3.6: حسم طابور المراجعة — القبول بشهادة إنسان مسمّى، والرفض بالتقاعد لا بالحذف."""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import review
from fiqhlab_factory.claims import load
from tests.test_audit import pack_dir

QAWL = "qawl:faraid.m00.maliki"  # الدعوى الأولى في المثبّت مختلف عليها (disputed)


class ReviewTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.base = pack_dir(self.tmp / "claims", n=3)
        self.q = self.tmp / "review_queue.jsonl"
        self.log = self.tmp / "review_log.jsonl"
        self.q.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in [
            {"why": review.DISPUTE, "qawl": QAWL, "excerpt": "وقال مالك", "verifier": {"agree": False}},
            {"why": "مقتطف غير موجود في النص (INV-01)", "qawl": "qawl:faraid.m09.hanafi", "draft": {}},
        ]), encoding="utf-8")

    def claim(self):
        c = load(self.base)
        return next(e for e in c.of("Claim") if e["subject_ref"] == QAWL)

    def kw(self):
        return {"base": self.base, "path": self.q, "log": self.log}

    def test_accept_records_human_and_activates(self):
        review.resolve(QAWL, "accept", by="مالك المشروع", note="المقتطف صريح", **self.kw())
        k = self.claim()
        self.assertEqual("active", k["status"])
        self.assertTrue(k["verifier"]["agree"])
        self.assertIn("human:مالك المشروع", k["verifier"]["models"])
        self.assertIn("مراجعة بشرية", k["history"][-1])
        tables = [e for e in load(self.base).of("DecisionTable") if e["masala_id"] == "masala:faraid.m00"]
        self.assertEqual([QAWL], [r["qawl_id"] for e in tables for r in e["rows"]])
        self.assertEqual(1, len(review.queue(path=self.q)))  # خرج من الطابور
        self.assertEqual("accept", json.loads(self.log.read_text(encoding="utf-8").splitlines()[-1])["verdict"])

    def test_accept_is_idempotent_on_table(self):
        review.resolve(QAWL, "accept", by="م", **self.kw())
        rows = [json.loads(ln) for ln in (self.base / "faraid" / "part.jsonl").read_text(encoding="utf-8").splitlines()]
        twice = review._with_table(review._with_table(rows, QAWL), QAWL)
        self.assertEqual(1, len([r for e in twice if e.get("entity") == "DecisionTable"
                                 for r in e["rows"] if r["qawl_id"] == QAWL]))

    def test_reject_retires_without_deleting(self):
        review.resolve(QAWL, "reject", by="م", note="المقتطف لا يدل", **self.kw())
        k = self.claim()
        self.assertEqual("retired", k["status"])
        self.assertIn("reject", k["history"][-1])

    def test_guards(self):
        with self.assertRaises(SystemExit):   # بلا اسم مراجع
            review.resolve(QAWL, "accept", by=" ", **self.kw())
        with self.assertRaises(SystemExit):   # حكم غريب
            review.resolve(QAWL, "maybe", by="م", **self.kw())
        with self.assertRaises(SystemExit):   # علّة لا تُحسم بالمراجعة
            review.resolve("qawl:faraid.m09.hanafi", "accept", by="م", **self.kw())
        with self.assertRaises(SystemExit):   # ليس في الطابور
            review.resolve("qawl:faraid.m02.maliki", "accept", by="م", **self.kw())

    def test_listing_counts_by_reason(self):
        self.assertEqual({review.DISPUTE: 1, "مقتطف غير موجود في النص (INV-01)": 1},
                         review.listing(path=self.q))

    def test_corpus_stays_valid_after_resolve(self):
        review.resolve(QAWL, "accept", by="م", **self.kw())
        self.assertEqual([], load(self.base).errors)


if __name__ == "__main__":
    unittest.main()
