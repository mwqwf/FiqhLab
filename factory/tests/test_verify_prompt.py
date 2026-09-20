"""تدقيق النسبة منفصلٌ عن القيد (D-040): القيد يُعرض بألفاظ المسألة، ولا يُسقط عدمُ ذكره النسبةَ."""
import unittest

from fiqhlab_factory.extract import VERIFY_PROMPT, arabic_condition

VARS = [{"key": "measured", "ar": "مكيل", "type": "bool"},
        {"key": "same_genus", "ar": "اتحاد الجنس", "type": "bool"},
        {"key": "kind", "ar": "نوع السهو", "type": "enum", "values": ["ziyada"]}]


class ArabicConditionTest(unittest.TestCase):
    def test_conjunction_and_negation_in_words(self):
        cond = {"all": [{"var": "measured", "op": "eq", "value": True},
                        {"var": "same_genus", "op": "eq", "value": False}]}
        self.assertEqual("مكيل وعدم اتحاد الجنس", arabic_condition(None, cond, VARS))

    def test_enum_value_is_shown(self):
        cond = {"var": "kind", "op": "eq", "value": "ziyada"}
        self.assertEqual("نوع السهو: ziyada", arabic_condition(None, cond, VARS))

    def test_const_true_has_no_condition_text(self):
        self.assertEqual("", arabic_condition(None, {"const": True}, VARS))

    def test_unknown_variable_falls_back_to_its_key(self):
        self.assertIn("x", arabic_condition(None, {"var": "x", "op": "eq", "value": True}, VARS))

    def test_prompt_separates_attribution_from_condition(self):
        text = VERIFY_PROMPT
        self.assertIn("condition_supported", text)
        self.assertIn("لا تشترط أن يذكر المقتطف الشرط", text)
        self.assertNotIn("json.dumps", text)


if __name__ == "__main__":
    unittest.main()
