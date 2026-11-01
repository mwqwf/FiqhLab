"""قسمةُ سؤال وصفٍ محجوب مسائلَ «هل» (‏`curate new_masala` ثم `split_masala`، D-151 §٤ ← D-160).

- `new_masala`: مسألةٌ جديدةٌ محجوبةٌ (‏`value_question:held` · `split_from:`) بنصّي عنوانها وسؤالها بلغتين `machine`،
  بلا قولٍ ولا متغيّر؛ ويُرفض: أصلٌ غيرُ محجوب، معرّفٌ مستعمل (INV-08)، سؤالٌ مركّبٌ أو بلا «هل» (D-141)، نصٌّ ناقص.
- `split_masala`: الأصلُ `retired` بوسم `split_into:` لكلّ مسألة، ودعاوى أقواله R0 تُقاعَد بسببها ويُرفع صفُّ جدولها؛
  ويُرفض: أصلٌ غيرُ محجوب، قولٌ مقبولٌ فوق R0، مسألةٌ متقاعدةٌ في `into`.
- التطبيقُ معادٌ بلا أثر، و`recast ingest` (‏`add`) يكتب في المسألة الجديدة لأنها محجوبة.
"""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import curate, lint_claims, trust
from tests.test_audit import pack_dir
from tests.test_d105_resolution import _jsonl, _write

OLD, KEEP = "masala:faraid.m01", "masala:faraid.m02"
NEW = "masala:faraid.m01.new_hal"
OLD_Q = "qawl:faraid.m01.maliki"


def _new(**over):
    op = {"op": "new_masala", "masala": NEW, "split_from": OLD, "file": "part.jsonl",
          "title": {"ar": "عنوانٌ جديد", "en": "A new title"},
          "question": {"ar": "هل الأبُ عصبةٌ عند عدم الولد؟", "en": "Is the father a residuary heir absent a child?"},
          "why": "قسمةُ سؤال وصف"}
    op.update(over)
    return op


def _split(**over):
    op = {"op": "split_masala", "masala": OLD, "into": [KEEP, NEW], "why": "قسمةُ سؤال وصف"}
    op.update(over)
    return op


