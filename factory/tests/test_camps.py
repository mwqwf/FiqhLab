"""كاشفُ المعسكر الساقط ووسمُه (INV-12 · D-130 §٤): مدوّنةٌ مصطنعة، والكاشفُ والكاتبُ حقيقيّان."""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import camps
from tests.test_audit import pack_dir

DRAFT = "مقتطف غير موجود في النص (INV-01)"


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def fallen(mid: str, qid: str, hukm: str, history: str) -> list[dict]:
    """قولٌ R0 تقاعدت دعواه — كما يتركه ردُّ الحَكَم أو إسقاطُ recast."""
    cid = f"claim:{qid.split('faraid.', 1)[1]}"   # معرّفٌ يطابق المخطط (m02.other.2)
    return [
        {"entity": "Claim", "id": cid, "kind": "attribution", "subject_ref": qid, "statement": f"x: {hukm}",
         "locus_ids": ["loc:l01"], "extractor": {"model": "m", "version": "m3.v1", "run": "t"},
         "verifier": {"models": ["v"], "agree": False}, "trust": "R0", "status": "retired", "history": [history]},
        {"entity": "Qawl", "id": qid, "masala_id": mid, "madhhab": "shafii", "rank_in_madhhab": "unknown",
         "holder": "الشافعي", "ruling": {"hukm": hukm, "conditions": {"const": True}}, "trust": "R0", "claims": [cid]},
    ]


