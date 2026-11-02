"""D-300: شاهدٌ ثانٍ من نصّ كتاب المذهب في المخزن (`corroborate_witness`).

المحروس: المقتطفُ حرفيٌّ في متن المؤلّف في صفحته، والشاهدُ يرفع الرتبة (كتابُ المذهب لا المؤلّفُ نفسُه)، والورقةُ عمياء
بصيغةٍ واحدة ومفتاحٍ خارجها، والتطبيقُ بعد المعايرة وحدها وإلحاقيٌّ بموضعٍ ودعوى موسومَين، والسقفُ (D-266) يعمل.
"""
import json
import random
from unittest import mock

from fiqhlab_factory import corroborate_witness as cw
from fiqhlab_factory import trust
from fiqhlab_factory.claims import check_id_lock, load

from tests.test_corroborate_all_d299 import AllBase
from tests.test_corroborate_sheet import A1, P, write

EX = "ومذهب مالك ان الجد يحجب الاخوة من الميراث"
GOOD = {"qawl": A1, "source": "src:c", "page": 3, "excerpt": EX, "found": True}


class WitnessBase(AllBase):
    def check(self, w):
        c = self.corpus()
        return cw.check(c, trust.verified_loci(c, self.store), w, P, {}, self.store)

    def export(self, wits=(GOOD,)):
        f = self.base / "wit.json"
        f.write_text(json.dumps(list(wits), ensure_ascii=False), encoding="utf-8")
        c = self.corpus()
        fake = [("swap", None, f"qawl:{P}.a2.hanafi")] * 20

        def forged(c, ctx, wits, pack, need, rnd):
            return [(k, wits[0], x) for k, _, x in fake]
        with mock.patch.object(cw, "forgeries", side_effect=forged):
            return cw.export(P, f, self.dir, self.key, base=self.base, store=self.store)

    def answer(self, real="same", forged="different"):
        key = json.loads(self.key.read_text(encoding="utf-8"))["items"]
        out = [{"id": cid, "verdict": real if v["kind"] == "real" else forged, "why": "اختبار"} for cid, v in key.items()]
        (self.dir / "verdicts_1.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")


class CheckTest(WitnessBase):
    def test_verbatim_excerpt_in_madhhab_book_gains_r3(self):
        got, why = self.check(GOOD)
        self.assertEqual(why, "")
        self.assertEqual(got["gain"], "R3")
        self.assertEqual(got["locus"]["source_id"], "src:c")
        self.assertIsNone(trust.verify_locus(got["locus"], trust.load_store("src:c", self.store)))

    def test_refusals(self):
        for w, frag in [({**GOOD, "excerpt": "ومذهب مالك ان الجد لا يحجب الاخوة ابدا"}, "ليس في متن"),
                        ({**GOOD, "page": 4}, "ليس في متن"),
                        ({**GOOD, "source": "src:d", "excerpt": "قال مالك يحجب الجد الاخوة فلا يرثون"}, "لا يرفع"),
                        ({**GOOD, "qawl": f"qawl:{P}.zz.maliki"}, "لا قولَ"),
                        ({**GOOD, "excerpt": "مالك"}, "طولُ"),
                        ({**GOOD, "source": "src:x"}, "غيرُ مسجَّل")]:
            got, why = self.check(w)
            self.assertIsNone(got, w)
            self.assertIn(frag, why, w)

    def test_other_work_text_is_not_the_author(self):
        write(self.store / "c.jsonl", [{"path": ["كتاب"], "page": 3, "origin": "other_work",
                                        "text": "ومذهب مالك ان الجد يحجب الاخوة من الميراث فلا شيء لهم"}])
        got, why = self.check(GOOD)
        self.assertIsNone(got)


