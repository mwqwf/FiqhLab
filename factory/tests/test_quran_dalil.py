"""دليلُ القرآن (MD.2): المقطعُ المقرَّرُ إبدالُه بصيغةِ استشهادٍ يُرشَّح ويُربط بالقول، وصفوفُه `Dalil{quran}`
بإحالة `quran:S:A`، والمقطعُ العاري يُحفظ بلا سؤال، ولا لفظَ قرآنيّاً يُكتب من هنا للمستخدم (INV-14 تُنفَّذ في الحزمة).
"""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import hadith, quran_dalil
from fiqhlab_factory.claims import load
from tests.test_sabab import KITAB, rows_for

QAWL_EX = "لا ترث بنت الابن مع البنتين شيئا"
PAGE = ("وقال مالك " + QAWL_EX + " الا ان يكون معها ذكر * ولنا قول الله تعالى "
        "(يوصيكم الله في أولادكم للذكر مثل حظ الأنثيين فإن كن نساء فوق اثنتين فلهن ثلثا ما ترك) ولأنها ولد * "
        "وفي البنات للذكر مثل حظ الأنثيين عند الجميع")


class CitationsTest(unittest.TestCase):
    def test_cued_ayah_has_ref_and_shortest_cue(self):
        cits = quran_dalil.citations(PAGE)
        cued = [c for c in cits if c["kind"] == "cue"]
        self.assertEqual(1, len(cued))
        self.assertEqual("quran:4:11", cued[0]["ref"])
        self.assertTrue(cued[0]["sentence"].startswith("قول الله تعالى ("), cued[0]["sentence"])
        self.assertTrue(cued[0]["sentence"].endswith(")"))
        self.assertNotIn("ولنا", cued[0]["sentence"])

    def test_bare_phrase_is_recorded_but_not_a_citation(self):
        bare = [c for c in quran_dalil.citations(PAGE) if c["kind"] == "bare"]
        self.assertTrue(all("ولأنها" not in c["sentence"] for c in bare))

    def test_ayah_ref_spans(self):
        self.assertEqual("quran:4:11-12", quran_dalil.ayah_ref([{"surah": 4, "ayat": [11, 12]}]))
        self.assertEqual("quran:8:75+33:6", quran_dalil.ayah_ref([{"surah": 8, "ayat": [75, 75]}, {"surah": 33, "ayat": [6, 6]}]))


class HarvestApplyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.mid, self.store = rows_for(self.root)
        (self.store / "bk.jsonl").write_text(json.dumps(
            {"path": KITAB, "page": 5, "origin": "author", "text": PAGE}, ensure_ascii=False) + "\n", encoding="utf-8")
        (self.root / "qa").mkdir()
        self.cand = self.root / "qa" / "quran_dalil_candidates.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def harvest(self):
        rows = quran_dalil.harvest("p", ["bk"], claims_dir=self.root / "claims", store=self.store)
        hadith.write_candidates(rows, self.cand)
        return rows

    def test_cued_ayah_links_to_preceding_qawl_and_bare_is_not_asked(self):
        rows = self.harvest()
        cued = [r for r in rows if r["kind"] == "cue"]
        self.assertEqual(1, len(cued))
        self.assertEqual(("qawl:p.b1.banat.maliki", "qawl"), (cued[0]["qawl_id"], cued[0]["scope"]))
        self.assertTrue(all(r["scope"] == "bare" for r in rows if r["kind"] == "bare"))
        self.assertEqual(1, len(hadith.pending("p", self.cand, self.root, quran_dalil.QURAN)))

    def test_accepted_ayah_writes_quran_dalil_with_ayah_ref(self):
        self.harvest()
        stats = hadith.apply_decisions("p", lambda r: (True, {"agree": True}, "panel"), candidates=self.cand,
                                       root=self.root, spec=quran_dalil.QURAN)
        self.assertEqual(1, stats["accepted"])
        c = load(self.root / "claims")
        self.assertEqual([], c.errors)
        (d,) = c.of("Dalil")
        self.assertEqual(("quran", "quran:4:11"), (d["kind"], d["ref"]))
        self.assertTrue(d["id"].startswith("dalil:p.quran."))
        (i,) = c.of("Istidlal")
        self.assertEqual(d["id"], i["dalil_id"])
        self.assertTrue((self.root / "claims" / "p" / "quran.bk.jsonl").exists())


