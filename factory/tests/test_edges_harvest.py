"""حوافُّ الرسم المحكيّة (M3.12): الحصادُ الحتميّ للقاعدة والأصل والاستثناء، والمحقّقُ الذي يوافق أو يردّ،
وأنّ المرفوضَ لا يُكتب، وحارسُ الإصدار، وأنّ المتحقَّقَ يغذّي «مسائل مشابهة».

النماذجُ مستبدَلةٌ بعملاء زائفين: لا شبكة في الاختبار، ونتحقّق مما سُئل عنه فعلاً.
"""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import edges_harvest as eh
from fiqhlab_factory.arabic import normalize
from fiqhlab_factory.claims import Corpus, load
from fiqhlab_factory.edges import guard as edges_guard
from fiqhlab_factory.edges import similar_edges
from fiqhlab_factory.trust import excerpt_hash, verify_locus

KITAB = ["كتاب الفرائض", "المفقود"]
QAIDA = "لان الاصل حياته والتقدير لا يصار اليه الا بتوقيف"
# صفحةٌ فيها: قولٌ لمسألة المفقود ثم قاعدتُه، وقولٌ لمسألة الإخوة ثم أصلُه (بآيةٍ بين قوسين) ثم استثناءُ الأكدرية
PAGE_MAFQUD = f"وقال احمد ينتظر به تمام تسعين سنه من يوم ولد * {QAIDA} ( والروايه الثانيه ) كذا"
PAGE_IKHWA = ("ويسقط الاخوه لام بالجد في قول الجميع * والاصل في هذا قول الله تعالي ( وان كان رجل يورث كلاله ) "
              "الايه * ومتي افضت المساله الي العول سقط الاخوه والاخوات الا في الاكدريه ولا ينقص الجد عن السدس *")


def masala(mid: str, title: str, question: str) -> list[dict]:
    key = mid.split(":", 1)[1]
    return [
        {"entity": "Masala", "id": mid, "bab_id": "bab:p", "title_key": f"text:{key}.t",
         "question_key": f"text:{key}.q", "status": "active", "variables": []},
        {"entity": "Text", "id": f"text:{key}.t.ar", "key": f"text:{key}.t", "owner_ref": mid, "kind": "title",
         "lang": "ar", "level": "student", "body": title, "provenance": "machine", "source_lang": "ar"},
        {"entity": "Text", "id": f"text:{key}.q.ar", "key": f"text:{key}.q", "owner_ref": mid, "kind": "question",
         "lang": "ar", "level": "student", "body": question, "provenance": "machine", "source_lang": "ar"},
    ]


def qawl(mid: str, n: int, excerpt: str, page: int) -> list[dict]:
    lid, cid, qid = f"loc:q{n}", f"claim:q{n}", f"qawl:{mid[7:]}.hanbali"
    return [
        {"entity": "Locus", "id": lid, "source_id": "src:bk", "path": KITAB, "page": page,
         "excerpt": excerpt, "excerpt_hash": excerpt_hash(excerpt)},
        {"entity": "Claim", "id": cid, "kind": "attribution", "subject_ref": qid, "statement": "احمد",
         "locus_ids": [lid], "trust": "R1", "status": "active", "verifier": {"models": ["m"], "agree": True}},
        {"entity": "Qawl", "id": qid, "masala_id": mid, "madhhab": "hanbali", "rank_in_madhhab": "unknown",
         "ruling": {"hukm": "THABIT", "conditions": {"const": True}}, "trust": "R1", "claims": [cid]},
    ]


