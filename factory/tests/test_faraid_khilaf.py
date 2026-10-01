"""جسرُ الخلاف إلى المصادر (MW.0 · A8): يمنع الربطَ الكاذب، ويُبلغ عن الفجوات ولا يمنعها."""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import faraid_khilaf as fk
from fiqhlab_factory.claims import Corpus, load

KT = '''
enum class Unsupported {
    JADD_MA_AL_IKHWA,      // تعليق
    NO_HEIRS,
}
object Khilaf {
    const val JADD_HAJB_IKHWA = "khilaf:jadd_yahjub_al_ikhwa"   // الحنفية
    const val RADD = "khilaf:radd_ala_ahl_al_furud"
}
'''
CODES = fk.solver_codes(KT)


def corpus(qawl_trust="R2", qawl_madhhab="hanafi", masala_status="active", extra=()):
    c = Corpus()
    for i, t, e in [
        ("masala:faraid.m1", "Masala", {"id": "masala:faraid.m1", "status": masala_status}),
        ("masala:faraid.m2", "Masala", {"id": "masala:faraid.m2", "status": "active"}),
        ("qawl:faraid.m1.hanafi", "Qawl", {"id": "qawl:faraid.m1.hanafi", "masala_id": "masala:faraid.m1",
                                           "madhhab": qawl_madhhab, "trust": qawl_trust}),
        ("qawl:faraid.m2.hanbali", "Qawl", {"id": "qawl:faraid.m2.hanbali", "masala_id": "masala:faraid.m2",
                                            "madhhab": "hanbali", "trust": "R1"}),
        *extra,
    ]:
        c.entities[i], c.types[i] = e, t
    return c


def link(q="qawl:faraid.m1.hanafi", m="masala:faraid.m1", why="نصّ"):
    return {"masala_id": m, "qawl_id": q, "why": why}


def rows(hajb=None, radd=None, unsup=True):
    out = [hajb or {"entity": fk.ENTITY, "code": "khilaf:jadd_yahjub_al_ikhwa", "kind": "khilaf",
                    "madhahib": ["hanafi"], "masail": ["masala:faraid.m1"], "links": {"hanafi": [link()]}},
           radd or {"entity": fk.ENTITY, "code": "khilaf:radd_ala_ahl_al_furud", "kind": "khilaf",
                    "madhahib": ["hanafi", "hanbali"], "masail": ["masala:faraid.m2"],
                    "unlinked": {"hanafi": "لا قول", "hanbali": "قولُه R1"},
                    "candidates": [{"madhhab": "hanbali", "masala_id": "masala:faraid.m2",
                                    "qawl_id": "qawl:faraid.m2.hanbali", "why": "نصّ"}]}]
    if unsup:
        out += [{"entity": fk.ENTITY, "code": "unsupported:JADD_MA_AL_IKHWA", "kind": "unsupported",
                 "masail": ["masala:faraid.m1"]},
                {"entity": fk.ENTITY, "code": "unsupported:NO_HEIRS", "kind": "unsupported", "masail": [],
                 "unlinked": "ليس موضعَ خلاف"}]
    return out


class SolverCodesTest(unittest.TestCase):
    def test_reads_khilaf_constants_and_unsupported_entries_ignoring_comments(self):
        self.assertEqual({"khilaf:jadd_yahjub_al_ikhwa": "khilaf", "khilaf:radd_ala_ahl_al_furud": "khilaf",
                          "unsupported:JADD_MA_AL_IKHWA": "unsupported", "unsupported:NO_HEIRS": "unsupported"},
                         CODES)

    def test_the_real_solver_has_codes_of_both_kinds(self):
        real = fk.solver_codes()
        self.assertIn("khilaf:jadd_yahjub_al_ikhwa", real)
        self.assertIn("unsupported:KHUNTHA", real)
        self.assertGreaterEqual(sum(k == "khilaf" for k in real.values()), 21)

    def test_tarika_and_mawani_codes_enter_the_bridge(self):
        # MW.2: رموزُ `Tarika.kt` و`Mawani.kt` (خطواتٌ وامتناعٌ وخلاف) — والتعليقاتُ الكتليّة لا تُعدّ رموزاً
        kt = '''enum class TarikaUnsupported {
    /** وصفٌ فيه KALIMA_KABIRA */
    DAYN_BI_AYN,
}
object TarikaCode { const val DAYN = "tarika:dayn"; const val W = "khilaf:al_wasiyya_li_warith" }
object ManiCode { const val QATL_AMD = "mani:qatl_amd" }'''
        self.assertEqual({"unsupported:DAYN_BI_AYN": "unsupported", "tarika:dayn": "step",
                          "khilaf:al_wasiyya_li_warith": "khilaf", "mani:qatl_amd": "step"}, fk.solver_codes(kt))
        real = fk.solver_codes()
        for code in ("tarika:irth", "unsupported:WASIYYA_MAA_BAYT_AL_MAL", "mani:riqq", "unsupported:GHARQA_WA_HADMA"):
            self.assertIn(code, real)
        rows_, _ = fk.load_map()
        self.assertEqual(set(real), {r["code"] for r in rows_}, "رمزٌ في الحلّال بلا صفٍّ في الجسر أو العكس")

    def test_a_step_row_needs_masail_or_a_reason(self):
        codes = {"tarika:dayn": "step"}
        bad = [{"entity": fk.ENTITY, "code": "tarika:dayn", "kind": "step", "masail": []}]
        self.assertTrue(fk.check(bad, corpus(), codes)["errors"])
        bad[0]["unlinked"] = "خطوةٌ حسابيّة"
        self.assertEqual([], fk.check(bad, corpus(), codes)["errors"])


