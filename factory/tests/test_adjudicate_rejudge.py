"""إعادةُ التحكيم المضبوطة (D-171): لا تُعاد إلا ما ردّه حَكَمٌ واحدٌ أقلّيةً بين ثلاثةٍ فأكثر، ومرّةً واحدة."""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import adjudicate as adj

Q = "qawl:faraid.m.other.6"


def rows(status="retired", last="2026-10-23 تحكيمٌ آليّ (x): reject — سبب", trust="R0"):
    return [
        {"entity": "Qawl", "id": Q, "masala_id": "masala:faraid.m", "madhhab": "other", "trust": trust,
         "claims": ["claim:c"], "ruling": {"hukm": "WAJIB"}},
        {"entity": "Claim", "id": "claim:c", "subject_ref": Q, "locus_ids": ["loc:l"], "status": status,
         "history": ["وُلد", last]},
    ]


def sheet(d: Path, votes: dict[str, str], merged="reject"):
    for tag, v in votes.items():
        (d / f"judge_{tag}.json").write_text(json.dumps([{"id": "c001", "verdict": v, "why": "س"}]), encoding="utf-8")
    (d / "verdicts_01.json").write_text(json.dumps([{"id": "c001", "verdict": merged, "why": "س"}]), encoding="utf-8")
    return {"items": {"c001": {"qawl": Q, "kind": "real"}}}


class RejudgeRuleTest(unittest.TestCase):
    def check(self, votes, rs=None, log=(), merged="reject", key=None):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            k = sheet(d, votes, merged)
            return adj.rejudge_eligibility(rs or rows(), Q, key or k, d, list(log))

    def test_lone_dissent_among_three_is_eligible(self):
        ok, why = self.check({"A": "accept", "B": "accept", "C": "reject"})
        self.assertEqual([], why)
        self.assertEqual(ok["cid"], "c001")

    def test_two_rejections_are_a_verdict_not_a_dissent(self):
        ok, why = self.check({"A": "accept", "B": "reject", "C": "reject"})
        self.assertIsNone(ok)
        self.assertTrue(any("حَكَمٍ واحدٍ" in w for w in why))

    def test_abstention_beside_the_dissent_is_not_a_majority(self):
        ok, _ = self.check({"A": "accept", "B": "abstain", "C": "reject"})
        self.assertIsNone(ok)

    def test_two_judges_are_too_few(self):
        ok, why = self.check({"A": "accept", "C": "reject"})
        self.assertIsNone(ok)
        self.assertTrue(any("حكّام" in w for w in why))

    def test_only_once_per_qawl(self):
        ok, why = self.check({"A": "accept", "B": "accept", "C": "reject"}, log=[{"old": Q}])
        self.assertIsNone(ok)
        self.assertTrue(any("مرّةٌ واحدة" in w for w in why))

    def test_a_rejudge_child_is_never_rejudged_again(self):
        rs = rows(last=f"2026-10-23 {adj.REJUDGE_MARK} لـqawl:faraid.m.other.5 — س")
        ok, why = self.check({"A": "accept", "B": "accept", "C": "reject"}, rs=rs)
        self.assertIsNone(ok)

    def test_live_or_accepted_claims_are_untouchable(self):
        ok, _ = self.check({"A": "accept", "B": "accept", "C": "reject"}, rs=rows(status="disputed"))
        self.assertIsNone(ok)
        ok, _ = self.check({"A": "accept", "B": "accept", "C": "reject"}, rs=rows(status="active", trust="R1"))
        self.assertIsNone(ok)

    def test_claim_retired_for_another_reason_is_not_a_sheet_rejection(self):
        ok, why = self.check({"A": "accept", "B": "accept", "C": "reject"}, rs=rows(last="2026-10-23 تقاعد: دُمج"))
        self.assertIsNone(ok)
        self.assertTrue(any("تحكيمٌ آليّ" in w for w in why))

    def test_qawl_must_be_a_real_item_of_that_sheet(self):
        ok, _ = self.check({"A": "accept", "B": "accept", "C": "reject"},
                           key={"items": {"c001": {"qawl": Q, "kind": "hukm"}}})
        self.assertIsNone(ok)


if __name__ == "__main__":
    unittest.main()
