"""حارس موارد الواجهة: مفتاحٌ بلغةٍ دون أختها، أو وسائط مختلفة — كلاهما يُكشف."""
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import strings_guard

HEAD = '<?xml version="1.0" encoding="utf-8"?>\n<!-- مولَّد من scripts/gen_strings.py -->\n<resources>\n'


def write(base: Path, folder: str, rows: dict[str, str]) -> None:
    d = base / folder
    d.mkdir(parents=True, exist_ok=True)
    body = "".join(f'    <string name="{k}">{v}</string>\n' for k, v in rows.items())
    (d / "strings.xml").write_text(HEAD + body + "</resources>\n", encoding="utf-8")


class StringsGuardTest(unittest.TestCase):
    def guard(self, ar, en):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            write(base, "values", ar)
            write(base, "values-en", en)
            return strings_guard.check(base)

    def test_ok(self):
        self.assertEqual([], self.guard({"a": "مرحبا %1$s"}, {"a": "hi %1$s"}))

    def test_missing_english(self):
        self.assertIn("بلا إنجليزية", " ".join(self.guard({"a": "س", "b": "ص"}, {"a": "x"})))

    def test_missing_arabic(self):
        self.assertIn("بلا عربية", " ".join(self.guard({"a": "س"}, {"a": "x", "b": "y"})))

    def test_args_mismatch(self):
        self.assertIn("وسائط مختلفة", " ".join(self.guard({"a": "س %1$s و%2$d"}, {"a": "x %1$s"})))

    # ٤ (D-286): «ما الحكم عند المتأخرون» — اسمُ القائل مخزونٌ مرفوعاً فلا يقع مجروراً
    def holders(self, **over):
        ar = {"hukm_at": "%1$s، قال به %2$s", "q_facts": "أيّ الوقائع مؤثرة على ما قاله %1$s؟",
              "q_hukm": "ما الحكم على ما قاله %1$s؟", "q_illa": "ما علّة ما قاله %1$s؟",
              "q_what_if": "لو صار %1$s: %2$s، فما الحكم على ما قاله %3$s؟",
              "scope_other": "أصحاب القول في هذا الموضع"}
        ar.update(over)
        return strings_guard.holder_case(ar)

    def test_holder_as_subject_ok(self):
        self.assertEqual([], self.holders())

    def test_holder_after_inda_rejected(self):
        errs = self.holders(q_hukm="ما الحكم عند %1$s في هذه الواقعة؟")
        self.assertTrue(any(e.startswith("q_hukm:") and "قاله" in e for e in errs), errs)

    def test_holder_as_mudaf_ilayh_rejected(self):
        self.assertTrue(any(e.startswith("q_illa:") for e in self.holders(q_illa="ما علّة قول %1$s؟")))

    def test_what_if_checks_its_third_arg(self):
        self.assertTrue(self.holders(q_what_if="لو صار %1$s: %2$s، فما الحكم عند %3$s؟"))

    def test_genitive_fallback_rejected(self):
        self.assertTrue(any(e.startswith("scope_other:") for e in self.holders(scope_other="القائلين في هذا الموضع")))

    def test_any_template_with_inda_arg_rejected(self):
        errs = self.holders(new_key="الحكم لدى %1$s")
        self.assertTrue(any(e.startswith("new_key:") for e in errs), errs)

    def test_madhhab_arg_after_inda_allowed(self):
        self.assertEqual([], self.holders(faraid_r_m_compare_la_sahm="لا سهمَ له عند %1$s"))

    def test_numbers_after_min_ila_not_flagged(self):
        self.assertEqual([], self.holders(faraid_r_awl="عالت من %1$s إلى %2$s"))

    def test_real_resources_pass(self):
        self.assertEqual([], strings_guard.check())


if __name__ == "__main__":
    unittest.main()