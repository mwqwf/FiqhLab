"""أسئلةُ القيمة المرمَّزة ثنائياً (D-128): «هل فرضُ البنتين الثلثان أم النصف؟» بحكمٍ ثنائيّ جعل قولَ الجمهور
(الثلثان) وقولَ ابن عباس (النصف) كليهما THABIT ⇒ «الأقوال المدخلة كلها: ثابت» في الواجهة وتمرينٌ خاطئ الجواب.

- `curate reframe`: السؤالُ ثنائيٌّ بلغتيه في مفتاحه، وكلُّ قولٍ يتغيّر رمزُه قولٌ جديدٌ R0 إلى الطابور (INV-08)،
  ودعاوى التعاضد لا تُنقل، والمركّبُ يُسقط بوسم `unformulated:`، والشرحُ يُفكّ ربطُه.
- `curate hold`: وسمُ `value_question:held` ⇐ لا تُشحن المسألة، وعدّادٌ في البيان، وحارسٌ يمنع تسرّبها.
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import curate, pack, trust, value_questions
from fiqhlab_factory.claims import Corpus, load
from fiqhlab_factory.review import DISPUTE
from tests.test_audit import pack_dir
from tests.test_d105_resolution import _jsonl, _write

M = "masala:faraid.m01"
JUMHUR, IBN_ABBAS = "qawl:faraid.m01.maliki", "qawl:faraid.m01.other"
Q_AR, Q_EN = "هل فرضُ البنتين الثلثان؟", "Is the share of two daughters two-thirds?"


class Reframe(unittest.TestCase):
    """مسألةٌ فيها معسكران متضادّان كلاهما THABIT، ولقول ابن عباس دعوى تعاضدٍ على موضعٍ ثانٍ."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pack_dir(Path(tmp.name) / "claims", n=3)
        self.part = self.root / "faraid" / "part.jsonl"
        rows = _jsonl(self.part)
        for r in rows:
            if r.get("id") == JUMHUR:
                r["ruling"]["hukm"] = "THABIT"
        exc = "وروي عن ابن عباس انه قال للبنتين النصف في هذه المسالة"
        exc2 = "الا رواية شذت عن ابن عباس ان فرضهما النصف في المسالة"
        rows += [
            {"entity": "Locus", "id": "loc:ia", "source_id": "src:bidayat-al-mujtahid", "path": ["كتاب الفرائض"],
             "page": 40, "excerpt": exc, "excerpt_hash": trust.excerpt_hash(exc)},
            {"entity": "Locus", "id": "loc:ia2", "source_id": "src:bidayat-al-mujtahid", "path": ["كتاب الفرائض"],
             "page": 41, "excerpt": exc2, "excerpt_hash": trust.excerpt_hash(exc2)},
            {"entity": "Claim", "id": "claim:ia", "kind": "attribution", "subject_ref": IBN_ABBAS,
             "statement": "ابن عباس: THABIT", "locus_ids": ["loc:ia"],
             "extractor": {"model": "m", "version": "m3.v1", "run": "t"},
             "verifier": {"models": ["v"], "agree": True}, "trust": "R1", "status": "active"},
            {"entity": "Claim", "id": "claim:ia2", "kind": "attribution", "subject_ref": IBN_ABBAS,
             "statement": "ابن عباس: THABIT", "locus_ids": ["loc:ia2"],
             "extractor": {"model": "deterministic:corroborate_sheet", "version": "cs-v1", "run": "t"},
             "verifier": {"models": ["arbiter:x"], "agree": True}, "trust": "R1", "status": "active"},
            {"entity": "Qawl", "id": IBN_ABBAS, "masala_id": M, "madhhab": "other", "holder": "ابن عباس",
             "rank_in_madhhab": "unknown", "ruling": {"hukm": "THABIT", "conditions": {"const": True}},
             "trust": "R1", "claims": ["claim:ia", "claim:ia2"]},
            {"entity": "Text", "id": "text:m01.q.en", "key": "text:m01.q", "owner_ref": M, "kind": "question",
             "lang": "en", "level": "student", "body": "Two-thirds or one-half?", "provenance": "machine",
             "source_lang": "ar"},
            {"entity": "DecisionTable", "masala_id": M, "source_scope": "other",
             "rows": [{"when": {"const": True}, "then": "THABIT", "qawl_id": IBN_ABBAS}], "default": "UNKNOWN"},
        ]
        for r in rows:   # نصُّ السؤال بـ«أم» كما استُخرج
            if r.get("id") == "text:m01.q.ar":
                r.update(body="ما فرضُ البنتين: الثلثان أم النصف؟", provenance="machine+verified")
        _write(self.part, rows)
        self.queue = self.root.parent / "queue.jsonl"
        _write(self.queue, [])

    def apply(self, ops):
        with mock.patch.object(trust, "verified_loci", lambda c, store=None: {k: None for k in c.entities
                                                                               if k.startswith("loc:")}):
            return curate.apply(ops, base=self.root, queue_path=self.queue, stamp="2026-09-30")

    def ent(self):
        return {r.get("id") or f"table:{r['masala_id']}@{r['source_scope']}": r
                for f in (self.root / "faraid").glob("*.jsonl") for r in _jsonl(f)}

    def op(self, **kw):
        return dict({"op": "reframe", "masala": M, "question_ar": Q_AR, "question_en": Q_EN,
                     "recode": {IBN_ABBAS: {"hukm": "MUNTAFI"}}, "why": "سؤالُ قيمة"}, **kw)

    def test_recode_is_a_new_R0_opinion_in_the_queue_and_the_old_retires(self):
        s = self.apply([self.op()])
        new = "qawl:faraid.m01.other.2"
        self.assertEqual([(IBN_ABBAS, new)], s["recoded"])
        e = self.ent()
        # السؤالُ ثنائيٌّ بلغتيه في مفتاحه، و`machine` بصدق (لم يشهد عليه محقّق)
        self.assertEqual((Q_AR, "machine"), (e["text:m01.q.ar"]["body"], e["text:m01.q.ar"]["provenance"]))
        self.assertEqual(Q_EN, e["text:m01.q.en"]["body"])
        nq, old = e[new], e[IBN_ABBAS]
        self.assertEqual(("MUNTAFI", "R0", "ابن عباس"), (nq["ruling"]["hukm"], nq["trust"], nq["holder"]))
        self.assertEqual({"const": True}, nq["ruling"]["conditions"])
        # ⛔ دعواه الأصليّة وحدها، `disputed` بلا مدقّق — لا تُرفع إلا بورقةٍ عمياء
        (k,) = [e[x] for x in nq["claims"]]
        self.assertEqual((["loc:ia"], "disputed", {"models": [], "agree": False}, "R0"),
                         (k["locus_ids"], k["status"], k["verifier"], k["trust"]))
        self.assertEqual("ابن عباس: MUNTAFI", k["statement"])
        self.assertEqual(curate.REFRAME_WRITER, k["extractor"]["model"])
        # والقديمُ: دعواه ودعوى التعاضد متقاعدتان بسببٍ، وقولُه R0 فيُخرجه `drop_rejected`
        self.assertEqual(["retired", "retired"], [e[x]["status"] for x in old["claims"]])
        self.assertTrue(all(curate.REFRAME_MARK in e[x]["history"][-1] for x in old["claims"]))
        self.assertEqual("R0", old["trust"])
        self.assertIn(IBN_ABBAS, pack.rejected_qawls(load(self.root)))
        self.assertNotIn("table:masala:faraid.m01@other", e)
        # وقولُ الجمهور لم يتغيّر رمزُه: يبقى بمعرّفه ورتبته
        self.assertEqual(("THABIT", "R1"), (e[JUMHUR]["ruling"]["hukm"], e[JUMHUR]["trust"]))
        (item,) = _jsonl(self.queue)
        self.assertEqual((DISPUTE, new, IBN_ABBAS), (item["why"], item["qawl"], item["recoded_from"]))
        self.assertEqual(e["loc:ia"]["excerpt"], item["excerpt"])
        self.assertEqual([], load(self.root).errors)

    def test_reapplying_changes_nothing(self):
        self.apply([self.op()])
        before = {f: f.read_text(encoding="utf-8") for f in (self.root / "faraid").glob("*.jsonl")}
        again = self.apply([self.op()])
        self.assertEqual(([], 0), (again["recoded"], again["questions"]))
        self.assertEqual(before, {f: f.read_text(encoding="utf-8") for f in (self.root / "faraid").glob("*.jsonl")})
        self.assertEqual(1, len(_jsonl(self.queue)))

    def test_replaying_onto_a_masala_retired_after_its_reframe_is_a_no_op(self):
        # b46.fard_al_ibnatayn: أُعيدت صياغتُها ثم دُمجت، فإعادةُ الخطّة كاملةً لا تنقطع عندها
        self.apply([self.op()])
        rows = _jsonl(self.part)
        for r in rows:
            if r.get("id") == M:
                r["status"] = "retired"
        _write(self.part, rows)
        before = self.part.read_text(encoding="utf-8")
        again = self.apply([self.op()])
        self.assertEqual(([], 0), (again["recoded"], again["questions"]))
        self.assertEqual(before, self.part.read_text(encoding="utf-8"))
        # ⛔ ونصٌّ لم يُطبَّق على مسألةٍ متقاعدة يبقى رفضاً
        with self.assertRaises(SystemExit):
            self.apply([self.op(question_ar="هل فرضُ البنتين الثلثان دائماً؟")])

    def test_refusals_leave_the_files_as_they_were(self):
        snap = self.part.read_text(encoding="utf-8")
        bad = [
            self.op(question_ar="هل فرضُ البنتين الثلثان أم النصف؟"),              # ما زال سؤالَ قيمة
            self.op(question_en=""),                                                 # INV-11: مفتاح × لغة
            self.op(recode={IBN_ABBAS: {"hukm": "THABIT"}}),                         # لا تغيير ⇒ لا معرّفَ جديد
            self.op(recode={IBN_ABBAS: {"hukm": "NAAM"}}),                           # رمزٌ غيرُ مسموح
            self.op(recode={"qawl:faraid.m02.maliki": {"hukm": "MUNTAFI"}}),         # من مسألةٍ أخرى
            self.op(recode={IBN_ABBAS: {"hukm": "MUNTAFI", "rank": "mashhur"}}),     # الرتبةُ من النصّ وحده
            self.op(why=""),
        ]
        for op in bad:
            with self.subTest(op=op), self.assertRaises(SystemExit):
                self.apply([op])
            self.assertEqual(snap, self.part.read_text(encoding="utf-8"))

    def test_a_mother_named_in_the_question_is_not_the_conjunction(self):
        self.apply([self.op(question_ar="هل يُسوّى بين الذكور والإناث (كخال وخالة أو ولد أم)؟")])
        self.assertIn("ولد أم)", self.ent()["text:m01.q.ar"]["body"])

    def test_same_madhhab_opposite_codes_must_be_ranked_from_text(self):
        """قولان للمذهب الواحد بقيدٍ واحد صارا متضادَّين: يمرّان الآن R0 ويحمرّ الاتّساقُ بعد التحكيم —
        فيُمتحنان كأنهما قُبلا، ويُرفض الشوطُ إلا بوسمهما روايتين من نصّهما."""
        rows = _jsonl(self.part)
        for r in rows:
            if r.get("id") == IBN_ABBAS:
                r.update(madhhab="maliki", holder="مالك (رواية)")
        _write(self.part, rows)
        snap = self.part.read_text(encoding="utf-8")
        op = self.op(recode={IBN_ABBAS: {"hukm": "MUNTAFI"}})
        with self.assertRaises(SystemExit) as cm:
            self.apply([op])
        self.assertIn(JUMHUR, str(cm.exception))          # سببُ الردّ الاتّساقُ لا فسادُ المخطط
        self.assertNotIn("إحالة", str(cm.exception))
        self.assertEqual(snap, self.part.read_text(encoding="utf-8"), "رُدّت الملفّات")
        ok = self.op(recode={IBN_ABBAS: {"hukm": "MUNTAFI", "rank": "riwaya"},
                             JUMHUR: {"hukm": "LA_YAJUZ", "rank": "riwaya"}})
        s = self.apply([ok])
        self.assertEqual(2, len(s["recoded"]))
        e = self.ent()
        self.assertEqual({"riwaya"}, {e[n]["rank_in_madhhab"] for _, n in s["recoded"]})

    def test_composite_opinion_is_dropped_and_the_masala_marked(self):
        s = self.apply([self.op(recode={}, drop={IBN_ABBAS: "مركّبٌ لا يُقال برمزٍ واحد"})])
        self.assertEqual([IBN_ABBAS], s["dropped"])
        e = self.ent()
        self.assertIn(f"unformulated:{IBN_ABBAS}", e[M]["tags"])
        self.assertEqual(["retired", "retired"], [e[x]["status"] for x in e[IBN_ABBAS]["claims"]])
        with self.assertRaises(SystemExit):   # ولا إسقاطَ بلا سبب
            self.apply([self.op(recode={}, drop={JUMHUR: ""})])

    def test_an_explained_masala_is_unlinked_from_its_explanation(self):
        rows = _jsonl(self.part)
        key = "text:m01.explain_simple.v1"
        for r in rows:
            if r.get("id") == M:
                r["explain_simple_key"] = key
        rows += [{"entity": "Text", "id": f"{key}.{lang}", "key": key, "owner_ref": M, "kind": "explain_simple",
                  "lang": lang, "level": "simple", "body": "شرح" if lang == "ar" else "note",
                  "provenance": "machine", "source_lang": "ar"} for lang in ("ar", "en")]
        _write(self.part, rows)
        s = self.apply([self.op()])
        self.assertEqual([(M, "explain_simple_key")], s["unlinked"])
        self.assertNotIn("explain_simple_key", self.ent()[M])
        # السؤالُ وحده (بلا تغيير رمز) لا يفكّ الشرح
        self.assertEqual([], self.apply([self.op(recode={})])["unlinked"])


