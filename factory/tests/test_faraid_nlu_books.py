"""MW.6 (P-015 §هـ(٢)): المدوّنةُ المستقلّة للمحلِّل الحتميّ — صيغُ الكتب نفسها بمواضعها.

`qa/fixtures/faraid_nlu/books.jsonl` يبنيه `build_books.py` من جدولٍ مكتوبٍ يدوياً (نصٌّ من الطبعة +
قراءةُ إنسانٍ له). هذا الحارس يثبت أنّ كلَّ نصٍّ فيها **حرفيٌّ من متن المؤلف في موضعه** (فلا يكتب
كاتبُ المحلِّل صيغَ اختباره)، وأنّ الملفّ هو ناتجُ الجدول بلا تحريرٍ يدويّ، وأنّ كلَّ رمزٍ فيه رمزٌ
قائم في الإضافة. وقياسُ المحلِّل عليها في `WasfParserTest` (JVM).
"""
import json
import re
import sys
import unittest
from pathlib import Path

from fiqhlab_factory.arabic import literal, normalize
from fiqhlab_factory.trust import excerpt_hash, literal_excerpt, load_store, verify_locus

ROOT = Path(__file__).resolve().parents[2]
NLU = ROOT / "qa" / "fixtures" / "faraid_nlu"
KT = ROOT / "plugins" / "faraid" / "src" / "main" / "kotlin" / "app" / "fiqhlab" / "packs" / "faraid"
MIN_ROWS = 200                         # «مدوّنةُ ≥200 صيغة» (P-015 §هـ(٢))


def rows():
    return [json.loads(ln) for ln in (NLU / "books.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]


def enum_names(path: Path, enum: str) -> set[str]:
    body = path.read_text(encoding="utf-8").split(f"enum class {enum}", 1)[1].split("\n}", 1)[0]
    return set(re.findall(r"^\s{4}([A-Z][A-Z_]+)\b", body, re.M))


class BooksCorpusTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = rows()
        cls.store = {}

    def segs(self, source_id):
        if source_id not in self.store:
            self.store[source_id] = load_store(source_id)
            self.assertTrue(self.store[source_id], f"المخزن فارغ: {source_id}")
        return self.store[source_id]

    def test_size_and_unique(self):
        self.assertGreaterEqual(len(self.rows), MIN_ROWS)
        self.assertEqual(len(self.rows), len({r["id"] for r in self.rows}))
        self.assertEqual(len(self.rows), len({normalize(r["text"]) for r in self.rows}))

    def test_every_text_is_in_the_authors_text_at_its_locus(self):
        bad = []
        for r in self.rows:
            loc = r["locus"]
            self.assertIn(normalize(r["text"]), normalize(loc["excerpt"]), r["id"])
            self.assertEqual(excerpt_hash(loc["excerpt"]), loc["excerpt_hash"], r["id"])
            self.assertEqual(r["src"], loc["source_id"].split(":", 1)[1], r["id"])
            err = verify_locus(loc, self.segs(loc["source_id"]))
            if err:
                bad.append(f"{r['id']} «{r['text']}»: {err}")
        self.assertEqual([], bad)

    def test_text_is_literal_print_not_normalized(self):
        # D-021: المقتطفُ والنصُّ بحروف الطبعة وهمزاتها (والمسافاتُ موحَّدة لأنّ المحلِّل يقرأ سطراً واحداً)
        for r in self.rows:
            lit = literal_excerpt(r["locus"], self.segs(r["locus"]["source_id"]))
            self.assertEqual(r["locus"]["excerpt"], re.sub(r"\s+", " ", lit or ""), r["id"])
            self.assertEqual(r["text"], literal(r["text"], r["locus"]["excerpt"]), r["id"])

    def test_file_is_the_output_of_the_table(self):
        sys.path.insert(0, str(NLU))
        try:
            import build_books
        finally:
            sys.path.remove(str(NLU))
        self.assertEqual(build_books.build(), self.rows, "عُدّل books.jsonl يدوياً: أعِد بناءه من build_books.py")

    def test_codes_exist_in_the_plugin(self):
        heirs = enum_names(KT / "Heirs.kt", "Heir")
        asks = enum_names(KT / "Wasf.kt", "WasfAskCode")
        self.assertIn("HUSBAND", heirs)
        self.assertIn("COUNT", asks)
        for r in self.rows:
            self.assertLessEqual(set(r["heirs"]), heirs, r["id"])
            self.assertLessEqual(set(r["asks"]), asks, r["id"])
            self.assertTrue(r["heirs"] or r["asks"], r["id"])
            self.assertTrue(all(n >= 1 for n in r["heirs"].values()), r["id"])


if __name__ == "__main__":
    unittest.main()