class CheckTest(unittest.TestCase):
    def check(self, rs=None, c=None):
        return fk.check(rows() if rs is None else rs, c or corpus(), CODES)

    def test_a_sound_bridge_has_no_errors_and_counts_its_gaps(self):
        r = self.check()
        self.assertEqual([], r["errors"])
        self.assertEqual([("khilaf:radd_ala_ahl_al_furud", "hanafi", "لا قول"),
                          ("khilaf:radd_ala_ahl_al_furud", "hanbali", "قولُه R1")], r["unlinked"])
        self.assertEqual((3, 1, 1, 0, 1), (r["stats"]["pairs"], r["stats"]["pairs_linked"],
                                           r["stats"]["codes_full"], r["stats"]["codes_partial"],
                                           r["stats"]["codes_unlinked"]))

    def test_link_below_r2_is_refused(self):
        r = self.check(c=corpus(qawl_trust="R1"))
        self.assertTrue(any("دون R2" in e for e in r["errors"]), r["errors"])

    def test_link_to_an_absent_qawl_or_masala_is_refused(self):
        bad = rows(hajb={"entity": fk.ENTITY, "code": "khilaf:jadd_yahjub_al_ikhwa", "kind": "khilaf",
                         "madhahib": ["hanafi"], "links": {"hanafi": [link(q="qawl:faraid.ghaib")]}})
        self.assertTrue(any("غير موجود" in e for e in self.check(bad)["errors"]))
        bad = rows(hajb={"entity": fk.ENTITY, "code": "khilaf:jadd_yahjub_al_ikhwa", "kind": "khilaf",
                         "madhahib": ["hanafi"], "links": {"hanafi": [link(m="masala:faraid.ghaib")]}})
        self.assertTrue(any("غير موجودة" in e for e in self.check(bad)["errors"]))

    def test_qawl_of_another_madhhab_or_masala_is_refused(self):
        self.assertTrue(any("مذهبُه" in e for e in self.check(c=corpus(qawl_madhhab="maliki"))["errors"]))
        bad = rows(hajb={"entity": fk.ENTITY, "code": "khilaf:jadd_yahjub_al_ikhwa", "kind": "khilaf",
                         "madhahib": ["hanafi"], "links": {"hanafi": [link(m="masala:faraid.m2")]}})
        self.assertTrue(any("من مسألة" in e for e in self.check(bad)["errors"]))

    def test_retired_masala_is_refused(self):
        self.assertTrue(any("ليست نشطة" in e for e in self.check(c=corpus(masala_status="retired"))["errors"]))

    def test_a_link_needs_a_written_reason(self):
        bad = rows(hajb={"entity": fk.ENTITY, "code": "khilaf:jadd_yahjub_al_ikhwa", "kind": "khilaf",
                         "madhahib": ["hanafi"], "links": {"hanafi": [link(why=" ")]}})
        self.assertTrue(any("بلا تبرير" in e for e in self.check(bad)["errors"]))

    def test_an_unlinked_madhhab_must_say_why(self):
        bad = rows(radd={"entity": fk.ENTITY, "code": "khilaf:radd_ala_ahl_al_furud", "kind": "khilaf",
                         "madhahib": ["hanafi", "hanbali"], "unlinked": {"hanafi": "لا قول"}})
        self.assertTrue(any("@hanbali: بلا ربطٍ ولا سببٍ" in e for e in self.check(bad)["errors"]))

    def test_madhhab_outside_the_code_scope_is_refused(self):
        bad = rows(hajb={"entity": fk.ENTITY, "code": "khilaf:jadd_yahjub_al_ikhwa", "kind": "khilaf",
                         "madhahib": ["hanafi"], "links": {"hanafi": [link()]}, "unlinked": {"maliki": "x"}})
        self.assertTrue(any("خارج نطاق" in e for e in self.check(bad)["errors"]))

    def test_duplicate_and_stale_rows_are_refused(self):
        rs = rows()
        self.assertTrue(any("مكرّر" in e for e in self.check(rs + [rs[0]])["errors"]))
        stale = {"entity": fk.ENTITY, "code": "khilaf:mahdhuf", "kind": "khilaf", "madhahib": ["hanafi"],
                 "unlinked": {"hanafi": "x"}}
        self.assertTrue(any("لا يعرفه الحلّال" in e for e in self.check(rows() + [stale])["errors"]))

    def test_a_solver_code_without_a_row_is_reported_not_refused(self):
        r = self.check(rows(unsup=False))
        self.assertEqual([], r["errors"])
        self.assertEqual(["unsupported:JADD_MA_AL_IKHWA", "unsupported:NO_HEIRS"], r["missing_rows"])

    def test_unsupported_without_masail_needs_a_reason(self):
        rs = rows()
        rs[-1] = {"entity": fk.ENTITY, "code": "unsupported:NO_HEIRS", "kind": "unsupported", "masail": []}
        self.assertTrue(any("بلا مسائلَ ولا سبب" in e for e in self.check(rs)["errors"]))

    def test_a_candidate_that_reached_r2_is_flagged_for_promotion(self):
        c = corpus()
        c.entities["qawl:faraid.m2.hanbali"]["trust"] = "R3"
        r = self.check(c=c)
        self.assertEqual([], r["errors"])
        self.assertTrue(any("يُرقّى إلى ربط" in x for x in r["upgradable"]))

    def test_a_link_dropped_from_the_pack_is_reported_not_refused(self):
        full = corpus()
        shipped = corpus()
        del shipped.entities["qawl:faraid.m1.hanafi"], shipped.types["qawl:faraid.m1.hanafi"]
        shipped.origin = full
        r = self.check(c=shipped)
        self.assertEqual([], r["errors"])
        self.assertEqual(1, len(r["dropped"]))
        self.assertEqual((0, 1), (r["stats"]["pairs_linked"], r["stats"]["pairs_linked_corpus"]))