class Hold(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pack_dir(Path(tmp.name) / "claims", n=3)
        self.queue = self.root.parent / "queue.jsonl"
        _write(self.queue, [])

    def hold(self, why="سؤالُ قيمةٍ لم يُصَغ — P-012"):
        return curate.apply([{"op": "hold", "masala": M, "why": why}], base=self.root, queue_path=self.queue,
                            stamp="2026-09-30")

    def test_held_masala_is_tagged_once_and_needs_a_reason(self):
        with self.assertRaises(SystemExit):
            self.hold(why="")
        self.assertEqual(1, self.hold()["held"])
        self.assertEqual(0, self.hold()["held"])
        m = next(r for r in _jsonl(self.root / "faraid" / "part.jsonl") if r.get("id") == M)
        self.assertEqual([curate.HELD], m["tags"])

    def test_pack_leaves_it_out_counts_it_and_guards_against_a_leak(self):
        self.hold()
        c = pack.pack_corpus("faraid", base=self.root)
        self.assertEqual([M], c.held)
        self.assertNotIn(M, c.entities)
        self.assertNotIn("qawl:faraid.m01.maliki", c.entities)
        self.assertNotIn("claim:l01", c.entities)
        self.assertIn("masala:faraid.m02", c.entities)
        self.assertEqual([], pack.held_guard(c))
        # ⛔ الحارس: لو تسرّبت (بناءٌ من مدوّنةٍ لم تمرّ بـ`pack_corpus`) لمنع الشحن
        raw = load(self.root)
        self.assertEqual({f"{M}: مسألةُ سؤالِ قيمةٍ محجوبة ({curate.HELD}) تسرّبت إلى الحزمة",
                          f"qawl:faraid.m01.maliki: قولٌ لمسألةٍ محجوبة ({curate.HELD}) في الحزمة"},
                         set(pack.held_guard(raw)))

    def test_manifest_declares_the_count(self):
        self.hold()
        c = pack.pack_corpus("faraid", base=self.root)
        with tempfile.TemporaryDirectory() as out:
            m = pack.build("faraid_t", c, Path(out), dev=True)
        self.assertEqual(1, m["value_question_held"])


if __name__ == "__main__":
    unittest.main()


def _opinion_fixture(root: Path) -> Path:
    """مسألةٌ فيها متغيّرُ رأي (قاعدةُ القسمة: تفاضل/تسوية) بحكمٍ واحد لروايتين، ومشروحة، وتقرأ واقعةً حقيقيّة معه."""
    base = pack_dir(root / "claims", n=3)
    part = base / "faraid" / "part.jsonl"
    rows = _jsonl(part)
    rule, fact = "var:faraid.rule", "var:faraid.v01"
    exc2 = "والرواية الاخرى هو بينهما على التسوية في هذه المسالة"
    key = "text:m01.explain_simple.v1"
    for r in rows:
        if r.get("id") == M:
            r.update(variables=sorted([fact, rule]), explain_simple_key=key)
        if r.get("id") == JUMHUR:
            r.update(madhhab="hanbali", holder="أحمد (رواية)", ruling={"hukm": "JAIZ", "conditions": {"all": [
                {"var": fact, "op": "eq", "value": True}, {"var": rule, "op": "eq", "value": "tafdil"}]}})
    rows += [
        {"entity": "Variable", "id": rule, "name_key": "text:rule.name", "type": "enum", "values": ["tafdil", "taswiya"]},
        {"entity": "Text", "id": "text:m01.q.en", "key": "text:m01.q", "owner_ref": M, "kind": "question",
         "lang": "en", "level": "student", "body": "Preference or equality?", "provenance": "machine", "source_lang": "ar"},
        *[{"entity": "Text", "id": f"text:rule.name{s}.ar", "key": f"text:rule.name{s}", "owner_ref": rule, "kind": "name",
           "lang": "ar", "level": "student", "body": b, "provenance": "human", "source_lang": "ar"}
          for s, b in (("", "قاعدة القسمة"), (".value.tafdil", "التفاضل"), (".value.taswiya", "التسوية"))],
        {"entity": "Locus", "id": "loc:t2", "source_id": "src:bidayat-al-mujtahid", "path": ["كتاب الفرائض"],
         "page": 50, "excerpt": exc2, "excerpt_hash": trust.excerpt_hash(exc2)},
        {"entity": "Claim", "id": "claim:t2", "kind": "attribution", "subject_ref": "qawl:faraid.m01.hanbali",
         "statement": "أحمد: JAIZ", "locus_ids": ["loc:t2"], "extractor": {"model": "m", "version": "m3.v1", "run": "t"},
         "verifier": {"models": ["v"], "agree": True}, "trust": "R1", "status": "active"},
        {"entity": "Qawl", "id": "qawl:faraid.m01.hanbali", "masala_id": M, "madhhab": "hanbali",
         "holder": "أحمد (الرواية الأخرى)", "rank_in_madhhab": "unknown", "trust": "R1", "claims": ["claim:t2"],
         "ruling": {"hukm": "JAIZ", "conditions": {"all": [{"var": fact, "op": "eq", "value": True},
                                                           {"var": rule, "op": "eq", "value": "taswiya"}]}}},
        *[{"entity": "Text", "id": f"{key}.{lang}", "key": key, "owner_ref": M, "kind": "explain_simple",
           "lang": lang, "level": "simple", "body": "روايتان." if lang == "ar" else "Two narrations.",
           "provenance": "machine+verified", "source_lang": "ar", "sentence_claims": [["claim:l01", "claim:t2"]]}
          for lang in ("ar", "en")],
    ]
    _write(part, rows)
    return base


class OpinionVariable(unittest.TestCase):
    """«المتغيّرُ هو الرأي نفسه»: الكاشفُ والقاعدةُ الواحدة (معسكران ⇐ reframe بـ`drop_var`، وإلا hold) والحزمة."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = _opinion_fixture(Path(tmp.name))
        self.part = self.root / "faraid" / "part.jsonl"
        self.queue = self.root.parent / "queue.jsonl"
        _write(self.queue, [])

    def apply(self, ops):
        with mock.patch.object(trust, "verified_loci", lambda c, store=None: {k: None for k in c.entities
                                                                               if k.startswith("loc:")}):
            return curate.apply(ops, base=self.root, queue_path=self.queue, stamp="2026-09-30")

    def ent(self):
        return {r.get("id") or f"table:{r['masala_id']}@{r['source_scope']}": r
                for f in (self.root / "faraid").glob("*.jsonl") for r in _jsonl(f)}

    def test_detector_finds_the_opinion_variable_and_only_it(self):
        (f,) = value_questions.scan(load(self.root))
        self.assertEqual((M, "var:faraid.rule", "JAIZ", True), (f["masala"], f["var"], f["hukm"], f["explained"]))
        self.assertEqual(2, len(f["camps"]))
        self.assertEqual(1, len(value_questions.guard(load(self.root))))

    def test_a_real_fact_that_changes_nothing_is_not_an_opinion_but_ge2_ge3_is_fine(self):
        """«اثنان من الإخوة أم ثلاثة» (ge 2 / ge 3) قيدٌ على واقعةٍ تتداخل قيمُها: ليس متغيّرَ رأي."""
        c = load(self.root)
        m = c.entities[M]
        fact_int = {"entity": "Variable", "id": "var:faraid.n", "name_key": "text:n", "type": "int"}
        c.entities["var:faraid.n"], c.types["var:faraid.n"] = {k: v for k, v in fact_int.items() if k != "entity"}, "Variable"
        c.entities[M] = dict(m, variables=["var:faraid.n"])
        for qid, n in (("qawl:faraid.m01.hanbali", 3), (JUMHUR, 2)):
            q = c.entities[qid]
            c.entities[qid] = dict(q, ruling={"hukm": "THABIT", "conditions": {"var": "var:faraid.n", "op": "ge", "value": n}})
        self.assertEqual([], value_questions.scan(c))

    def test_reframe_with_drop_var_rewrites_every_reader_as_a_new_opinion(self):
        op = {"op": "reframe", "masala": M, "question_ar": "هل يُقسم المال بالتسوية؟",
              "question_en": "Is the estate divided equally?", "drop_var": "var:faraid.rule", "why": "متغيّر رأي",
              "recode": {"qawl:faraid.m01.hanbali": {"hukm": "THABIT", "rank": "riwaya"},
                         JUMHUR: {"hukm": "MUNTAFI", "rank": "riwaya"}}}
        s = self.apply([op])
        e = self.ent()
        new = dict(s["recoded"])
        yes, no = e[new["qawl:faraid.m01.hanbali"]], e[new[JUMHUR]]
        fact = {"var": "var:faraid.v01", "op": "eq", "value": True}
        self.assertEqual(("THABIT", fact, "R0"), (yes["ruling"]["hukm"], yes["ruling"]["conditions"], yes["trust"]))
        self.assertEqual(("MUNTAFI", fact), (no["ruling"]["hukm"], no["ruling"]["conditions"]))
        # ⛔ يبقى في `variables` (المتقاعدُ يقرؤه للتاريخ) ويُوسم؛ والشرحُ يُفكّ
        m = e[M]
        self.assertIn("var:faraid.rule", m["variables"])
        self.assertIn(f"{curate.DROPPED_VAR}var:faraid.rule", m["tags"])
        self.assertNotIn("explain_simple_key", m)
        c = load(self.root)
        self.assertEqual([], c.errors)
        self.assertEqual([], value_questions.scan(c))
        # الحزمة: المتغيّرُ خارجٌ من المسألة، وكيانُه ونصوصُه خارجة، والمختبرُ لا يعرضه واقعة
        with mock.patch.object(trust, "verified_loci", lambda c, store=None: {}):
            p = pack.pack_corpus("faraid", base=self.root)
        self.assertEqual(["var:faraid.v01"], p.entities[M]["variables"])
        self.assertNotIn("var:faraid.rule", p.entities)
        self.assertFalse([k for k in p.entities if k.startswith("text:rule.")])
        self.assertEqual([], p.errors)
        # ومعادُ التطبيق بلا أثر
        self.assertEqual([], self.apply([op])["recoded"])

    def test_drop_var_refuses_an_unlisted_reader(self):
        op = {"op": "reframe", "masala": M, "question_ar": "هل يُقسم المال بالتسوية؟", "question_en": "Equally?",
              "drop_var": "var:faraid.rule", "why": "متغيّر رأي", "recode": {JUMHUR: {"hukm": "MUNTAFI"}}}
        with self.assertRaises(SystemExit) as cm:
            self.apply([op])
        self.assertIn("qawl:faraid.m01.hanbali", str(cm.exception))

    def test_held_explained_masala_leaves_the_pack_with_its_explanation(self):
        s = self.apply([{"op": "hold", "masala": M, "why": "ثلاثة معسكرات — P-012"}])
        self.assertEqual([(M, "explain_simple_key")], s["unlinked"])
        self.assertNotIn("explain_simple_key", self.ent()[M])
        p = pack.pack_corpus("faraid", base=self.root)
        self.assertEqual([M], p.held)
        self.assertFalse([k for k in p.entities if k.startswith("text:m01.")], "نصوصُ المسألة وشرحُها خارج الحزمة")
        self.assertNotIn(JUMHUR, p.entities)
        self.assertEqual([], value_questions.guard(p) + pack.held_guard(p))


class OpinionVariableInValuedMasala(unittest.TestCase):
    """مسألةٌ جوابُها قيمة (P-012 · D-147): الحكمُ هو الرمزُ **والقيمة** (‏`claims.ruling_key`). قولان THABIT
    بقيمتين مختلفتين يفرّقهما متغيّرٌ آخر: الحكمُ يتغيّر بقيمة المتغيّر، فليس «متغيّرَ رأيٍ لا يغيّر الحكم»؛
    وبقيمةٍ واحدةٍ يبقى متغيّرَ رأي."""

    J, V, MV = "var:t.amount", "var:t.side", "masala:t.m1"

    def corpus(self, va: str, vb: str) -> Corpus:
        c = Corpus()

        def put(t, e):
            c.entities[e["id"]], c.types[e["id"]] = e, t
        put("Variable", {"id": self.J, "type": "enum", "role": "jawab", "values": ["half", "third"]})
        put("Variable", {"id": self.V, "type": "enum", "values": ["a", "b"]})
        put("Masala", {"id": self.MV, "variables": [self.J, self.V], "tags": []})
        for qid, side, val in (("qawl:t.m1.a", "a", va), ("qawl:t.m1.b", "b", vb)):
            put("Qawl", {"id": qid, "masala_id": self.MV, "claims": [f"claim:{side}"], "ruling": {
                "hukm": "THABIT", "conditions": {"var": self.V, "op": "eq", "value": side},
                "value": {"var": self.J, "value": val}}})
        return c

    def test_different_values_mean_the_variable_changes_the_answer(self):
        self.assertEqual([], value_questions.scan(self.corpus("half", "third")))

    def test_same_value_is_still_an_opinion_variable(self):
        (f,) = value_questions.scan(self.corpus("half", "half"))
        self.assertEqual((self.MV, self.V, "THABIT"), (f["masala"], f["var"], f["hukm"]))
