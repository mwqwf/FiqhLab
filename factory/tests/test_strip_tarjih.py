"""D-203: صياغةُ النموذج للعنوان والسؤال لا تحمل لفظَ ترجيح (INV-03) — والمقتطفُ لا يُمسّ."""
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
        self.assertEqual(strip_tarjih("ما الطريقة المعتمدة في توريثهم؟"), "ما الطريقة في توريثهم؟")


if __name__ == "__main__":
    unittest.main()
