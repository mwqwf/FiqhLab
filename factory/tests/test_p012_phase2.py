"""P-012 المرحلة 2: أدواتُ الفكّ بالورقة العمياء — على مدوّناتٍ ومخازنَ مؤقّتة.

- زوجُ الحدّ (‏`trust.pair_problem`): دعوى بموضعين متتاليين — آخرُ متن صفحةٍ وأوّلُ متن التالية — وغيرُه انتقاءٌ مرفوض.
- إضافةُ المعسكر الساقط (‏`recast ingest` بجوابٍ `add`): قولٌ جديدٌ R0 في مسألةٍ محجوبةٍ وحدها، بلا تقاعد، والمسودّةُ
  المرفوضةُ تخرج من الطابور إلى السجلّ بنصّها؛ والحَكَمُ يرى شطري الزوج وصفحتيه.
- قيمةُ الجواب المضافة الآن (‏`curate revalue`): متغيّرُ `jawab` بنصوصه بلغتين، وكلُّ قولٍ حيٍّ قولٌ جديدٌ R0 بقيمته،
  ولا يبقى قولٌ حيٌّ بلا قيمة، و`dropped_var` لا يُوسم به متغيّرٌ يقرؤه قولٌ حيّ.
- مزوّرةُ «القيمة المبدَّلة» في الورقة العمياء وفي التدقيق البصريّ، والقيمةُ تُعرض لفظاً.
- أحكامُ الأوراق بصيغة المفتاح المجاور (‏`<d>.key.json` + `verdicts_*.json`) يقرؤها `recast` وكاشفُ المعسكرات.
- الشرح: الخلافُ في سؤال القيمة بالرمز والقيمة معاً، ولا تتغيّر حقائقُ مسألةٍ بلا قيمة.
"""
import json
import random
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import adjudicate as adj
from fiqhlab_factory import audit_visual as av
from fiqhlab_factory import camps, explain, recast
from fiqhlab_factory.claims import Corpus, check_values, load
from fiqhlab_factory.review import DISPUTE
from fiqhlab_factory.trust import excerpt_hash, pair_guard, pair_problem
from tests import test_recast as tr
from tests import test_value_answer as tva

SID = "src:kitab"
SEGS = [
    {"path": ["كتاب الفرائض", "باب"], "page": 10, "origin": "author", "text": "اول متن الصفحة العاشرة في الميراث"},
    {"path": ["كتاب الفرائض", "باب"], "page": 10, "origin": "author",
     "text": "وسط الكلام ثم قال وبالتشريك قال"},
    {"path": ["كتاب الفرائض", "باب"], "page": 10, "origin": "other_work", "text": "شرح كتاب اخر في الصفحة"},
    {"path": ["كتاب الفرائض", "باب"], "page": 11, "origin": "author", "text": "من فقهاء الامصار مالك والشافعي ثم كلام طويل"},
    {"path": ["كتاب الحج", "باب"], "page": 11, "origin": "author", "text": "كلام في الحج"},
]


def _locus(lid, page, exc, kitab="كتاب الفرائض"):
    return {"id": lid, "source_id": SID, "path": [kitab, "باب"], "page": page, "excerpt": exc,
            "excerpt_hash": excerpt_hash(exc)}


def _probe(*loci, model="anthropic:claude-agent"):
    c = Corpus()
    for lo in loci:
        c.entities[lo["id"]], c.types[lo["id"]] = lo, "Locus"
    k = {"id": "claim:x", "locus_ids": [lo["id"] for lo in loci], "status": "disputed",
         "extractor": {"model": model, "version": "v", "run": "t"}}
    c.entities["claim:x"], c.types["claim:x"] = k, "Claim"
    return c, k


