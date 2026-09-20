"""تعاضد المصدرين (M3.4): المطابقة تُلحق الدعوى بالقول الموجود، والترشيح الحتميّ يسبق النموذج،
والمدوّنة إن فسدت رُدّت الملفات كما كانت (D-037).

النموذج مستبدَلٌ بعميلٍ زائف: لا شبكة في الاختبار، ونتحقّق مما أُرسل إليه فعلاً.
"""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import corroborate

HASH = "sha256:" + "0" * 64


def masala(pack, key, question, qawl_id, madhhab, hukm, loc_id, claim_id, src):
    mid = f"masala:{pack}.{key}"
    return [
        {"entity": "Masala", "id": mid, "bab_id": f"bab:{pack}", "title_key": f"text:{pack}.{key}.t",
         "question_key": f"text:{pack}.{key}.q", "variables": [], "status": "active"},
        {"entity": "Text", "id": f"text:{pack}.{key}.t.ar", "key": f"text:{pack}.{key}.t", "owner_ref": mid,
         "kind": "title", "lang": "ar", "level": "student", "body": question[:20], "provenance": "machine",
         "source_lang": "ar"},
        {"entity": "Text", "id": f"text:{pack}.{key}.q.ar", "key": f"text:{pack}.{key}.q", "owner_ref": mid,
         "kind": "question", "lang": "ar", "level": "student", "body": question, "provenance": "machine",
         "source_lang": "ar"},
        {"entity": "Qawl", "id": qawl_id, "masala_id": mid, "madhhab": madhhab, "rank_in_madhhab": "unknown",
         "ruling": {"hukm": hukm, "conditions": {"const": True}}, "trust": "R1", "claims": [claim_id]},
        {"entity": "Locus", "id": loc_id, "source_id": src, "path": ["كتاب"], "page": 3,
         "excerpt": "نصّ المقتطف", "excerpt_hash": HASH},
        {"entity": "Claim", "id": claim_id, "kind": "attribution", "subject_ref": qawl_id,
         "statement": "نسبة", "locus_ids": [loc_id], "status": "active", "trust": "R1",
         "verifier": {"models": ["m"], "agree": True}},
    ]


COMMON = [
    {"entity": "Bab", "id": "bab:p", "name_key": "text:bab.p"},
    {"entity": "Text", "id": "text:bab.p.ar", "key": "text:bab.p", "owner_ref": "bab:p", "kind": "name",
     "lang": "ar", "level": "student", "body": "باب", "provenance": "human", "source_lang": "ar"},
    {"entity": "Source", "id": "src:a", "title": "الكتاب الأول", "author": "مؤلف", "role": ["comparative"],
     "edition": "طبعة اختبار", "text_origin": "author", "license": "public-domain", "shippable_text": True},
    {"entity": "Source", "id": "src:b", "title": "الكتاب الثاني", "author": "مؤلف", "role": ["comparative"],
     "edition": "طبعة اختبار", "text_origin": "author", "license": "public-domain", "shippable_text": True},
]


def write(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


class CorroborateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        write(root / "claims" / "common" / "c.jsonl", COMMON)
        a = masala("p", "m1", "هل يرث الجدّ مع الإخوة؟", "qawl:p.m1.maliki", "maliki", "THABIT",
                   "loc:a1", "claim:a1", "src:a")
        a += masala("p", "m2", "ما حكم بيع الغرر؟", "qawl:p.m2.maliki", "maliki", "HARAM",
                    "loc:a2", "claim:a2", "src:a")
        b = masala("p", "n1", "هل يرث الجدّ مع الإخوة؟", "qawl:p.n1.maliki", "maliki", "THABIT",
                   "loc:b1", "claim:b1", "src:b")
        write(root / "claims" / "p" / "bidaya.p1.jsonl", a)
        write(root / "claims" / "p" / "mughni.p1.jsonl", b)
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

    def rows(self, name):
        return [json.loads(l) for l in (self.root / "claims" / "p" / name)
                .read_text(encoding="utf-8").splitlines() if l.strip()]

    def test_matched_masala_joins_claims_to_existing_qawl(self):
        stats = corroborate.run("p", "bidaya", "mughni")
        self.assertEqual(1, stats["matched"])
        self.assertEqual(1, stats["claims_joined"], "الدعوى لم تُلحق بالقول الموجود")
        q = next(r for r in self.rows("bidaya.p1.jsonl") if r.get("id") == "qawl:p.m1.maliki")
        self.assertEqual(["claim:a1", "claim:b1"], sorted(q["claims"]), "القول لم يتعاضد بمصدرين")
        self.assertFalse([r for r in self.rows("mughni.p1.jsonl") if r.get("id") == "masala:p.n1"],
                         "المسألة المدموجة بقيت مكرّرة")

    def test_prompt_is_shortlisted_not_the_whole_book(self):
        corroborate.SHORTLIST = 1
        try:
            corroborate.run("p", "bidaya", "mughni")
        finally:
            corroborate.SHORTLIST = 10
        self.assertTrue(self.prompts, "لم يُسأل النموذج")
        listing = [l for l in self.prompts[0].splitlines() if l.strip().startswith(("0.", "1."))]
        self.assertEqual(1, len(listing), "أُرسلت كل المسائل بدل المرشَّحة")
        self.assertIn("الجدّ", self.prompts[0], "الترشيح الحتميّ لم يختر الأقرب")

    def test_corrupt_result_rolls_the_files_back(self):
        """لو أفسدت المطابقةُ المدوّنة رُدّت الملفات كما كانت ولم تُحسب رتبة."""
        before = (self.root / "claims" / "p" / "bidaya.p1.jsonl").read_text(encoding="utf-8")
        real = corroborate.load

        def broken(path):
            c = real(path)
            c.errors.append("خطأ مصطنع للاختبار")
            return c

        corroborate.load = broken
        try:
            with self.assertRaises(SystemExit):
                corroborate.run("p", "bidaya", "mughni")
        finally:
            corroborate.load = real
        self.assertEqual(before, (self.root / "claims" / "p" / "bidaya.p1.jsonl").read_text(encoding="utf-8"),
                         "الملف لم يُردّ كما كان")


if __name__ == "__main__":
    unittest.main()
