"""D-304: كتابُ آثارٍ مسندة (السنن الكبرى للبيهقي) شاهداً لأقوال الصحابة والتابعين في الفرائض.

يُحرس هنا: نمطُ الفواصل ⦗N⦘ (الصفحةُ المطبوعة من معرّفاتٍ كثيرة)، ورفضُ صفٍّ بلا نافذةٍ أو بلا إعلانِ تأكيد الصورة،
وأنّ الصفّ لا يملك إلا صفحاتِ مداه، وأنّ المصدر دليلٌ بلا مذهب: يرفع القولَ إلى R2 بمؤلّفٍ ثانٍ ولا يجعله R3 أبداً.
"""
import json
import unittest

from fiqhlab_factory import dalail_store as ds
from fiqhlab_factory.claims import ROOT

ROW = {
    "key": "t-athar", "decision": "D-304", "source_id": "src:al-sunan-al-kubra", "book_id": 7861, "vol": 6, "part": "6",
    "kitab": "كتاب الفرائض", "pages": [10, 11], "paging": "markers", "page_ids": [100, 104],
    "edition": {"card": "ط العلمية [ترقيم الكتاب موافق للمطبوع]", "registry": "SRC-020", "numbered_as_print": True},
    "numbering": {"measured": "x.jsonl", "basis": "dalail", "n": 12, "matched": 12, "image_vols": [],
                  "image_pending": "صورةُ العنوان والأوراق"},
    "hashiya": {"separator": "ــ", "label": "حاشية المحقق", "origin": "modern_addition"},
}


def texts(spec: list[tuple[int, int, str]], part: str = "6") -> dict[int, dict]:
    return {pid: {"part": part, "page": page, "text": text} for pid, page, text in spec}


# ص9 ناقصةُ الأوّل، وص10 وص11 تامّتان، وص12 ناقصةُ الآخر
GOOD_TEXTS = [(100, 9, "آخرُ التاسعة ⦗١٠⦘ أوّلُ العاشرة"), (101, 10, "عَنْ عَلِيٍّ: لِلْجَدِّ السُّدُسُ"),
              (102, 10, "تتمّةُ العاشرة ⦗١١⦘ الحادية عشرة"), (103, 11, "وَقَالَ زَيْدٌ: لِلْأُمِّ الثُّلُثُ"),
              (104, 11, "⦗١٢⦘ أوّلُ الثانية عشرة")]


class MarkersTest(unittest.TestCase):
    def test_pages_assembled_from_ids(self):
        full, errs = ds.marker_pages(ROW, texts(GOOD_TEXTS))
        self.assertEqual([], errs)
        self.assertEqual([10, 11], sorted(full))                  # التاسعة والثانية عشرة ناقصتان فتُطرحان
        self.assertEqual([100, 101, 102], full[10]["ids"])
        self.assertIn("لِلْجَدِّ السُّدُسُ", full[10]["text"])
        self.assertNotIn("⦗", full[10]["text"] + full[11]["text"])
        segs = ds.segments(ROW, texts(GOOD_TEXTS))
        self.assertEqual([(10, "7861:100"), (11, "7861:102")], [(s["page"], s["dalail"]) for s in segs])
        self.assertEqual(102, ds.evidence_page_id(ROW, 11, segs))
        self.assertIsNone(ds.evidence_page_id(ROW, 12, segs))

    def test_broken_numbering_refused(self):
        bad = [(100, 9, "⦗١٠⦘ أ"), (101, 10, "ب ⦗١٢⦘ ج"), (102, 12, "د"), (103, 12, "هـ"), (104, 12, "و")]
        self.assertTrue(ds.marker_pages(ROW, texts(bad))[1])     # فاصلٌ قافز
        wrong = [*GOOD_TEXTS[:3], (103, 12, "و"), GOOD_TEXTS[4]]
        self.assertTrue(ds.marker_pages(ROW, texts(wrong))[1])   # رقمٌ مطبوعٌ غيرُ الجارية
        with self.assertRaises(SystemExit):                       # معرّفٌ غائب
            ds.segments(ROW, texts(GOOD_TEXTS[:2] + GOOD_TEXTS[3:]))
        with self.assertRaises(SystemExit):                       # جزءٌ آخر
            ds.segments(ROW, texts(GOOD_TEXTS, part="7"))

    def test_conditions(self):
        self.assertEqual([], ds.conditions(ROW))
        self.assertTrue(ds.conditions({**ROW, "page_ids": None}))
        self.assertTrue(ds.conditions({**ROW, "numbering": {**ROW["numbering"], "image_pending": ""}}))
        # والصفُّ العاديّ بلا جزءٍ مقيسٍ بالصورة مرفوضٌ كما كان (D-302)
        plain = {k: v for k, v in ROW.items() if k not in ("paging", "page_ids")}
        self.assertTrue(ds.conditions(plain))
        self.assertIn("لا بالصورة", ds.numbering_gap(ROW))

    def test_row_owns_only_its_window(self):
        self.assertTrue(ds.own(ROW, {"path": ["كتاب الفرائض"], "vol": 6, "page": 11}))
        self.assertFalse(ds.own(ROW, {"path": ["كتاب الفرائض"], "vol": 6, "page": 400}))
        self.assertFalse(ds.own(ROW, {"path": ["كتاب الولاء"], "vol": 6, "page": 10}))


class RegistryTest(unittest.TestCase):
    def test_on_disk_rows_and_source(self):
        rows = [b for b in ds.books() if b["decision"] == "D-304"]
        self.assertEqual({"bayhaqi-jadd-j6", "bayhaqi-mulaana-j6", "bayhaqi-wala-j10"}, {b["key"] for b in rows})
        for b in rows:
            self.assertEqual([], ds.conditions(b), b["key"])
            self.assertEqual("markers", b["paging"])
            self.assertTrue(ds.numbering_gap(b))                  # تأكيدُ الصورة معلَّقٌ معلَن
        src = [json.loads(x) for x in (ROOT / "claims/common/sources.jsonl").read_text(encoding="utf-8").splitlines()
               if '"src:al-sunan-al-kubra"' in x]
        self.assertEqual(1, len(src))
        # كتابُ آثارٍ لا كتابُ مذهب: دليلٌ بلا مذهب، فلا يصنع R3 لمذهبٍ ما
        self.assertIsNone(src[0]["madhhab"])
        self.assertEqual(["dalil"], src[0]["role"])
        self.assertFalse(src[0]["shippable_text"])


if __name__ == "__main__":
    unittest.main()
