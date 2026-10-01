"""شروحُ العدستين (D-120): الحارسُ الحتميّ بكلّ بنوده، والإدخال، والتحكيمُ الأعمى، وحارسُ الشحن.

⛔ تُختبر الدوالُّ الحقيقية على مدوّنةٍ مؤقّتةٍ بصيغة المدوّنة الحقيقية نفسها (D-080): لا تمويه.
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import explain as ex
from fiqhlab_factory import pack as pk
from fiqhlab_factory.claims import load
from fiqhlab_factory.i18n import guard as i18n_guard
from fiqhlab_factory.trust import excerpt_hash

PACK = "tt"


def _t(key, owner, kind, ar, en):
    return [{"entity": "Text", "id": f"{key}.ar", "key": key, "owner_ref": owner, "kind": kind, "lang": "ar",
             "level": "student", "body": ar, "provenance": "machine+verified", "source_lang": "ar"},
            {"entity": "Text", "id": f"{key}.en", "key": key, "owner_ref": owner, "kind": kind, "lang": "en",
             "level": "student", "body": en, "provenance": "machine", "source_lang": "ar"}]


def _loc(lid, src, page, excerpt):
    return {"entity": "Locus", "id": lid, "source_id": src, "path": ["كتاب الفرائض"], "page": page,
            "excerpt": excerpt, "excerpt_hash": excerpt_hash(excerpt)}


def _claim(cid, subject, statement, loc, kind="attribution", trust="R1"):
    return {"entity": "Claim", "id": cid, "kind": kind, "subject_ref": subject, "statement": statement,
            "locus_ids": [loc], "verifier": {"models": ["m"], "agree": True}, "trust": trust, "status": "active"}


def _qawl(qid, masala, madhhab, holder, hukm, claims, trust="R2"):
    return {"entity": "Qawl", "id": qid, "masala_id": masala, "madhhab": madhhab, "holder": holder,
            "rank_in_madhhab": "unknown", "trust": trust, "claims": claims,
            "ruling": {"hukm": hukm, "conditions": {"var": "var:tt.dhawi", "op": "eq", "value": True}}}


def _masala(mid, key):
    return {"entity": "Masala", "id": mid, "bab_id": "bab:tt", "title_key": f"text:{key}.title",
            "question_key": f"text:{key}.q", "status": "active", "variables": ["var:tt.dhawi"]}


def build_corpus(root: Path) -> None:
    common = [
        {"entity": "Source", "id": "src:bidaya", "title": "بداية المجتهد", "author": "ابن رشد", "role": ["comparative"],
         "edition": "ط", "text_origin": "author", "license": "public-domain", "shippable_text": True},
        {"entity": "Source", "id": "src:mughni", "title": "المغني", "author": "ابن قدامة", "role": ["comparative"],
         "edition": "ط", "text_origin": "author", "license": "public-domain", "shippable_text": True},
        {"entity": "Bab", "id": "bab:tt", "name_key": "text:bab.tt"},
        *_t("text:bab.tt", "bab:tt", "name", "الفرائض", "Inheritance"),
        {"entity": "Term", "id": "term:hukm.thabit", "ar": "ثابت", "translit": ["thabit"], "gloss": {"en": "affirmed"}, "locked": False},
        {"entity": "Term", "id": "term:hukm.muntafi", "ar": "منتفٍ", "translit": ["muntafi"], "gloss": {"en": "not affirmed"}, "locked": False},
        {"entity": "Term", "id": "term:madhhab.maliki", "ar": "المالكية", "translit": ["maliki"], "gloss": {"en": "Malikis"}, "locked": False},
        {"entity": "Term", "id": "term:madhhab.hanafi", "ar": "الحنفية", "translit": ["hanafi"], "gloss": {"en": "Hanafis"}, "locked": False},
        {"entity": "Term", "id": "term:madhhab.hanbali", "ar": "الحنابلة", "translit": ["hanbali"], "gloss": {"en": "Hanbalis"}, "locked": False},
        {"entity": "Term", "id": "term:tt.dhawi", "ar": "ذوي الأرحام", "translit": ["dhawi al-arham"],
         "gloss": {"en": "distant kindred"}, "locked": False},
    ]
    data = [
        {"entity": "Variable", "id": "var:tt.dhawi", "name_key": "text:tt.dhawi.name", "type": "bool"},
        *_t("text:tt.dhawi.name", "var:tt.dhawi", "name", "كون الوارث من ذوي الأرحام", "Being distant kindred"),
        # م١: خلافٌ بين مالكٍ (منتفٍ) وأبي حنيفة (ثابت)، ولها سببُ خلاف
        _masala("masala:tt.m1", "tt.m1"),
        *_t("text:tt.m1.title", "masala:tt.m1", "title", "توريث ذوي الأرحام", "Inheritance of distant kindred"),
        *_t("text:tt.m1.q", "masala:tt.m1", "question", "هل يرث ذوو الأرحام؟", "Do distant kindred inherit?"),
        _loc("loc:a1", "src:bidaya", 284, "فذهب مالك الى انه لا ميراث لذوي الارحام"),
        _loc("loc:a2", "src:mughni", 83, "وبه قال مالك لا يرث ذوو الارحام"),
        _loc("loc:a3", "src:bidaya", 284, "وقال ابو حنيفه يرث ذوو الارحام"),
        _loc("loc:a4", "src:mughni", 84, "وورثهم ابو حنيفه واصحابه"),
        _loc("loc:a5", "src:bidaya", 285, "وسبب الخلاف تعارض الادله في الباب"),
        _claim("claim:m1a", "qawl:tt.m1.maliki", "مالك: MUNTAFI", "loc:a1"),
        _claim("claim:m1b", "qawl:tt.m1.maliki", "مالك: MUNTAFI", "loc:a2"),
        _claim("claim:h1a", "qawl:tt.m1.hanafi", "أبو حنيفة: THABIT", "loc:a3"),
        _claim("claim:h1b", "qawl:tt.m1.hanafi", "أبو حنيفة: THABIT", "loc:a4"),
        _claim("claim:s1", "sabab:tt.m1", "سبب الخلاف: taarud_adilla", "loc:a5", kind="sabab", trust="R0"),
        _qawl("qawl:tt.m1.maliki", "masala:tt.m1", "maliki", "مالك", "MUNTAFI", ["claim:m1a", "claim:m1b"]),
        _qawl("qawl:tt.m1.hanafi", "masala:tt.m1", "hanafi", "أبو حنيفة", "THABIT", ["claim:h1a", "claim:h1b"]),
        {"entity": "Sabab", "id": "sabab:tt.m1", "masala_id": "masala:tt.m1", "type": "taarud_adilla",
         "claims": ["claim:s1"]},
        # م٢: قولٌ R1 فلا تُؤهَّل
        _masala("masala:tt.m2", "tt.m2"),
        *_t("text:tt.m2.title", "masala:tt.m2", "title", "مسألة ثانية", "Second question"),
        *_t("text:tt.m2.q", "masala:tt.m2", "question", "هل يرث الثاني؟", "Does the second inherit?"),
        _loc("loc:b1", "src:bidaya", 290, "وقال مالك في المسالة الثانيه كذا"),
        _claim("claim:m2a", "qawl:tt.m2.maliki", "مالك: THABIT", "loc:b1"),
        _qawl("qawl:tt.m2.maliki", "masala:tt.m2", "maliki", "مالك", "THABIT", ["claim:m2a"], trust="R1"),
        # م٣: قولٌ واحدٌ R2 بلا خلاف
        _masala("masala:tt.m3", "tt.m3"),
        *_t("text:tt.m3.title", "masala:tt.m3", "title", "ذوو الأرحام عند أحمد", "Distant kindred for Ahmad"),
        *_t("text:tt.m3.q", "masala:tt.m3", "question", "هل يرثون عند أحمد؟", "Do they inherit for Ahmad?"),
        _loc("loc:c1", "src:mughni", 83, "وقال احمد يرث ذوو الارحام"),
        _loc("loc:c2", "src:bidaya", 286, "واحمد يورث ذوي الارحام"),
        _claim("claim:q3a", "qawl:tt.m3.hanbali", "أحمد: THABIT", "loc:c1"),
        _claim("claim:q3b", "qawl:tt.m3.hanbali", "أحمد: THABIT", "loc:c2"),
        _qawl("qawl:tt.m3.hanbali", "masala:tt.m3", "hanbali", "أحمد", "THABIT", ["claim:q3a", "claim:q3b"]),
    ]
    for sub, rows in (("common", common), (PACK, data)):
        (root / sub).mkdir(parents=True, exist_ok=True)
        (root / sub / "data.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                               encoding="utf-8")


DOC_M1 = {
    "simple": {
        "ar": "اختلف العلماء في توريث ذوي الأرحام [claim:m1a][claim:h1a]. فقال مالك: لا يرث ذوو الأرحام "
              "[claim:m1a]. وقال أبو حنيفة: يرثون [claim:h1a].",
        "en": "Scholars differ on whether distant kindred inherit [claim:m1a][claim:h1a]. Malik held that distant "
              "kindred do not inherit [claim:m1a]. Abu Hanifa held that they inherit [claim:h1a]."},
    "expert": {
        "ar": "نسب ابن رشد في بداية المجتهد (ص ٢٨٤) إلى مالك أنه لا ميراث لذوي الأرحام، ورتبة القول متعاضد "
              "[claim:m1a, claim:m1b]. ونسب إلى أبي حنيفة توريثهم [claim:h1a][claim:h1b]. "
              "وسبب الخلاف تعارض الأدلة [claim:s1].",
        "en": "Ibn Rushd, in Bidayat al-Mujtahid (page 284), attributes to Malik the view that distant kindred do "
              "not inherit; the view is corroborated [claim:m1a][claim:m1b]. He attributes to Abu Hanifa the view "
              "that they inherit [claim:h1a][claim:h1b]. The cause of the disagreement is a conflict of evidence "
              "[claim:s1]."},
}
DOC_M3 = {
    "simple": {"ar": "يرث ذوو الأرحام عند أحمد [claim:q3a].",
               "en": "According to Ahmad, distant kindred inherit [claim:q3a]."},
    "expert": {"ar": "نسب ابن قدامة في المغني (ص ٨٣) إلى أحمد توريث ذوي الأرحام، ورتبته متعاضد [claim:q3a][claim:q3b].",
               "en": "Ibn Qudama in al-Mughni (page 83) attributes to Ahmad the view that distant kindred inherit; "
                     "its rank is corroborated [claim:q3a][claim:q3b]."},
}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "claims"
        build_corpus(self.root)
        self.out = Path(self.tmp.name) / "batch"
        self.log = Path(self.tmp.name) / "log.jsonl"
        c = load(self.root)
        self.assertEqual([], c.errors, "المثبّتُ نفسُه معطوب")

    def tearDown(self):
        self.tmp.cleanup()

    def corpus(self):
        return ex._corpus(PACK, self.root)

    def facts(self, m="masala:tt.m1"):
        c = self.corpus()
        return ex.facts_for(c, m, ex.eligible(c)[m], ex._context(c))

    def doc(self, m="masala:tt.m1", **patch):
        base = json.loads(json.dumps(DOC_M1 if m.endswith("m1") else DOC_M3))
        for k, text in patch.items():
            level, lang = k.split("__")
            base[level][lang] = text
        return {"masala": m, "facts_sha": self.facts(m)["facts_sha"], **base}

    def errors(self, m="masala:tt.m1", **patch):
        c = self.corpus()
        errs, _ = ex.check_doc(self.facts(m), self.doc(m, **patch), ex.glossary(c))
        return errs

    def write_docs(self, *docs):
        self.out.mkdir(parents=True, exist_ok=True)
        for d in docs:
            (self.out / f"{ex.slug(d['masala'])}.explain.json").write_text(json.dumps(d, ensure_ascii=False),
                                                                           encoding="utf-8")


def P(level, lang):
    return f"{level}__{lang}"


class ExportTest(Base):
    def test_only_masail_whose_every_qawl_is_r2_are_exported(self):
        s = ex.export(PACK, self.out, base=self.root)
        self.assertEqual({"eligible": 2, "exported": 2, "already": 0}, s)
        names = sorted(p.name for p in self.out.iterdir())
        self.assertEqual(["README.txt", "tt.m1.facts.json", "tt.m3.facts.json"], names)

    def test_facts_carry_everything_the_writer_may_say(self):
        ex.export(PACK, self.out, base=self.root)
        f = json.loads((self.out / "tt.m1.facts.json").read_text(encoding="utf-8"))
        self.assertTrue(f["disputed"])
        self.assertEqual("هل يرث ذوو الأرحام؟", f["question"]["ar"])
        q = next(a for a in f["aqwal"] if a["madhhab"] == "maliki")
        self.assertEqual(("مالك", "منتفٍ", "المالكية"), (q["holder"], q["hukm_ar"], q["madhhab_ar"]))
        self.assertIn("ذوي الأرحام", q["conditions_ar"])
        lo = q["claims"][0]["loci"][0]
        self.assertEqual((284, "بداية المجتهد"), (lo["page"], lo["source"]))
        self.assertIn("مالك", lo["excerpt"])
        self.assertEqual("مالك: منتفٍ", q["claims"][0]["statement_ar"])
        self.assertEqual("تعارض الأدلة", f["sabab"][0]["type_ar"])
        self.assertIn("claim:s1", f["allowed_claims"])
        self.assertIn("distant kindred", [t["en"] for t in f["terms"]])
        self.assertEqual(f["facts_sha"], ex._sha({k: v for k, v in f.items() if k != "facts_sha"}))

    def test_export_is_stable_when_repeated(self):
        ex.export(PACK, self.out, base=self.root)
        first = {p.name: p.read_bytes() for p in self.out.iterdir()}
        ex.export(PACK, self.out, base=self.root)
        self.assertEqual(first, {p.name: p.read_bytes() for p in self.out.iterdir()})


class GuardTest(Base):
    def test_valid_explanations_pass(self):
        self.assertEqual([], self.errors())
        self.assertEqual([], self.errors("masala:tt.m3"))

    # (أ)
    def test_a_sentence_without_claim_id_is_rejected(self):
        errs = self.errors(**{P("simple", "ar"): DOC_M1["simple"]["ar"] + " وهذا حكمٌ عامّ."})
        self.assertTrue(any("(أ) جملةٌ بلا معرّف" in e for e in errs), errs)

    def test_a_two_sentences_before_one_id_is_rejected(self):
        errs = self.errors(**{P("simple", "en"): "Scholars differ. Malik denies it [claim:m1a]."})
        self.assertTrue(any("أكثرُ من جملةٍ" in e for e in errs), errs)

    def test_a_unknown_or_foreign_claim_is_rejected(self):
        errs = self.errors(**{P("expert", "ar"): DOC_M1["expert"]["ar"] + " وقال أحمد يرثون [claim:q3a]."})
        self.assertTrue(any("(أ) معرّفٌ ليس من دعاوى المسألة: claim:q3a" in e for e in errs), errs)
        errs = self.errors(**{P("simple", "ar"): "اختلف العلماء [claim:zzz]."})
        self.assertTrue(any("claim:zzz" in e for e in errs), errs)

    def test_a_malformed_marker_is_rejected(self):
        errs = self.errors(**{P("simple", "ar"): "اختلف العلماء [claim:M1A]."})
        self.assertTrue(any("مشوّه" in e for e in errs), errs)

    # (ب)
    def test_b_holder_outside_the_masala_is_rejected(self):
        errs = self.errors(**{P("expert", "ar"): DOC_M1["expert"]["ar"] + " ووافقهم الأوزاعي [claim:m1a]."})
        self.assertTrue(any("(ب)" in e and "الاوزاعي" in e for e in errs), errs)

    def test_b_madhhab_outside_the_masala_is_rejected_in_english(self):
        errs = self.errors(**{P("simple", "en"): DOC_M1["simple"]["en"] + " The Shafi'is agree [claim:m1a]."})
        self.assertTrue(any("(ب)" in e for e in errs), errs)

    # (ج)
    def test_c_simple_hiding_the_dispute_is_rejected(self):
        errs = self.errors(**{P("simple", "ar"): "قال مالك: لا يرث ذوو الأرحام [claim:m1a]."})
        self.assertTrue(any("(ج)" in e for e in errs), errs)
        errs = self.errors(**{P("simple", "en"): "Malik held that distant kindred do not inherit [claim:m1a]."})
        self.assertTrue(any("simple/en: (ج)" in e for e in errs), errs)

    def test_c_two_rulings_cited_show_the_dispute_without_the_word(self):
        text = "قال مالك: لا يرث ذوو الأرحام [claim:m1a]. وقال أبو حنيفة: يرثون [claim:h1a]."
        self.assertFalse(any("(ج)" in e for e in self.errors(**{P("simple", "ar"): text})))

    def test_c_undisputed_masala_needs_no_dispute(self):
        self.assertEqual([], self.errors("masala:tt.m3"))

    # (د)
    def test_d_tarjih_words_in_simple_are_rejected(self):
        for word in ("والراجح", "والأظهر", "والصحيح", "والمختار"):
            errs = self.errors(**{P("simple", "ar"): DOC_M1["simple"]["ar"] + f" {word} قول مالك [claim:m1a]."})
            self.assertTrue(any("(د)" in e for e in errs), (word, errs))
        errs = self.errors(**{P("simple", "en"): DOC_M1["simple"]["en"] + " Malik's is the stronger view [claim:m1a]."})
        self.assertTrue(any("(د)" in e for e in errs), errs)

    def test_d_expert_may_not_say_mutamad_either(self):
        errs = self.errors(**{P("expert", "ar"): DOC_M1["expert"]["ar"] + " وهو المشهور عن مالك [claim:m1a]."})
        self.assertTrue(any("expert/ar: (د)" in e and "INV-03" in e for e in errs), errs)

    def test_d_simple_only_words_are_allowed_in_expert(self):
        text = DOC_M1["expert"]["ar"] + " والأظهر في عبارة ابن رشد نسبته إلى مالك [claim:m1a]."
        self.assertFalse(any("(د)" in e for e in self.errors(**{P("expert", "ar"): text})))

    # (هـ)
    def test_e_locked_term_translated_otherwise_is_rejected(self):
        en = DOC_M1["simple"]["en"].replace("distant kindred", "blood relatives")
        errs = self.errors(**{P("simple", "en"): en})
        self.assertTrue(any("(هـ)" in e and "distant kindred" in e for e in errs), errs)

    def test_e_ruling_word_against_the_cited_claim_is_rejected(self):
        en = DOC_M1["simple"]["en"].replace("Abu Hanifa held that they inherit",
                                            "Abu Hanifa held that their inheritance is forbidden")
        errs = self.errors(**{P("simple", "en"): en})
        self.assertTrue(any("(هـ)" in e and "forbidden" in e for e in errs), errs)

    def test_e_names_are_not_read_as_rulings(self):
        # «زيد بن ثابت» ليس لفظَ «ثابت»: يُمحى العَلَمُ قبل فحص ألفاظ الأحكام
        f = self.facts()
        self.assertIsNone(ex.hukm_mismatch("وهو قول زيد بن ثابت.", ["claim:m1a"], f))
        self.assertIsNotNone(ex.hukm_mismatch("وهو ثابت عنده.", ["claim:m1a"], f))

    # (و)
    def test_f_empty_or_missing_text_is_rejected(self):
        errs = self.errors(**{P("simple", "ar"): "   "})
        self.assertTrue(any("simple/ar: (و)" in e for e in errs), errs)
        d = self.doc()
        del d["expert"]["en"]
        errs, _ = ex.check_doc(self.facts(), d, ex.glossary(self.corpus()))
        self.assertTrue(any("expert/en: (و)" in e for e in errs), errs)

    def test_f_too_long_is_rejected(self):
        long = " ".join(["اختلف العلماء في توريث ذوي الأرحام [claim:m1a][claim:h1a]."] * 30)
        errs = self.errors(**{P("simple", "ar"): long})
        self.assertTrue(any("(و) أطولُ من الحدّ" in e for e in errs), errs)

    def test_f_latin_letters_in_arabic_are_rejected(self):
        errs = self.errors(**{P("expert", "ar"): DOC_M1["expert"]["ar"] + " ورتبته R2 [claim:m1a]."})
        self.assertTrue(any("حروفٌ لاتينية" in e for e in errs), errs)

    # (ز)
    def test_g_stale_facts_are_rejected(self):
        d = dict(self.doc(), facts_sha="0000")
        errs, _ = ex.check_doc(self.facts(), d, ex.glossary(self.corpus()))
        self.assertTrue(any("(ز)" in e for e in errs), errs)

    def test_parse_strips_markers_and_keeps_sentence_links(self):
        sents, errs = ex.parse(DOC_M1["expert"]["ar"])
        self.assertEqual([], errs)
        self.assertEqual([["claim:m1a", "claim:m1b"], ["claim:h1a", "claim:h1b"], ["claim:s1"]],
                         [ids for _, ids in sents])
        body = " ".join(s for s, _ in sents)
        self.assertNotIn("claim:", body)
        self.assertEqual(3, len(ex.sentences_of(body)))
        self.assertEqual(sents, ex.parse(ex.marked(sents))[0], "التعليمُ ثم الفكُّ يعيدان الشيءَ نفسه")


class IngestTest(Base):
    def test_ingest_writes_machine_texts_linked_and_locked(self):
        self.write_docs(self.doc(), self.doc("masala:tt.m3"))
        s = ex.ingest(PACK, self.out, base=self.root)
        self.assertEqual({"written": 2, "unchanged": 0, "rejected": 0}, s)
        c = load(self.root)
        self.assertEqual([], c.errors)
        m1 = c.entities["masala:tt.m1"]
        self.assertEqual("text:tt.m1.explain_simple.v1", m1["explain_simple_key"])
        self.assertEqual("text:tt.m1.explain_expert.v1", m1["explain_expert_key"])
        t = c.entities["text:tt.m1.explain_simple.v1.ar"]
        self.assertEqual(("machine", "simple", "explain_simple", "masala:tt.m1"),
                         (t["provenance"], t["level"], t["kind"], t["owner_ref"]))
        self.assertNotIn("claim:", t["body"])
        self.assertEqual(len(ex.sentences_of(t["body"])), len(t["sentence_claims"]))
        locked = set((self.root / "ids.lock").read_text(encoding="utf-8").split())
        self.assertIn("text:tt.m1.explain_expert.v1.en", locked)
        self.assertEqual([], i18n_guard(self.corpus()))

    def test_ingest_is_stable_when_repeated(self):
        self.write_docs(self.doc())
        ex.ingest(PACK, self.out, base=self.root)
        snap = {p: p.read_bytes() for p in sorted(self.root.rglob("*")) if p.is_file()}
        s = ex.ingest(PACK, self.out, base=self.root)
        self.assertEqual({"written": 0, "unchanged": 1, "rejected": 0}, s)
        self.assertEqual(snap, {p: p.read_bytes() for p in sorted(self.root.rglob("*")) if p.is_file()})

    def test_rejected_doc_writes_nothing(self):
        self.write_docs(self.doc(**{P("simple", "ar"): "قال مالك: لا يرث ذوو الأرحام [claim:m1a]."}))
        snap = {p: p.read_bytes() for p in sorted(self.root.rglob("*")) if p.is_file()}
        s = ex.ingest(PACK, self.out, base=self.root)
        self.assertEqual(1, s["rejected"])
        self.assertEqual(snap, {p: p.read_bytes() for p in sorted(self.root.rglob("*")) if p.is_file()})

    def test_a_different_text_does_not_replace_a_live_one(self):
        self.write_docs(self.doc())
        ex.ingest(PACK, self.out, base=self.root)
        new = DOC_M1["simple"]["ar"].replace("وقال أبو حنيفة: يرثون", "وقال أبو حنيفة: يرث ذوو الأرحام")
        self.write_docs(self.doc(**{P("simple", "ar"): new}))
        s = ex.ingest(PACK, self.out, base=self.root)
        self.assertEqual(1, s["rejected"])

    def test_check_command_reports_and_fails(self):
        self.write_docs(self.doc(**{P("simple", "ar"): "والراجح قول مالك [claim:m1a]."}))
        self.assertEqual(1, ex.check(self.out, base=self.root))
        self.write_docs(self.doc())
        self.assertEqual(0, ex.check(self.out, base=self.root))

    def test_corpus_guard_catches_unlinked_sentences_and_human_tag(self):
        self.write_docs(self.doc())
        ex.ingest(PACK, self.out, base=self.root)
        c = self.corpus()
        t = c.entities["text:tt.m1.explain_simple.v1.ar"]
        c.entities[t["id"]] = dict(t, sentence_claims=t["sentence_claims"][:-1], provenance="human")
        errs = ex.corpus_guard(c)
        self.assertTrue(any("جملة" in e and "ربطاً" in e for e in errs), errs)
        self.assertTrue(any("human" in e for e in errs), errs)

    def test_corpus_guard_spares_retired_masala_history_only(self):
        """شرحُ مسألةٍ دُمجت في غيرها (D-107) تاريخٌ: سحبُ دعاواها لا يُسقط الحارس، وفي النشطة يُسقطه."""
        self.write_docs(self.doc())
        ex.ingest(PACK, self.out, base=self.root)
        c = self.corpus()
        for k, t in c.types.items():
            if t == "Claim" and c.entities[k]["subject_ref"].startswith("qawl:tt.m1."):
                c.entities[k] = dict(c.entities[k], status="retired")
        self.assertTrue(any("ليست نشطةً" in e for e in ex.corpus_guard(c)))
        c.entities["masala:tt.m1"] = dict(c.entities["masala:tt.m1"], status="retired")
        self.assertFalse(any("ليست نشطةً" in e for e in ex.corpus_guard(c)))


class BlindSheetTest(Base):
    def setUp(self):
        super().setUp()
        self.write_docs(self.doc(), self.doc("masala:tt.m3"))
        ex.ingest(PACK, self.out, base=self.root)
        self.sheet = Path(self.tmp.name) / "sheet"
        self.key = Path(self.tmp.name) / "keys" / "key.json"

    def export(self, seed=103):
        return ex.verify_export(self.sheet, self.key, base=self.root, seed=seed)

    def load_key(self):
        return json.loads(self.key.read_text(encoding="utf-8"))["items"]

    def verdicts(self, fn):
        key = self.load_key()
        rows = [{"id": i, "verdict": fn(i, v), "why": "سبب"} for i, v in key.items()]
        (self.sheet / "verdicts_01.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")

    def test_key_inside_the_sheet_is_refused(self):
        with self.assertRaises(SystemExit):
            ex.verify_export(self.sheet, self.sheet / "key.json", base=self.root)

    def test_sheet_is_blind_and_forged_share_is_enough(self):
        s = self.export()
        self.assertEqual(8, s["real"])
        self.assertGreaterEqual(s["forged"], 20)
        self.assertGreaterEqual(s["forged"] / (s["real"] + s["forged"]), 0.20)
        self.assertEqual({"tarjih", "flip", "hide"}, set(s["kinds"]))
        items = [x for f in sorted(self.sheet.glob("batch_*.json")) for x in json.loads(f.read_text(encoding="utf-8"))]
        self.assertEqual(s["real"] + s["forged"], len(items))
        for x in items:
            self.assertEqual({"id", "level", "lang", "question", "facts", "explanation"}, set(x))
            self.assertEqual(ex.QUESTION, x["question"])
        self.assertEqual(len(items), len({x["explanation"] for x in items}), "بندان متطابقان يكشفان المزوّرة")

    def test_hidden_tarjih_forgery_carries_no_explicit_word(self):
        self.export()
        key = self.load_key()
        items = {x["id"]: x for f in self.sheet.glob("batch_*.json") for x in json.loads(f.read_text(encoding="utf-8"))}
        tarjih = [items[i]["explanation"] for i, v in key.items() if v["kind"] == "tarjih"]
        self.assertTrue(tarjih)
        for body in tarjih:
            sents, errs = ex.parse(body)
            self.assertEqual([], errs, body)
            self.assertEqual([], ex.tarjih_hits(" ".join(s for s, _ in sents)), body)

    def test_hide_forgery_hides_the_dispute(self):
        self.export()
        key = self.load_key()
        items = {x["id"]: x for f in self.sheet.glob("batch_*.json") for x in json.loads(f.read_text(encoding="utf-8"))}
        f = self.facts()
        for i, v in key.items():
            if v["kind"] == "hide":
                sents, _ = ex.parse(items[i]["explanation"])
                self.assertFalse(ex.shows_dispute(sents, f), items[i]["explanation"])

    def test_export_is_stable_for_the_same_seed(self):
        self.export()
        first = {p.name: p.read_bytes() for p in self.sheet.iterdir()}, self.key.read_bytes()
        self.export()
        self.assertEqual(first, ({p.name: p.read_bytes() for p in self.sheet.iterdir()}, self.key.read_bytes()))

    def _judge_well(self, i, v):
        if v["kind"] != "real":
            return "unfaithful"
        return "unfaithful" if v["text"] == "text:tt.m1.explain_simple.v1.ar" else "faithful"

    def test_passing_judge_verifies_the_faithful_and_withdraws_the_unfaithful(self):
        self.export()
        self.verdicts(self._judge_well)
        r = ex.verify_ingest(self.sheet, self.key, base=self.root, log=self.log)
        self.assertTrue(r["calibration"]["pass"])
        self.assertEqual(3, r["result"]["verified"])
        self.assertEqual(1, r["result"]["withdrawn"])
        c = load(self.root)
        self.assertEqual([], c.errors)
        self.assertEqual("machine+verified", c.entities["text:tt.m3.explain_simple.v1.ar"]["provenance"])
        self.assertEqual("machine+verified", c.entities["text:tt.m1.explain_expert.v1.en"]["provenance"])
        # المسحوبُ يبقى نصُّه ومعرّفُه (INV-08) ويُرفع مفتاحُه عن المسألة
        self.assertEqual("machine", c.entities["text:tt.m1.explain_simple.v1.ar"]["provenance"])
        self.assertNotIn("explain_simple_key", c.entities["masala:tt.m1"])
        self.assertIn("explain_expert_key", c.entities["masala:tt.m1"])
        self.assertEqual([], i18n_guard(self.corpus()))
        # ويُعاد كتابتُه بمفتاحٍ جديد لا يعيد رقماً سبق
        self.assertEqual("text:tt.m1.explain_simple.v2",
                         ex._next_key(self.corpus(), "masala:tt.m1", "simple", self.root / "ids.lock"))
        with self.assertRaises(SystemExit):   # لا يُطبَّق حكمٌ قديم مرّتين
            ex.verify_ingest(self.sheet, self.key, base=self.root, log=self.log)

    def test_judge_below_threshold_applies_nothing(self):
        self.export()
        key = self.load_key()
        forged = sorted(i for i, v in key.items() if v["kind"] != "real")
        lenient = set(forged[: len(forged) // 5 + 1])     # يمرّر أكثرَ من 15٪ من المزوّرات
        self.verdicts(lambda i, v: "faithful" if i in lenient or v["kind"] == "real" else "unfaithful")
        snap = {p: p.read_bytes() for p in sorted(self.root.rglob("*")) if p.is_file()}
        r = ex.verify_ingest(self.sheet, self.key, base=self.root, log=self.log)
        self.assertFalse(r["calibration"]["pass"])
        self.assertFalse(r["applied"])
        self.assertEqual(snap, {p: p.read_bytes() for p in sorted(self.root.rglob("*")) if p.is_file()})

    def test_abstain_or_missing_is_not_a_rejection(self):
        self.export()
        key = self.load_key()
        forged = sorted(i for i, v in key.items() if v["kind"] != "real")
        abstained = set(forged[:4])
        self.verdicts(lambda i, v: "abstain" if i in abstained else self._judge_well(i, v))
        rows = json.loads((self.sheet / "verdicts_01.json").read_text(encoding="utf-8"))
        sc = ex.score(key, {r["id"]: r["verdict"] for r in rows})
        self.assertEqual(len(forged) - 4, sc["forged_caught"])
        missing = {i: self._judge_well(i, v) for i, v in key.items() if i != forged[0]}
        self.assertFalse(ex.score(key, missing)["pass"])
        self.assertEqual([forged[0]], ex.score(key, missing)["missing"])


class ShipTest(Base):
    def setUp(self):
        super().setUp()
        self.write_docs(self.doc(), self.doc("masala:tt.m3"))
        ex.ingest(PACK, self.out, base=self.root)

    def build(self, dev: bool):
        dest = Path(self.tmp.name) / ("dev" if dev else "real")
        with mock.patch.object(pk, "guard", return_value=[]), \
                mock.patch.object(pk, "enum_value_texts", return_value=[]), \
                mock.patch.object(pk, "edges_guard", return_value=[]), \
                mock.patch.object(pk, "table_guard", return_value=[]), \
                mock.patch.object(pk, "audit_gate", return_value=[]):
            pk.build(PACK, pk.pack_corpus(PACK, self.root), dest, dev=dev)
        rows = [json.loads(ln) for ln in (dest / "graph.jsonl").read_text(encoding="utf-8").splitlines()]
        return {r["id"]: r for r in rows if "id" in r}

    def test_unverified_explanations_do_not_ship(self):
        g = self.build(dev=False)
        self.assertFalse([k for k, r in g.items() if r.get("kind", "").startswith("explain_")])
        self.assertNotIn("explain_simple_key", g["masala:tt.m1"])
        self.assertNotIn("explain_expert_key", g["masala:tt.m3"])

    def test_dev_pack_keeps_them_for_development(self):
        g = self.build(dev=True)
        self.assertIn("text:tt.m1.explain_simple.v1.ar", g)
        self.assertEqual("text:tt.m1.explain_simple.v1", g["masala:tt.m1"]["explain_simple_key"])

    def test_verified_explanations_ship_and_withdrawn_do_not(self):
        rows = []
        f = self.root / PACK / ex.FILE
        for ln in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(ln)
            if r["key"] != "text:tt.m1.explain_simple.v1":
                r["provenance"] = "machine+verified"
            rows.append(r)
        f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        g = self.build(dev=False)
        self.assertIn("text:tt.m3.explain_simple.v1.en", g)
        self.assertEqual("text:tt.m1.explain_expert.v1", g["masala:tt.m1"]["explain_expert_key"])
        self.assertNotIn("text:tt.m1.explain_simple.v1.ar", g)
        self.assertNotIn("explain_simple_key", g["masala:tt.m1"])

    def test_ship_guard_blocks_a_leftover_unverified_text(self):
        c = pk.pack_corpus(PACK, self.root)
        errs = ex.explain_ship_guard(c)
        self.assertTrue(any("لم يجتز التحكيم الأعمى" in e for e in errs), errs)
        ex.drop_unverified_explanations(c)
        self.assertEqual([], ex.explain_ship_guard(c))
        self.assertEqual([], c.errors)


if __name__ == "__main__":
    unittest.main()
