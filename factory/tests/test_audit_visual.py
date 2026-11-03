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
             # سؤالٌ ثنائيٌّ كأكثر أسئلة المدوّنة: مزوّرةُ الحكم لا تُدسّ على سؤال قيمة (D-134)
             "question": f"هل سؤال {i}؟", "statement": f"نسبة {i}: MUNTAFI",
             "madhhab": "hanbali", "holder": "أحمد بن حنبل",
             # ⛔ الشرطُ بصيغته **الحقيقية** في المدوّنة (Expr): ورقةٌ مفردة أو عقدةٌ مركّبة.
             # ومثبّتٌ لا يُشبه البيانات الحقيقية حارسٌ على الورق — وقد أسقط أوّلَ شوطٍ حقيقيّ.
             # والقيمُ منطقيّةٌ كأغلب متغيّرات الفرائض (215 من 275) فيُقلب القيدُ فعلاً لا يُتخطّى.
             "conditions": ({"all": [{"var": f"var:f.b{i}.x", "op": "eq", "value": True},
                                     {"var": f"var:f.b{i}.y", "op": "eq", "value": False}]} if i % 3 == 0
                            else {"var": f"var:f.b{i}.z", "op": "eq", "value": True} if i % 3 == 1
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
            if kind == "value":
                continue   # القيمةُ المبدَّلة لا يحتملها إلا بندٌ له قيمةُ جواب (‏test_p012_phase2)
            row = next(dict(r) for r in p if isinstance(r.get("conditions"), dict) and "all" in r["conditions"])
            before = dict(row)
            # مزوّرةُ القائل تحتاج نصَّ الورقة لتختار علَماً غائباً عنه (D-134)
            ctx = {"page_text": {row["claim"]: "نص الصفحة بلا اعلام"}}
            self.assertTrue(av.forge(row, kind, random.Random(1), p, ctx), kind)
            self.assertNotEqual(before, row, f"تزويرُ {kind} لم يغيّر شيئاً — مزوّرةٌ لا تكشف شيئاً")

    def test_a_constraint_is_flipped_never_dropped(self):
        """⛔⛔ D-128: حذفُ القيد يُبقي الدعوى صادقةً على الصورة (مرّت 8/8 في faraid.v1) — فيُقلب."""
        import random
        rnd = random.Random(1)
        node = {"conditions": {"all": [{"var": "v:a", "op": "eq", "value": True},
                                       {"var": "v:b", "op": "eq", "value": False}]}}
        before = json.loads(json.dumps(node))
        self.assertTrue(av.forge(node, "condition", rnd, []))
        kids = node["conditions"]["all"]
        self.assertEqual(2, len(kids), "لا يُسقط فرع")
        self.assertEqual(1, sum(1 for x, y in zip(kids, before["conditions"]["all"]) if x != y),
                         "يُقلب قيدٌ واحدٌ بعينه")
        self.assertTrue(all(x["var"] == y["var"] and x["value"] is (not y["value"]) or x == y
                            for x, y in zip(kids, before["conditions"]["all"])), "bool ⇐ نقيضُه")

        leaf = {"conditions": {"var": "v:a", "op": "eq", "value": True}}
        self.assertTrue(av.forge(leaf, "condition", rnd, []))
        self.assertEqual({"var": "v:a", "op": "eq", "value": False}, leaf["conditions"],
                         "القيدُ الوحيد يُقلب ولا يُحذف")

        ctx = {"vars": {"v:e": {"type": "enum", "values": ["ab", "umm", "jadd"]},
                        "v:n": {"type": "int", "values": []}},
               "seen": {"v:n": [1, 2]}, "ar": {}, "masala_hukms": {}}
        enum = {"conditions": {"var": "v:e", "op": "eq", "value": "ab"}}
        self.assertTrue(av.forge(enum, "condition", rnd, [], ctx))
        self.assertIn(enum["conditions"]["value"], ("umm", "jadd"), "enum ⇐ قيمةٌ أخرى من قيم المتغيّر")
        num = {"conditions": {"var": "v:n", "op": "eq", "value": 1}}
        self.assertTrue(av.forge(num, "condition", rnd, [], ctx))
        self.assertEqual(2, num["conditions"]["value"], "عددٌ ⇐ قيمةٌ أخرى مذكورةٌ للمتغيّر")
        lone = {"conditions": {"var": "v:n", "op": "eq", "value": 2}}
        ctx1 = dict(ctx, seen={"v:n": [2]})
        self.assertFalse(av.forge(lone, "condition", rnd, [], ctx1), "عددٌ بلا قيمةٍ أخرى لا يُخترع له نقيض")
        self.assertEqual(2, lone["conditions"]["value"])
        ge = {"conditions": {"var": "v:n", "op": "ge", "value": 2}}
        self.assertTrue(av.forge(ge, "condition", rnd, [], ctx))
        self.assertEqual("lt", ge["conditions"]["op"], "المقارنةُ ⇐ متمِّمُها بعينه")

        self.assertFalse(av.forge({"conditions": None}, "condition", rnd, []), "بلا قيدٍ لا تزوير")
        self.assertFalse(av.forge({"conditions": {"const": True}}, "condition", rnd, []), "«بلا قيد» لا تزوير")

    def test_the_corpus_expression_is_never_mutated(self):
        import random
        shared = {"all": [{"var": "v:a", "op": "eq", "value": True}]}
        row = {"conditions": shared}
        self.assertTrue(av.forge(row, "condition", random.Random(1), []))
        self.assertIs(True, shared["all"][0]["value"], "⛔ التزويرُ يمسّ نسخةَ البند لا المدوّنة")

    def test_a_constraint_named_in_the_question_is_not_forged(self):
        """⛔ قيدٌ ذكره السؤالُ يُتخطّى: الدعوى المقلوبةُ فيه تناقض السؤالَ لا الصورة."""
        import random
        ar = {"var": {"v:zawj": "وجود الزوج", "v:umm": "وجود الأم"}, "val": {}}
        ctx = {"vars": {}, "seen": {}, "ar": ar, "masala_hukms": {}}
        q = "هل يُشرَّك الإخوة إذا كان في المسألة زوجٌ؟"
        only = {"question": "هل يُشرَّك الإخوة إذا كان في المسألة الزوج؟",
                "conditions": {"var": "v:zawj", "op": "eq", "value": True}}
        self.assertFalse(av.forge(only, "condition", random.Random(1), [], ctx), "تخطَّ البندَ إلى غيره")
        self.assertIs(True, only["conditions"]["value"])
        for seed in range(10):
            two = {"question": only["question"] + " " + q,
                   "conditions": {"all": [{"var": "v:zawj", "op": "eq", "value": True},
                                          {"var": "v:umm", "op": "eq", "value": True}]}}
            self.assertTrue(av.forge(two, "condition", random.Random(seed), [], ctx))
            self.assertEqual([True, False], [k["value"] for k in two["conditions"]["all"]],
                             "يُقلب غيرُ المذكور في السؤال وحده")

    def test_constraints_the_question_states_by_meaning_are_excepted(self):
        """⛔ D-128: «الأبوين فقط» و«المبعض» يذكران القيدَ بمعناه، فلا يُقلب قيدُهما بحال."""
        import random
        for (masala, var) in av.NO_FLIP:
            for value in (True, "partial"):
                row = {"masala": masala, "question": "سؤالٌ بلا لفظٍ مشترك",
                       "conditions": {"var": var, "op": "eq", "value": value}}
                ctx = {"vars": {var: {"type": "enum", "values": ["none", "partial", "full"]}},
                       "seen": {}, "ar": {}, "masala_hukms": {}}
                self.assertFalse(av.forge(row, "condition", random.Random(1), [], ctx), (masala, var))
                self.assertEqual(value, row["conditions"]["value"])
        # والقيدُ نفسُه في مسألةٍ أخرى يُقلب (الاستثناءُ بالمسألة لا بالمتغيّر وحده)
        masala, var = next(iter(av.NO_FLIP))
        other = {"masala": "masala:x", "question": "", "conditions": {"var": var, "op": "eq", "value": False}}
        self.assertTrue(av.forge(other, "condition", random.Random(1), []))
        # وفي المسألة نفسها قيدٌ آخرُ غيرُ مستثنى يُقلب وحده
        row = {"masala": "masala:faraid.b18.umariyatan_mother_share", "question": "",
               "conditions": {"all": [{"var": "var:faraid.b18.has_children_or_siblings", "op": "eq", "value": False},
                                      {"var": "var:faraid.b18.spouse_type", "op": "eq", "value": "husband"}]}}
        ctx = {"vars": {"var:faraid.b18.spouse_type": {"type": "enum", "values": ["husband", "wife"]}},
               "seen": {}, "ar": {}, "masala_hukms": {}}
        self.assertTrue(av.forge(row, "condition", random.Random(1), [], ctx))
        self.assertEqual([False, "wife"], [k["value"] for k in row["conditions"]["all"]])

    def test_an_enum_flip_is_disjoint_never_a_narrowing_or_widening(self):
        """⛔ «اثنان مطلقاً ⇐ رجلان» تضييقٌ لا نقيض، و«رجلان ⇐ اثنان مطلقاً» توسيعٌ هو حذفُ القيد بعينه."""
        import random
        var = "var:faraid.b198.acknowledgers_composition"
        ctx = {"vars": {var: {"type": "enum", "values": ["two_men", "man_and_two_women", "two_any_gender"]}},
               "seen": {}, "ar": {}, "masala_hukms": {}}
        wide = {"conditions": {"var": var, "op": "eq", "value": "two_any_gender"}}
        self.assertFalse(av.forge(wide, "condition", random.Random(1), [], ctx), "لا قيمةَ متنافيةً مع الجامعة")
        for seed in range(12):
            narrow = {"conditions": {"var": var, "op": "eq", "value": "two_men"}}
            self.assertTrue(av.forge(narrow, "condition", random.Random(seed), [], ctx))
            self.assertEqual("man_and_two_women", narrow["conditions"]["value"], "المتنافيةُ لا الجامعة")
        # وقيمةٌ مفتاحُها `any` جامعةٌ وإن لم تُسجَّل
        g = {"conditions": {"var": "v:g", "op": "eq", "value": "any_heir"}}
        ctx2 = {"vars": {"v:g": {"type": "enum", "values": ["any_heir", "son", "daughter"]}},
                "seen": {}, "ar": {}, "masala_hukms": {}}
        self.assertFalse(av.forge(g, "condition", random.Random(1), [], ctx2))

    def test_the_question_match_survives_arabic_inflection(self):
        """مطابقةُ السؤال بالقيد تتجاوز «ال» والتنوين والتصريف — وإلا زُوّر قيدٌ ذكره السؤال."""
        for a, b in (("الحائز", "حائزاً"), ("اتحاد", "اتحدت"), ("الأم", "وأم"), ("الفروض", "فرض"),
                     ("استهل", "الاستهلال"), ("اختلاف", "اختلفت")):
            self.assertTrue(av._shares_word(av._words(a) or {a}, av._words(b) or {b}), f"{a}/{b}")
        self.assertFalse(av._shares_word({"الزوج"}, {"الاخوه"}))
        ar = {"var": {"v:d": "اتحاد الدين بين المورث والوارث"}, "val": {}}
        self.assertTrue(av._in_question({"var": "v:d", "value": True}, "هل يتوارث الكفار إذا اتحدت أديانهم؟", ar))

    def test_a_forged_hukm_has_the_opposite_polarity_and_is_not_compatible(self):
        """⛔⛔ D-128: «منتفٍ ⇐ لا يجوز» نفيٌ ⇐ نفي — ليست مزوّرةً في المعنى، فمرورُها عطبُ المسطرة.
        و D-134: المزوّرةُ **الجوابُ المقابل** عن سؤالٍ ثنائيّ، ولا تُدسّ على رمزٍ جوابُه متعلّقٌ بفعل السؤال."""
        import random
        from fiqhlab_factory.i18n import COMPATIBLE
        self.assertEqual(set(), set(av.POSITIVE) & set(av.NEGATIVE))
        for code in av.HUKMS:
            for seed in range(12):
                row = {"statement": f"أحمد: {code}", "masala": "m", "question": "هل يرث؟"}
                done = av.forge(row, "hukm", random.Random(seed), [])
                if code not in av.ANSWER:
                    self.assertFalse(done, f"{code}: جوابُه عن السؤال يتعلّق بفعله فلا يُقلب بيقين")
                    continue
                self.assertTrue(done, code)
                new = av.hukm_of(row["statement"])
                self.assertTrue(row["statement"].startswith("أحمد: "), "القائلُ لا يُمسّ")
                side = av.NEGATIVE if code in av.POSITIVE else av.POSITIVE
                self.assertIn(new, side, f"{code} ⇐ {new} من القطبيّة نفسها")
                self.assertNotEqual(av.ANSWER[code], av.ANSWER[new], "الجوابُ المقابل: نعم ⇐ لا")
                self.assertNotIn((code, new), COMPATIBLE)
                self.assertNotIn((new, code), COMPATIBLE)
        self.assertFalse(av.forge({"statement": "أحمد: تعارض الأدلة", "question": "هل يرث؟"}, "hukm",
                                  random.Random(1), []), "ما خارج القطبيّتين لا يُقلب بيقين")

    def test_a_forged_hukm_prefers_an_answer_the_masala_already_has(self):
        import random
        p = [{"masala": "m1", "qawl": "q1", "holder": "مالك", "statement": "مالك: THABIT"},
             {"masala": "m1", "qawl": "q2", "holder": "أحمد", "statement": "أحمد: LA_YAJUZ"},
             {"masala": "m2", "qawl": "q3", "holder": "الشافعي", "statement": "الشافعي: WAJIB"}]
        for seed in range(12):
            row = {"statement": "أحمد: LA_YAJUZ", "masala": "m1", "qawl": "q2", "holder": "أحمد",
                   "question": "هل يرث؟"}
            av.forge(row, "hukm", random.Random(seed), p)
            self.assertEqual("أحمد: THABIT", row["statement"], "جوابٌ معقولٌ للسؤال من أقوال المسألة نفسها")

    def test_every_generated_forgery_contradicts_its_original(self):
        """على الورقة كلّها: قيدٌ مقلوبٌ لا محذوف، وحكمٌ معاكسُ القطبيّة ليس في COMPATIBLE."""
        from fiqhlab_factory.i18n import COMPATIBLE
        orig = {r["claim"]: r for r in pool()}
        with tempfile.TemporaryDirectory() as tmp:
            for seed in (1, 2, 3):
                p = av.sample("faraid", seed=seed, out_dir=Path(tmp), pool=pool(), leaves_index={})
                head, rows = av.read_sheet(p)
                self.assertEqual(av.FORGERY, head["forgery"])
                for r in rows:
                    o = orig[r["claim"]]
                    if r.get("_forge") == "condition":
                        self.assertIsNotNone(r["conditions"], "⛔ قيدٌ محذوف")
                        a, b = av._leaves_of(r["conditions"]), av._leaves_of(o["conditions"])
                        self.assertEqual(len(b), len(a), "⛔ فرعٌ مُسقَط")
                        self.assertNotEqual(o["conditions"], r["conditions"])
                    elif r.get("_forge") == "hukm":
                        h0, h1 = av.hukm_of(o["statement"]), av.hukm_of(r["statement"])
                        self.assertTrue(av.binary_question(r["question"]), "⛔ مزوّرةُ حكمٍ على سؤال قيمة")
                        self.assertNotEqual(h0 in av.POSITIVE, h1 in av.POSITIVE)
                        self.assertNotIn((h0, h1), COMPATIBLE)
                        self.assertNotIn((h1, h0), COMPATIBLE)
                    elif not r.get("_forge"):
                        self.assertEqual(o["conditions"], r["conditions"], "الصحيحُ لا يُمسّ")
                        self.assertEqual(o["statement"], r["statement"])


class RunTest(unittest.TestCase):
    def test_auditor_is_a_fourth_model_family(self):
        used = {av.model_family(m) for m in av.EXTRACTOR + av.VERIFIER + av.ARBITER}
        self.assertTrue(av.AUDITOR)
        self.assertTrue(all(av.model_family(m) not in used for m in av.AUDITOR))

    def test_guard_refuses_a_verifier_model_as_visual_auditor(self):
        with mock.patch.object(av, "AUDITOR", [av.VERIFIER[0]]), \
             mock.patch.object(av, "Client") as client:
            with self.assertRaisesRegex(RuntimeError, "ليس عائلةً رابعة"):
                av._auditor_client()
        client.assert_not_called()

    def test_same_family_as_recorded_arbiter_needs_owner_and_disclosure(self):
        """D-123: Claude يدقّق ما حكّمه Claude بإذن المالك المعلن وإفصاح الورقة وحدهما."""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "faraid").mkdir()
            (base / "faraid" / "x.jsonl").write_text(json.dumps(
                {"entity": "Claim", "id": "claim:1", "verifier": {"models": ["arbiter:anthropic:claude-agent"]}},
                ensure_ascii=False) + "\n", encoding="utf-8")
            self.assertEqual({"claude"}, av.recorded_families(base))
            self.assertTrue(av.same_family(base))
            with mock.patch.object(av, "Client") as client:
                with self.assertRaisesRegex(RuntimeError, "بلا إفصاح"):
                    av._auditor_client(base, head={"same_family_as_arbiter": False})
                av._auditor_client(base, head={"same_family_as_arbiter": True})
                client.assert_called_once()
                with mock.patch.object(av, "SAME_FAMILY_BY_OWNER", False), \
                     self.assertRaisesRegex(RuntimeError, "ليس عائلةً رابعة"):
                    av._auditor_client(base, head={"same_family_as_arbiter": True})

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
            def ask(self, prompt, json_mode=True, tag="", image=None, mime="image/jpeg", case_namespace=None):
                seen.append((prompt, image))
                return {"verdict": "correct", "why": "—"}, "fake-model"

        with tempfile.TemporaryDirectory() as tmp:
            p = self.sheet(tmp)
            # صيغةُ المخزن الحقيقية: لكلّ صفحةٍ مقاطعُها، ولكلّ مقطعٍ ورقتُه ونصُّه
            leaves = {"src:al-mughni": ("arch", {100 + i: [{"leaf": i, "text": f"نصُّ المقتطف رقم {i}"}]
                                                 for i in range(120)})}
            av.run(p, client=Fake(), fetch=lambda a, lf: b"IMG", leaves=leaves, titles={"src:al-mughni": "المغني"})
            self.assertTrue(seen)
            for prompt, image in seen:
                self.assertEqual(b"IMG", image, "لا حكمَ بلا صورة")
                self.assertNotIn("_forge", prompt, "⛔ المزوّرةُ عمياء: لا يُكشف للنموذج أنها مدسوسة")


