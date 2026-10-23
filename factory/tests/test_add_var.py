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


class _Harness:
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


class AddVar(_Harness, unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = _fixture(Path(tmp.name))
        self.part = self.root / "faraid" / "part.jsonl"
        self.queue = self.root.parent / "queue.jsonl"
        _write(self.queue, [])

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


JV = "var:faraid.m01.jawab"
QADA = "var:faraid.m01.bi_qada"
IRAQ, LOC_I = "qawl:faraid.m01.other", "loc:iraq"


def _valued_fixture(root: Path) -> Path:
    """مسألةٌ جوابُها قيمة (b154): قولٌ بقيمةٍ صريحة، وقولُ «أهل العراق» الحيُّ بقيمةٍ عنوانٍ يفصّلها نصُّه بواقعة."""
    base = pack_dir(root / "claims", n=3)
    part = base / "faraid" / "part.jsonl"
    rows = _jsonl(part)
    nk = "text:faraid.m01.jawab.name"
    for r in rows:
        if r.get("id") == M:
            r.update(tags=["value_question:held"], variables=[OLD_VAR, JV])
        if r.get("id") == JUMHUR:
            r.update(holder="ابن أبي ليلى", ruling={"hukm": "THABIT", "conditions": {"const": True},
                                                   "value": {"var": JV, "value": "la_shay"}})
    exc = "وقال اهل العراق ان كان دفع الى الاول بقضاء دفع الى الثاني نصف ما بقي في يده وان كان دفعه بغير قضاء دفع ثلث المال"

    def text(key, lang, body):
        return {"entity": "Text", "id": f"{key}.{lang}", "key": key, "owner_ref": JV, "kind": "name", "lang": lang,
                "level": "student", "body": body, "provenance": "machine", "source_lang": "ar"}
    rows += [
        {"entity": "Variable", "id": JV, "name_key": nk, "type": "enum", "values": ["la_shay", "tafsil"], "role": "jawab"},
        text(nk, "ar", "ما يلزمه للثاني"), text(nk, "en", "What he owes the second"),
        text(f"{nk}.value.la_shay", "ar", "لا شيء"), text(f"{nk}.value.la_shay", "en", "Nothing"),
        text(f"{nk}.value.tafsil", "ar", "تفصيل أهل العراق"), text(f"{nk}.value.tafsil", "en", "The Iraqi detail"),
        {"entity": "Locus", "id": LOC_I, "source_id": "src:bidayat-al-mujtahid", "path": ["كتاب الفرائض"],
         "page": 11, "excerpt": exc, "excerpt_hash": trust.excerpt_hash(exc)},
        {"entity": "Claim", "id": "claim:iraq", "kind": "attribution", "subject_ref": IRAQ,
         "statement": "أهل العراق: WAJIB", "locus_ids": [LOC_I],
         "extractor": {"model": "m", "version": "m3.v1", "run": "t"}, "verifier": {"models": ["v"], "agree": True},
         "trust": "R1", "status": "active"},
        {"entity": "Qawl", "id": IRAQ, "masala_id": M, "madhhab": "other", "holder": "أهل العراق",
         "rank_in_madhhab": "unknown", "trust": "R1", "claims": ["claim:iraq"],
         "ruling": {"hukm": "WAJIB", "conditions": {"const": True}, "value": {"var": JV, "value": "tafsil"}}},
        {"entity": "DecisionTable", "masala_id": M, "source_scope": "other", "default": "UNKNOWN",
         "rows": [{"when": {"const": True}, "then": "WAJIB", "qawl_id": IRAQ}]},
    ]
    _write(part, rows)
    return base


def _vop(**over):
    spec = {"madhhab": "other", "holder": "أهل العراق", "hukm": "WAJIB", "locus": LOC_I, "succeeds": IRAQ}
    op = {"op": "add_var", "masala": M, "var": QADA, "type": "bool", "role": "shart",
          "name_ar": "كان دفعُه إلى الأوّل بقضاء", "name_en": "Paid the first under a court judgment",
          "why": "قولُ أهل العراق يفصّل بالقضاء والقيمةُ عنوان",
          "jawab_values": {"nisf": {"ar": "نصفُ ما بقي في يده", "en": "Half of what remains"},
                           "thuluth": {"ar": "ثلثُ جميع المال", "en": "A third of the whole estate"}},
          "replace": [IRAQ],
          "qawls": [dict(spec, conditions={"var": QADA, "op": "eq", "value": True}, value={"var": JV, "value": "nisf"}),
                    dict(spec, conditions={"var": QADA, "op": "eq", "value": False},
                         value={"var": JV, "value": "thuluth"})]}
    op.update(over)
    return op


class AddVarInValuedMasala(_Harness, unittest.TestCase):
    """`add_var` في مسألةٍ جوابُها قيمة (D-1xx-b154-iraq): `value` لكلّ قولٍ جديد، و`jawab_values` تُضاف الآن، و`replace`."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = _valued_fixture(Path(tmp.name))
        self.part = self.root / "faraid" / "part.jsonl"
        self.queue = self.root.parent / "queue.jsonl"
        _write(self.queue, [{"why": DISPUTE, "qawl": IRAQ, "excerpt": "x"}])

    def test_splits_the_predecessor_into_two_valued_r0_qawls(self):
        before = self.ent()
        s = self.apply([_vop()])
        a, b = "qawl:faraid.m01.other.2", "qawl:faraid.m01.other.3"
        self.assertEqual(([QADA], [a, b], [IRAQ]), (s["added_vars"], s["added"], s["replaced"]))
        e = self.ent()
        self.assertEqual(["la_shay", "tafsil", "nisf", "thuluth"], e[JV]["values"], "القيمُ القديمةُ باقية (INV-08)")
        for val in ("nisf", "thuluth"):
            for lang in ("ar", "en"):
                self.assertEqual("machine", e[f"text:faraid.m01.jawab.name.value.{val}.{lang}"]["provenance"])
        for q, (fact, val) in ((a, (True, "nisf")), (b, (False, "thuluth"))):
            r = e[q]["ruling"]
            self.assertEqual(("R0", "WAJIB", {"var": JV, "value": val}), (e[q]["trust"], r["hukm"], r["value"]))
            self.assertEqual({"var": QADA, "op": "eq", "value": fact}, r["conditions"])
            self.assertEqual("disputed", e[e[q]["claims"][0]]["status"])
        old = e["claim:iraq"]
        self.assertEqual("retired", old["status"])
        self.assertIn(a, old["history"][-1])
        self.assertIn(b, old["history"][-1])
        self.assertEqual("R0", e[IRAQ]["trust"], "السلفُ بلا دعوى حيّة")
        self.assertEqual([a, b], [x["qawl"] for x in _jsonl(self.queue)], "بندُ السلف خرج من الطابور")
        self.assertNotIn(IRAQ, {r.get("qawl_id") for t in e.values() if t.get("entity") == "DecisionTable"
                                for r in t.get("rows", [])})
        for i in (JUMHUR, "claim:l01"):
            self.assertEqual(before[i], e[i], "الأقوالُ الأخرى لا تُمسّ")
        self.assertEqual([], load(self.root).errors)
        self.assertEqual([], value_questions.value_guard(load(self.root)))
        text, q = self.part.read_text(encoding="utf-8"), self.queue.read_text(encoding="utf-8")
        s = self.apply([_vop()])
        self.assertEqual(([], [], []), (s["added_vars"], s["added"], s["replaced"]))
        self.assertEqual((text, q), (self.part.read_text(encoding="utf-8"), self.queue.read_text(encoding="utf-8")))

    def test_refuses_a_new_qawl_without_value(self):
        op = _vop()
        del op["qawls"][1]["value"]
        del op["jawab_values"]["thuluth"]
        self.refused(op, "بلا `value`")

    def test_refuses_a_value_not_carried_by_a_new_qawl(self):
        op = _vop()
        op["jawab_values"]["rub"] = {"ar": "ربع", "en": "A quarter"}
        self.refused(op, "لا يحملها قولٌ جديد")

    def test_refuses_an_unknown_value_or_a_negative_hukm(self):
        self.refused(_vop(jawab_values={}), "ليست من قيم")
        op = _vop()
        op["qawls"][0]["hukm"] = "MUNTAFI"
        self.refused(op, "لا يُقرن بقيمة جواب")

    def test_refuses_a_live_predecessor_without_replace_and_replace_without_heir(self):
        self.refused(_vop(replace=[]), "للسلف دعوى حيّة")
        op = _vop(replace=[IRAQ, JUMHUR])
        self.refused(op, "بلا خَلَفٍ")


if __name__ == "__main__":
    unittest.main()
