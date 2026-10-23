"""قيمةُ الجواب (P-012 المرحلة 1 · D-147): سؤالُ قيمةٍ بثلاثة معسكرات («ما مقدار ما يوقف للحمل؟») رُمِّز جوابُه
قيداً على متغيّرٍ معدود والرمزُ WAJIB للجميع ⇒ يُنقل الجوابُ إلى `ruling.value` بالمعرّف نفسه.

- `curate valuate`: المعرّفُ نفسُه وسطرُ `history` (القيمةُ مشهودةٌ في القيد)، والقيدُ والصفُّ بلا المتغيّر، ودورُه `jawab`؛
  ويرفض قولاً لم يقرأ المتغيّر (قولٌ جديدٌ R0 — المرحلة 2) ورمزاً سالباً.
- `claims.check_values`: القيمةُ من `values` متغيّرٍ `jawab` من مسألته برمزٍ موجب، ومتغيّرُ الجواب لا يُقرأ في قيد.
- `value_questions.value_guard`: لا قولَ حيّاً بلا قيمة في مسألةٍ جوابُها قيمة.
- `curate release`: لا يُرفع الحجبُ والحرّاسُ تنطق، ويُرفع بعد `valuate`؛ ولا يمسّ وسماً غيرَ وسمَي الحجب.
- `lint_claims`: «ما مقدار…» بلا «هل» لا يُعدّ سؤالاً غيرَ ثنائيّ إذا كانت كلُّ أقواله الحيّة بقيمة.
"""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import curate, lint_claims, pack, trust, value_questions
from fiqhlab_factory.claims import check_values, load, ruling_key
from tests.test_audit import pack_dir
from tests.test_d105_resolution import _jsonl, _write

M = "masala:faraid.m01"
VAR = "var:faraid.amount"
A, B, C = "qawl:faraid.m01.maliki", "qawl:faraid.m01.other", "qawl:faraid.m01.hanbali"


def _fixture(root: Path) -> Path:
    base = pack_dir(root / "claims", n=3)
    part = base / "faraid" / "part.jsonl"
    rows = _jsonl(part)
    for r in rows:
        if r.get("id") == M:
            r.update(variables=[VAR], tags=["value_question:held"])
        if r.get("id") == A:
            r["ruling"] = {"hukm": "WAJIB", "conditions": {"var": VAR, "op": "eq", "value": "two"}}
        if r.get("id") == "text:m01.q.ar":
            r["body"] = "ما مقدار ما يوقف للحمل؟"
    rows.append({"entity": "Variable", "id": VAR, "name_key": "text:amount.name", "type": "enum",
                 "values": ["two", "four", "one"], "role": "shart"})
    for s, b in (("", "القدر الموقوف"), (".value.two", "نصيب ولدين"), (".value.four", "نصيب أربعة"),
                 (".value.one", "نصيب ذكر")):
        for lang in ("ar", "en"):
            rows.append({"entity": "Text", "id": f"text:amount.name{s}.{lang}", "key": f"text:amount.name{s}",
                         "owner_ref": VAR, "kind": "name", "lang": lang, "level": "student",
                         "body": b if lang == "ar" else f"en{s}", "provenance": "human" if lang == "ar" else "machine",
                         "source_lang": "ar"})
    rows.append({"entity": "Text", "id": "text:m01.q.en", "key": "text:m01.q", "owner_ref": M, "kind": "question",
                 "lang": "en", "level": "student", "body": "How much is reserved?", "provenance": "machine",
                 "source_lang": "ar"})
    for qid, madhhab, holder, val, page in ((B, "other", "شريك", "four", 60), (C, "hanbali", "أحمد", "one", 61)):
        exc = f"وقال {holder} يوقف نصيب {val} في هذه المسالة"
        lid, cid = f"loc:{madhhab}", f"claim:{madhhab}"
        rows += [
            {"entity": "Locus", "id": lid, "source_id": "src:bidayat-al-mujtahid", "path": ["كتاب الفرائض"],
             "page": page, "excerpt": exc, "excerpt_hash": trust.excerpt_hash(exc)},
            {"entity": "Claim", "id": cid, "kind": "attribution", "subject_ref": qid, "statement": f"{holder}: WAJIB",
             "locus_ids": [lid], "extractor": {"model": "m", "version": "m3.v1", "run": "t"},
             "verifier": {"models": ["v"], "agree": True}, "trust": "R1", "status": "active"},
            {"entity": "Qawl", "id": qid, "masala_id": M, "madhhab": madhhab, "holder": holder,
             "rank_in_madhhab": "unknown", "trust": "R1", "claims": [cid],
             "ruling": {"hukm": "WAJIB", "conditions": {"var": VAR, "op": "eq", "value": val}}},
        ]
    for qid, scope, val in ((A, "maliki", "two"), (B, "other", "four"), (C, "hanbali", "one")):
        rows.append({"entity": "DecisionTable", "masala_id": M, "source_scope": scope, "default": "UNKNOWN",
                     "rows": [{"when": {"var": VAR, "op": "eq", "value": val}, "then": "WAJIB", "qawl_id": qid}]})
    _write(part, rows)
    return base


