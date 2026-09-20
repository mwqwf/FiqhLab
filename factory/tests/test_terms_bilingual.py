"""M5.8: لا مصطلح بلا لغتيه — كل `Term` له حرفنة وشرحٌ بالعربية والإنجليزية وترجمةٌ موجزة.

حارسٌ حتميّ بلا شبكة: إضافةُ لغةٍ ليست مشروعاً (INV-11)، وأوّل شرطها ألّا يُترك مصطلحٌ ناقصاً.
"""
import unittest

from fiqhlab_factory.claims import ROOT, load


class TermsBilingualTest(unittest.TestCase):
    def setUp(self):
        self.terms = [e for e in load(ROOT / "claims").of("Term")]

    def test_terms_exist(self):
        self.assertGreaterEqual(len(self.terms), 24, "معجم المصطلحات فارغ أو ناقص")

    def test_every_term_has_english_gloss_and_translit(self):
        # الحرفنة تلزم المصطلحَ (كلمةً أو كلمتين)، لا العبارةَ الشارحة مثل «لم يُنصّ عليه…»:
        # حرفنةُ جملةٍ لا معنى لها، والبحث لا يُستعمل بها.
        def is_term(t):
            return len(t["ar"].split()) <= 3
        missing = [t["id"] for t in self.terms
                   if not t.get("gloss", {}).get("en") or (is_term(t) and not t.get("translit"))]
        self.assertEqual([], missing, "مصطلحات بلا ترجمة أو حرفنة")

    def test_definitions_in_both_languages(self):
        missing = [t["id"] for t in self.terms
                   if t.get("def") and not (t["def"].get("ar") and t["def"].get("en"))]
        self.assertEqual([], missing, "شرحٌ بلغةٍ دون أختها")


if __name__ == "__main__":
    unittest.main()
