"""MW.4: التنفيذ الثاني المستقلّ للمواريث (`faraid_ref`) وأداة المقارنة التفاضلية (`faraid_diff`).

المرجعُ يُختبر هنا بنفسه — بالمجموعة الذهبية ومسائلِ الكتب المشهورة وخصائصَ على المسائل المولَّدة —
والمقارنةُ بحلّال Kotlin تجري في `scripts/check.sh` بعد اختبارات JVM (`faraid_diff compare`).
"""
import json
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path

from fiqhlab_factory import faraid_diff as fd
from fiqhlab_factory import faraid_ref as fr


def shares(heirs, m=None):
    r = fr.solve(heirs, m)
    assert r.solved, (heirs, m, r.unsupported, r.out_of_scope)
    return r


class GoldenTest(unittest.TestCase):
    def test_golden_set_without_majhul(self):
        n = arham = 0
        for line in fd.GOLDEN.read_text(encoding="utf-8").splitlines():
            c = json.loads(line)
            if "majhul" in c:
                continue                       # التقدير (Taqdir) خارج نطاق المرجع، معلَن
            r = fr.solve(c["heirs"], c["madhhab"], c.get("wasait"))
            if r.out_of_scope == "arham":
                arham += 1                     # توريثُ ذوي الأرحام خارج نطاق المرجع، معلَن
                continue
            n += 1
            self.assertTrue(r.solved, (c["id"], r.unsupported, r.out_of_scope))
            # `compare: ratio`: الكتابُ يذكر العددَ قبل الاختصار — فالكسرُ هو الشرط لا عددُ السهام
            if c.get("compare") != "ratio":
                self.assertEqual(c["corrected"], r.corrected, c["id"])
            for h, v in c["shares"].items():
                self.assertEqual(F(v, c["corrected"]), r.per_head[h], (c["id"], h))
        # ⛔ عتبةٌ لا عددٌ ثابت: الذهبيةُ تكبر بمواضعها (MW.3)، ونقصُها عن هذا يعني حذفاً صامتاً
        self.assertGreaterEqual(n, 200)
        self.assertEqual(3, arham)


