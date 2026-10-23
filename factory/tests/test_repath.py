"""تتمّةُ القوس ليست عنواناً (2026-10-23، ص7 من الشرح الكبير) — القاعدةُ في `ingest` وإعادةُ المسارات `repath`.

⛔ العيب: «(وللأب ثلاثة أحوال حال يرث فيها بالفرض المجرد وهي مع ذكور» ثم سطرُ التتمّة «الولد أو ولد الابن
ويرث السدس والباقي للابن ومن معه )» — عدّه `ingest.heading` عنواناً مؤطّراً، فانبتر المقطعُ عند «ذكور»
وسقط سطرُ التتمّة من النصّ وصار `path` لكلّ ما بعده. وقيس المخزنُ كلُّه: 33 عنواناً زائفاً في المغني
(ومعه الشرحُ المشتقّ) و2 في بداية المجتهد.
"""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import repath
from fiqhlab_factory.ingest import continues_quote, segments
from fiqhlab_factory.trust import excerpt_hash, load_store, verify_locus

STORE = Path(__file__).resolve().parents[1] / "store"
FALSE = "الولد أو ولد الابن ويرث السدس والباقي للابن ومن معه"


def _page(leaf: int, body: str, label: str | None = None) -> dict:
    return {"leaf": leaf, "page_label": label or str(leaf), "body": body}


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


class RuleTest(unittest.TestCase):
    P7 = ("*( باب ميراث الأب )*\n"
          "(فصل) قال رضي الله عنه ( وللأب ثلاثة أحوال حال يرث فيها بالفرض المجرد وهي مع ذكور\n"
          f"{FALSE} )\n"
          "لا نعلم في هذا خلافا")

    def test_p7_continuation_is_text_not_heading(self):
        segs = segments([_page(11, self.P7)])
        self.assertEqual(1, len(segs), "المقطعُ انبتر عند «ذكور»")
        self.assertEqual(["مقدمة", "باب ميراث الأب"], segs[0]["path"])
        self.assertIn(f"وهي مع ذكور\n{FALSE} )", segs[0]["text"], "سطرُ التتمّة سقط من النصّ")

    def test_old_rule_reproduces_the_defect(self):
        """`quote_guard=False` هو سلوكُ ما قبل الإصلاح — يستعمله `repath` ليتحقّق من الوصفة."""
        segs = segments([_page(11, self.P7)], quote_guard=False)
        self.assertEqual([["مقدمة", "باب ميراث الأب"], ["مقدمة", FALSE]], [s["path"] for s in segs])
        self.assertTrue(segs[0]["text"].endswith("وهي مع ذكور"))

    def test_quote_spans_pages(self):
        """التتمّةُ أوّلَ الصفحة التالية (بعد رأسها المتوازن) تبقى نصّاً — المغني ص86 (الورقة 90)."""
        pages = [_page(89, "*( باب ذوي الأرحام )*\nوعن أحمد رحمه الله رواية أخرى ( انه جعلها بمنزلة العم وكل ذي رحم لم"),
                 _page(90, "مذهب أبي عبد الله في توريث ذوي الأرحام مذهب أهل التنزيل ( المغني والشرح الكبير )\nيسم له فريضة فهو على هذا النحو )\nوبعدُ")]
        self.assertEqual({("مقدمة", "باب ذوي الأرحام")}, {tuple(s["path"]) for s in segments(pages)})

    def test_real_headings_stay(self):
        # عنوانٌ تامٌّ بعد جملةٍ تامّة وإن بقي قبله قوسٌ مفتوحٌ من خطأ قراءة (بداية المجتهد ص380)
        self.assertFalse(continues_quote("الباب الرابع )", "او غير مقتل .", 1))
        # فاتحةُ مسألةٍ سقط قوسُ فتحها (المغني الورقة 62)
        self.assertFalse(continues_quote("مسئلة ) قال ( والجدة ترث وابنها حي )", "أكثر من ثلاث", 1))
        # لا قوسَ مفتوحاً قبلها
        self.assertFalse(continues_quote("الباب الاول )", "في الصلاة ،", 0))
        # أوّلُ قوسٍ فيها فتحٌ لا إغلاق
        self.assertFalse(continues_quote("( القول في الجد )", "فقال", 1))
        self.assertTrue(continues_quote(f"{FALSE} )", "وهي مع ذكور", 1))
        segs = segments([_page(1, "كتاب الفرائض\n*( القول في الجد )*\nواختلف أهل العلم في الجد مع الإخوة فقال بعضهم ( يقاسمهم الجد ما كانت\n"
                                   "المقاسمة خيرا له )\n"
                                   "تمّ الكلام .\nالباب الرابع )\nنصّ الباب")])
        self.assertEqual([["كتاب الفرائض", "القول في الجد"], ["كتاب الفرائض", "الباب الرابع"]],
                         [s["path"] for s in segs])