class SplitMasala(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pack_dir(Path(tmp.name) / "claims", n=3)
        self.part = self.root / "faraid" / "part.jsonl"
        rows = _jsonl(self.part)
        for r in rows:
            if r.get("id") == OLD:
                r["tags"] = ["value_question:held"]
            if r.get("id") in (OLD_Q, "claim:l01"):
                r["trust"] = "R0"
        rows.append({"entity": "DecisionTable", "masala_id": OLD, "source_scope": "maliki",
                     "rows": [{"when": {"const": True}, "then": "WAJIB", "qawl_id": OLD_Q}], "default": "UNKNOWN"})
        _write(self.part, rows)
        self.queue = self.root.parent / "queue.jsonl"
        _write(self.queue, [{"why": "النموذج الثاني لم يوافق", "qawl": OLD_Q}])

    def apply(self, ops):
        quiet = lambda c, store=None, exempt=None: []
        with mock.patch.object(trust, "verified_loci", lambda c, store=None: {k: None for k in c.entities
                                                                               if k.startswith("loc:")}), \
                mock.patch.object(lint_claims, "guard", quiet), \
                mock.patch.object(lint_claims, "split_rulings_guard", quiet), \
                mock.patch.object(lint_claims, "load_store", lambda base=None: {}):
            return curate.apply(ops, base=self.root, queue_path=self.queue, stamp="2026-10-23")

    def ent(self):
        return {r["id"]: r for r in _jsonl(self.part) if r.get("id")}

    def refused(self, ops, why):
        before = self.part.read_text(encoding="utf-8")
        with self.assertRaises(SystemExit) as e:
            self.apply(ops)
        self.assertIn(why, str(e.exception))
        self.assertEqual(before, self.part.read_text(encoding="utf-8"))

    def test_new_masala_is_held_bilingual_and_empty(self):
        self.apply([_new()])
        e = self.ent()
        m = e[NEW]
        self.assertEqual(m["status"], "active")
        self.assertEqual(m["variables"], [])
        self.assertEqual(set(m["tags"]), {"value_question:held", f"split_from:{OLD}"})
        for k, kind in ((m["title_key"], "title"), (m["question_key"], "question")):
            for lang in ("ar", "en"):
                t = e[f"{k}.{lang}"]
                self.assertEqual((t["kind"], t["provenance"], t["owner_ref"]), (kind, "machine", NEW))
        self.assertFalse([q for q in e.values() if q.get("entity") == "Qawl" and q["masala_id"] == NEW])

    def test_new_masala_refusals(self):
        self.refused([_new(split_from=KEEP)], "محجوبٌ")
        self.refused([_new(masala=KEEP)], "ليست من قسمة")
        self.refused([_new(question={"ar": "ما حالاتُ إرث الأب؟", "en": "What are the states?"})], "D-141")
        self.refused([_new(title={"ar": "عنوان"})], "بلغتين")
        self.refused([_new(why="")], "سبب")

    def test_split_retires_the_descriptive_masala_and_its_r0_claims(self):
        self.apply([_new(), _split()])
        e = self.ent()
        self.assertEqual(e[OLD]["status"], "retired")
        self.assertTrue({f"split_into:{KEEP}", f"split_into:{NEW}"} <= set(e[OLD]["tags"]))
        self.assertEqual(e["claim:l01"]["status"], "retired")
        self.assertIn("قُسمت مسألتُه", e["claim:l01"]["history"][-1])
        self.assertFalse([r for r in _jsonl(self.part) if r.get("entity") == "DecisionTable"
                          and r["masala_id"] == OLD])
        item = _jsonl(self.queue)[0]
        self.assertEqual(item["why"], curate.SPLIT_RETIRED_ITEM)
        self.assertEqual(e[KEEP]["status"], "active", "المسألةُ القائمةُ لا تُمسّ")

    def test_split_is_idempotent(self):
        self.apply([_new(), _split()])
        once = self.part.read_text(encoding="utf-8")
        self.apply([_new(), _split()])
        self.assertEqual(once, self.part.read_text(encoding="utf-8"))

    def test_new_masala_for_a_khilaf_face_without_masala(self):
        """D-292: مسألةٌ محجوبةٌ لرمز خلافٍ لا مسألةَ في صفّه، تُلحق بـ`masail` صفّه في الكتابة نفسها."""
        km = self.root / "faraid" / "khilaf_map.jsonl"
        code = "khilaf:al_wasiyya_li_warith"
        _write(km, [{"entity": "KhilafLink", "code": code, "kind": "khilaf", "madhahib": ["hanafi"], "masail": [],
                     "links": {}, "unlinked": {"hanafi": "لا مسألة"}}])
        op = _new(split_from=None, for_khilaf=code, file="part.jsonl")
        self.apply([op])
        m = self.ent()[NEW]
        self.assertEqual(set(m["tags"]), {"value_question:held", f"khilaf_gap:{code}"})
        self.assertEqual(m["bab_id"], "bab:faraid")
        self.assertEqual(_jsonl(km)[0]["masail"], [NEW])
        once = (self.part.read_text(encoding="utf-8"), km.read_text(encoding="utf-8"))
        self.apply([op])
        self.assertEqual(once, (self.part.read_text(encoding="utf-8"), km.read_text(encoding="utf-8")),
                         "إعادةُ التطبيق كرّرت المسألة أو رمزَها في الصفّ")

    def test_new_masala_for_khilaf_refusals(self):
        self.refused([_new(for_khilaf="khilaf:la_yujad")], "واحدٌ منهما بالضبط")
        self.refused([_new(split_from=None, for_khilaf="khilaf:la_yujad")], "لا صفَّ خلافٍ")

    def test_split_refusals(self):
        self.refused([_split(masala=KEEP, into=[NEW])], "لا تُقسم إلا مسألةٌ محجوبة")
        rows = _jsonl(self.part)
        for r in rows:
            if r.get("id") == OLD_Q:
                r["trust"] = "R1"
        _write(self.part, rows)
        self.refused([_split(into=[KEEP])], "قولٌ مقبولٌ لا يُقاعَد بالقسمة")
        self.refused([_split(into=[OLD])], "غيرِها")


if __name__ == "__main__":
    unittest.main()
