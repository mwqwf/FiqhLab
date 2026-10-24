"""سببُ الخلاف (D-094): الحصادُ الحتميّ، والمحقّقُ الذي يوافق على الأمرين معاً، وحارسُ الإصدار،
وأنّ الاستخراج لم يعد يُهمل حقلَ `sabab` الذي يدفع ثمنَه.

النماذجُ مستبدَلةٌ بعملاء زائفين: لا شبكة في الاختبار، ونتحقّق مما سُئل عنه فعلاً.
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import extract, sabab
from fiqhlab_factory.arabic import normalize
from fiqhlab_factory.claims import load
from fiqhlab_factory.trust import excerpt_hash, verify_locus

PAGE = ("وقال مالك لا ترث بنت الابن مع البنتين شيئا الا ان يكون معها ذكر * "
        "وسبب اختلافهم تعارض القياس والنظر في الترجيح عند اهل العلم بالفرائض * ثم نذكر الجد")
KITAB = ["كتاب الفرائض", "ميراث الصلب"]
QAWL_EX = "لا ترث بنت الابن مع البنتين شيئا"


def rows_for(root: Path):
    mid = "masala:p.b1.banat"
    common = [
        {"entity": "Bab", "id": "bab:p", "name_key": "text:bab.p"},
        {"entity": "Text", "id": "text:bab.p.ar", "key": "text:bab.p", "owner_ref": "bab:p", "kind": "name",
         "lang": "ar", "level": "student", "body": "باب", "provenance": "human", "source_lang": "ar"},
        {"entity": "Source", "id": "src:bk", "title": "كتاب الاختبار", "author": "مؤلف", "role": ["comparative"],
         "edition": "طبعة", "text_origin": "author", "license": "public-domain", "shippable_text": True},
    ]
    lid = "loc:q1"
    pack = [
        {"entity": "Masala", "id": mid, "bab_id": "bab:p", "title_key": "text:p.b1.banat.t",
         "question_key": "text:p.b1.banat.q", "status": "active", "variables": []},
        {"entity": "Text", "id": "text:p.b1.banat.t.ar", "key": "text:p.b1.banat.t", "owner_ref": mid,
         "kind": "title", "lang": "ar", "level": "student", "body": "بنات الابن", "provenance": "machine",
         "source_lang": "ar"},
        {"entity": "Text", "id": "text:p.b1.banat.q.ar", "key": "text:p.b1.banat.q", "owner_ref": mid,
         "kind": "question", "lang": "ar", "level": "student", "body": "هل ترث بنت الابن مع البنتين؟",
         "provenance": "machine", "source_lang": "ar"},
        {"entity": "Locus", "id": lid, "source_id": "src:bk", "path": KITAB, "page": 5,
         "excerpt": QAWL_EX, "excerpt_hash": excerpt_hash(QAWL_EX)},
        {"entity": "Claim", "id": "claim:q1", "kind": "attribution", "subject_ref": "qawl:p.b1.banat.maliki",
         "statement": "مالك", "locus_ids": [lid], "trust": "R1", "status": "active",
         "verifier": {"models": ["m"], "agree": True}},
        {"entity": "Qawl", "id": "qawl:p.b1.banat.maliki", "masala_id": mid, "madhhab": "maliki",
         "rank_in_madhhab": "unknown", "ruling": {"hukm": "MUNTAFI", "conditions": {"const": True}},
         "trust": "R1", "claims": ["claim:q1"]},
    ]
    for d, rows in (("common", common), ("p", pack)):
        (root / "claims" / d).mkdir(parents=True, exist_ok=True)
        (root / "claims" / d / ("sources.jsonl" if d == "common" else "x.jsonl")).write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    store = root / "store"
    store.mkdir()
    (store / "bk.jsonl").write_text(json.dumps(
        {"path": KITAB, "page": 5, "origin": "author", "text": PAGE}, ensure_ascii=False) + "\n", encoding="utf-8")
    return mid, store


class FakeVerifier:
    def __init__(self, agree=True, type_ok=True):
        self.asked, self.v = [], {"agree": agree, "type_ok": type_ok, "why": "اختبار"}

    def ask(self, prompt, tag=""):
        self.asked.append(prompt)
        return dict(self.v), "fake-verifier"


class SentencesTest(unittest.TestCase):
    def test_sentence_is_verbatim_and_stops_at_its_end(self):
        text = normalize(PAGE)
        (pos, s), = sabab.sentences(text)
        self.assertIn(s, text)                         # حرفيّةٌ من المخزن (INV-01)
        self.assertTrue(s.startswith("وسبب اختلافهم"))
        self.assertNotIn("الجد", s)                    # تقف عند «*» لا تبتلع ما بعدها

    def test_short_mention_is_not_a_sabab(self):
        self.assertEqual([], sabab.sentences(normalize("وسبب الخلاف ما قدمناه")))

    def test_type_suggestion_sees_through_attached_prefixes(self):
        self.assertEqual("ishtirak_lafzi", sabab.suggest_type(normalize("وسبب الخلاف واشتراك الاسم فيه"))[0])
        self.assertEqual("taarud_qiyas_khabar",
                         sabab.suggest_type(normalize("وسبب الخلاف معارضة القياس للاثر في ذلك"))[0])
        self.assertEqual("other", sabab.suggest_type(normalize("وسبب الخلاف من اقرب نسبا"))[0])


class HarvestVerifyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.mid, self.store = rows_for(self.root)
        (self.root / "qa").mkdir()
        self.cand = self.root / "qa" / "sabab_candidates.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def harvest(self):
        rows = sabab.harvest("p", ["bk"], claims_dir=self.root / "claims", store=self.store)
        sabab.write_candidates(rows, self.cand)
        return rows

    def test_links_to_masala_whose_qawl_precedes_it_on_the_page(self):
        (r,) = self.harvest()
        self.assertEqual(self.mid, r["masala_id"])
        self.assertEqual("masala", r["scope"])
        self.assertEqual("taarud_adilla", r["suggested_type"])

    def test_bab_wide_statement_is_not_pinned_to_a_masala(self):
        seg = {"path": KITAB, "page": 5, "origin": "author",
               "text": PAGE.replace("عند اهل العلم", "في اكثر مسائل الفرائض عند اهل العلم")}
        (self.store / "bk.jsonl").write_text(json.dumps(seg, ensure_ascii=False) + "\n", encoding="utf-8")
        (r,) = self.harvest()
        self.assertIsNone(r["masala_id"])
        self.assertEqual("bab", r["scope"])

    def test_this_bab_after_one_masala_is_that_masala(self):
        """⛔ ص290: «فسببُ الخلاف تعارضُ القياس في هذا الباب…» بعد أقوال مسألة الجدّ وحدها — عن الجدّ."""
        seg = {"path": KITAB, "page": 5, "origin": "author",
               "text": PAGE.replace("عند اهل العلم", "في هذا الباب عند اهل العلم")}
        (self.store / "bk.jsonl").write_text(json.dumps(seg, ensure_ascii=False) + "\n", encoding="utf-8")
        (r,) = self.harvest()
        self.assertEqual((self.mid, "masala"), (r["masala_id"], r["scope"]))

    def test_this_bab_without_a_preceding_masala_stays_general(self):
        seg = {"path": KITAB, "page": 5, "origin": "author",
               "text": "وسبب اختلافهم تعارض القياس في هذا الباب عند اهل العلم بالفرائض * " + PAGE}
        (self.store / "bk.jsonl").write_text(json.dumps(seg, ensure_ascii=False) + "\n", encoding="utf-8")
        general = [r for r in self.harvest() if "هذا الباب" in normalize(r["excerpt"])]
        self.assertEqual([(None, "bab")], [(r["masala_id"], r["scope"]) for r in general])

    def test_weak_marker_with_two_topics_before_stays_general(self):
        self.assertTrue(sabab.is_general(normalize("فسبب الخلاف في هذا الباب"), {"masala:a", "masala:b"}))
        self.assertFalse(sabab.is_general(normalize("فسبب الخلاف في هذا الباب"), {"masala:a"}))
        self.assertTrue(sabab.is_general(normalize("فسبب الاختلاف في اكثر مسائل الفرائض"), {"masala:a"}))

    def test_accepted_sabab_is_a_valid_verified_entity(self):
        self.harvest()
        ver = FakeVerifier()
        stats = sabab.verify("p", candidates=self.cand, root=self.root, ver=ver)
        self.assertEqual(1, stats["accepted"])
        self.assertIn("تعارض الأدلة", ver.asked[0])      # النوعُ يُعرض بالعربية للمحقّق
        c = load(self.root / "claims")
        self.assertEqual([], c.errors)
        (s,) = c.of("Sabab")
        self.assertEqual((self.mid, "taarud_adilla"), (s["masala_id"], s["type"]))
        (claim,) = [k for k in c.of("Claim") if k["kind"] == "sabab"]
        self.assertEqual(("R1", "active"), (claim["trust"], claim["status"]))
        loc = c.entities[claim["locus_ids"][0]]
        segs = [json.loads(ln) for ln in (self.store / "bk.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertIsNone(verify_locus(loc, segs))    # الموضعُ يجتاز متحقّقَ المقتطف كما هو
        self.assertEqual([], sabab.unverified_sabab(c))
        # إعادةُ الشوط لا تسأل مرّةً ثانية عن مسألةٍ حُسم سببُها
        self.assertEqual(0, sabab.verify("p", candidates=self.cand, root=self.root, ver=ver)["asked"])

    def test_wrong_type_is_rejected_to_queue_and_never_written(self):
        self.harvest()
        ver = FakeVerifier(agree=True, type_ok=False)
        stats = sabab.verify("p", candidates=self.cand, root=self.root, ver=ver)
        self.assertEqual(1, stats["rejected"])
        self.assertEqual([], load(self.root / "claims").of("Sabab"))
        queue = (self.root / "qa" / "review_queue.jsonl").read_text(encoding="utf-8")
        self.assertIn(sabab.REJECTED, queue)
        # والمردودُ لا يُعاد عرضُه على الحال نفسها
        self.assertEqual(0, sabab.verify("p", candidates=self.cand, root=self.root, ver=ver)["asked"])


class ReleaseGuardTest(unittest.TestCase):
    def test_sabab_without_verified_claim_does_not_ship(self):
        from fiqhlab_factory.claims import Corpus
        c = Corpus()
        c.entities["sabab:x"], c.types["sabab:x"] = {"id": "sabab:x", "masala_id": "masala:x",
                                                     "type": "naskh", "claims": ["claim:x"]}, "Sabab"
        c.entities["claim:x"], c.types["claim:x"] = {"id": "claim:x", "status": "active", "locus_ids": ["loc:x"],
                                                     "verifier": {"models": ["m"], "agree": False}}, "Claim"
        self.assertEqual(1, len(sabab.unverified_sabab(c)))


class ExtractKeepsSababTest(unittest.TestCase):
    """العطبُ نفسُه: كان `extract.run` يطلب `sabab` ثم يُسقطه."""

    def test_extracted_sabab_is_written_after_verification(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        _, store = rows_for(root)
        draft = {"masail": [{"key": "banat", "question_ar": "هل ترث بنت الابن مع البنتين؟", "variables": [],
                             "aqwal": [],
                             "sabab": {"type": "taarud_adilla", "page": 5,
                                       "excerpt": "وسبب اختلافهم تعارض القياس والنظر في الترجيح"}}]}

        class Ext:
            def ask(self, prompt, tag=""):
                return draft, "fake-extractor"

        ver = FakeVerifier()
        clients = iter([Ext(), ver])
        segs = [json.loads(ln) for ln in (store / "bk.jsonl").read_text(encoding="utf-8").splitlines()]
        with mock.patch.object(extract, "ROOT", root), \
                mock.patch.object(extract, "load_store", lambda sid: segs), \
                mock.patch.object(extract, "Client", lambda models, **kw: next(clients)):
            stats = extract.run("q", "src:bk", "كتاب الفرائض")
        self.assertEqual(1, stats.get("sabab"))
        out = [json.loads(ln) for f in (root / "claims" / "q").glob("*.jsonl")
               for ln in f.read_text(encoding="utf-8").splitlines()]
        (s,) = [r for r in out if r["entity"] == "Sabab"]
        self.assertEqual(("masala:q.b5.banat", "taarud_adilla"), (s["masala_id"], s["type"]))


if __name__ == "__main__":
    unittest.main()
