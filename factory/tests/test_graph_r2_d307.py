"""D-307: قياسُ M5.3 بتعريف الخارطة (`graph_r2`) — حتميّ على رسمٍ صغيرٍ مصنوع، وعلى الحزمة المبنيّة إن وُجدت."""
import unittest
import io
from contextlib import redirect_stdout

from fiqhlab_factory import graph_r2 as g
from fiqhlab_factory.claims import ROOT


def qawl(qid, mid, madhhab, trust, hukm="THABIT"):
    return {"entity": "Qawl", "id": qid, "masala_id": mid, "madhhab": madhhab, "trust": trust,
            "ruling": {"hukm": hukm, "conditions": {"const": True}}, "claims": []}


GRAPH = [
    {"entity": "Masala", "id": "masala:x.a"}, {"entity": "Masala", "id": "masala:x.b"},
    {"entity": "Masala", "id": "masala:x.c"},
    # أ: خلافيّةٌ كلُّ أقوالها ≥R2
    qawl("qawl:x.a.hanafi", "masala:x.a", "hanafi", "R3"), qawl("qawl:x.a.other", "masala:x.a", "other", "R2", "MUNTAFI"),
    # ب: خلافيّةٌ فيها R1 لمذهبٍ من الأربعة
    qawl("qawl:x.b.maliki", "masala:x.b", "maliki", "R1"), qawl("qawl:x.b.shafii", "masala:x.b", "shafii", "R3", "MUNTAFI"),
    # ج: اتفاقيّةٌ كلُّها R1 (other وظاهريّة)
    qawl("qawl:x.c.other", "masala:x.c", "other", "R1"), qawl("qawl:x.c.zahiri", "masala:x.c", "zahiri", "R1"),
    {"entity": "Claim", "id": "claim:s", "trust": "R1", "status": "active"},
    {"entity": "Claim", "id": "claim:e", "trust": "R2", "status": "active"},
    {"entity": "Claim", "id": "claim:dead", "trust": "R3", "status": "retired"},
    {"entity": "Sabab", "id": "sabab:x.a", "masala_id": "masala:x.a", "claims": ["claim:s", "claim:dead"]},
    {"entity": "Edge", "id": "edge:1", "origin": "claim", "claims": ["claim:e"]},
    {"entity": "Edge", "id": "edge:2", "origin": "computed", "type": "similar_to"},
]
BRIDGE = [{"code": "khilaf:k", "masail": ["masala:x.b"], "links": {},
           "candidates": [{"madhhab": "maliki", "masala_id": "masala:x.b", "qawl_id": "qawl:x.b.maliki"}]}]


class Measure(unittest.TestCase):
    def setUp(self):
        self.s = g.measure(GRAPH, BRIDGE)

    def test_masail_states(self):
        self.assertEqual({"all_r2": 1, "some_r1": 1, "only_r1": 1, "total": 3}, self.s["masail"]["all"])
        self.assertEqual({"all_r2": 1, "some_r1": 1, "total": 2}, self.s["masail"]["khilafi"])

    def test_r1_by_madhhab(self):
        self.assertEqual(1, self.s["r1_by"]["maliki"])
        self.assertEqual(1, self.s["r1_by"]["other"])
        self.assertEqual(1, self.s["r1_by"]["zahiri"])
        self.assertEqual(1, self.s["r1_four"])

    def test_edges_by_best_active_claim_and_computed_apart(self):
        self.assertEqual({"total": 1, "ge_r2": 0, "ranks": {"R1": 1}}, self.s["edges"]["Sabab"])   # المتقاعدة لا تُحسب
        self.assertEqual(1, self.s["edges"]["Edge"]["ge_r2"])
        self.assertEqual(1, self.s["computed_edges"])

    def test_calculator_impact_and_verdict(self):
        self.assertEqual(["qawl:x.b.maliki"], [x["qawl"] for x in self.s["calculator_top"]])
        self.assertTrue(self.s["calculator_top"][0]["candidate"])
        self.assertFalse(self.s["met_literal"])

    def test_all_r2_graph_meets_the_literal_definition(self):
        good = [e for e in GRAPH if e.get("masala_id") in (None, "masala:x.a") and e.get("entity") != "Sabab"]
        good = [e for e in good if not (e.get("entity") == "Masala" and e["id"] != "masala:x.a")]
        self.assertTrue(g.measure(good, [])["met_literal"])

    def test_empty_or_incomplete_graph_does_not_meet_definition(self):
        masala = {"entity": "Masala", "id": "masala:x.a"}
        q = qawl("qawl:x.a", "masala:x.a", "hanafi", "R2")
        for graph in ([], [masala], [q],
                      [masala, q, {"entity": "Masala", "id": "masala:x.empty"}],
                      [masala, q, qawl("qawl:x.orphan", "masala:x.missing", "hanafi", "R2")]):
            with self.subTest(graph=graph):
                self.assertFalse(g.measure(graph)["met_literal"])

    def test_r0_and_unknown_ranks_are_not_reported_as_r1(self):
        for rank in ("R0", "unknown", "", None):
            for companion in (None, "R1", "R2"):
                with self.subTest(rank=rank, companion=companion):
                    graph = [{"entity": "Masala", "id": "masala:x.a"},
                             qawl("qawl:x.a", "masala:x.a", "hanafi", rank)]
                    if companion:
                        graph.append(qawl("qawl:x.b", "masala:x.a", "maliki", companion))
                    s = g.measure(graph)
                    self.assertFalse(s["met_literal"])
                    self.assertEqual({"below_r1_or_unknown": 1, "total": 1}, s["masail"]["all"])
                    self.assertEqual(["masala:x.a"] if companion == "R1" else [], s["r1_masail"])

    def test_report_handles_empty_graph_and_missing_ranks(self):
        graph = [{"entity": "Masala", "id": "masala:x.a"},
                 qawl("qawl:x.a", "masala:x.a", "hanafi", None),
                 qawl("qawl:x.b", "masala:x.a", "hanafi", "R2"),
                 qawl("qawl:x.c", "masala:x.a", "hanafi", "unknown"),
                 qawl("qawl:x.d", "masala:x.a", "hanafi", "")]
        s = g.measure(graph)
        self.assertEqual({"?": 2, "R2": 1, "unknown": 1}, s["qawl_ranks"]["hanafi"])
        for measured in (g.measure([]), s):
            with self.subTest(measured=measured), redirect_stdout(io.StringIO()) as out:
                g.report(measured)
                self.assertIn("لم يتحقّق", out.getvalue())
                self.assertIn("رتبةٌ مجهولة", out.getvalue())

    def test_all_supported_high_ranks_still_pass(self):
        for rank in ("R2", "R3", "R3+", "R4"):
            with self.subTest(rank=rank):
                self.assertTrue(g.measure([
                    {"entity": "Masala", "id": "masala:x.a"},
                    qawl("qawl:x.a", "masala:x.a", "hanafi", rank),
                ])["met_literal"])


@unittest.skipUnless((ROOT / "packs" / "faraid" / "graph.jsonl").exists(), "لا حزمةَ مبنيّة")
class RealPack(unittest.TestCase):
    def test_counts_add_up(self):
        s = g.run("faraid")
        a = s["masail"]["all"]
        self.assertEqual(a["total"], sum(a.get(k, 0) for k in
                                      ("all_r2", "some_r1", "only_r1", "below_r1_or_unknown")))
        self.assertEqual(s["r1_total"], sum(s["r1_by"].values()))


if __name__ == "__main__":
    unittest.main()
