"""D-305: حدُّ الصفحة عند حدّ المعرّف في نمط الفواصل.

الشاملةُ لا تضع ⦗N⦘ إذا بدأ الحديثُ أوّلَ الصفحة، فيكون رقمُ المعرّف المطبوعُ هو الصفحةَ التالية بعينها بلا فاصل.
يُحرس هنا: قبولُ هذا الانتقال (+1 بالضبط)، وبقاءُ القفزة بأكثرَ من صفحة والرجوعِ والفاصلِ المكرَّر بعده خطأً.
"""
import unittest

from fiqhlab_factory import dalail_store as ds
from tests.test_dalail_athar_d304 import ROW, texts

# ص9 ناقصة، ثم العاشرة تنتهي بانتهاء المعرّف 101، والمعرّف 102 يبدأ الحاديةَ عشرة بلا فاصل، وص12 ناقصة
BOUNDARY = [(100, 9, "آخرُ التاسعة ⦗١٠⦘ أوّلُ العاشرة"), (101, 10, "عَنْ عَلِيٍّ: لِلْجَدِّ السُّدُسُ"),
            (102, 11, "وَقَالَ زَيْدٌ: لِلْأُمِّ الثُّلُثُ"), (103, 11, "تتمّةُ الحادية عشرة"),
            (104, 11, "⦗١٢⦘ أوّلُ الثانية عشرة")]


class BoundaryTest(unittest.TestCase):
    def test_page_turn_at_id_boundary_accepted(self):
        full, errs = ds.marker_pages(ROW, texts(BOUNDARY))
        self.assertEqual([], errs)
        self.assertEqual([10, 11], sorted(full))
        self.assertEqual([100, 101], full[10]["ids"])
        self.assertEqual([102, 103], full[11]["ids"])
        self.assertIn("لِلْأُمِّ الثُّلُثُ", full[11]["text"])
        self.assertNotIn("لِلْأُمِّ", full[10]["text"])

    def test_jump_back_and_duplicate_marker_refused(self):
        jump = [*BOUNDARY[:2], (102, 12, "ب"), *BOUNDARY[3:]]
        self.assertTrue(ds.marker_pages(ROW, texts(jump))[1])          # قفزةٌ بصفحتين
        back = [*BOUNDARY[:3], (103, 10, "ج"), BOUNDARY[4]]
        self.assertTrue(ds.marker_pages(ROW, texts(back))[1])          # رجوع
        dup = [*BOUNDARY[:2], (102, 11, "⦗١١⦘ د"), *BOUNDARY[3:]]
        self.assertTrue(ds.marker_pages(ROW, texts(dup))[1])           # انتقالٌ ثم فاصلٌ للصفحة نفسها


if __name__ == "__main__":
    unittest.main()
