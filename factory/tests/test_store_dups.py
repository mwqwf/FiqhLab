"""مسحُ المخزن عن صفحاتٍ متطابقة النصّ بين كتابين (‏`store_dups`، D-231 ← D-221): مخزنٌ مصطنع.

- صفحةٌ منسوخةٌ في كتابين مستقلّين تُلتقط بتغطيةٍ تامّة، والاقتباسُ القصير (آيةٌ أو جملة) لا يُلتقط.
- كتابا الأسرة الواحدة (‏`AUTHOR_FAMILY`: المغني والشرح الكبير) لا يُقارنان.
- الصفحةُ الأقصرُ من الحدّ لا يُحكم بتطابقها، والنتيجةُ حتميّة.
- طفرة: بلا استثناء الأسرة يُبلَّغ عن المغني والشرح الكبير.
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import store_dups

GEN = " ".join(f"كلمة{i}" for i in range(120))          # نصٌّ «مولَّد» يتكرّر بحرفه في كتابين
OWN_A = " ".join(f"الف{i}" for i in range(120))
OWN_B = " ".join(f"باء{i}" for i in range(120))
QUOTE = "قال الله تعالى يوصيكم الله في اولادكم للذكر مثل حظ الانثيين فان كن نساء"


def _store(d: Path, books: dict[str, list[tuple[int, str]]]) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    for name, pages in books.items():
        (d / f"{name}.jsonl").write_text("".join(
            json.dumps({"path": ["كتاب الفرائض"], "page": p, "leaf": p, "origin": "author", "text": t},
                       ensure_ascii=False) + "\n" for p, t in pages), encoding="utf-8")
    (d / "llm_usage.jsonl").write_text(json.dumps({"text": GEN}) + "\n", encoding="utf-8")
    return d


class StoreDups(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = _store(Path(tmp.name) / "store", {
            "al-kharshi": [(1, OWN_A + " " + QUOTE), (2, GEN)],
            "hashiyat-al-bajuri-shanshuri": [(8, GEN), (9, OWN_B + " " + QUOTE), (10, "قصيرة جدا")],
            "al-mughni": [(5, OWN_A.replace("الف", "ميم"))],
            "al-sharh-al-kabir": [(5, OWN_A.replace("الف", "ميم"))],
        })

    def test_a_copied_page_is_caught_and_a_quotation_is_not(self):
        r = store_dups.scan(self.store)
        self.assertEqual(1, len(r), r)
        self.assertEqual(("src:al-kharshi", 2), (r[0]["a"]["source_id"], r[0]["a"]["page"]))
        self.assertEqual(("src:hashiyat-al-bajuri-shanshuri", 8), (r[0]["b"]["source_id"], r[0]["b"]["page"]))
        self.assertEqual(1.0, r[0]["cover"])

    def test_deterministic(self):
        self.assertEqual(store_dups.scan(self.store), store_dups.scan(self.store))

    def test_short_page_is_not_judged(self):
        _store(self.store, {"tabyin-al-haqaiq": [(3, "قصيرة جدا")], "al-muhadhdhab": [(4, "قصيرة جدا")]})
        books = {p["source_id"] for f in store_dups.scan(self.store) for p in (f["a"], f["b"])}
        self.assertNotIn("src:tabyin-al-haqaiq", books, "صفحتان قصيرتان متطابقتان لا يُحكم بهما")
    def test_mutation_without_the_family_rule_the_sharh_is_reported(self):
        with mock.patch.object(store_dups, "AUTHOR_FAMILY", {}):
            books = {(f["a"]["source_id"], f["b"]["source_id"]) for f in store_dups.scan(self.store)}
        self.assertIn(("src:al-mughni", "src:al-sharh-al-kabir"), books,
                      "الطفرةُ (حذفُ قاعدة الأسرة) لم تغيّر شيئاً: الاختبارُ لا يقيسها")
        books = {(f["a"]["source_id"], f["b"]["source_id"]) for f in store_dups.scan(self.store)}
        self.assertNotIn(("src:al-mughni", "src:al-sharh-al-kabir"), books)


if __name__ == "__main__":
    unittest.main()
