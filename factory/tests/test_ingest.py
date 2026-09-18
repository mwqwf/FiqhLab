"""M2.2: استيراد صفحات OCR إلى مقاطع المخزن، وتوحيد شكل ردّ النموذج."""
import unittest

from fiqhlab_factory.ingest import page_number, segments
from fiqhlab_factory.ocr_gemini import shape


class IngestTest(unittest.TestCase):
    def test_arabic_page_labels(self):
        self.assertEqual(295, page_number("(٢٩٥)"))
        self.assertIsNone(page_number(""))

    def test_local_page_correction_across_two_parts(self):
        pages = [{"leaf": lf, "page_label": str(n), "body": "نص"}
                 for lf, n in [(212, 207), (213, 208), (214, 106), (215, 210), (424, 5), (425, 6), (426, 7)]]
        self.assertEqual([207, 208, 209, 210, 5, 6, 7], [s["page"] for s in segments(pages)])

    def test_headings_build_path_and_margin_is_modern(self):
        pages = [{"leaf": 1, "page_label": "٣", "margin": "قوله كذا: أي …",
                  "body": "كتاب الفرائض\n*( القول في الجد )*\nواختلفوا في الجد مع الإخوة"}]
        segs = segments(pages)
        body = [s for s in segs if s["origin"] == "author"]
        self.assertEqual(["كتاب الفرائض", "القول في الجد"], body[0]["path"])
        self.assertEqual("modern_addition", segs[-1]["origin"])  # D-014: الهامش ليس متن المؤلف

    def test_model_response_shapes(self):
        self.assertEqual({"page_label": "3", "body": "a\nb", "margin": ""}, shape([{"body": ["a", "b"], "page_label": 3}]))
        self.assertEqual("x", shape({"body": "x"})["body"])
        self.assertEqual("s1\ns2", shape(["s1", "s2"])["body"])


if __name__ == "__main__":
    unittest.main()