VALUATE = {"op": "valuate", "masala": M, "var": VAR, "why": "سؤالُ قيمةٍ بثلاثة معسكرات",
           "value_texts": {"two": {"ar": "نصيب ذكرين أو ابنتين"}}}
RELEASE = {"op": "release", "masala": M, "why": "صيغ الجوابُ قيمةً"}


class ValueAnswer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = _fixture(Path(tmp.name))
        self.part = self.root / "faraid" / "part.jsonl"
        self.queue = self.root.parent / "queue.jsonl"
        _write(self.queue, [])

    def apply(self, ops):
        quiet = lambda c, store=None, exempt=None: []   # حارسا القائل والتفصيل يقرآن المخزنَ الحقيقيّ: خارج هذه الوحدة
        with mock.patch.object(trust, "verified_loci", lambda c, store=None: {k: None for k in c.entities
                                                                               if k.startswith("loc:")}), \
                mock.patch.object(lint_claims, "guard", quiet), \
                mock.patch.object(lint_claims, "split_rulings_guard", quiet), \
                mock.patch.object(lint_claims, "load_store", lambda base=None: {}):
            return curate.apply(ops, base=self.root, queue_path=self.queue, stamp="2026-10-22")

    def ent(self):
        return {r.get("id") or f"table:{r['masala_id']}@{r['source_scope']}": r
                for f in (self.root / "faraid").glob("*.jsonl") for r in _jsonl(f)}

    def test_the_held_masala_is_an_opinion_variable_before(self):
        (f,) = value_questions.scan(load(self.root))
        self.assertEqual((M, VAR, 3), (f["masala"], f["var"], len(f["camps"])))

    def test_valuate_keeps_the_ids_and_moves_the_answer_to_value(self):
        s = self.apply([VALUATE])
        self.assertEqual(sorted([(A, "two"), (B, "four"), (C, "one")]), sorted(s["valued"]))
        e = self.ent()
        for qid, val in ((A, "two"), (B, "four"), (C, "one")):
            self.assertEqual({"hukm": "WAJIB", "conditions": {"const": True}, "value": {"var": VAR, "value": val}},
                             e[qid]["ruling"])
            self.assertEqual("R1", e[qid]["trust"], "لا R0: القولُ هو هو")
        self.assertEqual("jawab", e[VAR]["role"])
        self.assertIn("المعرّفُ نفسُه", e["claim:other"]["history"][-1])
        self.assertEqual("active", e["claim:other"]["status"])
        self.assertEqual({"const": True}, e[f"table:{M}@other"]["rows"][0]["when"])
        self.assertEqual(("نصيب ذكرين أو ابنتين", "machine"),
                         (e["text:amount.name.value.two.ar"]["body"], e["text:amount.name.value.two.ar"]["provenance"]))
        self.assertEqual([], load(self.root).errors)
        self.assertEqual([], [x for x in value_questions.scan(load(self.root)) if x["masala"] == M])
        before = self.part.read_text(encoding="utf-8")
        self.assertEqual([], self.apply([VALUATE])["valued"], "معادٌ بلا أثر")
        self.assertEqual(before, self.part.read_text(encoding="utf-8"))

    def test_valuate_refuses_an_answer_not_witnessed_in_the_condition(self):
        rows = _jsonl(self.part)
        for r in rows:
            if r.get("id") == B:
                r["ruling"]["conditions"] = {"const": True}
        _write(self.part, rows)
        before = self.part.read_text(encoding="utf-8")
        with self.assertRaises(SystemExit) as cm:
            self.apply([VALUATE])
        self.assertIn("المرحلة 2", str(cm.exception))
        self.assertEqual(before, self.part.read_text(encoding="utf-8"))

    def _value_outside_enum(self):
        """قيدُ C يقرأ قيمةً كتبها المستخرجُ ولم يكتبها في `values` (عيبُ b298.akthar_zaman_al_haml)."""
        rows = _jsonl(self.part)
        for r in rows:
            if r.get("id") == C:
                r["ruling"]["conditions"] = {"var": VAR, "op": "eq", "value": "six"}
            if r.get("entity") == "DecisionTable" and r["rows"][0]["qawl_id"] == C:
                r["rows"][0]["when"] = {"var": VAR, "op": "eq", "value": "six"}
        _write(self.part, rows)

    def test_valuate_adds_a_value_witnessed_in_the_condition(self):
        self._value_outside_enum()
        with self.assertRaises(SystemExit) as cm:
            self.apply([VALUATE])
        self.assertIn(C, str(cm.exception), "بلا add_values: القيدُ لا يصدق أبداً فلا قيمةَ واحدة")
        op = dict(VALUATE, add_values={"six": {"ar": "نصيب ستة", "en": "Six shares"}})
        s = self.apply([op])
        self.assertEqual([(VAR, "six")], s["added_values"])
        e = self.ent()
        self.assertEqual(["two", "four", "one", "six"], e[VAR]["values"])
        self.assertEqual({"var": VAR, "value": "six"}, e[C]["ruling"]["value"])
        self.assertEqual(("R1", "active"), (e[C]["trust"], e["claim:hanbali"]["status"]), "المعرّفُ نفسُه بلا R0")
        self.assertEqual(("نصيب ستة", "machine"), (e["text:amount.name.value.six.ar"]["body"],
                                                 e["text:amount.name.value.six.ar"]["provenance"]))
        self.assertEqual([], load(self.root).errors)
        before = self.part.read_text(encoding="utf-8")
        self.assertEqual([], self.apply([op])["added_values"], "معادٌ بلا أثر")
        self.assertEqual(before, self.part.read_text(encoding="utf-8"))

    def test_add_values_refuses_a_value_no_condition_reads(self):
        self._value_outside_enum()
        before = self.part.read_text(encoding="utf-8")
        for add, why in (({"six": {"ar": "ستة", "en": "six"}, "nine": {"ar": "تسعة", "en": "nine"}}, "ليست مشهودةً"),
                         ({"six": {"ar": "ستة"}}, "بالعربية والإنجليزية")):
            with self.assertRaises(SystemExit) as cm:
                self.apply([dict(VALUATE, add_values=add)])
            self.assertIn(why, str(cm.exception))
            self.assertEqual(before, self.part.read_text(encoding="utf-8"))

    def test_valuate_refuses_a_negative_code(self):
        rows = _jsonl(self.part)
        for r in rows:
            if r.get("id") == B:
                r["ruling"]["hukm"] = "LA_YAJUZ"
        _write(self.part, rows)
        with self.assertRaises(SystemExit) as cm:
            self.apply([VALUATE])
        self.assertIn("LA_YAJUZ", str(cm.exception))

    def test_release_is_refused_while_the_guards_speak_and_granted_after_valuate(self):
        before = self.part.read_text(encoding="utf-8")
        with self.assertRaises(SystemExit) as cm:
            self.apply([RELEASE])
        self.assertIn(VAR, str(cm.exception))
        self.assertEqual(before, self.part.read_text(encoding="utf-8"), "رُدّت الملفّات")
        s = self.apply([VALUATE, RELEASE])
        self.assertEqual([(M, ["value_question:held"])], s["released"])
        self.assertNotIn("tags", self.ent()[M])
        p = pack.pack_corpus("faraid", base=self.root)
        self.assertIn(M, p.entities)
        self.assertEqual({"two", "four", "one"}, {p.entities[q]["ruling"]["value"]["value"] for q in (A, B, C)})
        self.assertIn(VAR, p.entities, "متغيّرُ الجواب يُشحن مع مسألته")
        self.assertEqual([], value_questions.value_guard(p) + value_questions.guard(p) + pack.held_guard(p))

    def test_release_touches_only_the_two_hold_tags(self):
        rows = _jsonl(self.part)
        for r in rows:
            if r.get("id") == M:
                r["tags"] = ["value_question:held", "unformulated:qawl:faraid.m01.x"]
        _write(self.part, rows)
        self.apply([VALUATE, RELEASE])
        self.assertEqual(["unformulated:qawl:faraid.m01.x"], self.ent()[M]["tags"])

    def test_value_shape_is_checked_on_load(self):
        self.apply([VALUATE])
        good = load(self.root)
        self.assertEqual([], check_values(good))

        def broken(edit):
            c = copy.deepcopy(good)
            edit(c)
            return " ".join(check_values(c))
        def outside(c): c.entities[B]["ruling"]["value"]["value"] = "nine"
        def negative(c): c.entities[B]["ruling"]["hukm"] = "MUNTAFI"
        def read(c): c.entities[B]["ruling"]["conditions"] = {"var": VAR, "op": "eq", "value": "four"}
        def fact(c): c.entities[VAR]["role"] = "shart"
        self.assertIn("ليست من قيم", broken(outside))
        self.assertIn("MUNTAFI", broken(negative))
        self.assertIn("متغيّرَ الجواب", broken(read))
        self.assertIn("دورُه ليس jawab", broken(fact))

    def test_a_live_opinion_without_value_is_guarded(self):
        self.apply([VALUATE])
        c = load(self.root)
        self.assertEqual([], value_questions.value_guard(c))
        r = c.entities[B]["ruling"]
        c.entities[B]["ruling"] = {k: v for k, v in r.items() if k != "value"}
        (line,) = value_questions.value_guard(c)
        self.assertIn(B, line)

    def test_compound_key_splits_a_false_agreement(self):
        self.apply([VALUATE])
        c = load(self.root)
        self.assertEqual(3, len({ruling_key(c.entities[q]["ruling"]) for q in (A, B, C)}))
        self.assertEqual("WAJIB", ruling_key({"hukm": "WAJIB", "conditions": {"const": True}}))
        # تناقضٌ لقائلٍ واحدٍ من المصدر نفسه بقيمتين مختلفتين يُنذر به كما يُنذر برمزين
        c.entities[C] = dict(c.entities[C], madhhab="other", holder="شريك")
        self.assertTrue([e for e in trust.consistency(c) if B in e and C in e])

    def test_wh_question_of_a_valued_masala_is_not_nonbinary_nor_no_hal(self):
        c = load(self.root)
        mid_hits = lambda c: ([x for x in lint_claims.nonbinary(c) if x["masala"] == M],
                              [x for x in lint_claims.compound_questions(c)["hits"] if x["masala"] == M])
        nb, cq = mid_hits(c)
        self.assertTrue(nb and cq, "قبل القيمة: «ما مقدار» بحكمٍ واحد غيرُ ثنائيّ وبلا «هل»")
        self.apply([VALUATE])
        self.assertEqual(([], []), mid_hits(load(self.root)))


if __name__ == "__main__":
    unittest.main()
