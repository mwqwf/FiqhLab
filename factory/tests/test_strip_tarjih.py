"""D-203/D-208: صياغةُ النموذج (العنوانُ والسؤالُ واسمُ المتغيّر وقيمُه) لا تحمل لفظَ ترجيح (INV-03) — تُبدَّل ولا تُحذف، والمقتطفُ لا يُمسّ."""
import unittest

from fiqhlab_factory.arabic import normalize
from fiqhlab_factory.extract import strip_tarjih
from fiqhlab_factory.trust import TARJIH_WORDS


class StripTarjihTest(unittest.TestCase):
    def test_removes_every_tarjih_word_d203(self):
        for t in ("ما الطريقة المعتمدة في كيفية توريث ذوي الأرحام عند اجتماعهم؟",   # الباجوري ص208
                  "ما القول الراجح في الجد؟", "هل المشهور أن الأب يحجب الجد؟",
                  "ما المذهب عندهم في العول؟", "ما يُعمل به وعليه الفتوى؟"):
            with self.subTest(t=t):
                self.assertFalse(any(w in normalize(strip_tarjih(t)) for w in TARJIH_WORDS))

    def test_leaves_other_words_alone(self):
        for t in ("هل يرث المعتق؟", "هل يُشرَّك الإخوة الأشقّاء؟", "ما نصيب الأمّ مع الإخوة؟"):
            self.assertEqual(strip_tarjih(t), t)
        self.assertEqual(strip_tarjih("ما الطريقة المعتمدة في توريثهم؟"), "ما الطريقة المتَّبعة في توريثهم؟")

    def test_swap_keeps_meaning_in_variable_names_d208(self):
        # الخرشي ص230 (علاماتُ الخنثى): الحذفُ كان يُبقي «الجانب عند التعارض» بلا معنى
        self.assertEqual(strip_tarjih("الجانب الراجح عند التعارض"), "الجانب المقدَّم عند التعارض")
        self.assertEqual(strip_tarjih("ترجيح الأكثرية على الأسبقية"), "ترجيح الأكثرية على الأسبقية")

    def test_written_variable_texts_are_swapped_d208(self):
        from fiqhlab_factory.extract import value_texts
        rows = value_texts("var:faraid.x.y", {"values": ["a"], "values_ar": {"a": "القول الراجح"}, "values_en": {"a": "x"}})
        ar = [r["body"] for r in rows if r.get("lang") == "ar"]
        self.assertEqual(ar, ["القول المقدَّم"])


if __name__ == "__main__":
    unittest.main()
