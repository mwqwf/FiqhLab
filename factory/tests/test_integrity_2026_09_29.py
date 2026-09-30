"""تدقيقٌ عدائيّ لصحّة المصنع (2026-09-29): كلُّ اختبارٍ هنا فشل على الشيفرة قبل إصلاحه.

الأعطابُ ثلاثةُ أصناف: ما يُفسد الحقيقة (موافقةٌ نصّيةٌ تُحسب موافقة · مقتطفٌ مطبَّعٌ يُعرض «أصلاً» ·
ترجيحٌ من غير المذهب · مقتطفٌ من كتابٍ آخر)، وما يُقفل الشحن قفلاً دائماً (ردٌّ واحدٌ يحبس الحزمة ·
قولٌ مختلفٌ فيه خارج الطابور · بندٌ يتيمٌ يحبس التدقيق)، وما يُهدر نداءً مدفوعاً (صفحةٌ نصّيةٌ تُسقط
القطعة · نقلٌ معطوبٌ يُسأل عنه إلى الأبد).

⛔ لا يُموَّه هنا الدالّةُ التي فيها العلّة (D-080): النماذجُ وحدها مستبدَلة، والبانون حقيقيّون.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import adjudicate as adj
from fiqhlab_factory import audit_visual, extract, pack, reextract, repair, review, sabab, translate
from fiqhlab_factory.arabic import literal, normalize
from fiqhlab_factory.claims import ROOT, Corpus
from fiqhlab_factory.trust import compute_rank, excerpt_hash
from tests.test_audit import pack_dir

FACTORY = Path(__file__).resolve().parents[1]
PAGE = "وقال أبو حنيفة: الصلاةُ واجبةٌ على المسافر إذا أقام في البلدة خمسةَ عشرَ يوماً"


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def _rows(verdict: dict, qid: str = "qawl:p.b5.x.hanafi", seg: dict | None = None) -> dict:
    out = extract.claim_rows(qid=qid, mid="masala:p.b5.x", madhhab="hanafi", holder="", hukm="WAJIB",
                             cond={"const": True}, excerpt=normalize("الصلاةُ واجبةٌ على المسافر إذا أقام"),
                             page=5, seg=seg or {"path": ["كتاب الصلاة"], "text": PAGE},
                             source_id="src:bk", model="m", run="r", vmodel="v", verdict=verdict)
    return {r["entity"]: r for r in out}


class TextualFalseIsNotAgreement(unittest.TestCase):
    """⛔ `bool("false")` صادق: جوابٌ نصّيٌّ «false» كان يُكتب R1 ودعواه `active`."""

    def test_claim_rows(self):
        r = _rows({"agree": "false", "condition_supported": "false"})
        self.assertEqual("R0", r["Qawl"]["trust"])
        self.assertEqual("disputed", r["Claim"]["status"])
        self.assertNotIn("DecisionTable", r)
        self.assertNotIn("condition_supported", r["Claim"]["verifier"])   # لا يُكتب قيدٌ لم يُجب عنه صراحة

    def test_real_true_still_agrees(self):
        self.assertEqual("R1", _rows({"agree": True})["Qawl"]["trust"])

    def test_sabab_judge(self):
        class V:
            def ask(self, prompt, tag=""):
                return {"agree": "false", "type_ok": "false"}, "v"
        ok, _, _ = sabab.judge(V(), title="t", excerpt="e", question="q", sabab_type="naskh", tag="x")
        self.assertFalse(ok)

    def test_back_translation(self):
        class W:
            def ask(self, prompt, tag=""):
                return {"en": "Prayer is obligatory"}, "w"

        class B:
            def ask(self, prompt, tag=""):
                return {"same": "false", "why": "قلب الحكم"}, "b"
        row, why = translate.translate_one({"id": "text:x.ar", "body": "الصلاة واجبة"}, [], W(), B())
        self.assertIsNone(row, "ترجمةٌ رفضها الفاحصُ نصّاً كُتبت في المدوّنة")


class LiteralExcerpt(unittest.TestCase):
    """⛔ المقتطف كان يُكتب **مطبَّعاً** («ابو حنيفه») ويعرضه التطبيقُ «المقتطف العربي الأصلي» (D-021)."""

    def test_literal_recovers_hamza_taa_and_harakat(self):
        self.assertEqual("أبو حنيفة: الصلاةُ", literal("ابو حنيفه: الصلاه", PAGE))
        self.assertIsNone(literal("ابو يوسف", PAGE))                     # لا تخمين

    def test_line_breaks_become_spaces_without_touching_letters(self):
        self.assertEqual("الصلاةُ واجبةٌ", literal("الصلاه واجبه", "الصلاةُ\nواجبةٌ على"))

    def test_locus_is_written_as_printed_with_the_same_hash_and_id(self):
        loc = _rows({"agree": True})["Locus"]
        self.assertEqual("الصلاةُ واجبةٌ على المسافر إذا أقام", loc["excerpt"])
        self.assertEqual(excerpt_hash(normalize(loc["excerpt"])), loc["excerpt_hash"])
        old = _rows({"agree": True}, seg={"path": ["كتاب الصلاة"]})["Locus"]   # بلا نصّ: كما كان
        self.assertEqual(old["id"], loc["id"], "تغيّر معرّفُ الموضع بتغيّر صيغة مقتطفه")


class DecisionTableScope(unittest.TestCase):
    def test_second_opinion_of_a_madhhab_gets_its_own_table(self):
        """⛔ نطاقُ `hanafi` للقول الثاني كان يصطدم بجدول الأوّل فيُسقطه الدمجُ صامتاً."""
        self.assertEqual("hanafi.2", _rows({"agree": True}, qid="qawl:p.b5.x.hanafi.2")["DecisionTable"]["source_scope"])
        self.assertEqual("hanafi", _rows({"agree": True})["DecisionTable"]["source_scope"])


class SnapPageHint(unittest.TestCase):
    def test_textual_page_hint_does_not_crash_a_paid_chunk(self):
        pages = {5: "كلام قبله " + PAGE, 6: "صفحة أخرى لا شأن لها"}
        self.assertEqual(5, extract.snap("الصلاة واجبة على المسافر", pages, "5")[0])
        self.assertEqual(5, extract.snap("الصلاة واجبة على المسافر", pages, "ص٥")[0])


class TarjihFromAnotherMadhhab(unittest.TestCase):
    def test_tarjih_book_of_another_madhhab_does_not_make_r3_plus(self):
        c = Corpus()

        def put(t, e):
            c.entities[e["id"]], c.types[e["id"]] = e, t
        put("Source", {"id": "src:h", "author": "أ", "role": ["madhhab_text"], "madhhab": "hanafi"})
        put("Source", {"id": "src:s", "author": "ب", "role": ["tarjih"], "madhhab": "shafii"})
        put("Locus", {"id": "loc:h", "source_id": "src:h"})
        put("Locus", {"id": "loc:s", "source_id": "src:s"})
        good = {"status": "active", "verifier": {"agree": True}}
        put("Claim", {"id": "claim:h", "kind": "ruling", "locus_ids": ["loc:h"], **good})
        put("Claim", {"id": "claim:s", "kind": "tarjih", "locus_ids": ["loc:s"], **good})
        q = {"id": "qawl:x.hanafi", "madhhab": "hanafi", "claims": ["claim:h", "claim:s"]}
        ok = {"loc:h": None, "loc:s": None}
        self.assertEqual("R3", compute_rank(c, q, ok), "ترجيحٌ شافعيٌّ جعل قولاً حنفياً «المعتمد»")


class ReextractStaysInTheAuthorsBook(unittest.TestCase):
    """⛔ التصفيةُ بحقل `kitab` غير الموجود كانت تعرض الشرحَ الكبير وكتباً أخرى على النموذج."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        _write(self.root / "claims" / "common" / "sources.jsonl", [
            {"entity": "Source", "id": "src:bk", "title": "المغني", "author": "ابن قدامة", "role": ["comparative"],
             "edition": "ط", "text_origin": "author", "license": "public-domain", "shippable_text": True}])
        _write(self.root / "claims" / "p" / "bk.p5.jsonl", [
            {"entity": "Masala", "id": "masala:p.b5.x", "bab_id": "bab:p", "title_key": "text:p.b5.x.title",
             "question_key": "text:p.b5.x.q", "status": "active", "variables": []}])
        self.segs = [
            {"path": ["كتاب الفرائض"], "page": 5, "origin": "author", "text": "قال ابن قدامة ولا يرث القاتل شيئا من المال"},
            {"path": ["كتاب الفرائض"], "page": 5, "origin": "other_work",
             "text": "وقال في الشرح الكبير يرث القاتل خطا من المال دون الدية"},
        ]
        self.q = self.root / "qa" / "review_queue.jsonl"
        _write(self.q, [{"why": "مقتطف غير موجود في النص (INV-01)", "qawl": "qawl:p.b5.x.hanbali",
                         "draft": {"madhhab": "hanbali", "hukm": "THABIT", "excerpt": "يرث القاتل خطا", "page": 5,
                                   "conditions": {"const": True}}}])

    def run_with(self, answer):
        seen = []

        class Ext:
            def __init__(self, *a, **k): pass
            def ask(self, prompt, tag=""):
                seen.append(prompt)
                return dict(answer), "ext"

        class Ver:
            def __init__(self, *a, **k): pass
            def ask(self, prompt, tag=""):
                return {"agree": True}, "ver"

        clients = iter([Ext(), Ver()])
        with mock.patch.object(reextract, "ROOT", self.root), \
             mock.patch.object(reextract, "load_store", lambda sid: self.segs), \
             mock.patch.object(reextract, "Client", lambda models: next(clients)):
            reextract.reextract("p")
        return seen

    def test_other_work_is_neither_shown_nor_snapped(self):
        seen = self.run_with({"found": True, "segment": 1, "excerpt": "يرث القاتل خطا من المال دون الدية"})
        self.assertNotIn("الشرح الكبير", seen[0], "عُرض على النموذج نصٌّ ليس من الكتاب")
        written = _jsonl(self.root / "claims" / "p" / "bk.p5.jsonl")
        self.assertFalse([r for r in written if r["entity"] == "Locus"], "نُسب إلى المغني كلامُ الشرح الكبير")

    def test_a_paid_answer_that_does_not_snap_is_counted(self):
        self.run_with({"found": True, "segment": 0, "excerpt": "نص لا وجود له في الصفحة البتة ابدا"})
        self.assertEqual(1, _jsonl(self.q)[0].get("reextract_tries"), "نقلٌ معطوبٌ لا يُعدّ فيُسأل عنه أبداً")


