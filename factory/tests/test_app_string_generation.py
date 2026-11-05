"""يحرس إعادة توليد موارد التطبيق دون فقد مفاتيح أضيفت يدوياً."""
import importlib.util
from pathlib import Path
import re
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


class AppStringGenerationTest(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("app_string_generator", ROOT / "scripts/gen_strings.py")
        self.generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.generator)

    def test_generated_resources_match_both_languages(self):
        with tempfile.TemporaryDirectory() as directory:
            self.generator.ROOT = Path(directory)
            for folder, column in (("values", 0), ("values-en", 1)):
                self.generator.write(folder, column)
                relative = f"app/src/main/res/{folder}/strings.xml"
                self.assertEqual((ROOT / relative).read_bytes(), (Path(directory) / relative).read_bytes(), folder)

    def test_keys_are_unique_across_strings_and_plurals(self):
        keys = [row[0] for row in self.generator.S + self.generator.P]
        self.assertEqual(len(keys), len(set(keys)))

    def test_static_application_references_have_generator_entries(self):
        keys = {row[0] for row in self.generator.S}
        references = set()
        for path in (ROOT / "app/src/main").rglob("*.kt"):
            references.update(re.findall(r"(?<![\w.])R\.string\.(\w+)", path.read_text(encoding="utf-8")))
        self.assertGreater(len(references), 100)
        self.assertEqual(set(), references - keys)


if __name__ == "__main__":
    unittest.main()