class BookCasesTest(unittest.TestCase):
    def test_akdariyya(self):
        r = shares({"HUSBAND": 1, "MOTHER": 1, "GRANDFATHER": 1, "FULL_SISTER": 1}, "SHAFII")
        self.assertEqual(27, r.corrected)
        self.assertEqual([9, 6, 8, 4], [r.per_head[h] * 27 for h in ("HUSBAND", "MOTHER", "GRANDFATHER", "FULL_SISTER")])
        self.assertIn(fr.K_AKDARIYYA, r.khilaf)
        # والمحجوبُ لا يُخرجها عن صورتها
        r2 = shares({"HUSBAND": 1, "MOTHER": 1, "GRANDFATHER": 1, "FULL_SISTER": 1, "FULL_UNCLE": 2}, "HANBALI")
        self.assertEqual(F(8, 27), r2.per_head["GRANDFATHER"])
        # وعند أبي حنيفة الجدّ يحجب الأخت
        r3 = shares({"HUSBAND": 1, "MOTHER": 1, "GRANDFATHER": 1, "FULL_SISTER": 1}, "HANAFI")
        self.assertEqual((F(1, 2), F(1, 3), F(1, 6), F(0)),
                         tuple(r3.per_head[h] for h in ("HUSBAND", "MOTHER", "GRANDFATHER", "FULL_SISTER")))

    def test_ushriyya_muadda(self):
        # العشرية: جدٌّ وشقيقةٌ وأخٌ لأب — 10: للجدّ 4، وللشقيقة 5، وللأخ لأب 1
        r = shares({"GRANDFATHER": 1, "FULL_SISTER": 1, "PAT_BROTHER": 1}, "MALIKI")
        self.assertEqual(10, r.corrected)
        self.assertEqual([4, 5, 1], [r.per_head[h] * 10 for h in ("GRANDFATHER", "FULL_SISTER", "PAT_BROTHER")])
        self.assertIn(fr.K_MUADDA, r.khilaf)

    def test_kharqa(self):
        r = shares({"MOTHER": 1, "GRANDFATHER": 1, "FULL_SISTER": 1}, "SHAFII")
        self.assertEqual((F(1, 3), F(4, 9), F(2, 9)), tuple(r.per_head[h] for h in ("MOTHER", "GRANDFATHER", "FULL_SISTER")))

    def test_jadd_best_of_three(self):
        # زوجةٌ وجدٌّ وخمسةُ إخوةٍ: ثلثُ الباقي أحظّ
        r = shares({"WIFE": 1, "GRANDFATHER": 1, "FULL_BROTHER": 4}, "HANBALI")
        self.assertEqual(F(1, 4), r.per_head["GRANDFATHER"])
        # زوجٌ وبنتان وجدٌّ وأخ: السدسُ وتعول
        r = shares({"HUSBAND": 1, "DAUGHTER": 2, "GRANDFATHER": 1, "FULL_BROTHER": 1}, "SHAFII")
        self.assertEqual(13, r.corrected)
        self.assertEqual(F(2, 13), r.per_head["GRANDFATHER"])
        self.assertEqual(F(0), r.per_head["FULL_BROTHER"])

    def test_mushtaraka(self):
        heirs = {"HUSBAND": 1, "MOTHER": 1, "MAT_SIBLING": 2, "FULL_BROTHER": 1}
        for m in ("MALIKI", "SHAFII"):
            r = shares(heirs, m)
            self.assertEqual(F(1, 9), r.per_head["FULL_BROTHER"])
            self.assertEqual(F(1, 9), r.per_head["MAT_SIBLING"])
            self.assertIn(fr.K_TASHRIK, r.khilaf)
        for m in ("HANAFI", "HANBALI"):
            r = shares(heirs, m)
            self.assertEqual(F(0), r.per_head["FULL_BROTHER"])
            self.assertEqual(F(1, 6), r.per_head["MAT_SIBLING"])
            self.assertIn(fr.K_NO_TASHRIK, r.khilaf)
        self.assertEqual("MUSHARRAKA", fr.solve(heirs).unsupported)

    def test_malikiyya(self):
        heirs = {"HUSBAND": 1, "MOTHER": 1, "GRANDFATHER": 1, "MAT_SIBLING": 2, "PAT_BROTHER": 1}
        r = shares(heirs, "MALIKI")
        self.assertEqual((F(1, 3), F(0)), (r.per_head["GRANDFATHER"], r.per_head["PAT_BROTHER"]))
        self.assertIn(fr.K_MALIKIYYA, r.khilaf)
        self.assertEqual(F(1, 6), shares(heirs, "SHAFII").per_head["GRANDFATHER"])
        # مع الفرع الوارث لا مالكيّة، والجدُّ لا ينقص عن السدس (كشفته المقارنة في الحلّال)
        r = shares(dict(heirs, DAUGHTER=1), "MALIKI")
        self.assertEqual(F(2, 13), r.per_head["GRANDFATHER"])
        self.assertNotIn(fr.K_MALIKIYYA, r.khilaf)
        # والشقيقةُ مع الأخ لأب لها فرضٌ لولا الجدّ: على قول زيد
        r = shares({"HUSBAND": 1, "MOTHER": 1, "GRANDFATHER": 1, "MAT_SIBLING": 2, "PAT_BROTHER": 1,
                    "FULL_SISTER": 1}, "MALIKI")
        self.assertNotIn(fr.K_MALIKIYYA, r.khilaf)

    def test_umariyyatan_and_jadd(self):
        r = shares({"HUSBAND": 1, "MOTHER": 1, "FATHER": 1})
        self.assertEqual(F(1, 6), r.per_head["MOTHER"])
        r = shares({"WIFE": 1, "MOTHER": 1, "FATHER": 1})
        self.assertEqual(F(1, 4), r.per_head["MOTHER"])
        # والجدُّ مكانَ الأب: للأم ثلثُ المال كلّه
        r = shares({"HUSBAND": 1, "MOTHER": 1, "GRANDFATHER": 1})
        self.assertEqual(F(1, 3), r.per_head["MOTHER"])

    def test_radd_and_bayt_al_mal(self):
        heirs = {"WIFE": 1, "MOTHER": 1, "DAUGHTER": 1}
        self.assertEqual("RADD", fr.solve(heirs).unsupported)
        for m in ("HANAFI", "HANBALI"):
            r = shares(heirs, m)
            self.assertEqual((F(1, 8), F(7, 32), F(21, 32)), tuple(r.per_head[h] for h in ("WIFE", "MOTHER", "DAUGHTER")))
            self.assertEqual(32, r.corrected)
        for m in ("MALIKI", "SHAFII"):
            r = shares(heirs, m)
            self.assertEqual(F(5, 24), r.bayt_al_mal)
            self.assertIn(fr.K_BAYT_AL_MAL, r.khilaf)
        self.assertEqual("RADD_ALA_ZAWJ", fr.solve({"HUSBAND": 1}, "HANBALI").unsupported)
        self.assertEqual(F(1, 2), shares({"HUSBAND": 1}, "MALIKI").bayt_al_mal)

    def test_jadda_maa_ibniha(self):
        heirs = {"FATHER": 1, "GRANDMOTHER_PAT": 1, "GRANDMOTHER_MAT": 1}
        self.assertEqual("JADDA_MAA_IBNIHA", fr.solve(heirs).unsupported)
        self.assertEqual(F(1, 12), shares(heirs, "HANBALI").per_head["GRANDMOTHER_PAT"])
        r = shares(heirs, "HANAFI")
        self.assertEqual((F(0), F(1, 6)), (r.per_head["GRANDMOTHER_PAT"], r.per_head["GRANDMOTHER_MAT"]))

    def test_qarib_mubarak(self):
        r = shares({"DAUGHTER": 2, "SON_DAUGHTER": 1, "SON_SON_LOWER": 1})
        self.assertEqual((F(1, 9), F(2, 9)), (r.per_head["SON_DAUGHTER"], r.per_head["SON_SON_LOWER"]))
        r = shares({"SON_DAUGHTER": 1, "SON_SON_LOWER": 1})
        self.assertEqual((F(1, 2), F(1, 2)), (r.per_head["SON_DAUGHTER"], r.per_head["SON_SON_LOWER"]))

    def test_awl_and_minbariyya(self):
        r = shares({"WIFE": 1, "DAUGHTER": 2, "FATHER": 1, "MOTHER": 1})
        self.assertEqual(27, r.corrected)
        r = shares({"HUSBAND": 1, "FULL_SISTER": 2, "MAT_SIBLING": 2, "MOTHER": 1})
        self.assertEqual(10, r.corrected)

    def test_arham_bil_wasait(self):
        # «ثلاث بنات أخ وثلاث بني أخت … إن كانا من أب أو من أبوين فلبنات الأخ الثلثان ولبني الأخت الثلث
        # وتصح من تسعة عند المنزّلين» (المغني ص101)
        e = {"BROTHER_DAUGHTER": 3, "SISTER_SON": 3}
        self.assertEqual("arham", fr.solve(e, "HANBALI").out_of_scope)       # بلا المُدلى بهم: كما كان
        one = {"FULL_BROTHER": 1, "FULL_SISTER": 1}
        r = fr.solve(e, "HANBALI", one)
        self.assertEqual((9, F(2, 9), F(1, 9)), (r.corrected, r.per_head["BROTHER_DAUGHTER"], r.per_head["SISTER_SON"]))
        self.assertEqual(frozenset({fr.K_ARHAM_TANZIL}), r.khilaf)
        r = fr.solve(e, "HANBALI", {"FULL_BROTHER": 3, "FULL_SISTER": 3})
        self.assertEqual((F(2, 9), F(1, 9)), (r.per_head["BROTHER_DAUGHTER"], r.per_head["SISTER_SON"]))
        r = fr.solve(e, "HANBALI", {"FULL_BROTHER": 1, "FULL_SISTER": 3})
        self.assertEqual((15, F(2, 15), F(1, 5)), (r.corrected, r.per_head["BROTHER_DAUGHTER"], r.per_head["SISTER_SON"]))
        r = fr.solve(dict(e, HUSBAND=1), "HANBALI", one)
        self.assertEqual((18, F(1, 2), F(1, 9), F(1, 18)),
                         (r.corrected, r.per_head["HUSBAND"], r.per_head["BROTHER_DAUGHTER"], r.per_head["SISTER_SON"]))
        self.assertEqual("DHAWU_AL_ARHAM", fr.solve(e, "HANBALI", {"FULL_BROTHER": 1, "FULL_SISTER": 2}).unsupported)
        self.assertEqual("DHAWU_AL_ARHAM", fr.solve(e, None, one).unsupported)
        self.assertEqual("arham", fr.solve(e, "HANAFI", one).out_of_scope)
        r = fr.solve(e, "MALIKI", one)
        self.assertEqual((F(1), F(0), 1), (r.bayt_al_mal, r.per_head["SISTER_SON"], r.corrected))
        for bad in ({"FULL_BROTHER": 4}, {"FULL_BROTHER": 0}, {"MOTHER": 1}, {"DAUGHTER": 1}):
            with self.assertRaises(ValueError):
                fr.solve(e, "HANBALI", bad)

    def test_scope(self):
        self.assertEqual("arham", fr.solve({"WIFE": 1, "DAUGHTER_SON": 1}, "HANAFI").out_of_scope)
        r = shares({"MOTHER": 1, "MAT_UNCLE": 1}, "HANBALI")
        self.assertEqual((F(1), F(0)), (r.per_head["MOTHER"], r.per_head["MAT_UNCLE"]))
        self.assertEqual("HAML", fr.solve({"HAML": 1, "WIFE": 1}).unsupported)
        self.assertEqual("NO_HEIRS", fr.solve({}).unsupported)
        with self.assertRaises(ValueError):
            fr.solve({"HUSBAND": 1, "WIFE": 1})
        with self.assertRaises(ValueError):
            fr.solve({"WIFE": 5})


