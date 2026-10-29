"""حارس الاتساق (TRUST_MODEL): حكمان متناقضان لمذهبٍ واحد من المصدر نفسه **باشتراط واحد**."""
import unittest

from fiqhlab_factory.claims import Corpus
from fiqhlab_factory.trust import consistency

LOC = {"id": "loc:l", "source_id": "src:a", "path": ["ك"], "page": 1, "excerpt": "نصّ", "excerpt_hash": "x"}


def corpus(*qawls):
    c = Corpus()
    c.entities["loc:l"], c.types["loc:l"] = LOC, "Locus"
    c.entities["claim:c"], c.types["claim:c"] = {"id": "claim:c", "locus_ids": ["loc:l"], "status": "active"}, "Claim"
    for q in qawls:
        c.entities[q["id"]], c.types[q["id"]] = q, "Qawl"
    return c


def qawl(qid, hukm, cond=None, trust="R1", rank="unknown", holder="مالك"):
    return {"id": qid, "masala_id": "masala:m", "madhhab": "maliki", "holder": holder,
            "rank_in_madhhab": rank, "trust": trust, "claims": ["claim:c"],
            "ruling": {"hukm": hukm, "conditions": cond or {"const": True}}}


class ConsistencyTest(unittest.TestCase):
    def test_same_condition_contradiction_is_flagged(self):
        c = corpus(qawl("qawl:a", "HARAM"), qawl("qawl:b", "JAIZ"))
        self.assertTrue(consistency(c), "تناقضٌ باشتراطٍ واحد مرّ صامتاً")

    def test_different_conditions_are_two_cases_not_a_contradiction(self):
        amd = {"var": "var:type", "op": "eq", "value": "amd"}
        khata = {"var": "var:type", "op": "eq", "value": "khata"}
        c = corpus(qawl("qawl:a", "HARAM", amd), qawl("qawl:b", "JAIZ", khata))
        self.assertEqual([], consistency(c), "«القاتل عمداً» و«الخاطئ» عُدّا تناقضاً")

    def test_riwaya_tag_explains_the_difference(self):
        c = corpus(qawl("qawl:a", "HARAM", rank="riwaya"), qawl("qawl:b", "JAIZ", rank="riwaya"))
        self.assertEqual([], consistency(c))

    def test_unresolved_draft_is_not_a_claim_yet(self):
        c = corpus(qawl("qawl:a", "HARAM", trust="R0"), qawl("qawl:b", "JAIZ"))
        self.assertEqual([], consistency(c))

    def test_different_holders_in_other_are_not_a_contradiction(self):
        a, b = qawl("qawl:a", "HARAM", holder="ابن المسيب"), qawl("qawl:b", "JAIZ", holder="الشعبي")
        a["madhhab"] = b["madhhab"] = "other"
        self.assertEqual([], consistency(corpus(a, b)))

    def test_anonymous_qila_views_are_two_parties_not_one_holder(self):
        """(2026-10-27) الباجوري ص22: «قيل يكره وقيل يحرم» — طرفان مجهولان كـ«قوم… وقوم…» لا قائلٌ واحدٌ تناقض."""
        # (2026-10-29، D-220) و«طائفة/جماعة» بالتاء المربوطة: زاد المعاد ص83 «وكرهها جماعة من الفقهاء» · «واستحبها طائفة»
        for h in ("قيل", "وقيل", "قيل (تغليب حال اللذة)", "طائفة من الفقهاء", "جماعة من الفقهاء"):
            a, b = qawl("qawl:a", "MAKRUH", holder=h), qawl("qawl:b", "HARAM", holder=h)
            a["madhhab"] = b["madhhab"] = "other"
            with self.subTest(holder=h):
                self.assertEqual([], consistency(corpus(a, b)))
        # وقائلٌ مسمًّى بلفظٍ يبدأ بالحرف نفسه لا يُعفى
        a, b = qawl("qawl:a", "MAKRUH", holder="قيس"), qawl("qawl:b", "HARAM", holder="قيس")
        a["madhhab"] = b["madhhab"] = "other"
        self.assertTrue(consistency(corpus(a, b)))

    def test_taa_marbuta_generic_holders_are_two_parties(self):
        """(2026-10-29) زاد المعاد: «طائفة من الفقهاء» تكرهه و«طائفة» تستحبّه — كان النمطُ يُطابَق بعد التطبيع
        («طايفه») بصيغة «طائفة» فلا يطابق أبداً، فاحمرّ القفل."""
        for h in ("طائفة من الفقهاء", "جماعة من السلف", "الطائفة الأخرى"):
            a, b = qawl("qawl:a", "MAKRUH", holder=h), qawl("qawl:b", "MANDUB", holder=h)
            a["madhhab"] = b["madhhab"] = "other"
            with self.subTest(holder=h):
                self.assertEqual([], consistency(corpus(a, b)))

    def test_holder_wording_does_not_hide_a_madhhab_contradiction(self):
        """⛔ (2026-09-29) «أحمد (في رواية صالح)» و«أحمد (في ظاهر المذهب)» مرّا صامتَين لاختلاف نصّ الصاحب."""
        c = corpus(qawl("qawl:a", "HARAM", holder="مالك (في رواية)"), qawl("qawl:b", "JAIZ", holder="مالك"))
        self.assertTrue(consistency(c))

    def test_overlapping_sources_are_the_same_source(self):
        """⛔ قولٌ من {أ} وقولٌ من {أ، ب} كانا في مجموعتين لأن المجموعة تُقارن حرفياً."""
        c = corpus(qawl("qawl:a", "HARAM"), qawl("qawl:b", "JAIZ"))
        c.entities["loc:m"], c.types["loc:m"] = dict(LOC, id="loc:m", source_id="src:b"), "Locus"
        c.entities["claim:d"], c.types["claim:d"] = {"id": "claim:d", "locus_ids": ["loc:l", "loc:m"],
                                                     "status": "active"}, "Claim"
        c.entities["qawl:b"]["claims"] = ["claim:d"]
        self.assertEqual(1, len(consistency(c)), "تناقضٌ من المصدر المشترك خُفي، أو أُنذر به مرّتين")


if __name__ == "__main__":
    unittest.main()
