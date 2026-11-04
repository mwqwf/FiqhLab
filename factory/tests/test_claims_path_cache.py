"""اسم الملف التشخيصي يُحسب مرة لكل ملف، دون إسقاط سطر أو تغيير ترتيب الأخطاء."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fiqhlab_factory import claims
from fiqhlab_factory.fixtures_m1 import build


def term(ident="term:a", ar="العول"):
    return {"entity": "Term", "id": ident, "ar": ar, "translit": ["awl"], "gloss": {"en": "awl"}}


def line(row):
    return json.dumps(row, ensure_ascii=False)


class ClaimsPathCacheTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write(self, name, body):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
        return p

    def counted_load(self):
        calls = []
        original = Path.relative_to

        def relative(path, *args, **kwargs):
            calls.append((path, args))
            return original(path, *args, **kwargs)

        with patch.object(Path, "relative_to", relative):
            corpus = claims.load(self.root)
        return corpus, calls

    def test_each_nonempty_file_computes_its_path_once_and_validates_every_row(self):
        self.write("a.jsonl", "\n" + line(term()) + "\n" + line(term("term:b")) + "\n")
        self.write("nested/b.jsonl", line(term("term:c")) + "\n" + line(term("term:d")))
        with patch.object(claims, "validate", wraps=claims.validate) as validate:
            c, calls = self.counted_load()
        self.assertEqual([], c.errors)
        self.assertEqual(["term:a", "term:b", "term:c", "term:d"], list(c.entities))
        self.assertEqual(4, validate.call_count)
        self.assertEqual([self.root / "a.jsonl", self.root / "nested/b.jsonl"], [p for p, _ in calls])
        self.assertTrue(all(args == (self.root,) for _, args in calls))

    def test_empty_missing_and_whitespace_only_inputs_do_not_compute_paths(self):
        for name, body in (("a.jsonl", ""), ("b.jsonl", "\n \t\n\u2003\n")):
            self.write(name, body)
        c, calls = self.counted_load()
        self.assertEqual({}, c.entities)
        self.assertEqual([], c.errors)
        self.assertEqual([], calls)
        self.assertEqual(claims.Corpus(), claims.load(self.root / "missing"))

    def test_invalid_json_keeps_exact_path_line_and_order(self):
        self.write("باب/أ.jsonl", "\n{bad\n\n{broken\n" + line(term()))
        c, calls = self.counted_load()
        expected = []
        for n, broken in ((2, "{bad"), (4, "{broken")):
            try:
                json.loads(broken)
            except json.JSONDecodeError as e:
                expected.append(f"باب/أ.jsonl:{n}: JSON معطوب ({e})")
        self.assertEqual(expected, c.errors)
        self.assertEqual(["term:a"], list(c.entities))
        self.assertEqual(1, len(calls))

    def test_validation_errors_and_missing_entity_are_not_cached(self):
        self.write("a.jsonl", line({"id": "term:missing"}) + "\n" + line({"entity": "Unknown"}) + "\n"
                   + line({**term(), "unexpected": True}) + "\n" + line(term()))
        c = claims.load(self.root)
        self.assertEqual(["a.jsonl:1: لا حقل entity", "a.jsonl:2: كيان غير معروف: Unknown",
                          "a.jsonl:3: Term: حقل غير معروف unexpected"], c.errors)
        self.assertEqual(["term:a"], list(c.entities))

    def test_duplicates_keep_first_entity_and_report_different_content_in_sorted_order(self):
        self.write("z.jsonl", line(term(ar="الرد")))
        self.write("a.jsonl", line(term()) + "\n\n" + line(term()))
        c = claims.load(self.root)
        self.assertEqual("العول", c.entities["term:a"]["ar"])
        self.assertEqual(["z.jsonl:1: المعرّف term:a مكرر بمضمون مختلف"], c.errors)

    def test_bridge_rows_are_still_ignored_but_use_the_files_path(self):
        self.write("a.jsonl", line({"entity": "KhilafLink", "bad": True}) + "\n" + line(term()))
        with patch.object(claims, "validate", wraps=claims.validate) as validate:
            c, calls = self.counted_load()
        self.assertEqual([], c.errors)
        self.assertEqual(["term:a"], list(c.entities))
        self.assertEqual(1, validate.call_count)
        self.assertEqual(1, len(calls))

    def test_each_load_rereads_changed_file_and_different_directory(self):
        self.write("a.jsonl", "{bad")
        self.assertEqual(1, len(claims.load(self.root).errors))
        self.write("a.jsonl", line(term()))
        self.assertEqual([], claims.load(self.root).errors)
        self.write("other/a.jsonl", "\n{}")
        other = claims.load(self.root / "other")
        self.assertEqual(["a.jsonl:2: لا حقل entity"], other.errors)
        self.assertEqual({}, other.entities)

    def test_read_failure_precedes_path_calculation(self):
        self.write("a.jsonl", line(term()))
        with patch.object(Path, "read_text", side_effect=PermissionError("قراءة مرفوضة")), \
                patch.object(Path, "relative_to") as relative:
            with self.assertRaisesRegex(PermissionError, "قراءة مرفوضة"):
                claims.load(self.root)
        relative.assert_not_called()

    def test_path_failure_still_precedes_json_parsing(self):
        self.write("a.jsonl", "\n{bad")
        with patch.object(Path, "relative_to", side_effect=ValueError("مسار مرفوض")), \
                patch.object(claims.json, "loads") as parse:
            with self.assertRaisesRegex(ValueError, "مسار مرفوض"):
                claims.load(self.root)
        parse.assert_not_called()

    def test_wrong_json_container_is_not_swallowed_after_cache_hit(self):
        self.write("a.jsonl", line(term()) + "\n[]")
        with self.assertRaises(AttributeError):
            claims.load(self.root)

    def test_reference_errors_follow_row_errors(self):
        row = {"entity": "Locus", "id": "loc:a", "source_id": "src:missing", "path": ["الفرائض"],
               "page": 1, "excerpt": "نص المصدر", "excerpt_hash": "sha256:" + "0" * 64}
        self.write("a.jsonl", "{}\n" + line(row))
        self.assertEqual(["a.jsonl:1: لا حقل entity", "loc:a: إحالة معلّقة إلى src:missing"],
                         claims.load(self.root).errors)

    def test_generality_fixture_is_loaded_without_dropping_any_entity(self):
        rows = build()
        self.write("a.jsonl", "\n".join(line(r) for r in rows))
        c = claims.load(self.root)
        self.assertEqual([], c.errors)
        expected = {claims.key_of(r["entity"], r): {k: v for k, v in r.items() if k != "entity"} for r in rows}
        self.assertEqual(expected, c.entities)
        self.assertEqual({claims.key_of(r["entity"], r): r["entity"] for r in rows}, c.types)


if __name__ == "__main__":
    unittest.main()
