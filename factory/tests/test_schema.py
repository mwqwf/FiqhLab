import json
import unittest

from fiqhlab_factory.schema import SCHEMA_PATH, entity_names, validate

HASH = "sha256:" + "0" * 64
EXPR = {"all": [
    {"var": "var:has_husband", "op": "eq", "value": True},
    {"not": {"any": [{"var": "var:sons", "op": "gt", "value": 0}, {"const": False}]}},
]}

VALID = {
    "Source": {"id": "src:bidayat-al-mujtahid", "title": "بداية المجتهد", "author": "ابن رشد الحفيد",
               "death_ah": 595, "role": ["comparative"], "edition": "طبعة مسمّاة",
               "text_origin": "author", "license": "public-domain", "shippable_text": False},
    "Locus": {"id": "loc:bidaya.1", "source_id": "src:bidayat-al-mujtahid", "path": ["الفرائض", "الجد"],
              "vol": 4, "page": 120, "excerpt": "واختلفوا في الجد", "excerpt_hash": HASH},
    "Masala": {"id": "masala:akdariyya", "bab_id": "bab:mawarith", "title_key": "text:akdariyya.title",
               "status": "draft", "variables": ["var:has_husband"]},
    "Qawl": {"id": "qawl:akdariyya.zayd", "masala_id": "masala:akdariyya", "madhhab": "shafii",
             "rank_in_madhhab": "unknown", "ruling": {"hukm": "JAIZ", "conditions": EXPR},
             "trust": "R1", "claims": ["claim:c1"], "min_lens": "student"},
    "Claim": {"id": "claim:c1", "kind": "attribution", "subject_ref": "qawl:akdariyya.zayd",
              "statement": "نسب ابن رشد إلى زيد…", "locus_ids": ["loc:bidaya.1"], "trust": "R1",
              "status": "active", "verifier": {"models": ["a", "b"], "agree": True}},
    "DecisionTable": {"masala_id": "masala:sahw.ziyada", "source_scope": "src:zad",
                      "rows": [{"when": EXPR, "then": "WAJIB", "qawl_id": "qawl:sahw.1"}], "default": "UNKNOWN"},
    "Term": {"id": "term:salah", "ar": "الصلاة", "translit": ["salah", "salat", "ṣalāh"],
             "gloss": {"en": "prayer"}, "def": {"en": {"simple": "The ritual prayer."}}},
    "Template": {"id": "tpl:ruling.en", "lang": "en", "pattern": "{madhhab} holds that {act} is {hukm}"},
    "Text": {"id": "text:akdariyya.title.ar", "key": "text:akdariyya.title", "owner_ref": "masala:akdariyya", "kind": "title", "lang": "ar",
             "level": "simple", "body": "المسألة الأكدرية", "provenance": "human", "source_lang": "ar"},
    "ExerciseTemplate": {"id": "ex:what-if", "kind": "what_if", "level": "advanced",
                         "generator": "generic.what_if", "grader": "generic.table"},
}


class SchemaTest(unittest.TestCase):
    def test_schema_is_json(self):
        json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    def test_valid_samples(self):
        for entity, value in VALID.items():
            with self.subTest(entity=entity):
                self.assertEqual([], validate(entity, value))

    def test_rejects_unknown_field(self):
        bad = dict(VALID["Masala"], heirs=["son"])
        self.assertTrue(validate("Masala", bad))

    def test_rejects_wrong_id_prefix(self):
        self.assertTrue(validate("Masala", dict(VALID["Masala"], id="qawl:x")))
        self.assertTrue(validate("Masala", dict(VALID["Masala"], id="masala:Bad Id")))

    def test_rejects_free_text_hukm(self):
        bad = dict(VALID["Qawl"], ruling={"hukm": "واجب", "conditions": {"const": True}})
        self.assertTrue(validate("Qawl", bad))

    def test_rejects_malformed_expr(self):
        bad = dict(VALID["Qawl"], ruling={"hukm": "WAJIB", "conditions": {"var": "var:x", "op": "like", "value": 1}})
        self.assertTrue(validate("Qawl", bad))

    def test_rejects_missing_required_and_bool_as_int(self):
        self.assertTrue(validate("Claim", {k: v for k, v in VALID["Claim"].items() if k != "locus_ids"}))
        self.assertTrue(validate("Source", dict(VALID["Source"], death_ah=True)))

    def test_no_bab_specific_vocabulary(self):
        """المخطط الأساسي لا يعرف باباً بعينه (INV-05)."""
        text = SCHEMA_PATH.read_text(encoding="utf-8").lower()
        for word in ("heir", "warith", "mawarith", "salah", "sahw", "riba", "zakat"):
            self.assertNotIn(word, text)

    def test_architecture_entities_present(self):
        need = {"Source", "Locus", "Bab", "Masala", "Variable", "Qawl", "Claim", "Dalil", "Istidlal", "Sabab",
                "Qaida", "Edge", "DecisionTable", "Skill", "ErrorType", "ExerciseTemplate", "Term", "Template", "Text"}
        self.assertLessEqual(need, set(entity_names()))


if __name__ == "__main__":
    unittest.main()
