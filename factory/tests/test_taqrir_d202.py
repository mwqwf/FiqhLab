"""D-202: تقريرُ كتاب المذهب لمذهبه قولٌ لذلك المذهب (INV-03).

- مصدرٌ `madhhab_text` بمذهبٍ معيَّن وليس كتابَ مقارنة يُلحق بموجّه استخراجه نصٌّ مشروط، وغيرُه موجّهُه بايتاً بايتاً؛
- والمدقّقُ يُسأل عن قول التقرير «هل يقرّره المقتطفُ جزماً بلا نسبةٍ إلى غير المذهب» لا «هل يسمّي الإمام»؛
- والنطاقُ الجديد (`taqrir`) لا يصادم القطعَ القائمة، والتكرارُ حتميٌّ موثَّق؛
- ونموذجٌ مزيّفٌ يُنتج من تقرير الخرشي قولاً `maliki` يبلغ R3 بموضعٍ متحقَّق.

النماذجُ عملاءُ زائفون: لا شبكة، ونتحقّق ممّا سُئل عنه فعلاً.
"""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import books, extract
from fiqhlab_factory.claims import ROOT, load
from fiqhlab_factory.trust import compute_rank, load_store, verified_loci

# بصماتُ القوالب الثلاثة قبل D-202 (قيست 2026-10-27 من `extract.py` قبل التعديل): لا يُمسّ حرفٌ منها
FROZEN = {"EXTRACT_PROMPT": "0e577a434a5bcd04aeb3e3fa49b887a2f380e2d48f4ad0f527fb302313a3a0bf",
          "VERIFY_PROMPT": "4669ac52d2e35141dd2e7def72607661411b48792e544b336d94a4f19a74c37f",
          "VERIFY_BATCH_PROMPT": "37a92657c48c01e70448d14e45faf74e27e542680cceea9251c8b7876b85dd05"}

KHARSHI = {"entity": "Source", "id": "src:al-kharshi", "title": "شرح الخرشي على مختصر خليل",
           "author": "محمد بن عبد الله الخرشي", "death_ah": 1101, "madhhab": "maliki", "role": ["madhhab_text"],
           "edition": "ط", "text_origin": "author", "license": "public-domain", "shippable_text": True}
BIDAYA = {"entity": "Source", "id": "src:bidayat-al-mujtahid", "title": "بداية المجتهد", "author": "ابن رشد",
          "role": ["comparative"], "edition": "ط", "text_origin": "author", "license": "public-domain",
          "shippable_text": True}
MUGHNI = {"entity": "Source", "id": "src:al-mughni", "title": "المغني", "author": "ابن قدامة", "madhhab": "hanbali",
          "role": ["comparative", "dalil", "madhhab_text"], "edition": "ط", "text_origin": "author",
          "license": "public-domain", "shippable_text": True}
BAB = [{"entity": "Bab", "id": "bab:faraid", "name_key": "text:bab.faraid"},
       {"entity": "Text", "id": "text:bab.faraid.ar", "key": "text:bab.faraid", "owner_ref": "bab:faraid",
        "kind": "name", "lang": "ar", "level": "student", "body": "الفرائض", "provenance": "human",
        "source_lang": "ar"}]

TAQRIR_EX = "ولا يرث ذوو الارحام ولا يرد على ذوي الفروض بل الباقي لبيت المال"
QIL_EX = "وقيل يرد الباقي على ذوي الفروض بقدر سهامهم"
MALIK_EX = "وقال مالك لا يرث ذوو الارحام شيئا"
PAGE = f"باب في ذوي الارحام * {TAQRIR_EX} * {QIL_EX} * {MALIK_EX} والمال لجماعة المسلمين"
Q_AR = "هل يرث ذوو الأرحام أو يُردّ عليهم؟"


