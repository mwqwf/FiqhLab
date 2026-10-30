"""MW.6 (D-262): المدوّنةُ الإنجليزيّةُ المستقلّة `store_en.jsonl` — نصوصُ القضايا الإنجليزيّة بحروفها ومواضعها.

يحرس: أنّ الملفَّ ناتجُ مولِّده بلا تحرير، وأنّ كلَّ نصٍّ ما زال في ملفّه بمعرّفه وبصمته (فلا يُقاس المحلِّلُ على نصٍّ
تغيّر أو اختفى)، وأنّ رموزه قائمة، وأنّ المستبعدَ بسببه معدودٌ لا مخفيّ. وقياسُ المحلِّل عليها في `WasfParserTest`.
⚠️ صغيرةٌ وسجلُّها مسائلُ فقهٍ مترجمةٌ آليّاً، ولا تُغني عن كتابٍ إنجليزيٍّ بشريّ (ترجمةُ السراجيّة محجوبةٌ عن الحاوية).
"""
import json
import sys
import unittest

from tests.test_faraid_nlu_books import KT, NLU, enum_names

ROOT = NLU.parents[2]
MIN_ROWS = 40


def _builder():
    sys.path.insert(0, str(NLU))
    try:
        import build_store_en
    finally:
        sys.path.remove(str(NLU))
    return build_store_en


class StoreEnglishCorpusTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [json.loads(ln) for ln in (NLU / "store_en.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
        cls.b = _builder()

    def test_file_is_the_output_of_the_builder(self):
        self.assertEqual(self.b.build(), self.rows, "عُدّل store_en.jsonl يدوياً أو تغيّرت القضايا: أعِد بناءه من build_store_en.py")

    def test_size_and_unique(self):
        self.assertGreaterEqual(len(self.rows), MIN_ROWS)
        self.assertEqual(len(self.rows), len({r["id"] for r in self.rows}))
        self.assertEqual(len(self.rows), len({r["text"].lower() for r in self.rows}))

    def test_every_text_is_at_its_locus(self):
        for r in self.rows:
            loc = r["locus"]
            found = None
            for ln in (ROOT / loc["file"]).read_text(encoding="utf-8").splitlines():
                if ln.strip():
                    t = json.loads(ln)
                    if t.get("id") == loc["text_id"]:
                        found = t
                        break
            self.assertIsNotNone(found, r["id"])
            self.assertEqual(found["lang"], "en", r["id"])
            self.assertEqual(found["body"], r["text"], r["id"])
            self.assertEqual(self.b.body_hash(found["body"]), loc["body_hash"], r["id"])

    def test_codes_exist_in_the_plugin(self):
        heirs = enum_names(KT / "Heirs.kt", "Heir")
        asks = enum_names(KT / "Wasf.kt", "WasfAskCode")
        for r in self.rows:
            self.assertLessEqual(set(r["heirs"]), heirs, r["id"])
            self.assertLessEqual(set(r["asks"]), asks, r["id"])

    def test_contested_are_counted_not_hidden(self):
        # المستبعدُ من القياس بسببٍ مكتوب، وعددُه في القرار (D-262: 17)
        self.assertEqual(self.b.contested_count(), len(self.b.CONTESTED))
        self.assertTrue(all(reason.strip() for reason in self.b.CONTESTED.values()))


if __name__ == "__main__":
    unittest.main()
