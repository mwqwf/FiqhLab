"""D-177: كتبُ الحزمة من مواضعها، ومرشّحو حزمةٍ لا يمحون مرشّحي أخرى في الملفّ المشترك."""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import claims
from tests.test_sabab import rows_for


class PackKitabsTest(unittest.TestCase):
    def test_kitabs_come_from_loci_of_the_packs_qawls(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            rows_for(root)
            c = claims.load(root / "claims")
            self.assertEqual({"كتاب الفرائض"}, claims.pack_kitabs(c, "p"))
            self.assertEqual(set(), claims.pack_kitabs(c, "zzz"))
        self.assertTrue(claims.in_kitab({"path": ["كتاب الوضوء"]}, {"كتاب الوضوء", "كتاب الغسل"}))
        self.assertTrue(claims.in_kitab({"path": ["كتاب الوضوء"]}, "كتاب الوضوء"))
        self.assertFalse(claims.in_kitab({"path": []}, {"كتاب الوضوء"}))

    def test_writing_one_packs_candidates_keeps_the_others(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.jsonl"
            p.write_text(json.dumps({"masala_id": "masala:faraid.b1.x", "excerpt": "أ"}) + "\n" +
                         json.dumps({"excerpt": "قديمٌ بلا نسبة"}) + "\n", encoding="utf-8")
            claims.write_pack_candidates([{"masala_id": "masala:salah.b5.y", "excerpt": "ب"}], p, "salah")
            got = [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(3, len(got))
            claims.write_pack_candidates([], p, "salah")          # إعادةُ حصاد الصلاة بلا شيء لا تمسّ الفرائض
            got = [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(["أ", "قديمٌ بلا نسبة"], [r["excerpt"] for r in got])


if __name__ == "__main__":
    unittest.main()
