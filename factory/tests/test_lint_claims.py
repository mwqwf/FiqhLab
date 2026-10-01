"""الكواشف الحتميّة الثلاثة (D-134): مدوّنةٌ ومخزنٌ مصطنعان، والكواشفُ حقيقيّة — واختباراتُ طفرة لكلٍّ."""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import lint_claims as L
from fiqhlab_factory.arabic import normalize
from fiqhlab_factory.claims import Corpus


def corpus(aqwal: list[dict], question: str = "هل يرث الجد مع الإخوة؟") -> Corpus:
    """مسألةٌ واحدة وأقوالُها، كلُّ قولٍ بدعوى نشطة وموضعٍ في المغني."""
    c = Corpus()

    def put(t, e):
        c.entities[e["id"] if "id" in e else e["key"]] = e
        c.types[e["id"] if "id" in e else e["key"]] = t

    put("Masala", {"id": "masala:faraid.m1", "question_key": "text:m1.q", "status": "active", "variables": []})
    put("Text", {"id": "text:m1.q.ar", "key": "text:m1.q", "lang": "ar", "body": question})
    for i, a in enumerate(aqwal):
        qid, cid, lid = f"qawl:faraid.m1.q{i}", f"claim:c{i}", f"loc:l{i}"
        put("Locus", {"id": lid, "source_id": f"src:{a.get('source', 'al-mughni')}", "page": a.get("page", 10),
                      "excerpt": a["excerpt"], "path": []})
        put("Claim", {"id": cid, "kind": "attribution", "subject_ref": qid, "locus_ids": [lid],
                      "status": a.get("status", "active"), "extractor": {"model": "m"}})
        put("Qawl", {"id": qid, "masala_id": "masala:faraid.m1", "madhhab": a.get("madhhab", "other"),
                     "holder": a.get("holder"), "ruling": {"hukm": a.get("hukm", "THABIT"), "conditions": {"const": True}},
                     "trust": "R1", "claims": [cid]})
    return c


def store(pages: dict[int, str], src: str = "al-mughni") -> dict:
    return {(src, p): [normalize(t)] for p, t in pages.items()}