class PairGuard(unittest.TestCase):
    def check(self, *loci, model="anthropic:claude-agent"):
        c, k = _probe(*loci, model=model)
        return pair_problem(c, k, cache={SID: SEGS})

    def test_tail_of_one_page_and_head_of_the_next_is_a_pair(self):
        self.assertIsNone(self.check(_locus("loc:a", 10, "ثم قال وبالتشريك قال"),
                                     _locus("loc:b", 11, "من فقهاء الامصار مالك")))

    def test_pages_must_be_consecutive_and_in_order(self):
        self.assertIn("متتاليتان", self.check(_locus("loc:a", 11, "من فقهاء الامصار مالك"),
                                              _locus("loc:b", 10, "ثم قال وبالتشريك قال")))

    def test_first_part_must_end_the_page_and_second_must_open_the_next(self):
        long_tail = dict(SEGS[1], text="ثم قال وبالتشريك قال " + "كلام " * 80)
        c, k = _probe(_locus("loc:a", 10, "ثم قال وبالتشريك قال"), _locus("loc:b", 11, "من فقهاء الامصار مالك"))
        self.assertIn("آخر متن", pair_problem(c, k, cache={SID: [SEGS[0], long_tail] + SEGS[2:]}))
        # الشطرُ الأوّل من أوّل مقطعٍ في الصفحة لا من آخرها: ليس شطرَ جملةٍ تعبر الحدّ
        self.assertIn("آخر متن", self.check(_locus("loc:a", 10, "اول متن الصفحة العاشرة"),
                                            _locus("loc:b", 11, "من فقهاء الامصار مالك")))
        late = dict(SEGS[3], text="كلام " * 80 + "من فقهاء الامصار مالك")
        c, k = _probe(_locus("loc:a", 10, "ثم قال وبالتشريك قال"), _locus("loc:b", 11, "من فقهاء الامصار مالك"))
        self.assertIn("أوّل متن", pair_problem(c, k, cache={SID: SEGS[:3] + [late] + SEGS[4:]}))

    def test_two_books_or_three_loci_are_refused(self):
        self.assertIn("كتابين", self.check(_locus("loc:a", 10, "ثم قال وبالتشريك قال"),
                                           _locus("loc:b", 11, "كلام في الحج", kitab="كتاب الحج")))
        self.assertIn("3 مواضع", self.check(_locus("loc:a", 10, "ثم قال وبالتشريك قال"),
                                            _locus("loc:b", 11, "من فقهاء الامصار مالك"),
                                            _locus("loc:c", 11, "مالك والشافعي")))

    def test_corroboration_loci_are_independent_witnesses_not_halves(self):
        self.assertIsNone(self.check(_locus("loc:a", 10, "اول متن الصفحة العاشرة"),
                                     _locus("loc:b", 11, "كلام في الحج", kitab="كتاب الحج"),
                                     model="deterministic:corroborate_sheet"))

    def test_guard_skips_retired_claims(self):
        c, k = _probe(_locus("loc:a", 11, "من فقهاء الامصار مالك"), _locus("loc:b", 10, "ثم قال وبالتشريك قال"))
        with tempfile.TemporaryDirectory() as tmp:
            tr._w(Path(tmp) / "kitab.jsonl", SEGS)
            self.assertEqual(1, len(pair_guard(c, Path(tmp))))
            k["status"] = "retired"
            self.assertEqual([], pair_guard(c, Path(tmp)))


