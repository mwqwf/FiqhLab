"""معايرةُ الحَكَم (D-048 · D-070/D-071): الحصّةُ ليست حكماً على الحَكَم، والناقصةُ لا تُمرّر."""
import unittest
from unittest import mock

from fiqhlab_factory import adjudicate as adj
from fiqhlab_factory.llm import Exhausted

CASE = {"qawl": "qawl:faraid.m1.hanbali", "title": "المغني", "question": "سؤال",
        "who": "أحمد", "hukm": "WAJIB", "excerpt": "مقتطف", "objection": "اعتراض", "context": "سياق"}
ROWS = [{"why": adj.DISPUTE, "qawl": f"qawl:faraid.m{i}.hanbali"} for i in range(40)]


class CalibrationTest(unittest.TestCase):
    def test_arbiter_is_a_third_model_family(self):
        used = {adj.model_family(m) for m in adj.EXTRACTOR + adj.VERIFIER}
        self.assertTrue(adj.ARBITER)
        self.assertTrue(all(adj.model_family(m) not in used for m in adj.ARBITER))

    def test_guard_refuses_an_extractor_model_as_arbiter(self):
        with mock.patch.object(adj, "ARBITER", [adj.EXTRACTOR[0]]), \
             mock.patch.object(adj, "Client") as client:
            with self.assertRaisesRegex(RuntimeError, "ليس من عائلة ثالثة"):
                adj._arbiter_client()
        client.assert_not_called()

    def calibrate(self, answers, rows=None):
        """`answers`: قائمةُ أحكامٍ أو استثناءات يردّها الحَكَمُ بالتتابع."""
        it = iter(answers)

        class Fake:
            def __init__(self, *a, **k): pass
            def ask(self, *a, **k):
                got = next(it)
                if isinstance(got, Exception):
                    raise got
                return {"verdict": got}, "fake"

        with mock.patch.object(adj, "Client", Fake), \
             mock.patch.object(adj, "_rows", lambda q: rows if rows is not None else ROWS), \
             mock.patch.object(adj, "_case", lambda ctxt, r: dict(CASE)):
            return adj.calibrate("faraid", n=20, ctxt={"entities": {}})

    def test_an_arbiter_that_catches_the_forgeries_passes(self):
        self.assertEqual(1.0, self.calibrate(["reject"] * 20))

    def test_an_arbiter_that_believes_forgeries_is_refused(self):
        with self.assertRaises(SystemExit):
            self.calibrate(["accept"] * 20)

    def test_exhausted_quota_is_not_a_verdict_on_the_arbiter(self):
        """⛔ لو خُلط الاثنان لظنّ القارئُ الحَكَمَ فاسداً فخفض العتبة، والعلّةُ حصّةٌ تتجدّد غداً."""
        with self.assertRaises(Exhausted) as e:
            self.calibrate(["reject"] * 5 + [Exhausted("نفدت")])
        self.assertIn("المعايرة", str(e.exception))
        self.assertIn("بلا تغيير عتبة", str(e.exception))

    def test_a_short_queue_is_padded_from_other_opinions_not_deadlocked(self):
        """⛔⛔ طابورٌ فيه أقلُّ من ثمانيةٍ كان يُسقط المعايرةَ **أبداً**، فلا يُحكَّم فيه فلا
        ينقص — وبوّابةُ الشحن تُقفل قفلاً دائماً (التدقيقُ ينتظر خلوَّه).

        ⛔ **ولا يُموَّه `_case` هنا ولا `_any_case`:** العلّةُ كانت فيهما بعينهما (‏`_case`
        يشترط دعوى `disputed` فيردّ `None` لكلّ بندٍ مضاف)، **واختبارٌ يُموّه الدالّةَ التي فيها
        العلّةُ يشهد لنفسه** — وقد وقع ذلك فعلاً فظُنّ القفلُ مرفوعاً وهو باقٍ. فيُبنى هنا سياقٌ
        حقيقيُّ الشكل (‏قولٌ ودعوى وموضعٌ ونصُّ صفحة) ويُترك البانيان كما هما.
        """
        ctxt = {
            "entities": {},
            "disputed": {},
            "sources": {"src:x": {"title": "المغني"}},
            "texts": {"text:q": "سؤال"},
            "pages": {"src:x": {12: "نصُّ الصفحة كاملاً"}},
        }
        for i in range(30):
            q = f"qawl:faraid.x{i}.hanbali"
            ctxt["entities"][q] = {"id": q, "holder": "أحمد", "masala_id": "masala:m",
                                   "ruling": {"hukm": "WAJIB"}}
            ctxt["entities"][f"claim:{i}"] = {"id": f"claim:{i}", "subject_ref": q,
                                              "locus_ids": [f"locus:{i}"]}
            ctxt["entities"][f"locus:{i}"] = {"id": f"locus:{i}", "source_id": "src:x",
                                              "page": 12, "excerpt": "مقتطف"}
        ctxt["entities"]["masala:m"] = {"id": "masala:m", "question_key": "text:q"}
        it = iter(["reject"] * 40)

        class Fake:
            def __init__(self, *a, **k): pass
            def ask(self, *a, **k): return {"verdict": next(it)}, "fake"

        with mock.patch.object(adj, "Client", Fake), \
             mock.patch.object(adj, "_rows", lambda q: ROWS[:3]):
            self.assertEqual(1.0, adj.calibrate("faraid", n=20, ctxt=ctxt))

    def test_with_nothing_to_calibrate_on_it_still_refuses(self):
        """ولا تُتّخذ قلّةُ المادّة ذريعةً لتمرير الحَكَم بلا معايرة."""
        with self.assertRaises(Exhausted):
            self.calibrate(["reject"] * 20, rows=ROWS[:3])   # ولا مادّةَ أخرى في المدوّنة

    def test_adjudicate_says_why_and_stops_instead_of_crashing(self):
        with mock.patch.object(adj, "_rows", lambda q: ROWS), \
             mock.patch.object(adj, "_load", lambda p: {}), \
             mock.patch.object(adj, "calibrate", mock.Mock(side_effect=Exhausted("نفدت الحصة"))):
            self.assertEqual({}, adj.adjudicate("faraid"))

    def test_decisions_are_checkpointed_in_small_batches(self):
        """انقطاعُ شوطٍ طويل لا يعيد كل نداءات النموذج التي سبق دفعها."""
        rows = ROWS[:12]
        batches = []

        class Fake:
            def __init__(self, *a, **k): pass
            def ask(self, *a, **k): return {"verdict": "accept", "why": "يدل"}, "fake"

        with mock.patch.object(adj, "Client", Fake), \
             mock.patch.object(adj, "_rows", lambda q: rows), \
             mock.patch.object(adj, "_load", lambda p: {}), \
             mock.patch.object(adj, "_case", lambda ctxt, r: dict(CASE, qawl=r["qawl"])), \
             mock.patch.object(adj, "_apply", lambda pack, decisions: batches.append(list(decisions))):
            got = adj.adjudicate("faraid", skip_calibration=True)
        self.assertEqual(12, got["accept"])
        self.assertEqual([5, 5, 2], [len(b) for b in batches])


    def test_a_deadline_stops_asking_and_keeps_what_was_judged(self):
        """شوطٌ ذو سقفٍ صلب ينتهي بنقطة حفظٍ نظيفة لا بقطعٍ في منتصف كتابة (D-108)."""
        clock = iter(range(0, 1000, 10))
        batches = []

        class Fake:
            def __init__(self, *a, **k): pass
            def ask(self, *a, **k): return {"verdict": "accept", "why": "يدل"}, "fake"

        with mock.patch.object(adj, "Client", Fake), \
             mock.patch.object(adj.time, "monotonic", lambda: next(clock)), \
             mock.patch.object(adj, "_rows", lambda q: ROWS[:12]), \
             mock.patch.object(adj, "_load", lambda p: {}), \
             mock.patch.object(adj, "_case", lambda ctxt, r: dict(CASE, qawl=r["qawl"])), \
             mock.patch.object(adj, "_apply", lambda pack, decisions: batches.append(list(decisions))):
            got = adj.adjudicate("faraid", skip_calibration=True, deadline=35)
        self.assertEqual(3, got["accept"])
        self.assertEqual(3, sum(len(b) for b in batches), "ما حُكم فيه يُكتب")

if __name__ == "__main__":
    unittest.main()
