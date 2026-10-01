"""جردُ ما يمنع أوّلَ حزمة (‏`ready.py`): يقيس من البناء، ولا يتجاوز حارساً، ولا يسكت عن مانع."""
import unittest
from unittest import mock

from fiqhlab_factory import ready


class Corpus:
    def __init__(self, qawls, errors=()):
        self._q, self.errors, self.entities, self.types = qawls, list(errors), {}, {}

    def of(self, t):
        return self._q if t == "Qawl" else []


class ReadyTest(unittest.TestCase):
    def blockers(self, qawls, errors=(), trust=(), values=(), edges=(), gate=(), queue=0, tables=(), held=0, camp=0,
                 others=None):
        # الحرّاسُ التي لا يسمّيها الجردُ باسمها تُقرأ من `release_checks`؛ وما يسمّيه يُقاس بمحاكاته أعلاه
        def checks(p, c):
            return dict(others or {})
        with mock.patch("fiqhlab_factory.pack.release_checks", checks), \
             mock.patch("fiqhlab_factory.quran_guard.apply", lambda c: None), \
             mock.patch("fiqhlab_factory.quran_guard.guard", lambda c: []), \
             mock.patch("fiqhlab_factory.pack.pack_corpus", lambda p: Corpus(qawls, errors)), \
             mock.patch("fiqhlab_factory.pack.add_computed_edges", lambda c: 0), \
             mock.patch("fiqhlab_factory.pack.audit_gate", lambda p, c: list(gate)), \
             mock.patch("fiqhlab_factory.pack.enum_value_texts", lambda c: list(values)), \
             mock.patch("fiqhlab_factory.trust.guard", lambda c: list(trust)), \
             mock.patch("fiqhlab_factory.edges.guard", lambda c: list(edges)), \
             mock.patch("fiqhlab_factory.pack.table_guard", lambda c: list(tables)), \
             mock.patch("fiqhlab_factory.review._rows", lambda q: [
                 {"why": "النموذج الثاني لم يوافق", "qawl": f"qawl:faraid.m{i}.x"} for i in range(queue)]), \
             mock.patch("fiqhlab_factory.review.DISPUTE", "النموذج الثاني لم يوافق"), \
             mock.patch("fiqhlab_factory.recast.held", lambda p: [{"qawl": "x"}] * held), \
             mock.patch("fiqhlab_factory.camps.guard", lambda c, d=(): ["m: معسكر"] * camp):
            return ready.blockers("faraid")

    def test_a_clean_corpus_with_a_passing_audit_is_ready(self):
        r = self.blockers([{"id": "qawl:a", "trust": "R1"}])
        self.assertTrue(r["ready"], r["reasons"])
        self.assertEqual([], r["reasons"])

    def test_a_qawl_without_a_decision_row_blocks(self):
        r = self.blockers([{"id": "qawl:a", "trust": "R1"}], tables=["qawl:a: قولٌ بلا صفٍّ"])
        self.assertFalse(r["ready"])
        self.assertTrue(any("جداول القرار" in x for x in r["reasons"]))

    def test_r0_opinions_are_named_with_their_count_and_their_queue(self):
        r = self.blockers([{"id": f"qawl:{i}", "trust": "R0"} for i in range(215)], queue=213)
        self.assertFalse(r["ready"])
        self.assertEqual(215, r["r0"])
        self.assertEqual(213, r["queue_disputed"])
        self.assertTrue(any("215" in x and "213" in x for x in r["reasons"]))

    def test_the_audit_gate_reason_is_repeated_verbatim(self):
        r = self.blockers([{"id": "qawl:a", "trust": "R1"}], gate=["faraid: لا تدقيق عشوائي مسجَّل"])
        self.assertFalse(r["ready"])
        self.assertIn("faraid: لا تدقيق عشوائي مسجَّل", r["reasons"])

    def test_no_guard_failure_is_swallowed(self):
        r = self.blockers([{"id": "qawl:a", "trust": "R1"}], trust=["x"], values=["y"], edges=["z"],
                          errors=["مدوّنة"])
        for word in ("الثقة", "القيم", "الحوافّ", "معطوبة"):
            self.assertTrue(any(word in x for x in r["reasons"]), f"سُكت عن {word}")

    def test_an_accepted_opinion_requeued_by_a_scan_blocks_until_settled(self):
        r = self.blockers([{"id": "qawl:a", "trust": "R1"}], held=2)
        self.assertFalse(r["ready"])
        self.assertEqual(2, r["held"])
        self.assertTrue(any("كشف المسحُ خطأه" in x for x in r["reasons"]), r["reasons"])

    def test_a_masala_that_lost_a_camp_blocks_as_in_the_build(self):
        """⛔ ما يمنعه `pack.build` (حارسُ المعسكر الساقط، D-130 §٤) يُعدّ هنا مانعاً — لا يُسكت عنه."""
        r = self.blockers([{"id": "qawl:a", "trust": "R1"}], camp=3)
        self.assertFalse(r["ready"])
        self.assertEqual(3, r["camp_guard"])
        self.assertTrue(any("فقدت معسكراً" in x for x in r["reasons"]), r["reasons"])

    def test_every_build_guard_blocks_here_too(self):
        """⛔ D-142: حارسُ سؤال القيمة ردّ البناءَ وقال الجردُ «لا مانع» — فكلُّ حارسٍ في البناء مانعٌ هنا."""
        r = self.blockers([{"id": "qawl:a", "trust": "R1"}], others={"opinion_var": ["masala:b62: سؤال قيمة"]})
        self.assertFalse(r["ready"])
        self.assertTrue(any("الرأيُ نفسُه" in x and "b62" in x for x in r["reasons"]), r["reasons"])

    def test_an_unnamed_new_guard_is_reported_by_its_key(self):
        r = self.blockers([{"id": "qawl:a", "trust": "R1"}], others={"brand_new": ["x"]})
        self.assertFalse(r["ready"])
        self.assertTrue(any(x.startswith("brand_new") for x in r["reasons"]), r["reasons"])

    def test_build_and_ready_read_one_list(self):
        """البناءُ يمنع بما تعيده `release_checks` نفسُها — لا قائمةَ ثانيةً تنقص منها."""
        import inspect
        from fiqhlab_factory import pack
        self.assertIn("release_checks(pack_id, c)", inspect.getsource(pack.build))
        self.assertIn("release_checks(pack, c)", inspect.getsource(ready.blockers))


if __name__ == "__main__":
    unittest.main()