# ── D-256: الآيةُ لقولِ من ساقها له، لا لآخر قولٍ قبلها اعتباطاً ──────────────────────────────────────
TIN_EX = "اختلف أصحاب مالك في إيجاب الزكاة في التين أو لا إيجابها"
TIN_AYAH = " لقوله سبحانه وهو الذى أنشأ جنات معروشات وغير معروشات والآية"
TIN_YES = TIN_EX + " وذهب بعضهم إلى أن الزكاة تجب في الثمار دون الخضر وهو قول ابن حبيب" + TIN_AYAH
TIN_NO = TIN_EX + " وذهب بعضهم إلى أنه لا زكاة في الثمار وهو قول فلان" + TIN_AYAH
TIN_SABAB = TIN_EX + " * وسبب اختلافهم هل هو قوت أم ليس بقوت وذهب بعضهم إلى أن الزكاة تجب" + TIN_AYAH
HASAD_YES = "فإن مالكا قال يحسب على الرجل ما أكل من ثمره قبل الحصاد"
HASAD_NO = "وقال الشافعي لا يحسب عليه ويترك الخارص لرب المال ما يأكل"
HASAD = (HASAD_YES + " " + HASAD_NO + " * والسبب في اختلافهم ما يعارض الآثار في ذلك من الكتاب "
         "أما السنة فما روي أن النبي صلى الله عليه وسلم قال خففوا في الخرص . "
         "وأما الكتاب المعارض لهذه الآثار فقوله تعالى « كلوا من ثمره إذا أثمر وآتوا حقه يوم حصاده»")