class MunasakhaBookTest(unittest.TestCase):
    """المناسخةُ في المرجع الثاني بمسائل المغني (كتاب الفرائض ص90، الورقة 94 في المخزن) بأرقامها."""

    def test_mughni_tabayun_with_awl(self):
        # امرأةٌ وبنتٌ وأخ، ثم ماتت البنت عن زوجٍ وأمٍّ وابنتين: 8 و13 متباينتان ⇒ 104
        r = fr.munasakha({"WIFE": 1, "DAUGHTER": 1, "FULL_BROTHER": 1}, "DAUGHTER",
                         {"HUSBAND": 1, "MOTHER": 1, "DAUGHTER": 2})
        self.assertTrue(r.solved)
        self.assertEqual((4, "TABAYUN", 13, 4, 104), (r.siham, r.nisba, r.first_mult, r.second_mult, r.jamia))
        self.assertEqual({"WIFE": 13, "FULL_BROTHER": 39}, r.first)
        self.assertEqual({"HUSBAND": 12, "MOTHER": 8, "DAUGHTER": 16}, r.second)

    def test_mughni_six_separated_sisters(self):
        # زوجٌ وأمٌّ وستُّ أخواتٍ مفترقات، ماتت أختٌ لأمّ: 10 و6، سهامُها 1 ⇒ 60
        r = fr.munasakha({"HUSBAND": 1, "MOTHER": 1, "FULL_SISTER": 2, "PAT_SISTER": 2, "MAT_SIBLING": 2}, "MAT_SIBLING",
                         {"MOTHER": 1, "FULL_SISTER": 1, "MAT_SIBLING": 2})
        self.assertEqual((10, 6, 1, 60), (r.r1.corrected, r.r2.corrected, r.siham, r.jamia))
        self.assertEqual({"HUSBAND": 18, "MOTHER": 6, "FULL_SISTER": 12, "MAT_SIBLING": 6, "PAT_SISTER": 0}, r.first)
        self.assertEqual({"MOTHER": 1, "FULL_SISTER": 3, "MAT_SIBLING": 1}, r.second)

    def test_mamuniyya(self):
        first = {"FATHER": 1, "MOTHER": 1, "DAUGHTER": 2}
        # الميّتُ الأوّل رجل: الأبُ جدٌّ وارث ⇒ 6 و18 توافقٌ بالنصف ⇒ 54 (أحمد ومالكٌ والشافعيّ على المقاسمة)
        male = {"GRANDFATHER": 1, "GRANDMOTHER_PAT": 1, "FULL_SISTER": 1}
        for m in ("HANBALI", "MALIKI", "SHAFII"):
            r = fr.munasakha(first, "DAUGHTER", male, m)
            self.assertEqual((2, 18, "TAWAFUQ", 2, 9, 1, 54), (r.siham, r.r2.corrected, r.nisba, r.wafq,
                                                              r.first_mult, r.second_mult, r.jamia), m)
            self.assertEqual({"FATHER": 9, "MOTHER": 9, "DAUGHTER": 18}, r.first)
            self.assertEqual({"GRANDFATHER": 10, "GRANDMOTHER_PAT": 3, "FULL_SISTER": 5}, r.second)
        self.assertEqual(18, fr.munasakha(first, "DAUGHTER", male, "HANAFI").jamia)   # الجدُّ يحجب الأخت
        self.assertEqual(("u2", "JADD_MA_AL_IKHWA"), fr.munasakha(first, "DAUGHTER", male).state)
        # والميّتُ الأوّل امرأة: الأبُ أبو أمٍّ لا يرث، والردُّ عند أحمد ⇒ 6 و4 ⇒ 12؛ وبيتُ المال عند الشافعيّ ⇒ 18
        female = {"MAT_GRANDFATHER": 1, "GRANDMOTHER_MAT": 1, "FULL_SISTER": 1}
        r = fr.munasakha(first, "DAUGHTER", female, "HANBALI")
        self.assertEqual((4, 12, {"GRANDMOTHER_MAT": 1, "FULL_SISTER": 3, "MAT_GRANDFATHER": 0}),
                         (r.r2.corrected, r.jamia, r.second))
        s = fr.munasakha(first, "DAUGHTER", female, "SHAFII")
        self.assertEqual((18, 2), (s.jamia, s.bayt))

    def test_states_and_money(self):
        # الأولى بلا مذهبٍ في موضع خلاف ⇒ تُعلن؛ والميّتُ المحجوبُ لا سهمَ له ⇒ لا مناسخة
        self.assertEqual(("u1", "JADD_MA_AL_IKHWA"),
                         fr.munasakha({"GRANDFATHER": 1, "FULL_BROTHER": 1}, "FULL_BROTHER", {"SON": 1}).state)
        self.assertEqual(("nosahm",), fr.munasakha({"SON": 1, "FULL_BROTHER": 1}, "FULL_BROTHER", {"SON": 1}).state)
        with self.assertRaises(ValueError):
            fr.munasakha({"SON": 1}, "WIFE", {"SON": 1})
        r = fr.munasakha({"WIFE": 1, "DAUGHTER": 1, "FULL_BROTHER": 1}, "DAUGHTER", {"HUSBAND": 1, "MOTHER": 1, "DAUGHTER": 2})
        mal = fr.munasakha_mal(r, F(100_000), F(0))
        self.assertEqual(F(100_000 * 13, 104), mal["per_head"]["first:WIFE"])
        heads = {"first:WIFE": 1, "first:FULL_BROTHER": 1, "second:HUSBAND": 1, "second:MOTHER": 1, "second:DAUGHTER": 2}
        self.assertEqual(F(100_000), sum(v * heads[k] for k, v in mal["per_head"].items()))
        # موقوفٌ مع بيت مالٍ في الجامعة ⇒ يُعلن
        s = fr.munasakha({"FATHER": 1, "MOTHER": 1, "DAUGHTER": 2}, "DAUGHTER",
                         {"MAT_GRANDFATHER": 1, "GRANDMOTHER_MAT": 1, "FULL_SISTER": 1}, "SHAFII")
        self.assertEqual("WASIYYA_MAA_BAYT_AL_MAL", fr.munasakha_mal(s, F(900), F(100))["unsupported"])

    def test_generated_munasakhat_properties(self):
        """لا سهمَ يضيع في الجامعة، والضربُ كما في الكتب، على المناسخات المولَّدة كلِّها."""
        solved = 0
        for p in fd.load_munasakhat():
            for m in fd.MADHAHIB:
                r = fr.munasakha(p["first"], p["deceased"], p["second"], m)
                if not r.solved:
                    continue
                solved += 1
                heads = {h: k - (1 if h == p["deceased"] else 0) for h, k in p["first"].items()}
                total = sum(v * heads[h] for h, v in r.first.items()) + sum(v * p["second"][h] for h, v in r.second.items())
                self.assertEqual(r.jamia, total + r.bayt, (p, m))
                self.assertEqual(r.siham * r.first_mult, r.r2.corrected * r.second_mult, (p, m))
        self.assertGreater(solved, 3_000)