def rows_for(root: Path, pages: dict[int, str] | None = None):
    common = [
        {"entity": "Bab", "id": "bab:p", "name_key": "text:bab.p"},
        {"entity": "Text", "id": "text:bab.p.ar", "key": "text:bab.p", "owner_ref": "bab:p", "kind": "name",
         "lang": "ar", "level": "student", "body": "باب", "provenance": "human", "source_lang": "ar"},
        {"entity": "Source", "id": "src:bk", "title": "كتاب الاختبار", "author": "مؤلف", "role": ["comparative"],
         "edition": "طبعة", "text_origin": "author", "license": "public-domain", "shippable_text": True},
    ]
    pack = (masala("masala:p.b1.mafqud", "مدة انتظار المفقود", "كم ينتظر بالمفقود؟")
            + masala("masala:p.b2.ikhwa", "سقوط ولد الأم بالجد", "هل يسقط ولد الأم بالجد؟")
            + masala("masala:p.b3.akdariyya", "قسمة المسألة الأكدرية", "كيف تقسم الأكدرية؟")
            + qawl("masala:p.b1.mafqud", 1, "ينتظر به تمام تسعين سنه", 7)
            + qawl("masala:p.b2.ikhwa", 2, "ويسقط الاخوه لام بالجد", 8)
            + qawl("masala:p.b3.akdariyya", 3, "للزوج النصف وللام الثلث", 9))
    for d, rows in (("common", common), ("p", pack)):
        (root / "claims" / d).mkdir(parents=True, exist_ok=True)
        (root / "claims" / d / ("sources.jsonl" if d == "common" else "x.jsonl")).write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    store = root / "store"
    store.mkdir(exist_ok=True)
    pages = pages or {7: PAGE_MAFQUD, 8: PAGE_IKHWA, 9: "للزوج النصف وللام الثلث وللجد السدس"}
    (store / "bk.jsonl").write_text("".join(json.dumps({"path": KITAB, "page": p, "origin": "author", "text": t},
                                                       ensure_ascii=False) + "\n" for p, t in pages.items()),
                                    encoding="utf-8")
    return store


class FakeVerifier:
    def __init__(self, agree=True):
        self.asked, self.agree = [], agree

    def ask(self, prompt, tag=""):
        self.asked.append((tag, prompt))
        ok = self.agree(tag) if callable(self.agree) else self.agree
        return {"agree": ok, "why": "اختبار"}, "fake-verifier"


class SentencesTest(unittest.TestCase):
    def test_qaida_is_verbatim_and_stops_before_the_parenthesis(self):
        text = normalize(PAGE_MAFQUD)
        (_, _, s), = eh.sentences("qaida", text)
        self.assertIn(s, text)                              # حرفيّةٌ من المخزن (INV-01)
        self.assertEqual(normalize(QAIDA), s)
        self.assertNotIn("الروايه", s)                     # تقف عند القوس

    def test_asl_excerpt_never_carries_the_quoted_verse(self):
        """⛔ نصُّ الآية قرأه الحاسوبُ من الورق: لا يدخل المقتطف (لا تحريف)."""
        (_, _, s), = eh.sentences("asl", normalize(PAGE_IKHWA))
        self.assertEqual("والاصل في هذا قول الله تعالي", s)
        self.assertEqual("quran", eh.dalil_kind(s))

    def test_exception_reaches_back_to_its_rule(self):
        (_, _, s), = eh.sentences("exception", normalize(PAGE_IKHWA))
        self.assertTrue(s.startswith("ومتي افضت المساله الي العول"), s)
        self.assertIn("الا في الاكدريه", s)

    def test_noisy_forms_are_not_harvested(self):
        """«هذا الأصل» أصلُ المسألة الحسابيّ، و«إلا في قول فلان» حكايةُ خلاف، و«فرع» قرابة."""
        for kind in eh.KINDS:
            for noise in ("ولا يعول هذا الاصل الي اكثر من هذا ولا يمكن ان يكمل",
                          "وعالت المساله الي عشره في قول الجميع الا في قول ابن عباس ومن تابعه ممن لا يري العول",
                          "والاخ يرث من قبل امه فرع لاصل الميت فالذي هو اصل لاصله اولي",
                          "والاصل فيه ان الناس اذا راوا الهلال صاحوا عند رويته"):
                self.assertEqual([], eh.sentences(kind, normalize(noise)), (kind, noise))

    def test_tarjih_word_is_not_carried_into_a_qaida_text(self):
        self.assertEqual([], eh.sentences("qaida", normalize("لان الاصل حياته وهو المشهور عن مالك وابي حنيفه")))


class HarvestVerifyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.store = rows_for(self.root)
        (self.root / "qa").mkdir()
        self.cand = self.root / "qa" / "edge_candidates.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def harvest(self):
        rows = eh.harvest("p", ["bk"], claims_dir=self.root / "claims", store=self.store)
        eh.write_candidates(rows, self.cand)
        return {r["kind"]: r for r in rows}

    def verify(self, ver):
        return eh.verify("p", candidates=self.cand, root=self.root, ver=ver, store=self.store)

    def test_each_kind_links_to_the_masala_whose_qawl_precedes_it(self):
        got = self.harvest()
        self.assertEqual({"qaida", "asl", "exception"}, set(got))
        self.assertEqual("masala:p.b1.mafqud", got["qaida"]["masala_id"])
        self.assertEqual("masala:p.b2.ikhwa", got["asl"]["masala_id"])
        # الاستثناء: الحكمُ العامّ مسألةُ الصفحة، والمستثنى مسمّى في الجملة نفسها
        self.assertEqual(("masala:p.b2.ikhwa", "masala:p.b3.akdariyya"),
                         (got["exception"]["masala_id"], got["exception"]["target"]))
        self.assertTrue(all(r["scope"] == "masala" for r in got.values()))

    def test_accepted_edges_are_valid_verified_and_ship(self):
        self.harvest()
        ver = FakeVerifier()
        stats = self.verify(ver)
        self.assertEqual(3, stats["accepted"])
        # المحقّقُ يرى الآيةَ سياقاً وقتَ السؤال — ولا تُكتب في شيء
        (asl_prompt,) = [p for t, p in ver.asked if t.startswith("edge:asl")]
        self.assertIn("يورث كلاله", asl_prompt)
        c = load(self.root / "claims")
        self.assertEqual([], c.errors)
        self.assertNotIn("يورث كلاله", (self.root / "claims" / "p" / "edges.jsonl").read_text(encoding="utf-8"))
        types = sorted(e["type"] for e in c.of("Edge"))
        self.assertEqual(["applies_qaida", "exception_of", "takhrij_on"], types)
        (q,) = c.of("Qaida")
        self.assertEqual(normalize(QAIDA), c.entities[f"{q['text_key']}.ar"]["body"])
        (ex,) = [e for e in c.of("Edge") if e["type"] == "exception_of"]
        self.assertEqual(("masala:p.b3.akdariyya", "masala:p.b2.ikhwa"), (ex["from"], ex["to"]))
        segs = [json.loads(ln) for ln in (self.store / "bk.jsonl").read_text(encoding="utf-8").splitlines()]
        for k in c.of("Claim"):
            if k["kind"] in ("qaida_link", "asl_link", "exception"):
                self.assertEqual(("R1", "active"), (k["trust"], k["status"]))
                self.assertIsNone(verify_locus(c.entities[k["locus_ids"][0]], segs))  # المقتطفُ حرفيّ
        self.assertEqual([], eh.unverified_edges(c) + edges_guard(c))
        # إعادةُ الشوط لا تسأل مرّةً ثانية عمّا حُسم
        self.assertEqual(0, self.verify(ver)["asked"])

    def test_rejected_edge_goes_to_queue_and_is_never_written(self):
        self.harvest()
        ver = FakeVerifier(agree=lambda tag: not tag.startswith("edge:exception"))
        stats = self.verify(ver)
        self.assertEqual((2, 1), (stats["accepted"], stats["rejected"]))
        c = load(self.root / "claims")
        self.assertEqual([], [e for e in c.of("Edge") if e["type"] == "exception_of"])
        self.assertEqual([], [k for k in c.of("Claim") if k["kind"] == "exception"])
        queue = [json.loads(ln) for ln in (self.root / "qa" / "review_queue.jsonl").read_text(
            encoding="utf-8").splitlines()]
        self.assertEqual([("exception", eh.REJECTED)], [(r["kind"], r["why"]) for r in queue])
        # والمردودُ لا يُعاد عرضُه على الحال نفسها
        self.assertEqual(0, self.verify(ver)["asked"])

    def test_nothing_is_written_when_everything_is_rejected(self):
        self.harvest()
        self.verify(FakeVerifier(agree=False))
        self.assertFalse((self.root / "claims" / "p" / "edges.jsonl").exists())

    def test_unlinked_candidate_is_never_asked(self):
        # بلا قولٍ قبل القاعدة في صفحتها ⇐ لا مسألةَ مرجّحة ⇐ لا سؤال
        self.store = rows_for(self.root, {7: f"{QAIDA} *", 8: "لا شيء", 9: "لا شيء"})
        (r,) = self.harvest().values()
        self.assertEqual(("unlinked", None), (r["scope"], r["masala_id"]))
        ver = FakeVerifier()
        self.assertEqual(0, self.verify(ver)["asked"])
        self.assertEqual([], ver.asked)