class Holders(unittest.TestCase):
    PAGE = "وقال ابن مسعود المال للأخ من الأم وبه قال شريح والحسن وعطاء وأبو ثور وأصحاب الرأي"

    def test_present_names_pass(self):
        c = corpus([{"holder": "ابن مسعود وأبو ثور وعطاء", "excerpt": "وقال ابن مسعود المال للأخ من الأم"}])
        self.assertEqual(L.holders(c, store({10: self.PAGE})), [])

    def test_absent_name_fires(self):
        """طفرة 93c29c82: «الطبري» في القائل ولا يرد في الصفحة ولا المجاورة."""
        c = corpus([{"holder": "ابن مسعود وأبو ثور والطبري", "excerpt": "وقال ابن مسعود المال للأخ من الأم"}])
        h = L.holders(c, store({10: self.PAGE}))
        self.assertEqual([x["missing"] for x in h], [["الطبري"]])
        self.assertEqual(len(L.guard(c, store({10: self.PAGE}))), 1)

    def test_collectives_are_skipped(self):
        c = corpus([{"holder": "الجمهور", "excerpt": "ع"}, {"holder": "عامة أهل العلم", "excerpt": "ع"},
                    {"holder": "أهل العراق وعامة المنزلين", "excerpt": "ع"}, {"holder": "إجماع (لا نعلم فيه خلافاً)", "excerpt": "ع"}])
        self.assertEqual(L.holders(c, store({10: "لا شيء هنا"})), [])

    def test_titles_attest_ahmad(self):
        """«أبو عبد الله» و«إمامنا» ألقابُ أحمد في المغني."""
        c = corpus([{"holder": "أحمد", "madhhab": "hanbali", "excerpt": "فذهب أبو عبد الله إلى توريث ثلاث"}])
        self.assertEqual(L.holders(c, store({10: "فذهب أبو عبد الله إلى توريث ثلاث جدات"})), [])

    def test_unnamed_madhhab_is_not_attested(self):
        """قاعدةٌ واحدة: «ففيه روايتان» و«ولنا» لا تُثبتان «أحمد» (D-021)."""
        c = corpus([{"holder": "أحمد (في إحدى الروايتين)", "madhhab": "hanbali", "excerpt": "ففيه روايتان"}])
        self.assertEqual(len(L.holders(c, store({10: "ففيه روايتان احداهما لا يرث ولنا انه عبد"}))), 1)

    def test_other_work_does_not_attest(self):
        """اسمٌ لا يرد إلا في «الشرح الكبير» (‏`other_work`) لا يُثبَت."""
        with tempfile.TemporaryDirectory() as d:
            rows = [{"page": 10, "origin": "author", "text": "وقال مالك يرث"},
                    {"page": 10, "origin": "other_work", "text": "وبه قال الأوزاعي"}]
            (Path(d) / "al-mughni.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                                     encoding="utf-8")
            s = L.load_store(Path(d))
        c = corpus([{"holder": "مالك والأوزاعي", "madhhab": "maliki", "excerpt": "وقال مالك يرث"}])
        self.assertEqual([x["missing"] for x in L.holders(c, s)], [["الاوزاعي"]])

    def test_ambiguous_name_needs_cue(self):
        """«علي» بعد التطبيع هو «على»: لا يُثبَت بحرف الجرّ، ويُثبَت بقرينة العلَم."""
        c = corpus([{"holder": "علي", "excerpt": "ع"}])
        self.assertEqual([x["weak"] for x in L.holders(c, store({10: "وعلى هذا يقسم المال على ثلاثة"}))], [["علي"]])
        self.assertEqual(L.holders(c, store({10: "وروي ذلك عن علي رضي الله عنه"})), [])

    def test_name_split_across_page_boundary(self):
        """«ابن» آخرَ الصفحة و«مسعود» أوّلَ التالية بعد ترويسة: متّصلان."""
        with tempfile.TemporaryDirectory() as d:
            rows = [{"page": 9, "origin": "author", "text": "وبه قال سائر الفقهاء الا ابن"},
                    {"page": 10, "origin": "author", "text": "١٠ تعصيب ابن الابن (المغني والشرح الكبير)\nمسعود ومن اتبعه"}]
            (Path(d) / "al-mughni.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                                     encoding="utf-8")
            s = L.load_store(Path(d))
        c = corpus([{"holder": "ابن مسعود", "excerpt": "مسعود ومن اتبعه"}])
        self.assertEqual(L.holders(c, s), [])

    def test_ocr_one_letter_is_reported_not_blocking(self):
        c = corpus([{"holder": "الزهري", "excerpt": "وروي نحو ذلك عن لزهري"}])
        h = L.holders(c, store({10: "وروي نحو ذلك عن لزهري وربيعة"}))
        self.assertEqual([x["ocr"] for x in h], [["الزهري"]])
        self.assertEqual(L.guard(c, store({10: "وروي نحو ذلك عن لزهري وربيعة"})), [])

    def test_exemption_needs_claim_and_name(self):
        """الإعفاءُ باسمٍ ودعوى: يُسكت ذلك العلَمَ وحده، ولا يُسكت علَماً آخرَ غائباً في الدعوى نفسها."""
        c = corpus([{"holder": "الأوزاعي والطبري", "excerpt": "ع"}])
        s = store({10: "وذهب الثوري والاؤزؤي"})
        self.assertEqual(len(L.guard(c, s, exempt=set())), 1)
        self.assertIn("الطبري", L.guard(c, s, exempt={("claim:c0", "الاوزاعي")})[0])
        self.assertEqual(L.guard(c, s, exempt={("claim:c0", "الاوزاعي"), ("claim:c0", "الطبري")}), [])

    def test_bare_head_does_not_attest_other_person(self):
        """«الحسن بن صالح» لا يثبته «والحسن» (البصري)؛ و«زيد بن ثابت» يثبته «وكان زيد» (علَمٌ في الجدول)."""
        c = corpus([{"holder": "الحسن بن صالح", "excerpt": "ع"}])
        self.assertEqual([x["missing"] for x in L.holders(c, store({10: "وبه قال شريح والحسن وابن سيرين"}))],
                         [["الحسن بن صالح"]])
        c = corpus([{"holder": "زيد بن ثابت", "excerpt": "ع"}])
        self.assertEqual(L.holders(c, store({10: "وكان زيد لا يورثهم"})), [])

    def test_ocr_does_not_confuse_known_names(self):
        """«ابن جرير» ≠ «ابن جبير» ولو بحرفٍ واحد."""
        c = corpus([{"holder": "ابن جرير", "excerpt": "ع"}])
        self.assertEqual([x["missing"] for x in L.holders(c, store({10: "وحكي عن سعيد ابن جبير"}))], [["ابن جرير"]])

    def test_kharaqi_matn_convention(self):
        c = corpus([{"holder": "الخرقي", "excerpt": "والخنثى المشكل يرث نصف ميراث ذكر"}])
        self.assertEqual(L.holders(c, store({10: "( مسألة ) قال ( والخنثى المشكل يرث نصف ميراث ذكر )"})), [])

    def test_retired_claims_are_ignored(self):
        c = corpus([{"holder": "الطبري", "excerpt": "ع", "status": "retired"}])
        self.assertEqual(L.holders(c, store({10: "لا شيء"})), [])


class CutExceptions(unittest.TestCase):
    def test_exception_after_excerpt_fires(self):
        """طفرة 7a6b8b8f: «في قول الجميع» ثم «إلا الثوري»."""
        c = corpus([{"holder": "قول الجميع", "hukm": "JAIZ", "excerpt": "المال بينهما في قول الجميع"}])
        r = L.cut_exceptions(c, store({10: "ابن نصفه حر المال بينهما في قول الجميع إلا الثوري قال لابن الابن الربع"}))
        self.assertEqual(len(r), 1)
        self.assertEqual(r[0]["severity"], "high")

    def test_no_exception_is_silent(self):
        c = corpus([{"holder": "الجمهور", "excerpt": "المال بينهما في قول الجمهور"}])
        self.assertEqual(L.cut_exceptions(c, store({10: "المال بينهما في قول الجمهور. وقال الثوري الربع"})), [])

    def test_min_ghayr_and_new_clause_are_silent(self):
        c = corpus([{"holder": "مالك", "excerpt": "يرثه من غير"},
                    {"holder": "الشافعي", "excerpt": "لان الاصل حياته"}])
        s = store({10: "يرثه من غير حجب. لان الاصل حياته والتقدير لا يصار اليه الا بتوقيف"})
        self.assertEqual(L.cut_exceptions(c, s), [])

    def test_exception_on_next_page(self):
        c = corpus([{"holder": "سائر الفقهاء", "excerpt": "وبه قال سائر الفقهاء"}])
        s = store({10: "وبه قال سائر الفقهاء", 11: "إلا ابن مسعود فإنه خالف"})
        self.assertEqual(len(L.cut_exceptions(c, s)), 1)

    def test_ocr_split_word_is_silent(self):
        c = corpus([{"holder": "أحمد", "excerpt": "المجتمع على توريثهما"}])
        self.assertEqual(L.cut_exceptions(c, store({10: "المجتمع على توريثهما وكان الا و زاعي"})), [])


class NonBinary(unittest.TestCase):
    def test_how_with_binary_hukm_fires(self):
        """الخرقاء: «كيف تقسم…؟» وأقوالها THABIT."""
        c = corpus([{"holder": "عثمان", "excerpt": "ع"}], question="كيف تقسم الفريضة الخرقاء (أم، أخت، وجد)؟")
        r = L.nonbinary(c)
        self.assertEqual([(x["tier"], x["hukms"]) for x in r], [("primary", ["THABIT"])])

    def test_hal_is_silent_even_after_preamble(self):
        for q in ("هل يرث الجد؟", "إذا اجتمعت خالة وبنت عم، فهل المال كله للخالة؟"):
            self.assertEqual(L.nonbinary(corpus([{"holder": "مالك", "excerpt": "ع"}], question=q)), [])

    def test_wh_after_preamble_fires(self):
        q = "إذا مات شخص وترك ابني عم، أحدهما أخ له لأمه، فكيف يقسم المال بينهما؟"
        self.assertEqual(len(L.nonbinary(corpus([{"holder": "مالك", "excerpt": "ع"}], question=q))), 1)

    def test_other_hukms_are_secondary_and_ma_hukm_is_its_own_bucket(self):
        c = corpus([{"holder": "علي", "hukm": "WAJIB", "excerpt": "ع"}], question="كيف يقسم الميراث؟")
        self.assertEqual(L.nonbinary(c)[0]["tier"], "secondary")
        c = corpus([{"holder": "مالك", "hukm": "FASID", "excerpt": "ع"}], question="ما حكم النكاح في المرض؟")
        self.assertEqual(L.nonbinary(c)[0]["tier"], "hukm")


if __name__ == "__main__":
    unittest.main()


class AuthorHolderTest(unittest.TestCase):
    """المؤلفُ نفسُه قائلٌ يُثبته كتابُه («صاحب المغني» في «ولنا»)، وعلَمٌ آخرُ معه يبقى مطلوباً في الصفحة."""

    def test_the_author_is_not_a_name_to_find_but_others_still_are(self):
        from fiqhlab_factory.lint_claims import AUTHOR
        from fiqhlab_factory.arabic import normalize
        self.assertTrue(AUTHOR.search(normalize("صاحب المغني")))
        self.assertTrue(AUTHOR.search(normalize("المؤلف")))
        self.assertFalse(AUTHOR.search(normalize("أبو بكر الصديق")))
        self.assertFalse(AUTHOR.search(normalize("صاحب أبي حنيفة")))
