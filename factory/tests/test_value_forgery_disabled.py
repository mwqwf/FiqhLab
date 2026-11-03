"""تعطيل تزوير القيمة بلا عقد تنافٍ، مع حفظ الورقة والقارئ التاريخي وحدود المعايرة."""
import copy
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import adjudicate as adj, family_verify
from test_adjudicate_shape import CalibrationFixture


class DisabledValueTest(unittest.TestCase):
    def case(self, value="واحد", **kw):
        return dict({"qawl": "qawl:zakat.base", "title": "مصدر", "question": "ما المقدار؟", "who": "مالك",
                     "hukm": "THABIT", "value": value, "value_ref": {"var": "var:answer", "value": "one"},
                     "excerpt": "قال مالك واحد", "context": "قال مالك واحد", "conditions": {"const": True}}, **kw)

    def assert_disabled_without_effect(self, case, pool, values):
        before = copy.deepcopy((case, pool, values))
        rng = random.Random(20261103)
        state = rng.getstate()
        self.assertIsNone(adj._forge(case, "value", rng, pool, values))
        self.assertEqual(before, (case, pool, values))
        self.assertEqual(state, rng.getstate())

    def check_alternative(self, word, *, base="واحد", pool=None):
        case = self.case(base)
        self.assert_disabled_without_effect(case, pool or [], {"var:answer": [("one", base), ("other", word)]})

    def test_identical_alias(self):
        self.check_alternative("واحد")

    def test_diacritics_and_tatweel_alias(self):
        self.check_alternative("وَاحِــد")

    def test_whitespace_alias(self):
        self.check_alternative("  نصيب\n واحد ", base="نصيب واحد")

    def test_punctuation_alias(self):
        self.check_alternative("«واحد».")

    def test_unicode_digit_alias(self):
        self.check_alternative("٤", base="4")

    def test_different_word_is_not_a_proof_of_contradiction(self):
        self.check_alternative("اثنان")

    def test_clear_numeric_difference_still_has_no_documented_contract(self):
        self.check_alternative("1", base="4")

    def test_alternative_absent_from_corpus_still_is_not_proven_false(self):
        self.check_alternative("بديل لم يسجل في المجمع", pool=[])

    def test_same_holder_same_condition_alternative_is_not_a_probe(self):
        self.check_alternative("اثنان", pool=[self.case("اثنان", qawl="qawl:zakat.alternative")])

    def test_different_condition_is_not_proof_of_disjointness(self):
        self.check_alternative("اثنان", pool=[self.case("اثنان", qawl="qawl:zakat.alternative",
                                                       conditions={"var": "x", "op": "eq", "value": True})])

    def test_two_narrations_are_not_disambiguated_by_guessing(self):
        case = self.case(who="مالك في رواية", excerpt="وعنه روايتان", context="وعنه روايتان: واحد واثنان")
        self.assert_disabled_without_effect(case, [self.case("اثنان", who="مالك في الرواية الأخرى")],
                                            {"var:answer": [("one", "واحد"), ("two", "اثنان")]})

    def test_old_and_new_opinions_are_not_disambiguated(self):
        case = self.case(who="الشافعي في القديم", excerpt="وفي الجديد اثنان")
        self.assert_disabled_without_effect(case, [self.case("اثنان", who="الشافعي في الجديد")],
                                            {"var:answer": [("one", "واحد"), ("two", "اثنان")]})

    def test_generic_holder_does_not_establish_personal_identity(self):
        case = self.case(who="تقرير المؤلف في المذهب", madhhab="maliki")
        other = self.case("اثنان", who="تقرير المؤلف في المذهب", madhhab="shafii")
        self.assert_disabled_without_effect(case, [other], {"var:answer": [("one", "واحد"), ("two", "اثنان")]})

    def test_missing_context_and_fields_still_refuse_without_side_effects(self):
        self.assert_disabled_without_effect({}, [], None)

    def test_even_explicit_negative_prose_has_no_machine_checked_contract(self):
        case = self.case(excerpt="قال مالك واحد لا اثنان", context="قال مالك واحد لا اثنان")
        self.assert_disabled_without_effect(case, [], {"var:answer": [("one", "واحد"), ("two", "اثنان")]})

    def test_type_is_explicitly_absent_from_new_draws(self):
        self.assertEqual(("holder", "hukm", "excerpt"), adj.FORGERY_KINDS)
        self.assertIn("عقد", adj.VALUE_FORGERY_DISABLED_REASON)
        self.assertEqual("v8", adj.SHEET_TOOL)
        self.assertEqual("family_verify.v4", family_verify.TOOL)


class DisabledValueIntegrationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.fixture = CalibrationFixture(self.root / "repo")

    def fill(self, n=25):
        self.fixture.add(real=True)
        for _ in range(n):
            self.fixture.add()

    def test_export_uses_holder_and_excerpt_with_all_twenty_in_same_stratum(self):
        self.fill()
        out, key = self.root / "sheet", self.root / "sheet.key.json"
        calls = []
        original = adj._forge
        def record(case, kind, *args, **kw):
            calls.append(kind)
            return original(case, kind, *args, **kw)
        with self.fixture.patches(), mock.patch.object(adj, "_forge", side_effect=record):
            report = adj.export_sheet("zakat", out, key, seed=20261103)
        k = json.loads(key.read_text())
        self.assertEqual(20, report["forged"])
        self.assertEqual({"holder", "excerpt"}, {v["kind"] for v in k["items"].values()} - {"real"})
        self.assertNotIn("value", calls)
        sheet = [v for f in out.glob("batch_*.json") for v in json.loads(f.read_text())]
        self.assertTrue(all(v["title"] == "مصدر أ" and v["value"] != adj.NO_VALUE for v in sheet))
        score = adj.score_sheet(k["items"], {cid: "accept" for cid in k["items"]})
        self.assertFalse(score["pass"])
        self.assertEqual(20, score["forged"])

    def test_family_verify_also_uses_twenty_without_value(self):
        self.fill()
        with self.fixture.patches():
            ctxt = adj._load("zakat")
            targets = [(ctxt["entities"][q], ctxt["disputed"][q]) for q in self.fixture.real]
            sheet, key, skipped = family_verify.build_sheet("zakat", targets, seed=20261103, ctxt=ctxt)
        self.assertEqual((21, 21, []), (len(sheet), len(key), skipped))
        self.assertEqual({"holder", "excerpt"}, {v["kind"] for v in key.values()} - {"real"})
        self.assertTrue(all(v["value"] != adj.NO_VALUE for v in sheet))

    def test_value_only_candidates_cannot_produce_a_sheet(self):
        self.fill()
        # جميع أسماء القائل المدسوس موجودة، وجميع الصفحات والمقتطفات متطابقة، والقول ذو قيمة؛
        # فلا قائل غائب ولا مقتطف دخيل ولا قلب حكم صالح. اختلاف قيمة enum وحده لا ينقذ المسطرة.
        text = "قال أحمد واحد. " + "، ".join(adj.FORGE_HOLDERS.values())
        for entity in self.fixture.entities:
            if entity.get("entity") == "Locus":
                entity["excerpt"] = text
        for segments in self.fixture.segments.values():
            for segment in segments:
                segment["text"] = text
        out, key = self.root / "sheet", self.root / "sheet.key.json"
        with self.fixture.patches(), self.assertRaisesRegex(SystemExit, "0/20"):
            adj.export_sheet("zakat", out, key, seed=20261103)
        self.assertFalse(out.exists())
        self.assertFalse(key.exists())

    def test_eighteen_remains_insufficient_and_does_not_write(self):
        self.fill(18)
        out, key = self.root / "sheet", self.root / "sheet.key.json"
        with self.fixture.patches(), self.assertRaisesRegex(SystemExit, "18/20"):
            adj.export_sheet("zakat", out, key, seed=20261103)
        self.assertFalse(out.exists())
        self.assertFalse(key.exists())

    def test_legacy_keys_are_read_without_reinterpretation_or_rewriting(self):
        for version in ("v5", "v6", "v7"):
            with self.subTest(version=version):
                folder = self.root / version
                folder.mkdir()
                (folder / "qa").mkdir()
                key = {"real": {"qawl": "qawl:zakat.real", "kind": "real"}}
                # v7 كان يعطّل value بالفعل؛ شاهدُه التاريخي من نوع holder المفعّل يومها.
                kind = "holder" if version == "v7" else "value"
                key.update({f"f{i}": {"qawl": f"qawl:zakat.f{i}", "kind": kind} for i in range(20)})
                key_path = folder / "key.json"
                key_path.write_text(json.dumps({"tool": version, "items": key}))
                verdict_path = folder / "verdicts_01.json"
                verdict_path.write_text(json.dumps([{"id": cid, "verdict": "accept" if cid == "real" else "reject",
                                                      "why": "شاهد تاريخي اصطناعي"} for cid in key]))
                before = (key_path.read_bytes(), verdict_path.read_bytes())
                rows = [{"why": adj.DISPUTE, "qawl": "qawl:zakat.real"}]
                with mock.patch.object(adj, "ROOT", folder), mock.patch.object(adj, "_rows", return_value=rows), \
                        mock.patch.object(adj, "_apply") as apply:
                    report = adj.ingest_sheet("zakat", folder, key_path)
                self.assertTrue(report["applied"])
                self.assertEqual(before, (key_path.read_bytes(), verdict_path.read_bytes()))
                self.assertEqual(["qawl:zakat.real"], [v[0] for v in apply.call_args[0][1]])


if __name__ == "__main__":
    unittest.main()
