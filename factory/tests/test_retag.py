"""إعادةُ وسم «الشرح الكبير» الموسوم متناً للمغني (D-014) — الأداة والحارس والأثر المتتابع.

⛔ قِيس 2026-09-30: في 83 صفحةً من طبعة «المغني والشرح الكبير» دخل نصُّ الشرح (تحت الخطّ الفاصل)
المخزنَ موسوماً `author`، فتحقّق مقتطفُه من «متن المغني» ونُسبت إليه 151 دعوى نشطة. كلُّ اختبارٍ هنا
يصف وجهاً من العطب أو من علاجه.
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import extract, retag, trust
from fiqhlab_factory.claims import Corpus, load
from fiqhlab_factory.trust import excerpt_hash, guard

KITAB = ["كتاب الفرائض"]
MUGHNI = "قال ابن قدامة ولا يرث القاتل شيئا من المال وبه قال مالك والاوزاعي"
SHARH = "سهم ولكل ابن عم مفرد سهمان وقال في الشرح يرث القاتل خطا من المال دون الدية"
SHARH2 = "مسألة وإذا اجتمع ذو فرض وعصبة بدئ بذي الفرض فأخذ فرضه"


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def seg(text, origin="author", page=5, leaf=9, path=KITAB):
    return {"path": list(path), "page": page, "leaf": leaf, "origin": origin, "text": text}


# الصفحةُ كما قرأتها الآلة: المتنُ والشرحُ في مقطعٍ واحد، ثم مقطعُ شرحٍ آخر بعد «عنوان» — كلُّه author
BROKEN = [seg(MUGHNI + "\n" + SHARH), seg(SHARH2, path=KITAB + ["مسألة"]), seg("متن الصفحة التالية", page=6, leaf=10)]
ROW = {"store": "bk", "page": 5, "leaf": 9, "anchor": "سهم ولكل ابن عم مفرد", "before": "وبه قال مالك والاوزاعي",
       "origin": "other_work", "why": "اختبار"}


class RetagStore(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.store = self.dir / "store"
        self.log = self.dir / "qa" / "store_retag_log.jsonl"
        _write(self.store / "bk.jsonl", BROKEN)

    def test_splits_at_the_anchor_and_retags_the_rest_of_the_page(self):
        changes = retag.apply([ROW], store_dir=self.store, log=self.log, stamp="2026-09-30")
        got = _jsonl(self.store / "bk.jsonl")
        self.assertEqual([("author", MUGHNI), ("other_work", SHARH), ("other_work", SHARH2)],
                         [(s["origin"], s["text"]) for s in got[:3]])
        self.assertEqual(("author", 6), (got[3]["origin"], got[3]["page"]), "مُسّت صفحةٌ ليست في المواصفة")
        # ⛔ المسارُ والصفحةُ والورقةُ لا تُمسّ: المواضعُ القائمة تطابق بها
        self.assertEqual([KITAB, KITAB, KITAB + ["مسألة"]], [s["path"] for s in got[:3]])
        self.assertEqual({(5, 9)}, {(s["page"], s["leaf"]) for s in got[:3]})
        self.assertEqual(1, len(changes))
        self.assertTrue(changes[0]["split"])
        self.assertEqual(["retag"], [r["op"] for r in _jsonl(self.log)])

    def test_second_run_changes_nothing(self):
        retag.apply([ROW], store_dir=self.store, log=self.log)
        before, log = (self.store / "bk.jsonl").read_bytes(), self.log.read_bytes()
        self.assertEqual([], retag.apply([ROW], store_dir=self.store, log=self.log))
        self.assertEqual(before, (self.store / "bk.jsonl").read_bytes())
        self.assertEqual(log, self.log.read_bytes(), "السجلّ الإلحاقيّ كُتب لتشغيلٍ بلا أثر")

    def test_all_or_nothing(self):
        bad = dict(ROW, page=6, leaf=10, anchor="نص لا وجود له في الصفحة")
        before = (self.store / "bk.jsonl").read_bytes()
        with self.assertRaises(SystemExit):
            retag.apply([ROW, bad], store_dir=self.store, log=self.log)
        self.assertEqual(before, (self.store / "bk.jsonl").read_bytes(), "كُتب بعضُ المواصفة ومرسى آخر مفقود")
        self.assertFalse(self.log.exists())

    def test_cut_in_the_wrong_place_is_refused(self):
        with self.assertRaises(SystemExit):
            retag.apply([dict(ROW, before="كلامٌ ليس فوق الخطّ")], store_dir=self.store, log=None)

    def test_ambiguous_anchor_is_refused(self):
        _write(self.store / "bk.jsonl", [seg(MUGHNI + "\n" + SHARH + "\n" + SHARH)])
        with self.assertRaises(SystemExit):
            retag.apply([ROW], store_dir=self.store, log=None)

    def test_anchor_at_segment_start_retags_without_splitting(self):
        _write(self.store / "bk.jsonl", [seg(MUGHNI), seg(SHARH), seg(SHARH2)])
        changes = retag.apply([ROW], store_dir=self.store, log=None)
        self.assertFalse(changes[0]["split"])
        self.assertEqual(["author", "other_work", "other_work"], [s["origin"] for s in _jsonl(self.store / "bk.jsonl")])

    def test_restore_whole_segment_to_author(self):
        """D-283: كلامُ المؤلّف موسومٌ `modern_addition` (وسمُ الخرشي المقلوب) يعود `author` مقطعاً كاملاً بمرساه وآخره."""
        _write(self.store / "bk.jsonl", [seg(MUGHNI, origin="other_work"), seg(SHARH, origin="modern_addition"),
                                         seg(SHARH2, origin="modern_addition")])
        row = {"store": "bk", "page": 5, "leaf": 9, "anchor": "سهم ولكل ابن عم", "last": "دون الدية",
               "origin": "author", "from": "modern_addition", "why": "اختبار"}
        changes = retag.apply([row], store_dir=self.store, log=None)
        self.assertTrue(changes[0]["restored"])
        got = _jsonl(self.store / "bk.jsonl")
        self.assertEqual(["other_work", "author", "modern_addition"], [s["origin"] for s in got])
        self.assertEqual([MUGHNI, SHARH, SHARH2], [s["text"] for s in got], "لا قسمةَ في الاتجاه المعاكس")
        self.assertEqual([], retag.apply([row], store_dir=self.store, log=None), "التشغيلُ الثاني بلا أثر")
        # ⛔ آخرٌ لا يطابق، أو صفٌّ بلا `from`/`last` ⇐ لا يُكتب شيء
        _write(self.store / "bk.jsonl", [seg(SHARH, origin="modern_addition")])
        for bad in (dict(row, last="ليس آخره"), {k: v for k, v in row.items() if k != "from"},
                    {k: v for k, v in row.items() if k != "last"}):
            with self.assertRaises(SystemExit):
                retag.apply([bad], store_dir=self.store, log=None)
        self.assertEqual("modern_addition", _jsonl(self.store / "bk.jsonl")[0]["origin"])

    def test_restore_head_and_keep_glued_hashiya_tail(self):
        """D-289: مقطعٌ قرأته الآلةُ شرحاً ثم حاشيةً بلا فاصل ⇐ `split` يعيد رأسَه وحده إلى المؤلّف، والذيلُ على وسمه."""
        tail = "(قوله يرث القاتل) أى من المال"
        _write(self.store / "bk.jsonl", [seg(MUGHNI), seg(SHARH + " " + tail, origin="modern_addition")])
        row = {"store": "bk", "page": 5, "leaf": 9, "anchor": "سهم ولكل ابن عم", "last": "دون الدية", "split": True,
               "origin": "author", "from": "modern_addition", "why": "اختبار"}
        changes = retag.apply([row], store_dir=self.store, log=None)
        self.assertTrue(changes[0]["split"] and changes[0]["restored"])
        got = _jsonl(self.store / "bk.jsonl")
        self.assertEqual([(MUGHNI, "author"), (SHARH, "author"), (tail, "modern_addition")],
                         [(s["text"], s["origin"]) for s in got])
        self.assertEqual([], retag.apply([row], store_dir=self.store, log=None), "التشغيلُ الثاني بلا أثر")
        self.assertEqual([], retag.shape_errors(store_dir=self.store, books=self.dir / "none.json", spec=[row]))
        # آخرٌ ملتبسٌ أو هو آخرُ المقطع ⇐ لا يُكتب شيء
        _write(self.store / "bk.jsonl", [seg(SHARH + " دون الدية " + tail, origin="modern_addition")])
        with self.assertRaises(SystemExit):
            retag.apply([row], store_dir=self.store, log=None)
        _write(self.store / "bk.jsonl", [seg(SHARH, origin="modern_addition")])
        with self.assertRaises(SystemExit):
            retag.apply([row], store_dir=self.store, log=None)


def _corpus(statuses: list[str]) -> Corpus:
    """مصدرٌ واحدٌ وموضعٌ في الشرح، ودعاوى عليه بالحالات المعطاة."""
    c = Corpus()

    def put(t, e):
        c.entities[e["id"]], c.types[e["id"]] = e, t
    put("Source", {"id": "src:bk", "title": "المغني", "author": "ابن قدامة", "role": ["comparative"], "edition": "ط",
                   "text_origin": "author", "license": "public-domain", "shippable_text": True})
    ex = "يرث القاتل خطا من المال دون الدية"
    put("Locus", {"id": "loc:x", "source_id": "src:bk", "path": KITAB, "page": 5, "excerpt": ex,
                  "excerpt_hash": excerpt_hash(ex)})
    for i, st in enumerate(statuses):
        put("Claim", {"id": f"claim:{i}", "kind": "ruling", "subject_ref": "qawl:q", "status": st,
                      "locus_ids": ["loc:x"], "verifier": {"agree": True}})
    return c


class GuardCatchesSharhAsAuthor(unittest.TestCase):
    """⛔ طفرة: وسمُ الصفحة الصحيح يُسقط الدعوى الحيّة؛ وتقاعدُها وحده يُعيد الحارسَ أخضر."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.store = Path(tmp.name)

    def test_mutation(self):
        _write(self.store / "bk.jsonl", BROKEN)
        self.assertEqual([], guard(_corpus(["active"]), self.store), "الحارس أحمر قبل الطفرة: الاختبار لا يقيس شيئاً")
        retag.apply([ROW], store_dir=self.store, log=None)          # الطفرة: الشرحُ يُعرف شرحاً
        errs = guard(_corpus(["active"]), self.store)
        self.assertEqual(1, len(errs), "دعوى نشطةٌ مقتطفُها من الشرح الكبير مرّت على حارس الثقة")
        self.assertIn("other_work", errs[0])
        self.assertIn("D-014", errs[0])
        self.assertEqual([], guard(_corpus(["retired"]), self.store), "موضعُ دعوى متقاعدة يُبقي الحارسَ أحمر أبداً")
        self.assertEqual(1, len(guard(_corpus(["retired", "disputed"]), self.store)),
                         "دعوى حيّةٌ على الموضع نفسه أُعفيت لأنّ أختها متقاعدة")

    def test_excerpt_also_in_the_authors_text_still_verifies(self):
        # الشرحُ ينقل المغني حرفاً كثيراً: وجودُ المقتطف في متن الصفحة نفسها يكفي
        _write(self.store / "bk.jsonl", [seg(MUGHNI + " يرث القاتل خطا من المال دون الدية"), seg(SHARH, "other_work")])
        self.assertEqual([], guard(_corpus(["active"]), self.store))


