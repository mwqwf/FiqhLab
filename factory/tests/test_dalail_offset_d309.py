"""D-309: كتابا مذهبٍ ومقارنةٍ جديدان (الحاوي الكبير والاستذكار) بإزاحةٍ ثابتة لم يُقَس منهما جزءٌ بالصورة بعد.

يُحرس هنا: أنّ صفّ الإزاحة بلا جزءٍ مقيسٍ بالصورة يُقبل بشرطين صريحين معاً — `paging: "offset"` وإعلانُ `image_pending` —
ويُرفض بفقد أحدهما كما كان (D-302)، وأنّ الفجوة تُسمّى «بإزاحةٍ ثابتة»، وأنّ قياسَ ترقيم كلّ صفٍّ في السجلّ
عشرُ صفحاتٍ فأكثر كلُّها `page_id − offset == page`.
"""
import json
import unittest

from fiqhlab_factory import dalail_store as ds
from fiqhlab_factory.claims import ROOT

ROW = {
    "key": "t-offset", "decision": "D-309", "source_id": "src:al-hawi-al-kabir", "book_id": 6157, "vol": 8, "part": "8",
    "kitab": "كتاب الفرائض", "pages": [84, 88], "paging": "offset", "page_id_offset": 3369,
    "edition": {"card": "ط العلمية [ترقيم الكتاب موافق للمطبوع]", "registry": "SRC-021", "numbered_as_print": True},
    "numbering": {"measured": "x.jsonl", "basis": "dalail", "vol": 8, "n": 14, "matched": 14, "pages": 14,
                  "image_vols": [], "image_pending": "صورةُ العنوان والأوراق"},
    "hashiya": {"separator": "ــ", "label": "حاشية المحقق", "origin": "modern_addition"},
}
D309 = ("hawi-dhawi-arham-j8", "hawi-qatil-gharqa-j8", "hawi-khuntha-haml-j8", "hawi-radd-j8",
        "istidhkar-jadda-j5", "istidhkar-la-mirath-j5", "istidhkar-gharqa-mulaana-j5")


class OffsetPendingTest(unittest.TestCase):
    def test_conditions(self):
        self.assertEqual([], ds.conditions(ROW))
        # بلا إعلان نوع الترقيم: صفٌّ عاديّ بلا جزءٍ مقيسٍ بالصورة ⇐ مرفوضٌ كما كان (D-302)
        self.assertTrue(ds.conditions({k: v for k, v in ROW.items() if k != "paging"}))
        # بلا إعلان تعليق الصورة ⇐ مرفوض
        self.assertTrue(ds.conditions({**ROW, "numbering": {**ROW["numbering"], "image_pending": ""}}))

    def test_gap_named(self):
        gap = ds.numbering_gap(ROW)
        self.assertIn("بإزاحةٍ ثابتة", gap)

    def test_registry_rows_measured(self):
        for key in D309:
            b = ds.entry(key)
            self.assertEqual("D-309", b["decision"])
            self.assertEqual("offset", b["paging"])
            self.assertEqual([], ds.conditions(b), key)
            num = b["numbering"]
            self.assertGreaterEqual(num["n"], 10)
            rows = [json.loads(x) for x in (ROOT / num["measured"]).read_text(encoding="utf-8").splitlines() if x.strip()]
            self.assertGreaterEqual(len(rows), 10, key)
            self.assertTrue(all(r["page_id"] - b["page_id_offset"] == r["page"] for r in rows), key)
            self.assertTrue(all(r["part"] == b["part"] for r in rows), key)
            lo, hi = b["pages"]
            self.assertTrue(any(lo <= r["page"] <= hi for r in rows), key)   # المدى نفسُه ممّا قيس


if __name__ == "__main__":
    unittest.main()
