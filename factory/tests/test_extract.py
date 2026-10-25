"""M3: الأجزاء الحتمية من خط المصنع — ربط الشروط، ولصق المقتطف، وقراءة JSON من ردود النماذج."""
import tempfile
import json
import unittest
from pathlib import Path
from unittest import mock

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


class NormalizeVariablesTest(unittest.TestCase):
    """D-181: شكلُ `variables` غيرُ القائمة كان يسقط صامتاً فتشرد الشروط."""

    def test_list_of_dicts_untouched_and_strings_become_bools(self):
        from fiqhlab_factory.extract import normalize_variables
        self.assertEqual([{"key": "a", "type": "bool"}], normalize_variables([{"key": "a", "type": "bool"}]))
        self.assertEqual([{"key": "x", "type": "bool"}], normalize_variables(["x", " ", 3]))

    def test_dict_shape_is_rescued_with_key_injected(self):
        from fiqhlab_factory.extract import normalize_variables
        got = normalize_variables({"has_niyya": {"type": "bool", "ar": "النيّة", "en": "Intention"},
                                   "kind": ["a", "b"], "maa": "ماء"})
        self.assertEqual({"key": "has_niyya", "type": "bool", "ar": "النيّة", "en": "Intention"}, got[0])
        self.assertEqual({"key": "kind", "type": "enum", "values": ["a", "b"]}, got[1])
        self.assertEqual({"key": "maa", "type": "bool", "ar": "ماء"}, got[2])

    def test_garbage_is_empty(self):
        from fiqhlab_factory.extract import normalize_variables
        self.assertEqual([], normalize_variables(None))
        self.assertEqual([], normalize_variables("x"))


class RepairKitabTest(unittest.TestCase):
    def test_kitab_of_chunk_reads_locus_path(self):
        from fiqhlab_factory.repair import kitab_of_chunk
        rows = [{"entity": "Masala", "id": "m"}, {"entity": "Locus", "path": ["كتاب الغسل", "باب"], "page": 40}]
        self.assertEqual("كتاب الغسل", kitab_of_chunk(rows, "كتاب الفرائض"))
        self.assertEqual("كتاب الفرائض", kitab_of_chunk([{"entity": "Masala"}], "كتاب الفرائض"))
        self.assertIsNone(kitab_of_chunk([], None))


class PageOfIdTest(unittest.TestCase):
    def test_page_digits_only_with_or_without_scope(self):
        from fiqhlab_factory.extract import page_of_id
        self.assertEqual(101, page_of_id("masala:salah.b101salaha.hukm"))
        self.assertEqual(78, page_of_id("qawl:faraid.b78.x.maliki.2"))
        with self.assertRaises(ValueError):
            page_of_id("term:x")


class RepairFlushTest(unittest.TestCase):
    def test_failed_items_are_relabelled_not_pending(self):
        # D-184: ما أخفق فيه الإصلاحُ يُوسم بسببه ويخرج من عدّ المعلّق، وما أُصلح يُحذف
        from fiqhlab_factory import repair
        with tempfile.TemporaryDirectory() as d:
            q = Path(d) / "review_queue.jsonl"
            rows = [{"why": repair.STRAY, "qawl": "qawl:s.b1.m.hanafi", "draft": {}},
                    {"why": repair.STRAY, "qawl": "qawl:s.b1.m.maliki", "draft": {}},
                    {"why": "غيره", "qawl": "qawl:s.b1.m.shafii"}]
            q.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
            repair._flush_queue(q, {"qawl:s.b1.m.hanafi"}, {"qawl:s.b1.m.maliki": "سبب"})
            back = [json.loads(l) for l in q.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(2, len(back))
            self.assertEqual(f"{repair.FAILED}: سبب", back[0]["why"])
            self.assertEqual(repair.STRAY, back[0]["was"])
            with mock.patch.object(repair, "ROOT", Path(d)):
                (Path(d) / "qa").mkdir(); (Path(d) / "qa" / "review_queue.jsonl").write_text(q.read_text(encoding="utf-8"), encoding="utf-8")
                self.assertEqual([], repair.pending_targets("s"))

