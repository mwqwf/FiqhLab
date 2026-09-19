"""حزمة بابٍ حقيقيّ تُحمَّل مع `claims/common`، وإلا انقطعت إحالاتها إلى الباب والمصادر.

(‏عطبٌ حقيقيّ: كان `pack <bab>` يحمّل مجلّد الباب وحده فيُعلن مئات «الإحالة المعلّقة» وهي موجودة.)
"""
import unittest

from fiqhlab_factory.claims import ROOT
from fiqhlab_factory.pack import pack_corpus


class PackCorpusTest(unittest.TestCase):
    def test_bab_corpus_resolves_common_references(self):
        if not (ROOT / "claims" / "faraid").exists():
            self.skipTest("لا باب مستخرَج بعد")
        c = pack_corpus("faraid")
        dangling = [e for e in c.errors if "إحالة معلّقة" in e or "مفتاح نص بلا" in e]
        self.assertEqual([], dangling[:5], "إحالات معلّقة بعد ضمّ claims/common")

    def test_common_entities_are_present(self):
        c = pack_corpus("faraid")
        self.assertIn("bab:faraid", c.entities)
        self.assertTrue(any(k.startswith("src:") for k in c.entities), "لا مصادر في مدوّنة الحزمة")
        self.assertTrue(any(k.startswith("term:faraid.") for k in c.entities), "لا مصطلحات في مدوّنة الحزمة")


if __name__ == "__main__":
    unittest.main()