class RecastAdd(tr._Base):
    """مسألةُ `_Base` محجوبةٌ `camp_lost:held` وفيها مسودّةٌ مرفوضة في الطابور لمعسكرٍ ساقط."""

    DRAFT = {"why": "مقتطف غير موجود في النص (INV-01)", "qawl": "qawl:faraid.b10.muba.other",
             "draft": {"madhhab": "other", "holder": "ابو ثور", "hukm": "JAIZ", "excerpt": "نص لا يوجد", "page": 9}}

    def setUp(self):
        super().setUp()
        rows = tr._r(self.part)
        for r in rows:
            if r.get("id") == tr.M:
                r["tags"] = ["camp_lost:held"]
        tr._w(self.part, rows)
        tr._w(self.queue, tr._r(self.queue) + [self.DRAFT])

    def add(self, aqwal, page=10, **kw):
        self.answer({"masala": tr.M, "add": True, "source": "src:kitab", "page": page,
                     "why": "معسكرٌ رُفض مقتطفُه عند الاستخراج", **kw, "aqwal": aqwal}, name="out_add.json")

    def test_a_lost_camp_is_added_r0_to_the_queue_and_nothing_retires(self):
        before = {k: v for k, v in self.ent().items()}
        self.add([{"who": "ابو ثور", "madhhab": "other", "hukm": "JAIZ", "conditions": {"const": True},
                   "excerpt": "وبه قال ابو ثور"}], resolves=["qawl:faraid.b10.muba.other"])
        s = self.ingest()
        self.assertEqual([], s["errors"])
        self.assertEqual([(tr.M, ["qawl:faraid.b10.muba.other"])], s["added"])
        e = self.ent()
        q = e["qawl:faraid.b10.muba.other"]
        k = e[q["claims"][0]]
        self.assertEqual(("R0", "disputed", "anthropic:claude-agent", "recast.add.v1"),
                         (q["trust"], k["status"], k["extractor"]["model"], k["extractor"]["version"]))
        for i, r in before.items():
            self.assertEqual(r.get("status"), e[i].get("status"), f"لا يُقاعَد شيء: {i}")
        queue = tr._r(self.queue)
        self.assertIn("qawl:faraid.b10.muba.other", {r["qawl"] for r in queue if r["why"] == DISPUTE})
        self.assertNotIn(self.DRAFT, queue, "المسودّةُ المحلولةُ تخرج من الطابور")
        log = tr._r(self.paths.log)[-1]
        self.assertEqual((True, [self.DRAFT]), (log["add"], log["resolved_drafts"]), "وتبقى بنصّها في السجلّ")
        self.assertIn("qawl:faraid.b10.muba.other", recast.born(self.paths))
        self.assertEqual([], load(self.base).errors)
        snap = self.snapshot()
        self.assertEqual([], self.ingest()["errors"])
        self.assertEqual(snap, self.snapshot(), "التكرارُ بلا أثر")

    def test_a_boundary_pair_is_one_claim_with_two_loci_and_the_arbiter_sees_both(self):
        self.add([{"who": "زفر", "madhhab": "other", "hukm": "JAIZ", "conditions": {"const": True},
                   "excerpts": ["وقال مالك لا يرث ولا يورث", "وقال احمد يرث ويورث"]}])
        self.assertEqual([], self.ingest()["errors"])
        e = self.ent()
        k = e[e["qawl:faraid.b10.muba.other"]["claims"][0]]
        self.assertEqual([10, 11], [e[li]["page"] for li in k["locus_ids"]])
        c = load(self.base)
        self.assertEqual([], pair_guard(c, self.store))
        ctxt = {"entities": {**{i: dict(x, entity=c.types[i]) for i, x in c.entities.items()}},
                "texts": {}, "sources": {}, "disputed": {"qawl:faraid.b10.muba.other": [k]},
                "pages": {"src:kitab": {10: "\n".join(tr.P10), 11: "\n".join(tr.P11)}}}
        case = adj._case(ctxt, {"qawl": "qawl:faraid.b10.muba.other"})
        self.assertIn("⟨ثم في أوّل ص11⟩", case["excerpt"])
        self.assertIn("— ص10 —", case["context"])
        self.assertIn(tr.P11[0], case["context"])

    def test_a_far_pair_or_an_unheld_masala_is_refused_and_nothing_written(self):
        snap = self.snapshot()
        self.add([{"who": "زفر", "madhhab": "other", "hukm": "JAIZ", "conditions": {"const": True},
                   "excerpts": ["اختلف اهل العلم في ميراث المعتق بعضه", "وقال احمد يرث ويورث"]}])
        self.assertTrue(any("آخر متن" in x for x in self.ingest()["errors"]))
        self.assertEqual(snap, self.snapshot())
        rows = tr._r(self.part)
        for r in rows:
            if r.get("id") == tr.M:
                r.pop("tags")
        tr._w(self.part, rows)
        self.add([{"who": "ابو ثور", "madhhab": "other", "hukm": "JAIZ", "conditions": {"const": True},
                   "excerpt": "وبه قال ابو ثور"}])
        self.assertTrue(any("محجوبة" in x for x in self.ingest()["errors"]))

    def test_a_twin_of_a_live_opinion_is_not_a_lost_camp(self):
        self.add([{"who": "", "madhhab": "maliki", "hukm": "LA_YAJUZ", "conditions": {"const": True},
                   "excerpt": "وقال مالك لا يرث ولا يورث"}])
        self.assertTrue(self.ingest()["errors"])
        self.add([{"who": "مالك", "madhhab": "maliki", "hukm": "LA_YAJUZ", "conditions": {"const": True},
                   "excerpt": "وقال مالك لا يرث ولا يورث"}], resolves=["qawl:faraid.b10.muba.zahiri"])
        self.assertTrue(any("resolves" in x for x in self.ingest()["errors"]))