class LostCamp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.base = pack_dir(self.tmp / "claims", n=4)
        part = self.base / "faraid" / "part.jsonl"
        rows = _jsonl(part)
        # m01: سقط معسكرٌ بردّ الحَكَم وحكمُه يخالف الباقي ⇒ يوهم الاتفاق
        rows += fallen("masala:faraid.m01", "qawl:faraid.m01.shafii", "HARAM",
                       "2026-09-29 تحكيمٌ آليّ (arbiter:x): reject — المقتطف لا يذكر الشافعي")
        # m02: ساقطٌ حكمُه كحكم الباقي ⇒ لا معسكرَ ساقط
        rows += fallen("masala:faraid.m02", "qawl:faraid.m02.shafii", "WAJIB",
                       "2026-09-30 تقاعد: مكرَّرٌ لـqawl:faraid.m02.maliki — D-107")
        _write(part, rows)
        self.part = part
        self.p = camps.Paths(base=self.base, queue=self.tmp / "queue.jsonl", adjudication=self.tmp / "adj",
                             log=self.tmp / "unformulated_log.jsonl")
        # m03: مسودّةٌ رُفض مقتطفُها فلم تُكتب قطّ — وحكمُها يخالف الباقي
        _write(self.p.queue, [
            {"why": DRAFT, "qawl": "qawl:faraid.m03.hanafi", "model": "m",
             "draft": {"madhhab": "hanafi", "holder": "أبو حنيفة", "hukm": "MUBAH", "excerpt": "قال أبو حنيفة", "page": 13}},
            {"why": "مقتطف يعبر عنواناً", "qawl": "qawl:faraid.m02.hanafi", "excerpt": "ع"},   # بلا حكم: لا يُقاس
        ])
        sheet = self.p.adjudication / "2026-09-29_v1"
        sheet.mkdir(parents=True)
        (sheet / "key.json").write_text(json.dumps({"items": {
            "c1": {"qawl": "qawl:faraid.m01.shafii", "kind": "real"},
            "c2": {"qawl": "qawl:faraid.m01.shafii", "kind": "holder"}}}), encoding="utf-8")
        (sheet / "verdicts.json").write_text(json.dumps([
            {"id": "c1", "verdict": "reject", "why": "لا يذكره"}, {"id": "c2", "verdict": "reject", "why": "مزوّرة"}],
            ensure_ascii=False), encoding="utf-8")

    def test_scan_names_the_lost_camp_its_cause_and_the_arbiters(self):
        found = {x["masala"]: x for x in camps.scan("faraid", self.p)}
        self.assertEqual({"masala:faraid.m01", "masala:faraid.m03"}, set(found), "ساقطٌ يوافق الباقي ليس معسكراً ساقطاً")
        m01 = found["masala:faraid.m01"]
        self.assertTrue(m01["consensus"])
        self.assertEqual(["WAJIB"], m01["remaining_hukms"])
        lost = m01["lost"][0]
        self.assertEqual(("qawl:faraid.m01.shafii", "HARAM", "arbiter_reject", "corpus"),
                         (lost["qawl"], lost["hukm"], lost["cause"], lost["source"]))
        self.assertEqual([{"sheet": "2026-09-29_v1", "verdict": "reject", "why": "لا يذكره"}], lost["verdicts"],
                         "حكمُ المزوّرة ليس حكماً على القول")
        m03 = found["masala:faraid.m03"]["lost"][0]
        self.assertEqual(("queue", "extract_rejected", "MUBAH"), (m03["source"], m03["cause"], m03["hukm"]))

    def test_a_qawl_with_a_live_successor_is_not_a_lost_camp(self):
        """⛔ أُعيد ترميزُه أو صياغتُه وخَلَفُه حيٌّ في مسألته ⇒ لم يسقط معسكر. وخَلَفٌ ساقطٌ أو في مسألةٍ
        أخرى لا يُعفيه، وما سقط بالشرح الكبير (D-131) ساقطٌ حقاً."""
        rows = _jsonl(self.part)
        live = "qawl:faraid.m02.maliki"                       # حيٌّ في m02 بحكم WAJIB
        rows += fallen("masala:faraid.m02", "qawl:faraid.m02.hanbali", "HARAM",
                       f"2026-09-30 تقاعد: أُعيد ترميزه: {live} (WAJIB←HARAM) — D-128: سؤالُ قيمةٍ بـ«أم» qawl:faraid.m01.maliki")
        rows += fallen("masala:faraid.m02", "qawl:faraid.m02.zahiri", "MUBAH",
                       f"2026-09-30 تقاعد: أُعيدت صياغته: {live}، qawl:faraid.m02.other.9")
        rows += fallen("masala:faraid.m02", "qawl:faraid.m02.hanafi.3", "MAKRUH",   # خَلَفُه ساقطٌ هو أيضاً
                       "2026-09-30 تقاعد: أُعيد ترميزه: qawl:faraid.m02.shafii (HARAM←MAKRUH) — D-128")
        rows += fallen("masala:faraid.m02", "qawl:faraid.m02.other", "MANDUB",      # خَلَفُه في مسألةٍ أخرى
                       "2026-09-30 تقاعد: أُعيد ترميزه: qawl:faraid.m01.maliki (WAJIB←MANDUB) — D-128")
        rows += fallen("masala:faraid.m02", "qawl:faraid.m02.other.2", "FASID",
                       "2026-09-30 تقاعد: المقتطف من الشرح الكبير لا من متن المغني — D-014 (ص46، `retag`)")
        _write(self.part, rows)
        m02 = {x["masala"]: x for x in camps.scan("faraid", self.p)}["masala:faraid.m02"]
        got = {f["qawl"].rsplit(".", 2)[-1] if f["qawl"][-1].isdigit() else f["qawl"].rsplit(".", 1)[-1]: f["cause"]
               for f in m02["lost"]}
        self.assertNotIn("hanbali", got, "المُعاد ترميزُه وخَلَفُه حيّ عُدّ معسكراً ساقطاً")
        self.assertNotIn("zahiri", got, "المُعادةُ صياغتُه وأحدُ خَلَفيه حيّ عُدّ معسكراً ساقطاً")
        self.assertEqual("reframe", got.get("3"), "خَلَفٌ ساقطٌ لا يُعفي")
        self.assertEqual("reframe", got.get("other"), "خَلَفٌ في مسألةٍ أخرى لا يُعفي")
        self.assertEqual("sharh_kabir", got.get("2"))

    def plan(self):
        return [{"masala": "masala:faraid.m01", "qawl": "qawl:faraid.m01.shafii", "why": "النصّ لا يحمله بحكمٍ واحد"}]

    def test_tag_dry_run_writes_nothing_log_is_append_only_and_rerun_is_a_noop(self):
        _write(self.p.log, [{"masala": "masala:faraid.x", "tag": "unformulated:qawl:faraid.x"}])
        c0, l0 = self.part.read_bytes(), self.p.log.read_bytes()
        got = camps.tag("faraid", self.plan(), self.p, dry_run=True, stamp="2026-09-30")
        self.assertEqual((1, 1), (got["tagged"], got["logged"]))
        self.assertEqual((c0, l0), (self.part.read_bytes(), self.p.log.read_bytes()), "التجربةُ كتبت")
        camps.tag("faraid", self.plan(), self.p, stamp="2026-09-30")
        m = next(r for r in _jsonl(self.part) if r.get("id") == "masala:faraid.m01")
        self.assertIn("unformulated:qawl:faraid.m01.shafii", m["tags"])
        self.assertTrue(self.p.log.read_bytes().startswith(l0), "السجلُّ إلحاقيّ")
        line = _jsonl(self.p.log)[-1]
        self.assertEqual(("HARAM", "arbiter_reject", ["WAJIB"]), (line["hukm"], line["cause"], line["remaining_hukms"]))
        c1, l1 = self.part.read_bytes(), self.p.log.read_bytes()
        got = camps.tag("faraid", self.plan(), self.p, stamp="2026-09-30")
        self.assertEqual((0, 1, 0), (got["tagged"], got["already"], got["logged"]))
        self.assertEqual((c1, l1), (self.part.read_bytes(), self.p.log.read_bytes()), "الإعادةُ تركت أثراً")

    def test_tag_refuses_what_is_not_a_lost_camp_or_has_no_reason(self):
        c0 = self.part.read_bytes()
        for bad in ([{"masala": "masala:faraid.m02", "qawl": "qawl:faraid.m02.shafii", "why": "س"}],
                    [dict(self.plan()[0], why=" ")],
                    self.plan() + [{"masala": "masala:faraid.m01", "qawl": "qawl:faraid.m01.maliki", "why": "س"}]):
            with self.assertRaises(SystemExit):
                camps.tag("faraid", bad, self.p)
        self.assertEqual(c0, self.part.read_bytes(), "خطّةٌ مرفوضة كتبت شيئاً")
        self.assertFalse(self.p.log.exists())

    def test_explained_masala_is_refused_unless_unlinked_and_the_unlink_is_logged(self):
        rows = _jsonl(self.part)
        key = "text:m01.q"   # مفتاحٌ قائمٌ في المدوّنة يقوم مقام الشرح
        for r in rows:
            if r.get("id") == "masala:faraid.m01":
                r["explain_simple_key"] = key
        _write(self.part, rows)
        with self.assertRaises(SystemExit):
            camps.tag("faraid", self.plan(), self.p)
        camps.tag("faraid", self.plan(), self.p, unlink_explanations=True, stamp="2026-09-30")
        m = next(r for r in _jsonl(self.part) if r.get("id") == "masala:faraid.m01")
        self.assertNotIn("explain_simple_key", m)
        self.assertTrue(any(r.get("key") == key for r in _jsonl(self.part)), "النصُّ لا يُحذف من المدوّنة (INV-08)")
        self.assertEqual({"explain_simple_key": key}, _jsonl(self.p.log)[-1]["unlinked"])


if __name__ == "__main__":
    unittest.main()
