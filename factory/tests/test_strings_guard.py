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

    def test_real_resources_pass(self):
        self.assertEqual([], strings_guard.check())


if __name__ == "__main__":
    unittest.main()