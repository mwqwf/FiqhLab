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

    def test_a_sampled_sheet_witnesses_its_pool_and_a_superset_sheet_still_holds(self):
        """`audit.sample` يكتب مجموعةَ المجتمع في الرأس فتقرؤها البوّابة؛ وورقةٌ مجموعتُها أوسعُ ممّا
        يُشحن اليوم (فيها المحجوب) **تبقى شاهدة** — فالحذفُ لا يُبطل (D-140 نقضاً لشرط التساوي في D-139)."""
        from fiqhlab_factory.pack import audit_gate, shippable_claims, shippable_corpus
        c = shippable_corpus("faraid", self.base)
        log = self.tmp / "log.jsonl"
        p = audit.sample("faraid", n=30, seed=5, base=self.base, out_dir=self.tmp)
        head, _ = audit.read_sheet(p)
        self.assertEqual(sorted(q["id"] for q in shippable_claims("faraid", c)), head["pool_ids"])
        log.write_text(json.dumps({"pack": "faraid", "pass": True, "population": 37, "sheet": p.name}) + "\n",
                       encoding="utf-8")
        self.assertEqual([], audit_gate("faraid", c, log=log))
        wide = self.tmp / "faraid.s9.jsonl"
        h = {"_audit": "faraid", "population": 39}
        audit.write_pool(wide, h, head["pool_ids"] + ["claim:l05", "claim:l06"])
        wide.write_text(json.dumps(h) + "\n", encoding="utf-8")
        log.write_text(json.dumps({"pack": "faraid", "pass": True, "population": 39, "sheet": wide.name}) + "\n",
                       encoding="utf-8")
        self.assertEqual([], audit_gate("faraid", c, log=log), "ورقةٌ تحتوي الحزمةَ رُفضت لأنها أوسع")


