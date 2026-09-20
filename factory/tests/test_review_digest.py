"""ملخّص الطابور: يفصل ما يحسمه الإنسان عمّا يحتاج إعادة استخراج، ويطبع أمر الحسم بمعرّفه."""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import review


class DigestTest(unittest.TestCase):
    def test_digest_separates_human_from_reextraction(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "claims"
            base.mkdir()
            (base / "c.jsonl").write_text("\n".join([
                json.dumps({"entity": "Qawl", "id": "qawl:p.m.maliki", "masala_id": "masala:p.m",
                            "madhhab": "maliki", "ruling": {"hukm": "WAJIB"}}, ensure_ascii=False),
                json.dumps({"entity": "Text", "id": "text:p.m.q.ar", "key": "text:p.m.q", "lang": "ar",
                            "body": "ما حكم كذا؟"}, ensure_ascii=False),
            ]) + "\n", encoding="utf-8")
            q = Path(tmp) / "queue.jsonl"
            q.write_text("\n".join([
                json.dumps({"why": review.DISPUTE, "qawl": "qawl:p.m.maliki", "excerpt": "نصّ المقتطف",
                            "verifier": {"why": "لا يدلّ صراحةً"}}, ensure_ascii=False),
                json.dumps({"why": "مقتطف غير موجود في النص (INV-01)", "qawl": "qawl:p.m.other"}, ensure_ascii=False),
            ]) + "\n", encoding="utf-8")
            out = Path(tmp) / "digest.md"
            review.digest("p", out=out, base=base, path=q)
            text = out.read_text(encoding="utf-8")
            self.assertIn("ما حكم كذا؟", text)
            self.assertIn("نصّ المقتطف", text)
            self.assertIn("resolve qawl:p.m.maliki accept", text)
            self.assertIn("إعادة استخراج", text)
            self.assertNotIn("resolve qawl:p.m.other", text, "ما لا يحسمه الإنسان لا يُعطى أمر حسم")


class NamesHintTest(unittest.TestCase):
    """القرينة تُعين الإنسان ولا تحكم عنه: تقول ما في المقتطف لا ما ينبغي."""

    def test_holder_named_in_excerpt(self):
        q = {"madhhab": "other", "holder": "ابن مسعود"}
        self.assertIn("ابن مسعود", review._names_hint("وكان ابن مسعود يقول في هذه…", q))

    def test_imam_of_the_madhhab_named(self):
        q = {"madhhab": "shafii"}
        self.assertIn("الشافعي", review._names_hint("قال الشافعي رحمه الله…", q))

    def test_no_name_is_flagged(self):
        q = {"madhhab": "maliki"}
        hint = review._names_hint("والميراث يكون على هذا الوجه", q)
        self.assertTrue(hint.startswith("⚠️"), hint)

    def test_unnamed_other_is_flagged(self):
        q = {"madhhab": "other", "holder": ""}
        self.assertTrue(review._names_hint("نصّ بلا اسم", q).startswith("⚠️"))


if __name__ == "__main__":
    unittest.main()