def two_sided(root: Path, page: str, qawls: list[tuple[str, str, str]]) -> str:
    """مسألةٌ في صفحةٍ واحدة بأقوالٍ (اللاحقة، الحكم، المقتطف)؛ والأقوالُ ذوات المقتطف الواحد تشترك في موضعه."""
    from fiqhlab_factory.trust import excerpt_hash
    rows_for(root)
    mid = "masala:p.b9.tin"
    rows = [{"entity": "Masala", "id": mid, "bab_id": "bab:p", "title_key": "text:p.b9.tin.t",
             "question_key": "text:p.b9.tin.q", "status": "active", "variables": []},
            {"entity": "Text", "id": "text:p.b9.tin.t.ar", "key": "text:p.b9.tin.t", "owner_ref": mid, "kind": "title",
             "lang": "ar", "level": "student", "body": "مسألة", "provenance": "machine", "source_lang": "ar"},
            {"entity": "Text", "id": "text:p.b9.tin.q.ar", "key": "text:p.b9.tin.q", "owner_ref": mid, "kind": "question",
             "lang": "ar", "level": "student", "body": "ما الحكم؟", "provenance": "machine", "source_lang": "ar"}]
    for i, (suf, hukm, ex) in enumerate(qawls):
        lid, cid = f"loc:t{i}", f"claim:t{i}"
        rows += [{"entity": "Locus", "id": lid, "source_id": "src:bk", "path": KITAB, "page": 9, "excerpt": ex,
                  "excerpt_hash": excerpt_hash(ex)},
                 {"entity": "Claim", "id": cid, "kind": "attribution", "subject_ref": f"qawl:p.b9.tin.{suf}",
                  "statement": suf, "locus_ids": [lid], "trust": "R1", "status": "active",
                  "verifier": {"models": ["m"], "agree": True}},
                 {"entity": "Qawl", "id": f"qawl:p.b9.tin.{suf}", "masala_id": mid, "madhhab": "other", "holder": suf,
                  "rank_in_madhhab": "unknown", "ruling": {"hukm": hukm, "conditions": {"const": True}},
                  "trust": "R1", "claims": [cid]}]
    f = root / "claims" / "p" / "x.jsonl"
    f.write_text(f.read_text(encoding="utf-8") + "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                 encoding="utf-8")
    (root / "store" / "bk.jsonl").write_text(json.dumps(
        {"path": KITAB, "page": 9, "origin": "author", "text": page}, ensure_ascii=False) + "\n", encoding="utf-8")
    return mid


class LinkingTest(unittest.TestCase):
    """حالتا الزكاة (D-255) مجرّدتين: تعادلُ قولين متضادّين في موضعٍ واحد، وآيةٌ «معارضةٌ» لما قبلها."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def cued(self, page, qawls):
        two_sided(self.root, page, qawls)
        rows = quran_dalil.harvest("p", ["bk"], claims_dir=self.root / "claims", store=self.root / "store")
        (r,) = [r for r in rows if r["kind"] == "cue"]
        return r

    # «a» واجبٌ و«b» لا يجوز: كان التعادلُ يُفضّ بأكبر المعرّفين هجائيّاً («b») أيّاً كان الكلام
    TIE = [("a", "WAJIB", TIN_EX), ("b", "LA_YAJUZ", TIN_EX)]

    def test_tie_goes_to_the_side_the_clause_affirms(self):
        r = self.cued(TIN_YES, self.TIE)
        self.assertEqual(("qawl:p.b9.tin.a", "polarity", "qawl"), (r["qawl_id"], r["link"], r["scope"]))
        self.assertEqual("quran:6:141", r["ref"])

    def test_tie_goes_to_the_side_the_clause_denies(self):
        r = self.cued(TIN_NO, self.TIE)
        self.assertEqual(("qawl:p.b9.tin.b", "polarity"), (r["qawl_id"], r["link"]))

    def test_tie_across_the_sabab_sentence_is_left_unlinked(self):
        r = self.cued(TIN_SABAB, self.TIE)
        self.assertEqual((None, "ambiguous", "unlinked"), (r["qawl_id"], r["link"], r["scope"]))

    def test_ayah_opposing_the_preceding_athar_goes_to_the_contrary_side(self):
        # أقربُ موضعٍ قبلها قولُ الشافعي، لكنّ المؤلف ساقها «معارضةً» لآثاره فهي حجّةُ من قال يُحسب
        r = self.cued(HASAD, [("maliki", "THABIT", HASAD_YES), ("shafii", "MUNTAFI", HASAD_NO)])
        self.assertEqual(("qawl:p.b9.tin.maliki", "opposed"), (r["qawl_id"], r["link"]))

    def test_opposition_without_a_contrary_ruling_is_left_unlinked(self):
        r = self.cued(HASAD, [("maliki", "MANDUB", HASAD_YES), ("shafii", "JAIZ", HASAD_NO)])
        self.assertEqual((None, "ambiguous"), (r["qawl_id"], r["link"]))

    def test_hadith_shares_the_same_linking(self):
        two_sided(self.root, HASAD, [("maliki", "THABIT", HASAD_YES), ("shafii", "MUNTAFI", HASAD_NO)])
        rows = hadith.harvest("p", ["bk"], claims_dir=self.root / "claims", store=self.root / "store")
        (h,) = [r for r in rows if "خففوا" in r["excerpt"]]
        self.assertEqual(("qawl:p.b9.tin.shafii", "nearest"), (h["qawl_id"], h["link"]))   # الآثارُ لصاحب أقرب موضع

    def test_flipped_forgery_stays_a_real_error_after_the_fix(self):
        """المزوّرةُ «المقلوبة» تُنسب إلى قولٍ حكمُه غيرُ حكم الربط الحقيقيّ: بعد الإصلاح هي الخطأ لا الصواب."""
        for page, qawls, real, wrong in ((TIN_YES, self.TIE, "a", "b"),
                                         (HASAD, [("maliki", "THABIT", HASAD_YES), ("shafii", "MUNTAFI", HASAD_NO)],
                                          "maliki", "shafii")):
            with self.subTest(real=real):
                self.tearDown()
                self.setUp()
                two_sided(self.root, page, qawls)
                (self.root / "qa").mkdir()
                cand = self.root / "qa" / "quran_dalil_candidates.jsonl"
                hadith.write_candidates(quran_dalil.harvest("p", ["bk"], claims_dir=self.root / "claims",
                                                            store=self.root / "store"), cand)
                out, key = self.root / "sheet", self.root / "key.json"
                hadith.export_sheet("p", out, key, root=self.root, candidates=cand, store=self.root / "store",
                                    forged=1, spec=quran_dalil.QURAN)
                sheet = {s["id"]: s for s in json.loads((out / "batch_01.json").read_text(encoding="utf-8"))}
                kinds = json.loads(key.read_text(encoding="utf-8"))["items"]
                got = {kinds[i]["kind"]: s["qawl"].split(":")[0] for i, s in sheet.items()}
                self.assertEqual(real, got["real"])
                self.assertEqual(wrong, got["flip"])


if __name__ == "__main__":
    unittest.main()
