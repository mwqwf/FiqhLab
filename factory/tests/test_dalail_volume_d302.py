"""D-302: تسجيلُ مجلّد شاهدٍ بلا وسيط (التبيين ج3 وج5، والخرشي ج4) صفّاً في سجلّ الدلائل وحده، بلا صفٍّ في `books.json`.

الضمانات: (١) `named_leaves` يعرف مجلّدَ أوراقه بالاسم `<مخزن>-j<جزء>` وأرشيفَه، (٢) `_leaves` و`_slugs` للمصدر باقيان على صفّ
`books.json` (ج6/ج8) فلا يُطمس، (٣) `conditions` يقبل ترقيماً مقيساً بردّ دلائل وحده بشرط جزءٍ من الطبعة نفسها مقيسٍ بالصورة،
ويُعلنه `numbering_gap`، (٤) الوسيطُ النصّيّ يُختار بالجزء، فصفحةُ ج3 لا تُخلط بصفحةٍ بالرقم نفسه من جزءٍ آخر. بلا شبكة.
"""
import copy
import json
import unittest
from pathlib import Path

from fiqhlab_factory import audit_visual as av
from fiqhlab_factory import dalail_store as ds

ROOT = Path(__file__).resolve().parents[2]
NEW = ("tabyin-mafqud-j3", "tabyin-iqrar-j5", "tabyin-wala-j5", "kharshi-mafqud-j4")


def _rows() -> dict:
    return {b["key"]: b for b in ds.books()}


class DalailVolumeTest(unittest.TestCase):
    def test_rows_registered_and_pass_conditions(self):
        rows = _rows()
        for k in NEW:
            with self.subTest(k=k):
                self.assertIn(k, rows)
                self.assertEqual([], ds.conditions(rows[k]))
                self.assertEqual("dalail", rows[k]["numbering"]["basis"])
                self.assertGreaterEqual(rows[k]["numbering"]["n"], ds.MIN_NUMBERING)

    def test_numbering_file_matches_offsets(self):
        rows = [json.loads(x) for x in (ROOT / "qa/dalail_witness/2026-11-01_d302/numbering.jsonl")
                .read_text(encoding="utf-8").splitlines() if x.strip()]
        reg = _rows()
        for k in NEW:
            b = reg[k]
            got = [r for r in rows if r["book_id"] == b["book_id"] and r["part"] == b["part"]]
            with self.subTest(k=k):
                self.assertGreaterEqual(len(got), ds.MIN_NUMBERING)
                self.assertTrue(all(r["page_id"] - b["page_id_offset"] == r["page"] for r in got))

    def test_dalail_only_numbering_needs_an_image_measured_volume(self):
        b = copy.deepcopy(_rows()["tabyin-mafqud-j3"])
        b["numbering"].pop("image_vols")
        self.assertTrue(any("image_vols" in e for e in ds.conditions(b)))
        b["numbering"]["image_vols"] = [6]
        self.assertEqual([], ds.conditions(b))

    def test_gap_is_announced(self):
        rows = _rows()
        for k in NEW:
            self.assertIn("دلائل", ds.numbering_gap(rows[k]))
        self.assertEqual("", ds.numbering_gap(rows["tabyin-khuntha-j6"]), "صفُّ ج6 المقيسُ بالصورة بلا إعلان")

    def test_named_leaves_knows_the_new_volume_folders(self):
        got = av.named_leaves("tabyin-al-haqaiq-j3:310 tabyin-al-haqaiq-j5:2 al-kharshi-j4:152", base=Path("/x"))
        self.assertEqual(["tabeen_al7qaeq/thkd3.pdf", "tabeen_al7qaeq/thkd5.pdf", "khrchi-00/khrchi-4.pdf"],
                         [x["archive"] for x in got])
        self.assertEqual([Path("/x/tabyin-al-haqaiq-j3/310.jpg"), Path("/x/tabyin-al-haqaiq-j5/2.jpg"),
                          Path("/x/al-kharshi-j4/152.jpg")], [x["path"] for x in got])

    def test_books_json_rows_are_not_overwritten(self):
        L = av._leaves()
        self.assertEqual("tabeen_al7qaeq/thkd6.pdf", L["src:tabyin-al-haqaiq"][0])
        self.assertEqual("khrchi-00/khrchi-8.pdf", L["src:al-kharshi"][0])
        got = av.named_leaves("tabyin-al-haqaiq:232 al-kharshi:224", base=Path("/x"))
        self.assertEqual(["tabeen_al7qaeq/thkd6.pdf", "khrchi-00/khrchi-8.pdf"], [x["archive"] for x in got])
        self.assertEqual(Path("/x/tabyin-al-haqaiq/232.jpg"), got[0]["path"])

    def test_medium_is_chosen_by_volume(self):
        self.assertEqual("tabyin-mafqud-j3", (ds.medium("src:tabyin-al-haqaiq", 3, 311) or {}).get("key"))
        self.assertEqual("tabyin-zakat", (ds.medium("src:tabyin-al-haqaiq", 1, 311) or {}).get("key"))
        self.assertIsNone(ds.medium("src:tabyin-al-haqaiq", 3, 250))
        self.assertEqual("kharshi-mafqud-j4", (ds.medium("src:al-kharshi", 4, 153) or {}).get("key"))

    def test_ingested_volume_is_in_store_with_its_vol(self):
        from fiqhlab_factory.trust import load_store
        # صفحاتُ ج3 للمفقود وحده (أبوابُ اللعان والمرتدّين في ج3 أُدخلت في D-303 بصفوفها؛ وحارسُها test_dalail_volume_d303)
        for sid, vol, pages in (("src:tabyin-al-haqaiq", 3, [310, 311, 312]), ("src:al-kharshi", 4, [153, 154])):
            segs = [s for s in load_store(sid) if s.get("vol") == vol and s.get("origin") == "author"
                    and not (sid == "src:tabyin-al-haqaiq" and s["page"] < 300)]
            with self.subTest(sid=sid):
                self.assertEqual(pages, sorted(s["page"] for s in segs))
                self.assertTrue(all(s.get("dalail") and "leaf" not in s for s in segs), "لا ورقةَ مسح: لا يدخل `_leaves`")


if __name__ == "__main__":
    unittest.main()