class PoolContainmentGateTest(unittest.TestCase):
    """⛔⛔ D-140: الورقةُ تشهد لمجموعة دعاوى بعينها — الحذفُ لا يُبطل، والإضافةُ تُبطل ولو تساوى العدد."""

    POOL = [f"claim:c{i}" for i in range(6)]

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.log = self.tmp / "log.jsonl"

    def corpus(self, ids):
        from fiqhlab_factory.claims import Corpus
        c = Corpus()
        for k, t, e in (("masala:faraid.m", "Masala", {"bab_id": "bab:faraid"}),
                        ("qawl:faraid.m.x", "Qawl", {"masala_id": "masala:faraid.m"})):
            c.entities[k], c.types[k] = {"id": k, **e}, t
        for i in ids:
            c.entities[i], c.types[i] = {"id": i, "status": "active", "subject_ref": "qawl:faraid.m.x"}, "Claim"
        return c

    def sheet(self, ids=None, name="faraid.v1.jsonl", with_pool=True, passed=True):
        ids = self.POOL if ids is None else ids
        p = self.tmp / name
        head = {"_audit": "faraid", "population": len(ids)}
        if with_pool:
            audit.write_pool(p, head, ids)
        p.write_text(json.dumps(head) + "\n", encoding="utf-8")
        self.log.write_text(json.dumps({"pack": "faraid", "pass": passed, "population": len(ids),
                                        "sheet": p.name, "reasons": [] if passed else ["الدقّة 90%"]},
                                       ensure_ascii=False) + "\n", encoding="utf-8")
        return p

    def gate(self, today):
        from fiqhlab_factory.pack import audit_gate
        return audit_gate("faraid", self.corpus(today), log=self.log)

    def test_dropping_a_claim_after_a_passing_sheet_does_not_void_it(self):
        self.sheet()
        self.assertEqual([], self.gate(self.POOL))
        self.assertEqual([], self.gate(self.POOL[:4]), "إسقاطُ دعوى بعد ورقةٍ مجتازة أبطلها")

    def test_adding_a_claim_voids_the_sheet_and_names_it(self):
        self.sheet()
        errs = self.gate(self.POOL + ["claim:new1", "claim:new2"])
        self.assertEqual(1, len(errs), errs)
        self.assertIn("2 دعوى", errs[0])
        self.assertIn("claim:new1", errs[0], "الرفضُ لا يذكر أوّلَ دعوى جديدة")

    def test_drop_then_add_with_equal_count_voids_the_sheet(self):
        """العطبُ الذي يفوت العدّ: إسقاطُ دعوى وإضافةُ أخرى يُبقيان العددَ ستّاً."""
        self.sheet()
        today = self.POOL[1:] + ["claim:z9"]
        self.assertEqual(len(self.POOL), len(today))
        errs = self.gate(today)
        self.assertTrue(errs and "claim:z9" in errs[0], f"إسقاطٌ ثم إضافةٌ بعددٍ متساوٍ قُبلا: {errs}")

    def test_a_failed_sheet_is_still_rejected_even_when_it_covers(self):
        self.sheet(passed=False)
        errs = self.gate(self.POOL)
        self.assertTrue(any("لم يجتز" in e for e in errs), errs)

    def test_a_sheet_without_pool_or_sidecar_is_rejected(self):
        self.sheet(with_pool=False)
        errs = self.gate(self.POOL[:2])
        self.assertTrue(errs and "بلا مجموعة" in errs[0], f"ورقةٌ بلا مجموعةٍ شهدت: {errs}")
        self.log.write_text(json.dumps({"pack": "faraid", "pass": True, "population": 6}) + "\n", encoding="utf-8")
        self.assertTrue(self.gate(self.POOL[:2]), "صفٌّ لا يسمّي ورقتَه شهد")

    def test_a_sidecar_is_read_when_the_head_has_no_pool(self):
        """كورقة faraid.v5 التي سُحبت قبل D-140: رأسُها بلا مجموعة، ومجموعتُها ملفٌّ مجاورٌ ببصمته."""
        p = self.sheet(with_pool=False)
        side = audit.pool_path(p)
        self.assertEqual("faraid.v1.pool.json", side.name)
        side.write_text(json.dumps({"ids": self.POOL, "sha256": audit.pool_digest(self.POOL)}), encoding="utf-8")
        self.assertEqual([], self.gate(self.POOL[:3]))
        self.assertTrue(self.gate(self.POOL + ["claim:x"]))

    def test_a_sidecar_with_a_wrong_fingerprint_is_rejected(self):
        p = self.sheet(with_pool=False)
        forged = self.POOL + ["claim:smuggled"]   # دعوى أُقحمت في المجموعة بعد السحب والبصمةُ للأصل
        audit.pool_path(p).write_text(json.dumps({"ids": forged, "sha256": audit.pool_digest(self.POOL)}),
                                      encoding="utf-8")
        errs = self.gate(self.POOL)
        self.assertTrue(errs and "بصمة" in errs[0], f"ملفٌّ مجاورٌ ببصمةٍ خاطئة قُبل: {errs}")

    def test_a_pool_whose_size_disagrees_with_the_head_is_rejected(self):
        p = self.sheet(with_pool=False)
        few = self.POOL[:5]
        audit.pool_path(p).write_text(json.dumps({"ids": few, "sha256": audit.pool_digest(few)}), encoding="utf-8")
        self.assertTrue(self.gate(few), "مجموعةٌ لا يطابق عددُها مجتمعَ الرأس قُبلت")

    def test_a_large_pool_goes_to_a_sidecar_with_its_fingerprint_in_the_head(self):
        ids = [f"claim:b{i:04d}" for i in range(audit.POOL_INLINE_MAX + 1)]
        p = self.sheet(ids)
        head, _ = audit.read_sheet(p)
        self.assertNotIn("pool_ids", head)
        self.assertEqual(audit.pool_digest(ids), head["pool_sha256"])
        self.assertTrue(audit.pool_path(p).exists())
        self.assertEqual([], self.gate(ids[:-1]))
        # والبصمةُ في الرأس تحرس الملفَّ المجاور أيضاً: ملفٌّ استُبدل كلُّه ببصمته الذاتية لا يمرّ
        other = ids[:-1] + ["claim:other"]
        audit.pool_path(p).write_text(json.dumps({"ids": other, "sha256": audit.pool_digest(other)}),
                                      encoding="utf-8")
        self.assertTrue(self.gate(ids[:-1]))

if __name__ == "__main__":
    unittest.main()
