"""حصدُ سبب الخلاف الحتميّ (M5.9 · D-051): الربطُ المحافظ، والمقتطفُ الحرفيّ، وتصنيفُ النوع، والثبات."""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import sabab
from fiqhlab_factory.arabic import normalize
from fiqhlab_factory.claims import Corpus
from fiqhlab_factory.trust import excerpt_hash

SRC = "src:bidayat-al-mujtahid"
KITAB = "كتاب الفرائض"


def corpus(anchors: list[tuple[str, str, int]]) -> Corpus:
    """مدوّنةٌ صغيرة: لكل (مقتطف، مسألة، صفحة) قولٌ ودعوى وموضع."""
    c = Corpus()

    def put(t, e):
        c.entities[e["id"]], c.types[e["id"]] = e, t

    for i, (excerpt, mid, page) in enumerate(anchors):
        put("Masala", {"id": mid, "bab_id": "bab:faraid", "status": "active", "variables": []})
        put("Locus", {"id": f"loc:l{i}", "source_id": SRC, "path": [KITAB], "page": page,
                      "excerpt": excerpt, "excerpt_hash": excerpt_hash(excerpt)})
        put("Claim", {"id": f"claim:c{i}", "locus_ids": [f"loc:l{i}"]})
        put("Qawl", {"id": f"qawl:q{i}", "masala_id": mid, "claims": [f"claim:c{i}"]})
    return c


def seg(text: str, page: int = 10) -> dict:
    return {"path": [KITAB], "page": page, "origin": "author", "text": text}


A = "فقال مالك لا يرث القاتل"
B = "وقال الشافعي يرث الوارث"
SABAB = "وسبب اختلافهم تعارض الاثار في ذلك"


class AttributeTest(unittest.TestCase):
    def test_page_with_two_masail_is_linked_only_by_position(self):
        text = normalize(f"{A} {SABAB}. واختلفوا في الجد {B}")
        mid, why = sabab.attribute(text, text.find("وسبب"), [(A, "masala:a"), (B, "masala:b")])
        self.assertEqual("masala:a", mid, why)

    def test_opener_between_aqwal_and_sabab_is_skipped(self):
        """صفحةٌ بمسألتين: بين قول الأولى والسبب «واختلفوا» ⇐ قد يكون سببَ مسألةٍ لم تُستخرج."""
        text = normalize(f"{A} واختلفوا في الجد هل يحجب {SABAB}. {B}")
        mid, why = sabab.attribute(text, text.find("وسبب"), [(A, "masala:a"), (B, "masala:b")])
        self.assertIsNone(mid)
        self.assertIn("فاتح", why)

    def test_sabab_before_any_qawl_is_skipped(self):
        text = normalize(f"{SABAB}. {A} {B}")
        mid, why = sabab.attribute(text, 0, [(A, "masala:a"), (B, "masala:b")])
        self.assertIsNone(mid)

    def test_shared_nearest_excerpt_is_ambiguous(self):
        text = normalize(f"{A} {SABAB}")
        mid, why = sabab.attribute(text, text.find("وسبب"), [(A, "masala:a"), (A, "masala:b")])
        self.assertIsNone(mid)
        self.assertIn("مسألتين", why)

    def test_midargument_ijma_is_not_an_opener(self):
        """«وقد أجمعوا» في أثناء الحِجاج من المسألة نفسها، لا فاتحٌ لغيرها."""
        text = normalize(f"{A} وقد اجمعوا علي انه مثل الاب {SABAB}")
        mid, _ = sabab.attribute(text, text.find("وسبب"), [(A, "masala:a")])
        self.assertEqual("masala:a", mid)