class LoaderTest(unittest.TestCase):
    def test_bridge_rows_are_not_graph_entities(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "khilaf_map.jsonl").write_text(json.dumps(rows()[0], ensure_ascii=False) + "\n", encoding="utf-8")
            c = load(Path(d))
        self.assertEqual([], c.errors)
        self.assertEqual({}, c.entities)


class RealBridgeTest(unittest.TestCase):
    """الجسرُ المحرَّر نفسُه على المدوّنة الحقيقية: لا ربطَ كاذب (يمنع البناء لو وُجد)."""

    @classmethod
    def setUpClass(cls):
        from fiqhlab_factory.pack import pack_corpus
        cls.c = pack_corpus("faraid")
        cls.rows, cls.load_errors = fk.load_map()

    def test_no_false_link_in_the_real_bridge(self):
        self.assertEqual([], self.load_errors)
        self.assertEqual([], fk.guard(self.c))

    def test_every_link_is_r2_or_above_in_the_corpus(self):
        full = self.c.origin or self.c
        for r in self.rows:
            for m, ls in (r.get("links") or {}).items():
                for x in ls:
                    q = full.entities[x["qawl_id"]]
                    self.assertIn(q["trust"], ("R2", "R3", "R3+", "R4"), x["qawl_id"])
                    self.assertEqual(m, q["madhhab"])

    def test_release_checks_names_the_guard(self):
        from fiqhlab_factory.pack import RELEASE_CHECK_NAMES
        self.assertIn("faraid_khilaf_coverage", RELEASE_CHECK_NAMES)


if __name__ == "__main__":
    unittest.main()
