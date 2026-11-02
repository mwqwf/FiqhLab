"""D-299: تعميمُ ورقة التعاضد العمياء (`export-all`) — كلُّ قولٍ R1 وحيدِ المصدر مقابَلاً بكلّ كتابٍ آخر.

الضماناتُ المحروسة: المذهبُ نفسُه، والمؤلّفُ الآخر (لا الكتابُ وشرحُه)، والقائلُ المعيَّن في `other`، والترتيبُ
بالرتبة المرجوّة، واستثناءُ المحكوم من قبل (بالمفاتيح وبمعرّف الدعوى ولو متقاعدة)، وصيغةُ البند الواحدة بالمقتطفين
والسياقين، والمفتاحُ خارج الدفعات، ووسمُ عائلة الشاهد على دعوى التعاضد (سقف D-266).
"""
import json
import unittest
from unittest import mock

from fiqhlab_factory import corroborate_sheet as cs
from fiqhlab_factory import trust
from fiqhlab_factory.claims import write_lock

from tests.test_corroborate_sheet import A1, B1, COMMON, P, Base, masala, write

C1, D1 = f"qawl:{P}.c1.maliki", f"qawl:{P}.d1.maliki"
EXTRA_SRC = [
    # كتابُ مذهبٍ مالكيّ: يرفع القولَ المالكيّ إلى R3
    {"entity": "Source", "id": "src:c", "title": "كتاب المذهب", "author": "المؤلف الثالث", "role": ["madhhab_text"],
     "madhhab": "maliki", "edition": "طبعة اختبار", "text_origin": "author", "license": "public-domain",
     "shippable_text": True},
    # كتابٌ للمؤلّف الأوّل نفسه: لا يعاضد (ليس شاهداً مستقلاً)
    {"entity": "Source", "id": "src:d", "title": "كتابٌ آخر للمؤلف الأول", "author": "المؤلف الأول",
     "role": ["comparative"], "edition": "طبعة اختبار", "text_origin": "author", "license": "public-domain",
     "shippable_text": True},
]
PAGES = {"src:c": "ومذهب مالك ان الجد يحجب الاخوة من الميراث فلا شيء لهم",
         "src:d": "قال مالك يحجب الجد الاخوة فلا يرثون شيئا"}


class AllBase(Base):
    def setUp(self):
        super().setUp()
        write(self.base / "claims" / "common" / "c.jsonl", COMMON + EXTRA_SRC)
        write(self.base / "claims" / P / "c.p1.jsonl",
              masala("c1", "هل يحجب الجد الاخوة من الميراث؟", C1, "maliki", "JAIZ",
                     "مالك ان الجد يحجب الاخوة من الميراث", "src:c"))
        write(self.base / "claims" / P / "d.p1.jsonl",
              masala("d1", "هل يحجب الجد الاخوة فلا يرثون؟", D1, "maliki", "JAIZ",
                     "مالك يحجب الجد الاخوة فلا يرثون", "src:d"))
        for sid, text in PAGES.items():
            write(self.store / f"{sid.split(':')[1]}.jsonl", [{"path": ["كتاب"], "page": 3, "origin": "author", "text": text}])
        c = self.corpus()
        self.assertEqual(c.errors, [])
        write_lock(c, self.base / "claims" / "ids.lock")

    def cands(self):
        c = self.corpus()
        return c, cs.candidates_all(c, trust.verified_loci(c, self.store), P)


class CandidatesAllTest(AllBase):
    def test_every_other_book_is_matched_with_the_same_guarantees(self):
        c, got = self.cands()
        pairs = {(a, b): (sa, sb, g) for a, b, _, sa, sb, g in got["real"]}
        # البدايةُ (أ) تُقابَل بالكتاب الثاني وبكتاب المذهب معاً — لا بزوجٍ واحدٍ من الكتب
        self.assertEqual(pairs[(A1, B1)], ("src:a", "src:b", "R2"))
        self.assertEqual(pairs[(A1, C1)], ("src:a", "src:c", "R3"))
        # والاتجاهُ الآخر: قولُ الكتاب الثاني R1 يعاضده الأوّل
        self.assertIn((B1, A1), pairs)
        for a, b in pairs:
            self.assertEqual(c.entities[a]["madhhab"], c.entities[b]["madhhab"])
            self.assertEqual(c.entities[a]["trust"], "R1")

    def test_same_author_is_never_a_witness(self):
        _, got = self.cands()
        for a, b, _, sa, sb, _ in got["real"]:
            self.assertNotEqual({sa, sb}, {"src:a", "src:d"}, (a, b))

    def test_forgery_pools_never_overlap_real_pairs(self):
        _, got = self.cands()
        real = {(a, b) for a, b, *_ in got["real"]}
        for k in ("near", "far", "other"):
            self.assertFalse(real & {(x[0], x[1]) for x in got[k]}, k)

    def test_rank_gain_needs_madhhab_book_of_the_same_madhhab(self):
        c = self.corpus()
        ok = trust.verified_loci(c, self.store)
        self.assertEqual(cs._rank_with(c, c.entities[A1], "src:c", ok), "R3")
        self.assertEqual(cs._rank_with(c, c.entities[A1], "src:b", ok), "R2")
        self.assertEqual(cs._rank_with(c, c.entities[A1], "src:d", ok), "R1")
        hanafi = c.entities[f"qawl:{P}.a2.hanafi"]
        self.assertEqual(cs._rank_with(c, hanafi, "src:c", ok), "R2")   # كتابُ مذهبٍ لغير مذهب القول: R2 لا R3


