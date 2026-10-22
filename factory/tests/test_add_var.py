"""إضافةُ متغيّرٍ شرطيّ (‏`curate add_var`): قولٌ مركّبٌ يفصّل حكمَه بواقعةٍ ليست من متغيّرات مسألته (b26: «إن فرّق
بعد أن تلاعنا ثلاثاً وقعت الفرقة… وإن فرّق قبل ذلك لم تقع») فرُدّت دعواه برمزٍ واحد.

- يُكتب المتغيّرُ (منطقيٌّ، دورُه واقعة، ونصّا اسمه `machine`) والقولُ الجديدُ R0 بمعرّفٍ جديد (‏`recast.fresh_id`،
  INV-08) ودعواه `disputed` على موضعٍ قائمٍ في مسألته، وبندُ طابورٍ للورقة العمياء؛ والسلفُ والأقوالُ الأخرى لا تُمسّ.
- الأقوالُ التي لا تقرأ المتغيّر يبقى معناها: تصدق على قيمتيه معاً كما كانت.
- يُرفض: قيدٌ لا يقرأ المتغيّر، موضعٌ ليس لمسألته، معرّفٌ مستعمل، دورُ `jawab` أو نوعٌ غيرُ منطقيّ، سلفٌ حيّ،
  و«وهمُ الاتفاق» (الجديدُ يصير متغيّرَ رأي) وتناقضٌ في المذهب كأنه قُبل — والملفّاتُ تُردّ كما كانت.
- `recast.born` يعدّه مولوداً (فيُسقطه `finalize` إن توقّف فيه الحكّام)، والتطبيقُ معادٌ بلا أثر.
"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import curate, lint_claims, recast, trust, value_questions
from fiqhlab_factory.claims import expr_vars, load
from fiqhlab_factory.review import DISPUTE
from tests.test_audit import pack_dir
from tests.test_d105_resolution import _jsonl, _write

M = "masala:faraid.m01"
OLD_VAR = "var:faraid.v01"
NEW = "var:faraid.m01.talaana_thalathan"
JUMHUR, OLD = "qawl:faraid.m01.maliki", "qawl:faraid.m01.hanafi"
NEXT = "qawl:faraid.m01.hanafi.2"
LOC_H = "loc:hanafi"


def _fixture(root: Path) -> Path:
    base = pack_dir(root / "claims", n=3)
    part = base / "faraid" / "part.jsonl"
    rows = _jsonl(part)
    for r in rows:
        if r.get("id") == M:
            r["tags"] = ["camp_lost:held"]
        if r.get("id") == JUMHUR:
            r.update(holder="جمهور الفقهاء", ruling={"hukm": "MUNTAFI",
                                                    "conditions": {"var": OLD_VAR, "op": "eq", "value": False}})
    exc = "وقال أبو حنيفة وصاحباه ان فرق بينهما بعد أن تلاعنا ثلاثاً وقعت الفرقة وانقطع التوارث"
    rows += [
        {"entity": "Locus", "id": LOC_H, "source_id": "src:bidayat-al-mujtahid", "path": ["كتاب الفرائض"],
         "page": 11, "excerpt": exc, "excerpt_hash": trust.excerpt_hash(exc)},
        {"entity": "Claim", "id": "claim:old", "kind": "attribution", "subject_ref": OLD,
         "statement": "أبو حنيفة وصاحباه: THABIT", "locus_ids": [LOC_H],
         "extractor": {"model": "m", "version": "m3.v1", "run": "t"}, "verifier": {"models": ["v"], "agree": True},
         "trust": "R0", "status": "retired", "history": ["2026-10-22 تقاعد: التعدادُ البصريّ حكم عليها «wrong»"]},
        {"entity": "Qawl", "id": OLD, "masala_id": M, "madhhab": "hanafi", "holder": "أبو حنيفة وصاحباه",
         "rank_in_madhhab": "unknown", "trust": "R0", "claims": ["claim:old"],
         "ruling": {"hukm": "THABIT", "conditions": {"var": OLD_VAR, "op": "eq", "value": False}}},
    ]
    _write(part, rows)
    return base


def _cond(*pairs):
    return {"all": [{"var": v, "op": "eq", "value": x} for v, x in pairs]}


def _op(**over):
    op = {"op": "add_var", "masala": M, "var": NEW, "type": "bool", "role": "shart",
          "name_ar": "تلاعنا ثلاثاً قبل تفريق الحاكم", "name_en": "Three Li'an oaths each before separation",
          "why": "قولُ الحنفية يفصّل بالثلاث والمسألةُ لا تملك متغيّرها",
          "qawls": [{"madhhab": "hanafi", "holder": "أبو حنيفة وصاحباه", "hukm": "THABIT", "locus": LOC_H,
                     "conditions": _cond((OLD_VAR, False), (NEW, True)), "succeeds": OLD}]}
    op.update(over)
    return op


class AddVar(unittest.TestCase):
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
        return {r["id"]: r for f in (self.root / "faraid").glob("*.jsonl") for r in _jsonl(f) if r.get("id")}

    def refused(self, op, why):
        before, q = self.part.read_text(encoding="utf-8"), self.queue.read_text(encoding="utf-8")
        with self.assertRaises(SystemExit) as e:
            self.apply([op])
        self.assertIn(why, str(e.exception))
        self.assertEqual(before, self.part.read_text(encoding="utf-8"), "رُدّت الملفّات كما كانت")
        self.assertEqual(q, self.queue.read_text(encoding="utf-8"))

    def test_writes_the_variable_and_a_new_r0_qawl_to_the_queue(self):
        before = self.ent()
        s = self.apply([_op()])
        self.assertEqual(([NEW], [NEXT]), (s["added_vars"], s["added"]))
        e = self.ent()
        v = e[NEW]
        self.assertEqual(("bool", "shart", "text:faraid.m01.talaana_thalathan.name"), (v["type"], v["role"], v["name_key"]))
        for lang in ("ar", "en"):
            self.assertEqual("machine", e[f"{v['name_key']}.{lang}"]["provenance"], "لا machine+verified: لم يشهد عليه محقّق")
        self.assertEqual(sorted([OLD_VAR, NEW]), e[M]["variables"])
        q = e[NEXT]
        self.assertEqual(("R0", "hanafi", "THABIT"), (q["trust"], q["madhhab"], q["ruling"]["hukm"]))
        self.assertEqual(_cond((OLD_VAR, False), (NEW, True)), q["ruling"]["conditions"])
        (cid,) = q["claims"]
        k = e[cid]
        self.assertEqual(("disputed", [LOC_H], curate.ADD_VAR_VERSION), (k["status"], k["locus_ids"],
                                                                         k["extractor"]["version"]))
        self.assertEqual({"models": [], "agree": False}, k["verifier"])
        self.assertIn(OLD, k["history"][0])
        (item,) = _jsonl(self.queue)
        self.assertEqual((DISPUTE, NEXT, NEW), (item["why"], item["qawl"], item["added_var"]))
        self.assertIn("تلاعنا ثلاثاً", item["excerpt"])
        # ⛔ السلفُ والأقوالُ الأخرى لا تُمسّ، والحجبُ باقٍ (رفعُه `release` بعد التحكيم)
        for i in (JUMHUR, OLD, "claim:old", "claim:l01"):
            self.assertEqual(before[i], e[i])
        self.assertEqual(["camp_lost:held"], e[M]["tags"])
        self.assertEqual([], load(self.root).errors)
        self.assertNotIn(NEXT, {r.get("qawl_id") for t in e.values() if t.get("entity") == "DecisionTable"
                                for r in t.get("rows", [])}, "R0 بلا صفّ جدول حتى يُقبل")

    def test_qawls_that_do_not_read_the_variable_keep_their_meaning(self):
        self.apply([_op()])
        c = load(self.root)
        for q in c.of("Qawl"):
            if q["masala_id"] != M or NEW in expr_vars(q["ruling"]["conditions"]):
                continue
            for old in (True, False):
                got = {value_questions.holds(q["ruling"]["conditions"], {OLD_VAR: old, NEW: x}) for x in (True, False)}
                self.assertEqual(1, len(got), f"{q['id']} يتغيّر بالمتغيّر الجديد")
        # والخلافُ ظاهرٌ حيث يفصّل الحنفية: جمهورٌ منتفٍ وحنفيةٌ ثابت (كأنه قُبل)
        cond = c.entities[NEXT]["ruling"]["conditions"]
        self.assertTrue(value_questions.holds(cond, {OLD_VAR: False, NEW: True}))
        self.assertFalse(value_questions.holds(cond, {OLD_VAR: False, NEW: False}))

    def test_is_idempotent(self):
        self.apply([_op()])
        before, q = self.part.read_text(encoding="utf-8"), self.queue.read_text(encoding="utf-8")
        s = self.apply([_op()])
        self.assertEqual(([], []), (s["added_vars"], s["added"]))
        self.assertEqual((before, q), (self.part.read_text(encoding="utf-8"), self.queue.read_text(encoding="utf-8")))

    def test_recast_counts_it_born(self):
        self.apply([_op()])
        p = recast.Paths(base=self.root, queue=self.queue, log=self.root.parent / "recast_log.jsonl")
        self.assertIn(NEXT, recast.born(p))

    def test_refuses_a_condition_that_does_not_read_the_new_variable(self):
        op = _op()
        op["qawls"][0]["conditions"] = {"var": OLD_VAR, "op": "eq", "value": False}
        self.refused(op, "لا يقرأ المتغيّر الجديد")

    def test_refuses_a_locus_not_cited_in_the_masala(self):
        op = _op()
        op["qawls"][0]["locus"] = "loc:l02"
        self.refused(op, "ليس موضعاً قائماً")

    def test_refuses_a_taken_variable_or_a_foreign_prefix(self):
        self.refused(_op(var="var:faraid.v02"), "من باب مسألته")
        self.apply([_op()])
        self.refused(_op(name_ar="اسمٌ آخر"), "موجودٌ باسمٍ آخر")

    def test_refuses_jawab_role_and_non_bool(self):
        self.refused(_op(role="jawab"), "ليس دورَ واقعة")
        self.refused(_op(type="enum"), "منطقياً (bool) وحده")

    def test_refuses_a_live_predecessor(self):
        rows = _jsonl(self.part)
        for r in rows:
            if r.get("id") == "claim:old":
                r["status"] = "active"
        _write(self.part, rows)
        self.refused(_op(), "للسلف دعوى حيّة")

    def test_refuses_an_illusion_of_agreement(self):
        # الجمهورُ ساقط، فلا يبقى إلا قولان جديدان بحكمٍ واحد يفرّقهما المتغيّرُ الجديد وحده ⇒ متغيّرُ رأي
        rows = _jsonl(self.part)
        for r in rows:
            if r.get("id") == "claim:l01":
                r["status"] = "retired"
        _write(self.part, rows)
        base = _op()["qawls"][0]
        op = _op(qawls=[dict(base, conditions=_cond((OLD_VAR, False), (NEW, True))),
                        dict(base, madhhab="maliki", holder="مالك", succeeds=None,
                             conditions=_cond((OLD_VAR, False), (NEW, False)))])
        self.refused(op, "يفرّق القائلين ولا يغيّر الحكم")

    def test_refuses_a_contradiction_as_if_accepted(self):
        base = _op()["qawls"][0]
        op = _op(qawls=[base, dict(base, hukm="MUNTAFI")])
        with self.assertRaises(SystemExit):
            self.apply([op])
        self.assertNotIn(NEXT, self.ent())


if __name__ == "__main__":
    unittest.main()
