"""P-013 (D-306): عبارةُ دعوى التعاضد لقائلٍ `other` مركّب بالقائل المشترك المسمّى في الموضع الآخر.

قِيس في D-172: دعوى التعاضد تحمل قائمةَ قائلي القول كلَّها (10–13 علَماً) ونصُّ الكتاب الآخر لا يسمّي إلا بعضَهم،
فردّها التعدادُ البصريّ وحارسُ القائل D-134 بحقّ. والآن تُكتب العبارةُ بالمشترك وحده، ويُثبته الحارسُ وحده ويعرضه التعداد،
ولا يتغيّر شيءٌ لدعوى ليست تعاضداً أو لقولٍ غيرِ مركّب أو لعبارةٍ ليست بعضاً حقيقيّاً من أعلام القول.
"""
import unittest

from fiqhlab_factory import corroborate_sheet as cs
from fiqhlab_factory import lint_claims as lc
from fiqhlab_factory.claims import Corpus

FULL = "عمر بن الخطاب وابن مسعود وزيد بن ثابت"
CORR = {"extractor": {"model": "deterministic:corroborate_sheet"}}


def qawl(holder, madhhab="other", qid="qawl:x.m.other"):
    return {"id": qid, "holder": holder, "madhhab": madhhab, "masala_id": "masala:x.m",
            "ruling": {"hukm": "THABIT", "conditions": {"const": True}}, "claims": []}


class SharedHolder(unittest.TestCase):
    def test_compound_holder_gives_the_shared_name_as_written(self):
        self.assertEqual("ابن مسعود", cs.shared_holder(qawl(FULL), qawl("عبد الله بن مسعود وعلقمة")))
        self.assertEqual("عمر بن الخطاب، زيد بن ثابت",
                         cs.shared_holder(qawl(FULL), qawl("عمر وزيد")))

    def test_single_or_wholly_shared_or_named_madhhab_keeps_the_old_statement(self):
        self.assertIsNone(cs.shared_holder(qawl("ابن مسعود"), qawl("ابن مسعود وعلقمة")))     # غيرُ مركّب
        self.assertIsNone(cs.shared_holder(qawl("عمر وابن مسعود"), qawl("عمر وابن مسعود")))  # كلُّه مشترك
        self.assertIsNone(cs.shared_holder(qawl(FULL, "hanbali"), qawl("ابن مسعود", "hanbali")))


class CorroborationHolder(unittest.TestCase):
    def test_only_a_true_subset_in_a_corroboration_claim(self):
        q = qawl(FULL)
        self.assertEqual("ابن مسعود", lc.corroboration_holder({**CORR, "statement": "ابن مسعود: THABIT"}, q))
        # ليس تعاضداً ⇐ قائلُ القول كلُّه
        self.assertEqual(FULL, lc.corroboration_holder({"extractor": {"model": "gemini"},
                                                        "statement": "ابن مسعود: THABIT"}, q))
        # علَمٌ ليس من أعلام القول، أو القائمةُ كلُّها ⇐ قائلُ القول كما كان
        self.assertEqual(FULL, lc.corroboration_holder({**CORR, "statement": "علقمة: THABIT"}, q))
        self.assertEqual(FULL, lc.corroboration_holder({**CORR, "statement": f"{FULL}: THABIT"}, q))
        self.assertEqual(FULL, lc.corroboration_holder({**CORR, "statement": "ابن مسعود: THABIT"},
                                                       qawl(FULL, "hanafi")))


class HolderGuardReadsTheSharedName(unittest.TestCase):
    """حارسُ D-134 على صفحةٍ لا تسمّي إلا ابنَ مسعود: يُمسك عبارةَ القائمة ويُطلق عبارةَ المشترك."""

    def corpus(self, statement):
        c = Corpus()

        def add(t, e):
            c.entities[e["id"]], c.types[e["id"]] = e, t
        q = qawl(FULL, qid="qawl:faraid.m.other")
        q["claims"] = ["claim:k"]
        add("Qawl", q)
        add("Claim", {"id": "claim:k", "status": "active", "subject_ref": q["id"], "statement": statement,
                      "locus_ids": ["loc:l"], **CORR})
        add("Locus", {"id": "loc:l", "source_id": "src:al-mughni", "page": 7, "excerpt": "قال ابن مسعود"})
        return c

    def test_guard(self):
        store = {("al-mughni", 7): ["وهذا قول ابن مسعود رضي الله عنه في الام مع الجد"]}
        (h,) = lc.holders(self.corpus(f"{FULL}: THABIT"), store)
        self.assertEqual({"عمر بن الخطاب", "زيد بن ثابت"}, set(h["missing"]))
        self.assertEqual([], lc.holders(self.corpus("ابن مسعود: THABIT"), store))


class ApplyWritesTheSharedName(unittest.TestCase):
    """التطبيقُ الحقيقيّ (`apply_pairs`) على مدوّنةٍ مصغّرة: عبارةُ الدعوى الجديدة بالمشترك، والعكسُ بقائله كلّه."""

    def setUp(self):
        from tests.test_corroborate_sheet import Base
        self.b = Base("setUp")
        self.b.setUp()
        self.addCleanup(self.b.tearDown)
        from tests.test_corroborate_sheet import P, masala, write
        from fiqhlab_factory.claims import load, write_lock
        self.P = P
        self.qa, self.qb = f"qawl:{P}.c1.other", f"qawl:{P}.d1.other"
        rows_a = masala("c1", "هل يحجب الجد الاخوة من الميراث؟", self.qa, "other", "JAIZ",
                        "مالك يحجب الجد الاخوة من الميراث", "src:a")
        rows_b = masala("d1", "هل يحجب الجد الاخوة فلا يرثون؟", self.qb, "other", "JAIZ",
                        "مالك ان الجد يحجب الاخوة فلا يرثون معه", "src:b")
        for r in rows_a:
            if r.get("entity") == "Qawl":
                r["holder"] = "عمر وابن مسعود"
        for r in rows_b:
            if r.get("entity") == "Qawl":
                r["holder"] = "ابن مسعود"
        write(self.b.base / "claims" / P / "c.p1.jsonl", rows_a)
        write(self.b.base / "claims" / P / "d.p1.jsonl", rows_b)
        c = load(self.b.base / "claims")
        self.assertEqual([], c.errors)
        write_lock(c, self.b.base / "claims" / "ids.lock")

    def statements(self, qid):
        from fiqhlab_factory.claims import load
        c = load(self.b.base / "claims")
        return [c.entities[k]["statement"] for k in c.entities[qid]["claims"]
                if (c.entities[k].get("extractor") or {}).get("model", "").startswith("deterministic:corroborate")]

    def test_forward_is_shared_and_mirror_is_whole(self):
        got = cs.apply_pairs(self.P, [(self.qa, self.qb, "واحد")], "sig", self.b.base, self.b.store)
        self.assertEqual([self.qa], [d["a"] for d in got])
        self.assertEqual(["ابن مسعود: JAIZ"], self.statements(self.qa))
        cs.apply_pairs(self.P, [(self.qb, self.qa, "واحد")], "sig", self.b.base, self.b.store)
        self.assertEqual(["ابن مسعود: JAIZ"], self.statements(self.qb), "قولُ ب غيرُ مركّب: عبارتُه قائلُه")


if __name__ == "__main__":
    unittest.main()
