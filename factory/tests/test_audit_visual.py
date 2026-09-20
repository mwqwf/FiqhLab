"""المدقّقُ البصريّ الآليّ (MC.7 · D-050): العيّنةُ ومزوّراتُها، وأن الصورةَ شرط، وحكمُ الورقة.

القاعدة التي تُختبر هنا: **حارسٌ يُعدَّل يجب أن يصير أصعبَ خداعاً لا أضعف.** فكلّ اختبارٍ
أدناه يحاول أن يُمرّر بابًا لا يستحقّ الشحن، والمطلوب أن يُردّ.
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import audit_visual as av


def pool(n: int = 120) -> list[dict]:
    """مدوّنةٌ صناعية: لكلّ بندٍ مقتطفٌ وصفحةٌ متمايزان، وبعضُها بقيود."""
    return [{"claim": f"claim:f.{i:03d}", "qawl": f"qawl:f.{i:03d}", "masala": f"masala:f.{i:03d}",
             "question": f"سؤال {i}", "statement": f"نسبة {i}: MUNTAFI",
             "madhhab": "hanbali", "holder": "أحمد بن حنبل",
             # ⛔ الشرطُ بصيغته **الحقيقية** في المدوّنة (Expr): ورقةٌ مفردة أو عقدةٌ مركّبة.
             # ومثبّتٌ لا يُشبه البيانات الحقيقية حارسٌ على الورق — وقد أسقط أوّلَ شوطٍ حقيقيّ.
             "conditions": ({"all": [{"var": f"var:f.b{i}.x", "op": "eq", "value": "a"},
                                     {"var": f"var:f.b{i}.y", "op": "eq", "value": "b"}]} if i % 3 == 0
                            else {"var": f"var:f.b{i}.z", "op": "eq", "value": "c"} if i % 3 == 1
                            else None),
             "source": "src:al-mughni", "page": 100 + i, "excerpt": f"نصُّ المقتطف رقم {i}",
             "verdict": None, "note": ""} for i in range(n)]


class SampleTest(unittest.TestCase):
    def test_sample_is_at_least_a_hundred_or_a_tenth(self):
        self.assertEqual(100, av.sample_size(120))
        self.assertEqual(200, av.sample_size(2000))       # 10٪ حين تتجاوز المئة
        self.assertEqual(300, av.sample_size(2000, 300))  # `--n` يرفع
        self.assertEqual(200, av.sample_size(2000, 50))   # ⛔ ولا يخفض

    def test_sheet_plants_at_least_a_fifth_forgeries_and_is_deterministic(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = av.sample("faraid", seed=3, out_dir=Path(tmp) / "a", pool=pool())
            b = av.sample("faraid", seed=3, out_dir=Path(tmp) / "b", pool=pool())
            self.assertEqual(a.read_text(encoding="utf-8"), b.read_text(encoding="utf-8"),
                             "البذرةُ نفسُها ⇒ الورقةُ نفسُها")
            head, rows = av.read_sheet(a)
            forged = [r for r in rows if r.get("_forge")]
            self.assertGreaterEqual(len(forged) / len(rows), av.FORGE_RATIO)
            self.assertGreaterEqual(len({r["_forge"] for r in forged}), 3, "لا يغلب نوعُ تزويرٍ واحد")
            self.assertEqual("visual", head["kind"])

    def test_every_forgery_kind_really_changes_the_item(self):
        import random
        p = pool()
        for kind in av.FORGE_KINDS:
            row = next(dict(r) for r in p if isinstance(r.get("conditions"), dict) and "all" in r["conditions"])
            before = dict(row)
            self.assertTrue(av.forge(row, kind, random.Random(1), p), kind)
            self.assertNotEqual(before, row, f"تزويرُ {kind} لم يغيّر شيئاً — مزوّرةٌ لا تكشف شيئاً")

    def test_dropping_a_constraint_understands_the_real_expr_shape(self):
        """⛔ الانفجارُ الذي وقع فعلاً: `conds[:-1]` على `dict` ⇒ unhashable type: 'slice'."""
        import random
        rnd = random.Random(1)
        node = {"conditions": {"all": [{"var": "v:a", "op": "eq", "value": "1"},
                                       {"var": "v:b", "op": "eq", "value": "2"}]}}
        self.assertTrue(av.forge(node, "condition", rnd, []))
        self.assertEqual(1, len(node["conditions"]["all"]), "يُحذف قيدٌ واحدٌ من العقدة المركّبة")

        leaf = {"conditions": {"var": "v:a", "op": "eq", "value": "1"}}
        self.assertTrue(av.forge(leaf, "condition", rnd, []))
        self.assertIsNone(leaf["conditions"], "القيدُ الوحيد يُحذف تماماً")

        self.assertFalse(av.forge({"conditions": None}, "condition", rnd, []), "بلا قيدٍ لا تزوير")


class RunTest(unittest.TestCase):
    def sheet(self, tmp, n=120):
        return av.sample("faraid", seed=1, out_dir=Path(tmp), pool=pool(n))

    def test_no_image_means_no_verdict(self):
        """⛔ الصورةُ شرطٌ لا تحسين: بندٌ بلا ورقةٍ لا يُحكم فيه ولا يُحتسب صواباً."""
        with tempfile.TemporaryDirectory() as tmp:
            p = self.sheet(tmp)
            st = av.run(p, client=object(), fetch=lambda *a: b"", leaves={}, titles={})
            self.assertEqual(0, st["correct"] + st["wrong"] + st["unclear"])
            _, rows = av.read_sheet(p)
            self.assertTrue(all(r.get("verdict") is None for r in rows))
            self.assertFalse(av.report(p, log=False)["pass"], "ورقةٌ بلا صورٍ لا تُشحن بها حزمة")

    def test_run_sends_the_image_and_never_leaks_the_forgery_flag(self):
        seen = []

        class Fake:
            def ask(self, prompt, json_mode=True, tag="", image=None, mime="image/jpeg"):
                seen.append((prompt, image))
                return {"verdict": "correct", "why": "—"}, "fake-model"

        with tempfile.TemporaryDirectory() as tmp:
            p = self.sheet(tmp)
            leaves = {"src:al-mughni": ("arch", {100 + i: i for i in range(120)})}
            av.run(p, client=Fake(), fetch=lambda a, lf: b"IMG", leaves=leaves, titles={"src:al-mughni": "المغني"})
            self.assertTrue(seen)
            for prompt, image in seen:
                self.assertEqual(b"IMG", image, "لا حكمَ بلا صورة")
                self.assertNotIn("_forge", prompt, "⛔ المزوّرةُ عمياء: لا يُكشف للنموذج أنها مدسوسة")


class ReportTest(unittest.TestCase):
    def build(self, tmp, verdict_of):
        p = av.sample("faraid", seed=1, out_dir=Path(tmp), pool=pool())
        head, rows = av.read_sheet(p)
        for r in rows:
            r["verdict"] = verdict_of(r)
            r["by"] = "machine:fake"
        av._write(p, head, rows)
        return p

    def test_a_clean_sheet_passes_and_is_tagged_machine(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self.build(tmp, lambda r: "wrong" if r.get("_forge") else "correct")
            res = av.report(p, log=False)
            self.assertTrue(res["pass"], res["reasons"])
            self.assertEqual("machine", res["audit_tag"])
            self.assertEqual(res["forged"], res["forged_caught"])

    def test_one_forgery_slipping_through_fails_the_whole_sheet(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = av.sample("faraid", seed=1, out_dir=Path(tmp), pool=pool())
            head, rows = av.read_sheet(p)
            first = True
            for r in rows:
                if r.get("_forge") and first:
                    r["verdict"], first = "correct", False   # مزوّرةٌ واحدةٌ صُدِّقت
                else:
                    r["verdict"] = "wrong" if r.get("_forge") else "correct"
            av._write(p, head, rows)
            res = av.report(p, log=False)
            self.assertFalse(res["pass"], "⛔ مدقّقٌ صدّق تزويراً لا تُقبل شهادتُه في البقية")
            self.assertTrue(any("مزوّرة" in x for x in res["reasons"]))

    def test_unclear_is_not_counted_correct(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self.build(tmp, lambda r: "wrong" if r.get("_forge") else "unclear")
            res = av.report(p, log=False)
            self.assertEqual(0, res["correct"])
            self.assertFalse(res["pass"], "الشكُّ على الدعوى لا لها")

    def test_accuracy_below_the_threshold_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            n = [0]

            def v(r):
                if r.get("_forge"):
                    return "wrong"
                n[0] += 1
                return "wrong" if n[0] % 20 == 0 else "correct"   # 95٪ < 98٪
            p = self.build(tmp, v)
            res = av.report(p, log=False)
            self.assertLess(res["accuracy"], av.THRESHOLD)
            self.assertFalse(res["pass"])

    def test_report_row_is_readable_by_the_shipping_gate(self):
        """`pack.audit_gate` يقرأ `pack` و`population` و`pass` — تقريرٌ لا يُقرأ ليس بوّابة."""
        from fiqhlab_factory.pack import audit_gate

        class C:
            def of(self, t):
                return [{"id": f"claim:{i}", "status": "active"} for i in range(120)]

        with tempfile.TemporaryDirectory() as tmp:
            p = self.build(tmp, lambda r: "wrong" if r.get("_forge") else "correct")
            av.report(p, log=True, out_dir=Path(tmp))
            self.assertEqual([], audit_gate("faraid", C(), log=Path(tmp) / "log.jsonl"))


class CycleTest(unittest.TestCase):
    """دورةُ الخطّ اليوميّ: **تُستأنف** الورقةُ ما دام المجتمعُ لم يكبر، ولا تُسحب بذرةٌ بالهوى."""

    def run_cycle(self, tmp, population, verdicts="wrong"):
        p = pool(population)
        with mock.patch.object(av.audit, "items", lambda pack, **kw: p), \
             mock.patch.object(av, "run", lambda sheet, limit=0: None), \
             mock.patch.object(av, "report", lambda sheet, **kw: {"sheet": sheet.name, "pass": False}):
            return av.cycle("faraid", out_dir=Path(tmp))

    def test_the_same_population_resumes_the_same_sheet(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = self.run_cycle(tmp, 120)
            b = self.run_cycle(tmp, 120)
            self.assertEqual(a["sheet"], b["sheet"], "⛔ ورقةٌ جديدةٌ كلَّ يوم لا تكتمل واحدةٌ منها أبداً")
            self.assertEqual(1, len(list(Path(tmp).glob("faraid.v*.jsonl"))))

    def test_a_grown_corpus_draws_a_new_sheet_with_the_next_seed(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = self.run_cycle(tmp, 120)
            b = self.run_cycle(tmp, 400)
            self.assertNotEqual(a["sheet"], b["sheet"])
            self.assertIn("v2", b["sheet"], "الترقيمُ متتابعٌ آلياً فلا تُنتقى بذرةٌ بعد رؤية نتيجتها")


if __name__ == "__main__":
    unittest.main()
