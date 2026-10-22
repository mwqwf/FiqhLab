"""MW.3 (P-015 A4): كلُّ ذهبيةٍ في المواريث بموضعها **متحقَّقٌ من المخزن** بـ`verify_locus` نفسه.

الذهبيةُ `qa/fixtures/faraid_golden/cases.jsonl` تحمل لكلّ مسألةٍ مربوطةٍ `locus` (الكتاب · المسار ·
الصفحة · مقتطفٌ حرفيٌّ وبصمته)، ومعه `attribution` حين يُنسب الجوابُ إلى مذهبٍ في موضعٍ آخر من الكتاب.
⛔ مقتطفٌ لا يوجد حرفياً في متن المؤلف في موضعه = موضعٌ مختلَق: يسقط الحارس (INV-01 · D-014 · D-021).
ومطابقةُ الحلّال لجواب الكتاب في `GoldenSetTest` (JVM) وفي `test_faraid_ref` (المرجع المستقل).
"""
import json
import unittest

from fiqhlab_factory import faraid_diff as fd
from fiqhlab_factory.trust import excerpt_hash, literal_excerpt, load_store, verify_locus

A4 = 150                                   # «≥150 مسألةً … بموضع كلٍّ منها» (P-015 §ب A4)
KEYS = {"source_id", "path", "page", "excerpt", "excerpt_hash"}


def rows():
    return [json.loads(ln) for ln in fd.GOLDEN.read_text(encoding="utf-8").splitlines() if ln.strip()]


class GoldenLociTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = rows()
        cls.store = {}

    def segs(self, source_id):
        if source_id not in self.store:
            self.store[source_id] = load_store(source_id)
            self.assertTrue(self.store[source_id], f"المخزن فارغ: {source_id}")
        return self.store[source_id]

    def loci(self):
        for r in self.rows:
            for key in ("locus", "attribution"):
                if r.get(key):
                    yield r, key, r[key]

    def test_threshold_A4(self):
        located = [r for r in self.rows if r.get("locus")]
        self.assertGreaterEqual(len(located), A4, f"المربوط بموضعه {len(located)} < {A4}")

    def test_every_excerpt_is_in_the_store(self):
        bad = []
        for r, key, loc in self.loci():
            self.assertEqual(KEYS, set(loc), (r["id"], key))
            err = verify_locus(loc, self.segs(loc["source_id"]))
            if err:
                bad.append(f"{r['id']} {key}: {err}")
        self.assertEqual([], bad)

    def test_excerpt_is_literal_text_of_the_edition(self):
        # D-021: المقتطف جزءٌ حرفيٌّ من نصّ الطبعة لا صيغتُه المطبَّعة
        for r, key, loc in self.loci():
            self.assertEqual(loc["excerpt"], literal_excerpt(loc, self.segs(loc["source_id"])), (r["id"], key))
            self.assertEqual(excerpt_hash(loc["excerpt"]), loc["excerpt_hash"], (r["id"], key))
            self.assertGreaterEqual(len(loc["excerpt"]), 20, (r["id"], key))

    def test_book_names_the_locus_source(self):
        for r in self.rows:
            if r.get("locus"):
                self.assertEqual(r["book"], r["locus"]["source_id"], r["id"])
            else:
                # لا كتابَ بلا موضع، ولا نسبةَ مذهبٍ بلا موضعِ المسألة نفسها
                self.assertIsNone(r.get("book"), r["id"])
                self.assertNotIn("attribution", r, r["id"])

    def test_attribution_only_for_a_named_madhhab(self):
        for r in self.rows:
            if "attribution" in r:
                self.assertIsNotNone(r["madhhab"], r["id"])

    def test_ratio_and_stated_values(self):
        for r in self.rows:
            self.assertIn(r.get("compare", "exact"), ("exact", "ratio"), r["id"])
            self.assertIn(r.get("stated", "shares"), ("shares", "corrected", "mawquf"), r["id"])


if __name__ == "__main__":
    unittest.main()
