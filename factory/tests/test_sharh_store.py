"""«الشرح الكبير» مصدراً مستقلاً (D-148): المخزنُ المشتقّ، واستعادةُ الدعاوى، وقاعدةُ الأسرة في R2.

كلُّ اختبارٍ يصف شرطاً من شروط P-012 الخمسة أو خطراً منها: مخزنٌ لا يُشتقّ إلا من قرارات الوسم ولا يُحرَّر
باليد، وصفحاتٌ مشبوهةُ الحدّ لا تدخله، ودعوى تُستعاد بالمقتطف نفسه على القول نفسه والمتقاعدُ باقٍ، وشرحٌ
عيالٌ على المغني لا يُعدّ مؤلّفاً ثانياً.
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import extract, retag, sharh_store, trust
from fiqhlab_factory.claims import Corpus, load
from fiqhlab_factory.trust import compute_rank, excerpt_hash, guard

KITAB = ["كتاب الفرائض"]
MUGHNI = "قال ابن قدامة ولا يرث القاتل شيئا من المال وبه قال مالك والاوزاعي"
SHARH = "سهم ولكل ابن عم مفرد سهمان وقال في الشرح يرث القاتل خطا من المال دون الدية"
SHARH2 = "مسألة وإذا اجتمع ذو فرض وعصبة بدئ بذي الفرض فأخذ فرضه"
ROW = {"store": "al-mughni", "page": 5, "leaf": 9, "anchor": "سهم ولكل ابن عم مفرد", "before": "وبه قال مالك والاوزاعي",
       "origin": "other_work", "why": "اختبار", "store_first_other_work_line": None, "boundary_line": 3}
SOURCES = [
    {"entity": "Source", "id": "src:al-mughni", "title": "المغني", "author": "ابن قدامة المقدسي", "madhhab": "hanbali",
     "role": ["comparative", "madhhab_text"], "edition": "ط", "text_origin": "author", "license": "public-domain",
     "shippable_text": True},
    {"entity": "Source", "id": "src:al-sharh-al-kabir", "title": "الشرح الكبير", "author": "شمس الدين ابن قدامة",
     "madhhab": "hanbali", "role": ["comparative", "madhhab_text"], "edition": "ط", "text_origin": "author",
     "license": "unverified", "shippable_text": False},
    {"entity": "Source", "id": "src:bidaya", "title": "بداية المجتهد", "author": "ابن رشد", "role": ["comparative"],
     "edition": "ط", "text_origin": "author", "license": "public-domain", "shippable_text": True},
]


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _write(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def seg(text, origin="author", page=5, leaf=9, path=KITAB):
    return {"path": list(path), "page": page, "leaf": leaf, "origin": origin, "text": text}


class Fixture:
    """مخزنُ المغني وقراراتُ الوسم في مجلّدٍ مؤقّت."""

    def files(self, segs, spec, decide, reverse):
        self.store = self.root / "store"
        _write(self.store / "al-mughni.jsonl", segs)
        self.spec, self.decide, self.reverse = self.root / "spec.jsonl", self.root / "decide.json", self.root / "rev.json"
        _write(self.spec, spec)
        self.decide.write_text(json.dumps(decide), encoding="utf-8")
        self.reverse.write_text(json.dumps(reverse), encoding="utf-8")
        return {"spec_path": self.spec, "decide_path": self.decide, "reverse_path": self.reverse}


class DerivedStore(unittest.TestCase, Fixture):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        late = dict(ROW, page=7, leaf=11, anchor="شرح متأخر الحد", before="", store_first_other_work_line=9)
        mid = dict(ROW, page=8, leaf=12, anchor="شرح وسط السطر", before="")
        self.kw = self.files(
            [seg("مقدمة", "other_work", page=-4, leaf=0),
             seg(MUGHNI + "\n" + SHARH), seg(SHARH2, path=KITAB + ["مسألة"]),          # ص5: المواصفة لم تُطبَّق بعد
             seg("متن ص6 الصحيح"), seg("شرح ص6 " * 20, "other_work", page=6, leaf=10),   # ص6: «ok» في القرارات
             seg("متن ص7", page=7, leaf=11), seg("شرح متأخر الحد " * 10, "other_work", page=7, leaf=11),
             seg("متن ص8", page=8, leaf=12), seg("شرح وسط السطر " * 10, "other_work", page=8, leaf=12),
             seg("متن المغني موسوم شرحا", "other_work", page=9, leaf=13)],              # ص9: معكوسة
            [ROW, late, mid], {"9": 3, "10": "ok", "11": 9, "12": "@شرح وسط السطر", "13": "rev4"},
            [{"page": 9, "leaf": 13}])
        # ص6 في المخزن: متنٌ ثم شرح (الصفحة نفسها)
        segs = _jsonl(self.store / "al-mughni.jsonl")
        segs[3].update(page=6, leaf=10)
        _write(self.store / "al-mughni.jsonl", segs)

    def test_only_sharh_of_clean_pages_after_the_retag_decisions(self):
        got, st = sharh_store.derive(self.store, **self.kw)
        self.assertEqual([(5, SHARH), (5, SHARH2), (6, "شرح ص6 " * 20)], [(s["page"], s["text"]) for s in got],
                         "دخل المخزنَ متنٌ أو صفحةٌ مشبوهة، أو لم تُطبَّق قراراتُ الوسم قبل الاشتقاق")
        self.assertEqual({"author"}, {s["origin"] for s in got}, "نصُّ الشرح في مخزنه متنُ مؤلّفه")
        self.assertEqual([KITAB, KITAB + ["مسألة"], KITAB], [s["path"] for s in got], "تغيّر المسار فلا تطابق المواضع")
        self.assertEqual({7, 8, 9}, set(st["excluded"]))
        self.assertIn("متأخّرة", st["excluded"][7])
        self.assertIn("وسطَ السطر", st["excluded"][8])
        self.assertIn("معكوسة", st["excluded"][9])
        self.assertEqual(_jsonl(self.store / "al-mughni.jsonl")[1]["origin"], "author",
                         "الاشتقاقُ كتب في مخزن المغني (المواصفةُ تُطبَّق في الذاكرة وحدها)")

    def test_check_guards_drift_and_hand_edits(self):
        self.assertTrue(sharh_store.check(self.store, **self.kw), "مخزنٌ غائبٌ مرّ على الحارس")
        sharh_store.build(self.store, **self.kw)
        self.assertEqual([], sharh_store.check(self.store, **self.kw))
        f = self.store / "al-sharh-al-kabir.jsonl"
        f.write_text(f.read_text(encoding="utf-8").replace("سهمان", "ثلاثة أسهم"), encoding="utf-8")
        self.assertTrue(sharh_store.check(self.store, **self.kw), "تحريرٌ يدويٌّ للمخزن المشتقّ مرّ على الحارس")

    def test_dalail_rows_survive_rebuild_after_the_derived(self):
        """D-292: صفحةٌ أُدخلت من دلائل (‏`dalail` شاهدُها) تبقى بعد إعادة البناء، وما سواها في المشتقّ يُعاد اشتقاقه."""
        sharh_store.build(self.store, **self.kw)
        f = self.store / "al-sharh-al-kabir.jsonl"
        extra = dict(seg("نصّ ج6 ص432 من دلائل", page=432, leaf=None), vol=6, dalail={"book": 1153, "page": 432})
        _write(f, _jsonl(f) + [extra, seg("تحريرٌ يدويّ بلا شاهد", page=433)])
        got, st = sharh_store.derive(self.store, **self.kw)
        self.assertEqual(extra, got[-1], "سقط صفُّ دلائل من المخزن المشتقّ عند إعادة بنائه")
        self.assertNotIn("تحريرٌ يدويّ بلا شاهد", [s["text"] for s in got], "قُبل صفٌّ بلا شاهدٍ من دلائل")
        self.assertEqual(st["segments"], len(got))
        sharh_store.build(self.store, **self.kw)
        self.assertEqual([], sharh_store.check(self.store, **self.kw), "صفُّ دلائل يُسقط الحارس")

    def test_inconsistent_decisions_refuse(self):
        self.reverse.write_text(json.dumps([]), encoding="utf-8")   # القراراتُ تقول معكوسة والملفّ لا
        with self.assertRaises(ValueError):
            sharh_store.derive(self.store, **self.kw)
        self.assertTrue(sharh_store.check(self.store, **self.kw))


def _rank_corpus(madhhab: str, sources: list[str]) -> tuple[Corpus, dict]:
    c = Corpus()

    def put(t, e):
        c.entities[e["id"]], c.types[e["id"]] = e, t
    for s in SOURCES:
        put("Source", {k: v for k, v in s.items() if k != "entity"})
    claims = []
    for i, sid in enumerate(sources):
        put("Locus", {"id": f"loc:{i}", "source_id": sid, "path": KITAB, "page": 5, "excerpt": "x" * 9,
                      "excerpt_hash": excerpt_hash("x" * 9)})
        put("Claim", {"id": f"claim:{i}", "kind": "attribution", "subject_ref": "qawl:q", "statement": "s",
                      "locus_ids": [f"loc:{i}"], "trust": "R1", "status": "active", "verifier": {"models": ["v"], "agree": True}})
        claims.append(f"claim:{i}")
    q = {"id": "qawl:q", "madhhab": madhhab, "claims": claims, "trust": "R0"}
    put("Qawl", q)
    return c, q


class FamilyRule(unittest.TestCase):
    """⛔ المغني والشرح الكبير مؤلّفٌ واحد في عدّ R2 (P-012 §٥)."""

    def rank(self, madhhab, sources):
        c, q = _rank_corpus(madhhab, sources)
        return compute_rank(c, q, {f"loc:{i}": None for i in range(len(sources))})

    def test_sharh_does_not_corroborate_the_mughni(self):
        self.assertEqual("R1", self.rank("shafii", ["src:al-mughni", "src:al-sharh-al-kabir"]),
                         "الشرحُ مع المغني رفع القولَ إلى R2 — نقلٌ واحدٌ عُدّ مؤلّفَين")
        self.assertEqual("R1", self.rank("shafii", ["src:al-sharh-al-kabir"]))
        self.assertEqual("R2", self.rank("shafii", ["src:al-sharh-al-kabir", "src:bidaya"]),
                         "قاعدةُ الأسرة أسقطت تعاضداً حقيقياً بمؤلّفٍ آخر")
        self.assertEqual("R3", self.rank("hanbali", ["src:al-sharh-al-kabir"]), "الشرحُ كتابُ مذهبٍ حنبليّ")

    def test_mutation_without_the_rule_inflates_to_r2(self):
        with mock.patch.object(trust, "AUTHOR_FAMILY", {}):
            self.assertEqual("R2", self.rank("shafii", ["src:al-mughni", "src:al-sharh-al-kabir"]),
                             "الطفرةُ (حذفُ القاعدة) لم تغيّر شيئاً: الاختبارُ لا يقيس القاعدة")
        self.assertEqual("R1", self.rank("shafii", ["src:al-mughni", "src:al-sharh-al-kabir"]))


class RestoreEndToEnd(unittest.TestCase, Fixture):
    """استخراجٌ ← إعادةُ وسم ← تقاعد ← اشتقاقُ الشرح ← استعادة: الدعوى تعود على القول نفسه بمصدرها الصحيح."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        late = dict(ROW, page=6, leaf=10, anchor="شرح متأخر الحد", before="من المسلمين", store_first_other_work_line=9)
        self.kw = self.files([seg(MUGHNI + "\n" + SHARH), seg(SHARH2, path=KITAB + ["مسألة"]),
                              seg("متن ص6 ولا يرث المرتد احدا من المسلمين\nشرح متأخر الحد وقال الشافعي يرث المرتد قريبه المسلم",
                                  page=6, leaf=10),
                              seg("ذيل الشرح " * 20, "other_work", page=6, leaf=10)],
                             [ROW, late], {"9": 3, "10": 9}, [])
        _write(self.root / "claims" / "common" / "sources.jsonl", SOURCES[:2])
        _write(self.root / "claims" / "q" / "bab.jsonl", [
            {"entity": "Bab", "id": "bab:q", "name_key": "text:bab.q"},
            {"entity": "Text", "id": "text:bab.q.ar", "key": "text:bab.q", "owner_ref": "bab:q", "kind": "name",
             "lang": "ar", "level": "student", "body": "باب", "provenance": "human", "source_lang": "ar"}])
        aqwal = [{"madhhab": "maliki", "hukm": "THABIT", "page": 5, "excerpt": "يرث القاتل خطا من المال دون الدية",
                  "conditions": {"const": True}},
                 {"madhhab": "hanbali", "hukm": "MUNTAFI", "page": 5, "excerpt": "ولا يرث القاتل شيئا من المال",
                  "conditions": {"const": True}},
                 {"madhhab": "shafii", "hukm": "THABIT", "page": 6, "excerpt": "وقال الشافعي يرث المرتد قريبه المسلم",
                  "conditions": {"const": True}}]

        class Ext:
            def ask(self, prompt, tag=""):
                return {"masail": [{"key": "qatil", "question_ar": "هل يرث القاتل؟", "variables": [],
                                    "aqwal": aqwal}]}, "fake"

        class Ver:
            def ask(self, prompt, tag=""):
                return {"agree": True}, "v"
        clients = iter([Ext(), Ver()])
        segs = _jsonl(self.store / "al-mughni.jsonl")
        with mock.patch.object(extract, "ROOT", self.root), mock.patch.object(extract, "load_store", lambda sid: segs), \
                mock.patch.object(extract, "Client", lambda models, **kw: next(clients)):
            extract.run("q", "src:al-mughni", "كتاب الفرائض")
        self.base = self.root / "claims"
        spec = _jsonl(self.spec)
        retag.apply(spec, store_dir=self.store, log=None)
        hits = retag.affected(self.base, self.store, spec)
        retag.retire(hits, self.base, pack="q", log=None, stamp="2026-09-30", store_dir=self.store)
        self.retired = {h["qawl"]: h["claim"] for h in hits}
        self.assertEqual({"qawl:q.b5.qatil.maliki", "qawl:q.b5.qatil.shafii"}, set(self.retired))
        with mock.patch.multiple(sharh_store, SPEC=self.spec, DECIDE=self.decide, REVERSE=self.reverse):
            sharh_store.build(self.store, **self.kw)

    def restore(self):
        return sharh_store.restore(self.base, self.store, pack="q", log=None, stamp="2026-10-22", defects={})

    def test_restores_on_the_same_qawl_with_the_same_excerpt(self):
        before = {k: dict(load(self.base).entities[k]) for k in self.retired.values()}
        st = self.restore()
        self.assertEqual(["qawl:q.b5.qatil.maliki"], [t["qawl"] for t in st["restored"]])
        self.assertEqual(["qawl:q.b5.qatil.shafii"], [t["qawl"] for t in st["left"]],
                         "استُعيدت دعوى من صفحةٍ متأخّرة الحدّ")
        c = load(self.base)
        self.assertEqual([], c.errors)
        self.assertEqual([], guard(c, self.store))
        old = c.entities[self.retired["qawl:q.b5.qatil.maliki"]]
        self.assertEqual(before[old["id"]], old, "مُسّت الدعوى المتقاعدة (INV-08)")
        q = c.entities["qawl:q.b5.qatil.maliki"]
        new = c.entities[q["claims"][-1]]
        self.assertEqual(("active", "R0", old["statement"], old["subject_ref"]),
                         (new["status"], new["trust"], new["statement"], new["subject_ref"]))
        nl, ol = c.entities[new["locus_ids"][0]], c.entities[old["locus_ids"][0]]
        self.assertEqual("src:al-sharh-al-kabir", nl["source_id"])
        self.assertEqual((ol["excerpt"], ol["excerpt_hash"], ol["page"], ol["path"]),
                         (nl["excerpt"], nl["excerpt_hash"], nl["page"], nl["path"]), "تغيّر المقتطفُ أو بصمتُه أو موضعُه")
        self.assertNotEqual(ol["id"], nl["id"])
        self.assertEqual("R1", q["trust"], "الرتبةُ لم تُحسب من الموضع الجديد")
        rows = {r["qawl_id"] for t in c.of("DecisionTable") for r in t["rows"]}
        self.assertIn(q["id"], rows, "قولٌ فوق R0 بلا صفٍّ في جدول القرار")
        self.assertEqual(0, len(self.restore()["restored"]), "الإعادةُ ليست بلا أثر")

    def test_excluded_masala_and_known_defect_are_left(self):
        st = sharh_store.restore(self.base, self.store, pack="q", log=None, defects={},
                                 exclude={"masala:q.b5.qatil": {"compound: اختبار"}})
        self.assertEqual([], st["restored"])
        st = sharh_store.restore(self.base, self.store, pack="q", log=None,
                                 defects={self.retired["qawl:q.b5.qatil.maliki"]: "حكمٌ بصريّ wrong"})
        self.assertEqual([], st["restored"])
        self.assertTrue(any("عيبٌ مسجَّل" in t["why"] for t in st["left"]))


if __name__ == "__main__":
    unittest.main()
