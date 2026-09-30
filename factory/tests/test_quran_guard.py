"""MD.0 · INV-14 — حارسُ نصّ القرآن: الكاشف، والإبدالُ من المرجع، و«﴿…﴾» للملتبس، والطفرة، وسلامةُ المدوّنة.

⛔ على المرجع الحقيقيّ المثبَّت (`factory/data/quran/`) وعلى نسخة الحزمة الحقيقية — لا تمويه (D-080).
"""
import copy
import gzip
import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import quran_guard as qg
from fiqhlab_factory.arabic import normalize
from fiqhlab_factory.claims import ROOT, Corpus
from fiqhlab_factory.explain import sentences_of
from fiqhlab_factory.pack import pack_corpus
from fiqhlab_factory.schema import validate
from fiqhlab_factory.trust import excerpt_hash

sys.path.insert(0, str(Path(__file__).resolve().parent))   # ليعمل الاستيرادُ بـdiscover وبالاسم الكامل معاً
from test_explain import DOC_M1, P, Base  # noqa: E402



def verse(surah: int, ayah: int, first: str, n: int) -> str:
    """كلماتٌ من الآية كما في ملفّ المرجع (لا تُكتب باليد: ترتيبُ الشدّة والحركة في Tanzil غيرُ ترتيب لوحة المفاتيح)."""
    ref = qg.reference()
    words = ref.ayat[ref.surahs[surah]["start"] + ayah - 1].split()
    want = [qg.skeleton(w) for w in first.split()]
    i = next(i for i in range(len(words)) if [qg.skeleton(w) for w in words[i:i + len(want)]] == want)
    return " ".join(words[i:i + n])


AYAH_4_11 = verse(4, 11, "للذكر", 4)
DAMAGED = "فجعل بينهم للذكر مثل حظ الاثنين وهذا قول عامة العلماء"   # عطبُ قراءةٍ مقيسٌ في الحزمة (loc:9413…)


def corpus_with(excerpt: str, body: str | None = None) -> Corpus:
    c = Corpus()
    src = {"id": "src:tt", "shippable_text": True}
    loc = {"id": "loc:tt.1", "source_id": "src:tt", "path": ["كتاب الفرائض"], "page": 1,
           "excerpt": excerpt, "excerpt_hash": excerpt_hash(excerpt)}
    c.entities.update({"src:tt": src, "loc:tt.1": loc})
    c.types.update({"src:tt": "Source", "loc:tt.1": "Locus"})
    if body is not None:
        t = {"id": "text:tt.q.ar", "key": "text:tt.q", "owner_ref": "masala:tt.1", "kind": "question",
             "lang": "ar", "level": "student", "body": body, "provenance": "machine", "source_lang": "ar"}
        c.entities["text:tt.q.ar"], c.types["text:tt.q.ar"] = t, "Text"
    return c


