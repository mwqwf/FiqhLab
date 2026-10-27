"""D-212: بنودُ الطابور لقطعةٍ لا تُكتب إلا بعد كتابة القطعة — الشطرُ المقطوع لا يترك بنداً يتيماً."""
import unittest
from unittest import mock

from fiqhlab_factory import extract, llm
from test_taqrir_d202 import FakeExt, Workspace, masala, named_malik


class ExhaustedVer:
    def ask(self, prompt, tag=""):
        raise llm.Exhausted("نفدت المفاتيح أو النماذج — gemma: HTTP 429")


class ReviewFlushTest(unittest.TestCase):
    def _run(self, ws, masail, ver):
        ext = FakeExt(masail)
        with mock.patch.object(extract, "ROOT", ws.root), \
                mock.patch.object(extract, "load_store", lambda sid: ws.segs), \
                mock.patch.object(extract, "Client", lambda models, **kw: ext if models is extract.EXTRACTOR else ver):
            return extract.run("faraid", ws.source["id"], "كتاب الفرائض")

    def test_cut_chunk_leaves_no_orphan_in_queue(self):
        ws = Workspace(self)
        bad = dict(named_malik(), excerpt="جملةٌ ليست في الصفحة أصلاً ولا قريبٌ منها")   # ⇐ بندُ «مقتطف غير موجود»
        with self.assertRaises(llm.Exhausted):                                          # ⇐ ثم يُقطع الشطرُ في التحقّق
            self._run(ws, [masala("a", [bad]), masala("b", [named_malik()])], ExhaustedVer())
        self.assertFalse((ws.root / "qa" / "review_queue.jsonl").exists(), "بندٌ لقطعةٍ لم تُكتب")
        self.assertFalse((ws.root / "claims" / "faraid").exists() and any((ws.root / "claims" / "faraid").iterdir()))

    def test_written_chunk_flushes_its_items(self):
        ws = Workspace(self)
        bad = dict(named_malik(), excerpt="جملةٌ ليست في الصفحة أصلاً ولا قريبٌ منها")
        from test_taqrir_d202 import FakeVer
        self._run(ws, [masala("a", [bad])], FakeVer())
        rows = (ws.root / "qa" / "review_queue.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(1, len(rows))
        self.assertIn("مقتطف غير موجود", rows[0])


if __name__ == "__main__":
    unittest.main()
