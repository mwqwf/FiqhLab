"""طبقة الترجمة (M3.9): لا تُكتب نسخةٌ إنجليزية إلا بقفل المعجم وترجمةٍ عكسيةٍ موافقة وحكمٍ مطابق.

النماذج مستبدَلةٌ بعملاء زائفين: لا شبكة في الاختبار.
"""
import unittest

from fiqhlab_factory import translate


class Fake:
    def __init__(self, answers):
        self.answers = list(answers)
        self.asked = []

    def ask(self, prompt, tag=""):
        self.asked.append(prompt)
        return self.answers.pop(0), "fake"


TERM = {"id": "term:faraid.awl", "ar": "العول", "translit": ["awl"], "gloss": {"en": "awl"}}
AR = {"entity": "Text", "id": "text:m.q.ar", "key": "text:m.q", "owner_ref": "qawl:q", "kind": "question",
      "lang": "ar", "level": "student", "body": "ما حكم العول في المسألة؟", "provenance": "human",
      "source_lang": "ar"}


class TranslateTest(unittest.TestCase):
    def test_locked_term_must_appear_in_the_translation(self):
        writer = Fake([{"en": "What is the ruling on proportional reduction here?"}])   # بلا «awl»
        checker = Fake([{"same": True}])
        row, why = translate.translate_one(AR, [TERM], writer, checker)
        self.assertIsNone(row)
        self.assertIn("مصطلح مقفل", why)
        self.assertEqual([], checker.asked, "لا تُستهلك حصّةُ التحقق بعد رفضٍ حتميّ")

    def test_back_translation_must_agree(self):
        writer = Fake([{"en": "What is the ruling on awl here?"}])
        checker = Fake([{"same": False, "why": "قلبت الحكم"}])
        row, why = translate.translate_one(AR, [TERM], writer, checker)
        self.assertIsNone(row)
        self.assertIn("الترجمة العكسية", why)

    def test_accepted_translation_is_marked_verified(self):
        writer = Fake([{"en": "What is the ruling on awl in this case?"}])
        checker = Fake([{"same": True}])
        row, why = translate.translate_one(AR, [TERM], writer, checker)
        self.assertEqual("", why)
        self.assertEqual("en", row["lang"])
        self.assertEqual("machine+verified", row["provenance"], "لا تدخل المدوّنة ترجمةٌ غير متحقَّقة")
        self.assertEqual("text:m.q", row["key"])
        self.assertEqual("ar", row["source_lang"])
        self.assertTrue(row["id"].endswith(".en"))

    def test_unlocked_term_does_not_bind(self):
        unlocked = dict(TERM, locked=False)
        writer = Fake([{"en": "What is the ruling on proportional reduction here?"}])
        checker = Fake([{"same": True}])
        row, why = translate.translate_one(AR, [t for t in [unlocked] if t.get("locked") is not False], writer, checker)
        self.assertIsNotNone(row, why)

    def test_empty_answer_is_rejected(self):
        row, why = translate.translate_one(AR, [], Fake([{"en": "  "}]), Fake([]))
        self.assertIsNone(row)
        self.assertIn("لم تُقرأ", why)


if __name__ == "__main__":
    unittest.main()