class ReferenceTest(unittest.TestCase):
    def test_reference_is_pinned_and_complete(self):
        raw = (qg.DATA / "text_hafs.jz").read_bytes()
        self.assertEqual(qg.REF_SHA256, hashlib.sha256(raw).hexdigest())
        ref = qg.reference()
        self.assertEqual(6236, len(ref.ayat))
        manifest = json.loads((qg.DATA / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(qg.REF_SHA256, manifest["files"]["text_hafs.jz"]["sha256"])
        self.assertEqual(qg.SURAHS_SHA256, manifest["files"]["surahs.json"]["sha256"])
        self.assertEqual(sorted(map(list, qg.SPACING_MODIFIED)), sorted(manifest["spacing_modified"]))

    def test_a_tampered_reference_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            for f in ("text_hafs.jz", "surahs.json"):
                shutil.copy(qg.DATA / f, Path(d) / f)
            ayat = json.loads(gzip.decompress((Path(d) / "text_hafs.jz").read_bytes()))
            ayat[493 + 11 - 1] = ayat[493 + 11 - 1][:-1]    # حرفٌ واحدٌ من النساء 11
            (Path(d) / "text_hafs.jz").write_bytes(gzip.compress(json.dumps(ayat, ensure_ascii=False).encode()))
            with self.assertRaises(RuntimeError):
                qg._load(Path(d))

    def test_the_six_spacing_positions_are_the_unified_ones(self):
        ref = qg.reference()
        at = {(n, a): ref.ayat[ref.surahs[n]["start"] + a - 1] for n, a in qg.SPACING_MODIFIED}
        self.assertIn("بعد ما", normalize(at[(2, 181)]))
        self.assertIn("لوما", normalize(at[(15, 7)]).split())
        self.assertIn("ومالي", normalize(at[(36, 22)]).split())


class DetectTest(unittest.TestCase):
    def test_exact_quote_is_replaced_from_the_reference(self):
        sp, = qg.find("لقول الله تعالى ( فان كان له إخوة . فلأمه السدس ) وأقل الجمع ثلاثة")
        self.assertEqual("replaced", sp.status)
        self.assertEqual(verse(4, 11, "فإن كان له إخوة", 6), sp.text)
        self.assertIn(sp.text, qg.reference().ayat[qg.reference().surahs[4]["start"] + 10])
        self.assertEqual("النساء: 11", qg.reference().label(sp.refs))

    def test_damaged_reading_is_replaced_by_the_verse_not_shown(self):
        sp, = qg.find(DAMAGED)
        self.assertEqual(("replaced", AYAH_4_11), (sp.status, sp.text))
        self.assertEqual(1, sp.fuzzy)
        # النصُّ واحدٌ في موضعين: يُعرض بمرجعَيه لا بأحدهما
        self.assertEqual("النساء: 11، 176", qg.reference().label(sp.refs))

    def test_ambiguous_text_is_withheld(self):
        sp, = qg.find("وقد قال إن الله غفور رحيم في مواضع")     # بأكثر من ضبطٍ في المصحف
        self.assertEqual(("withheld", "ambiguous", "", []), (sp.status, sp.why, sp.text, sp.refs))

    def test_explicit_quote_below_threshold_is_withheld(self):
        text = "قال الله تعالى ( يابني آدم ) وهم"
        sp, = qg.find(text)
        self.assertEqual(("withheld", "cue_unresolved"), (sp.status, sp.why))
        self.assertEqual("( يابني آدم )", text[sp.start:sp.end])

    def test_author_words_are_not_taken_for_quran(self):
        # كلُّها قيست على المخزن: صيغةٌ قرآنيةٌ قصيرة، أو حذفُ الألف يسوّي «منهم» بـ«منهما» و«وال» بـ«ولا»
        for text in ("رضي الله عنهم وعن سائر الصحابة", "وان خلف امه واخاه وأخته فلكل واحد منهم السدس",
                     "حكم اليهود والنصارى في الميراث", "لمن كان يهودي والنصراني", "الا ان يكون لكل واحدة منهما السدس",
                     "قال: الله ورسوله مولى من لا مولى له"):
            self.assertEqual([], qg.find(text), text)

    def test_spacing_modified_verse_is_flagged(self):
        value, recs, _ = qg.transform("فمن بدله بعدما سمعه فإنما إثمه على الذين يبدلونه", "excerpt")
        self.assertTrue(recs[0].get("spacing_modified"))
        self.assertIn("بعد ما", normalize(value))


class ApplyGuardTest(unittest.TestCase):
    def test_apply_marks_and_guard_passes(self):
        c = corpus_with(DAMAGED, body="ما حكم قوله تعالى «فهم شركاء في الثلث»؟")
        self.assertTrue(qg.guard(c))                        # قبل التحويل: لفظٌ قرآنيٌّ غيرُ معلَّم
        stats = qg.apply(c)
        self.assertEqual({"entities": 2, "replaced": 2, "withheld": 0}, stats)
        self.assertEqual([], qg.guard(c))
        loc = c.entities["loc:tt.1"]
        self.assertEqual(f"فجعل بينهم ﴿{AYAH_4_11}﴾ [النساء: 11، 176] وهذا قول عامة العلماء", loc["excerpt"])
        self.assertEqual(excerpt_hash(DAMAGED), loc["excerpt_hash"])   # بصمةُ الطبعة لا تُمسّ
        rec, = loc["quran_spans"]
        self.assertEqual((qg.REF_SHA256, "replaced"), (rec["ref_sha256"], rec["status"]))
        self.assertEqual(f"﴿{AYAH_4_11}﴾ [النساء: 11، 176]", loc["excerpt"][rec["start"]:rec["end"]])
        self.assertEqual(f"ما حكم قوله تعالى ﴿{verse(4, 12, 'فهم', 4)}﴾ [النساء: 12]؟", c.entities["text:tt.q.ar"]["body"])
        self.assertEqual([], validate("Locus", loc))
        self.assertEqual({"entities": 0, "replaced": 0, "withheld": 0}, qg.apply(c))   # ثابتٌ إن أُعيد

    def test_locus_path_heading_is_covered_too(self):
        # عنوانُ المسار يُعرض فوق المقتطف (Screens.kt والموقع)، ومقروءٌ آلياً من الطبعة كالمقتطف
        c = corpus_with("نص لا قرآن فيه البتة")
        c.entities["loc:tt.1"]["path"] = ["كتاب الفرائض", "فيما بقي للذكر مثل حظ الانتيين"]
        self.assertTrue(qg.guard(c))
        qg.apply(c)
        loc = c.entities["loc:tt.1"]
        self.assertEqual(f"فيما بقي ﴿{AYAH_4_11}﴾ [النساء: 11، 176]", loc["path"][1])
        self.assertEqual(["path.1"], [r["field"] for r in loc["quran_spans"]])
        self.assertEqual([], qg.guard(c))
        self.assertEqual([], validate("Locus", loc))

    def test_withheld_marker_has_no_text_and_no_number(self):
        c = corpus_with("وقد قال إن الله غفور رحيم في مواضع")
        qg.apply(c)
        self.assertEqual("وقد قال ﴿…﴾ في مواضع", c.entities["loc:tt.1"]["excerpt"])
        self.assertEqual([], qg.guard(c))

    def test_marker_adds_no_sentence_break(self):
        body = "قال الله تعالى: للذكر مثل حظ الانثيين. وهذا بيّن."
        value, _, _ = qg.transform(body, "body")
        self.assertEqual(len(sentences_of(body)), len(sentences_of(value)))

    # ── الطفرة: ما يُفسد الحزمةَ بعد التحويل يُسقط الحارس ──
    def applied(self):
        c = corpus_with(DAMAGED)
        qg.apply(c)
        return c, c.entities["loc:tt.1"]

    def test_mutation_damaged_letter_back_inside_marker_fails(self):
        c, loc = self.applied()
        last = AYAH_4_11.split()[-1]                         # «ٱلْأُنثَيَيْنِ» كما في المرجع
        self.assertIn(last, loc["excerpt"])
        loc["excerpt"] = loc["excerpt"].replace(last, "ٱلِٱثْنَيْنِ")
        rec = loc["quran_spans"][0]
        rec["end"] += len("ٱلِٱثْنَيْنِ") - len(last)
        self.assertTrue(any("لا يساوي المرجع حرفاً" in e for e in qg.guard(c)), qg.guard(c))

    def test_mutation_one_diacritic_inside_marker_fails(self):
        c, loc = self.applied()
        mithl = AYAH_4_11.split()[1]                        # «مِثْلُ» ⇐ «مِثْلَ»: حركةٌ واحدة
        self.assertIn(mithl, loc["excerpt"])
        loc["excerpt"] = loc["excerpt"].replace(mithl, mithl.replace("\u064f", "\u064e"))
        self.assertTrue(any("لا يساوي المرجع حرفاً" in e for e in qg.guard(c)), qg.guard(c))

    def test_mutation_damaged_reading_back_outside_marker_fails(self):
        c, loc = self.applied()
        loc["excerpt"] += " وقيل للذكر مثل حظ الاثنين"
        self.assertTrue(any("غيرُ معلَّم" in e for e in qg.guard(c)), qg.guard(c))

    def test_mutation_wrong_reference_label_or_sha_fails(self):
        c, loc = self.applied()
        loc["excerpt"] = loc["excerpt"].replace("[النساء: 11، 176]", "[النساء: 12، 176]")
        self.assertTrue(qg.guard(c))
        c, loc = self.applied()
        loc["quran_spans"][0]["ref_sha256"] = "0" * 64
        self.assertTrue(any("بصمةُ المرجع" in e for e in qg.guard(c)))

    def test_mutation_unrecorded_marker_fails(self):
        c, loc = self.applied()
        del loc["quran_spans"]
        self.assertTrue(any("غيرُ مسجَّلٍ" in e for e in qg.guard(c)))

    def test_real_pack_is_marked_and_claims_are_untouched(self):
        files = sorted((ROOT / "claims" / "faraid").glob("*.jsonl"))
        before = {f: hashlib.sha256(f.read_bytes()).hexdigest() for f in files}
        c = pack_corpus("faraid")
        snapshot = copy.deepcopy(c.origin.entities)
        self.assertTrue(qg.guard(c), "الحزمةُ اليوم فيها لفظٌ قرآنيٌّ مقروءٌ آلياً (المقيس: P-013)")
        qg.apply(c)
        self.assertEqual([], qg.guard(c))
        self.assertEqual(snapshot, c.origin.entities)       # لقطةُ المدوّنة في الذاكرة لم تُمسّ
        self.assertEqual(before, {f: hashlib.sha256(f.read_bytes()).hexdigest() for f in files})


class ExplainRuleTest(Base):
    def test_h_quran_quote_in_explanation_body_is_rejected(self):
        body = DOC_M1["simple"]["ar"].replace("[claim:", "لقوله تعالى للذكر مثل حظ الانثيين [claim:", 1)
        errs = self.errors(**{P("simple", "ar"): body})
        self.assertTrue(any("(ح) لا نصَّ قرآنيّ في جسم الشرح" in e for e in errs), errs)

    def test_h_explanations_without_quran_pass(self):
        self.assertEqual([], self.errors())


if __name__ == "__main__":
    unittest.main()
