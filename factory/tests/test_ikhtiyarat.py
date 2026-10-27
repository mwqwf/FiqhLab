"""MT.2 (D-135): اختياراتُ ابن تيمية من «الاختيارات الفقهيّة» — الحصادُ الحتميّ على عيّنةٍ بصيغة المخزن، والمطابقةُ
المعجميّةُ إلى مسائل الحزمة، والورقةُ العمياءُ بمزوّراتها الثلاث، والتطبيقُ الذي يرفض معايرةً دون 85٪ ويكتب
`Locus` + `Claim{ikhtiyar}` + `Ikhtiyar` صالحةً في المدوّنة تحت حرّاس `claims` و`trust` و`ulama`. بلا شبكة.
"""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import ikhtiyarat as ik, lint_claims, trust
from fiqhlab_factory.arabic import normalize
from fiqhlab_factory.claims import Corpus, check_id_lock, load, write_lock
from fiqhlab_factory.trust import excerpt_hash
from fiqhlab_factory.ulama import guard as ulama_guard

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "al-ikhtiyarat-al-fiqhiyya.sample.jsonl"
KITAB = ["كتاب الصلاة", "الباب الأول"]
P = "p"
# المسائلُ: (المعرّف، العنوان، السؤال، [(المذهب، الحكم، مقتطفُ القول في كتاب المقارنة)])
MASAIL = [
    ("duaa_ruku", "الدعاء في الركوع", "هل يجوز الدعاء في الركوع؟",
     [("maliki", "MAKRUH", "فكره ذلك مالك الدعاء في الركوع"), ("other", "JAIZ", "وقالت طائفة يجوز الدعاء في الركوع")]),
    ("qunut_fajr", "القنوت في صلاة الفجر", "هل يسن القنوت في صلاة الفجر؟",
     [("shafii", "MANDUB", "وقال الشافعي القنوت في الصبح سنة"), ("hanafi", "MUNTAFI", "وقال ابو حنيفة لا قنوت في الفجر")]),
    ("tashahhud_awwal", "التشهد الأول", "هل يجب التشهد الأول في الصلاة؟",
     [("hanbali", "WAJIB", "وقال احمد التشهد الاول واجب"), ("shafii", "MANDUB", "وقال الشافعي التشهد الاول سنة")]),
    ("jam_matar", "الجمع بين الصلاتين للمطر", "هل يجوز الجمع بين الصلاتين للمطر؟",
     [("maliki", "JAIZ", "وقال مالك يجوز الجمع بين الصلاتين للمطر"), ("hanafi", "LA_YAJUZ", "وقال ابو حنيفة لا يجمع للمطر")]),
]
HOLDER = {"maliki": "مالك", "other": "طائفة", "shafii": "الشافعي", "hanafi": "أبو حنيفة", "hanbali": "أحمد"}


def text(key, owner, kind, body):
    return {"entity": "Text", "id": key + ".ar", "key": key, "owner_ref": owner, "kind": kind, "lang": "ar",
            "level": "student", "body": body, "provenance": "human", "source_lang": "ar"}


def build(root: Path) -> Path:
    """مدوّنةٌ صغيرة لحزمة `p` (كتاب الصلاة) ومخزنُ كتابَين: المقارنةُ `bk` والاختياراتُ من العيّنة."""
    common = [
        {"entity": "Bab", "id": f"bab:{P}", "name_key": f"text:bab.{P}"}, text(f"text:bab.{P}", f"bab:{P}", "name", "الصلاة"),
        {"entity": "Source", "id": "src:bk", "title": "كتاب المقارنة", "author": "مؤلف", "role": ["comparative"],
         "edition": "طبعة", "text_origin": "author", "license": "public-domain", "shippable_text": True},
        {"entity": "Source", "id": ik.SOURCE, "title": "الاختيارات الفقهية", "author": "البعلي", "death_ah": 803,
         "role": ["ikhtiyar"], "edition": "1329هـ", "text_origin": "author", "license": "unverified", "shippable_text": False},
        {"entity": "Alim", "id": ik.ALIM, "name_key": "text:alim.ibn-taymiyya", "era": "mutaqaddim", "death_ah": 728,
         "affiliation": "hanbali"},
        text("text:alim.ibn-taymiyya", ik.ALIM, "name", "ابن تيمية"),
    ]
    pack, page_bk = [], []
    for i, (slug, title, q, qawls) in enumerate(MASAIL, 1):
        mid = f"masala:{P}.b1.{slug}"
        pack += [{"entity": "Masala", "id": mid, "bab_id": f"bab:{P}", "title_key": f"text:{P}.b1.{slug}.t",
                  "question_key": f"text:{P}.b1.{slug}.q", "status": "active", "variables": []},
                 text(f"text:{P}.b1.{slug}.t", mid, "title", title), text(f"text:{P}.b1.{slug}.q", mid, "question", q)]
        for madhhab, hukm, ex in qawls:
            qid, lid, cid = f"qawl:{P}.b1.{slug}.{madhhab}", f"loc:{slug}.{madhhab}", f"claim:{slug}.{madhhab}"
            pack += [{"entity": "Locus", "id": lid, "source_id": "src:bk", "path": KITAB, "page": 10 + i, "excerpt": ex,
                      "excerpt_hash": excerpt_hash(ex)},
                     {"entity": "Claim", "id": cid, "kind": "attribution", "subject_ref": qid, "statement": HOLDER[madhhab],
                      "locus_ids": [lid], "trust": "R1", "status": "active", "verifier": {"models": ["m"], "agree": True}},
                     {"entity": "Qawl", "id": qid, "masala_id": mid, "madhhab": madhhab, "holder": HOLDER[madhhab],
                      "rank_in_madhhab": "unknown", "ruling": {"hukm": hukm, "conditions": {"const": True}},
                      "trust": "R1", "claims": [cid]}]
            page_bk.append({"path": KITAB, "page": 10 + i, "origin": "author", "text": ex + " وهو مذهبه"})
    for rel, rows in (("claims/common/c.jsonl", common), (f"claims/{P}/x.jsonl", pack), ("store/bk.jsonl", page_bk)):
        f = root / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    shutil.copy(FIXTURE, root / "store" / f"{ik.SOURCE.split(':', 1)[1]}.jsonl")
    (root / "qa").mkdir()
    return root / "store"