class SimilarityFeedTest(unittest.TestCase):
    def test_same_qaida_in_two_masail_is_one_entity_and_feeds_similar_edges(self):
        """⭐ القاعدةُ معرّفُها من نصّها: نصٌّ واحدٌ في موضعين يجمع مسألتيه في «مسائل مشابهة»."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            page2 = f"ويسقط الاخوه لام بالجد في قول الجميع * {QAIDA} *"
            store = rows_for(root, {7: PAGE_MAFQUD, 8: page2, 9: "لا شيء"})
            (root / "qa").mkdir()
            cand = root / "qa" / "edge_candidates.jsonl"
            eh.write_candidates(eh.harvest("p", ["bk"], claims_dir=root / "claims", store=store), cand)
            self.assertEqual(2, eh.verify("p", candidates=cand, root=root, ver=FakeVerifier(), store=store)["accepted"])
            c = load(root / "claims")
            self.assertEqual([], c.errors)
            (q,) = c.of("Qaida")
            self.assertEqual(2, len(q["claims"]))
            sim = [(e["from"], e["to"], e["why"]) for e in similar_edges(c)]
            self.assertIn(("masala:p.b1.mafqud", "masala:p.b2.ikhwa", "qaida"), sim)


class ReleaseGuardTest(unittest.TestCase):
    def corpus(self, agree=True, kind="qaida_link"):
        c = Corpus()
        c.entities["claim:x"], c.types["claim:x"] = {"id": "claim:x", "kind": kind, "status": "active",
                                                     "locus_ids": ["loc:x"],
                                                     "verifier": {"models": ["m"], "agree": agree}}, "Claim"
        k = "edge:masala:a>applies_qaida>qaida:q"
        c.entities[k], c.types[k] = {"from": "masala:a", "to": "qaida:q", "type": "applies_qaida",
                                     "claims": ["claim:x"], "origin": "claim"}, "Edge"
        c.entities["qaida:q"], c.types["qaida:q"] = {"id": "qaida:q", "kind": "fiqhiyya", "text_key": "text:q",
                                                     "claims": ["claim:x"]}, "Qaida"
        return c

    def test_verified_edge_ships(self):
        self.assertEqual([], eh.unverified_edges(self.corpus()))

    def test_edge_with_unverified_claim_does_not_ship(self):
        self.assertEqual(2, len(eh.unverified_edges(self.corpus(agree=False))))   # الحافّةُ وقاعدتُها

    def test_edge_backed_by_a_claim_of_another_kind_does_not_ship(self):
        """دعوى نسبةِ قولٍ لا تشهد لقاعدة."""
        self.assertEqual(2, len(eh.unverified_edges(self.corpus(kind="attribution"))))

    def test_release_build_refuses_an_unverified_edge(self):
        """الحارسُ في حرّاس البناء نفسِه (`pack.build`) لا في وحدةٍ لا يناديها أحد."""
        from fiqhlab_factory import pack
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(ValueError) as e:
            pack.build("p", self.corpus(agree=False), Path(tmp), dev=False)
        self.assertIn("حافّةٌ محكيّةٌ بلا دعوى متحقَّقةٍ من نوعها", str(e.exception))

    def test_computed_edges_are_not_its_business(self):
        c = Corpus()
        k = "edge:masala:a>similar_to>masala:b"
        c.entities[k], c.types[k] = {"from": "masala:a", "to": "masala:b", "type": "similar_to", "claims": [],
                                     "origin": "computed"}, "Edge"
        self.assertEqual([], eh.unverified_edges(c))




class EdgeExcerptIsLiteralTest(unittest.TestCase):
    """D-021: موضعُ الحافّة يُكتب بنصّ الطبعة لا بصيغته المطبَّعة، والبصمةُ لا تتغيّر."""

    def test_written_locus_keeps_the_edition_spelling(self):
        from fiqhlab_factory.edges_harvest import edge_rows
        from fiqhlab_factory.arabic import normalize
        from fiqhlab_factory.trust import excerpt_hash
        shown = "والأصلُ أنْ لا يَرِثَ إلا مَن تُيُقِّنَتْ حياتُه"
        r = {"kind": "qaida", "source_id": "src:bk", "page": 5, "path": ["كتاب الفرائض"],
             "excerpt": normalize(shown), "shown": shown, "masala_id": "masala:p.m1"}
        rows = edge_rows(r, pack="p", vmodel="v", run="t")
        (loc,) = [x for x in rows if x["entity"] == "Locus"]
        self.assertEqual(shown, loc["excerpt"])
        self.assertEqual(excerpt_hash(normalize(shown)), loc["excerpt_hash"])
        (txt,) = [x for x in rows if x["entity"] == "Text"]
        self.assertEqual(shown, txt["body"])


if __name__ == "__main__":
    unittest.main()
