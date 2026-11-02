"""D-307 (M5.9): صيغةُ «والسببُ في اختلافهم» تُحصد، والجملةُ تقف عند « فلا يُقتطف نصٌّ قرآنيٌّ مقروءٌ آلياً (INV-14)."""
import unittest

from fiqhlab_factory import sabab
from fiqhlab_factory.arabic import normalize

# البداية ص285 كما في المخزن (والآيةُ فيه محرَّفةٌ بقراءة الحاسوب: «ثلثا مترك»)
P285 = ("وروى عن ابن عباس انه قال للبنتين النصف والسبب في اختلافهم تردد المفهوم في قوله تعالى "
        "« فان كن نساء فوق اثنتين فلهن ثلثا مترك » هل حكم الاثنتين المسكوت عنه ملحق بحكم الثلاثة")


class OpenerAndQuranCut(unittest.TestCase):
    def test_al_sabab_fi_ikhtilafihim_is_harvested(self):
        (_, s), = sabab.sentences(normalize(P285))
        self.assertTrue(s.startswith(normalize("والسبب في اختلافهم")))

    def test_sentence_stops_before_the_quran_quote(self):
        (_, s), = sabab.sentences(normalize(P285))
        self.assertNotIn("نساء", s)
        self.assertNotIn("«", s)
        self.assertTrue(s.endswith(normalize("في قوله تعالى")))
        self.assertEqual("mafhum", sabab.suggest_type(s)[0])

    def test_old_forms_unchanged(self):
        (_, s), = sabab.sentences(normalize("وسبب اختلافهم تعارض القياس والنظر في الترجيح عند اهل العلم ."))
        self.assertEqual(normalize("وسبب اختلافهم تعارض القياس والنظر في الترجيح عند اهل العلم"), s)
        self.assertEqual([], sabab.sentences(normalize("وسبب الاتفاق في هذه الجملة قوله تعالى في الاولاد كلهم")))


if __name__ == "__main__":
    unittest.main()
