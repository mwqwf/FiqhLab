"""D-308: مزوّرةُ «القائل» في ورقة الشاهد لا تُسحب من مذهبٍ تسمّيه صفحةُ الشاهد.

**لماذا:** مقتطفُ كتاب المقارنة يسمّي أئمّةً كثيرين («وبه قال … والشافعي وأصحاب الرأي»، «نصّ عليه أحمد»)، فإن عُرض قولُه
بقائلٍ من مذهبٍ آخر تسمّيه الصفحة نفسُها لم تكن «مزوّرةً» بل حقيقة — وقد قبلتها اللجنةُ كذلك بالإجماع في ورقتي
d308 وd308b، فنقصت معايرتُها بلا خطأٍ منها.
"""
import random
import unittest

from fiqhlab_factory import corroborate_witness as cw
from fiqhlab_factory.corroborate_sheet import _context

from tests.test_corroborate_sheet import A1, P, write
from tests.test_corroborate_witness_d300 import GOOD, WitnessBase


class VoicedTest(unittest.TestCase):
    def test_imams_named_on_the_page(self):
        self.assertEqual({"shafii", "hanafi"},
                         cw.voiced("وبه قال شريح ووكيع ويحيى بن آدم والشافعي وأصحاب الرأي"))
        self.assertEqual({"hanbali"}, cw.voiced("نص عليه أحمد يروي ذلك عن عمر وعلي"))
        self.assertEqual({"maliki", "hanafi"}, cw.voiced("وقال مالك وأبو حنيفة"))
        self.assertEqual({"hanafi"}, cw.voiced("وبه قال أبي حنيفة وأصحابه"))

    def test_no_false_imam(self):
        # «المالك» (صاحبُ الملك) و«ملك» ليسا مالكاً، و«أحمدُ» في «محمد» لا يُقرأ
        self.assertEqual(set(), cw.voiced("فإن المالك يملك ذلك ولا ملك لغيره ومحمد بن الحسن"))
        self.assertEqual(set(), cw.voiced(""))


class HolderForgeryTest(WitnessBase):
    def _holders(self, page_text):
        write(self.store / "c.jsonl", [{"path": ["كتاب"], "page": 3, "origin": "author", "text": page_text}])
        c = self.corpus()
        ctx = _context(c, self.store)
        got, why = cw.check(c, ctx["ok"], GOOD, P, {}, self.store)
        self.assertEqual(why, "")
        out = []
        for seed in range(12):
            out += [x for kind, _, x in cw.forgeries(c, ctx, [got], P, 30, random.Random(seed)) if kind == "holder"]
        return out

    def _madhhab_of(self):
        c = self.corpus()
        ctx = _context(c, self.store)
        out = {}
        for q in c.of("Qawl"):
            s = cw._side(ctx, q) if q.get("madhhab") in cw.IMAMS else None
            if s:
                out.setdefault(s["who"], set()).add(q["madhhab"])
        return out

    def test_holder_never_from_a_madhhab_the_page_names(self):
        alone = self._holders("ومذهب مالك ان الجد يحجب الاخوة من الميراث")
        self.assertTrue(alone)   # الحالةُ ليست فارغة: صفحةٌ لا تسمّي غيرَ مالك تعطي مزوّراتِ قائل
        of = self._madhhab_of()
        drawn = set().union(*(of[w] for w in alone))
        self.assertTrue(drawn - {"maliki"})
        # صفحةٌ تسمّي إمامَ كلِّ مذهبٍ سُحب منه قبلُ: لا يُسحب منه بعدُ
        names = {"hanafi": "وأبو حنيفة", "shafii": "والشافعي", "hanbali": "وأحمد", "maliki": "ومالك"}
        named = sorted(drawn - {"maliki"})[:1]
        page = "ومذهب مالك ان الجد يحجب الاخوة من الميراث وبه قال " + " ".join(names[m] for m in named)
        for who in self._holders(page):
            self.assertFalse(of[who] & set(named), who)

    def test_page_naming_every_other_madhhab_gives_no_holder_forgery(self):
        page = "ومذهب مالك ان الجد يحجب الاخوة من الميراث وبه قال الشافعي وأبو حنيفة وأحمد"
        self.assertEqual([], self._holders(page))


class RetiredSourceGainTest(WitnessBase):
    """D-308: مصدرُ دعوى متقاعدة لا يُحتسب في الرتبة الموعودة — وإلا وُعد شاهدٌ بـR3 لا يرفع شيئاً."""

    def test_retired_madhhab_claim_does_not_promise_r3(self):
        from fiqhlab_factory import trust
        from fiqhlab_factory.corroborate_sheet import _rank_with
        c = self.corpus()
        ok = trust.verified_loci(c, self.store)
        q = c.entities[A1]
        self.assertEqual(_rank_with(c, q, "src:b", ok), "R2")
        # دعوى متقاعدة من كتاب المذهب المالكيّ «src:c» على القول نفسه
        c.entities["loc:retired"] = {"entity": "Locus", "id": "loc:retired", "source_id": "src:c"}
        c.entities["claim:retired"] = {"entity": "Claim", "id": "claim:retired", "status": "retired",
                                       "locus_ids": ["loc:retired"], "verifier": {"agree": True}}
        q["claims"] = list(q["claims"]) + ["claim:retired"]
        self.assertEqual(_rank_with(c, q, "src:b", ok), "R2")   # لا R3
        self.assertEqual(_rank_with(c, q, "src:c", ok), "R3")   # الشاهدُ نفسُه من كتاب المذهب يرفع


if __name__ == "__main__":
    unittest.main()
