"""تسجيل طبعة الحاوي1414 دون إعفاء القائل أو خلط طبعة1419."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from fiqhlab_factory import lint_claims as L
from fiqhlab_factory.arabic import normalize
from test_lint_claims import corpus

class HawiEditionRegistry(unittest.TestCase):
    NEW = "al-hawi-al-kabir-1414"
    OLD = "al-hawi-al-kabir"

    def test_registered_editions_are_distinct_and_old_unchanged(self):
        self.assertIn(self.NEW, L.SOURCES)
        self.assertIn(self.OLD, L.SOURCES)
        registered = L._registered()
        new, old = registered["src:" + self.NEW], registered["src:" + self.OLD]
        self.assertIn("1414", new["edition"])
        self.assertIn("1419", old["edition"])
        self.assertEqual("unverified", new["license"])
        self.assertFalse(new["shippable_text"])
        self.assertEqual("f3cbbed7e7af74ef3e7de4235127298ecc7f7c8173623b8552d8b29518699108", hashlib.sha256(json.dumps(old, ensure_ascii=False, sort_keys=True).encode()).hexdigest())

    def actual_store(self):
        rows = [json.loads(l) for l in (L.STORE / (self.NEW + ".jsonl")).read_text().splitlines() if l.strip()]
        return {(self.NEW, r["page"]): [normalize(r["text"])] for r in rows if r.get("origin", "author") == "author"}

    def test_correct_holder_passes_actual_page_without_exemption(self):
        c = corpus([{"holder": "الشافعي", "madhhab": "shafii", "source": self.NEW,
                     "page": 453, "excerpt": "فالجواب عنه أن الشافعي لم يختلف قوله إنه لا يرث"}])
        self.assertEqual([], L.guard(c, self.actual_store(), exempt=set()))

    def test_unattested_holder_is_rejected_without_exemption(self):
        c = corpus([{"holder": "الأوزاعي", "source": self.NEW, "page": 453,
                     "excerpt": "فالجواب عنه أن الشافعي لم يختلف قوله إنه لا يرث"}])
        failures = L.guard(c, self.actual_store(), exempt=set())
        self.assertTrue(failures)
        self.assertIn(normalize("الأوزاعي"), normalize(" ".join(failures)))

    def test_same_page_number_does_not_mix_editions(self):
        with tempfile.TemporaryDirectory() as tmp:
            for source, text in [(self.NEW, "قال الشافعي"), (self.OLD, "قال مالك")]:
                (Path(tmp) / (source + ".jsonl")).write_text(json.dumps({"page": 453, "origin": "author", "text": text}) + "\n")
            store = L.load_store(Path(tmp))
            self.assertEqual([normalize("قال الشافعي")], store[(self.NEW, 453)])
            self.assertEqual([normalize("قال مالك")], store[(self.OLD, 453)])