class SentencesTest(unittest.TestCase):
    def test_patterns_and_inferred_hukm(self):
        got = {s["kind"]: s for s in ik.sentences(normalize(
            "واختار الشيخ أن القنوت في صلاة الفجر غير مسنون * والأظهر وجوب التشهد الأول * ولا يجوز الكلام في الصلاة * "
            "واختار جواز الجمع للمطر * ويستحب رفع اليدين * والصحيح أنه لا يجب بل يستحب"))}
        self.assertEqual({"ikhtara_shaykh", "azhar", "la_yajuz", "ikhtara", "yustahabb", "sahih"}, set(got))
        self.assertEqual("MUNTAFI", got["ikhtara_shaykh"]["hukm"])          # «غير مسنون» سالبُ الاستحباب
        self.assertEqual("WAJIB", got["azhar"]["hukm"])
        self.assertEqual("LA_YAJUZ", got["la_yajuz"]["hukm"])
        self.assertEqual("JAIZ", got["ikhtara"]["hukm"])
        self.assertEqual("MANDUB", got["sahih"]["hukm"])                    # «لا يجب بل يستحب» ⇐ ما بعد «بل»
        self.assertEqual(ik.WEAK, got["yustahabb"]["strength"])
        self.assertEqual(1.0, got["azhar"]["strength"])

    def test_verb_inside_an_explicit_sentence_is_not_a_second_candidate(self):
        got = ik.sentences(normalize("واختار الشيخ أنه يجب الوتر على من يقرأ القرآن"))
        self.assertEqual(["ikhtara_shaykh"], [s["kind"] for s in got])
        self.assertEqual("WAJIB", got[0]["hukm"])

    def test_lexical_terms_strip_tools_and_hukm_words(self):
        self.assertEqual({"دعاء", "ركوع"}, ik.terms("هل يجوز الدعاء في الركوع؟"))
        self.assertEqual({"جمع", "صلا", "مطر"}, ik.terms("واختار جواز الجمع بين الصلاتين للمطر"))   # «الصلاتين» و«صلاة» جذعٌ واحد


class GenericTermsTest(unittest.TestCase):
    def test_a_term_shared_by_a_fifth_of_the_pack_no_longer_links_alone(self):
        # عشرُ مسائل: «صلا» في ثلاثٍ منها (30٪) و«تشهد» في واحدة — فالعامُّ يسقط ولا تبقى مسألةٌ بلا مصطلح
        index = {f"masala:p.b1.m{i}": {"صلا": 3, f"مصطلح{i}": 2} for i in range(3)}
        index.update({f"masala:p.b1.n{i}": {f"اخر{i}": 2, f"ثان{i}": 1} for i in range(7)})
        index["masala:p.b1.m0"]["تشهد"] = 3
        self.assertEqual({"صلا"}, ik.generic_terms(index))
        self.assertEqual(set(), ik.generic_terms(dict(list(index.items())[:5])))       # حزمةٌ صغيرة: لا حكمَ بالعموم
        stripped = {mid: {t: n for t, n in w.items() if t not in ik.generic_terms(index)} for mid, w in index.items()}
        self.assertEqual([], ik.match_masala("ولا يجوز تأخير الصلاة عن وقتها", stripped))
        self.assertEqual("masala:p.b1.m0", ik.match_masala("واختار الشيخ وجوب التشهد", stripped)[0][1])


class HarvestTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.store = build(self.root)
        self.cand = self.root / "qa" / "ikhtiyarat_candidates.jsonl"
        self.rows = ik.harvest(P, claims_dir=self.root / "claims", store=self.store)

    def tearDown(self):
        self.tmp.cleanup()

    def by_kind(self, kind):
        return [r for r in self.rows if r["kind"] == kind]

    def test_candidates_link_to_masala_and_qawl_with_visible_score_and_reason(self):
        want = {"yajuz": ("duaa_ruku", "other"), "la_yukrah": ("duaa_ruku", "other"),   # «…ولا يكره» ذيلُ الجملة نفسِها
                "ikhtara_shaykh": ("qunut_fajr", "hanafi"), "azhar": ("tashahhud_awwal", "hanbali"),
                "ikhtara": ("jam_matar", "maliki")}
        for kind, (slug, madhhab) in want.items():
            with self.subTest(kind):
                (r,) = self.by_kind(kind)
                self.assertEqual((f"masala:{P}.b1.{slug}", f"qawl:{P}.b1.{slug}.{madhhab}", "qawl", "hukm"),
                                 (r["masala_id"], r["qawl_id"], r["scope"], r["link"]))
                self.assertGreaterEqual(r["score"], ik.MIN_SCORE)
                self.assertIn("مطابقة", r["reason"])
                self.assertIn(ik.KIND_AR[kind], r["reason"])
                self.assertEqual(ik.ALIM, r["alim_id"])
        self.assertLess(self.by_kind("yajuz")[0]["confidence"], self.by_kind("yajuz")[0]["score"])   # فعلٌ مجرّد

    def test_excerpt_is_verbatim_from_the_store(self):
        page40 = next(json.loads(ln) for ln in FIXTURE.read_text(encoding="utf-8").splitlines() if '"page": 40' in ln
                      and '"origin": "author"' in ln)["text"]
        for r in self.rows:
            if r["page"] == 40:
                self.assertIn(normalize(r["excerpt"]), normalize(page40))
                self.assertIn(r["shown"].split()[0], page40)   # حرفيٌّ بهمزاته (INV-01)
                self.assertNotEqual(r["shown"], "")

    def test_unlinked_sentence_stays_a_candidate_without_entering_the_sheet(self):
        (r,) = self.by_kind("la_yajuz")
        self.assertIn("يتكلم", r["excerpt"])
        self.assertEqual(("unlinked", None, None, "LA_YAJUZ"), (r["scope"], r["masala_id"], r["qawl_id"], r["hukm"]))
        self.assertIn("لا مسألةَ", r["reason"])
        ik.write_candidates(self.rows, self.cand)
        self.assertNotIn(r["excerpt"], [p["excerpt"] for p in ik.pending(P, self.cand, self.root)])

    def test_margin_and_other_kitab_are_never_read(self):
        joined = " ".join(r["excerpt"] for r in self.rows)
        self.assertNotIn("وجوب الدعاء", joined)       # حاشيةُ المحقّق
        self.assertNotIn("الزكاه", normalize(joined))  # كتابٌ ليس من كتب الحزمة
        self.assertNotIn("الحلي", joined)

    def test_no_hukm_in_masala_is_left_to_the_arbiter(self):
        (r,) = self.by_kind("sahih")        # «الصحيح أن المسبوق يدرك الجماعة» — لا قولَ له في الحزمة
        self.assertIsNone(r["qawl_id"])
        self.assertNotEqual("qawl", r["scope"])

    def test_pack_candidates_file_keeps_other_packs(self):
        other = {"kind": "azhar", "source_id": ik.SOURCE, "page": 9, "excerpt": "x", "masala_id": "masala:faraid.m",
                 "qawl_id": None, "scope": "masala"}
        self.cand.write_text(json.dumps(other, ensure_ascii=False) + "\n", encoding="utf-8")
        ik.write_candidates(self.rows, self.cand, pack=P)
        ik.write_candidates(self.rows, self.cand, pack=P)   # إعادةُ الحصاد لا تضاعف
        rows = [json.loads(ln) for ln in self.cand.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(1, sum(r["masala_id"] == "masala:faraid.m" for r in rows))
        self.assertEqual(len(self.rows), sum(r.get("pack") == P for r in rows))

    def test_empty_pack_harvests_nothing(self):
        self.assertEqual([], ik.harvest("ghost", claims_dir=self.root / "claims", store=self.store))


class SheetTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.store = build(self.root)
        self.cand = self.root / "qa" / "ikhtiyarat_candidates.jsonl"
        ik.write_candidates(ik.harvest(P, claims_dir=self.root / "claims", store=self.store), self.cand)
        c = load(self.root / "claims")
        self.assertEqual([], c.errors)
        write_lock(c, self.root / "claims" / "ids.lock")
        self.out, self.key = self.root / "sheet", self.root / "keys" / "p.key.json"

    def tearDown(self):
        self.tmp.cleanup()

    def export(self, forged=6):
        return ik.export_sheet(P, self.out, self.key, root=self.root, candidates=self.cand, store=self.store, forged=forged)

    def key_items(self):
        return json.loads(self.key.read_text(encoding="utf-8"))["items"]

    def judge(self, name, verdict_of):
        items = self.key_items()
        (self.out / f"judge_{name}.json").write_text(json.dumps(
            [{"id": cid, "verdict": verdict_of(cid, v), "why": "اختبار"} for cid, v in items.items()], ensure_ascii=False),
            encoding="utf-8")

    def test_blind_sheet_mixes_three_forgery_kinds_and_hides_the_key(self):
        res = self.export()
        self.assertEqual(5, res["real"])
        self.assertEqual(6, res["forged"])
        items = self.key_items()
        self.assertEqual({"real", "flip", "other_masala", "other_page"}, {v["kind"] for v in items.values()})
        sheet = json.loads((self.out / "batch_01.json").read_text(encoding="utf-8"))
        self.assertEqual(11, len(sheet))
        for s in sheet:
            self.assertEqual({"id", "title", "page", "alim", "question", "qawl", "excerpt", "claim", "context"}, set(s))
        self.assertNotEqual(["real"] * 5, [items[s["id"]]["kind"] for s in sheet[:5]])    # مخلوطة
        self.assertFalse(self.key.resolve().is_relative_to(self.out.resolve()))
        brief = (self.out / "BRIEF.md").read_text(encoding="utf-8")
        self.assertIn("ابن تيمية", brief)
        # المزوّرةُ «صفحةٌ أخرى» سياقُها لا يحوي جملتَها، و«حكمٌ مقلوب» قولُها غيرُ قول الحقيقيّ نفسه
        by_id = {s["id"]: s for s in sheet}
        for cid, v in items.items():
            if v["kind"] == "other_page":
                self.assertNotIn(normalize(by_id[cid]["excerpt"]), normalize(by_id[cid]["context"]))
            if v["kind"] == "flip":
                real = [by_id[c2] for c2, v2 in items.items() if v2["kind"] == "real" and by_id[c2]["excerpt"] == by_id[cid]["excerpt"]]
                self.assertTrue(real and real[0]["qawl"] != by_id[cid]["qawl"])

    def test_calibration_below_85_percent_writes_nothing(self):
        self.export()
        self.judge("A", lambda cid, v: "accept" if v["kind"] == "real" else "reject")
        self.judge("B", lambda cid, v: "accept" if v["kind"] == "real" else "reject")
        self.judge("C", lambda cid, v: "accept")                                   # يبتلع المزوّرات كلَّها
        rep = ik.apply_sheet(P, self.out, self.key, root=self.root, candidates=self.cand)
        self.assertFalse(rep["pass"])
        self.assertFalse(rep["judges"]["C"]["pass"])
        self.assertTrue(rep["judges"]["A"]["pass"])
        self.assertEqual([], load(self.root / "claims").of("Ikhtiyar"))
        self.assertFalse(list((self.root / "claims" / P).glob("ikhtiyarat.*")))

    def test_two_judges_are_not_a_panel(self):
        self.export()
        self.judge("A", lambda cid, v: "accept" if v["kind"] == "real" else "reject")
        self.judge("B", lambda cid, v: "accept" if v["kind"] == "real" else "reject")
        rep = ik.apply_sheet(P, self.out, self.key, root=self.root, candidates=self.cand)
        self.assertFalse(rep["pass"])
        self.assertEqual([], load(self.root / "claims").of("Ikhtiyar"))

    def test_panel_consensus_writes_valid_ikhtiyar_entities(self):
        self.export()
        reject_one = lambda cid, v: "reject" if v["kind"] != "real" or "التشهد" in v["summary"] else "accept"
        self.judge("A", lambda cid, v: "accept" if v["kind"] == "real" else "reject")
        self.judge("B", lambda cid, v: "accept" if v["kind"] == "real" else "reject")
        self.judge("C", reject_one)                                                  # يردّ بنداً حقيقيّاً واحداً
        rep = ik.apply_sheet(P, self.out, self.key, root=self.root, candidates=self.cand)
        self.assertTrue(rep["pass"])
        self.assertEqual({"asked": 5, "accepted": 4, "rejected": 1, "skipped": 3}, rep["stats"])
        c = load(self.root / "claims")
        self.assertEqual([], c.errors)
        xs = c.of("Ikhtiyar")
        self.assertEqual(4, len(xs))                      # قولُ الدعاء في الركوع بموضعَين
        targets = {x["target_qawl_ids"][0] for x in xs}
        self.assertEqual({f"qawl:{P}.b1.duaa_ruku.other", f"qawl:{P}.b1.qunut_fajr.hanafi", f"qawl:{P}.b1.jam_matar.maliki"}, targets)
        for x in xs:
            k = c.entities[x["claim_id"]]
            self.assertEqual(("ikhtiyar", x["id"], "R1", "active", ik.ALIM), (k["kind"], k["subject_ref"], k["trust"], k["status"], x["alim_id"]))
            self.assertEqual(c.entities[x["target_qawl_ids"][0]]["masala_id"], x["masala_id"])
            self.assertIn("اختار ابن تيمية", k["statement"])
            self.assertEqual("harvest", k["extractor"]["model"])
            self.assertTrue(k["verifier"]["models"][0].startswith("panel:"))
            loc = c.entities[k["locus_ids"][0]]
            self.assertEqual((ik.SOURCE, excerpt_hash(loc["excerpt"])), (loc["source_id"], loc["excerpt_hash"]))
            self.assertIsNone(trust.verify_locus(loc, trust.load_store(ik.SOURCE, self.store)))   # حرفيٌّ في المخزن
            # ⛔ لا تدخل دعوى الاختيار claims القول، ورتبتُه كما هي
            self.assertNotIn(k["id"], c.entities[x["target_qawl_ids"][0]]["claims"])
        self.assertEqual({"R1"}, {trust.compute_rank(c, q, trust.verified_loci(c, self.store)) for q in c.of("Qawl")})
        # الحرّاسُ كما يشغّلها `python -m fiqhlab_factory.claims` على مدوّنةٍ: التحميلُ والقفلُ والثقةُ وترجيحاتُ العلماء
        self.assertEqual([], ulama_guard(c))
        self.assertEqual([], trust.guard(c, self.store))
        lock = self.root / "claims" / "ids.lock"
        self.assertTrue(all("غير مسجَّل" in e for e in check_id_lock(c, lock)))
        write_lock(c, lock)
        self.assertEqual([], check_id_lock(c, lock))
        self.assertIn(xs[0]["id"], lock.read_text(encoding="utf-8").split())
        # الملفُّ في الحزمة، والمردودُ في الطابور، ولا يُسأل ثانيةً عمّا كُتب
        (f,) = list((self.root / "claims" / P).glob("ikhtiyarat.*.jsonl"))
        self.assertEqual("ikhtiyarat.al_ikhtiyarat_al_fiqhiyya.jsonl", f.name)
        self.assertIn(ik.REJECTED, (self.root / "qa" / "review_queue.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(["azhar"], [r["kind"] for r in ik.pending(P, self.cand, self.root)])
        self.assertTrue(rep["applied"])
        with self.assertRaises(SystemExit):   # لا يُعاد تطبيقُ حكمٍ قديم
            ik.apply_sheet(P, self.out, self.key, root=self.root, candidates=self.cand)

    def test_dry_run_writes_nothing(self):
        self.export()
        for n in "ABC":
            self.judge(n, lambda cid, v: "accept" if v["kind"] == "real" else "reject")
        rep = ik.apply_sheet(P, self.out, self.key, root=self.root, candidates=self.cand, dry_run=True)
        self.assertTrue(rep["pass"])
        self.assertFalse(rep["applied"])
        self.assertEqual([], load(self.root / "claims").of("Ikhtiyar"))

    def test_a_rejected_write_restores_the_file_exactly(self):
        # ⛔ الردُّ بعد فحصٍ ساقط يعيد الملفَّ بنصّه: كان يحذف كلَّ صفٍّ بمعرّفٍ كتبه الشوط، ومنها موضعٌ قائمٌ من قبل
        f = self.root / "claims" / P / "ikhtiyarat.al_ikhtiyarat_al_fiqhiyya.jsonl"
        old = {"entity": "Locus", "id": "loc:kept", "source_id": ik.SOURCE, "path": ["كتاب الصلاة"], "page": 40,
               "excerpt": "ويجوز الدعاء في الركوع", "excerpt_hash": excerpt_hash("ويجوز الدعاء في الركوع")}
        f.write_text(json.dumps(old, ensure_ascii=False) + "\n", encoding="utf-8")
        before = f.read_text(encoding="utf-8")
        new = dict(old, id="loc:new")
        with self.assertRaises(SystemExit):
            ik._write_checked(self.root, P, {"al_ikhtiyarat_al_fiqhiyya": [old, new]}, lambda c: ["خطأ"])
        self.assertEqual(before, f.read_text(encoding="utf-8"))


# ══ الفئةُ الثانية (D-207): اختيارٌ في مسألةٍ لا قولَ فيها بحكمه ⇐ قولٌ جديدٌ لابن تيمية ══════════════════════
# مسائلُ تُضاف إلى مدوّنة `build`: (المعرّف، العنوان، السؤال، اسمُ متغيّر الفرض أو None،
#   [(المذهب، القائل، الحكم، أبقيدِ المتغيّر؟، مقتطفُ كتاب المقارنة)])
OTHER_MASAIL = [
    ("raf_janaza", "رفع اليدين في تكبيرات الجنازة", "هل يرفع المصلي يديه في تكبيرات الجنازة؟", None,
     [("hanafi", "أبو حنيفة", "MUNTAFI", False, "وقال ابو حنيفة لا يرفع يديه في تكبيرات الجنازة الا في الاولى")]),
    ("harir", "لبس الحرير للرجال", "ما حكم لبس الرجل الحرير؟", "لبس الحرير",
     [("other", "قوم", "JAIZ", True, "وقال قوم يجوز للرجل لبس الحرير"),
      ("maliki", "مالك", "MAKRUH", True, "وكره مالك للرجل لبس الحرير")]),
    ("waqt_witr", "وقت صلاة الوتر", "ما هو وقت صلاة الوتر؟", None,
     [("other", "العلماء", "THABIT", False, "واتفق العلماء ان وقت الوتر بعد العشاء")]),
    ("kalam_maslaha", "الكلام لمصلحة الصلاة", "هل يجوز الكلام لمصلحة الصلاة؟", None,
     [("maliki", "مالك", "JAIZ", False, "وقال مالك يجوز الكلام لمصلحة الصلاة")]),
]
# صفحتان جديدتان من «الاختيارات» (كتاب الصلاة) — ومعهما من العيّنة «ويستحب رفع اليدين في تكبيرات الجنازة كلها» (ص41)
OTHER_PAGES = [
    (42, "والأظهر استحباب رفع اليدين في تكبيرات الجنازة * ويحرم على الرجال لبس الحرير"),
    (43, "ويكره رفع اليدين في تكبيرات الجنازة * ويجب تأخير صلاة الوتر إلى آخر الليل * ولا يستحب الكلام لمصلحة الصلاة"),
]
RAF = f"masala:{P}.b2.raf_janaza"


def build_other(root: Path) -> Path:
    """مدوّنةُ `build` ومعها مسائلُ لا قولَ فيها بحكم جملٍ من «الاختيارات»: اثنتان تُعرضان (إحداهما بفرضِ سؤالٍ يحمله
    كلُّ أقوالها قيداً)، وسؤالُ وصفٍ وحكمٌ من غير صنف فعل السؤال يُبعَدان بسببهما."""
    store = build(root)
    rows, bk = [], []
    for i, (slug, title, q, var, qawls) in enumerate(OTHER_MASAIL, 1):
        mid, vid = f"masala:{P}.b2.{slug}", f"var:{P}.b2.{slug}.v" if var else None
        rows += [{"entity": "Masala", "id": mid, "bab_id": f"bab:{P}", "title_key": f"text:{P}.b2.{slug}.t",
                  "question_key": f"text:{P}.b2.{slug}.q", "status": "active", "variables": [vid] if vid else []},
                 text(f"text:{P}.b2.{slug}.t", mid, "title", title), text(f"text:{P}.b2.{slug}.q", mid, "question", q)]
        if vid:
            rows += [{"entity": "Variable", "id": vid, "name_key": f"text:{P}.b2.{slug}.v.name", "type": "bool"},
                     text(f"text:{P}.b2.{slug}.v.name", vid, "name", var)]
        for madhhab, holder, hukm, conditioned, ex in qawls:
            qid, lid, cid = f"qawl:{P}.b2.{slug}.{madhhab}", f"loc:{slug}.{madhhab}", f"claim:{slug}.{madhhab}"
            cond = {"var": vid, "op": "eq", "value": True} if conditioned else {"const": True}
            rows += [{"entity": "Locus", "id": lid, "source_id": "src:bk", "path": KITAB, "page": 20 + i, "excerpt": ex,
                      "excerpt_hash": excerpt_hash(ex)},
                     {"entity": "Claim", "id": cid, "kind": "attribution", "subject_ref": qid, "statement": holder,
                      "locus_ids": [lid], "trust": "R1", "status": "active", "verifier": {"models": ["m"], "agree": True}},
                     {"entity": "Qawl", "id": qid, "masala_id": mid, "madhhab": madhhab, "holder": holder,
                      "rank_in_madhhab": "unknown", "ruling": {"hukm": hukm, "conditions": cond}, "trust": "R1",
                      "claims": [cid]}]
            bk.append({"path": KITAB, "page": 20 + i, "origin": "author", "text": ex + " وهو مذهبه"})
    with (root / "claims" / P / "x.jsonl").open("a", encoding="utf-8") as f:
        f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    with (store / "bk.jsonl").open("a", encoding="utf-8") as f:
        f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in bk))
    with (store / f"{ik.SOURCE.split(':', 1)[1]}.jsonl").open("a", encoding="utf-8") as f:
        f.write("".join(json.dumps({"path": ["كتاب الصلاة", "باب صلاة الجنائز"], "page": p, "leaf": p + 5,
                                    "origin": "author", "text": t}, ensure_ascii=False) + "\n" for p, t in OTHER_PAGES))
    return store


def judge_file(sheet: Path, key: Path, name: str, verdict_of) -> None:
    items = json.loads(key.read_text(encoding="utf-8"))["items"]
    (sheet / f"judge_{name}.json").write_text(json.dumps(
        [{"id": cid, "verdict": verdict_of(cid, v), "why": "اختبار"} for cid, v in items.items()], ensure_ascii=False),
        encoding="utf-8")


def honest(cid, v):
    return "accept" if v["kind"] == "real" else "reject"


class OtherQawlTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.store = build_other(self.root)
        self.cand = self.root / "qa" / "ikhtiyarat_candidates.jsonl"
        self.lock = self.root / "claims" / "ids.lock"
        ik.write_candidates(ik.harvest(P, claims_dir=self.root / "claims", store=self.store), self.cand)
        c = load(self.root / "claims")
        self.assertEqual([], c.errors)
        write_lock(c, self.lock)
        # الفئةُ الأولى أوّلاً: اختياراتٌ أجمع عليها حكّامٌ هي وحدها أصولُ مزوّرة «الحكم المقلوب»
        first, key1 = self.root / "sheet1", self.root / "keys" / "first.key.json"
        ik.export_sheet(P, first, key1, root=self.root, candidates=self.cand, store=self.store, forged=6)
        for n in "ABC":
            judge_file(first, key1, n, honest)
        self.assertTrue(ik.apply_sheet(P, first, key1, root=self.root, candidates=self.cand)["pass"])
        write_lock(load(self.root / "claims"), self.lock)
        self.out, self.key = self.root / "sheet", self.root / "keys" / "p.other.key.json"

    def tearDown(self):
        self.tmp.cleanup()

    def export(self, out=None, key=None, **kw):
        return ik.export_other_sheet(P, out or self.out, key or self.key, root=self.root, candidates=self.cand,
                                     store=self.store, **{"forged": 6, **kw})

    def apply(self, out=None, key=None, **kw):
        return ik.apply_other_sheet(P, out or self.out, key or self.key, root=self.root, candidates=self.cand,
                                    store=self.store, **kw)

    def judges(self, *verdicts, out=None, key=None):
        for n, f in zip("ABC", verdicts):
            judge_file(out or self.out, key or self.key, n, f)

    def mine(self, c):
        return sorted((q for q in c.of("Qawl") if q.get("alim_id") == ik.ALIM), key=lambda q: q["id"])

    def queue(self):
        q = self.root / "qa" / "review_queue.jsonl"
        return [json.loads(ln) for ln in q.read_text(encoding="utf-8").splitlines() if ln.strip()] if q.exists() else []

    def test_sheet_mixes_three_forgery_kinds_and_names_what_it_leaves_out(self):
        res = self.export()
        self.assertEqual(4, res["real"])                       # الجنازة ×3 (استحبابٌ مرّتين وكراهة) والحرير
        self.assertEqual({"wh": 1, "class": 1}, res["skipped"])   # «ما هو وقت الوتر؟» · «لا يستحب» جواباً عن «هل يجوز؟»
        self.assertGreaterEqual(res["forged"], 6)
        self.assertGreaterEqual(res["forged"] / res["items"], 0.2)
        items = json.loads(self.key.read_text(encoding="utf-8"))["items"]
        self.assertEqual("ikhtiyarat_other", json.loads(self.key.read_text(encoding="utf-8"))["what"])
        self.assertEqual({"real", "flip", "other_masala", "other_page"}, {v["kind"] for v in items.values()})
        self.assertFalse(self.key.resolve().is_relative_to(self.out.resolve()))
        sheet = {s["id"]: s for s in json.loads((self.out / "batch_01.json").read_text(encoding="utf-8"))}
        for s in sheet.values():
            self.assertEqual({"id", "title", "page", "alim", "question", "hukm", "qualifier", "excerpt", "claim",
                              "context"}, set(s))
            self.assertNotRegex(s["hukm"] + s["qualifier"] + s["claim"], r"[A-Za-z]")   # لا رمزَ لاتينيّاً للحَكَم
        real = [sheet[cid] for cid, v in items.items() if v["kind"] == "real"]
        self.assertEqual({"بلا قيد", "لبس الحرير: نعم"}, {s["qualifier"] for s in real})   # فرضُ سؤال الحرير قيدُه
        self.assertNotIn("وقت", " ".join(s["question"] for s in real))
        bases = {normalize(loc["excerpt"]) for loc in load(self.root / "claims").of("Locus") if loc["source_id"] == ik.SOURCE}
        for cid, v in items.items():
            s = sheet[cid]
            if v["kind"] == "flip":        # المقلوبُ على جملةِ اختيارٍ مُجمَعٍ عليه، لا على مرشّحٍ لم يُحكم
                self.assertIn(normalize(s["excerpt"]), bases)
                self.assertNotIn(s["excerpt"], [r["excerpt"] for r in real])
            if v["kind"] == "other_page":
                self.assertNotIn(normalize(s["excerpt"]), normalize(s["context"]))
        brief = (self.out / "BRIEF.md").read_text(encoding="utf-8")
        for word in ("ابن تيمية", ik.HOLDER, "بقيدها", "judge_"):
            self.assertIn(word, brief)
        # حتميّة: الورقةُ نفسُها بالبذرة نفسِها
        again, key2 = self.root / "again", self.root / "keys" / "again.key.json"
        self.export(again, key2)
        self.assertEqual((self.out / "batch_01.json").read_text(encoding="utf-8"),
                         (again / "batch_01.json").read_text(encoding="utf-8"))
        self.assertEqual(items, json.loads(key2.read_text(encoding="utf-8"))["items"])
        judge_file(self.out, self.key, "A", honest)
        with self.assertRaises(SystemExit):                    # ولا ورقةَ تُكتب فوق أحكامٍ صدرت
            self.export()
        self.assertEqual(items, json.loads(self.key.read_text(encoding="utf-8"))["items"])

    def test_consensus_writes_a_new_qawl_with_verbatim_locus_and_fixed_holder(self):
        self.export()
        no_makruh = lambda cid, v: "reject" if v["kind"] != "real" or "يكره" in v["summary"] else "accept"
        self.judges(no_makruh, no_makruh, no_makruh)
        before = load(self.root / "claims")
        rep = self.apply()
        self.assertTrue(rep["pass"] and rep["applied"])
        self.assertEqual({"asked": 4, "accepted": 3, "rejected": 1, "conflict": 0, "new_qawls": 2, "linked": 1,
                          "skipped": 2}, rep["stats"])
        c = load(self.root / "claims")
        self.assertEqual([], c.errors)
        mine = self.mine(c)
        # الحرير فيه قولٌ `other` قائم ⇒ اللاحقةُ التالية؛ والجنازةُ بلا `other` ⇒ المعرّفُ الأصل
        self.assertEqual([f"qawl:{P}.b2.harir.other.2", f"qawl:{P}.b2.raf_janaza.other"], [q["id"] for q in mine])
        ok = trust.verified_loci(c, self.store)
        tables = {r["qawl_id"]: r for t in c.of("DecisionTable") for r in t["rows"]}
        for q in mine:
            self.assertEqual(("other", ik.HOLDER, "unknown"), (q["madhhab"], q["holder"], q["rank_in_madhhab"]))
            self.assertEqual("R1", q["trust"])
            self.assertEqual("R1", trust.compute_rank(c, q, ok))        # الرتبةُ هي المحسوبة لا المعلنة
            (k,) = [c.entities[x] for x in q["claims"]]
            self.assertEqual(("attribution", "active", True), (k["kind"], k["status"], k["verifier"]["agree"]))
            self.assertTrue(k["verifier"]["models"][0].startswith("panel:"))
            self.assertEqual(ik.VERSION_OTHER, k["extractor"]["version"])
            self.assertIn("D-207", k["history"][0])
            loc = c.entities[k["locus_ids"][0]]
            self.assertEqual(ik.SOURCE, loc["source_id"])
            self.assertIsNone(trust.verify_locus(loc, trust.load_store(ik.SOURCE, self.store)))   # INV-01
            self.assertEqual((q["ruling"]["conditions"], q["ruling"]["hukm"]),
                             (tables[q["id"]]["when"], tables[q["id"]]["then"]))
        raf, harir = mine[1], mine[0]
        self.assertEqual(("MANDUB", {"const": True}), (raf["ruling"]["hukm"], raf["ruling"]["conditions"]))
        self.assertEqual(("HARAM", {"var": f"var:{P}.b2.harir.v", "op": "eq", "value": True}),
                         (harir["ruling"]["hukm"], harir["ruling"]["conditions"]))   # فرضُ السؤال
        raf_loc = c.entities[c.entities[raf["claims"][0]]["locus_ids"][0]]
        self.assertIn("الجنازة", raf_loc["excerpt"])      # بنصّ الطبعة لا بصيغة المطابقة المطبَّعة (INV-01)
        # اختياراتٌ ثلاثةٌ مربوطةٌ بالقولين — جملتا الجنازة بقولٍ واحد — ودعوى الاختيار خارج claims القول
        xs = [x for x in c.of("Ikhtiyar") if x["target_qawl_ids"][0] in {q["id"] for q in mine}]
        self.assertEqual(sorted([raf["id"], raf["id"], harir["id"]]), sorted(x["target_qawl_ids"][0] for x in xs))
        for x in xs:
            self.assertNotIn(x["claim_id"], c.entities[x["target_qawl_ids"][0]]["claims"])
            self.assertEqual("ikhtiyar", c.entities[x["claim_id"]]["kind"])
        # الحرّاسُ كما في `claims` و`trust` وحارسُ القائل (D-134) بعُرف «الاختيارات»
        self.assertEqual([], trust.guard(c, self.store))
        self.assertEqual([], ulama_guard(c))
        self.assertEqual([], [h for h in lint_claims.holders(c, {}) if h["qawl"] in {q["id"] for q in mine}])
        self.assertTrue(all("غير مسجَّل" in e for e in check_id_lock(c, self.lock)))
        write_lock(c, self.lock)
        self.assertEqual([], check_id_lock(c, self.lock))
        # لا يُمسّ قائمٌ: كلُّ كيانٍ قبل التطبيق باقٍ بمضمونه
        self.assertEqual([], [k for k, e in before.entities.items() if c.entities.get(k) != e])
        # المردودُ إلى الطابور بسببه، ولا يُعرض ثانيةً
        self.assertEqual(["ويكره"], [q["excerpt"].split()[0] for q in self.queue() if q["why"] == ik.REJECTED_OTHER])
        # الحصادُ من جديد يربط الجملَ المقبولة بالقول الجديد (الفئةُ الأولى)، واختياراتُها مكتوبةٌ فلا تُسأل ثانيةً
        ik.write_candidates(ik.harvest(P, claims_dir=self.root / "claims", store=self.store), self.cand)
        relinked = [r for r in (json.loads(ln) for ln in self.cand.read_text(encoding="utf-8").splitlines() if ln.strip())
                    if r.get("qawl_id") in {q["id"] for q in mine}]
        self.assertEqual(3, len(relinked))
        self.assertEqual([], [r for r in ik.pending(P, self.cand, self.root) if r in relinked])
        self.assertEqual(([], {"judged": 1, "wh": 1, "class": 1}), ik.pending_other(P, self.cand, self.root))
        with self.assertRaises(SystemExit):   # لا يُعاد تطبيقُ حكمٍ قديم
            self.apply()

    def test_an_existing_qawl_is_linked_not_repeated(self):
        self.export(limit=1)                                   # ورقةٌ أولى بجملة ص41 وحدها
        self.judges(honest, honest, honest)
        self.assertEqual(1, self.apply()["stats"]["new_qawls"])
        out2, key2 = self.root / "sheet2", self.root / "keys" / "p.other2.key.json"
        res = self.export(out2, key2, limit=1, seed=5)          # ثمّ جملةُ ص42 من الحصاد نفسه بالحكم نفسه
        self.assertEqual(1, res["real"])
        self.judges(honest, honest, honest, out=out2, key=key2)
        rep = self.apply(out2, key2)
        self.assertEqual((0, 1), (rep["stats"]["new_qawls"], rep["stats"]["linked"]))
        c = load(self.root / "claims")
        (raf,) = self.mine(c)
        self.assertEqual(f"qawl:{P}.b2.raf_janaza.other", raf["id"])
        self.assertEqual(1, len(raf["claims"]))
        self.assertEqual(2, sum(x["target_qawl_ids"] == [raf["id"]] for x in c.of("Ikhtiyar")))
        # والإعادةُ بلا أثر: ما كُتب لا يُكتب ثانيةً ولو عاد القرارُ نفسُه
        f = self.root / "claims" / P / "ikhtiyarat.al_ikhtiyarat_al_fiqhiyya.jsonl"
        text0 = f.read_text(encoding="utf-8")
        same = lambda r: (True, {"agree": True}, "panel:x") if (r["masala_id"], r["hukm"]) == (RAF, "MANDUB") else None
        again = ik.apply_other_decisions(P, same, candidates=self.cand, root=self.root, store=self.store)
        self.assertEqual((0, 0, 0), (again["asked"], again["new_qawls"], again["linked"]))
        self.assertEqual(text0, f.read_text(encoding="utf-8"))

    def test_nothing_is_written_without_calibration_or_a_full_panel(self):
        self.export()
        n_ikh = len(load(self.root / "claims").of("Ikhtiyar"))
        self.judges(honest, honest, lambda cid, v: "accept")      # حَكَمٌ يبتلع المزوّرات
        rep = self.apply()
        self.assertFalse(rep["pass"])
        self.assertFalse(rep["judges"]["C"]["pass"])
        self.assertTrue(rep["judges"]["A"]["pass"])
        (self.out / "judge_C.json").unlink()                       # وحكمان لا يكفيان
        rep = self.apply()
        self.assertFalse(rep["pass"])
        c = load(self.root / "claims")
        self.assertEqual([], self.mine(c))
        self.assertEqual(n_ikh, len(c.of("Ikhtiyar")))
        self.assertEqual([], [q for q in self.queue() if q["why"] in (ik.REJECTED_OTHER, ik.CONFLICT_OTHER)])

    def test_one_dissenting_judge_keeps_the_item_out(self):
        self.export()
        no_makruh = lambda cid, v: "reject" if v["kind"] != "real" or "يكره" in v["summary"] else "accept"
        dissent = lambda cid, v: "reject" if no_makruh(cid, v) == "reject" or "الحرير" in v["summary"] else "accept"
        self.judges(no_makruh, no_makruh, dissent)
        rep = self.apply()
        self.assertEqual((2, 2), (rep["stats"]["accepted"], rep["stats"]["rejected"]))
        self.assertEqual([f"qawl:{P}.b2.raf_janaza.other"], [q["id"] for q in self.mine(load(self.root / "claims"))])
        self.assertEqual(1, sum("الحرير" in q["excerpt"] for q in self.queue() if q["why"] == ik.REJECTED_OTHER))

    def test_two_rulings_in_one_masala_go_to_the_queue_not_the_corpus(self):
        self.export()
        self.judges(honest, honest, honest)                        # الاستحبابُ والكراهةُ في الجنازة كلاهما مقبول
        rep = self.apply()
        self.assertEqual((3, 1), (rep["stats"]["conflict"], rep["stats"]["new_qawls"]))
        self.assertEqual([f"qawl:{P}.b2.harir.other.2"], [q["id"] for q in self.mine(load(self.root / "claims"))])
        conflicts = [q for q in self.queue() if q["why"] == ik.CONFLICT_OTHER]
        self.assertEqual({RAF}, {q["masala"] for q in conflicts})
        self.assertEqual(["MAKRUH", "MANDUB"], conflicts[0]["hukms"])

    def test_ids_are_never_reused_even_when_purged(self):
        # معرّفٌ نُقّي بحادثةٍ موثّقة: `claims --lock` يُسقطه من القفل ويبقى في `ids.purged` — فلا يُعطى لقولٍ جديد (INV-08)
        with self.lock.open("a", encoding="utf-8") as f:
            f.write(f"qawl:{P}.b2.harir.other.2\n")
        (self.root / "claims" / "ids.purged").write_text(f"# حادثةُ اختبار\nqawl:{P}.b2.harir.other.2\n", encoding="utf-8")
        write_lock(load(self.root / "claims"), self.lock)
        self.assertNotIn(f"qawl:{P}.b2.harir.other.2", self.lock.read_text(encoding="utf-8").split())
        self.export()
        no_makruh = lambda cid, v: "reject" if v["kind"] != "real" or "يكره" in v["summary"] else "accept"
        self.judges(no_makruh, no_makruh, no_makruh)
        self.apply()
        c = load(self.root / "claims")
        self.assertIn(f"qawl:{P}.b2.harir.other.3", {q["id"] for q in self.mine(c)})
        write_lock(c, self.lock)
        self.assertEqual([], check_id_lock(c, self.lock))
        # ومعرّفُ الاختيار هو ما يحسبه الحصادُ التالي لجملته وقولها — فلا يتبدّل بين الفئتين
        for x in c.of("Ikhtiyar"):
            k = c.entities[x["claim_id"]]
            loc = c.entities[k["locus_ids"][0]]
            r = {"source_id": loc["source_id"], "page": loc["page"], "excerpt": normalize(loc["excerpt"]),
                 "qawl_id": x["target_qawl_ids"][0], "alim_id": x["alim_id"]}
            self.assertEqual(x["id"], ik.ikhtiyar_id(P, r))

    def test_holder_guard_reads_the_book_subject_by_id_alone(self):
        self.assertEqual({ik.SOURCE: ik.ALIM}, lint_claims.BOOK_SUBJECT)
        self.export()
        self.judges(honest, honest, honest)
        self.apply()
        c = load(self.root / "claims")
        (q,) = self.mine(c)
        self.assertEqual([], [h for h in lint_claims.holders(c, {}) if h["qawl"] == q["id"]])
        # بلا معرّف العالِم يُطلب القائلُ في صفحته كما كان — فالعُرفُ لا يعفي اسماً مكتوباً وحده
        probe = Corpus(entities=dict(c.entities), types=dict(c.types))
        probe.entities[q["id"]] = {k: v for k, v in q.items() if k != "alim_id"}
        self.assertEqual([q["id"]], [h["qawl"] for h in lint_claims.holders(probe, {}) if h["qawl"] == q["id"]])


if __name__ == "__main__":
    unittest.main()
