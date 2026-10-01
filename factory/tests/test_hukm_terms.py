"""لفظُ الحكم يُعرض بالعربية لا رمزاً لاتينياً (INV-11) — حارسُ شحن.

(‏عطبٌ حقيقيّ كشفه كاتبُ شروحٍ 2026-09-30: `term:hukm.mani` لم يكن في المدوّنة، فكان
«MANI» يصل الواجهةَ وأوراقَ الحكّام لاتينياً، وحرّاسُ البناء كلُّها خضراء.)
"""
import unittest
from pathlib import Path

from fiqhlab_factory.claims import ROOT, Corpus, load
from fiqhlab_factory.pack import hukm_terms


def corpus(rows: list[dict]) -> Corpus:
    c = Corpus()
    for r in rows:
        c.entities[r["id"]] = r
        c.types[r["id"]] = r["entity"]
    return c


QAWL = {"entity": "Qawl", "id": "qawl:faraid.b1.x.hanbali", "ruling": {"hukm": "MANI"}}
TERM = {"entity": "Term", "id": "term:hukm.mani", "ar": "مانع", "gloss": {"en": "impediment"}}


class HukmTermsTest(unittest.TestCase):
    def test_missing_term_blocks_shipping(self):
        errs = hukm_terms(corpus([QAWL]))
        self.assertEqual(1, len(errs), errs)
        self.assertIn("mani", errs[0])

    def test_term_without_english_blocks_shipping(self):
        self.assertEqual(1, len(hukm_terms(corpus([QAWL, dict(TERM, gloss={})]))))

    def test_complete_term_passes(self):
        self.assertEqual([], hukm_terms(corpus([QAWL, TERM])))

    def test_real_corpus_has_every_hukm_term(self):
        """المدوّنةُ الحقيقية: كلُّ حكمٍ مستعملٍ له لفظٌ بلغتيه."""
        self.assertEqual([], hukm_terms(load(Path(ROOT) / "claims")))


if __name__ == "__main__":
    unittest.main()
