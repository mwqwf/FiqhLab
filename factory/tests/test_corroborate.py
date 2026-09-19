"""تعاضد المصدرين (M3.4): المطابقة تُلحق الدعوى بالقول الموجود، والترشيح الحتميّ يسبق النموذج.

النموذج مستبدَلٌ بعميلٍ زائف: لا شبكة في الاختبار، ونتحقّق مما أُرسل إليه فعلاً.
"""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import corroborate


def masala(pack, key, question, qawl_id, madhhab, hukm, loc_id, claim_id, src):
    mid = f"masala:{pack}.{key}"
    return [
        {"entity": "Masala", "id": mid, "bab_id": f"bab:{pack}", "name_key": f"text:{pack}.{key}.t",
         "question_key": f"text:{pack}.{key}.q", "variables": [], "status": "active"},
        {"entity": "Text", "id": f"text:{pack}.{key}.q.ar", "key": f"text:{pack}.{key}.q", "owner_ref": mid,
         "kind": "question", "lang": "ar", "level": "student", "body": question, "provenance": "extracted",
         "source_lang": "ar"},
        {"entity": "Qawl", "id": qawl_id, "masala_id": mid, "madhhab": madhhab,
         "ruling": {"hukm": hukm, "conditions": {"const": True}}, "trust": "R1", "claims": [claim_id]},
        {"entity": "Locus", "id": loc_id, "source_id": src, "path": ["كتاب"], "page": 3,
         "excerpt": "نصّ المقتطف", "excerpt_hash": "x"},
        {"entity": "Claim", "id": claim_id, "kind": "attribution", "subject_ref": qawl_id,
         "statement": "نسبة", "locus_ids": [loc_id], "status": "active", "trust": "R1",
         "verifier": {"models": ["m"], "agree": True}},
    ]


class CorroborateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "claims" / "p").mkdir(parents=True)
        a = masala("p", "m1", "هل يرث الجدّ مع الإخوة؟", "qawl:p.m1.maliki", "maliki", "THABIT",
                   "loc:a1", "claim:a1", "src:a")
        a += masala("p", "m2", "ما حكم بيع الغرر؟", "qawl:p.m2.maliki", "maliki", "HARAM",
                    "loc:a2", "claim:a2", "src:a")
        b = masala("p", "n1", "هل يرث الجدّ مع الإخوة؟", "qawl:p.n1.maliki", "maliki", "THABIT",
                   "loc:b1", "claim:b1", "src:b")
        (root / "claims" / "p" / "bidaya.p1.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in a), encoding="utf-8")
        (root / "claims" / "p" / "mughni.p1.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in b), encoding="utf-8")
        self.root = root
        self.prompts = []
        outer = self

        class FakeClient:
            def __init__(self, *_a, **_k):
                pass

            def ask(self, prompt, tag=""):
                outer.prompts.append(prompt)
                return {"match": 0}, "fake"

        self._real_client, corroborate.Client = corroborate.Client, FakeClient
        self._real_root, corroborate.ROOT = corroborate.ROOT, root

    def tearDown(self):
        corroborate.Client, corroborate.ROOT = self._real_client, self._real_root
        self.tmp.cleanup()

    def test_matched_masala_joins_claims_to_existing_qawl(self):
        stats = corroborate.run("p", "bidaya", "mughni")
        self.assertEqual(1, stats["matched"])
        self.assertEqual(1, stats["claims_joined"], "الدعوى لم تُلحق بالقول الموجود")
        rows = [json.loads(l) for l in (self.root / "claims" / "p" / "bidaya.p1.jsonl")
                .read_text(encoding="utf-8").splitlines() if l.strip()]
        q = next(r for r in rows if r.get("id") == "qawl:p.m1.maliki")
        self.assertEqual(["claim:a1", "claim:b1"], sorted(q["claims"]), "القول لم يتعاضد بمصدرين")
        rest = [json.loads(l) for l in (self.root / "claims" / "p" / "mughni.p1.jsonl")
                .read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertFalse([r for r in rest if r.get("id") == "masala:p.n1"], "المسألة المدموجة بقيت مكرّرة")

    def test_prompt_is_shortlisted_not_the_whole_book(self):
        corroborate.SHORTLIST = 1
        try:
            corroborate.run("p", "bidaya", "mughni")
        finally:
            corroborate.SHORTLIST = 10
        self.assertTrue(self.prompts, "لم يُسأل النموذج")
        listing_lines = [l for l in self.prompts[0].splitlines() if l.strip().startswith(("0.", "1."))]
        self.assertEqual(1, len(listing_lines), "أُرسلت كل المسائل بدل المرشَّحة")
        self.assertIn("الجدّ", self.prompts[0], "الترشيح الحتميّ لم يختر الأقرب")


if __name__ == "__main__":
    unittest.main()
