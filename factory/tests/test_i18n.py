"""M3.9 (الحتميّ): لا ترجمة بلا أصل · قفل المعجم · رمز الحكم يطابق النص المترجم."""
import unittest

from fiqhlab_factory import i18n
from fiqhlab_factory.claims import Corpus


def corpus(*entities) -> Corpus:
    c = Corpus()
    for type_, e in entities:
        c.entities[e["id"]], c.types[e["id"]] = e, type_
    return c


def text(lang, body, key="text:m.title", owner="qawl:p.m.maliki", src="ar", kind="title"):
    return ("Text", {"id": f"{key}.{lang}", "key": key, "owner_ref": owner, "kind": kind, "lang": lang,
                     "level": "student", "body": body, "provenance": "machine", "source_lang": src})


def qawl(hukm="MAKRUH"):
    return ("Qawl", {"id": "qawl:p.m.maliki", "masala_id": "masala:p.m", "madhhab": "maliki",
                     "rank_in_madhhab": "unknown", "ruling": {"hukm": hukm, "conditions": {"const": True}},
                     "trust": "R1", "claims": []})


class I18nTest(unittest.TestCase):
    def test_translation_without_original_is_caught(self):
        c = corpus(qawl(), text("en", "Disliked in the Maliki school"))
        self.assertTrue(any("ترجمة بلا أصل" in e for e in i18n.check_originals(c)))
        c = corpus(qawl(), text("ar", "مكروه عند المالكية"), text("en", "Disliked"))
        self.assertEqual([], i18n.check_originals(c))

    def test_hukm_code_must_match_translated_wording(self):
        c = corpus(qawl("MAKRUH"), text("ar", "مكروه عند المالكية"), text("en", "Forbidden in the school"))
        errs = i18n.check_hukm_words(c)
        self.assertEqual(1, len(errs))
        self.assertIn("forbidden", errs[0])
        c = corpus(qawl("MAKRUH"), text("ar", "مكروه عند المالكية"), text("en", "Disliked in the school"))
        self.assertEqual([], i18n.check_hukm_words(c))

    def test_arabic_side_is_guarded_too(self):
        c = corpus(qawl("MANDUB"), text("ar", "واجب عند المالكية"), text("en", "Recommended"))
        self.assertTrue(any("WAJIB" in e for e in i18n.check_hukm_words(c)))

    def test_compatible_pairs_are_not_flagged(self):
        c = corpus(qawl("JAIZ"), text("ar", "مباح ويجوز"), text("en", "Permissible and allowed"))
        self.assertEqual([], i18n.check_hukm_words(c))

    def test_glossary_lock(self):
        term = ("Term", {"id": "term:awl", "ar": "العول", "translit": ["awl", "ʿawl"],
                         "gloss": {"en": "proportional reduction"}})
        bad = corpus(term, qawl(), text("ar", "مسألة العول"), text("en", "The increase problem"))
        self.assertTrue(any("العول" in e for e in i18n.check_glossary(bad)))
        good = corpus(term, qawl(), text("ar", "مسألة العول"),
                      text("en", "The proportional reduction problem"))
        self.assertEqual([], i18n.check_glossary(good))

    def test_unlocked_term_does_not_bind_yet(self):
        """`locked: false` = معجمٌ أُدخل قبل مراجعة الترجمات، فلا يُلزم — والمقفل يبقى مُلزِماً."""
        unlocked = ("Term", {"id": "term:awl", "ar": "العول", "translit": ["awl"],
                             "gloss": {"en": "awl"}, "locked": False})
        c = corpus(unlocked, qawl(), text("ar", "مسألة العول"), text("en", "The increase problem"))
        self.assertEqual([], i18n.check_glossary(c))
        locked = ("Term", {"id": "term:awl", "ar": "العول", "translit": ["awl"],
                           "gloss": {"en": "awl"}, "locked": True})
        c = corpus(locked, qawl(), text("ar", "مسألة العول"), text("en", "The increase problem"))
        self.assertTrue(any("العول" in e for e in i18n.check_glossary(c)))

    def test_word_boundaries_and_contrast(self):
        c = corpus(qawl("SAHIH"), text("ar", "صحيح"), text("en", "The sale is void here"))
        self.assertTrue(any("void" in e for e in i18n.check_hukm_words(c)))   # لفظ باطل بلا لفظ الرمز
        c = corpus(qawl("SAHIH"), text("ar", "صحيح"), text("en", "Validated by the author"))
        self.assertEqual([], i18n.check_hukm_words(c))   # valid داخل Validated ليست كلمةً مستقلة
        # نص يقابل حكمه بغيره صراحةً لا يُنذَر (‏«ليس بباطل بل صحيح»)
        c = corpus(qawl("SAHIH"), text("ar", "ليس بباطل بل صحيح"), text("en", "Not void but valid"))
        self.assertEqual([], i18n.check_hukm_words(c))

    def test_real_corpus_is_clean(self):
        self.assertEqual(0, i18n.main())
