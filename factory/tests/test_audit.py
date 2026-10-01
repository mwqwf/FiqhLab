"""M3.7: العيّنة الحتمية، وحساب الدقّة، وحراس العتبة والحدّ الأدنى للعيّنة."""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import audit
from fiqhlab_factory.trust import excerpt_hash


def pack_dir(root: Path, n: int = 40) -> Path:
    """باب مصطنع فيه n دعوى صحيحة المخطط."""
    d = root / "faraid"
    d.mkdir(parents=True)
    common = root / "common"
    common.mkdir(parents=True)
    common.joinpath("c.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in [
        {"entity": "Bab", "id": "bab:faraid", "name_key": "text:bab.faraid.name"},
        {"entity": "Text", "id": "text:bab.faraid.name.ar", "key": "text:bab.faraid.name", "owner_ref": "bab:faraid",
         "kind": "name", "lang": "ar", "level": "student", "body": "الفرائض", "provenance": "human",
         "source_lang": "ar"},
        {"entity": "Source", "id": "src:bidayat-al-mujtahid", "title": "بداية المجتهد", "author": "ابن رشد",
         "role": ["comparative"], "edition": "ط 1909", "text_origin": "author", "license": "public-domain", "shippable_text": True},
    ]), encoding="utf-8")
    rows = []
    for i in range(n):
        mid, vid = f"masala:faraid.m{i:02d}", f"var:faraid.v{i:02d}"
        qid, lid, cid = f"qawl:faraid.m{i:02d}.maliki", f"loc:l{i:02d}", f"claim:l{i:02d}"
        exc = f"وقال مالك في هذه المسالة رقم {i} قولا مفصلا مشهورا عنه"
        rows += [
            {"entity": "Variable", "id": vid, "name_key": f"text:v{i:02d}.name", "type": "bool"},
            {"entity": "Text", "id": f"text:v{i:02d}.name.ar", "key": f"text:v{i:02d}.name", "owner_ref": vid,
             "kind": "name", "lang": "ar", "level": "student", "body": "متغيّر", "provenance": "human", "source_lang": "ar"},
            {"entity": "Masala", "id": mid, "bab_id": "bab:faraid", "title_key": f"text:m{i:02d}.title",
             "question_key": f"text:m{i:02d}.q", "status": "active", "variables": [vid]},
            {"entity": "Text", "id": f"text:m{i:02d}.title.ar", "key": f"text:m{i:02d}.title", "owner_ref": mid,
             "kind": "title", "lang": "ar", "level": "student", "body": f"مسألة {i}", "provenance": "human", "source_lang": "ar"},
            {"entity": "Text", "id": f"text:m{i:02d}.q.ar", "key": f"text:m{i:02d}.q", "owner_ref": mid,
             "kind": "question", "lang": "ar", "level": "student", "body": f"سؤال {i}", "provenance": "human", "source_lang": "ar"},
            {"entity": "Locus", "id": lid, "source_id": "src:bidayat-al-mujtahid", "path": ["كتاب الفرائض"],
             "page": 10 + i, "excerpt": exc, "excerpt_hash": excerpt_hash(exc)},
            {"entity": "Claim", "id": cid, "kind": "attribution", "subject_ref": qid,
             "statement": "maliki: WAJIB", "locus_ids": [lid],
             "extractor": {"model": "m", "version": "m3.v1", "run": "t"},
             "verifier": {"models": ["v"], "agree": True},
             "trust": "R1", "status": "active" if i else "disputed"},
            {"entity": "Qawl", "id": qid, "masala_id": mid, "madhhab": "maliki", "rank_in_madhhab": "unknown",
             "ruling": {"hukm": "WAJIB", "conditions": {"const": True}}, "trust": "R1", "claims": [cid]},
        ]
    (d / "part.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return d.parent


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.base = pack_dir(self.tmp / "claims")
        self.out = self.tmp / "audits"

    def sheet(self, verdicts):
        p = audit.sample("faraid", n=len(verdicts), seed=7, base=self.base, out_dir=self.out)
        head, rows = audit.read_sheet(p)
        for r, v in zip(rows, verdicts):
            r["verdict"] = v
        p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in [head] + rows), encoding="utf-8")
        return p

    def test_sample_is_deterministic_and_skips_disputed(self):
        a = audit.sample("faraid", n=12, seed=3, base=self.base, out_dir=self.out)
        ids_a = [r["claim"] for r in audit.read_sheet(a)[1]]
        b = audit.sample("faraid", n=12, seed=3, base=self.base, out_dir=self.out)
        self.assertEqual(ids_a, [r["claim"] for r in audit.read_sheet(b)[1]])
        c = audit.sample("faraid", n=12, seed=4, base=self.base, out_dir=self.out)
        self.assertNotEqual(ids_a, [r["claim"] for r in audit.read_sheet(c)[1]])
        self.assertNotIn("claim:l00", ids_a)  # المختلف عليه (disputed) ليس من المنشور
        self.assertEqual(39, audit.read_sheet(a)[0]["population"])

    def test_sheet_carries_what_the_auditor_needs(self):
        row = audit.read_sheet(audit.sample("faraid", n=1, seed=1, base=self.base, out_dir=self.out))[1][0]
        for k in ("excerpt", "page", "source", "statement", "question", "conditions"):
            self.assertTrue(row[k] not in (None, ""), k)
        self.assertIsNone(row["verdict"])

    def test_pass_requires_threshold_and_min_sample(self):
        p = self.sheet(["correct"] * 30)
        self.assertTrue(audit.report(p, out_dir=self.out)["pass"])
        p = self.sheet(["wrong"] + ["correct"] * 29)          # 96.7٪ < 98٪
        self.assertFalse(audit.report(p, out_dir=self.out)["pass"])
        p = self.sheet(["correct"] * 29)                       # كلها صواب لكن العيّنة صغيرة
        self.assertFalse(audit.report(p, out_dir=self.out)["pass"])

    def test_unclear_and_unjudged_are_not_credited(self):
        r = audit.report(self.sheet(["unclear"] + ["correct"] * 29), out_dir=self.out)
        self.assertFalse(r["pass"])
        self.assertEqual(1, r["unclear"])
        r = audit.report(self.sheet([None] + ["correct"] * 29), out_dir=self.out)
        self.assertFalse(r["pass"])
        self.assertIn("بلا حكم", " ".join(r["reasons"]))

    def test_report_is_logged(self):
        audit.report(self.sheet(["correct"] * 30), out_dir=self.out)
        log = [json.loads(ln) for ln in (self.out / "log.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual("faraid", log[-1]["audit"])
        self.assertEqual(1.0, log[-1]["accuracy"])

    def test_cost_groups_by_tag_kind(self):
        u = self.tmp / "llm_usage.jsonl"
        u.write_text("".join(json.dumps(r) + "\n" for r in [
            {"t": 1, "tag": "extract:bidaya.p10", "model": "m", "in": 100, "out": 20, "cost_usd": 0},
            {"t": 2, "tag": "extract:bidaya.p14", "model": "m", "in": 50, "out": 10, "cost_usd": 0},
            {"t": 3, "tag": "verify:qawl:x", "model": "v", "in": 5, "out": 1, "cost_usd": 0},
        ]), encoding="utf-8")
        g = audit.cost(usage=u)
        self.assertEqual({"calls": 2, "in": 150, "out": 30, "usd": 0.0}, g["extract"])
        self.assertEqual(1, g["verify"]["calls"])
        self.assertEqual(["extract"], list(audit.cost("extract:", usage=u)))

    def test_threshold_is_not_lowered(self):
        """⛔ حارس: العتبة والحدّ الأدنى ثابتان في ROADMAP — العيّنة الحدّية تُكبَّر ولا تُخفَّض العتبة."""
        self.assertEqual(0.98, audit.THRESHOLD)
        self.assertEqual(30, audit.MIN_SAMPLE)
        self.assertIn("98٪", (Path(__file__).resolve().parents[2] / "docs" / "ROADMAP.md").read_text(encoding="utf-8"))


class ShippablePopulationTest(unittest.TestCase):
    """⛔⛔ مجتمعُ التدقيق = دعاوى ما يُشحن (D-139): لا مسألةٌ محجوبةٌ ولا قولٌ مردود — بدالّةٍ واحدة للسحب والحارس.

    (‏faraid.v4 سُحبت من المدوّنة كلِّها فوقع أحدُ خطأيها في مسألةٍ `value_question:held` لا تُشحن.)
    """

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.base = pack_dir(self.tmp / "claims")
        part = self.base / "faraid" / "part.jsonl"
        rows = [json.loads(ln) for ln in part.read_text(encoding="utf-8").splitlines() if ln.strip()]
        for r in rows:
            # مسألةُ سؤالِ قيمةٍ محجوبة (‏`curate hold`) ومسألةٌ فقدت معسكراً: لا تدخلان الحزمة
            if r["id"] == "masala:faraid.m05":
                r["tags"] = ["value_question:held"]
            if r["id"] == "masala:faraid.m06":
                r["tags"] = ["camp_lost:held"]
        # وقولٌ ثانٍ في m07 رُدّت دعواه الوحيدة (‏`retired`) — يُسقطه `drop_refuted`، ولا تُعدّ دعواه
        exc = "وقال أبو حنيفة في هذه المسالة قولا آخر"
        rows += [
            {"entity": "Locus", "id": "loc:r07", "source_id": "src:bidayat-al-mujtahid", "path": ["كتاب الفرائض"],
             "page": 99, "excerpt": exc, "excerpt_hash": excerpt_hash(exc)},
            {"entity": "Claim", "id": "claim:r07", "kind": "attribution", "subject_ref": "qawl:faraid.m07.hanafi",
             "statement": "hanafi: HARAM", "locus_ids": ["loc:r07"],
             "extractor": {"model": "m", "version": "m3.v1", "run": "t"},
             "verifier": {"models": ["v"], "agree": False}, "trust": "R1", "status": "retired"},
            {"entity": "Qawl", "id": "qawl:faraid.m07.hanafi", "masala_id": "masala:faraid.m07", "madhhab": "hanafi",
             "rank_in_madhhab": "unknown", "ruling": {"hukm": "HARAM", "conditions": {"const": True}},
             "trust": "R1", "claims": ["claim:r07"]},
        ]
        part.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")

    def test_held_and_refuted_are_outside_the_population(self):
        ids = {r["claim"] for r in audit.items("faraid", base=self.base)}
        self.assertNotIn("claim:l05", ids, "دعوى مسألةٍ محجوبة (value_question:held) في مجتمع التدقيق")
        self.assertNotIn("claim:l06", ids, "دعوى مسألةٍ محجوبة (camp_lost:held) في مجتمع التدقيق")
        self.assertNotIn("claim:r07", ids, "دعوى قولٍ مردود في مجتمع التدقيق")
        self.assertIn("claim:l07", ids, "سقط القولُ الحيّ مع المردود في مسألته")
        self.assertEqual(37, len(ids))   # 40 − المختلف فيه − محجوبتان

    def test_sample_and_shipping_gate_agree_on_the_count(self):
        from fiqhlab_factory.pack import audit_population, shippable_corpus
        p = audit.sample("faraid", n=30, seed=5, base=self.base, out_dir=self.tmp / "audits")
        head, _ = audit.read_sheet(p)
        self.assertEqual(head["population"], audit_population("faraid", shippable_corpus("faraid", self.base)))
        self.assertEqual(head["population"], len(audit.items("faraid", base=self.base)))

    def test_an_old_sheet_with_a_larger_population_does_not_pass(self):
        """⛔ ورقةٌ مجتازةٌ سُحبت من مجتمعٍ أكبر (فيه المحجوب) لا تفتح البوّابة بلا سحبٍ جديد."""
        from fiqhlab_factory.pack import audit_gate, shippable_corpus
        c = shippable_corpus("faraid", self.base)
        log = self.tmp / "log.jsonl"
        log.write_text(json.dumps({"pack": "faraid", "pass": True, "population": 39}) + "\n", encoding="utf-8")
        errs = audit_gate("faraid", c, log=log)
        self.assertTrue(any("أعد السحب" in e for e in errs), f"ورقةٌ قديمةٌ بمجتمعٍ أكبر قُبلت: {errs}")
        log.write_text(json.dumps({"pack": "faraid", "pass": True, "population": 37}) + "\n", encoding="utf-8")
        self.assertEqual([], audit_gate("faraid", c, log=log))


if __name__ == "__main__":
    unittest.main()
