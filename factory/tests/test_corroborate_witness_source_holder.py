"""مذهبُ المصدر المذهبي ليس بديلاً مضمونَ الكذب لقائل الشاهد ولو حُكي بالضمير."""
import random

from fiqhlab_factory import corroborate_witness as cw
from fiqhlab_factory.corroborate_sheet import _context
from tests.test_corroborate_sheet import P, masala, write
from tests.test_corroborate_witness_d300 import WitnessBase, GOOD


class SourceHolderForgeryTest(WitnessBase):
    def holders(self, role=("madhhab_text",), page=None):
        # مدوّنةُ اختبار حقيقية ومخزنٌ مؤقّت؛ لا تمويهَ لدالّة التزوير أو المصادر.
        text = "قال أحمد في هذه المسألة يحجب الجد الإخوة من الميراث"
        write(self.base / "claims" / P / "hanbali.jsonl",
              masala("hanbali", "هل يحجب الجد الإخوة من الميراث؟", f"qawl:{P}.hanbali", "hanbali",
                     "JAIZ", text, "src:b"))
        write(self.store / "b.jsonl", [{"path": ["كتاب"], "page": 3, "text": text}])
        c = self.corpus()
        self.assertEqual([], c.errors)
        ctx = _context(c, self.store)
        got, why = cw.check(c, ctx["ok"], GOOD, P, {}, self.store)
        self.assertEqual("", why)
        # بنيةُ Source هي بنية سجلّ كشاف القناع: مذهبٌ ودورٌ صريحان؛ لا استنتاج من اسم الكتاب.
        sid = "src:kashshaf-al-qina"
        c.entities[sid] = {"entity": "Source", "id": sid, "madhhab": "hanbali", "role": list(role)}
        got["locus"] = {**got["locus"], "source_id": sid,
                        "excerpt": "وهذا المذهب نص عليه وعنه يعتبر اجتهاد الحاكم"}
        ctx["pages"][sid] = {3: [page or "وهذا المذهب نص عليه وعنه وقال مالك والشافعي وأبو حنيفة"]}
        if page is None:
            self.assertEqual({"maliki", "shafii", "hanafi"}, cw.voiced(ctx["pages"][sid][3][0]))
        return [who for seed in range(12)
                for kind, _, who in cw.forgeries(c, ctx, [got], P, 30, random.Random(seed))
                if kind == "holder"]

    def test_implicit_source_madhhab_is_never_a_holder_forgery(self):
        self.assertEqual([], self.holders())

    def test_comparative_source_does_not_infer_an_implicit_madhhab(self):
        # شاهدٌ مضادّ: ظهور البديل قبل تطبيق الاحتراز مثبت لا نجاحٌ بسبب مجمعٍ فارغ.
        self.assertTrue(self.holders(role=("comparative",)))

    def test_unvoiced_other_madhhab_remains_available(self):
        holders = self.holders(page="وهذا المذهب نص عليه وعنه وقال مالك")
        self.assertTrue(holders)
        self.assertTrue(all("hanbali" not in who for who in holders))

    def test_multiple_source_roles_still_protect_source_madhhab(self):
        self.assertEqual([], self.holders(role=("comparative", "madhhab_text")))