class ShapeGuard(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.books = self.dir / "books.json"
        self.books.write_text(json.dumps({"books": [{"source_id": "src:bk", "store": "bk", "layout": "top-bottom"}]}),
                              encoding="utf-8")

    def errs(self, segs, spec=()):
        _write(self.dir / "bk.jsonl", segs)
        return retag.shape_errors(self.dir, self.books, spec=list(spec))

    def test_page_of_two_books_without_the_lower_one(self):
        self.assertEqual(1, len(self.errs([seg(MUGHNI + SHARH)])))
        # تذييلُ الصفحة وحده ليس «الكتاب الأسفل» (ص60 وص118 وص169 وص193 كانت هكذا)
        self.assertEqual(1, len(self.errs([seg(MUGHNI + SHARH), seg("( المغني والشرح الكبير ) (٩)", "other_work")])))
        self.assertEqual([], self.errs([seg(MUGHNI), seg(SHARH + SHARH2 + SHARH, "other_work")]))

    def test_margin_layout_is_not_checked(self):
        self.books.write_text(json.dumps({"books": [{"source_id": "src:bk", "store": "bk", "layout": "margin"}]}),
                              encoding="utf-8")
        self.assertEqual([], self.errs([seg(MUGHNI)]))

    def test_regressed_spec_page(self):
        good = [seg(MUGHNI), seg(SHARH + SHARH2 + SHARH, "other_work")]
        self.assertEqual([], self.errs(good, [ROW]))
        reingested = [seg(MUGHNI + "\n" + SHARH + SHARH2), seg("ذيل الصفحة " * 20, "other_work")]
        errs = self.errs(reingested, [ROW])
        self.assertTrue(errs and "retag" in errs[0], "إعادةُ إدخالٍ أعادت الشرحَ متناً ومرّت")


class CascadeRetiresWhatTheSharhCarried(unittest.TestCase):
    """من الاستخراج إلى التقاعد: دعوى على مقتطفٍ من الشرح ⇐ تُقاعَد بسببها، ويخرج قولُها، ويعود الحارس أخضر."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.store = self.root / "store"
        _write(self.store / "bk.jsonl", BROKEN)
        _write(self.root / "claims" / "common" / "sources.jsonl", [
            {"entity": "Source", "id": "src:bk", "title": "المغني", "author": "ابن قدامة", "role": ["comparative"],
             "edition": "ط", "text_origin": "author", "license": "public-domain", "shippable_text": True}])
        _write(self.root / "claims" / "q" / "bab.jsonl", [
            {"entity": "Bab", "id": "bab:q", "name_key": "text:bab.q"},
            {"entity": "Text", "id": "text:bab.q.ar", "key": "text:bab.q", "owner_ref": "bab:q", "kind": "name",
             "lang": "ar", "level": "student", "body": "باب", "provenance": "human", "source_lang": "ar"}])
        aqwal = [{"madhhab": "maliki", "hukm": "THABIT", "page": 5, "excerpt": "يرث القاتل خطا من المال دون الدية",
                  "conditions": {"const": True}},
                 {"madhhab": "hanbali", "hukm": "MUNTAFI", "page": 5, "excerpt": "ولا يرث القاتل شيئا من المال",
                  "conditions": {"const": True}}]

        class Ext:
            def ask(self, prompt, tag=""):
                return {"masail": [{"key": "qatil", "question_ar": "هل يرث القاتل؟", "variables": [],
                                    "aqwal": aqwal}]}, "fake"

        class Ver:
            def ask(self, prompt, tag=""):
                return {"agree": True}, "v"
        clients = iter([Ext(), Ver()])
        segs = _jsonl(self.store / "bk.jsonl")
        with mock.patch.object(extract, "ROOT", self.root), mock.patch.object(extract, "load_store", lambda sid: segs), \
                mock.patch.object(extract, "Client", lambda models, **kw: next(clients)):
            extract.run("q", "src:bk", "كتاب الفرائض")
        self.base = self.root / "claims"
        c = load(self.base)
        self.assertEqual([], c.errors)
        self.assertEqual([], guard(c, self.store), "المدوّنة الاصطناعية ليست خضراء قبل إعادة الوسم")

    def test_end_to_end(self):
        retag.apply([ROW], store_dir=self.store, log=None)
        self.assertTrue(guard(load(self.base), self.store), "الشرحُ صار شرحاً ولم يُمسك الحارسُ دعواه")
        hits = retag.affected(self.base, self.store, [ROW])
        self.assertEqual(["qawl:q.b5.qatil.maliki"], [h["qawl"] for h in hits], "مُسّت دعوى متنِ المؤلف أو فاتت دعوى الشرح")
        self.assertEqual(retag.REASON_SHARH, hits[0]["why"])
        log = self.root / "qa" / "log.jsonl"
        stats = retag.retire(hits, self.base, pack="q", log=log, stamp="2026-09-30", store_dir=self.store)
        self.assertEqual((1, ["qawl:q.b5.qatil.maliki"]), (stats["retired"], stats["qawls_emptied"]))
        c = load(self.base)
        self.assertEqual([], c.errors)
        k = c.entities[hits[0]["claim"]]
        self.assertEqual("retired", k["status"])
        self.assertIn("الشرح الكبير", k["history"][-1])
        self.assertEqual([], guard(c, self.store), "بعد التقاعد بقي الحارس أحمر")
        rows = [r for t in c.of("DecisionTable") for r in t.get("rows", [])]
        self.assertNotIn("qawl:q.b5.qatil.maliki", [r.get("qawl_id") for r in rows], "بقي صفُّ قولٍ لا دعوى حيّة له")
        ok = trust.verified_loci(c, self.store)
        self.assertEqual("R0", trust.compute_rank(c, c.entities["qawl:q.b5.qatil.maliki"], ok))
        self.assertNotEqual("R0", trust.compute_rank(c, c.entities["qawl:q.b5.qatil.hanbali"], ok),
                         "سقط قولُ متن المؤلف مع قول الشرح")
        self.assertEqual(["retire_claim"], [r["op"] for r in _jsonl(log)])
        # معادٌ بلا أثر
        self.assertEqual(0, retag.retire(retag.affected(self.base, self.store, [ROW]), self.base, pack="q",
                                         log=log, store_dir=self.store)["retired"])
        self.assertEqual(1, len(_jsonl(log)))

    def test_modern_addition_page_retires_with_its_own_reason(self):
        """صفحةٌ وُسمت `modern_addition` (نصٌّ مولَّدٌ على ورقةٍ بيضاء، D-273): سببُ التقاعد سببُ صفّها لا «الشرح الكبير»."""
        row = {"store": "bk", "page": 5, "leaf": 9, "anchor": MUGHNI[:20], "origin": "modern_addition",
               "why": "ورقةٌ بيضاء في الصورة"}
        retag.apply([row], store_dir=self.store, log=None)
        hits = retag.affected(self.base, self.store, [row])
        self.assertEqual(2, len(hits))
        for h in hits:
            self.assertTrue(h["why"].startswith(retag.REASON_MODERN))
            self.assertIn("ورقةٌ بيضاء في الصورة", h["why"])
            self.assertNotIn("الشرح الكبير", h["why"])


if __name__ == "__main__":
    unittest.main()
