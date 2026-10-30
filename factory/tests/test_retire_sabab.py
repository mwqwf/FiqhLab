"""تقاعدُ دعوى سبب الخلاف (‏`curate retire_sabab` ثم `pack.drop_retired_sabab`، D-231 ← D-223).

- العمليةُ تُقاعد دعاوى السبب الحيّة بسطرٍ في `history`، والكيانُ ومعرّفُه ودعواه وموضعُه باقيةٌ في `claims/` (INV-08).
- الحزمةُ تُخرج السببَ المتقاعدَ بدعاواه وموضعه المنفرد، فيسكت `unverified_sabab` ويُشحن باقي المسألة.
- سببٌ بدعوى مختلفٍ فيها لم تُحسم لا يخرج: يبقى ويمنعه الحارس كما كان.
- يُرفض بلا سبب، ومعادٌ بلا أثر، ويفكّ شرحَ المسألة.
- طفرة: بلا الإسقاط في `pack_corpus` ينطق `unverified_sabab` بالسبب المتقاعد.
"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import curate, lint_claims, pack, trust
from fiqhlab_factory.claims import load
from fiqhlab_factory.sabab import unverified_sabab
from fiqhlab_factory.trust import excerpt_hash
from tests.test_audit import pack_dir
from tests.test_d105_resolution import _jsonl, _write

M = "masala:faraid.m01"
SAB, SCLAIM, SLOC = "sabab:faraid.m01", "claim:s01", "loc:s01"
EXC = "دليل من قال بالقول الاول قوله تعالى كذا ودليل من قال بالثاني قوله كذا"


def _sabab_rows(status="active"):
    return [
        {"entity": "Locus", "id": SLOC, "source_id": "src:bidayat-al-mujtahid", "path": ["كتاب الفرائض"],
         "page": 11, "excerpt": EXC, "excerpt_hash": excerpt_hash(EXC)},
        {"entity": "Claim", "id": SCLAIM, "kind": "sabab", "subject_ref": SAB, "statement": "سبب الخلاف: تعارض الأدلة",
         "locus_ids": [SLOC], "extractor": {"model": "m", "version": "m3.v1", "run": "t"},
         "verifier": {"models": ["v"], "agree": True}, "trust": "R1", "status": status},
        {"entity": "Sabab", "id": SAB, "masala_id": M, "type": "taarud_adilla", "claims": [SCLAIM]},
    ]


class RetireSabab(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pack_dir(Path(tmp.name) / "claims", n=3)
        self.part = self.root / "faraid" / "part.jsonl"
        rows = _jsonl(self.part)
        for r in rows:
            if r.get("id") == M:
                r["explain_simple_key"] = "text:m01.explain.simple"
        _write(self.part, rows + _sabab_rows())
        self.queue = self.root.parent / "queue.jsonl"
        _write(self.queue, [])

    def apply(self, ops):
        quiet = lambda c, store=None, exempt=None: []
        with mock.patch.object(trust, "verified_loci", lambda c, store=None: {k: None for k in c.entities
                                                                               if k.startswith("loc:")}), \
                mock.patch.object(lint_claims, "guard", quiet), \
                mock.patch.object(lint_claims, "split_rulings_guard", quiet), \
                mock.patch.object(lint_claims, "load_store", lambda base=None: {}):
            return curate.apply(ops, base=self.root, queue_path=self.queue, stamp="2026-10-30")

    def ent(self):
        return {r["id"]: r for r in _jsonl(self.part) if r.get("id")}

    def op(self, why="حجّةُ الطرفين لا سببُ الخلاف"):
        return {"op": "retire_sabab", "sabab": SAB, "why": why}

    def test_the_active_sabab_ships_before(self):
        p = pack.pack_corpus("faraid", base=self.root)
        self.assertIn(SAB, p.entities)
        self.assertEqual([], unverified_sabab(p))

    def test_retire_keeps_the_ids_and_marks_the_claim(self):
        s = self.apply([self.op()])
        self.assertEqual([(SAB, [SCLAIM])], s["retired_sabab"])
        e = self.ent()
        self.assertIn(SAB, e, "الكيانُ باقٍ بمعرّفه (INV-08)")
        self.assertIn(SLOC, e)
        self.assertEqual("retired", e[SCLAIM]["status"])
        self.assertIn(curate.SABAB_MARK, e[SCLAIM]["history"][-1])
        self.assertTrue(e[SCLAIM]["history"][-1].startswith("2026-10-30 تقاعد:"))
        self.assertNotIn("explain_simple_key", e[M], "شرحُ المسألة بُني على حقائقها فيُفكّ")
        self.assertEqual([], load(self.root).errors)

    def test_pack_drops_the_retired_sabab_and_ships_the_masala(self):
        self.apply([self.op()])
        p = pack.pack_corpus("faraid", base=self.root)
        for k in (SAB, SCLAIM, SLOC):
            self.assertNotIn(k, p.entities)
        self.assertIn(M, p.entities)
        self.assertIn("qawl:faraid.m01.maliki", p.entities)
        self.assertEqual([], unverified_sabab(p))

    def test_mutation_without_the_drop_the_guard_speaks(self):
        self.apply([self.op()])
        with mock.patch.object(pack, "drop_retired_sabab", lambda c: []):
            p = pack.pack_corpus("faraid", base=self.root)
        self.assertEqual([f"{SAB}: سبب خلاف بلا دعوى متحقَّقة لا يُشحن"], unverified_sabab(p),
                         "الطفرةُ (حذفُ الإسقاط) لم تغيّر شيئاً: الاختبارُ لا يقيس الإسقاط")

    def test_a_disputed_sabab_is_not_dropped(self):
        rows = [r for r in _jsonl(self.part) if r.get("id") not in (SAB, SCLAIM, SLOC)]
        _write(self.part, rows + _sabab_rows("disputed"))
        p = pack.pack_corpus("faraid", base=self.root)
        self.assertIn(SAB, p.entities)
        self.assertEqual(1, len(unverified_sabab(p)), "المختلفُ فيه لم يُحسم: يمنع كما كان")

    def test_idempotent_and_refuses_without_why(self):
        self.apply([self.op()])
        before = self.part.read_text(encoding="utf-8")
        s = self.apply([self.op()])
        self.assertNotIn("retired_sabab", s)
        self.assertEqual(before, self.part.read_text(encoding="utf-8"))
        with self.assertRaises(SystemExit) as cm:
            self.apply([self.op(why=" ")])
        self.assertIn("بلا سببٍ صريح", str(cm.exception))

    def test_retire_then_release_in_one_plan(self):
        rows = _jsonl(self.part)
        for r in rows:
            if r.get("id") == M:
                r["tags"] = ["value_question:held"]
            if r.get("id") == "text:m01.q.ar":
                r["body"] = "هل يجب هذا الحكم؟"   # سؤالٌ ثنائيّ: لا ينطق حارسُ المركّب فيُمتحن الرفعُ وحده
        _write(self.part, rows)
        s = self.apply([self.op(), {"op": "release", "masala": M, "why": "عيبُه في سطر سببه وحده"}])
        self.assertEqual([(M, ["value_question:held"])], s["released"])
        p = pack.pack_corpus("faraid", base=self.root)
        self.assertIn(M, p.entities)
        self.assertNotIn(SAB, p.entities)


if __name__ == "__main__":
    unittest.main()
