"""الكواشف الحتميّة الثلاثة (D-134): مدوّنةٌ ومخزنٌ مصطنعان، والكواشفُ حقيقيّة — واختباراتُ طفرة لكلٍّ."""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import lint_claims as L
from fiqhlab_factory.arabic import normalize
from fiqhlab_factory.claims import Corpus


def corpus(aqwal: list[dict], question: str = "هل يرث الجد مع الإخوة؟", variables: dict[str, str] | None = None) -> Corpus:
    """مسألةٌ واحدة وأقوالُها، كلُّ قولٍ بدعوى نشطة وموضعٍ في المغني."""
    c = Corpus()

    def put(t, e):
        c.entities[e["id"] if "id" in e else e["key"]] = e
        c.types[e["id"] if "id" in e else e["key"]] = t

    put("Masala", {"id": "masala:faraid.m1", "question_key": "text:m1.q", "status": "active",
                   "variables": sorted(variables or {})})
    put("Text", {"id": "text:m1.q.ar", "key": "text:m1.q", "lang": "ar", "body": question})
    for vid, name in (variables or {}).items():   # متغيّراتٌ اختياريّة باسمها العربيّ (D-139)
        put("Variable", {"id": vid, "name_key": f"text:{vid}.name", "type": "bool"})
        put("Text", {"id": f"text:{vid}.name.ar", "key": f"text:{vid}.name", "lang": "ar", "body": name})
    for i, a in enumerate(aqwal):
        qid, cid, lid = f"qawl:faraid.m1.q{i}", f"claim:c{i}", f"loc:l{i}"
        put("Locus", {"id": lid, "source_id": f"src:{a.get('source', 'al-mughni')}", "page": a.get("page", 10),
                      "excerpt": a["excerpt"], "path": []})
        put("Claim", {"id": cid, "kind": "attribution", "subject_ref": qid, "locus_ids": [lid],
                      "status": a.get("status", "active"), "extractor": {"model": "m"}})
        put("Qawl", {"id": qid, "masala_id": "masala:faraid.m1", "madhhab": a.get("madhhab", "other"),
                     "holder": a.get("holder"), "ruling": {"hukm": a.get("hukm", "THABIT"),
                                                         "conditions": a.get("conditions", {"const": True})},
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
        """«ولنا» لا تُثبت «أحمد» (D-021)؛ و«ففيه روايتان» تُثبته بعُرف المغني وحده (D-158، ‏`Riwaya` أدناه)."""
        c = corpus([{"holder": "أحمد", "madhhab": "hanbali", "excerpt": "ولنا انه عبد"}])
        self.assertEqual(len(L.holders(c, store({10: "وقال مالك لا يرث. ولنا انه عبد"}))), 1)
        c = corpus([{"holder": "أحمد (في إحدى الروايتين)", "madhhab": "hanbali", "excerpt": "ففيه روايتان"}])
        self.assertEqual(L.holders(c, store({10: "ففيه روايتان احداهما لا يرث ولنا انه عبد"})), [])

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


class Riwaya(unittest.TestCase):
    """D-158: في متن المغني «ففيه روايتان/رواية/وعنه» بلا اسمٍ = روايةٌ عن أحمد — قاعدةٌ ضيّقة على نسق `_matn`."""
    # ص121 من ج7 كما في المخزن (مقطع المؤلّف)، والقولُ الحنبليّ في b118 بمقتطفه وقائله
    P121 = ("وان ماتت هي بعد ايمان لزوج ورثها في قول جميعهم إلا الشافعي رضي الله عنه ، وإن تم اللعان بينهما\n"
            "فت أحدهما قبل تفريق الحاكم بينهما ففيه روايتان\n"
            "( احداهما ، لا يتوارثان وهو قول مالك وزفر ، وروي نحو ذلك عن لزهري وربيعة والاوزاعي")
    B118 = {"holder": "رواية عن أحمد", "madhhab": "hanbali", "hukm": "MUNTAFI", "page": 121,
            "excerpt": "وإن تم اللعان بينهما فت أحدهما قبل تفريق الحاكم بينهما ففيه روايتان ( احداهما ، لا يتوارثان"}

    def fires(self, a: dict, pages: dict, src: str = "al-mughni") -> int:
        c = corpus([a])
        s = store(pages, src)
        return len(L.holders(c, s)) + len(L.guard(c, s, exempt=set()))

    def test_b118_real_case_passes(self):
        """b118: «احمد» لا يرد في ص121 ولا مجاورتيها، و«ففيه روايتان» في المقتطف بلا اسمٍ يُسند إليه."""
        self.assertEqual(self.fires(self.B118, {121: self.P121}), 0)

    def test_b118_in_the_real_store(self):
        """على المدوّنة والمخزن الحقيقيّين: لا يُعلَّم `qawl:…b118…hanbali`، ولا يتغيّر سواه بهذه القاعدة."""
        if not (L.STORE / "al-mughni.jsonl").exists():
            self.skipTest("لا مخزن")
        from fiqhlab_factory.claims import load
        c, s = load(L.ROOT / "claims"), L.load_store()
        q = "qawl:faraid.b118.tawaruth_bad_liaan_qabla_tafriq.hanbali"
        self.assertTrue(L._riwaya(s, c.entities["loc:819cb5ab9d19f0ee"]))
        self.assertNotIn(q, [h["qawl"] for h in L.holders(c, s)])

    def test_riwaya_in_the_previous_sentence(self):
        a = {"holder": "أحمد", "madhhab": "hanbali", "excerpt": "لا يرث"}
        self.assertEqual(self.fires(a, {10: "ومن أعتق بعضه ففيه روايتان. إحداهما لا يرث"}), 0)
        a = {"holder": "رواية عن أحمد", "madhhab": "hanbali", "excerpt": "يرث بقدر ما فيه من الحرية"}
        self.assertEqual(self.fires(a, {10: "وعنه رواية أخرى يرث بقدر ما فيه من الحرية"}), 0)

    def test_supp_page_with_agreeing_names_passes(self):
        """«(والرواية الثانية) يتوارثان … وهو قول أبي حنيفة» في ص122 المكمِّلة: الموافقون بعد «وهو قول» لا يُسند إليهم."""
        a = {"holder": "رواية عن أحمد", "madhhab": "hanbali", "page": 122, "source": "al-mughni-supp",
             "excerpt": "( والرواية الثانية ) يتوارثان مالم يفرق الحاكم بينهما"}
        p = {122: "( والرواية الثانية ) يتوارثان مالم يفرق الحاكم بينهما وهو قول أبي حنيفة وصاحبيه"}
        self.assertEqual(self.fires(a, p, "al-mughni-supp"), 0)

    def test_riwaya_attributed_to_another_fires(self):
        """⛔ الروايةُ مسندةٌ لغير أحمد: لا تُثبته."""
        a = {"holder": "أحمد", "madhhab": "hanbali", "excerpt": "لا يتوارثان"}
        for page in ("وعن مالك روايتان. إحداهما لا يتوارثان",
                     "وفيه رواية عن الشافعي لا يتوارثان",
                     "وقال أبو حنيفة فيه روايتان إحداهما لا يتوارثان",
                     "وقال الشافعي لا يرث، وعنه أنه لا يتوارثان"):
            self.assertEqual(self.fires(a, {10: page}), 2, page)

    def test_excerpt_naming_another_fires(self):
        a = {"holder": "أحمد", "madhhab": "hanbali", "excerpt": "وقال الشافعي لا يتوارثان"}
        self.assertEqual(self.fires(a, {10: "ففيه روايتان. وقال الشافعي لا يتوارثان"}), 2)

    def test_only_hanbali_ahmad_in_the_mughni_matn(self):
        """لا لغير الحنبليّ، ولا لعلَمٍ غير أحمد، ولا في «بداية المجتهد»، ولا في «الشرح الكبير» (‏`other_work`)."""
        self.assertEqual(self.fires(dict(self.B118, madhhab="other"), {121: self.P121}), 2)
        self.assertEqual(self.fires(dict(self.B118, holder="الخلال"), {121: self.P121}), 2)
        self.assertEqual(self.fires(dict(self.B118, source="bidayat-al-mujtahid"), {121: self.P121},
                                   "bidayat-al-mujtahid"), 2)
        with tempfile.TemporaryDirectory() as d:
            rows = [{"page": 121, "origin": "author", "text": "وقال مالك لا يرث"},
                    {"page": 121, "origin": "other_work", "text": self.P121}]
            (Path(d) / "al-mughni.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                                     encoding="utf-8")
            s = L.load_store(Path(d))
        self.assertEqual(len(L.holders(corpus([self.B118]), s)), 1)

    def test_riwaya_on_the_previous_page_is_not_enough(self):
        """الجملةُ السابقة في الصفحة نفسها وحدها (‏«ففيه روايتان» آخرَ ص120 لا تُثبت مقتطفاً أوّلَ ص121)."""
        a = {"holder": "أحمد", "madhhab": "hanbali", "page": 121, "excerpt": "إحداهما لا يتوارثان"}
        self.assertEqual(self.fires(a, {120: "ففيه روايتان", 121: "إحداهما لا يتوارثان"}), 2)


class SharhHolder(unittest.TestCase):
    """«الشرح الكبير» (D-148) في `SOURCES`: قائلُ دعواه يُثبَت من نصّ الشرح المعروض في موضعه — كان غائباً فتخطّى
    `guard` دعاواه كلَّها صامتاً («لا نصَّ للورقة»)، وعُرفُ «روايتان/وعنه» فيه عُرفُ المغني (D-158)."""
    SRC = "al-sharh-al-kabir"

    def test_sharh_store_is_read(self):
        self.assertIn(self.SRC, L.SOURCES)
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / f"{self.SRC}.jsonl").write_text(json.dumps(
                {"page": 27, "origin": "author", "path": [], "text": "لم يتوارثا وهو قول مالك وزفر"},
                ensure_ascii=False) + "\n", encoding="utf-8")
            s = L.load_store(Path(d))
        self.assertEqual(s[(self.SRC, 27)], [normalize("لم يتوارثا وهو قول مالك وزفر")])
        ok = corpus([{"holder": "مالك وزفر", "source": self.SRC, "page": 27, "excerpt": "لم يتوارثا"}])
        self.assertEqual(L.holders(ok, s) + L.guard(ok, s, exempt=set()), [])
        bad = corpus([{"holder": "مالك والطبري", "source": self.SRC, "page": 27, "excerpt": "لم يتوارثا"}])
        self.assertEqual([h["missing"] for h in L.holders(bad, s)], [["الطبري"]])
        self.assertEqual(len(L.guard(bad, s, exempt=set())), 1)

    def test_unread_source_is_not_skipped_silently(self):
        """⛔ مصدرٌ له مخزنٌ في `store/` لا يقرؤه الحارس يُسقط البناء بسطرٍ صريح — لا يُتخطّى كما تُخطّي الشرحُ من قبل؛
        ومصدرٌ بلا مخزنٍ أصلاً (مدوّنةُ اختبار) يبقى «لا نصَّ فلا حكم» كما كان."""
        c = corpus([{"holder": "مالك", "source": "kitab-majhul", "page": 5, "excerpt": "لا يرث"}])
        old = L.STORE
        try:
            with tempfile.TemporaryDirectory() as d:
                L.STORE = Path(d)
                self.assertEqual(L.guard(c, {}, exempt=set()), [])
                (Path(d) / "kitab-majhul.jsonl").write_text("", encoding="utf-8")
                g = L.guard(c, {}, exempt=set())
        finally:
            L.STORE = old
        self.assertEqual(len(g), 1)
        self.assertIn("ليس في `lint_claims.SOURCES`", g[0])

    def test_riwaya_convention_holds_in_the_sharh(self):
        """ص117 من الشرح: «ففيه روايتان ( احداهما ) هو بينهما بالسوية» بلا اسم ⇐ روايتا أحمد؛ والمسندةُ لغيره لا تُثبته."""
        a = {"holder": "رواية عن أحمد", "madhhab": "hanbali", "source": self.SRC, "page": 117,
             "excerpt": "( احداهما ) هو بينهما بالسوية ايضا"}
        page = "وان كان من اب او من ابوين ففيه روايتان ( احداهما ) هو بينهما بالسوية ايضا"
        c, s = corpus([a]), store({117: page}, self.SRC)
        self.assertEqual(L.holders(c, s) + L.guard(c, s, exempt=set()), [])
        s2 = store({117: "وقال أبو حنيفة فيه روايتان ( احداهما ) هو بينهما بالسوية ايضا"}, self.SRC)
        self.assertEqual(len(L.guard(c, s2, exempt=set())), 1)

    def test_every_sharh_locus_page_has_text(self):
        """على المدوّنة والمخزن الحقيقيّين: لا موضعَ للشرح بلا نصٍّ يقرؤه الحارس (فلا تخطّيَ صامتاً)."""
        if not (L.STORE / f"{self.SRC}.jsonl").exists():
            self.skipTest("لا مخزن")
        from fiqhlab_factory.claims import load
        c, s = load(L.ROOT / "claims"), L.load_store()
        loci = [x for x in c.of("Locus") if x["source_id"] == f"src:{self.SRC}"]
        self.assertTrue(loci)
        self.assertEqual([x["id"] for x in loci if not L._page(s, self.SRC, x["page"]).strip()], [])


class HolderQualifiers(unittest.TestCase):
    """قيودٌ في حقل القائل كانت تُقرأ أعلاماً فتُعلَّم غائبةً (عطبُ قراءةٍ للقائل في الحارس، لا غيابٌ في الصفحة)."""

    def test_qualifiers_are_not_names(self):
        for holder, names in (("أحمد بن حنبل (المذهب)", ["احمد بن حنبل"]),
                              ("أحمد (على توجيه أبي بكر)", ["احمد", "ابي بكر"]),
                              ("أحمد (توجيه أبي بكر)", ["احمد", "ابي بكر"]),
                              ("ابن عباس والمعزو لمعاذ", ["ابن عباس", "معاذ"]),
                              ("مالك وزفر وفي إحدى الروايات", ["مالك", "زفر"]),
                              ("في رواية عن أحمد", ["احمد"]),
                              ("في إحدى الروايتين عن أحمد", ["احمد"])):
            self.assertEqual(L.split_holder(holder), names, holder)

    def test_the_named_person_is_still_required(self):
        """⛔ نزعُ القيد لا يُعفي العلَمَ بعده: «(على توجيه أبي بكر)» يطلب «أبا بكر»، و«المعزو لمعاذ» يطلب «معاذ»."""
        c = corpus([{"holder": "أحمد (على توجيه أبي بكر)", "excerpt": "يقرع بينهما"}])
        self.assertEqual([h["missing"] for h in L.holders(c, store({10: "قال أحمد يقرع بينهما"}))], [["ابي بكر"]])
        c = corpus([{"holder": "ابن عباس والمعزو لمعاذ", "excerpt": "لا يحجب الأم"}])
        self.assertEqual([h["missing"] for h in L.holders(c, store({10: "وقال ابن عباس لا يحجب الأم"}))], [["معاذ"]])

    def test_bare_madhhab_still_fires(self):
        """«المذهب» قائلاً وحدَه (لا قيداً بين قوسين) لا يُثبت علَماً كما كان — يُعلَّم ويُصنَّف باليد."""
        self.assertEqual(L.split_holder("المذهب / عن علي رضي الله عنه")[0], "المذهب")
        c = corpus([{"holder": "المذهب", "madhhab": "hanbali", "excerpt": "أخرجت بالقرعة"}])
        self.assertEqual(len(L.guard(c, store({10: "ولنا أخرجت بالقرعة"}), exempt=set())), 1)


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


# ═══════════════════ D-137: الكواشف الثلاثة الجديدة (المعيار: qa/audits/D137_criterion.md) ═══════════════════


class HukmClass(unittest.TestCase):
    Q = "هل يمنع القتل الذي لا إثم فيه ولا ضمان (كالقتل قصاصاً) من الإرث؟"

    def test_classes_use_only_real_hukms(self):
        """لا رمزَ مخترَع: كلُّ رمزٍ مسموحٍ في الجدول من `extract.HUKMS`."""
        from fiqhlab_factory.extract import HUKMS
        for cls, (_verbs, allowed) in L.VERB_CLASSES.items():
            self.assertLessEqual(set(allowed), set(HUKMS), cls)

    def test_f78bc96_mutation_fires_and_guard_blocks(self):
        """طفرة f78bc96: «هل يمنع…؟» برمز JAIZ (قصداً لـ«يرث») يُطلق ويُسقط الحارس؛ وTHABIT/MUNTAFI/MANI لا."""
        c = corpus([{"holder": "أبو حنيفة وصاحباه", "hukm": "JAIZ",
                     "excerpt": "وقال أبو حنيفة وصاحباه كل قتل لامأثم فيه لا يمنع الميراث"}], question=self.Q)
        r = L.hukm_class(c)["hits"]
        self.assertEqual([(x["verb"], x["class"], x["hukm"]) for x in r], [("يمنع", "mani", "JAIZ")])
        self.assertEqual(len(L.hukm_class_guard(c, exempt=set())), 1)
        self.assertEqual(L.hukm_class_guard(c, exempt={"claim:c0"}), [])
        for h in ("THABIT", "MUNTAFI", "MANI"):
            c = corpus([{"holder": "أبو حنيفة", "hukm": h, "excerpt": "ع"}], question=self.Q)
            self.assertEqual(L.hukm_class_guard(c, exempt=set()), [], h)

    def test_verb_after_preamble_and_nominal_questions(self):
        self.assertEqual(L.question_class("إذا مات رجل وترك جداً وإخوة، فهل يرث الجد؟"), ("irth", "يرث"))
        self.assertEqual(L.question_class("هل يُحجب الأخ بالجد؟"), ("mani", "يحجب"))
        self.assertEqual(L.question_class("هل لبنت الابن السدس؟"), (None, "لبنت"))
        self.assertEqual(L.question_class("كيف يقسم المال؟"), (None, "<بلا هل>"))

    def test_mani_on_yarith_fires_and_census_counts_unclassified(self):
        c = corpus([{"holder": "أهل العلم", "hukm": "MANI", "excerpt": "ع"}], question="هل يرث القاتل عمداً؟")
        self.assertEqual(len(L.hukm_class(c)["hits"]), 1)
        c = corpus([{"holder": "مالك", "hukm": "JAIZ", "excerpt": "ع"}], question="هل يقدم الرد على بيت المال؟")
        r = L.hukm_class(c)
        self.assertEqual((r["hits"], r["census"]["unclassified"]), ([], {"يقدم": 1}))

    def test_held_masala_does_not_block_the_build(self):
        c = corpus([{"holder": "أبو حنيفة", "hukm": "JAIZ", "excerpt": "ع"}], question=self.Q)
        c.entities["masala:faraid.m1"]["tags"] = ["value_question:held"]
        self.assertEqual(L.hukm_class_guard(c, exempt=set()), [])


class HukmClassD140(unittest.TestCase):
    """ملحقُ D-140 (‏`qa/audits/D140_criterion.md`): طفراتُ e606 وb304 وb206 من `faraid.v5`."""
    JADD = "إذا عتق الجد وكان الأب عبداً، هل يجر الجد ولاء أحفاده لمواليه؟"
    MAFQUD = "هل يختص الإرث من المفقود بمن كان حياً من ورثته يوم قسمة ماله دون من مات قبل ذلك؟"

    def hits(self, hukm: str, question: str) -> list[dict]:
        return L.hukm_class(corpus([{"holder": "مالك", "hukm": hukm, "excerpt": "ع"}], question=question))["hits"]

    def test_e606_sabab_on_yajurr_fires_and_guard_blocks(self):
        """طفرة e606fee7: «مالك: SABAB» على «هل يجرّ الجدّ ولاء أحفاده؟» — ومعها أقوال SABAB الأربعة في b304."""
        c = corpus([{"holder": "مالك", "hukm": "SABAB",
                     "excerpt": "وذهب مالك الى أن الجد يجر ولاء حفدته اذا كان أبوهم عبداً الا أن يعتق الاب"}],
                    question=self.JADD)
        r = L.hukm_class(c)["hits"]
        self.assertEqual([(x["rule"], x["verb"], x["class"], x["hukm"]) for x in r],
                         [("forbidden", "يجر", "thubut", "SABAB")])
        g = L.hukm_class_guard(c, exempt=set())
        self.assertEqual(len(g), 1)
        self.assertIn("SABAB", g[0])
        self.assertEqual(L.hukm_class_guard(c, exempt={"claim:c0"}), [])

    def test_b304_mani_on_yajurr_fires(self):
        """قولا MANI في مسألتي b304 («الكوفيون»، «عطاء وجماعة»): MANI جوابُ المنع وحده."""
        q = "إذا عتق العبد وكان بنوه قد ثبت ولاؤهم لموالي أمهم المعتقة قبله، هل يجر عتق الأب ولاء بنيه إلى مواليه؟"
        for question in (self.JADD, q):
            self.assertEqual([(x["rule"], x["hukm"]) for x in self.hits("MANI", question)], [("forbidden", "MANI")])

    def test_b206_shart_on_yakhtass_fires(self):
        """قولُ SHART في b206 («هل يختصّ الإرث من المفقود…؟»)."""
        self.assertEqual([(x["rule"], x["verb"], x["hukm"]) for x in self.hits("SHART", self.MAFQUD)],
                         [("forbidden", "يختص", "SHART")])

    def test_sabab_fires_without_any_class(self):
        """(أ) بلا شرط صنف: فعلٌ خارج الجدول، أو اسمٌ بعد «هل»، والحارسُ يكتب سطره بلا صنف."""
        for question in ("هل يقدم الرد على بيت المال؟", "هل لبنت الابن السدس؟"):
            r = self.hits("SABAB", question)
            self.assertEqual([(x["rule"], x["class"]) for x in r], [("forbidden", None)], question)
            c = corpus([{"holder": "مالك", "hukm": "SHART", "excerpt": "ع"}], question=question)
            self.assertEqual(len(L.hukm_class_guard(c, exempt=set())), 1)

    def test_mani_outside_mani_verbs_fires_but_not_on_hajb(self):
        """(ج) MANI على «هل يبطل» و«هل يقدم» يطلق، وعلى «هل يحجب/يسقط/يمنع» لا."""
        self.assertEqual(len(self.hits("MANI", "هل يبطل الإقرار بالوارث؟")), 1)
        self.assertEqual(len(self.hits("MANI", "هل يقدم الرد على بيت المال؟")), 1)
        for v in ("يحجب الجد الإخوة", "يسقط الجد بني الإخوة", "يمنع القتل الميراث"):
            self.assertEqual(self.hits("MANI", f"هل {v}؟"), [], v)

    def test_thabit_muntafi_answer_the_new_verbs(self):
        """(ب) THABIT/MUNTAFI على أفعال الثبوت صامتان، وJAIZ عليها يطلق بقاعدة الصنف."""
        for question in (self.JADD, self.MAFQUD, "هل يثبت النسب بإقرار الوارث الواحد؟", "هل يملك العبد؟"):
            for h in ("THABIT", "MUNTAFI"):
                self.assertEqual(self.hits(h, question), [], (question, h))
            self.assertEqual([x["rule"] for x in self.hits("JAIZ", question)], ["class"], question)

    def test_sabab_without_hal_is_counted_not_fired(self):
        c = corpus([{"holder": "مالك", "hukm": "SABAB", "excerpt": "ع"}], question="ما حكم جر الولاء؟")
        r = L.hukm_class(c)
        self.assertEqual((r["hits"], r["census"]["sabab_shart_no_hal"]), ([], 1))

    def test_new_verbs_are_classified(self):
        for v in ("يجر", "يختص", "يملك", "يثبت", "يلحق", "ياخذ", "ينتقل"):
            self.assertEqual(L.question_class(f"هل {v} الجد؟"), ("thubut", v))
        self.assertEqual(L.question_class("هل يستحقون الباقي؟"), ("irth", "يستحقون"))
        self.assertEqual(L.question_class("هل يشارك ولد الأم الأشقاء؟"), (None, "يشارك"))


class UnsupportedQualifiers(unittest.TestCase):
    EX = "ونقل أبو طالب فيمن أسلم بعد الموت لا يرث قد وجبت المواريث لأهلها"
    PAGE = "وبه قال الحسن ، " + EX + " ، وهذا المشهور عن علي رضي الله عنه وبه قال سعيد بن المسيب"

    def hits(self, holder, page, excerpt=None, rank="unknown"):
        c = corpus([{"holder": holder, "excerpt": excerpt or self.EX}])
        c.entities["qawl:faraid.m1.q0"]["rank_in_madhhab"] = rank
        return L.unsupported_qualifiers(c, store({10: page}), exempt=set())

    def test_f5b9f64a_mutation_fires(self):
        """طفرة f5b9f64a: «المشهور» في الصفحة بعد «،» ويصف علياً — لا يسند «أبو طالب عن أحمد (المشهور)»."""
        r = self.hits("أبو طالب عن أحمد (المشهور)", self.PAGE)["hits"]
        self.assertEqual([(x["claim"], x["missing"]) for x in r], [("claim:c0", ["mashhur"])])

    def test_attribution_rule_holds_without_the_comma(self):
        """بلا «،» يقف «وهذا» النافذةَ؛ وإن دخل «المشهور عن علي» المقتطفَ نفسَه فـ«عن علي» يمنعه سنداً."""
        self.assertEqual(len(self.hits("أبو طالب عن أحمد (المشهور)", self.PAGE.replace(" ، وهذا", " وهذا"))["hits"]), 1)
        ex = self.EX + " ، وهذا المشهور عن علي"
        self.assertEqual(len(self.hits("أبو طالب عن أحمد (المشهور)", self.PAGE, excerpt=ex)["hits"]), 1)

    def test_supported_in_the_excerpt_sentence_is_silent(self):
        ex = "والمشهور عنه أنه لا يرث"
        self.assertEqual(self.hits("أحمد (المشهور)", "وفيه روايتان . " + ex + " لان المواريث وجبت", excerpt=ex)["hits"], [])
        ex = "وهو المشهور عن احمد"
        self.assertEqual(self.hits("أحمد (المشهور)", "لا يرث " + ex, excerpt=ex)["hits"], [])

    def test_riwaya_rank_needs_riwaya_words(self):
        """«ففيه روايتان ( إحداهما )» قبل المقتطف سندٌ له، و«وعن أحمد ما يدل» اصطلاحُ الرواية الأخرى؛ والإطلاقُ بلا رواية."""
        ex = "لا يقسم ماله حتى يتيقن موته"
        self.assertEqual(self.hits("أحمد", "ولم يعلم خبره ففيه روايتان ( احداهما ) " + ex, excerpt=ex, rank="riwaya")["hits"], [])
        ex = "وعن احمد ما يدل على انه لورثته من المسلمين"
        self.assertEqual(self.hits("أحمد (في رواية أخرى)", "قال القاضي . " + ex, excerpt=ex)["hits"], [])
        ex = "وبه قال شريح وعطاء وابن سيرين واحمد"
        self.assertEqual(len(self.hits("أحمد (ظاهر مذهبه)", ex + " وهو قول الفقهاء", excerpt=ex, rank="riwaya")["hits"]), 2)

    def test_exemption_by_claim_with_reason(self):
        c = corpus([{"holder": "أبو طالب عن أحمد (المشهور)", "excerpt": self.EX}])
        r = L.unsupported_qualifiers(c, store({10: self.PAGE}), exempt={"claim:c0"})
        self.assertEqual((r["hits"], r["census"]["exempt"]), ([], 1))

    def test_non_descriptive_parens_are_counted_not_checked(self):
        r = self.hits("مالك (ومعه زيد والشافعي)", self.PAGE)
        self.assertEqual((r["hits"], r["census"]["non_descriptive"]), ([], 1))


class ExceptionConflicts(unittest.TestCase):
    MAJ = "فاتفق الجميع على التسوية بين ذكرهم وأنثاهم إلا الثوري ومن أمات السبب"
    EXC = "إلا الثوري فإنه يجعل للذكر من ولد الأم مثل حظ الأنثيين"

    def run_(self, h_maj, h_exc, page=None, exc=None):
        c = corpus([{"holder": "الجميع إلا الثوري ومن أمات السبب", "hukm": h_maj, "excerpt": self.MAJ},
                    {"holder": "الثوري ومن أمات السبب", "hukm": h_exc, "excerpt": exc or self.EXC}],
                   question="هل يُسوّى بين الذكر والأنثى من ولد الأم؟")
        return L.exception_conflicts(c, store({10: page or (self.MAJ + " ، " + self.EXC + " فتصح عنده من اثني عشر")}))

    def test_05945a76_mutation_fires_both_rules(self):
        """طفرة 05945a76: المستثنى «الثوري» برمز «الجميع» نفسه — (أ) من القائل، و(ب) من المقتطف، والمشتبه قولُ الثوري."""
        r = self.run_("JAIZ", "JAIZ")
        self.assertEqual(sorted(x["rule"] for x in r), ["a", "b"])
        self.assertEqual({x["suspect"] for x in r}, {"qawl:faraid.m1.q1"})

    def test_opposite_codes_are_silent(self):
        self.assertEqual(self.run_("JAIZ", "LA_YAJUZ"), [])

    def test_co_cited_excerpt_is_a_partner_not_the_excepted_from(self):
        """تعديل 1: قائلان على المقتطف نفسه («إلا ابن مسعود ومن وافقه… وبه قال أبو ثور وداود») شريكان في الاستثناء."""
        ex = "إلا ابن مسعود ومن وافقه فإنهم يحجبون الأم والزوجين وبه قال أبو ثور وداود"
        c = corpus([{"holder": "عامة أهل العلم", "hukm": "LA_YAJUZ", "excerpt": "فهذا لا يحجب غيره في قول عامة أهل العلم"},
                    {"holder": "ابن مسعود وأبو ثور", "hukm": "JAIZ", "excerpt": ex},
                    {"holder": "داود", "hukm": "JAIZ", "excerpt": ex}], question="هل يحجب الممنوع غيره؟")
        self.assertEqual(L.exception_conflicts(c, store({10: "فهذا لا يحجب غيره في قول عامة أهل العلم " + ex})), [])

    def test_illa_anna_is_contrast_not_exception(self):
        ex = "إلا أن مذهب أحمد لا يورث أكثر من ثلاث جدات"
        c = corpus([{"holder": "الخرقي", "hukm": "THABIT", "excerpt": "ويحتمل قول الخرقي توريثهن وإن كثرن"},
                    {"holder": "أحمد", "hukm": "THABIT", "excerpt": ex}], question="هل يرث أكثر من ثلاث جدات؟")
        self.assertEqual(L.exception_conflicts(c, store({10: "ويحتمل قول الخرقي توريثهن وإن كثرن " + ex})), [])


class RiwayaHeadTest(unittest.TestCase):
    """«رواية أبي طالب» قائلُه أبو طالب: «رواية» قيدٌ يُنزع لا جزءٌ من العلَم."""

    def test_riwaya_prefix_is_stripped(self):
        from fiqhlab_factory.lint_claims import split_holder
        from fiqhlab_factory.arabic import normalize
        self.assertEqual([normalize("أبي طالب")], split_holder(normalize("رواية أبي طالب")))


class SplitRulings(unittest.TestCase):
    """الحكمُ المفصَّل (D-139): النصّ يفصّل والقولُ مطلقٌ أو مقيَّدٌ بغير متغيّر التفصيل."""
    EX = ("وقال أبو حنيفة إن كان الدفع بحكم حاكم دفع إلى الثاني نصف ما بقي في يده لأن حكم الحاكم كالأخذ منه كرهاً ، "
          "وإن دفعه بغير حاكم دفع إلى الثاني ثلث جميع المال")
    Q = "إذا أقر الابن بأخ ثم أقر بآخر وأنكره الأول، فهل يلزم المقر ضمان حق الثاني؟"
    DENIED = {"var:m1.denied": "إنكار المقر به الأول للمقر به الثاني"}
    HAKIM = {"var:m1.hakim": "الدفع بحكم حاكم"}

    def run_on(self, conditions, variables, excerpt=None, page=None):
        c = corpus([{"holder": "أبو حنيفة", "hukm": "WAJIB", "excerpt": excerpt or self.EX, "conditions": conditions}],
                   question=self.Q, variables=variables)
        return c, store({10: page or ("فصل " + self.EX + ". ولنا أنه أقر بما يجب عليه")})

    def test_2e59690b_mutation_fires_and_guard_blocks(self):
        """طفرة الهدف: قيدٌ على «إنكار الأول» والنصّ يفصّل بالحاكم ⇐ other_var بلا متغيّر تفصيل ⇐ hold."""
        c, s = self.run_on({"var": "var:m1.denied", "op": "eq", "value": True}, self.DENIED)
        h = L.split_rulings(c, s)["hits"]
        self.assertEqual([(x["rule"], x["split_var"]) for x in h], [("other_var", None)])
        self.assertIn("shart", h[0]["markers"])
        self.assertIn("bi_ghayr", h[0]["markers"])
        g = L.split_rulings_guard(c, s, exempt=set())
        self.assertEqual(len(g), 1)
        self.assertIn("curate hold", g[0])

    def test_const_fires_and_points_to_existing_split_var(self):
        c, s = self.run_on({"const": True}, {**self.DENIED, **self.HAKIM})
        h = L.split_rulings(c, s)["hits"]
        self.assertEqual([(x["rule"], x["split_var"]) for x in h], [("const", "var:m1.hakim")])

    def test_condition_on_the_split_variable_is_silent(self):
        c, s = self.run_on({"var": "var:m1.hakim", "op": "eq", "value": True}, {**self.DENIED, **self.HAKIM})
        r = L.split_rulings(c, s)
        self.assertEqual((r["hits"], r["census"]["by_rule"]["split_var"]), ([], 1))

    def test_no_marker_is_silent(self):
        ex = "وقال أبو حنيفة يدفع إلى الثاني نصف ما بقي في يده"
        c, s = self.run_on({"const": True}, {}, excerpt=ex, page="فصل " + ex + ". ولنا أنه أقر")
        self.assertEqual(L.split_rulings(c, s)["hits"], [])

    def test_second_branch_beyond_the_comma_is_seen(self):
        """المقتطفُ مبتورٌ قبل الفرع الثاني: «،» لا تقطع النافذة فيُرى «وإن دفعه بغير حاكم»."""
        ex = "وقال أبو حنيفة إن كان الدفع بحكم حاكم دفع إلى الثاني نصف ما بقي في يده"
        c, s = self.run_on({"const": True}, {}, excerpt=ex,
                           page="فصل " + ex + " ، وإن دفعه بغير حاكم دفع إلى الثاني ثلث جميع المال. ولنا")
        self.assertEqual([x["where"] for x in L.split_rulings(c, s)["hits"]], ["context"])

    def test_split_after_a_hard_boundary_does_not_touch(self):
        """تفصيلٌ في جملةٍ تالية بعد «.» لا يخصّ المقتطف."""
        ex = "وقال أبو حنيفة يدفع إلى الثاني نصف ما بقي"
        c, s = self.run_on({"const": True}, {}, excerpt=ex,
                           page="فصل " + ex + ". فإن كان الدفع بحكم حاكم فكذا وإن دفعه بغير حاكم فكذا")
        self.assertEqual(L.split_rulings(c, s)["hits"], [])

    def test_wa_in_lam_and_otherwise_markers(self):
        toks = normalize("فإن لاعنت لم ترث وإن لم تلاعن ورثت").split()
        self.assertIn("shart_lam", [m["kind"] for m in L.split_markers(toks)])
        toks = normalize("فإن كان عالماً بذلك فلا شيء له وإلا رجع عليه").split()
        self.assertIn("shart", [m["kind"] for m in L.split_markers(toks)])
        toks = normalize("في حال الحياة يرث وفي حال الموت لا يرث").split()
        self.assertIn("hal", [m["kind"] for m in L.split_markers(toks)])
        toks = normalize("إن الأخ يرث وأن الجد يحجبه").split()
        self.assertEqual(L.split_markers(toks), [], "«إنّ/أنّ» المجرّدة ليست شرطاً")

    def test_exemption_and_held_masala_silence_the_guard(self):
        c, s = self.run_on({"const": True}, {})
        self.assertEqual(L.split_rulings_guard(c, s, exempt={"claim:c0"}), [])
        c.entities["masala:faraid.m1"]["tags"] = ["value_question:held"]
        self.assertEqual(L.split_rulings_guard(c, s, exempt=set()), [])


def _put(c: Corpus, t: str, e: dict) -> None:
    c.entities[e["id"]] = e
    c.types[e["id"]] = t


def _jawab(c: Corpus, qid: str, values: dict[str, str], pick: str, vid: str = "var:m1.jawab") -> None:
    """متغيّرُ جوابٍ معدود (D-147) بنصوص قيمه، ويقرأ القولُ قيمةً منه في ‏`ruling.value`."""
    _put(c, "Variable", {"id": vid, "name_key": f"text:{vid}.name", "type": "enum", "values": sorted(values),
                         "role": "jawab"})
    for v, body in values.items():
        _put(c, "Text", {"id": f"text:{vid}.name.value.{v}.ar", "key": f"text:{vid}.name.value.{v}", "lang": "ar",
                         "body": body})
    c.entities[qid]["ruling"]["value"] = {"var": vid, "value": pick}


class SplitByValue(unittest.TestCase):
    """D-169 (أ): التفصيلُ مستوفىً بقيمة الجواب إن كان نصُّ القيمة نفسُه شطرين يردان في رأسَي فرعي النصّ."""
    EX = SplitRulings.EX

    def run_on(self, values, pick, excerpt=None, page=None):
        c = corpus([{"holder": "أبو حنيفة", "hukm": "WAJIB", "excerpt": excerpt or self.EX}], question=SplitRulings.Q)
        _jawab(c, "qawl:faraid.m1.q0", values, pick)
        return L.split_rulings(c, store({10: page or ("فصل " + (excerpt or self.EX) + ". ولنا أنه أقر")}))

    def test_value_spelling_both_branches_is_silent(self):
        r = self.run_on({"tafsil": "إن كان الدفع بحكم حاكم دفع إلى الثاني نصف ما بقي في يده، "
                                   "وإن دفعه بغير حاكم دفع إليه ثلث جميع المال", "la": "لا يلزمه شيء"}, "tafsil")
        self.assertEqual(r["hits"], [])
        self.assertEqual((r["census"]["by_rule"]["jawab_value"], r["census"]["jawab_value_ids"]), (1, ["claim:c0"]))

    def test_opaque_label_value_still_fires(self):
        """طفرة b154 (أهل العراق): القيمةُ عنوانٌ مبهم «تفصيل أبي حنيفة» — لا شطرَ فيه يقرؤه المستخدم."""
        r = self.run_on({"tafsil": "تفصيل أبي حنيفة", "la": "لا يلزمه شيء"}, "tafsil")
        self.assertEqual([x["claim"] for x in r["hits"]], ["claim:c0"])

    def test_value_with_one_branch_only_still_fires(self):
        """قيمةٌ تحمل حالةً واحدة («نصف ما بقي») بلا شرط ⇐ حكمٌ واحدٌ لحالين."""
        r = self.run_on({"nisf": "يدفع إلى الثاني نصف ما بقي في يده", "la": "لا يلزمه شيء"}, "nisf")
        self.assertEqual(len(r["hits"]), 1)

    def test_value_conditional_on_other_words_still_fires(self):
        """قيمةٌ شرطيّةٌ بشطرين لكنّ ألفاظَها لا تمسّ رأسَي فرعي النصّ ⇐ ليست هي التفصيل."""
        r = self.run_on({"x": "إن كان وارثاً أخذ النصف وإن لم يكن وارثاً فلا شيء له", "la": "لا يلزمه شيء"}, "x")
        self.assertEqual(len(r["hits"]), 1)

    def test_negative_second_branch_value_b304(self):
        """صورة b304 (السائبة): «له أن يجعل ولاءه حيث شاء وإن لم يوالِ أحداً كان ولاؤه للمسلمين» والقيمةُ بلفظها."""
        ex = "وقالت طائفة له أن يجعل ولاءه حيث شاء وإن لم يوال أحداً كان ولاؤه للمسلمين وبه قال الليث"
        r = self.run_on({"haythu": "يجعل ولاءه حيث شاء، فإن لم يوالِ أحداً كان ولاؤه للمسلمين",
                         "muslimin": "للمسلمين"}, "haythu", excerpt=ex)
        self.assertEqual(r["hits"], [])

    def test_value_on_non_jawab_var_is_ignored(self):
        c = corpus([{"holder": "أبو حنيفة", "hukm": "WAJIB", "excerpt": self.EX}], question=SplitRulings.Q)
        _jawab(c, "qawl:faraid.m1.q0", {"t": "إن كان الدفع بحكم حاكم دفع نصف ما بقي، وإن دفعه بغير حاكم دفع ثلث المال"},
               "t")
        c.entities["var:m1.jawab"]["role"] = "fact"
        self.assertEqual(len(L.split_rulings(c, store({10: "فصل " + self.EX + ". ولنا"}))["hits"]), 1)

    def test_value_spells_split_unit(self):
        toks = normalize("فإن كان عالماً بذلك فلا شيء له وإلا رجع عليه").split()
        mks = L.split_markers(toks)
        self.assertTrue(L.value_spells_split(normalize("إن كان عالماً فلا شيء له، وإلا رجع عليه"), mks))
        self.assertFalse(L.value_spells_split(normalize("رجع عليه"), mks))
        self.assertFalse(L.value_spells_split(normalize("إن كان عالماً فلا شيء له"), []))


class SplitByShard(unittest.TestCase):
    """D-169 (ب): المسألةُ شقٌّ من قسمة (‏`split_from:`/`split_into:`) وفي الشقّ الآخر قولُ القائل نفسِه على الصفحة
    نفسِها تمسّه علامةُ التفصيل نفسُها من موضعٍ آخر ⇐ التفصيلُ هو الفرقُ بين الشقّين."""
    PAGE = ("والرواية الثانية أنه إذا ملك ما يؤدي فقد صار حراً يرث ويورث فإذا مات له من يرثه ورث وإن مات أدي بقية "
            "كتابته والباقي لورثته. ولنا ما روى أبو داود")
    EX_A = "والرواية الثانية أنه إذا ملك ما يؤدي فقد صار حراً يرث ويورث فإذا مات له من يرثه ورث"
    EX_B = "والرواية الثانية أنه إذا ملك ما يؤدي فقد صار حراً يرث ويورث فإذا مات له من يرثه ورث وإن مات أدي بقية كتابته"

    def build(self, ex_b=None, same_locus=False, holder_b="أحمد", sibling=True, retired=False):
        c = Corpus()
        _put(c, "Masala", {"id": "masala:faraid.p", "status": "retired",
                           "tags": ["split_into:masala:faraid.a", "split_into:masala:faraid.b", "value_question:held"]})
        for m, ex, h in (("a", self.EX_A, "أحمد"), ("b", ex_b or self.EX_B, holder_b)):
            if m == "b" and not sibling:
                continue
            _put(c, "Masala", {"id": f"masala:faraid.{m}", "status": "retired" if (m == "b" and retired) else "active",
                               "tags": ["split_from:masala:faraid.p"], "variables": []})
            lid = "loc:a" if same_locus else f"loc:{m}"
            _put(c, "Locus", {"id": lid, "source_id": "src:al-mughni", "page": 10,
                              "excerpt": self.EX_A if same_locus else ex, "path": []})
            _put(c, "Claim", {"id": f"claim:{m}", "kind": "attribution", "subject_ref": f"qawl:faraid.{m}.q",
                              "locus_ids": [lid], "status": "active", "extractor": {"model": "m"}})
            _put(c, "Qawl", {"id": f"qawl:faraid.{m}.q", "masala_id": f"masala:faraid.{m}", "madhhab": "hanbali",
                             "holder": h, "ruling": {"hukm": "THABIT", "conditions": {"const": True}},
                             "trust": "R1", "claims": [f"claim:{m}"]})
        return L.split_rulings(c, store({10: self.PAGE}))

    def test_two_shards_carry_the_two_cases_b130(self):
        r = self.build()
        self.assertEqual(r["hits"], [])
        self.assertEqual(sorted(r["census"]["split_shard_ids"]), ["claim:a", "claim:b"])
        self.assertEqual(r["census"]["by_rule"]["const"], 0)

    def test_sibling_missing_or_retired_still_fires(self):
        """الشقُّ الآخر محجوبٌ (خارج مدوّنة الحزمة) أو متقاعد ⇐ لا يحمل حالتَه ⇐ ينطق."""
        self.assertEqual([x["claim"] for x in self.build(sibling=False)["hits"]], ["claim:a"])
        self.assertIn("claim:a", [x["claim"] for x in self.build(retired=True)["hits"]])

    def test_other_holder_in_sibling_still_fires(self):
        self.assertEqual(len(self.build(holder_b="الشافعي")["hits"]), 2)

    def test_one_locus_copied_into_both_shards_still_fires(self):
        """موضعٌ واحدٌ منسوخٌ في الشقّين: لا دليلَ أنّ كلّ شقٍّ اقتطع حالة."""
        self.assertEqual(len(self.build(same_locus=True)["hits"]), 2)

    def test_parent_read_from_pack_origin(self):
        """مدوّنةُ الحزمة تُسقط الأصلَ المتقاعد: يُقرأ وسمُ ‏`split_into:` من لقطة ‏`origin`."""
        c = Corpus()
        _put(c, "Masala", {"id": "masala:faraid.a", "status": "active", "tags": ["split_from:masala:faraid.p"]})
        _put(c, "Masala", {"id": "masala:faraid.b", "status": "active", "tags": ["split_from:masala:faraid.p"]})
        c.origin = Corpus(entities={"masala:faraid.p": {"id": "masala:faraid.p",
                                                        "tags": ["split_into:masala:faraid.a",
                                                                 "split_into:masala:faraid.b"]}})
        self.assertEqual(L._split_siblings(c, "masala:faraid.a"), {"masala:faraid.b"})


class CompoundQuestions(unittest.TestCase):
    """الكاشف الثامن (D-141، المعيار qa/audits/D141_criterion.md): السؤالُ المركّب — طفراتُ المعيار ثم الحارس."""

    def test_criterion_must_catch_and_mutations(self):
        r = L.compound_rules
        self.assertEqual([x["rule"] for x in r("هل يرث المكاتب أو يورث إذا بقي عليه شيء من كتابته؟")], ["verb_pair"])
        self.assertEqual([x["rule"] for x in r("إذا ترك الميت ابنين فأقر أحدهما بأخ ثالث وأنكره الثاني، فما حكم ثبوت "
                                                "نسب المقَرّ به وما يجب له من الميراث؟")], ["no_hal", "double_wh"])
        self.assertEqual([x["rule"] for x in r("فهل يثبت النسب والميراث بذلك؟")], ["aspect_pair"])
        self.assertEqual([x["rule"] for x in r("هل يرث العبدُ المبعَّض ويُورَث؟")], ["verb_pair"])
        self.assertEqual(r("هل يرث الأبُ أو الجدّ؟"), [])                 # اسمٌ معطوف: سؤالٌ واحد
        self.assertEqual(len(r("هل يرث الأب أو يحجب؟")), 1)
        self.assertEqual(r("إذا مات فأقرّ وأنكر، فهل يرث؟"), [])           # أفعالُ التمهيد ليست محمولات
        self.assertEqual(r("هل يرث من يدلي بأمه ويحجب؟"), [])              # صلةٌ داخل الشقّ الواحد
        self.assertEqual(r("هل يرث الجد مع الإخوة؟"), [])

    def test_no_hal_addendum(self):
        """ملحق (أ): سؤالٌ بلا «هل» في جملته الأخيرة يُعلَّم؛ و«إذا…، فهل…؟» لا."""
        r = L.compound_rules
        self.assertEqual([x["rule"] for x in r("من يثبت له ولاء العبد إذا أعتقه غيرُ سيّده؟")], ["no_hal"])
        self.assertEqual([x["rule"] for x in r("ما حكم نصيب الأب مع البنت؟")], ["no_hal"])
        self.assertEqual(r("إذا مات رجل وترك أباً وبنتاً، فهل يرث الأب بالتعصيب؟"), [])
        self.assertEqual([x["rule"] for x in r("هل يرث الأب؟ وكم نصيبه؟")], ["double_wh"])   # يبدأ بـ«هل» فلا no_hal

    def test_guard_blocks_exempts_by_masala_and_skips_held(self):
        q = "هل يرث المكاتب أو يورث إذا بقي عليه شيء من كتابته؟"
        c = corpus([{"holder": "الشافعي", "hukm": "MUNTAFI", "excerpt": "لا يرث ولا يورث"}], question=q)
        self.assertEqual(len(L.compound_questions(c)["hits"]), 1)
        self.assertEqual(len(L.compound_questions_guard(c, exempt=set())), 1)
        self.assertEqual(L.compound_questions_guard(c, exempt={"masala:faraid.m1"}), [])
        c.entities["masala:faraid.m1"]["tags"] = ["value_question:held"]
        self.assertEqual(L.compound_questions_guard(c, exempt=set()), [])
        self.assertTrue(L.compound_questions(c)["hits"][0]["held"])     # يصطادها ولا يُسقط بها

    def test_exemption_needs_a_reason(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "x.jsonl"
            p.write_text(json.dumps({"masala": "masala:a", "why": "سبب"}, ensure_ascii=False) + "\n"
                         + json.dumps({"masala": "masala:b", "why": " "}) + "\n", encoding="utf-8")
            self.assertEqual(L._masala_exemptions(p), {"masala:a"})


class HikayaHeadTest(unittest.TestCase):
    """«بحكاية ابن المنذر» قائلُه ابن المنذر: «بحكاية» قيدٌ يُنزع (D-141)."""

    def test_hikaya_prefix_is_stripped(self):
        from fiqhlab_factory.lint_claims import split_holder
        from fiqhlab_factory.arabic import normalize
        self.assertEqual([normalize("ابن المنذر")], split_holder(normalize("بحكاية ابن المنذر")))


class HeaderTest(unittest.TestCase):
    """ترويسةُ الصفحة تُنزع بقاعدة الإدخال نفسها (2026-10-23): رسمُ «المغنى» بالألف المقصورة كان يفوت النمطَ الحرفيّ."""

    def test_header_is_the_ingest_rule(self):
        from fiqhlab_factory.ingest import RUNNING_HEADER_RE
        self.assertIs(RUNNING_HEADER_RE, L.HEADER)

    def test_maqsura_header_is_stripped(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows = [{"path": ["كتاب الفرائض"], "page": 104, "origin": "author",
                     "text": "قال ابن\nحكم ما إذا كان بنت أخ لام وبنت ابن أخ لاب (المغنى والشرح الكبير)\nمسعود"},
                    {"path": ["كتاب الفرائض"], "page": 105, "origin": "author",
                     "text": "( المغني  والشرح الكبير ) حكم\nوهو قول زيد"}]
            Path(tmp, "al-mughni.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                                    encoding="utf-8")
            st = L.load_store(Path(tmp))
        self.assertEqual([normalize("قال ابن\nمسعود")], st[("al-mughni", 104)])
        self.assertEqual([normalize("وهو قول زيد")], st[("al-mughni", 105)])