class ExportIngestTest(WitnessBase):
    def test_sheet_is_blind_and_key_outside(self):
        r = self.export()
        self.assertEqual(r["real"], 1)
        self.assertGreaterEqual(r["forged"] / (r["real"] + r["forged"]), 0.2)
        sheet = [x for f in sorted(self.dir.glob("batch_*.json")) for x in json.loads(f.read_text(encoding="utf-8"))]
        for item in sheet:
            self.assertEqual(set(item), {"id", "ask", "a", "b"})
            self.assertEqual(set(item["b"]), {"title", "excerpt", "context"})
        text = json.dumps(sheet, ensure_ascii=False)
        self.assertNotIn("kind", text)
        self.assertNotIn("claim:", text)
        with self.assertRaises(SystemExit):
            cw.export(P, self.base / "wit.json", self.dir, self.dir / "key.json", base=self.base, store=self.store)

    def test_applied_after_calibration_with_tagged_claim(self):
        self.export()
        self.answer()
        r = cw.ingest(P, self.dir, self.key, base=self.base, store=self.store)
        self.assertTrue(r["applied"])
        self.assertEqual([d["after"] for d in r["added"]], ["R3"])
        c = self.corpus()
        self.assertEqual(c.errors, [])
        self.assertEqual(check_id_lock(c, self.base / "claims" / "ids.lock"), [])
        q = c.entities[A1]
        self.assertEqual(q["trust"], "R3")
        new = c.entities[q["claims"][-1]]
        self.assertEqual(new["extractor_family"], "claude")
        self.assertTrue(trust._is_corroboration(new))
        self.assertEqual(c.entities[new["locus_ids"][0]]["source_id"], "src:c")
        self.assertIn("claim:a1", q["claims"])   # إلحاقٌ لا استبدال
        with self.assertRaises(SystemExit):     # لا يُطبَّق مرّتين
            cw.ingest(P, self.dir, self.key, base=self.base, store=self.store)

    def test_new_build_guard_hit_restores_everything(self):
        """شاهدٌ يوقظ حارسَ التفصيل (D-139) أو القائل (D-134) على قولٍ كان يُشحن يردّ الدفعةَ كلَّها (D-300)."""
        from fiqhlab_factory import lint_claims
        self.export()
        self.answer()
        f = self.base / "claims" / P / "a.p1.jsonl"
        lock = self.base / "claims" / "ids.lock"
        before, lock_before = f.read_text(encoding="utf-8"), lock.read_text(encoding="utf-8")
        with mock.patch.object(lint_claims, "split_rulings_guard", side_effect=[[], ["qawl:x: تفصيلٌ جديد (D-139)"]]), \
                self.assertRaises(SystemExit):
            cw.ingest(P, self.dir, self.key, base=self.base, store=self.store)
        self.assertEqual(before, f.read_text(encoding="utf-8"))
        self.assertEqual(lock_before, lock.read_text(encoding="utf-8"))

    def test_failed_calibration_applies_nothing(self):
        self.export()
        self.answer(forged="same")
        before = (self.base / "claims" / P / "a.p1.jsonl").read_text(encoding="utf-8")
        r = cw.ingest(P, self.dir, self.key, base=self.base, store=self.store)
        self.assertFalse(r["applied"])
        self.assertEqual(before, (self.base / "claims" / P / "a.p1.jsonl").read_text(encoding="utf-8"))

    def test_family_cap_holds_claude_only_qawl_at_r1(self):
        f = self.base / "claims" / P / "a.p1.jsonl"
        rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines()]
        for r in rows:
            if r.get("id") == "claim:a1":
                r["extractor_family"] = "claude"
                r["verifier"] = {"models": ["anthropic:claude-agent"], "agree": True}
        write(f, rows)
        self.export()
        self.answer()
        r = cw.ingest(P, self.dir, self.key, base=self.base, store=self.store)
        self.assertEqual([d["after"] for d in r["added"]], ["R1"])
        c = self.corpus()
        self.assertTrue(trust.family_capped(c, c.entities[A1], trust.verified_loci(c, self.store)))


class ForgeriesTest(WitnessBase):
    def test_swap_is_far_and_holder_is_another_madhhab(self):
        c = self.corpus()
        from fiqhlab_factory.corroborate_sheet import _context
        ctx = _context(c, self.store)
        got, _ = cw.check(c, ctx["ok"], GOOD, P, {}, self.store)
        out = cw.forgeries(c, ctx, [got], P, 10, random.Random(1))
        for kind, w, x in out:
            if kind == "swap":
                self.assertNotEqual(c.entities[x]["masala_id"], c.entities[A1]["masala_id"])
            else:
                self.assertNotIn("مالك", x)

    def test_small_sheet_gets_more_distinct_far_swaps_d304(self):
        """D-304: ورقةٌ صغيرة لا تبلغ مسطرتَها بمبادلةٍ واحدةٍ للشاهد تُزاد مبادلاتٍ بعيدةً أخرى بلا تكرار."""
        c = self.corpus()
        from fiqhlab_factory.corroborate_sheet import _context
        ctx = _context(c, self.store)
        got, _ = cw.check(c, ctx["ok"], GOOD, P, {}, self.store)
        out = cw.forgeries(c, ctx, [got], P, 50, random.Random(1))
        swaps = [x for kind, _, x in out if kind == "swap"]
        far = [q["id"] for q in c.of("Qawl") if q["id"].startswith(f"qawl:{P}.") and q.get("trust") != "R0"
               and c.entities[q["id"]]["masala_id"] != c.entities[A1]["masala_id"]]
        self.assertGreater(len(swaps), 1 if len(far) > 1 else 0)
        self.assertEqual(len(swaps), len(set(swaps)))
        for x in swaps:
            self.assertNotEqual(c.entities[x]["masala_id"], c.entities[A1]["masala_id"])


if __name__ == "__main__":
    import unittest
    unittest.main()
