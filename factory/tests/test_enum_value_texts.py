"""قيمةُ المتغيّر المعدود تُعرض نصّاً لا رمزاً لاتينياً (INV-11) — حارسُ شحنٍ واختبارُ مولّدها.

(‏عطبٌ حقيقيّ كشفته معاينةُ حزمة الفرائض على المحاكي: شرطُ القول كان يُعرض
«قاعدة القسمة: tafdil»، لأن المستخرِج كتب مفاتيحَ القيم بلا نصوصها والمحرك يتراجع
إلى المفتاح صامتاً. والتراجعُ الصامتُ لا يُكشف إلا بحارس.)
"""
import unittest

from fiqhlab_factory.claims import Corpus
from fiqhlab_factory.extract import value_texts
from fiqhlab_factory.pack import enum_value_texts


def corpus(rows: list[dict]) -> Corpus:
    c = Corpus()
    for r in rows:
        c.entities[r["id"]] = r
        c.types[r["id"]] = r["entity"]
    return c


VAR = {"entity": "Variable", "id": "var:faraid.b1.qisma", "name_key": "text:faraid.b1.qisma.name",
       "type": "enum", "values": ["tafdil", "taswiya"]}


def text(key: str, lang: str = "ar") -> dict:
    return {"entity": "Text", "id": f"{key}.{lang}", "key": key, "lang": lang, "body": "نصّ"}


class EnumValueTextsTest(unittest.TestCase):
    def test_missing_value_text_blocks_shipping(self):
        errs = enum_value_texts(corpus([VAR, text("text:faraid.b1.qisma.name")]))
        self.assertEqual(2, len(errs), errs)
        self.assertIn("tafdil", errs[0])

    def test_complete_value_texts_pass(self):
        rows = [VAR, text("text:faraid.b1.qisma.name")]
        rows += [text(f"text:faraid.b1.qisma.name.value.{v}") for v in ("tafdil", "taswiya")]
        self.assertEqual([], enum_value_texts(corpus(rows)))

    def test_english_only_does_not_satisfy_the_guard(self):
        """النصُّ الإنجليزيّ وحده لا يكفي: القارئُ العربيُّ هو الذي كان يرى الرمز."""
        rows = [VAR, text("text:faraid.b1.qisma.name")]
        rows += [text(f"text:faraid.b1.qisma.name.value.{v}", "en") for v in ("tafdil", "taswiya")]
        self.assertEqual(2, len(enum_value_texts(corpus(rows))))

    def test_bool_variable_is_not_asked_for_value_texts(self):
        """المنطقيُّ يُعرض بـ«نعم/لا» من نصوص الواجهة، فلا يُطلب له نصُّ قيمة."""
        v = dict(VAR, type="bool")
        v.pop("values")
        self.assertEqual([], enum_value_texts(corpus([v, text("text:faraid.b1.qisma.name")])))

    def test_generator_keys_match_what_the_engine_asks_for(self):
        rows = value_texts("var:faraid.b1.qisma",
                           {"values": ["tafdil"], "values_ar": {"tafdil": "بالتفاضل"},
                            "values_en": {"tafdil": "unequal shares"}})
        keys = {r["key"] for r in rows}
        # المحرك يطلب: <name_key>.value.<القيمة>
        self.assertEqual({"text:faraid.b1.qisma.name.value.tafdil"}, keys)
        self.assertEqual({"بالتفاضل", "unequal shares"}, {r["body"] for r in rows})

    def test_value_without_a_label_writes_nothing_rather_than_the_latin_key(self):
        """لا يُكتب المفتاحُ اللاتينيّ نصّاً: غيابُ النصّ يمنع الشحن، وكتابتُه تُخفي العطب."""
        self.assertEqual([], value_texts("var:x.y", {"values": ["tafdil"]}))


if __name__ == "__main__":
    unittest.main()
