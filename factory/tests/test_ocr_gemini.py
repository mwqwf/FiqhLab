"""القراءة البصريّة (D-187): ورقةٌ متعثّرة تُغلق الشوطَ برمزٍ مميَّز ولا تلتهمه، والإخفاقُ يُسمّى في السجلّ."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from fiqhlab_factory import ocr_gemini as og


class StalledLeafTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.keys = root / "keys.txt"
        self.keys.write_text("k1 k2\n")
        self.out = root / "x_ocr.jsonl"
        self.out.write_text(json.dumps({"leaf": 1, "page_label": "", "body": "a", "margin": ""}) + "\n")

    def tearDown(self):
        self.tmp.cleanup()

    def run_main(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = og.main(["arch", "1", "3", str(self.out), str(self.keys)])
        return rc, buf.getvalue()

    def test_undownloadable_leaf_closes_the_run_with_a_named_reason(self):
        with mock.patch.object(og, "page_image", side_effect=RuntimeError("تعذّر تنزيل الورقة 2")):
            rc, out = self.run_main()
        self.assertEqual(og.EXIT_STALLED, rc)
        self.assertIn("تعذّر تنزيل الورقة 2", out)
        self.assertEqual(1, len(self.out.read_text().splitlines()))          # الورقةُ 1 المنجزة لم تُمسّ

    def test_leaf_over_budget_closes_the_run_instead_of_eating_it(self):
        calls = []
        def slow(img, key, model):
            calls.append(model)
            raise TimeoutError("timed out")
        with mock.patch.object(og, "page_image", return_value=b"img"), mock.patch.object(og, "ocr", slow), \
                mock.patch.object(og, "LEAF_BUDGET", 0):
            rc, out = self.run_main()
        self.assertEqual(og.EXIT_STALLED, rc)
        self.assertIn("تجاوزت ميزانيتها", out)
        self.assertLessEqual(len(calls), 1)                                    # لا دورانَ على كلّ المفاتيح والنماذج

    def test_failure_is_named_with_type_and_seconds_then_next_key_succeeds(self):
        answers = iter([TimeoutError("timed out"), {"page_label": "٢", "body": "ب", "margin": ""}])
        def ocr(img, key, model):
            a = next(answers)
            if isinstance(a, Exception):
                raise a
            return a
        with mock.patch.object(og, "page_image", return_value=b"img"), mock.patch.object(og, "ocr", ocr):
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = og.main(["arch", "1", "2", str(self.out), str(self.keys)])
        out = buf.getvalue()
        self.assertEqual(0, rc)
        self.assertIn("TimeoutError", out)
        self.assertIn("مفتاح 1", out)
        self.assertIn("✓ 2 (", out)
        rows = [json.loads(x) for x in self.out.read_text().splitlines()]
        self.assertEqual([1, 2], [r["leaf"] for r in rows])


if __name__ == "__main__":
    unittest.main()
