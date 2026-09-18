"""M1.5 — اختبار العموم: ست مسائل من ثلاث طبائع تُصرَّف وتُستعلم وتُعرض بلغتين من القوالب نفسها."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import fixtures_m1
from fiqhlab_factory.arabic import normalize
from fiqhlab_factory.claims import Corpus, check_id_lock, load, write_lock
from fiqhlab_factory.compile import compile_corpus, search
from fiqhlab_factory.render import render_qawl

FIX = fixtures_m1.OUT.parent


class GeneralityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.corpus = load(FIX)
        cls.tmp = tempfile.TemporaryDirectory()
        cls.pack = Path(cls.tmp.name) / "graph.sqlite"
        cls.manifest = compile_corpus(cls.corpus, cls.pack)
        cls.db = sqlite3.connect(cls.pack)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.tmp.cleanup()

    def test_fixture_file_is_current(self):
        want = "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in fixtures_m1.build())
        self.assertEqual(want, fixtures_m1.OUT.read_text(encoding="utf-8"), "أعد توليد المثبّتات")

    def test_corpus_valid(self):
        self.assertEqual([], self.corpus.errors)

    def test_six_masail_three_natures(self):
        masail = self.corpus.of("Masala")
        self.assertEqual(6, len(masail))
        self.assertEqual({"bab:faraid", "bab:ibadat.prayer", "bab:buyu"}, {m["bab_id"] for m in masail})
        self.assertEqual(6, self.manifest["counts"]["Masala"])

    def test_search_vocalized_and_plain(self):
        plain = search(self.db, "الاكدرية")
        self.assertIn("masala:akdariyya", plain)
        self.assertEqual(plain, search(self.db, "الأَكْدَرِيَّة"))
        self.assertIn("masala:sahw.naqs", search(self.db, "سُجُودُ السَّهْوِ"))

    def test_search_english_and_translit(self):
        self.assertIn("masala:usury.six", search(self.db, "riba six", "en"))
        self.assertIn("term:prayer", search(self.db, "ṣalāt"))
        self.assertIn("term:prayer", search(self.db, "salat"))

    def test_same_template_two_languages(self):
        ar = render_qawl(self.db, "qawl:usury.beyond.zahiri", "ar")
        en = render_qawl(self.db, "qawl:usury.beyond.zahiri", "en")
        self.assertEqual("الظاهرية: جائز — ما حكم بيع غير الستة بجنسه متفاضلاً؟", ar)
        self.assertTrue(en.startswith("Zahiris: permissible — "))

    def test_no_fact_duplicated_per_language(self):
        """القول واحد للغتين: لا كيان حقيقة (L0) يتكرر، واللغة في Text وحده."""
        for t in ("Qawl", "DecisionTable", "Masala", "Variable"):
            for e in self.corpus.of(t):
                self.assertNotIn("lang", e)
        langs = {e["lang"] for e in self.corpus.of("Text")}
        self.assertEqual({"ar", "en"}, langs)

    def test_normalizer(self):
        self.assertEqual(normalize("إِنَّ الصَّلاةَ"), normalize("ان الصلاه"))
        self.assertEqual("salah", normalize("Ṣalāh"))

    def test_normalizer_shared_vectors(self):
        """المتجهات نفسها يقرؤها اختبار المحرك (Normalizer.kt) فيبقى المطبِّعان متطابقين."""
        cases = (FIX.parent / "normalizer_cases.tsv").read_text(encoding="utf-8").splitlines()
        for line in cases:
            src, want = line.split("\t")
            self.assertEqual(want, normalize(src), src)


class IdLockTest(unittest.TestCase):
    def test_lock_is_append_only(self):
        c = load(FIX)
        with tempfile.TemporaryDirectory() as d:
            lock = Path(d) / "ids.lock"
            self.assertTrue(check_id_lock(c, lock))  # جديد غير مسجَّل
            write_lock(c, lock)
            self.assertEqual([], check_id_lock(c, lock))
            gone = Corpus(dict(c.entities), dict(c.types))
            del gone.entities["masala:akdariyya"], gone.types["masala:akdariyya"]
            self.assertTrue(any("masala:akdariyya" in e for e in check_id_lock(gone, lock)))

    def test_dangling_reference_and_stray_var(self):
        with tempfile.TemporaryDirectory() as d:
            lines = fixtures_m1.OUT.read_text(encoding="utf-8").splitlines()
            bad = [ln.replace('"var:in_six"', '"var:nope"', 1) if '"entity": "Qawl"' in ln and "usury.six.hanafi" in ln
                   else ln for ln in lines]
            (Path(d) / "c.jsonl").write_text("\n".join(bad), encoding="utf-8")
            errs = load(Path(d)).errors
            self.assertTrue(any("var:nope" in e for e in errs))


class WitnessPackTest(unittest.TestCase):
    def test_witness_current_and_valid(self):
        from fiqhlab_factory import fixtures_witness as w
        want = "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in w.build())
        self.assertEqual(want, w.OUT.read_text(encoding="utf-8"), "أعد توليد الحزمة الشاهدة")
        c = load(w.OUT.parent)
        self.assertEqual([], c.errors)
        self.assertEqual(10, len(c.of("Masala")))


if __name__ == "__main__":
    unittest.main()
