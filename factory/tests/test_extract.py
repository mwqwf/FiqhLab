"""M3: الأجزاء الحتمية من خط المصنع — ربط الشروط، ولصق المقتطف، وقراءة JSON من ردود النماذج."""
import unittest

from fiqhlab_factory.extract import bind, snap
from fiqhlab_factory.llm import parse_json


class ExtractTest(unittest.TestCase):
    def test_bind_maps_keys_and_rejects_bad_ops(self):
        self.assertEqual({"not": {"var": "var:p.x", "op": "gt", "value": 1}},
                         bind({"not": {"var": "x", "op": "gt", "value": 1}}, "p"))
        self.assertIsNone(bind({"var": "x", "op": "like", "value": 1}, "p"))
        self.assertIsNone(bind({"all": [{"const": True}, "junk"]}, "p"))

    def test_snap_exact_fuzzy_and_reject(self):
        page = {7: "فان العلماء أجمعوا على أنها واجبة واختلفوا فيمن أماطه من غير ضرورة فقال مالك"}
        self.assertEqual((7, "واختلفوا فيمن اماطه من غير ضروره"), snap("واختلفوا فيمن أماطه من غير ضرورة", page, 7))
        self.assertIsNotNone(snap("واختلفوا فيمن اماطة من غير ضرورة", page, 7))  # فرق حرف: يُلصق بنص المخزن
        self.assertIsNone(snap("وقال أبو حنيفة لا شيء عليه البتة", page, 7))  # مختلق: يُرفض (INV-01)

    def test_parse_json_after_reasoning(self):
        self.assertEqual({"agree": True}, parse_json('تفكير {"x": 1} ثم {"agree": true}'))
        self.assertEqual({"a": 1}, parse_json('```json\n{"a": 1}\n```'))


if __name__ == "__main__":
    unittest.main()
