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

    def test_different_holders_are_not_a_contradiction(self):
        c = corpus(qawl("qawl:a", "HARAM", holder="مالك"), qawl("qawl:b", "JAIZ", holder="ابن القاسم"))
        self.assertEqual([], consistency(c))


if __name__ == "__main__":
    unittest.main()
