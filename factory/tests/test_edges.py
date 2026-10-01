"""حوافُّ الرسم المحسوبة (M3.12/M5.9 · D-051): حتميّةٌ، وموسومةٌ، ولا تلبس ثوبَ المحكيّ."""
import unittest

from fiqhlab_factory import edges
from fiqhlab_factory.claims import Corpus
from fiqhlab_factory.pack import add_computed_edges


def corpus(masail, sabab=(), qaida_edges=()):
    c = Corpus()
    for mid, vars_ in masail:
        c.entities[mid] = {"id": mid, "bab_id": "bab:f", "question_key": f"text:{mid}", "variables": list(vars_)}
        c.types[mid] = "Masala"
    for i, (mid, t) in enumerate(sabab):
        k = f"sabab:s{i}"
        c.entities[k], c.types[k] = {"id": k, "masala_id": mid, "type": t, "claims": []}, "Sabab"
    for a, b in qaida_edges:
        k = f"edge:{a}>applies_qaida>{b}"
        c.entities[k] = {"from": a, "to": b, "type": "applies_qaida", "claims": ["claim:x"]}
        c.types[k] = "Edge"
    return c


class SimilarTest(unittest.TestCase):
    def test_shared_variables_above_the_threshold_make_an_edge(self):
        c = corpus([("masala:a", ["var:f.b1.x", "var:f.b1.y"]), ("masala:b", ["var:f.b2.x", "var:f.b2.y"])])
        got = edges.similar_edges(c)
        self.assertEqual(2, len(got), "الحافّةُ تُكتب في الاتجاهين فيُتنقَّل منهما جميعاً")
        self.assertEqual("variables", got[0]["why"])
        self.assertEqual("computed", got[0]["origin"])
        self.assertEqual([], got[0]["claims"], "⛔ المحسوبُ لا يُنسب إلى كتاب")

    def test_scope_prefix_does_not_hide_a_shared_variable(self):
        """`var:faraid.b106.qisma` و`var:faraid.b10.qisma` متغيّرٌ واحد في المقارنة."""
        self.assertEqual({"qisma"}, edges._var_keys({"variables": ["var:faraid.b106.qisma"]}))

    def test_too_few_shared_variables_make_no_edge(self):
        c = corpus([("masala:a", ["var:f.b1.x", "var:f.b1.y", "var:f.b1.z"]), ("masala:b", ["var:f.b2.x"])])
        self.assertEqual([], edges.similar_edges(c))

    def test_same_cause_of_disagreement_outranks_variables(self):
        c = corpus([("masala:a", []), ("masala:b", []), ("masala:c", [])],
                   sabab=[("masala:a", "naskh"), ("masala:b", "naskh")])
        got = [e for e in edges.similar_edges(c) if e["from"] == "masala:a"]
        self.assertEqual(["sabab"], [e["why"] for e in got])

    def test_other_is_not_a_resemblance(self):
        c = corpus([("masala:a", []), ("masala:b", [])], sabab=[("masala:a", "other"), ("masala:b", "other")])
        self.assertEqual([], edges.similar_edges(c), "«غيرُ ذلك» يجمع ما لا جامعَ له")

    def test_result_is_deterministic_and_capped(self):
        many = [(f"masala:{i}", ["var:f.b1.x", "var:f.b1.y"]) for i in range(12)]
        a = edges.similar_edges(corpus(many))
        b = edges.similar_edges(corpus(many))
        self.assertEqual(a, b, "إعادةُ البناء تُعطي الحوافَّ نفسَها وإلا تبدّلت الحزمةُ بلا سبب")
        self.assertTrue(all(sum(1 for e in a if e["from"] == m) <= edges.MAX_NEIGHBOURS for m, _ in many))


class GuardTest(unittest.TestCase):
    def test_a_computed_edge_carrying_a_claim_is_refused(self):
        c = corpus([("masala:a", []), ("masala:b", [])])
        c.entities["e"] = {"from": "masala:a", "to": "masala:b", "type": "similar_to",
                           "origin": "computed", "claims": ["claim:x"]}
        c.types["e"] = "Edge"
        self.assertTrue(any("لا يُنسب إلى كتاب" in e for e in edges.guard(c)))

    def test_similar_to_claiming_a_book_is_refused(self):
        c = corpus([("masala:a", []), ("masala:b", [])])
        c.entities["e"] = {"from": "masala:a", "to": "masala:b", "type": "similar_to",
                           "origin": "claim", "claims": ["claim:x"]}
        c.types["e"] = "Edge"
        self.assertTrue(any("لا تكون إلا محسوبة" in e for e in edges.guard(c)))


class WiringTest(unittest.TestCase):
    def test_similar_to_the_computation_does_not_reproduce_is_refused(self):
        """حافّةٌ موسومةٌ `computed` بلا دعوى لكنّ الحسابَ لا يُنتجها: مدسوسةٌ لا محسوبة (M5.9)."""
        c = corpus([("masala:a", ["var:f.b1.x"]), ("masala:b", ["var:f.b2.y"])])
        k = "edge:masala:a>similar_to>masala:b"
        c.entities[k] = {"from": "masala:a", "to": "masala:b", "type": "similar_to",
                         "origin": "computed", "why": "variables", "claims": []}
        c.types[k] = "Edge"
        self.assertTrue(any("لا يُعيد الحسابُ" in e for e in edges.guard(c)))
        # والمحسوبةُ حقّاً تمرّ
        ok = corpus([("masala:a", ["var:f.b1.x"]), ("masala:b", ["var:f.b2.x"])])
        add_computed_edges(ok)
        self.assertEqual([], edges.guard(ok))

    def test_build_adds_computed_edges_without_touching_the_told_ones(self):
        c = corpus([("masala:a", ["var:f.b1.x", "var:f.b1.y"]), ("masala:b", ["var:f.b2.x", "var:f.b2.y"])],
                   qaida_edges=[("masala:a", "qaida:q")])
        before = dict(c.entities["edge:masala:a>applies_qaida>qaida:q"])
        n = add_computed_edges(c)
        self.assertEqual(2, n)
        self.assertEqual(before, c.entities["edge:masala:a>applies_qaida>qaida:q"], "المحكيُّ لا يُمسّ")
        self.assertEqual(0, add_computed_edges(c), "الإضافةُ لا تتكرّر على البناء الثاني")


if __name__ == "__main__":
    unittest.main()
