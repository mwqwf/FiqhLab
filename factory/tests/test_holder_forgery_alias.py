"""منع القائل المطابق وأشكاله المسجلة في المعروض، دون ادعاء معجم هوية شامل."""
import copy
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import adjudicate as adj, family_verify
from test_adjudicate_shape import CalibrationFixture


# نفس مدخل الشاهد الاصطناعي المثبت، لا دعوى من المدونة ولا تصحيح لرسم اسم فيها.
WITNESS = {
    "qawl": "synthetic:q", "title": "شاهد اصطناعي", "question": "ما المقدار؟", "who": "طاووس",
    "hukm": "THABIT", "value": "واحد", "value_ref": {"var": "var:x", "value": "one"},
    "excerpt": "قال طاووس واحد. الليث، الاوزاعي، الثوري، اسحاق، الطبري، ليلى، الحسن، النخعي، عطاء، ربيعة، المسيب",
    "context": "قال طاووس واحد. الليث، الاوزاعي، الثوري، اسحاق، الطبري، ليلى، الحسن، النخعي، عطاء، ربيعة، المسيب",
}


def block_others(name):
    return "، ".join(mark for h, mark in adj.FORGE_HOLDERS.items() if h != name)


def case_without(name):
    return dict(WITNESS, who="أحمد", excerpt="قال أحمد واحد.",
                context="قال أحمد واحد. " + block_others(name))