class PropertiesTest(unittest.TestCase):
    """خصائصُ على المسائل المولَّدة كلّها بالمذاهب الأربعة."""

    @classmethod
    def setUpClass(cls):
        cls.problems = fd.load_problems()

    def test_properties(self):
        solved = 0
        for p in self.problems:
            res = {m: fr.solve(p["heirs"], m) for m in fd.MADHAHIB}
            for m, r in res.items():
                if not r.solved:
                    continue
                solved += 1
                # لا سهمَ يضيع ولا يزيد: الأنصبةُ وبيتُ المال = التركة
                total = sum(r.per_head[h] * k for h, k in p["heirs"].items()) + r.bayt_al_mal
                self.assertEqual(F(1), total, (p, m))
                # المصحّ يُذهب الكسر عن كل رأس
                for h, v in r.per_head.items():
                    self.assertEqual(1, (v * r.corrected).denominator, (p, m, h))
                # الزوجان لا يزيدان على فرضهما
                if "HUSBAND" in p["heirs"]:
                    self.assertLessEqual(r.per_head["HUSBAND"], F(1, 2))
            # مسألةُ الإجماع (لا رمزَ خلافٍ في مذهب) لا يغيّرها المذهب
            plain = [r for m, r in res.items() if m and r.solved and not r.khilaf]
            if len(plain) == 4:
                self.assertTrue(all(r.per_head == plain[0].per_head for r in plain), p)
        self.assertGreater(solved, 40_000)


