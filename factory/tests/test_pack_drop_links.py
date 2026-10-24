"""D-175/D-177: قولٌ خرج من الحزمة (مردودٌ أو مسألتُه لا تُشحن) يخرج معه استدلالُه ودليلُه واختيارُ العالِم الذي
يشير إليه، بدعاواها — فلا يبقى في الحزمة ما يحيل إلى عدم."""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import pack
from fiqhlab_factory.claims import load
from fiqhlab_factory.trust import excerpt_hash
from tests.test_sabab import rows_for


class DropLinkedTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.mid, _ = rows_for(self.root)
        f = self.root / "claims" / "p" / "x.jsonl"
        rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines()]
        ex = "نص"
        rows += [
            {"entity": "Locus", "id": "loc:d1", "source_id": "src:bk", "path": ["كتاب الفرائض"], "page": 5, "excerpt": ex, "excerpt_hash": excerpt_hash(ex)},
            {"entity": "Dalil", "id": "dalil:p.hadith.x", "kind": "hadith", "ref": "src:bk#p5", "text_locus": "loc:d1"},
            {"entity": "Text", "id": "text:wajh.p.hadith.x.ar", "key": "text:wajh.p.hadith.x", "owner_ref": "dalil:p.hadith.x", "kind": "wajh", "lang": "ar", "level": "student", "body": "متن", "provenance": "machine+verified", "source_lang": "ar"},
            {"entity": "Claim", "id": "claim:dalil1", "kind": "dalil", "subject_ref": "istidlal:p.b1.banat.maliki.x", "statement": "س", "locus_ids": ["loc:d1"], "verifier": {"models": ["m"], "agree": True}, "trust": "R1", "status": "active"},
            {"entity": "Istidlal", "id": "istidlal:p.b1.banat.maliki.x", "qawl_id": "qawl:p.b1.banat.maliki", "dalil_id": "dalil:p.hadith.x", "wajh_key": "text:wajh.p.hadith.x", "claims": ["claim:dalil1"]},
            {"entity": "Alim", "id": "alim:ibn-taymiyya", "name_key": "text:alim.it", "era": "mutaqaddim", "death_ah": 728, "affiliation": "hanbali"},
            {"entity": "Text", "id": "text:alim.it.ar", "key": "text:alim.it", "owner_ref": "alim:ibn-taymiyya", "kind": "name", "lang": "ar", "level": "student", "body": "ابن تيمية", "provenance": "human", "source_lang": "ar"},
            {"entity": "Claim", "id": "claim:ikh1", "kind": "ikhtiyar", "subject_ref": "ikhtiyar:p.b1.banat.it", "statement": "س", "locus_ids": ["loc:d1"], "verifier": {"models": ["m"], "agree": True}, "trust": "R1", "status": "active"},
            {"entity": "Ikhtiyar", "id": "ikhtiyar:p.b1.banat.it", "alim_id": "alim:ibn-taymiyya", "masala_id": self.mid, "target_qawl_ids": ["qawl:p.b1.banat.maliki"], "claim_id": "claim:ikh1"},
        ]
        # القولُ مردود: R0 ودعواه متقاعدة
        for r in rows:
            if r.get("id") == "qawl:p.b1.banat.maliki":
                r["trust"] = "R0"
            if r.get("id") == "claim:q1":
                r["status"] = "retired"
        f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_rejected_qawl_takes_its_istidlal_dalil_and_ikhtiyar_along(self):
        c = load(self.root / "claims")
        self.assertEqual([], c.errors)
        gone = pack.drop_rejected(c)
        self.assertEqual(["qawl:p.b1.banat.maliki"], gone)
        for k in ("istidlal:p.b1.banat.maliki.x", "dalil:p.hadith.x", "text:wajh.p.hadith.x.ar", "claim:dalil1",
                  "ikhtiyar:p.b1.banat.it", "claim:ikh1"):
            self.assertNotIn(k, c.entities, k)
        self.assertIn("alim:ibn-taymiyya", c.entities)      # العالِم كيانٌ مشترك يبقى
        from fiqhlab_factory.claims import check_references
        self.assertEqual([], [e for e in check_references(c) if "معلّقة" in e])


if __name__ == "__main__":
    unittest.main()
