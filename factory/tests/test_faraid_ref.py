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
