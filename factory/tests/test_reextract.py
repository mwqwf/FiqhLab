"""حرّاسُ إعادة الاستخراج: لا مقتطفَ مخترعاً، ولا رتبةَ تُمنح بلا موافقة (INV-01 · D-022).

المسارُ كلُّه يمرّ بـ`claim_rows` — فهي موضعُ الرتبة الوحيد لمسارات المصنع الثلاثة.
"""
import unittest

from fiqhlab_factory.extract import claim_rows
from fiqhlab_factory.reextract import WHYS


def rows(agree: bool) -> dict:
    out = claim_rows(qid="qawl:faraid.b1.x.maliki", mid="masala:faraid.b1.x", madhhab="maliki",
                     holder="مالك", hukm="THABIT", cond={"const": True}, excerpt="نصٌّ منقولٌ حرفاً",
                     page=289, seg={"path": ["كتاب الفرائض"]}, source_id="src:bidayat-al-mujtahid",
                     model="reextract", run="p289", vmodel="gemma", verdict={"agree": agree})
    return {r["entity"]: r for r in out}


class ReextractGuards(unittest.TestCase):
    def test_agreement_gives_r1_and_an_active_claim(self):
        r = rows(True)
        self.assertEqual("R1", r["Qawl"]["trust"])
        self.assertEqual("R1", r["Claim"]["trust"])
        self.assertEqual("active", r["Claim"]["status"])
        self.assertIn("DecisionTable", r, "قولٌ متَّفقٌ عليه بلا صفٍّ في جدول القرار")

    def test_dispute_gives_r0_and_no_decision_row(self):
        """⛔ لا يُرفع قولٌ نازع فيه المدقّق: R0، ولا يدخل جدول القرار فلا يُفتى به."""
        r = rows(False)
        self.assertEqual("R0", r["Qawl"]["trust"])
        self.assertEqual("disputed", r["Claim"]["status"])
        self.assertNotIn("DecisionTable", r)

    def test_locus_carries_its_page_and_excerpt_hash(self):
        r = rows(True)
        self.assertEqual(289, r["Locus"]["page"])
        self.assertTrue(r["Locus"]["excerpt_hash"], "موضعٌ بلا بصمةِ مقتطف (INV-01)")
        self.assertEqual([r["Claim"]["id"]], r["Qawl"]["claims"])

    def test_it_only_targets_excerpt_faults(self):
        """⛔ إعادةُ الاستخراج لا تلمس «لم يوافق النموذج الثاني»: ذاك للحَكَم لا للنسخ."""
        self.assertEqual(("مقتطف غير موجود في النص (INV-01)", "مقتطف يعبر عنواناً"), WHYS)
        self.assertNotIn("النموذج الثاني لم يوافق", WHYS)


if __name__ == "__main__":
    unittest.main()