def taqrir(ex=TAQRIR_EX, hukm="MUNTAFI", holder="تقرير المؤلف في المذهب", madhhab="other"):
    # القائلُ بلا شكلٍ ومذهبُه other: النموذجُ يكتبهما كما يشاء، والاستخراجُ يثبّتهما من سجلّ المصدر
    return {"madhhab": madhhab, "holder": holder, "hukm": hukm, "conditions": {"const": True}, "excerpt": ex, "page": 194}


def named_malik(ex=MALIK_EX):
    return {"madhhab": "maliki", "holder": "مالك", "hukm": "MUNTAFI", "conditions": {"const": True}, "excerpt": ex,
            "page": 194}


def qil():
    return {"madhhab": "other", "holder": "قيل", "hukm": "THABIT", "conditions": {"const": True}, "excerpt": QIL_EX,
            "page": 194}


def masala(key, aqwal):
    return {"key": key, "title_ar": "ميراث ذوي الأرحام", "question_ar": Q_AR, "variables": [], "aqwal": aqwal}


class FakeExt:
    def __init__(self, masail):
        self.masail, self.prompts = masail, []

    def ask(self, prompt, tag=""):
        self.prompts.append(prompt)
        return {"masail": self.masail}, "fake-extractor"


class FakeVer:
    """يوافق على كلّ قولٍ يُسأل عنه وحده؛ والدفعةُ تردّ فارغةً فيُسأل عن كلّ بندٍ منفرداً (المسارُ القديم)."""

    def __init__(self):
        self.asked: list[tuple[str, str]] = []

    def ask(self, prompt, tag=""):
        self.asked.append((tag, prompt))
        if "batch" in tag:
            return {"verdicts": []}, "fake-verifier"
        return {"agree": True, "condition_supported": None, "why": "نعم"}, "fake-verifier"


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def _rows(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


class Workspace:
    """جذرٌ مؤقّت فيه سجلُّ المصادر ومخزنُ الخرشي، ويشغّل `extract.run` بعميلين زائفين."""

    def __init__(self, case: unittest.TestCase, source=KHARSHI, text=PAGE):
        tmp = tempfile.TemporaryDirectory()
        case.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = source
        _write(self.root / "claims" / "common" / "sources.jsonl", [source] + BAB)
        self.segs = [{"path": ["كتاب الفرائض"], "page": 194, "leaf": 193, "origin": "author", "text": text}]
        _write(self.root / "store" / f"{source['id'].split(':', 1)[1]}.jsonl", self.segs)

    def run(self, masail, scope=""):
        ext, ver = FakeExt(masail), FakeVer()
        with mock.patch.object(extract, "ROOT", self.root), \
                mock.patch.object(extract, "load_store", lambda sid: self.segs), \
                mock.patch.object(extract, "Client",
                                  lambda models, **kw: ext if models is extract.EXTRACTOR else ver):
            stats = extract.run("faraid", self.source["id"], "كتاب الفرائض", scope=scope)
        return stats, ext, ver

    def chunk(self, scope=""):
        return _rows(self.root / "claims" / "faraid" / f"{extract.part_name(self.source['id'], 194, scope)}.jsonl")

    def dup_log(self):
        p = self.root / "qa" / extract.DUPLICATES_LOG
        return _rows(p) if p.exists() else []


class TemplatesAreFrozen(unittest.TestCase):
    def test_three_templates_unchanged_byte_for_byte(self):
        for name, digest in FROZEN.items():
            self.assertEqual(digest, hashlib.sha256(getattr(extract, name).encode()).hexdigest(), name)

    def test_anchor_is_in_the_template(self):
        self.assertEqual(1, extract.EXTRACT_PROMPT.count(extract.TAQRIR_ANCHOR))


class ExtractPromptTest(unittest.TestCase):
    def plain(self, title="ك", text="ن"):
        return extract.EXTRACT_PROMPT.format(title=title, madhhabs="|".join(extract.MADHHABS),
                                             hukms="|".join(extract.HUKMS), sababs="|".join(extract.SABABS), text=text)

    def test_which_sources_get_the_note(self):
        self.assertEqual("maliki", extract.taqrir_madhhab(KHARSHI))
        self.assertEqual("", extract.taqrir_madhhab(BIDAYA))       # مقارنٌ بلا مذهب
        self.assertEqual("", extract.taqrir_madhhab(MUGHNI))       # كتابُ مذهبٍ مقارن: جزمُه ترجيحٌ لا تقرير
        self.assertEqual("", extract.taqrir_madhhab({**KHARSHI, "madhhab": "other"}))
        self.assertEqual("", extract.taqrir_madhhab({**KHARSHI, "role": ["ikhtiyar"]}))
        self.assertEqual("", extract.taqrir_madhhab(None))

    def test_repo_sources_registry(self):
        """السجلُّ الحقيقيّ: الكتبُ الأربعة المقيسة في D-201 والإنصاف تُلحق، والمقارنةُ كلُّها لا."""
        srcs = {s["id"]: s for s in _rows(ROOT / "claims" / "common" / "sources.jsonl") if s.get("entity") == "Source"}
        got = {sid: extract.taqrir_madhhab(s) for sid, s in srcs.items()}
        self.assertEqual({"src:al-kharshi": "maliki", "src:tabyin-al-haqaiq": "hanafi", "src:al-muhadhdhab": "shafii",
                          "src:hashiyat-al-bajuri-shanshuri": "shafii", "src:al-insaf": "hanbali",
                          "src:hashiyat-al-adawi": "maliki",   # D-271: حاشيةُ كتابِ مذهبٍ تُلحق كأصلها
                          "src:kashshaf-al-qina": "hanbali", "src:al-mubdi": "hanbali",
                          "src:al-asl-al-shaybani": "hanafi"},   # D-298: شرحُ الإقناع كتابُ مذهبٍ غيرُ مقارن
                         {k: v for k, v in got.items() if v})
        for sid in ("src:al-mughni", "src:al-mughni-supp", "src:al-sharh-al-kabir", "src:al-muhalla",
                    "src:bidayat-al-mujtahid", "src:al-tamhid-ibn-abd-al-barr"):
            self.assertEqual("", got[sid], sid)

    def test_other_sources_prompt_is_byte_identical(self):
        self.assertEqual(self.plain("بداية", "نصّ {x}"), extract.extract_prompt(title="بداية", text="نصّ {x}"))
        self.assertEqual(self.plain(), extract.extract_prompt(title="ك", text="ن", taqrir=""))

    def test_madhhab_book_gets_the_conditional_note_and_nothing_else_changes(self):
        p = extract.extract_prompt(title="ك", text="ن", taqrir="maliki")
        note = extract.TAQRIR_NOTE.format(ar=extract.MADHHAB_AR["maliki"], code="maliki", holder=extract.TAQRIR_HOLDER)
        self.assertIn(note, p)
        self.assertEqual(self.plain(), p.replace(note, "", 1))        # الباقي هو القالبُ القديم حرفاً
        self.assertIn("لا تضع مذهباً إلا إذا سمّى النص إمامه نفسه", p)  # القيدُ القديم باقٍ لما يُنسب إلى غيره
        self.assertLess(p.index(note), p.index("أعد JSON فقط"))       # قبل سطر الجواب لا بعد النصّ
        for must in ('madhhab = "maliki"', extract.TAQRIR_HOLDER, "بصيغة الجزم", "«قيل»", "«في وجهٍ»",
                     "«على روايةٍ»", "المالكيّ", "حرفيٌّ"):
            self.assertIn(must, note)

    def test_braces_in_the_text_survive(self):
        self.assertTrue(extract.extract_prompt(title="ك", text="{a}", taqrir="hanafi").rstrip().endswith("{a}"))


class VerifierQuestionTest(unittest.TestCase):
    KW = dict(title="ك", excerpt="مقتطف", who="مالك", question="س؟", hukm="WAJIB", cond="ولا قيد مع هذا القول.")

    def test_plain_question_is_the_old_prompt(self):
        self.assertEqual(extract.VERIFY_PROMPT.format(**self.KW), extract.verify_prompt(**self.KW))

    def test_taqrir_asks_about_assertion_not_the_imams_name(self):
        p = extract.verify_prompt(**self.KW, taqrir="maliki")
        self.assertIn("تقريراً جازماً بلا نسبةٍ إلى غير المذهب", p)
        self.assertIn("لا تشترط أن يسمّي المقتطفُ إمامَ المذهب", p)
        self.assertIn("«قيل»", p)
        self.assertIn("المالكيّ", p)
        self.assertNotIn("ينسب الكتاب إلى", p)

    def item(self, qid, taq=""):
        return {"qid": qid, "shown": "نص " + qid, "who": "مالك", "hukm": "WAJIB", "cond_line": "ولا قيد مع هذا القول.",
                "taqrir": taq}

    def test_mixed_masala_plain_calls_unchanged_then_taqrir_batch(self):
        ver = FakeVer()
        plain = [self.item("qawl:p.a.maliki"), self.item("qawl:p.a.shafii")]
        extract.batch_verdicts(ver, title="ك", question="س؟", items=plain + [self.item("qawl:p.a.maliki.2", "maliki"),
                                                                          self.item("qawl:p.a.maliki.3", "maliki")],
                               tag="t")
        tags = [t for t, _ in ver.asked]
        self.assertEqual(["verify-batch:qawl:p.a", "verify:qawl:p.a.maliki", "verify:qawl:p.a.shafii",
                          "verify-taqrir-batch:qawl:p.a.maliki", "verify-taqrir:qawl:p.a.maliki.2",
                          "verify-taqrir:qawl:p.a.maliki.3"], tags)
        # نداءُ الدفعة لأقوال النسبة هو نفسُه حرفاً كما كان قبل D-202
        old_listed = "\n".join(f"[{it['qid']}] المقتطف: «{it['shown']}» — الدعوى: ينسب الكتاب إلى «{it['who']}» أن الحكم: "
                               f"{it['hukm']}. {it['cond_line']}" for it in plain)
        self.assertEqual(extract.VERIFY_BATCH_PROMPT.format(title="ك", question="س؟", items=old_listed), ver.asked[0][1])
        self.assertIn("تقريراً جازماً", ver.asked[3][1])
        self.assertNotIn("ينسب الكتاب إلى", ver.asked[3][1])

    def test_masala_without_taqrir_makes_the_same_calls(self):
        ver = FakeVer()
        extract.batch_verdicts(ver, title="ك", question="س؟", items=[self.item("qawl:p.a.maliki")], tag="t")
        self.assertEqual([("verify:qawl:p.a.maliki", extract.VERIFY_PROMPT.format(
            title="ك", excerpt="نص qawl:p.a.maliki", who="مالك", question="س؟", hukm="WAJIB",
            cond="ولا قيد مع هذا القول."))], ver.asked)


class KharshiTaqrirRun(unittest.TestCase):
    """نموذجٌ مزيّف على صفحةٍ من الخرشي: التقريرُ قولٌ مالكيٌّ R3، و«قيل» تبقى other، والمسمّى كما كان."""

    def setUp(self):
        self.ws = Workspace(self)
        self.stats, self.ext, self.ver = self.ws.run([masala("dhawi", [taqrir(), qil(), named_malik()])])
        self.rows = self.ws.chunk()
        self.qawls = {r["id"]: r for r in self.rows if r["entity"] == "Qawl"}

    def test_extract_prompt_carries_the_maliki_note(self):
        self.assertIn('madhhab = "maliki"', self.ext.prompts[0])
        self.assertIn(extract.TAQRIR_HOLDER, self.ext.prompts[0])

    def test_taqrir_becomes_a_maliki_qawl_with_a_fixed_holder(self):
        (q,) = [q for q in self.qawls.values() if q.get("holder") == extract.TAQRIR_HOLDER]
        self.assertEqual("maliki", q["madhhab"])
        self.assertEqual("MUNTAFI", q["ruling"]["hukm"])
        self.assertEqual("R1", q["trust"])
        (k,) = [r for r in self.rows if r["entity"] == "Claim" and r["subject_ref"] == q["id"]]
        (loc,) = [r for r in self.rows if r["entity"] == "Locus" and r["id"] in k["locus_ids"]]
        self.assertEqual(TAQRIR_EX, loc["excerpt"])                      # المقتطفُ حرفيٌّ من نصّ المخزن (INV-01)
        # المسمّى (مالك) قبل التقرير في الترتيب: المعرّفُ الأوّل له، والتقريرُ ثانيه
        self.assertEqual("qawl:faraid.b194.dhawi.maliki.2", q["id"])
        self.assertEqual("مالك", self.qawls["qawl:faraid.b194.dhawi.maliki"]["holder"])

    def test_qil_stays_other(self):
        self.assertEqual("other", self.qawls["qawl:faraid.b194.dhawi.other"]["madhhab"])
        self.assertEqual("قيل", self.qawls["qawl:faraid.b194.dhawi.other"]["holder"])

    def test_verifier_asked_the_right_question_for_each(self):
        by_tag = dict(self.ver.asked)
        self.assertIn("تقريراً جازماً", by_tag["verify-taqrir:qawl:faraid.b194.dhawi.maliki.2"])
        self.assertNotIn("ينسب الكتاب إلى", by_tag["verify-taqrir:qawl:faraid.b194.dhawi.maliki.2"])
        self.assertIn("ينسب الكتاب إلى «قيل»", by_tag["verify:qawl:faraid.b194.dhawi.other"])
        self.assertIn("ينسب الكتاب إلى «مالك»", by_tag["verify:qawl:faraid.b194.dhawi.maliki"])

    def test_corpus_loads_and_rank_is_r3_from_the_madhhab_book(self):
        c = load(self.ws.root / "claims")
        self.assertEqual([], c.errors)
        ok = verified_loci(c, self.ws.root / "store")
        q = c.entities["qawl:faraid.b194.dhawi.maliki.2"]
        self.assertEqual("R3", compute_rank(c, q, ok))                 # INV-03: كتابُ المذهب نفسِه
        self.assertEqual("R1", compute_rank(c, c.entities["qawl:faraid.b194.dhawi.other"], ok))  # other لا يتجاوز


class OtherSourcesUnchanged(unittest.TestCase):
    def test_comparative_source_prompt_and_rows_as_before(self):
        ws = Workspace(self, source=BIDAYA)
        _, ext, ver = ws.run([masala("dhawi", [taqrir(madhhab="other"), named_malik()])])
        self.assertEqual(extract.EXTRACT_PROMPT.format(
            title=BIDAYA["title"], madhhabs="|".join(extract.MADHHABS), hukms="|".join(extract.HUKMS),
            sababs="|".join(extract.SABABS), text="[صفحة 194]\n" + PAGE), ext.prompts[0])
        self.assertFalse(any("taqrir" in t for t, _ in ver.asked))
        qawls = [r for r in ws.chunk() if r["entity"] == "Qawl"]
        # بلا تقرير: قائلٌ «تقرير المؤلف…» لا يُثبَّت ولا يُعاد ترتيبُه — other كما أعاده النموذج
        self.assertEqual(["qawl:faraid.b194.dhawi.other", "qawl:faraid.b194.dhawi.maliki"], [q["id"] for q in qawls])


class NewScopeDoesNotCollide(unittest.TestCase):
    def test_part_and_tag_differ_from_the_old(self):
        self.assertEqual("al_kharshi.p194", extract.part_name("src:al-kharshi", 194))
        self.assertEqual("al_kharshi.p194taqrir", extract.part_name("src:al-kharshi", 194, "taqrir"))
        self.assertEqual("b194taqrir", extract.chunk_tag(194, "taqrir"))
        self.assertEqual(194, extract.page_of_id("masala:faraid.b194taqrir.dhawi"))

    def test_remaining_counts_the_new_scope_beside_old_chunks(self):
        ws = Workspace(self)
        ws.run([masala("dhawi", [named_malik()])])
        with mock.patch.object(extract, "ROOT", ws.root), mock.patch.object(extract, "load_store", lambda sid: ws.segs):
            self.assertEqual(0, extract.remaining("faraid", "src:al-kharshi", "كتاب الفرائض", 2))
            self.assertEqual(1, extract.remaining("faraid", "src:al-kharshi", "كتاب الفرائض", 2, "taqrir"))

    def test_repo_candidates_write_beside_existing_chunks(self):
        """المرشّحاتُ الحقيقيّة في `books.json` (محور taqrir): لا قطعةَ منها اسمُها اسمُ قطعةٍ قائمة في claims/faraid،
        بحجم القطعة 2 (الخطّ اليوميّ) و4 (خطّ الكتب)، والمدى المقيس يحوي نصّاً فعلاً."""
        cfg = books.load()
        cands = [(b["source_id"], c) for b in cfg["books"] for c in (b.get("candidates") or {}).get("taqrir", [])]
        self.assertEqual({"src:tabyin-al-haqaiq", "src:al-kharshi", "src:al-muhadhdhab",
                          "src:hashiyat-al-bajuri-shanshuri"}, {s for s, _ in cands})
        # ⛔ قطعُ النطاق نفسِه (‏`…taqrir`) ناتجُ استخراجه لا تصادمٌ: كان الاختبارُ يحمرّ حين كتبت سلسلةُ taqrir (D-206)
        #    قطعَها فعلاً (`tabyin_al_haqaiq.p231taqrir` …)؛ فالمقارنةُ بالقطع القائمة من غير هذا النطاق وحدها (D-204)
        existing = {p.stem for p in (ROOT / "claims" / "faraid").glob("*.jsonl") if not p.stem.endswith("taqrir")}
        for sid, c in cands:
            self.assertEqual(("faraid", "كتاب الفرائض", "taqrir"), (c["pack"], c["kitab"], c["scope"]))
            segs = load_store(sid)
            if not segs:
                self.skipTest(f"مخزن {sid} غير موجود")
            got = extract.select_segments(segs, c["kitab"], tuple(c["leaves"]))
            self.assertTrue(got, sid)
            pages = sorted({s["page"] for s in got})
            for size in (2, 4):
                parts = {extract.part_name(sid, pages[i], c["scope"]) for i in range(0, len(pages), size)}
                self.assertFalse(parts & existing, sid)

    def test_chain_follows_the_taqrir_axis_and_leaves_m9_alone(self):
        cfg = {"books": [
            {"source_id": "src:a", "candidates": {"taqrir": [{"pack": "faraid", "kitab": "كتاب الفرائض",
                                                             "scope": "taqrir", "leaves": [1, 2], "measured": "م"}]}},
            {"source_id": "src:b", "candidates": {"m9": [{"pack": "salah", "kitab": "كتاب الوضوء", "scope": "wudu",
                                                         "leaves": [1, 2], "measured": "م"}]}}]}
        self.assertEqual("taqrir", books.axis_of(cfg, "faraid", "taqrir"))
        self.assertEqual("m9", books.axis_of(cfg, "faraid", ""))       # الفرائض من المغني بلا نطاق: كما كانت
        self.assertEqual("m9", books.axis_of(cfg, "salah", "wudu"))
        with mock.patch("fiqhlab_factory.extract.remaining", lambda *a, **k: 3):
            nxt = books.next_candidate(cfg, books.axis_of(cfg, "faraid", "taqrir"), "faraid", "taqrir")
        self.assertEqual(("src:a", "taqrir", "1-2"), (nxt["source"], nxt["scope"], nxt["leaves"]))
        self.assertEqual(1, len(books.plan(cfg, "taqrir")))


class DuplicatesAreDeterministic(unittest.TestCase):
    def test_same_qawl_twice_in_one_masala_keeps_the_named_one(self):
        ws = Workspace(self)
        stats, _, _ = ws.run([masala("dhawi", [taqrir(ex=MALIK_EX), named_malik()])])
        qawls = [r for r in ws.chunk() if r["entity"] == "Qawl"]
        self.assertEqual([("qawl:faraid.b194.dhawi.maliki", "مالك")], [(q["id"], q.get("holder")) for q in qawls])
        self.assertEqual(1, stats["duplicate"])
        (log,) = ws.dup_log()
        self.assertEqual(extract.TAQRIR_HOLDER, log["draft"]["holder"])
        self.assertEqual("مالك", log["kept"]["holder"])

    def test_different_attribution_on_the_same_excerpt_is_two_qawls(self):
        """سابقةُ `claim_rows`: «دعوى لكل قول ولو اشتركا في المقتطف» — والموضعُ صفٌّ واحدٌ مطابق."""
        ws = Workspace(self)
        other = dict(named_malik(), madhhab="other", holder="ابن القاسم", hukm="THABIT")
        ws.run([masala("dhawi", [named_malik(), other])])
        rows = ws.chunk()
        self.assertEqual(2, sum(r["entity"] == "Qawl" for r in rows))
        self.assertEqual(1, sum(r["entity"] == "Locus" for r in rows))
        self.assertEqual([], ws.dup_log())

    def test_rescope_skips_a_known_masala_and_writes_a_new_one_whole(self):
        ws = Workspace(self)
        ws.run([masala("dhawi", [named_malik()])])                               # القراءةُ الأولى بلا نطاق
        old_qawl = "qawl:faraid.b194.dhawi.maliki"
        stats, _, _ = ws.run([masala("dhawi", [named_malik()]),                  # لم تأتِ بجديد
                              masala("dhawi2", [named_malik(), taqrir()])], scope="taqrir")   # أتت بالتقرير
        mids = {r["id"] for r in ws.chunk("taqrir") if r["entity"] == "Masala"}
        self.assertEqual({"masala:faraid.b194taqrir.dhawi2"}, mids)
        qawls = {r["id"] for r in ws.chunk("taqrir") if r["entity"] == "Qawl"}
        self.assertEqual({"qawl:faraid.b194taqrir.dhawi2.maliki", "qawl:faraid.b194taqrir.dhawi2.maliki.2"}, qawls)
        self.assertEqual(1, stats["known_masail"])
        known, overlap = ws.dup_log()
        self.assertEqual([[old_qawl, "masala:faraid.b194.dhawi"]], known["existing"])
        self.assertEqual("masala:faraid.b194taqrir.dhawi2", overlap["masala"])
        self.assertEqual([[old_qawl, "masala:faraid.b194.dhawi"]], overlap["existing"])
        # القطعةُ القديمة لم تُمسّ، والمدوّنةُ تُحمَّل بلا خطأ (الموضعُ المشترك صفٌّ مطابقٌ حرفاً)
        self.assertIn(old_qawl, {r["id"] for r in ws.chunk() if r["entity"] == "Qawl"})
        self.assertEqual([], load(ws.root / "claims").errors)

    def test_retired_old_claim_does_not_count_as_existing(self):
        ws = Workspace(self)
        ws.run([masala("dhawi", [named_malik()])])
        f = ws.root / "claims" / "faraid" / "al_kharshi.p194.jsonl"
        _write(f, [dict(r, status="retired") if r["entity"] == "Claim" else r for r in _rows(f)])
        stats, _, _ = ws.run([masala("dhawi", [named_malik()])], scope="taqrir")
        self.assertNotIn("known_masail", stats)
        self.assertIn("masala:faraid.b194taqrir.dhawi", {r.get("id") for r in ws.chunk("taqrir")})

    def test_a_different_condition_is_not_the_same_qawl(self):
        ws = Workspace(self)
        ws.run([masala("dhawi", [named_malik()])])
        cond = dict(named_malik(), conditions={"var": "bayt_al_mal_muntazam", "op": "eq", "value": True})
        m = masala("dhawi", [cond])
        m["variables"] = [{"key": "bayt_al_mal_muntazam", "type": "bool", "ar": "انتظام بيت المال", "en": "Treasury"}]
        stats, _, _ = ws.run([m], scope="taqrir")
        self.assertNotIn("known_masail", stats)
        self.assertEqual(1, sum(r["entity"] == "Qawl" for r in ws.chunk("taqrir")))


class RepairAndReextractAskTheSameQuestion(unittest.TestCase):
    """قولُ التقرير الذي يدخل الطابور (شرطٌ شاردٌ أو مقتطفٌ لم يُلصق) يُسأل عنه في الإصلاح سؤالَه نفسَه، وإلا رُدّ."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(self.root, ignore_errors=True))
        _write(self.root / "claims" / "common" / "sources.jsonl", [KHARSHI])
        self.chunk = self.root / "claims" / "faraid" / "al_kharshi.p194taqrir.jsonl"
        _write(self.chunk, [{"entity": "Masala", "id": "masala:faraid.b194taqrir.dhawi", "bab_id": "bab:faraid",
                             "title_key": "text:faraid.b194taqrir.dhawi.title",
                             "question_key": "text:faraid.b194taqrir.dhawi.q", "status": "active", "variables": []}])
        self.segs = [{"path": ["كتاب الفرائض"], "page": 194, "origin": "author", "text": PAGE}]
        self.q = self.root / "qa" / "review_queue.jsonl"

    def clients(self, ext_answer):
        asked = []

        class Ext:
            def ask(self, prompt, tag=""):
                return dict(ext_answer), "e"

        class Ver:
            def ask(self, prompt, tag=""):
                asked.append((tag, prompt))
                return {"agree": True}, "v"
        return iter([Ext(), Ver()]), asked

    def test_repair(self):
        from fiqhlab_factory import repair
        _write(self.q, [{"why": "شرط يقرأ متغيّراً ليس من المسألة", "qawl": "qawl:faraid.b194taqrir.dhawi.maliki",
                         "stray_vars": ["var:faraid.b194taqrir.bayt"],
                         "draft": dict(taqrir(madhhab="maliki", holder=extract.TAQRIR_HOLDER),
                                       conditions={"var": "bayt", "op": "eq", "value": True})}])
        clients, asked = self.clients({"variables": [{"key": "bayt", "type": "bool", "ar": "انتظام بيت المال",
                                                      "en": "treasury"}]})
        with mock.patch.object(repair, "ROOT", self.root), mock.patch.object(repair, "load_store", lambda sid: self.segs), \
                mock.patch.object(repair, "Client", lambda models, **kw: next(clients)):
            repair.repair("faraid")
        (tag, prompt), = asked
        self.assertEqual("verify-taqrir:qawl:faraid.b194taqrir.dhawi.maliki", tag)
        self.assertIn("تقريراً جازماً", prompt)

    def test_reextract(self):
        from fiqhlab_factory import reextract
        _write(self.q, [{"why": "مقتطف غير موجود في النص (INV-01)", "qawl": "qawl:faraid.b194taqrir.dhawi.maliki",
                         "draft": taqrir(ex="لا يرث ذوو الأرحام شيئاً", madhhab="maliki",
                                         holder=extract.TAQRIR_HOLDER)}])
        clients, asked = self.clients({"found": True, "segment": 0, "excerpt": TAQRIR_EX})
        with mock.patch.object(reextract, "ROOT", self.root), \
                mock.patch.object(reextract, "load_store", lambda sid: self.segs), \
                mock.patch.object(reextract, "Client", lambda models, **kw: next(clients)):
            reextract.reextract("faraid")
        (tag, prompt), = asked
        self.assertIn("تقريراً جازماً", prompt)
        self.assertNotIn("ينسب الكتاب إلى", prompt)


if __name__ == "__main__":
    unittest.main()