class SiblingKeySheets(tr._Base):
    def test_verdicts_of_a_sheet_with_its_key_beside_it_are_read(self):
        d = self.tmp / "qa" / "adjudication" / "2026-10-22_x"
        d.mkdir(parents=True)
        (d.parent / "2026-10-22_x.key.json").write_text(json.dumps({"items": {"c001": {"qawl": tr.FRESH, "kind": "real"}}}),
                                                       encoding="utf-8")
        (d / "verdicts_01.json").write_text(json.dumps([{"id": "c001", "verdict": "abstain", "why": "مبهم"}]),
                                            encoding="utf-8")
        self.assertEqual(("2026-10-22_x", "abstain", "مبهم"), recast.last_verdicts(self.paths)[tr.FRESH])
        self.assertEqual("abstain", camps.verdicts_by_qawl(d.parent)[tr.FRESH][0]["verdict"])
        self.assertIsNone(camps.sheet_verdicts(self.tmp / "qa"), "لا مفتاحَ ولا أحكامَ ⇒ لا ورقة")


class _ValueBase(unittest.TestCase):
    """مثبّتُ `test_value_answer` وأدواتُه، بلا إعادة تشغيل اختباراته."""
    setUp = tva.ValueAnswer.setUp
    apply = tva.ValueAnswer.apply
    ent = tva.ValueAnswer.ent


class Revalue(_ValueBase):
    """مسألةُ القيمة في `test_value_answer` بمتغيّر جوابٍ جديدٍ تُضاف قيمُه الآن (القيودُ لا تقرؤه)."""

    OP = {"op": "revalue", "masala": tva.M, "why": "سؤالُ قيمةٍ بثلاثة معسكراتٍ لم يقرأ جوابَه قيد",
          "var": {"key": "method", "name": {"ar": "الطريقة", "en": "Method"},
                  "values": {"x": {"ar": "طريقة س", "en": "Method x"}, "y": {"ar": "طريقة ص", "en": "Method y"}}},
          "recode": {tva.A: {"value": "x"}, tva.B: {"value": "y"}, tva.C: {"value": "y"}}}

    def test_every_live_opinion_becomes_a_new_r0_opinion_with_its_value(self):
        s = self.apply([self.OP])
        self.assertEqual(3, len(s["recoded"]))
        e = self.ent()
        var = "var:faraid.m01.method"
        self.assertEqual(("enum", ["x", "y"], "jawab"), (e[var]["type"], e[var]["values"], e[var]["role"]))
        for lang in ("ar", "en"):
            self.assertEqual("machine", e[f"text:faraid.m01.method.name.value.x.{lang}"]["provenance"])
        for old, new in s["recoded"]:
            self.assertNotEqual(old, new, "INV-08: القيمةُ غيرُ مشهودةٍ في القيد فالقولُ جديد")
            self.assertEqual("R0", e[new]["trust"])
            self.assertEqual(var, e[new]["ruling"]["value"]["var"])
            self.assertEqual(e[old]["ruling"]["conditions"], e[new]["ruling"]["conditions"])
            self.assertTrue(all(e[k]["status"] == "disputed" for k in e[new]["claims"]))
            self.assertTrue(all(e[k]["status"] == "retired" for k in e[old]["claims"]))
        self.assertEqual({n for _, n in s["recoded"]}, {r["qawl"] for r in tr._r(self.queue) if r["why"] == DISPUTE})
        self.assertIn(var, e[tva.M]["variables"])
        self.assertEqual([], load(self.root).errors)
        self.assertEqual([], check_values(load(self.root)))
        self.assertEqual([], self.apply([self.OP])["recoded"], "معادٌ بلا أثر")

    def test_an_opinion_left_without_value_or_a_read_var_marked_dropped_is_refused(self):
        op = dict(self.OP, recode={tva.A: {"value": "x"}})
        with self.assertRaises(SystemExit):
            self.apply([op])
        with self.assertRaises(SystemExit):
            self.apply([dict(self.OP, drop_vars=[tva.VAR])])   # القيودُ تقرؤه بعدُ
        with self.assertRaises(SystemExit):
            self.apply([dict(self.OP, recode={**self.OP["recode"], tva.A: {"value": "x", "hukm": "LA_YAJUZ"}})])


