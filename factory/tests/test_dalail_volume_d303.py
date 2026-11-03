"""D-303: أبوابٌ جديدةٌ من التبيين بآليّة D-302 (صفٌّ لكلّ باب، وترقيمٌ مقيسٌ بردّ دلائل ≥10 صفحات يُعلَن فجوةً):
«باب اللعان» ج3 ص13–20، و«باب المرتدّين» ج3 ص284–288، و«باب موت المكاتب» ج5 ص169–174؛ وإدخالُ صفحات ج5 للإقرار والولاء.

الضمانات: (١) الصفوفُ مسجّلةٌ تستوفي الشروط بترقيمٍ `dalail` مقيسٍ في ملفّ D-303 بالإزاحة نفسها، (٢) الفجوةُ معلنة،
(٣) الوسيطُ النصّيّ يُختار بالجزء والباب، (٤) صفحاتُ كلّ باب في المخزن كاملةٌ بشاهد دلائل بلا ورقة مسح. بلا شبكة.
"""
import copy
import json
import unittest
from pathlib import Path

from fiqhlab_factory import dalail_store as ds

ROOT = Path(__file__).resolve().parents[2]
NEW = ("tabyin-lian-j3", "tabyin-murtad-j3", "tabyin-mukatab-j5")
PAGES = {"tabyin-lian-j3": (3, range(13, 21)), "tabyin-murtad-j3": (3, range(284, 289)),
         "tabyin-mukatab-j5": (5, range(169, 175)), "tabyin-iqrar-j5": (5, range(2, 29)),
         "tabyin-wala-j5": (5, range(175, 181))}


def _rows() -> dict:
    return {b["key"]: b for b in ds.books()}


class DalailVolumeD303Test(unittest.TestCase):
    def test_rows_registered_and_pass_conditions(self):
        rows = _rows()
        for k in NEW:
            with self.subTest(k=k):
                self.assertIn(k, rows)
                self.assertEqual([], ds.conditions(rows[k]))
                self.assertEqual("dalail", rows[k]["numbering"]["basis"])
                self.assertGreaterEqual(rows[k]["numbering"]["n"], ds.MIN_NUMBERING)
                self.assertIn("دلائل", ds.numbering_gap(rows[k]))

    def test_numbering_file_matches_offsets(self):
        got = [json.loads(x) for x in (ROOT / "qa/dalail_witness/2026-11-01_d303/numbering.jsonl")
               .read_text(encoding="utf-8").splitlines() if x.strip()]
        reg = _rows()
        for k in NEW:
            b = reg[k]
            mine = [r for r in got if r["book_id"] == b["book_id"] and r["part"] == b["part"]]
            with self.subTest(k=k):
                self.assertGreaterEqual(len(mine), ds.MIN_NUMBERING)
                self.assertTrue(all(r["page_id"] - b["page_id_offset"] == r["page"] for r in mine))
                a, z = b["pages"]
                self.assertTrue({p for p in range(a, z + 1)} <= {r["page"] for r in mine}, "كلُّ صفحات الباب مقروءةٌ مقيسة")

    def test_medium_is_chosen_by_volume_and_chapter(self):
        self.assertEqual("tabyin-lian-j3", (ds.medium("src:tabyin-al-haqaiq", 3, 17) or {}).get("key"))
        self.assertEqual("tabyin-murtad-j3", (ds.medium("src:tabyin-al-haqaiq", 3, 285) or {}).get("key"))
        self.assertEqual("tabyin-mafqud-j3", (ds.medium("src:tabyin-al-haqaiq", 3, 311) or {}).get("key"))
        self.assertEqual("tabyin-mukatab-j5", (ds.medium("src:tabyin-al-haqaiq", 5, 170) or {}).get("key"))
        self.assertEqual("tabyin-wala-j5", (ds.medium("src:tabyin-al-haqaiq", 5, 179) or {}).get("key"))
        self.assertEqual("tabyin-iqrar-j5", (ds.medium("src:tabyin-al-haqaiq", 5, 28) or {}).get("key"))
        self.assertIsNone(ds.medium("src:tabyin-al-haqaiq", 3, 25))

    def assert_chapter_without_scan_leaf(self, segs, vol, pages):
        chapter = [s for s in segs if s.get("vol") == vol and s["page"] in pages]
        self.assertEqual(list(pages), sorted({s["page"] for s in chapter}))
        self.assertTrue(all("leaf" not in s for s in chapter), "أبواب D303 بلا ورقة مسح موثقة")

    def test_chapters_are_in_store(self):
        from fiqhlab_factory.trust import load_store
        segs = [s for s in load_store("src:tabyin-al-haqaiq") if s.get("origin") == "author" and s.get("dalail")]
        for k, (vol, pages) in PAGES.items():
            with self.subTest(k=k):
                self.assert_chapter_without_scan_leaf(segs, vol, pages)

    def test_unverified_leaf_inside_a_d303_chapter_is_still_rejected(self):
        from fiqhlab_factory.trust import load_store
        segs = copy.deepcopy(load_store("src:tabyin-al-haqaiq"))
        row = next(s for s in segs if s.get("vol") == 3 and s.get("page") == 13
                   and s.get("origin") == "author" and s.get("dalail"))
        row["leaf"] = 999
        # لا نرشّح الصف المخالف خارج الفحص: الحارس التاريخي داخل نطاقه باقٍ.
        with self.assertRaises(AssertionError):
            self.assert_chapter_without_scan_leaf(segs, 3, PAGES["tabyin-lian-j3"][1])

    def test_reviewed_j1_page277_binding_keeps_both_origins(self):
        from fiqhlab_factory.trust import load_store
        # الربط المصوّر المنشور مستقل عن أبواب D303؛ لا سماح عام بإضافة leaf.
        page = [s for s in load_store("src:tabyin-al-haqaiq")
                if s.get("vol") == 1 and s.get("page") == 277]
        self.assertEqual(2, len(page))
        self.assertEqual({"author", "other_work"}, {s.get("origin") for s in page})
        self.assertTrue(all(s.get("dalail") for s in page))
        self.assertTrue(all(s.get("archive") == "thkd1" and s.get("leaf") == 280 for s in page))


if __name__ == "__main__":
    unittest.main()