class HarvestTest(unittest.TestCase):
    def test_harvest_links_and_skips_general_statement(self):
        segs = [seg(f"{A} {SABAB}. واختلفوا في الجد {B} فسبب الاختلاف في اكثر مسايل الفرايض تعارض المقاييس")]
        rows, st = sabab.harvest("faraid", corpus([(A, "masala:faraid.a", 10), (B, "masala:faraid.b", 10)]), segs)
        sab = [r for r in rows if r["entity"] == "Sabab"]
        self.assertEqual(1, len(sab))
        self.assertEqual({"entity": "Sabab", "id": "sabab:faraid.a", "masala_id": "masala:faraid.a",
                          "type": "taarud_adilla", "claims": sab[0]["claims"]}, sab[0])
        self.assertEqual(1, sum(st["skipped"].values()))
        claim = next(r for r in rows if r["entity"] == "Claim")
        self.assertEqual("sabab", claim["kind"])
        self.assertEqual("R0", claim["trust"], "⛔ بلا نموذجين متّفقين لا تُعلَن فوق R0 (TRUST_MODEL)")
        self.assertTrue(claim["extractor"]["model"].startswith("deterministic:"))
        loc = next(r for r in rows if r["entity"] == "Locus")
        self.assertIn(loc["excerpt"], normalize(segs[0]["text"]))

    def test_other_page_is_not_used(self):
        """مقتطفُ القول في صفحةٍ أخرى لا يُرسي سبباً في هذه."""
        segs = [seg(f"{A} {SABAB}", page=11)]
        rows, st = sabab.harvest("faraid", corpus([(A, "masala:faraid.a", 10)]), segs)
        self.assertEqual([], rows)

    def test_non_verbatim_excerpt_is_rejected(self):
        s = seg(f"{A} {SABAB}")
        self.assertIsNotNone(sabab.locus_rows(SRC, s, normalize(SABAB), [s]))
        self.assertIsNone(sabab.locus_rows(SRC, s, "وسبب اختلافهم تعارض القياس والاثر", [s]),
                          "مقتطفٌ ليس في نصّ المخزن حرفياً يُرفض (INV-01)")
        added = dict(s, origin="modern_addition")
        self.assertIsNone(sabab.locus_rows(SRC, added, normalize(SABAB), [added]),
                          "ولا يُقبل من إضافةٍ حديثة (D-014)")


class ClassifyTest(unittest.TestCase):
    def test_types(self):
        cases = {
            "تعارض القياس والنظر في الترجيح": "taarud_adilla",
            "معارضه اصل الشرع في هذا المعني للنظر المصلحي": "taarud_adilla",
            "معارضه القياس للاثر": "taarud_qiyas_khabar",
            "تردد المفهوم في قوله تعالي": "mafhum",
            "معارضه دليل الخطاب": "mafhum",
            "اشتراك اسم القرء": "ishtirak_lafzi",
            "الاشتراك الذي في حرف من": "ishtirak_lafzi",
            "معارضه عموم الكتاب للسنه": "umum_khusus",
            "اختلافهم في تصحيح الاثر الوارد في ذلك": "thubut_khabar",
            "هل يحمل المطلق علي المقيد": "itlaq_taqyid",
            "هل هو ناسخ او منسوخ": "naskh",
            "هل اللفظ فيه مجاز": "haqiqa_majaz",
            "من اقرب نسبا واقوي تعصيبا": "other",
        }
        for text, want in cases.items():
            self.assertEqual(want, sabab.classify(text), text)

    def test_two_specific_types_are_not_guessed(self):
        self.assertEqual("other", sabab.classify("تعارض العموم والمفهوم"))

    def test_adjective_is_not_a_type(self):
        """«الماء المطلق» و«في الحقيقة» ليسا مسألتي الإطلاق والمجاز."""
        self.assertEqual("other", sabab.classify("انه لا يتناوله اسم الماء المطلق"))
        self.assertEqual("other", sabab.classify("هو في الحقيقه راجع الي النظر"))

    def test_type_reads_the_head_not_the_argument(self):
        self.assertEqual("taarud_adilla", sabab.classify("تعارض الاثار فمن لم ير ذلك احتج بعموم الحديث"))


class IdempotenceTest(unittest.TestCase):
    def test_merge_keeps_old_ids_and_adds_nothing_twice(self):
        row = {"entity": "Sabab", "id": "sabab:x", "masala_id": "masala:x", "type": "other", "claims": []}
        old = {"entity": "Sabab", "id": "sabab:old", "masala_id": "masala:y", "type": "other", "claims": []}
        once, added, _ = sabab.merge([], [row])
        twice, added2, _ = sabab.merge(once, [row])
        self.assertEqual((1, 0), (added, added2))
        self.assertEqual(once, twice)
        kept, _, stale = sabab.merge([old], [row])
        self.assertIn(old, kept, "⛔ معرّفٌ كُتب لا يُمحى (INV-08)")
        self.assertEqual(1, stale)

    def test_real_corpus_rerun_writes_nothing(self):
        """على المدوّنة الحقيقية: الملفّ المودَع هو ناتجُ الأداة بايتاً ببايت."""
        from fiqhlab_factory.claims import ROOT
        out = ROOT / "claims" / "faraid" / "bidayat_al_mujtahid.sabab.jsonl"
        if not out.exists():
            self.skipTest("لم يُحصد بعد")
        st = sabab.run("faraid", dry_run=True)
        self.assertFalse(st["changed"])
        self.assertEqual(0, st["added"])


if __name__ == "__main__":
    unittest.main()