class ExportAllTest(AllBase):
    def export(self, **kw):
        forged = [("far", f"qawl:{P}.a2.hanafi", f"qawl:{P}.b2.hanafi", None)] * 20
        with mock.patch.object(cs, "_forgeries", return_value=forged):
            return cs.export_all(P, self.dir, self.key, base=self.base, store=self.store, **kw)

    def test_sheet_is_blind_with_both_excerpts_and_contexts(self):
        r = self.export()
        self.assertGreaterEqual(r["forged"] / (r["real"] + r["forged"]), 0.2)
        sheet = [x for f in sorted(self.dir.glob("batch_*.json")) for x in json.loads(f.read_text(encoding="utf-8"))]
        for item in sheet:
            self.assertEqual(set(item), {"id", "ask", "a", "b"})
            for side in ("a", "b"):
                self.assertTrue(item[side]["excerpt"] and item[side]["context"], item["id"])
        self.assertFalse(any("kind" in json.dumps(x, ensure_ascii=False) for x in sheet))
        key = json.loads(self.key.read_text(encoding="utf-8"))
        self.assertEqual(key["mode"], "all")

    def test_r3_gains_come_first_and_max_real_splits(self):
        r = self.export(max_real=1)
        self.assertEqual(r["real"], 1)
        self.assertEqual(r["gain"], {"R3": 1})
        key = json.loads(self.key.read_text(encoding="utf-8"))["items"]
        self.assertIn((A1, C1), {(v["a"], v["b"]) for v in key.values() if v["kind"] == "real"})

    def test_prior_keys_and_existing_claims_are_excluded(self):
        c = self.corpus()
        ok = trust.verified_loci(c, self.store)
        _, got = self.cands()
        everything = {(a, b) for a, b, *_ in got["real"]}
        with self.assertRaises(SystemExit):
            self.export(exclude=everything)
        # دعوى الزوج بمعرّفها موجودةٌ في المدوّنة (ولو متقاعدة) ⇐ لا يُعرض الزوج
        real_pc = cs.pair_claim
        self.assertIsNotNone(real_pc(c, ok, c.entities[A1], c.entities[C1]))

        def pc(c_, o_, qa, qb):
            got = real_pc(c_, o_, qa, qb)
            return ("claim:a1",) + got[1:] if (qa["id"], qb["id"]) == (A1, C1) else got
        with mock.patch.object(cs, "pair_claim", side_effect=pc):
            self.export()
        key = json.loads(self.key.read_text(encoding="utf-8"))["items"]
        self.assertNotIn((A1, C1), {(v["a"], v["b"]) for v in key.values() if v["kind"] == "real"})

    def test_key_inside_batch_dir_is_refused(self):
        with self.assertRaises(SystemExit):
            cs.export_all(P, self.dir, self.dir / "key.json", base=self.base, store=self.store)

    def test_cli_reaches_export_all(self):
        with mock.patch.object(cs, "export_all") as ex:
            cs.main(["export-all", "faraid", "--out", "o", "--key", "k", "--max-real", "150"])
        self.assertEqual(ex.call_args.kwargs["max_real"], 150)
        self.assertEqual(ex.call_args.args[0], "faraid")


class FamilyTagTest(AllBase):
    def _tag_b(self, fam):
        f = self.base / "claims" / P / "b.p1.jsonl"
        rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
        for r in rows:
            if r.get("id") == "claim:b1":
                r["extractor_family"] = fam
                r["verifier"] = {"models": [f"arbiter:anthropic:claude-agent"], "agree": True}
        write(f, rows)

    def test_corroboration_by_a_tagged_witness_carries_its_family(self):
        self._tag_b("claude")
        cs.apply_pairs(P, [(A1, B1, "حكمٌ واحد")], "sig", base=self.base, store=self.store)
        c = self.corpus()
        new = [c.entities[k] for k in c.entities[A1]["claims"] if k != "claim:a1"]
        self.assertEqual([k.get("extractor_family") for k in new], ["claude"])

    def test_untagged_witness_stays_untagged(self):
        cs.apply_pairs(P, [(A1, B1, "حكمٌ واحد")], "sig", base=self.base, store=self.store)
        c = self.corpus()
        new = [c.entities[k] for k in c.entities[A1]["claims"] if k != "claim:a1"]
        self.assertEqual(len(new), 1)
        self.assertNotIn("extractor_family", new[0])
        self.assertEqual(c.entities[A1]["trust"], "R2")


if __name__ == "__main__":
    unittest.main()