class GeneratorTest(unittest.TestCase):
    def test_problems_file_is_the_seeded_generation(self):
        self.assertEqual(fd.dump_problems(fd.generate()), fd.PROBLEMS.read_text(encoding="utf-8"))

    def test_unique_and_valid(self):
        probs = fd.generate(500, 7)
        self.assertEqual(500, len({fd._canon(p["heirs"]) for p in probs}))
        for p in probs:
            fr.validate(p["heirs"])

    def test_munasakhat_file_is_the_seeded_generation(self):
        self.assertEqual(fd.dump_problems(fd.generate_munasakhat()), fd.MUNASAKHAT.read_text(encoding="utf-8"))

    def test_tarika_file_is_the_seeded_generation(self):
        self.assertEqual(fd.dump_problems(fd.generate_tarika()), fd.TARIKA.read_text(encoding="utf-8"))
        probs = fd.generate_tarika(400, 3)
        clash = sum(int(p["secured"]) > 0 and int(p["funeral"]) + int(p["secured"]) > int(p["gross"]) for p in probs)
        self.assertGreater(clash, 100)
        self.assertGreater(len(probs) - clash, 100)

    def test_munasakhat_unique_and_valid(self):
        probs = fd.generate_munasakhat(300, 5)
        self.assertEqual(300, len({(fd._canon(p["first"]), p["deceased"], fd._canon(p["second"])) for p in probs}))
        for p in probs:
            fr.validate(p["first"])
            fr.validate(p["second"])
            self.assertGreaterEqual(p["first"][p["deceased"]], 1)
            F(p["pool"]), F(p["held"])


