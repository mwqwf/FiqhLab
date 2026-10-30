"""MW.6 (P-015 §هـ(٢) · D-261): مدوّنةُ المحلِّل الإنجليزيّ `corpus_en.jsonl` ناتجُ مولِّدها بلا تحرير،
≥200 صيغة فريدة، وكلُّ رمزٍ فيها رمزٌ قائم في الإضافة. وقياسُ المحلِّل عليها في `WasfParserTest` (JVM).
⚠️ لا مصدرَ إنجليزيّاً في المخزن: المدوّنةُ من كاتب المحلِّل (D-261)، وهذا الحارسُ يثبت أنها حتميّةٌ
مِن مولِّدها لا أنها مستقلّة.
"""
import json
import re
import sys
import unittest

from tests.test_faraid_nlu_books import KT, NLU, enum_names

MIN_ROWS = 200


class EnglishCorpusTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [json.loads(ln) for ln in (NLU / "corpus_en.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]

    def test_size_and_unique(self):
        self.assertGreaterEqual(len(self.rows), MIN_ROWS)
        self.assertEqual(len(self.rows), len({r["id"] for r in self.rows}))
        self.assertEqual(len(self.rows), len({r["text"].lower() for r in self.rows}))

    def test_file_is_the_output_of_the_builder(self):
        sys.path.insert(0, str(NLU))
        try:
            import build_corpus_en
        finally:
            sys.path.remove(str(NLU))
        self.assertEqual(build_corpus_en.build(), self.rows, "عُدّل corpus_en.jsonl يدوياً: أعِد بناءه من build_corpus_en.py")

    def test_codes_exist_in_the_plugin(self):
        heirs = enum_names(KT / "Heirs.kt", "Heir")
        asks = enum_names(KT / "Wasf.kt", "WasfAskCode")
        body = re.search(r"enum class WasfCurrency \{([^}]*)\}", (KT / "Wasf.kt").read_text(encoding="utf-8")).group(1)
        cur = {c.strip() for c in body.split(",")}
        for r in self.rows:
            self.assertLessEqual(set(r["heirs"]), heirs, r["id"])
            self.assertLessEqual(set(r["asks"]), asks, r["id"])
            if r["currency"]:
                self.assertIn(r["currency"], cur, r["id"])
            self.assertTrue(r["text"].isascii(), r["id"])


if __name__ == "__main__":
    unittest.main()
