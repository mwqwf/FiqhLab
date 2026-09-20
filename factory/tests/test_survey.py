"""مسحُ طبعةٍ مقروءة (نصفُ M2.7 الحتميّ): الإزاحةُ بالمنوال، والتخطيطُ لا يُجزم بنفيه، والمدى يُوسَّع."""
import unittest

from fiqhlab_factory import survey


def pages(n=20, off=-4, label=True, margin_ratio=0.0):
    out = []
    for leaf in range(n):
        body = "سطرٌ من المتن\n" * 20
        out.append({"leaf": leaf, "page_label": str(leaf + off) if (label and leaf + off > 0) else "",
                    "body": body, "margin": "ه" * int(len(body) * margin_ratio)})
    return out


class OffsetTest(unittest.TestCase):
    def test_mode_ignores_a_single_stray_header_number(self):
        p = pages(20, off=-4)
        p[0]["page_label"] = "٦٠٦"          # ترويسةٌ قرأها النموذجُ رقمَ صفحة
        self.assertEqual(-4, survey.offset(p)["offset"], "⛔ المتوسّطُ كان سينحرف بورقةٍ واحدة")

    def test_confidence_is_reported_so_a_weak_offset_is_visible(self):
        r = survey.offset(pages(20, off=-4))
        self.assertGreater(r["confidence"], 0.9)

    def test_no_printed_numbers_means_no_offset_invented(self):
        self.assertIsNone(survey.offset(pages(5, label=False))["offset"])


class LayoutTest(unittest.TestCase):
    def test_a_heavy_margin_proves_two_books_on_the_page(self):
        self.assertEqual("top-bottom", survey.layout(pages(margin_ratio=0.8))["layout"])

    def test_a_light_margin_does_not_disprove_it(self):
        """⛔ المزلقُ الحقيقيّ: «المغني» top-bottom وقراءتُه جرت بتعليمة الهامش فخرج هامشُه فارغاً."""
        r = survey.layout(pages(margin_ratio=0.0))
        self.assertIsNone(r["layout"], "جوابٌ واثقٌ خاطئ أسوأُ من سكوت")
        self.assertIn("لا ينفي", r["why"])


class BabTest(unittest.TestCase):
    def head(self, leaf, title, n=1):
        return {"leaf": leaf, "page_label": "", "body": f"( {title} )\n" + "متن\n" * n, "margin": ""}

    def test_range_starts_at_the_chapter_and_ends_at_the_next_book_widened_by_one(self):
        p = [self.head(0, "كتاب الصلاة"), self.head(5, "كتاب الفرائض"),
             self.head(9, "كتاب الوصايا"), self.head(12, "كتاب البيوع")]
        r = survey.bab_leaves(p, "كتاب الفرائض")
        self.assertEqual([4, 10], r["leaves"], "ورقةٌ زائدةٌ تُقرأ بلا فائدة، وناقصةٌ تبتر الباب")

    def test_an_open_range_says_so_instead_of_guessing_an_end(self):
        p = [self.head(3, "كتاب الفرائض"), self.head(8, "متن بلا عنوان كتاب")]
        r = survey.bab_leaves(p, "كتاب الفرائض")
        self.assertIn("مفتوح", r["closed_by"])

    def test_a_chapter_that_is_not_there_is_not_guessed(self):
        self.assertIsNone(survey.bab_leaves([self.head(0, "كتاب الصلاة")], "كتاب الفرائض")["leaves"])


class CandidateTest(unittest.TestCase):
    def test_title_candidate_is_only_a_candidate(self):
        p = pages(100, label=False)
        p[3]["body"] = "كتاب المهذب\nتأليف الإمام الشيرازي\nالمطبعة الكبرى"
        got = survey.title_candidates(p)
        self.assertEqual(3, got[0]["leaf"])
        self.assertIn("signals", got[0])

    def test_late_body_mention_is_not_a_title_page(self):
        p = pages(100, label=False)
        p[80]["body"] = "كتاب الفرائض من تأليف فلان"
        self.assertEqual([], survey.title_candidates(p))

    def test_toc_requires_an_index_signal_or_numbered_density(self):
        p = pages(20, label=False)
        p[2]["body"] = "فهرست\nكتاب الصلاة ١\nكتاب الفرائض ٢٥\nكتاب الوصايا ٤٠"
        p[8]["body"] = "كتاب الفرائض\nهذا متن الباب لا فهرسه"
        got = survey.toc_candidates(p, "كتاب الفرائض")
        self.assertEqual([2], [x["leaf"] for x in got])


if __name__ == "__main__":
    unittest.main()