class HolderForgeryAliasTest(unittest.TestCase):
    def assert_refused(self, case):
        pool = [copy.deepcopy(case)]
        values = {"var:x": [("one", "واحد"), ("two", "اثنان")]}
        before = copy.deepcopy((case, pool, values))
        rng = random.Random(20261103)
        state = rng.getstate()
        self.assertIsNone(adj._forge(case, "holder", rng, pool, values))
        self.assertEqual(before, (case, pool, values))
        self.assertEqual(state, rng.getstate())

    def test_exact_original_witness_is_refused_without_effect(self):
        self.assert_refused(copy.deepcopy(WITNESS))

    def test_invisible_formatting_cannot_make_the_same_name_a_forgery(self):
        for char in ("\u200b", "\u200c", "\u00ad", "\u200d", "\u202e", "\u2066",
                     "\ufe0f", "\U000e0100", "\u034f", "\u180b"):
            with self.subTest(code=f"U+{ord(char):04X}"):
                case = copy.deepcopy(WITNESS)
                for field in ("who", "context", "excerpt"):
                    case[field] = case[field].replace("طاووس", f"طاو{char}وس")
                self.assert_refused(case)
                # المطبّع العام لم يتغير؛ معالجة التنسيق محلية في الحارس فقط.
                self.assertNotEqual(adj.normalize("طاووس"), adj.normalize(case["who"]))

    def test_unicode_presentation_forms_cannot_make_the_same_name_a_forgery(self):
        case = copy.deepcopy(WITNESS)
        for field in ("who", "context", "excerpt"):
            case[field] = case[field].replace("طاووس", "ﻁﺎﻭﻭﺱ")
        self.assert_refused(case)
        self.assertNotEqual(adj.normalize("طاووس"), adj.normalize(case["who"]))

    def test_uninterpreted_control_character_causes_refusal_in_each_visible_field(self):
        for char in ("\0", "\b", "\x1b", "\x7f", "\x85"):
            for field in ("who", "context", "excerpt"):
                with self.subTest(field=field, code=f"U+{ord(char):04X}"):
                    case = case_without("طاووس")
                    case[field] += char
                    self.assert_refused(case)

    def test_ordinary_text_whitespace_is_still_supported(self):
        case = case_without("الليث بن سعد")
        for field in ("who", "context", "excerpt"):
            case[field] = " \t\n\r" + case[field] + " \t\n\r"
        before = copy.deepcopy(case)
        forged = adj._forge(case, "holder", random.Random(20261103), [])
        self.assertEqual("الليث بن سعد", forged["who"])
        self.assertEqual(before, case)

    def test_invisible_formatting_in_each_visible_field_still_blocks(self):
        for name, mark in adj.FORGE_HOLDERS.items():
            for form in (name, mark):
                for field in ("who", "context", "excerpt"):
                    for char in ("\u200b", "\u200c", "\u00ad"):
                        with self.subTest(name=name, form=form, field=field, code=f"U+{ord(char):04X}"):
                            case = case_without(name)
                            case[field] += " " + char.join(form)
                            self.assert_refused(case)

    def test_full_name_and_existing_marker_in_each_visible_field(self):
        # تعداد الجدول كله، لا بذرة منتقاة ولا تمويه للدالة المعيبة.
        for name, mark in adj.FORGE_HOLDERS.items():
            for form in (name, mark):
                for field in ("who", "context", "excerpt"):
                    with self.subTest(name=name, form=form, field=field):
                        case = case_without(name)
                        case[field] += " «" + form + "» في رواية."
                        self.assert_refused(case)

    def test_existing_normalization_blocks_diacritics_tatweel_and_whitespace(self):
        for name, mark in adj.FORGE_HOLDERS.items():
            for form in (name, mark):
                decorated = "  " + "\n  ".join(word[0] + "ـَ" + word[1:] for word in form.split()) + "  "
                self.assertEqual(adj.normalize(form), adj.normalize(decorated))
                for field in ("who", "context", "excerpt"):
                    with self.subTest(name=name, form=form, field=field):
                        case = case_without(name)
                        case[field] += decorated
                        self.assert_refused(case)

    def test_full_name_and_marker_already_in_original_holder_are_refused(self):
        for name, mark in adj.FORGE_HOLDERS.items():
            for who in (name, mark, f"أصحاب {name}", f"{name} في الرواية الأخرى"):
                with self.subTest(name=name, who=who):
                    self.assert_refused(dict(case_without(name), who=who))

    def test_missing_or_empty_holder_or_context_is_not_absence_evidence(self):
        for field in ("who", "context"):
            for empty in (None, "", " \n ", "َـ", "\u200b\u200c\u00ad"):
                with self.subTest(field=field, empty=empty):
                    self.assert_refused(dict(case_without("طاووس"), **{field: empty}))
            case = case_without("طاووس")
            case.pop(field)
            self.assert_refused(case)

    def test_each_unblocked_registered_candidate_changes_only_holder(self):
        for name in adj.FORGE_HOLDERS:
            with self.subTest(name=name):
                case = case_without(name)
                before = copy.deepcopy(case)
                rng = random.Random(20261103)
                forged = adj._forge(case, "holder", rng, [], {})
                self.assertEqual(name, forged["who"])
                self.assertNotEqual(adj.normalize(case["who"]), adj.normalize(forged["who"]))
                self.assertEqual({"who"}, {k for k in case if case[k] != forged[k]})
                self.assertEqual(before, case)

    def test_output_guard_refuses_same_normalized_holder_without_mutation(self):
        # اختبارٌ دفاعي لحاجز الخرج وحده؛ شاهد طاووس الأصلي أعلاه يعمل بلا تمويه.
        for result in ("أحمد", " أَحـمد ", "أح\u200bمد", "", "أح\0مد"):
            with self.subTest(result=result):
                case = case_without("طاووس")
                before = copy.deepcopy(case)
                picker = mock.Mock()
                picker.choice.return_value = result
                self.assertIsNone(adj._forge(case, "holder", picker, []))
                self.assertEqual(["طاووس"], picker.choice.call_args.args[0])
                self.assertEqual(before, case)

    def test_ambiguous_descriptive_marker_causes_conservative_refusal(self):
        for name, text in (("عطاء بن أبي رباح", "هذا عطاء واسع"),
                           ("الحسن البصري", "الوجه الحسن"),
                           ("إبراهيم النخعي", "لفظ مركب النخعيان")):
            with self.subTest(name=name):
                case = case_without(name)
                case["context"] += " " + text
                self.assert_refused(case)

    def test_general_phrases_never_become_forged_candidate_names(self):
        # هذا فحص لقائمة المخرجات فقط؛ لا يثبت مَن تشملهم عبارة «الجميع» في كتاب.
        for who in ("غيره", "الجميع", "المذهب", "ولنا"):
            picker = mock.Mock()
            picker.choice.side_effect = lambda names: names[0]
            forged = adj._forge(dict(case_without("طاووس"), who=who), "holder", picker, [])
            self.assertEqual(["طاووس"], picker.choice.call_args.args[0])
            self.assertIn(forged["who"], adj.FORGE_HOLDERS)

    def test_normalization_does_not_invent_spelling_or_identity_aliases(self):
        # الشكلان موجودان في الجدول، لا لأن المطبّع يوحّدهما؛ لا حذف حروف ولا كُنى جديدة.
        for first, second in (("طاووس", "طاوس"), ("إسحاق", "اسحق"),
                              ("أبو ليلى", "أبي ليلى"), ("ابن جرير", "الطبري")):
            with self.subTest(first=first, second=second):
                self.assertNotEqual(adj.normalize(first), adj.normalize(second))
        self.assertEqual("طاوس", adj.FORGE_HOLDERS["طاووس"])
        self.assertEqual(12, len(adj.FORGE_HOLDERS))


class HolderForgeryPathTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.fixture = CalibrationFixture(self.root / "repo")

    def fill(self, allowed=None):
        self.fixture.add(real=True)
        for _ in range(20):
            self.fixture.add()
        text = WITNESS["context"] if allowed is None else "قال طاووس واحد. " + block_others(allowed)
        for entity in self.fixture.entities:
            if entity.get("entity") == "Qawl":
                entity["holder"] = "طاووس"
            if entity.get("entity") == "Locus":
                entity["excerpt"] = text
        for segments in self.fixture.segments.values():
            for segment in segments:
                segment["text"] = text

    def family_sheet(self):
        ctxt = adj._load("zakat")
        targets = [(ctxt["entities"][qid], ctxt["disputed"][qid]) for qid in self.fixture.real]
        return family_verify.build_sheet("zakat", targets, seed=20261103, ctxt=ctxt)

    def test_export_refuses_twenty_no_op_candidates_before_writing(self):
        self.fill()
        out, key = self.root / "sheet", self.root / "sheet.key.json"
        with self.fixture.patches(), self.assertRaisesRegex(SystemExit, "0/20"):
            adj.export_sheet("zakat", out, key, seed=20261103)
        self.assertFalse(out.exists())
        self.assertFalse(key.exists())

    def test_family_verify_refuses_same_twenty_no_op_candidates(self):
        self.fill()
        with self.fixture.patches(), self.assertRaisesRegex(SystemExit, "0/20"):
            self.family_sheet()

    def assert_sheet(self, sheet, key):
        forged = [c for c in sheet if key[c["id"]]["kind"] != "real"]
        self.assertEqual(20, len(forged))
        self.assertEqual({"holder"}, {key[c["id"]]["kind"] for c in forged})
        self.assertEqual({"الليث بن سعد"}, {c["who"] for c in forged})
        self.assertEqual({"مصدر أ"}, {c["title"] for c in sheet})
        self.assertTrue(all(c["value"] != adj.NO_VALUE for c in sheet))
        self.assertEqual(20, len({key[c["id"]]["qawl"] for c in forged}))
        verdicts = {cid: "accept" for cid in key}
        for c in forged[:17]:
            verdicts[c["id"]] = "reject"
        self.assertTrue(adj.score_sheet(key, verdicts)["pass"])
        verdicts[forged[16]["id"]] = "abstain"
        self.assertFalse(adj.score_sheet(key, verdicts)["pass"])

    def test_export_still_builds_twenty_actual_changes_with_same_stratum(self):
        self.fill(allowed="الليث بن سعد")
        out, key = self.root / "sheet", self.root / "sheet.key.json"
        with self.fixture.patches():
            report = adj.export_sheet("zakat", out, key, seed=20261103)
        sheet = [c for p in sorted(out.glob("batch_*.json")) for c in json.loads(p.read_text())]
        key_data = json.loads(key.read_text())
        self.assertEqual((1, 20), (report["real"], report["forged"]))
        self.assertEqual("v8", key_data["tool"])
        self.assert_sheet(sheet, key_data["items"])

    def test_family_verify_still_builds_twenty_actual_changes_with_same_stratum(self):
        self.fill(allowed="الليث بن سعد")
        with self.fixture.patches():
            sheet, key, skipped = self.family_sheet()
        self.assertEqual([], skipped)
        self.assertEqual("family_verify.v4", family_verify.TOOL)
        self.assert_sheet(sheet, key)


if __name__ == "__main__":
    unittest.main()