class ValueForgery(unittest.TestCase):
    VALUES = {"var:v": [("two", "نصيب ذكرين"), ("four", "نصيب أربعة"), ("one", "نصيب ذكر")]}

    def test_sheet_value_forgery_swaps_to_another_value_of_the_same_variable(self):
        case = {"qawl": "q", "who": "شريك", "hukm": "WAJIB", "value": "نصيب أربعة",
                "value_ref": {"var": "var:v", "value": "four"}, "excerpt": "يوقف نصيب أربعة", "context": "يوقف نصيب أربعة"}
        f = adj._forge(case, "value", random.Random(1), [], self.VALUES)
        self.assertNotEqual("four", f["value_ref"]["value"])
        self.assertEqual(dict(self.VALUES["var:v"])[f["value_ref"]["value"]], f["value"])
        self.assertIsNone(adj._forge(dict(case, value_ref=None, value=""), "value", random.Random(1), [], self.VALUES))
        self.assertIsNone(adj._forge(case, "hukm", random.Random(1), [], self.VALUES), "رمزٌ سالبٌ مع قيمة يفضح نفسه")

    def test_visual_audit_shows_the_value_and_can_swap_it(self):
        ar = {"hukm": {"WAJIB": "واجب"}, "var": {}, "val": {("var:v", k): w for k, w in self.VALUES["var:v"]}}
        row = {"claim": "c", "qawl": "q", "masala": "m", "statement": "شريك: WAJIB", "holder": "شريك",
               "question": "ما مقدار ما يوقف للحمل؟", "value": {"var": "var:v", "value": "four"}, "excerpt": "e"}
        self.assertIn("«نصيب أربعة»", av.say_ruling(row, ar))
        plain = {k: v for k, v in row.items() if k != "value"}
        self.assertEqual("أن الحكم: واجب", av.say_ruling(plain, ar), "بندٌ بلا قيمةٍ لا يتغيّر سطرُه")
        ctx = {"vars": {"var:v": {"type": "enum", "values": ["two", "four", "one"]}}}
        pool = [row, dict(row, qawl="q2", holder="أحمد", value={"var": "var:v", "value": "two"})]
        self.assertTrue(av.forge(row, "value", random.Random(1), pool, ctx))
        self.assertNotIn(row["value"]["value"], ("four",))
        self.assertFalse(av.forge(dict(plain), "value", random.Random(1), pool, ctx))

    def test_visual_prompt_shows_both_halves_of_a_pair(self):
        ar = {"hukm": {}, "var": {}, "val": {}}
        row = {"statement": "مالك: THABIT", "holder": "مالك", "question": "هل يشرك؟", "page": 289,
               "excerpt": "وبالتشريك قال", "excerpt2": "من فقهاء الامصار مالك", "page2": 290}
        text = av.prompt_for(row, "بداية", ar, True)
        self.assertIn("«وبالتشريك قال» ثم في أوّل الصفحة 290: «من فقهاء الامصار مالك»", text)


class ExplainValue(_ValueBase):
    def test_a_value_question_with_one_code_is_disputed_by_its_values(self):
        self.apply([tva.VALUATE])
        c = load(self.root)
        qs = [q for q in c.of("Qawl") if q["masala_id"] == tva.M]
        facts = explain.facts_for(c, tva.M, qs, explain._context(c))
        self.assertEqual(["WAJIB"], facts["hukms"])
        self.assertTrue(facts["disputed"], "ثلاث قيمٍ برمزٍ واحد خلافٌ لا اتفاق")
        self.assertEqual({"نصيب ذكرين أو ابنتين", "نصيب أربعة", "نصيب ذكر"}, {q["value_ar"] for q in facts["aqwal"]})
        self.assertEqual(3, len(set(facts["claim_answer"].values())))

    def test_facts_of_a_masala_without_value_do_not_change(self):
        c = load(self.root)
        m = "masala:faraid.m02"
        qs = [q for q in c.of("Qawl") if q["masala_id"] == m]
        facts = explain.facts_for(c, m, qs, explain._context(c))
        self.assertNotIn("claim_answer", facts)
        self.assertFalse(any("value" in q for q in facts["aqwal"]))


if __name__ == "__main__":
    unittest.main()