class CompareTest(unittest.TestCase):
    heirs = {"WIFE": 1, "SON": 1}

    def row(self, **kw):
        base = {"id": "x", "h": dict(self.heirs), "m": None, "u": None, "c": 8, "b": 0,
                "s": {"WIFE": 1, "SON": 7}, "k": []}
        base.update(kw)
        return base

    def test_agree(self):
        self.assertEqual([], fd.diff_one(self.heirs, None, self.row()))

    def test_share_diff(self):
        d = fd.diff_one(self.heirs, None, self.row(s={"WIFE": 2, "SON": 6}))
        self.assertEqual({"share:SON", "share:WIFE"}, {x[0] for x in d})

    def test_unsupported_diff(self):
        self.assertEqual("unsupported", fd.diff_one(self.heirs, None, self.row(u="RADD"))[0][0])

    def test_run_compare_flags_stale_and_missing(self):
        with tempfile.TemporaryDirectory() as t:
            k = Path(t) / "k.jsonl"
            k.write_text(json.dumps(self.row(id="d00001")) + "\n", encoding="utf-8")
            stats, known, unknown = fd.run_compare(k, Path(t) / "r.md")
            kinds = {d[0][0] for _, _, d in unknown}
            self.assertIn("stale", kinds)
            self.assertIn("missing", kinds)
            self.assertTrue((Path(t) / "r.md").exists())

    def munasakha_row(self, **kw):
        """صفُّ Kotlin لمسألة المغني (104) كما يكتبه `DifferentialExportTest`."""
        base = {"id": "n", "m": None, "h1": {"WIFE": 1, "DAUGHTER": 1, "FULL_BROTHER": 1}, "d": "DAUGHTER",
                "h2": {"HUSBAND": 1, "MOTHER": 1, "DAUGHTER": 2},
                "c1": 8, "b1": 0, "s1": {"WIFE": 1, "DAUGHTER": 4, "FULL_BROTHER": 3}, "k1": [],
                "c2": 13, "b2": 0, "s2": {"HUSBAND": 3, "MOTHER": 2, "DAUGHTER": 4}, "k2": [],
                "siham": 4, "nisba": "TABAYUN", "wafq": 1, "fm": 13, "sm": 4, "j": 104,
                "f": {"WIFE": 13, "FULL_BROTHER": 39}, "s": {"HUSBAND": 12, "MOTHER": 8, "DAUGHTER": 16}, "b": 0,
                # مالٌ 100 بسهام الجامعة 104: لكلّ رأسٍ 100 × سهمُه ÷ 104
                "mal": {"u": None, "p": {"first:WIFE": "25/2", "first:FULL_BROTHER": "75/2", "second:HUSBAND": "150/13",
                                         "second:MOTHER": "100/13", "second:DAUGHTER": "200/13"},
                        "r": {}}}
        base.update(kw)
        return base

    munasakha_problem = {"id": "n", "first": {"WIFE": 1, "DAUGHTER": 1, "FULL_BROTHER": 1}, "deceased": "DAUGHTER",
                         "second": {"HUSBAND": 1, "MOTHER": 1, "DAUGHTER": 2}, "pool": "100", "held": "0"}

    def test_munasakha_agree_and_diff(self):
        p = dict(self.munasakha_problem)
        row = self.munasakha_row()
        self.assertEqual([], fd.diff_munasakha(p, None, row))
        self.assertEqual({"jamia"}, {d[0] for d in fd.diff_munasakha(p, None, dict(row, j=105))})
        self.assertEqual(["second:DAUGHTER"], [d[0] for d in fd.diff_munasakha(p, None, dict(row, s={"HUSBAND": 12, "MOTHER": 8, "DAUGHTER": 15}))])
        self.assertEqual("state", fd.diff_munasakha(p, None, {"u2": "RADD"})[0][0])
        self.assertTrue(any(d[0].startswith("mal:per_head") for d in fd.diff_munasakha(
            p, None, dict(row, mal={"u": None, "p": {"first:WIFE": "13"}, "r": {}}))))

    def test_run_compare_flags_missing_munasakhat(self):
        with tempfile.TemporaryDirectory() as t:
            k = Path(t) / "k.jsonl"
            k.write_text("", encoding="utf-8")
            stats, _, unknown = fd.run_compare(k, Path(t) / "r.md")
            self.assertEqual(stats["m_problems"] * len(fd.MADHAHIB), stats["m_unknown"])
            self.assertEqual(stats["t_problems"] * len(fd.MADHAHIB), stats["t_unknown"])
            self.assertIn("المناسخات", (Path(t) / "r.md").read_text(encoding="utf-8"))
            self.assertIn("ترتيبُ الحقوق", (Path(t) / "r.md").read_text(encoding="utf-8"))

    def test_huquq_orders_the_secured_debt_by_madhhab(self):
        # D-227: تركةٌ 1000، تجهيزٌ 300، مرسلٌ 100، متعلّقٌ بالعين 800 — لا تكفي التجهيزَ والمتعلّقَ معاً
        for m in (None, "HANAFI"):
            self.assertEqual({"unsupported": "DAYN_BI_AYN"}, fr.huquq(1000, 300, 100, 800, m))
        for m in ("MALIKI", "SHAFII"):
            r = fr.huquq(1000, 300, 100, 800, m)
            self.assertEqual((200, 100, 800, 100, 0, True), (r["funeral_paid"], r["funeral_unpaid"], r["debts_paid"],
                                                             r["debts_unpaid"], r["baqi"], r["istighraq"]))
            self.assertEqual([fr.K_DAYN_AL_AYN_AWWALAN, fr.T_DAYN, fr.T_TAJHIZ, fr.T_TAJHIZ_LA_YAKFI, fr.T_ISTIGHRAQ],
                             r["codes"])
        r = fr.huquq(1000, 300, 100, 800, "HANBALI")
        self.assertEqual((300, 0, 700, 200), (r["funeral_paid"], r["funeral_unpaid"], r["debts_paid"], r["debts_unpaid"]))
        self.assertEqual([fr.K_TAJHIZ_AWWALAN, fr.T_TAJHIZ, fr.T_DAYN, fr.T_ISTIGHRAQ], r["codes"])
        # وإن كفتهما التركةُ فلا رمزَ خلافٍ ولا أثرَ للمذهب
        for m in (None,) + fr.MADHAHIB:
            r = fr.huquq(2000, 300, 100, 800, m)
            self.assertEqual((300, 900, 800, [fr.T_TAJHIZ, fr.T_DAYN]),
                             (r["funeral_paid"], r["debts_paid"], r["baqi"], r["codes"]))

    def test_huquq_no_clash_without_funeral(self):
        # D-236: متعلّقٌ بالعين وحده يزيد على التركة ولا تجهيز: استغراقٌ لا امتناع، في كلّ مذهبٍ وبلا مذهب
        for m in (None,) + fr.MADHAHIB:
            r = fr.huquq(1000, 0, 0, 1200, m)
            self.assertIsNone(r["unsupported"])
            self.assertEqual((0, 1000, 200, 0, True, [fr.T_DAYN, fr.T_ISTIGHRAQ]),
                             (r["funeral_paid"], r["debts_paid"], r["debts_unpaid"], r["baqi"], r["istighraq"], r["codes"]))

    def test_tarika_diff(self):
        p = {"id": "t", "gross": "1000", "funeral": "300", "debts": "100", "secured": "800"}
        row = {"u": None, "fp": "300", "fu": "0", "dp": "700", "du": "200", "q": "0", "i": True,
               "k": [fr.K_TAJHIZ_AWWALAN, fr.T_TAJHIZ, fr.T_DAYN, fr.T_ISTIGHRAQ]}
        self.assertEqual([], fd.diff_tarika(p, "HANBALI", row))
        self.assertEqual({"funeral_paid", "codes"}, {d[0] for d in fd.diff_tarika(p, "HANBALI", dict(row, fp="200", k=[]))})
        self.assertEqual("unsupported", fd.diff_tarika(p, "HANAFI", row)[0][0])
        self.assertEqual([], fd.diff_tarika(p, None, {"u": "DAYN_BI_AYN"}))

    def test_known_class(self):
        heirs = {"HUSBAND": 1, "MOTHER": 1, "GRANDFATHER": 1, "MAT_SIBLING": 2, "PAT_BROTHER": 1, "PAT_SISTER": 1}
        row = {"id": "x", "h": heirs, "m": "MALIKI", "u": None, "c": 36, "b": 0,
               "s": {"HUSBAND": 18, "MOTHER": 6, "GRANDFATHER": 6, "PAT_BROTHER": 4, "PAT_SISTER": 2},
               "k": [fr.K_JADD_MUQASAMA]}
        d = fd.diff_one(heirs, "MALIKI", row)
        self.assertEqual("MALIKIYYA_MAA_AKHAWAT", fd.classify(heirs, "MALIKI", d))
        # وفرقٌ آخرُ في المسألة نفسها لا يُبتلع في الصنف المعلَّل
        row["s"]["HUSBAND"] = 17
        self.assertIsNone(fd.classify(heirs, "MALIKI", fd.diff_one(heirs, "MALIKI", row)))


if __name__ == "__main__":
    unittest.main()