class ForgeryAccountingTest(unittest.TestCase):
    """⛔⛔ عطبان تلازما: مزوّرةٌ لم تُعرض كانت تُعدّ «مرّت»، وتزويرُ المقتطف كان يمنع عرضَها."""

    def sheet(self, tmp):
        return av.sample("faraid", seed=1, out_dir=Path(tmp), pool=pool(), leaves_index={})

    def test_an_unshown_forgery_is_not_counted_as_slipped_through(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = self.sheet(tmp)
            head, rows = av.read_sheet(p)
            shown = 0
            for r in rows:                      # يُحكم في اثنين فقط، والباقي بلا حكم
                if r.get("_forge") and shown < 2:
                    r["verdict"], shown = "wrong", shown + 1
            av._write(p, head, rows)
            res = av.report(p, log=False)
            self.assertEqual(2, res["forged_shown"])
            self.assertEqual(2, res["forged_caught"])
            self.assertFalse(any("مزوّرة" in x for x in res["reasons"]),
                             "⛔ «لم يُعرض» ليس «مرّ» — وقد كُتب ذلك في سجلٍّ دائم")
            self.assertTrue(any("بلا حكم" in x for x in res["reasons"]), "والورقةُ ناقصةٌ لا مُجتازة")

    def test_the_leaf_is_resolved_before_forging_so_the_forgery_can_be_shown(self):
        """تزويرُ المقتطف يهدم دليلَ تعيين الورقة، فتُعيَّن **قبله** وتُحفظ في البند."""
        segs = {"src:al-mughni": ("arch", {100 + i: [{"leaf": i, "text": f"نصُّ المقتطف رقم {i}"}]
                                           for i in range(120)})}
        with tempfile.TemporaryDirectory() as tmp:
            p = av.sample("faraid", seed=1, out_dir=Path(tmp), pool=pool(), leaves_index=segs)
            _, rows = av.read_sheet(p)
            forged_excerpt = [r for r in rows if r.get("_forge") == "excerpt"]
            self.assertTrue(forged_excerpt, "لم تُدسّ مزوّرةُ مقتطفٍ أصلاً")
            for r in forged_excerpt:
                self.assertIsNotNone(r["_leaf"], "مزوّرةُ المقتطف بلا ورقة ⇒ لا تُعرض ⇒ تُعدّ مارّة")


class VoidRowTest(unittest.TestCase):
    """صفٌّ مُبطَلٌ يبقى للتاريخ ولا يُعدّ تدقيقاً — ولا يُضعف ذلك البوّابة."""

    def test_a_void_row_is_not_read_as_the_last_audit(self):
        from fiqhlab_factory.pack import audit_gate

        class C:
            def of(self, t):
                return [{"id": f"claim:{i}", "status": "active"} for i in range(50)]

        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "log.jsonl"
            log.write_text(
                json.dumps({"pack": "faraid", "pass": False, "void": True,
                            "reasons": ["قياسٌ بآلةٍ معطوبة"]}, ensure_ascii=False) + "\n",
                encoding="utf-8")
            errs = audit_gate("faraid", C(), log=log)
            self.assertTrue(errs, "⛔ ولا يُفتح الشحنُ بإبطال صفّ: غيابُ التدقيق يحجب كما يحجب فشلُه")
            self.assertTrue(any("لا تدقيق عشوائي مسجَّل" in e for e in errs),
                            f"قُرئ المُبطَلُ حكماً على المدوّنة: {errs}")


class LeafTest(unittest.TestCase):
    """⛔⛔ العطبُ الذي كشفه المدقّقُ في أوّل شوطٍ حقيقيّ: الصفحةُ المطبوعة لا تعيّن الورقة.

    «بداية المجتهد» ثلاثةُ مجلَّداتٍ في مسحٍ واحد، فالصفحةُ 286 في ثلاث أوراق — وكان يُؤخذ
    أوّلُها فتُرسل صورةُ صفحةٍ من كتاب الحجّ ويُسأل عنها المدقّقُ في دعوى مواريث.
    """

    def test_a_single_leaf_needs_no_excerpt(self):
        self.assertEqual(7, av.leaf_for([{"leaf": 7, "text": "أيُّ نصّ"}], ""))

    def test_the_excerpt_decides_between_volumes(self):
        segs = [{"leaf": 291, "text": "باب صيد المحرم وجزائه"},
                {"leaf": 705, "text": "والجمهور على أن ذكر ولد الابن يعصبهن"},
                {"leaf": 1105, "text": "فصلٌ في الهدي والضحايا"}]
        self.assertEqual(705, av.leaf_for(segs, "ذكر ولد الابن يعصبهن"))

    def test_an_undecidable_page_yields_no_image_rather_than_a_wrong_one(self):
        segs = [{"leaf": 291, "text": "نصٌّ أول"}, {"leaf": 705, "text": "نصٌّ ثانٍ"}]
        self.assertIsNone(av.leaf_for(segs, "مقتطفٌ ليس في أيّهما"),
                          "⛔ صورةٌ خاطئةٌ أسوأُ من لا صورة: تُنتج حكماً واثقاً على غير محلّه")
        self.assertIsNone(av.leaf_for([], "أيّ شيء"))

    # ── D-156: صفحةٌ مكرَّرةٌ في المسح (المغني ج7: 126/128 = ص124 · 127/129 = ص125) ──
    def test_a_duplicate_scan_of_one_page_yields_its_first_leaf_and_names_the_other(self):
        body = "وقال أبو حنيفة وأصحابه المال للبنت بالفرض والرد وهذا نصٌّ طويلٌ يملأ الصفحة " * 4
        segs = [{"leaf": 129, "text": "الابراها " + body}, {"leaf": 127, "text": "الاخرى " + body}]
        self.assertEqual((127, [129]), av.leaf_pick(segs, "المال للبنت بالفرض والرد"),
                         "أولاها في المسح حتمياً، والأخرى يُعلَم بها")
        self.assertEqual(127, av.leaf_for(segs, "المال للبنت بالفرض والرد"))
        self.assertEqual(127, av.leaf_for(list(reversed(segs)), "المال للبنت بالفرض والرد"), "لا يتعلّق بترتيب المقاطع")
        self.assertEqual((127, [129]), av.leaf_pick(segs + [{"leaf": 900, "text": "باب صيد المحرم"}], "المال للبنت"),
                         "ورقةٌ لا تحوي المقتطف لا تُعدّ من النسخ")

    def test_two_volumes_quoting_one_phrase_are_still_undecidable(self):
        segs = [{"leaf": 291, "text": "باب صيد المحرم وجزائه، قال ولد الابن يعصبهن في موضعٍ آخر"},
                {"leaf": 705, "text": "والجمهور على أن ذكر ولد الابن يعصبهن والاخوات معهن"}]
        self.assertEqual((None, []), av.leaf_pick(segs, "ولد الابن يعصبهن"),
                         "⛔ صفحتان مختلفتان بالرقم نفسه ليستا نسختين: لا صورة")

    def test_the_real_mughni_duplicate_pages_have_one_leaf(self):
        leaves = av._leaves().get("src:al-mughni", ("", {}))[1]
        if not leaves.get(125):
            self.skipTest("لا مخزن للمغني")
        self.assertEqual((127, [129]), av.leaf_pick(leaves[125], "وقال أبو حنيفة وأصحابه المال للبنت بالفرض والرد"))
        self.assertEqual({126, 128}, {s["leaf"] for s in leaves[124]})


class ArabicRenderTest(unittest.TestCase):
    """⛔ INV-11 في موضعٍ جديد: لا يُعرض على المدقّق رمزٌ لاتينيٌّ ولا تعبيرُ شرطٍ خام."""

    AR = {"hukm": {"MUNTAFI": "منتفٍ", "WAJIB": "واجب"},
          "var": {"var:a": "وجود ابن ابن", "var:b": "نوع المسألة"},
          "val": {("var:b", "tafdil"): "التفضيل"}}

    def test_ruling_codes_become_arabic_words(self):
        self.assertEqual("أحمد: منتفٍ", av.say_hukm("أحمد: MUNTAFI", self.AR))

    def test_an_expr_becomes_arabic_prose_with_value_texts(self):
        got = av.say_expr({"all": [{"var": "var:b", "op": "eq", "value": "tafdil"},
                                   {"var": "var:a", "op": "eq", "value": True}]}, self.AR)
        self.assertIn("نوع المسألة = التفضيل", got)
        self.assertIn("وجود ابن ابن: نعم", got)
        for raw in ("var", "op", "value", "tafdil", "True"):
            self.assertNotIn(raw, got, f"⛔ تسرّب «{raw}» خاماً — وهذا ما ردّ به المدقّقُ دعاوى صحيحة")

    def test_an_unreadable_constraint_is_said_not_dumped(self):
        self.assertEqual("قيدٌ غيرُ مقروء", av.say_expr({"غريب": 1}, self.AR))

    def test_const_true_is_no_constraint_not_an_unreadable_one(self):
        # كان «بلا قيد» يُعرض «قيدٌ غيرُ مقروء» فيتوقّف الحَكَمُ بسببه (D-114 ج)
        self.assertEqual("", av.say_expr({"const": True}, self.AR))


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

        from fiqhlab_factory.claims import Corpus

        # ⛔ دعاوى الحزمة هي معرّفاتُ مجتمع الورقة بعينها (`claim:f.000`…): البوّابةُ تحكم باحتوائها
        #    في مجموعة الورقة المكتوبة في رأسها لا بعددها (D-140)
        c = Corpus()
        for k, t, e in (("masala:faraid.m", "Masala", {"bab_id": "bab:faraid"}),
                        ("qawl:faraid.m.x", "Qawl", {"masala_id": "masala:faraid.m"})):
            c.entities[k], c.types[k] = {"id": k, **e}, t
        for r in pool():
            c.entities[r["claim"]] = {"id": r["claim"], "status": "active", "subject_ref": "qawl:faraid.m.x"}
            c.types[r["claim"]] = "Claim"

        with tempfile.TemporaryDirectory() as tmp:
            p = self.build(tmp, lambda r: "wrong" if r.get("_forge") else "correct")
            av.report(p, log=True, out_dir=Path(tmp))
            self.assertEqual([], audit_gate("faraid", c, log=Path(tmp) / "log.jsonl"))


class CycleTest(unittest.TestCase):
    """دورةُ الخطّ اليوميّ: **تُستأنف** الورقةُ ما دامت دعاوى اليوم في مجموعتها (D-140)، ولا تُسحب بذرةٌ بالهوى."""

    def run_cycle(self, tmp, population, force=False):
        p = pool(population)
        with mock.patch.object(av.audit, "items", lambda pack, **kw: p), \
             mock.patch.object(av, "_queue_pending", lambda pack: 0 if not force else 213), \
             mock.patch.object(av, "run", lambda sheet, limit=0: None), \
             mock.patch.object(av, "report", lambda sheet, **kw: {"sheet": sheet.name, "pass": False}):
            return av.cycle("faraid", out_dir=Path(tmp), force=force)

    def test_the_same_population_resumes_the_same_sheet(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = self.run_cycle(tmp, 120)
            b = self.run_cycle(tmp, 120)
            self.assertEqual(a["sheet"], b["sheet"], "⛔ ورقةٌ جديدةٌ كلَّ يوم لا تكتمل واحدةٌ منها أبداً")
            self.assertEqual(1, len(list(Path(tmp).glob("faraid.v*.jsonl"))))

    def test_the_visual_sheet_records_its_pool_in_its_head(self):
        with tempfile.TemporaryDirectory() as tmp:
            head, _ = av.read_sheet(Path(tmp) / self.run_cycle(tmp, 120)["sheet"])
            self.assertEqual(sorted(r["claim"] for r in pool(120)), head["pool_ids"])
            self.assertEqual(av.audit.pool_digest(head["pool_ids"]), head["pool_sha256"])

    def test_a_shrunk_population_resumes_and_a_new_claim_draws_afresh(self):
        """الحذفُ لا يُبطل الورقة فتُستأنف؛ ودعوى ليست في مجموعتها تُسحب لها ورقةٌ ببذرةٍ تالية (D-140)."""
        with tempfile.TemporaryDirectory() as tmp:
            a = self.run_cycle(tmp, 120)
            self.assertEqual(a["sheet"], self.run_cycle(tmp, 110)["sheet"], "إسقاطُ دعاوى أبطل الورقة")
            self.assertEqual("faraid.v2.jsonl", self.run_cycle(tmp, 121)["sheet"])

    def test_the_audit_waits_for_the_queue_so_quota_is_not_spent_twice(self):
        """⛔ التدقيقُ قبل حسم الطابور حصّةٌ تُنفق مرّتين: التحكيمُ يكبّر المجتمعَ فيُبطل الورقة."""
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(av, "_queue_pending", lambda pack: 213):
                res = av.cycle("faraid", out_dir=Path(tmp))
            self.assertEqual(213, res["waiting"])
            self.assertFalse(res["pass"])
            self.assertEqual([], list(Path(tmp).glob("*.jsonl")), "لا تُسحب ورقةٌ ستُبطَل")

    def test_force_overrides_the_wait_knowingly(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(av, "_queue_pending", lambda pack: 213):
                self.run_cycle(tmp, 120, force=True)
            self.assertEqual(1, len(list(Path(tmp).glob("faraid.v*.jsonl"))))

    def test_a_changed_tool_draws_a_new_sheet_and_leaves_the_old_one_untouched(self):
        """⛔ خلطُ قياسَين بآلتين أسوأُ من عدم القياس — ومزوّراتُ الآلة القديمة معطوبةٌ في ذاتها (D-128)،
        فلا يُصلحها محوُ الأحكام: ورقةٌ جديدةٌ ببذرةٍ تالية، والقديمةُ سجلٌّ دائمٌ لا يُكتب فوقه."""
        with tempfile.TemporaryDirectory() as tmp:
            a = self.run_cycle(tmp, 120)
            old = Path(tmp) / a["sheet"]
            head, rows = av.read_sheet(old)
            for r in rows[:5]:
                r["verdict"], r["by"] = "correct", "machine:قديم"
            head["tool"] = "v-قديمة"
            head.pop("forgery", None)
            av._write(old, head, rows)
            frozen = old.read_bytes()

            b = self.run_cycle(tmp, 120)
            self.assertEqual("faraid.v2.jsonl", b["sheet"], "الترقيمُ متتابع: الورقةُ القادمة v2")
            self.assertEqual(frozen, old.read_bytes(), "⛔ الورقةُ القديمة لا تُمسّ")
            head2, rows2 = av.read_sheet(Path(tmp) / b["sheet"])
            self.assertEqual((av.TOOL, av.AUDITOR, av.FORGERY),
                             (head2["tool"], head2["auditor"], head2["forgery"]))
            self.assertEqual(0, sum(1 for r in rows2 if r.get("verdict")), "لا حكمَ منقولٌ من الآلة القديمة")
            c = self.run_cycle(tmp, 120)
            self.assertEqual(b["sheet"], c["sheet"], "والجديدةُ تُستأنف بآلتها")

    def test_a_sheet_forged_by_the_old_forger_is_not_resumed(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = self.run_cycle(tmp, 120)
            head, rows = av.read_sheet(Path(tmp) / a["sheet"])
            head["forgery"] = 1
            av._write(Path(tmp) / a["sheet"], head, rows)
            self.assertNotEqual(a["sheet"], self.run_cycle(tmp, 120)["sheet"])

    def test_a_grown_corpus_draws_a_new_sheet_with_the_next_seed(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = self.run_cycle(tmp, 120)
            b = self.run_cycle(tmp, 400)
            self.assertNotEqual(a["sheet"], b["sheet"])
            self.assertIn("v2", b["sheet"], "الترقيمُ متتابعٌ آلياً فلا تُنتقى بذرةٌ بعد رؤية نتيجتها")


class NeighborPageTest(unittest.TestCase):
    """⛔ D-128: الموضعُ عند حدّ الصفحة — القائلُ في آخر السابقة — كان يُعرض بورقةٍ واحدة فيُحكم «unclear»."""

    BODY = "كلامٌ في غير المسألة " * 40

    def segs(self, text, leaf=50):
        return [{"leaf": leaf, "text": text}]

    def test_the_neighbor_is_chosen_by_the_excerpt_position(self):
        ex = "فللأخت النصف والباقي للعصبة"
        known = {49, 50, 51}
        self.assertEqual(49, av.neighbor_leaf(self.segs(ex + " " + self.BODY), 50, ex, "", known),
                         "في أوّل الورقة ⇐ السابقة (القائلُ قبل الحدّ)")
        self.assertEqual(51, av.neighbor_leaf(self.segs(self.BODY + " " + ex), 50, ex, "", known),
                         "في آخرها ⇐ التالية")
        self.assertIsNone(av.neighbor_leaf(self.segs(self.BODY + ex + " " + self.BODY), 50, ex, "", known),
                          "في وسطها ⇐ صورةٌ واحدة")
        self.assertEqual(49, av.neighbor_leaf(self.segs(self.BODY + ex + " " + self.BODY), 50, ex,
                                              "أبو حنيفة", known),
                         "القائلُ غيرُ مذكورٍ في الورقة ⇐ النسبةُ قبل الحدّ")
        self.assertIsNone(av.neighbor_leaf(self.segs(ex + " " + self.BODY), 50, ex, "", {50, 51}),
                          "مجاورةٌ ليست في المخزن لا تُطلب")
        self.assertIsNone(av.neighbor_leaf(self.segs(self.BODY), 50, ex, "", known), "مقتطفٌ ليس فيها")

    # ── D-153 ──
    B122 = "ومالك وأهل المدينة والشافعي وأبو حنيفة وصاحباه، وأهل البصرة الا أن أبا حنيفة وأهل البصرة جعلوا " \
           "الرد وذوي الارحام أحق من بيت المال"

    def b122(self):
        """مقاطعُ المخزن كما هي لمسح المغني حول b122: الورقةُ 126 (ص124 مطبوعةً، والمخزنُ يسمّيها 122) رأسُها مقطعٌ
        مستقلّ، ومتنُها يبدأ بالموضع؛ و128 نسخةٌ ثانيةٌ منها في المسح، و125 = ص121 (ص122–123 ليستا في المسح)،
        وأسفلَ كلّ ورقةٍ «الشرح الكبير» (`other_work`)."""
        lines = (self.B122 + "\nلان الميراث انما ثبت بالنص ولا نص في توريث الام أكثر من الثلث " + self.BODY)
        sharh = {"origin": "other_work", "text": "العلم فعلى هذا ينبغي أن تكون الجهات ثلاثة " + self.BODY}
        segs = {
            125: [{"origin": "author", "text": "( المغني والشرح الكبير ) أحكام ميراث ابن الملاعنة ۱۲۱\nولا دبر "
                                                + self.BODY + " كالرضاع"}],
            126: [{"origin": "author", "text": "أحكام ميراث ابن الملاعنة"}, {"origin": "author", "text": lines}, sharh],
            127: [{"origin": "author", "text": "الاخرى لها الباقي بالتعصيب " + self.BODY}],
            128: [{"origin": "author", "text": "أحكام ميراث ابن الملاعنة\n" + lines}, sharh],
            129: [{"origin": "author", "text": "الابراها الباقي بالعصبة " + self.BODY}],
        }
        by_page = {lf - 4: [dict(s, leaf=lf, page=lf - 4) for s in ss] for lf, ss in segs.items()}
        return by_page

    def test_b122_the_previous_scan_leaf_is_not_the_previous_page(self):
        by_page = self.b122()
        segs, known = by_page[122], set(range(125, 130))
        leaf = av.leaf_for(segs, self.B122)
        self.assertEqual(126, leaf)
        self.assertEqual(125, av.neighbor_leaf(segs, leaf, self.B122, "الشافعي", known),
                         "بلا نصّ المصدر (آلة v7): السابقةُ في المسح — ص121 لا تحمل صدرَ الجملة")
        self.assertIsNone(av.neighbor_leaf(segs, leaf, self.B122, "الشافعي", known, av._author_texts(by_page)),
                          "المقتطفُ في ورقةٍ أخرى من المتن (128) ⇐ المسحُ مكرَّرٌ حوله ⇐ لا مجاورة، والحكمُ على الورقة وحدها")
        # ونسختُه الثانية (128) كذلك: سابقتُها 127 هي ص125 لا ص123
        self.assertIsNone(av.neighbor_leaf(by_page[124], 128, self.B122, "الشافعي", known, av._author_texts(by_page)))

    def test_the_commentary_quoting_the_author_is_not_a_duplicate_scan(self):
        by_page = self.b122()
        by_page[123] = [dict(s, leaf=127, page=123) for s in
                        [{"origin": "author", "text": "الاخرى لها الباقي " + self.BODY},
                         {"origin": "other_work", "text": "وقال الشارح " + self.B122}]]
        del by_page[124]
        segs = by_page[122]
        self.assertNotIn(127, [lf for lf, t in av._author_texts(by_page).items() if self.B122[:10] in t])
        self.assertEqual(125, av.neighbor_leaf(segs, 126, self.B122, "الشافعي", set(range(125, 130)),
                                               av._author_texts(by_page)),
                         "عبارةٌ نقلها «الشرح الكبير» في ورقةٍ أخرى ليست نسخةً من المسح")

    def test_a_separate_running_header_segment_is_not_counted_in_the_edge(self):
        ex = "فللأخت النصف والباقي للعصبة"
        known = {49, 50, 51}
        lead = "ق" * 230 + " "
        head = {"leaf": 50, "text": "باب ميراث الأخوات مع البنات ( المغني والشرح الكبير ) ۱۲۳"}
        body = {"leaf": 50, "text": lead + ex + " " + self.BODY}
        self.assertEqual(49, av.neighbor_leaf([head, body], 50, ex, "", known),
                         "الموضعُ بعد 231 حرفاً من المتن: في حدّه ولو سبقه رأسٌ من 50 حرفاً")
        self.assertIsNone(av.neighbor_leaf([dict(head, text=head["text"] + "\n" + "ك" * 40), body], 50, ex, "", known),
                          "مقطعٌ أوّلُ من أكثر من سطرٍ متنٌ لا رأس — يبقى محسوباً")
        self.assertIsNone(av.neighbor_leaf([{"leaf": 50, "text": head["text"] + "\n" + lead + ex + " " + self.BODY}],
                                           50, ex, "", known),
                          "والرأسُ المدمجُ في أوّل مقطع المتن لا يُميَّز حتمياً فيبقى محسوباً كما كان")

    def test_a_duplicate_is_matched_on_whole_words(self):
        self.assertTrue(av._occurs("قال احمد نص المقتطف رقم 2 ثم", "نص المقتطف رقم 2"))
        self.assertFalse(av._occurs("قال احمد نص المقتطف رقم 20", "نص المقتطف رقم 2"))
        self.assertFalse(av._occurs("ونص المقتطف رقم 2", "نص المقتطف رقم 2"))

    def edge_pool(self):
        p = pool()
        for i, r in enumerate(p):
            r["excerpt"] = f"نصُّ المقتطف رقم {i}"
        return p

    def edge_leaves(self):
        # زوجيُّ الترتيب في أوّل ورقته (عند الحدّ)، وفرديُّه في وسطها
        # والقائلُ مذكورٌ في الورقة فلا يستدعي السابقةَ وحده
        return {"src:al-mughni": ("arch", {100 + i: [{"leaf": i, "text": (f"نصُّ المقتطف رقم {i} قاله أحمد بن حنبل "
                                                                          + self.BODY) if i % 2 == 0 else
                                                      (self.BODY + f" قال أحمد بن حنبل نصُّ المقتطف رقم {i} "
                                                       + self.BODY)}]
                                           for i in range(120)})}

    def test_two_images_are_shown_at_the_edge_and_one_elsewhere_blindly(self):
        seen = {}

        class Fake:
            def ask(self, prompt, json_mode=True, tag="", image=None, mime="image/jpeg", case_namespace=None):
                seen[tag] = (prompt, image)
                return {"verdict": "correct", "why": "—"}, "fake-model"

        leaves = self.edge_leaves()
        with tempfile.TemporaryDirectory() as tmp:
            p = av.sample("faraid", seed=1, out_dir=Path(tmp), pool=self.edge_pool(), leaves_index=leaves)
            _, rows = av.read_sheet(p)
            av.run(p, client=Fake(), fetch=lambda a, lf: f"IMG{lf}".encode(), leaves=leaves, titles={}, ar={})
            both = 0
            for r in rows:
                i = int(r["claim"].rsplit(".", 1)[1])
                prompt, image = seen[f"audit-visual:{r['claim']}"]
                self.assertNotIn("_forge", prompt)
                if i % 2 == 0 and i > 0:
                    self.assertEqual([f"IMG{i}".encode(), f"IMG{i - 1}".encode()], image,
                                     "الصفحةُ أوّلاً ثم السابقة")
                    self.assertIn("صورةٌ ثانية", prompt)
                    both += 1
                else:
                    self.assertEqual(f"IMG{i}".encode(), image)
                    self.assertNotIn("صورةٌ ثانية", prompt)
            self.assertTrue(both)
            # ⛔ العمى: عددُ الصور تابعٌ لموضع المقتطف الصحيح لا للتزوير
            for r in rows:
                i = int(r["claim"].rsplit(".", 1)[1])
                self.assertEqual(i - 1 if i % 2 == 0 and i > 0 else None, r["_leaf2"], r.get("_forge"))

    def test_a_missing_neighbor_means_no_verdict_not_half_a_page(self):
        leaves = self.edge_leaves()

        class Fake:
            def ask(self, *a, **k):
                return {"verdict": "correct", "why": "—"}, "fake-model"

        def fetch(a, lf):
            if lf % 2:   # المجاوراتُ (فرديّة) غيرُ مجلوبة
                raise FileNotFoundError(lf)
            return b"IMG"

        with tempfile.TemporaryDirectory() as tmp:
            p = av.sample("faraid", seed=1, out_dir=Path(tmp), pool=self.edge_pool(), leaves_index=leaves)
            av.run(p, client=Fake(), fetch=fetch, leaves=leaves, titles={}, ar={})
            _, rows = av.read_sheet(p)
            for r in rows:
                if r["_leaf2"] is not None:
                    self.assertIsNone(r["verdict"], "⛔ لا حكمَ على موضعٍ يعبر الحدّ بنصف صورته")

    def test_the_neighbor_leaves_are_fetched_ahead(self):
        need = av.leaves_needed("faraid", pool=self.edge_pool(), leaves=self.edge_leaves(),
                                base=Path("/nonexistent"))
        got = {x["leaf"] for x in need}
        self.assertEqual(set(range(120)), got)
        self.assertTrue(any(x["neighbor_of"] for x in need))


    def test_the_second_half_of_a_boundary_pair_is_fetched_too(self):
        """claim:a2b5d3c9ff3312c3 (b206، ص209/210): ورقةُ الشطر الثاني (‏`page2`/`excerpt2`) لم تكن تُجلب فبقي بلا صورة."""
        leaves = {"src:al-mughni": ("arch", {209: [{"leaf": 213, "text": "قال محمد بن الحسن القول قول من المال في يده"}],
                                             210: [{"leaf": 214, "text": "فانه لا ينبغى للقاضي أن يحول المال عن موضعه"}]})}
        r = {"claim": "claim:x", "source": "src:al-mughni", "page": 209, "holder": "محمد بن الحسن",
             "excerpt": "القول قول من المال في يده", "page2": 210, "excerpt2": "لا ينبغى للقاضي أن يحول المال"}
        need = av.leaves_needed("faraid", pool=[r], leaves=leaves, base=Path("/nonexistent"))
        self.assertIn(214, {x["leaf"] for x in need})


class HeldLeavesTest(unittest.TestCase):
    """‏`fetch-leaves --held`: المحجوبةُ خارجَ المجتمع، فأوراقُها تُحدَّد للجلب وحده بلا أن تدخل التدقيق."""

    def test_held_pool_is_held_only_and_disjoint_from_the_audit_population(self):
        from fiqhlab_factory import audit
        held = av.held_pool("faraid")
        self.assertTrue(held, "مدوّنةُ المواريث فيها مسائلُ محجوبة")
        shipped = {r["claim"] for r in audit.items("faraid")}
        self.assertFalse(shipped & {r["claim"] for r in held})
        self.assertTrue(all(r["source"] and r["excerpt"] for r in held))


class D134ForgeryTest(unittest.TestCase):
    """⛔⛔ D-134: مزوّراتٌ مرّت في faraid.v2 وهي صادقةٌ على الصفحة أو على سؤالٍ لا يُجاب بنعم/لا — عطبُ المسطرة.
    كلُّ اختبارٍ هنا مبنيٌّ على حالةٍ قُرئت بعينها في الورقة، ويُطبَّق على النوع كلّه لا على الحالة."""

    PAGE64 = av.normalize("وحكي أيضا عن عمران بن الحصين وجابر بن عبدالله وبه قال قتادة وإسحاق وأبو ثور "
                          "ونعيم بن حماد وأبو حنيفة والمزني وابن شريح وداود وابن المنذر والأوزاعي")

    def test_a_forged_holder_is_absent_from_the_page_text(self):
        """8d3d6c89: «داود ⇐ إسحاق بن راهويه» وص64 تقول «وبه قال قتادة وإسحاق … وداود»."""
        import random
        for seed in range(40):
            row = {"claim": "c", "masala": "m", "holder": "داود", "madhhab": "zahiri", "statement": "داود: MANI"}
            self.assertTrue(av.forge(row, "holder", random.Random(seed), [], {"page_text": {"c": self.PAGE64}}))
            self.assertNotIn(row["holder"], ("إسحاق بن راهويه", "الأوزاعي", "داود"), "علَمٌ في نصّ الصفحة")
            self.assertFalse(av.name_in_text(av.FAKE_HOLDERS[row["holder"]], self.PAGE64))
        # «أبو ثور» لا يُحسب «الثوري»، ولا «أحمد» «محمد»
        self.assertFalse(av.name_in_text(av.FAKE_HOLDERS["سفيان الثوري"][:1], av.normalize("وأبو ثور")))
        self.assertTrue(av.name_in_text(("اسحق",), av.normalize("وقال اسحق يلحقه")))

    def test_no_holder_forgery_without_the_page_text_or_when_every_name_is_there(self):
        import random
        row = {"claim": "c", "masala": "m", "holder": "مالك"}
        self.assertFalse(av.forge(dict(row), "holder", random.Random(1), []), "لا نصَّ ⇒ لا يُتحقَّق الغياب")
        every = " ".join(t for toks in av.FAKE_HOLDERS.values() for t in toks)
        self.assertFalse(av.forge(dict(row), "holder", random.Random(1), [], {"page_text": {"c": every}}))

    def test_a_forged_holder_is_not_a_live_holder_of_the_masala(self):
        import random
        others = [{"masala": "m", "qawl": "q2", "holder": name} for name in list(av.FAKE_HOLDERS)[:-1]]
        for seed in range(12):
            row = {"claim": "c", "masala": "m", "qawl": "q1", "holder": "مالك"}
            self.assertTrue(av.forge(row, "holder", random.Random(seed), others, {"page_text": {"c": "نص"}}))
            self.assertEqual(list(av.FAKE_HOLDERS)[-1], row["holder"])

    def test_no_hukm_forgery_on_a_value_question(self):
        """cbf5bd31 «كيف تقسم الفريضة الخرقاء» · ec92ef44 «ما مقدار فرض الأم» — لا جوابَ لهما بنعم أو لا."""
        import random
        for q in ("كيف تقسم الفريضة الخرقاء (أم، أخت، وجد)؟", "ما مقدار فرض الأم إذا انحصر الورثة؟",
                  "ما الذي يلزم المقِرَّ دفعه للثاني؟", "هل يرث العبد المبعض ويورث أم لا؟ وكيف يكون ذلك؟",
                  "هل يحجب الجد الإخوة أم يرثون معه؟", "لمن يكون ولاء العبد؟"):
            self.assertFalse(av.binary_question(q), q)
            row = {"statement": "عثمان: THABIT", "masala": "m", "question": q}
            self.assertFalse(av.forge(row, "hukm", random.Random(1), []), q)
        for q in ("هل يرث الكافر إذا أسلم قبل أن يقسم الميراث؟", "هل يرث أم لا؟",
                  "إذا تزوج عدة نسوة ولم يعلم السابق، فهل يكون وطؤها تعييناً؟"):
            self.assertTrue(av.binary_question(q), q)

    def test_a_forged_hukm_never_matches_a_live_qawl_of_the_same_holder_or_madhhab(self):
        import random
        q = "هل يتوارث الزوجان إذا تم اللعان؟"
        same_madh = [{"masala": "m", "qawl": "q2", "holder": "الأثرم عن أحمد", "madhhab": "hanbali",
                      "statement": "الأثرم عن أحمد: THABIT"}]
        row = {"statement": "أحمد: MUNTAFI", "masala": "m", "qawl": "q1", "holder": "أحمد", "madhhab": "hanbali",
               "question": q}
        self.assertFalse(av.forge(dict(row), "hukm", random.Random(1), same_madh), "يطابق قولاً حيّاً بالمذهب")
        by_holder = [dict(same_madh[0], madhhab="other")]
        self.assertFalse(av.forge(dict(row, madhhab="other"), "hukm", random.Random(1), by_holder),
                         "يطابق قولاً حيّاً بالقائل")
        other = [dict(same_madh[0], holder="مالك", madhhab="maliki")]
        r = dict(row)
        self.assertTrue(av.forge(r, "hukm", random.Random(1), other), "قولُ غيره لا يمنع")
        self.assertEqual("THABIT", av.hukm_of(r["statement"]))

    def test_no_hukm_forgery_when_the_holder_has_two_views_at_the_locus(self):
        """2c2e3f0a: «ففيه روايتان (احداهما) لا يتوارثان» ⇐ «رواية عن أحمد: ثابت» قد تكون الروايةَ الأخرى."""
        import random
        q = "هل يتوارث الزوجان إذا تم اللعان بينهما؟"
        for holder, excerpt in (("أحمد", "ففيه روايتان ( احداهما ، لا يتوارثان"), ("رواية عن أحمد", "لا يتوارثان"),
                                ("الشافعي", "وهو أحد قوليه"), ("أحمد", "فيه وجهان"),
                                ("أحمد بن حنبل (في رواية)", "لا يتوارثان"), ("الشافعي في القديم", "لا يتوارثان")):
            row = {"statement": f"{holder}: MUNTAFI", "masala": "m", "holder": holder, "excerpt": excerpt,
                   "question": q}
            self.assertFalse(av.forge(row, "hukm", random.Random(1), []), (holder, excerpt))

    def test_a_binary_question_shows_the_ruling_as_its_answer_for_real_and_forged_alike(self):
        """8286ae6c: «والنسبةُ إلى أبي حنيفة ثابتة» — «الحكم: ثابت» المجرّد قُرئ «القولُ ثابتٌ في الصفحة»."""
        ar = {"hukm": {"THABIT": "ثابت", "MUNTAFI": "منتفٍ", "JAIZ": "جائز", "LA_YAJUZ": "لا يجوز", "MANI": "مانع"}}
        q = "هل يرث الكافر إذا أسلم قبل أن يقسم الميراث؟"
        self.assertEqual("أنّ جوابَ السؤال: نعم (ثابت)", av.say_ruling({"statement": "أبو حنيفة: THABIT", "question": q}, ar))
        self.assertEqual("أنّ جوابَ السؤال: لا (منتفٍ)", av.say_ruling({"statement": "أبو حنيفة: MUNTAFI", "question": q}, ar))
        self.assertEqual("أنّ جوابَ السؤال: نعم (جائز)", av.say_ruling({"statement": "x: JAIZ", "question": q}, ar))
        self.assertEqual("أنّ جوابَ السؤال: لا (لا يجوز)", av.say_ruling({"statement": "x: LA_YAJUZ", "question": q}, ar))
        self.assertEqual("أنّ جوابَ السؤال: مانع", av.say_ruling({"statement": "x: MANI", "question": q}, ar),
                         "رمزٌ جوابُه متعلّقٌ بفعل السؤال لا يُقال فيه نعم/لا")
        self.assertEqual("أن الحكم: ثابت", av.say_ruling({"statement": "x: THABIT", "question": "كيف تقسم؟"}, ar))

        seen = []

        class Fake:
            def ask(self, prompt, json_mode=True, tag="", image=None, mime="image/jpeg", case_namespace=None):
                seen.append(prompt)
                return {"verdict": "correct", "why": "—"}, "fake-model"

        leaves = {"src:al-mughni": ("arch", {100 + i: [{"leaf": i, "text": f"نصُّ المقتطف رقم {i}"}]
                                             for i in range(120)})}
        with tempfile.TemporaryDirectory() as tmp:
            p = av.sample("faraid", seed=1, out_dir=Path(tmp), pool=pool(), leaves_index=leaves)
            av.run(p, client=Fake(), fetch=lambda a, lf: b"IMG", leaves=leaves, titles={}, ar=ar)
            _, rows = av.read_sheet(p)
            self.assertTrue(any(r.get("_forge") == "hukm" for r in rows))
            self.assertEqual(len(rows), len(seen))
            for prompt in seen:
                self.assertIn("أنّ جوابَ السؤال: ", prompt, "حقيقيٌّ ومزوّرٌ بالعرض نفسه")
                self.assertNotIn("أن الحكم:", prompt)
                self.assertEqual(["correct|wrong|unclear"],
                                 __import__("re").findall(r'"verdict"\s*:\s*"([a-z_|]+)"', prompt))


class RealCorpusForgeryTest(unittest.TestCase):
    """⛔ D-066 · D-080: مثبّتٌ لا يُشبه البيانات الحقيقية حارسٌ على الورق — فيُقاس على المدوّنة نفسها."""

    def test_forgeries_on_the_real_corpus_contradict_their_originals(self):
        import random
        from fiqhlab_factory.claims import ROOT
        from fiqhlab_factory.i18n import COMPATIBLE
        if not (ROOT / "claims" / "faraid").exists():
            self.skipTest("لا مدوّنة فرائض")
        items = av.audit.items("faraid")
        from fiqhlab_factory.pack import shippable_corpus
        from fiqhlab_factory.lint_claims import attribution_basis
        corpus = shippable_corpus("faraid")
        contextual = set()
        for item in items:
            basis = attribution_basis(corpus, item["claim"])
            self.assertEqual(item.get("attribution_basis"), basis)
            if basis is not None:
                contextual.add(item["claim"])
        ctx = av._forge_ctx()
        # نصُّ المخزن لورقة كلّ بندٍ والورقتين حولها — كما يبنيه `sample` (D-134)
        leaves = av._leaves()
        texts = {src: av._leaf_texts(bp) for src, (_, bp) in leaves.items()}
        page_text = {}
        for r in items:
            lf = av.leaf_for(leaves.get(r["source"], ("", {}))[1].get(r["page"]) or [], r["excerpt"])
            # الورقةُ المكمِّلة (‏`supp:…`) لا نصَّ مسحٍ حولها — كما يتركها `sample` و`_page_texts` (D-157)
            if lf is not None and not av.is_supp(lf):
                page_text[r["claim"]] = " ".join(texts[r["source"]].get(x, "") for x in (lf - 1, lf, lf + 1))
        ctx = {**ctx, "page_text": page_text}
        cond = hukm = holder = 0
        for i, r in enumerate(items):
            for kind in ("condition", "hukm", "holder"):
                row = json.loads(json.dumps(r))
                if kind == "holder" and r["claim"] in contextual:
                    self.assertFalse(av.forge(row, kind, random.Random(i), items, ctx))
                    self.assertEqual(row, r, "D209: لا مزوّرة اسم ولا تعديل صف للتقرير المذهبي")
                    continue
                if not av.forge(row, kind, random.Random(i), items, ctx):
                    continue
                if kind == "condition":
                    cond += 1
                    a, b = av._leaves_of(row["conditions"]), av._leaves_of(r["conditions"])
                    self.assertEqual(len(b), len(a), r["claim"])
                    changed = [(x, y) for (x, _), (y, _) in zip(a, b) if x != y]
                    self.assertEqual(1, len(changed), r["claim"])
                    new, old = changed[0]
                    self.assertFalse(av._in_question(old, r["question"], ctx["ar"]),
                                     f"{r['claim']}: قيدٌ ذكره السؤالُ زُوّر")
                    meta = ctx["vars"].get(old["var"]) or {}
                    if meta.get("type") == "enum" and new["op"] == "eq":
                        self.assertIn(new["value"], meta["values"], "قيمةٌ من قيم المتغيّر لا مخترَعة")
                elif kind == "holder":
                    holder += 1
                    self.assertFalse(av.name_in_text(av.FAKE_HOLDERS[row["holder"]], page_text[r["claim"]]),
                                     f"{r['claim']}: العلَمُ المزوَّر في نصّ الصفحة (D-134)")
                    self.assertFalse(av._name_tokens(row["holder"]) & av._name_tokens(r["holder"] or ""))
                else:
                    hukm += 1
                    h0, h1 = av.hukm_of(r["statement"]), av.hukm_of(row["statement"])
                    self.assertTrue(av.binary_question(r["question"]), f"{r['claim']}: سؤالُ قيمة (D-134)")
                    self.assertFalse(av._hukm_collides(r, h1, items), f"{r['claim']}: يطابق قولاً حيّاً (D-134)")
                    self.assertNotEqual(h0 in av.POSITIVE, h1 in av.POSITIVE, r["claim"])
                    self.assertNotIn((h0, h1), COMPATIBLE)
                    self.assertNotIn((h1, h0), COMPATIBLE)
        # كانت عتبةً مطلقة (> 10) ضُبطت على مدوّنةٍ أكبر؛ والحجبُ (D-139…D-141) يُنقص المسائل ذات القيود
        self.assertGreater(cond, 5, "قيودٌ تُقلب فعلاً — لا تخطٍّ دائم")
        # ⛔ D-134 قصر مزوّرةَ الحكم على السؤال الثنائيّ والرموز البيّنة الجواب وبلا تصادمٍ مع قولٍ حيّ (كانت > 500)
        self.assertGreater(hukm, 200)
        # نسبةً لا عدداً: المجتمعُ صار ما يُشحن وحده (D-139: 573 ⇐ 438)، و«أكثرُ البنود» نسبةٌ لا رقمٌ مطلق
        eligible = len(items) - len(contextual)
        self.assertGreater(eligible, 0, "لا تُفرغ عينة مزوّرات الأسماء")
        self.assertGreater(holder, 0.85 * eligible, "علَمٌ غائبٌ متاحٌ لأكثر البنود المؤهلة لتزوير الاسم")


if __name__ == "__main__":
    unittest.main()


class QueueOfHeldMasailTest(unittest.TestCase):
    """بندُ طابورٍ في مسألةٍ محجوبة لا يؤخّر التدقيق: لا يدخل الحزمة ولا المجتمع (D-137)."""

    def test_only_shippable_disputes_count(self):
        from types import SimpleNamespace
        from fiqhlab_factory import review
        corpus = SimpleNamespace(held=["masala:p.h"], camp_held=[],
                                 of=lambda t: [{"id": "qawl:p.a.x", "masala_id": "masala:p.a"},
                                               {"id": "qawl:p.h.x", "masala_id": "masala:p.h"}])
        rows = [{"why": review.DISPUTE, "qawl": q} for q in ("qawl:p.a.x", "qawl:p.h.x", "qawl:p.gone.x")]
        with mock.patch("fiqhlab_factory.pack.pack_corpus", lambda pack: corpus), \
             mock.patch.object(review, "_rows", lambda path: rows):
            self.assertEqual(1, av._queue_pending("p"))


class SayExprListTest(unittest.TestCase):
    """قيدُ `in` بقائمة قيمٍ يُعرض «أحدُ: …» ولا ينهار (D-141)."""

    def test_in_with_a_list_renders(self):
        ar = {"var": {"v:x": "نوع الوارث"}, "val": {("v:x", "a"): "بنو الإخوة", ("v:x", "b"): "ولد الأم"}}
        self.assertEqual("نوع الوارث أحدُ: بنو الإخوة، ولد الأم",
                         av.say_expr({"var": "v:x", "op": "in", "value": ["a", "b"]}, ar))