class RepairKeepsItsDisputesInTheQueue(unittest.TestCase):
    """⛔ نزاعُ المحقّق في `repair` كان يُلحق بقائمةٍ لا تُكتب، ثم يُمحى بندُ الشرط ⇒ R0 خارج الطابور."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        _write(self.root / "claims" / "common" / "sources.jsonl", [
            {"entity": "Source", "id": "src:bk", "title": "بداية", "author": "ابن رشد", "role": ["comparative"],
             "edition": "ط", "text_origin": "author", "license": "public-domain", "shippable_text": True}])
        self.chunk = self.root / "claims" / "p" / "bk.p5.jsonl"
        _write(self.chunk, [
            {"entity": "Masala", "id": "masala:p.b5.x", "bab_id": "bab:p", "title_key": "text:p.b5.x.title",
             "question_key": "text:p.b5.x.q", "status": "active", "variables": []},
            {"entity": "DecisionTable", "masala_id": "masala:p.b5.x", "source_scope": "maliki",
             "rows": [{"when": {"const": True}, "then": "THABIT", "qawl_id": "qawl:p.b5.x.maliki"}], "default": "UNKNOWN"}])
        self.segs = [{"path": ["كتاب الفرائض"], "page": 5, "origin": "author",
                      "text": "وقال مالك يرث الولد اذا استهل صارخا ولا يرث ان لم يستهل"}]
        self.q = self.root / "qa" / "review_queue.jsonl"

    def run_with(self, qid, agree):
        _write(self.q, [{"why": "شرط يقرأ متغيّراً ليس من المسألة", "qawl": qid, "stray_vars": ["var:p.b5.istihlal"],
                         "draft": {"madhhab": "maliki", "hukm": "THABIT", "page": 5, "excerpt": "يرث الولد اذا استهل صارخا",
                                   "conditions": {"var": "istihlal", "op": "eq", "value": True}}}])

        class Ext:
            def __init__(self, *a, **k): pass
            def ask(self, prompt, tag=""):
                return {"variables": [{"key": "istihlal", "type": "bool", "ar": "استهلّ الجنين", "en": "cried"}]}, "e"

        class Ver:
            def __init__(self, *a, **k): pass
            def ask(self, prompt, tag=""):
                return {"agree": agree, "why": "لا يدل"}, "ver"

        clients = iter([Ext(), Ver()])
        with mock.patch.object(repair, "ROOT", self.root), \
             mock.patch.object(repair, "load_store", lambda sid: self.segs), \
             mock.patch.object(repair, "Client", lambda models: next(clients)):
            repair.repair("p")

    def test_disputed_repair_goes_to_the_arbiter_queue(self):
        self.run_with("qawl:p.b5.x.maliki.2", False)
        whys = {(r["why"], r["qawl"]) for r in _jsonl(self.q)}
        self.assertIn((review.DISPUTE, "qawl:p.b5.x.maliki.2"), whys, "قولٌ R0 مختلفٌ فيه خرج من الطابور")

    def test_second_agreed_opinion_is_not_dropped_from_the_decision_table(self):
        self.run_with("qawl:p.b5.x.maliki.2", True)
        tables = [r for r in _jsonl(self.chunk) if r["entity"] == "DecisionTable"]
        rows = {row["qawl_id"] for t in tables for row in t["rows"]}
        self.assertIn("qawl:p.b5.x.maliki.2", rows, "قولٌ متَّفقٌ عليه بلا صفٍّ في جدول القرار")


class QueueReconciliation(unittest.TestCase):
    def ctxt(self):
        ent = {"qawl:faraid.a.maliki": {"id": "qawl:faraid.a.maliki"}, "loc:1": {"id": "loc:1", "excerpt": "نص"}}
        disputed = {"qawl:faraid.a.maliki": [{"id": "claim:1", "locus_ids": ["loc:1"],
                                               "verifier": {"models": ["gemma"], "agree": False}}]}
        return ent, disputed

    def test_orphan_r0_is_restored_and_ghost_is_reclassified(self):
        ent, disputed = self.ctxt()
        rows = [{"why": review.DISPUTE, "qawl": "qawl:faraid.gone.hanafi", "excerpt": "x"},
                {"why": review.DISPUTE, "qawl": "qawl:other.z.hanafi"}]       # بابٌ آخر لا يُمسّ
        out, stats = review.reconcile_rows("faraid", ent, disputed, rows)
        self.assertEqual({"added": 1, "orphaned": 1}, stats)
        self.assertEqual(review.ORPHAN, out[0]["why"])
        self.assertEqual(review.DISPUTE, out[1]["why"])
        self.assertEqual(("qawl:faraid.a.maliki", "نص"), (out[2]["qawl"], out[2]["excerpt"]))
        again, stats = review.reconcile_rows("faraid", ent, disputed, out)
        self.assertEqual({"added": 0, "orphaned": 0}, stats, "المصالحةُ ليست متساويةَ القوى")

    def test_empty_corpus_touches_nothing(self):
        rows = [{"why": review.DISPUTE, "qawl": "qawl:faraid.x.hanafi"}]
        self.assertEqual((rows, {"added": 0, "orphaned": 0}), review.reconcile_rows("faraid", {}, {}, rows))

    def test_adjudicate_sees_the_restored_opinion(self):
        ent, disputed = self.ctxt()
        seen = []
        with mock.patch.object(adj, "_rows", lambda q: []), \
             mock.patch.object(adj, "_load", lambda p: {"entities": ent, "disputed": disputed}), \
             mock.patch.object(adj, "_case", lambda c, r: seen.append(r["qawl"])), \
             mock.patch.object(adj, "_arbiter_client", lambda: None):
            adj.adjudicate("faraid", dry_run=True, skip_calibration=True)
        self.assertEqual(["qawl:faraid.a.maliki"], seen, "قولٌ مختلفٌ فيه خارج الطابور لا يُحكَّم أبداً")


class ArbiterAcceptanceAndContext(unittest.TestCase):
    def test_accepted_opinion_enters_the_decision_table(self):
        tmp = Path(tempfile.mkdtemp())
        base = pack_dir(tmp / "claims", n=2)            # m00 دعواه `disputed`
        qid = "qawl:faraid.m00.maliki"
        part = base / "faraid" / "part.jsonl"
        _write(part, [r for r in _jsonl(part) if not (r.get("entity") == "DecisionTable")])
        with mock.patch.object(adj, "_claim_files", lambda p: [part]), \
             mock.patch.object(adj, "LOG", tmp / "log.jsonl"), \
             mock.patch.object(adj, "QUEUE", tmp / "q.jsonl"):
            (tmp / "q.jsonl").write_text("", encoding="utf-8")
            adj._apply("faraid", [(qid, "accept", "يدل", "gpt-oss")])
        rows = {row["qawl_id"] for r in _jsonl(part) if r["entity"] == "DecisionTable" for row in r["rows"]}
        self.assertIn(qid, rows, "قُبل القولُ بالتحكيم ورُفع R1 بلا صفٍّ في جدول القرار")

    def test_page_context_is_the_authors_text_only(self):
        segs = [{"path": ["ك"], "page": 3, "origin": "author", "text": "متن المؤلف"},
                {"path": ["ك"], "page": 3, "origin": "other_work", "text": "كلام الشرح الكبير"}]
        with mock.patch.object(adj, "_claim_files", lambda p: []), \
             mock.patch.object(adj, "_sources", lambda: {"src:x": {"id": "src:x", "title": "ت"}}), \
             mock.patch.object(adj, "load_store", lambda sid: segs):
            ctxt = adj._load("faraid")
        self.assertEqual("متن المؤلف", ctxt["pages"]["src:x"][3])


class RejectionDoesNotLockThePack(unittest.TestCase):
    """⛔⛔ ردٌّ واحدٌ (بشريّ أو بالتحكيم) كان يُبقي قولاً R0 في المدوّنة، وحارسُ البناء يرفض كلَّ R0."""

    def corpus(self, status):
        tmp = Path(tempfile.mkdtemp())
        base = pack_dir(tmp / "claims", n=3)
        part = base / "faraid" / "part.jsonl"
        rows = _jsonl(part)
        for r in rows:
            if r.get("id") == "claim:l00":
                r["status"] = status
            if r.get("id") == "qawl:faraid.m00.maliki":
                r["trust"] = "R0"
        _write(part, [r for r in rows if not (r.get("entity") == "DecisionTable")])
        with mock.patch.object(pack, "ROOT", tmp):
            return pack.pack_corpus("faraid")

    def test_rejected_opinion_is_left_out_of_the_pack(self):
        c = self.corpus("retired")
        self.assertEqual([], c.errors)
        self.assertNotIn("qawl:faraid.m00.maliki", c.entities)
        self.assertNotIn("claim:l00", c.entities)
        self.assertEqual([], [q for q in c.of("Qawl") if q["trust"] == "R0"])
        self.assertIn("qawl:faraid.m01.maliki", c.entities)

    def test_undecided_dispute_still_blocks(self):
        c = self.corpus("disputed")
        self.assertEqual("R0", c.entities["qawl:faraid.m00.maliki"]["trust"], "أُخرج قولٌ لم يُحسم بعد")


class VisualAuditForgeryIsBlind(unittest.TestCase):
    def test_forged_holder_does_not_leak_the_real_holder(self):
        asked = []

        class C:
            def ask(self, prompt, tag="", image=None):
                asked.append(prompt)
                return {"verdict": "wrong"}, "qwen"
        row = {"claim": "claim:x", "holder": "الأوزاعي", "madhhab": "", "statement": "مالك: MUNTAFI",
               "excerpt": "نص", "page": 3}
        audit_visual._ask(C(), row, "بداية", b"", {"hukm": {"MUNTAFI": "منتفٍ"}})
        self.assertNotIn("مالك", asked[0], "المزوّرةُ تفضح نفسها باسم القائل الحقيقيّ في سطر الحكم")
        self.assertIn("منتفٍ", asked[0])


class MatchConfirmCli(unittest.TestCase):
    def test_confirm_command_reaches_its_function(self):
        """⛔ `main` كان قبل تعريف `confirm` فيموت الأمرُ بـNameError."""
        p = subprocess.run([sys.executable, "-m", "fiqhlab_factory.match", "confirm", "لا-مرشح", "--by", "م"],
                           cwd=FACTORY, capture_output=True, text=True, encoding="utf-8")
        self.assertNotIn("NameError", p.stderr)
        self.assertIn("ليس في طابور المطابقة", p.stderr + p.stdout)


class RealCorpusIntegrity(unittest.TestCase):
    """حرّاسُ بياناتٍ على المدوّنة الحقيقية: ما أُصلح اليوم لا يعود صامتاً."""

    @classmethod
    def setUpClass(cls):
        if not (ROOT / "claims" / "faraid").exists():
            raise unittest.SkipTest("لا باب مستخرَج")
        cls.rows = [r for f in sorted((ROOT / "claims" / "faraid").glob("*.jsonl")) for r in _jsonl(f)]
        q = ROOT / "qa" / "review_queue.jsonl"
        cls.queue = _jsonl(q) if q.exists() else []

    def test_every_open_dispute_is_in_the_queue_and_every_queued_dispute_is_open(self):
        ent = {r["id"]: r for r in self.rows if r.get("id")}
        disputed = {}
        for r in self.rows:
            if r["entity"] == "Claim" and r["status"] == "disputed":
                disputed.setdefault(r["subject_ref"], []).append(r)
        _, stats = review.reconcile_rows("faraid", ent, disputed, [dict(r) for r in self.queue])
        self.assertEqual({"added": 0, "orphaned": 0}, stats, "الطابور لا يطابق الدعاوى — شغّل: review reconcile faraid")

    def test_every_agreed_opinion_has_a_decision_row(self):
        tabled = {row["qawl_id"] for r in self.rows if r["entity"] == "DecisionTable" for row in r["rows"]}
        missing = [r["id"] for r in self.rows if r["entity"] == "Qawl" and r["trust"] != "R0" and r["id"] not in tabled]
        self.assertEqual([], missing[:5])

    def test_every_excerpt_is_written_as_printed(self):
        from fiqhlab_factory.trust import literal_excerpt, load_store
        stores, bad = {}, []
        for r in self.rows:
            if r["entity"] == "Locus":
                segs = stores.setdefault(r["source_id"], load_store(r["source_id"]))
                if literal_excerpt(r, segs) != r["excerpt"]:
                    bad.append(r["id"])
        self.assertEqual([], bad[:5], "مقتطفٌ مكتوبٌ بصيغته المطبَّعة — شغّل: python -m fiqhlab_factory.trust --literal")


if __name__ == "__main__":
    unittest.main()