class RealStoreTest(unittest.TestCase):
    def test_sharh_p7_segment_is_whole(self):
        p7 = [s for s in load_store("src:al-sharh-al-kabir") if s["page"] == 7]
        self.assertEqual(1, len(p7), "مقطعُ الشرح في ص7 منقسمٌ بعنوانٍ زائف")
        self.assertIn(f"وهي مع ذكور\n{FALSE} )", p7[0]["text"])
        self.assertNotIn(FALSE, p7[0]["path"][-1])

    def test_no_false_heading_left_in_any_store(self):
        for name in ("al-mughni", "al-sharh-al-kabir", "bidayat-al-mujtahid", "al-mughni-supp"):
            paths = {s["path"][-1] for s in load_store(f"src:{name}")}
            for bad in (FALSE, "وما بقي فللخال", "رحيماً) فذكر ذلك للنبي عليه الصلاة والسلام فلم يعنف"):
                self.assertNotIn(bad, paths, f"{name}: «{bad}» ما زال عنواناً")

    def test_guard_is_green_on_the_real_store(self):
        self.assertEqual([], repath.check())


class RepathTest(unittest.TestCase):
    """الأداةُ على مخزنٍ مصغّر: الوصفةُ القديمة تعيد المخزن، والجديدُ يُكتب، والمواضعُ تنتقل بمعرّفاتها."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.store, self.claims, self.golden = d / "store", d / "claims", d / "golden.jsonl"
        _write(self.store / "raw" / "x_0.jsonl", [_page(11, RuleTest.P7, "7"), _page(12, "ويرث بالتعصيب المجرد", "8")])
        old = segments([_page(11, RuleTest.P7, "7"), _page(12, "ويرث بالتعصيب المجرد", "8")], quote_guard=False)
        _write(self.store / "x.jsonl", old)
        self.excerpt = "لا نعلم في هذا خلافا"
        self.loc = {"entity": "Locus", "id": "loc:aaaaaaaaaaaaaaaa", "source_id": "src:x",
                    "path": ["مقدمة", FALSE], "page": 7, "excerpt": self.excerpt,
                    "excerpt_hash": excerpt_hash(self.excerpt)}
        _write(self.claims / "faraid" / "x.p7.jsonl", [self.loc])
        _write(self.golden, [{"id": "g1", "locus": dict(self.loc)}])
        self.spec = Path(self.tmp.name) / "retag.jsonl"
        self.spec.write_text("", encoding="utf-8")
        self.kw = dict(store_dir=self.store, claims_dir=self.claims, golden=self.golden, retag_spec=self.spec,
                       recipes={"x": (("raw/x_*.jsonl",), "modern_addition")}, followers={})

    def tearDown(self):
        self.tmp.cleanup()

    def test_apply_moves_store_and_loci_and_is_idempotent(self):
        self.assertIsNone(verify_locus(self.loc, load_store("src:x", self.store)))
        changes = repath.apply(log=None, **self.kw)
        self.assertEqual(1, sum(c["op"] == "store" for c in changes))
        segs = load_store("src:x", self.store)
        self.assertNotIn(("مقدمة", FALSE), {tuple(s["path"]) for s in segs})
        loc = json.loads((self.claims / "faraid" / "x.p7.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(["مقدمة", "باب ميراث الأب"], loc["path"])
        self.assertEqual(self.loc["id"], loc["id"])
        self.assertEqual(self.loc["excerpt_hash"], loc["excerpt_hash"])
        self.assertIsNone(verify_locus(loc, segs))
        g = json.loads(self.golden.read_text(encoding="utf-8"))
        self.assertEqual(["مقدمة", "باب ميراث الأب"], g["locus"]["path"])
        self.assertEqual([], repath.apply(log=None, **self.kw), "التشغيلُ الثاني غيّر شيئاً")

    def test_refuses_a_store_edited_by_hand(self):
        segs = load_store("src:x", self.store)
        segs[0]["text"] += " زيادةٌ باليد"
        _write(self.store / "x.jsonl", segs)
        before = (self.store / "x.jsonl").read_text(encoding="utf-8")
        with self.assertRaises(ValueError):
            repath.apply(log=None, **self.kw)
        self.assertEqual(before, (self.store / "x.jsonl").read_text(encoding="utf-8"))

    def test_text_problem_admits_only_restored_heading_lines(self):
        old = segments([_page(11, RuleTest.P7)], quote_guard=False)
        new = segments([_page(11, RuleTest.P7)])
        self.assertIsNone(repath.text_problem(old, new))
        bad = [dict(new[0], text=new[0]["text"] + "\nسطرٌ لم يكن")]
        self.assertIsNotNone(repath.text_problem(old, bad))


if __name__ == "__main__":
    unittest.main()
