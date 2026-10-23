"""محورُ الحديث (P-016 · D-175): الحصادُ الحتميُّ لما ساقه المؤلفُ حديثاً، وربطُه بالقول، وصفوفُ القبول
(Dalil · Text · Istidlal · Claim) صالحةً في المدوّنة، والورقةُ العمياءُ بمزوّراتها. بلا شبكة.
"""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import hadith
from fiqhlab_factory.arabic import normalize
from fiqhlab_factory.claims import load
from fiqhlab_factory.trust import excerpt_hash
from tests.test_sabab import KITAB, rows_for

QAWL_EX = "لا ترث بنت الابن مع البنتين شيئا"
PAGE = ("وقال مالك " + QAWL_EX + " الا ان يكون معها ذكر * ولنا قول النبي صلى الله عليه وسلم "
        "«ألحقوا الفرائض بأهلها فما بقي فهو لأولى رجل ذكر» ولأنه عصبة فيرث * ثم نذكر الجد")


class CitationsTest(unittest.TestCase):
    def test_matn_between_guillemets_stops_before_author_reasoning(self):
        (c,) = hadith.citations(normalize(PAGE))
        self.assertEqual("qala", c["kind"])
        self.assertEqual(normalize("ألحقوا الفرائض بأهلها فما بقي فهو لأولى رجل ذكر"), c["matn"])
        self.assertNotIn("عصبه", c["sentence"])
        self.assertTrue(c["wa_lana"])

    def test_bare_matn_is_cut_at_the_authors_reasoning(self):
        (c,) = hadith.citations(normalize("لقول النبي ﷺ لا يتوارث اهل ملتين شتى ولان الولاية منقطعة"))
        self.assertEqual("لا يتوارث اهل ملتين شتي", c["matn"])

    def test_rawa_keeps_the_narrator_chain(self):
        (c,) = hadith.citations(normalize("وروى أبو داود بإسناده عن ابن عباس قال قال رسول الله ﷺ (كل قسم قسم في الجاهلية فهو على ما قسم)"))
        self.assertEqual("rawa", c["kind"])
        self.assertTrue(c["narrator"].startswith("ابو داود"))
        self.assertTrue(c["matn"].startswith("كل قسم"))

    def test_grading_word_is_not_a_hadith_reference(self):
        self.assertEqual([], hadith.citations(normalize("وهو حديث حسن صحيح")))
        (c,) = hadith.citations(normalize("وحديث ابن عباس في ذلك"))
        self.assertEqual(("ref", "ابن عباس", ""), (c["kind"], c["narrator"], c["matn"]))

    def test_quran_quote_is_never_a_matn(self):
        (c,) = hadith.citations(normalize("قال النبي ﷺ اعملوا بكتاب الله قوله تعالى (يوصيكم الله) فهو حجة"))
        self.assertEqual("اعملوا بكتاب الله", c["matn"])
        self.assertNotIn("يوصيكم", c["sentence"])


class HarvestApplyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.mid, self.store = rows_for(self.root)
        (self.store / "bk.jsonl").write_text(json.dumps(
            {"path": KITAB, "page": 5, "origin": "author", "text": PAGE}, ensure_ascii=False) + "\n", encoding="utf-8")
        (self.root / "qa").mkdir()
        self.cand = self.root / "qa" / "hadith_candidates.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def harvest(self):
        rows = hadith.harvest("p", ["bk"], claims_dir=self.root / "claims", store=self.store)
        hadith.write_candidates(rows, self.cand)
        return rows

    def test_links_to_the_qawl_preceding_it_on_the_page_verbatim(self):
        (r,) = self.harvest()
        self.assertEqual(("qawl:p.b1.banat.maliki", self.mid, "qawl"), (r["qawl_id"], r["masala_id"], r["scope"]))
        self.assertIn(r["shown"], PAGE)                # حرفيّةٌ بنصّ الطبعة (INV-01)
        self.assertIn(normalize(r["excerpt"]), normalize(PAGE))

    def test_wa_lana_prefers_the_books_own_madhhab_qawl(self):
        f = self.root / "claims" / "p" / "x.jsonl"
        rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines()]
        rows.append({"entity": "Qawl", "id": "qawl:p.b1.banat.hanbali", "masala_id": self.mid, "madhhab": "hanbali",
                     "rank_in_madhhab": "unknown", "ruling": {"hukm": "THABIT", "conditions": {"const": True}},
                     "trust": "R1", "claims": ["claim:q1"]})
        f.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
        src = self.root / "claims" / "common" / "sources.jsonl"
        src.write_text(src.read_text(encoding="utf-8").replace('"role": ["comparative"]', '"role": ["comparative"], "madhhab": "hanbali"'),
                       encoding="utf-8")
        (r,) = self.harvest()
        self.assertEqual(("qawl:p.b1.banat.hanbali", "wa_lana"), (r["qawl_id"], r["link"]))

    def test_accepted_hadith_writes_valid_dalil_istidlal_and_claim(self):
        self.harvest()
        stats = hadith.apply_decisions("p", lambda r: (True, {"agree": True, "votes": {"A": "accept"}}, "panel"),
                                       candidates=self.cand, root=self.root)
        self.assertEqual(1, stats["accepted"])
        c = load(self.root / "claims")
        self.assertEqual([], c.errors)
        (d,) = c.of("Dalil")
        (i,) = c.of("Istidlal")
        self.assertEqual(("hadith", "src:bk#p5"), (d["kind"], d["ref"]))
        self.assertEqual(("qawl:p.b1.banat.maliki", d["id"]), (i["qawl_id"], i["dalil_id"]))
        (k,) = [x for x in c.of("Claim") if x["kind"] == "dalil"]
        self.assertEqual(("R1", i["id"]), (k["trust"], k["subject_ref"]))
        loc = c.entities[d["text_locus"]]
        self.assertEqual(excerpt_hash(loc["excerpt"]), loc["excerpt_hash"])
        matn = [t for t in c.of("Text") if t.get("kind") == "wajh" and t["key"] == i["wajh_key"]]
        self.assertEqual(1, len(matn))
        self.assertIn("ألحقوا", matn[0]["body"])
        # لا يُسأل ثانيةً عمّا كُتب
        self.assertEqual([], hadith.pending("p", self.cand, self.root))

    def test_rejected_hadith_goes_to_the_queue_only(self):
        self.harvest()
        stats = hadith.apply_decisions("p", lambda r: (False, {"agree": False}, "panel"), candidates=self.cand, root=self.root)
        self.assertEqual((0, 1), (stats["accepted"], stats["rejected"]))
        self.assertEqual([], list(load(self.root / "claims").of("Dalil")))
        q = (self.root / "qa" / "review_queue.jsonl").read_text(encoding="utf-8")
        self.assertIn(hadith.REJECTED, q)

    def test_blind_sheet_has_forgeries_and_key_outside(self):
        self.harvest()
        out, key = self.root / "sheet", self.root / "key.json"
        res = hadith.export_sheet("p", out, key, root=self.root, candidates=self.cand, store=self.store, forged=1)
        self.assertEqual(1, res["real"])
        self.assertGreaterEqual(res["forged"], 1)
        sheet = json.loads((out / "batch_01.json").read_text(encoding="utf-8"))
        self.assertNotIn("kind", sheet[0])             # لا يرى الحَكَمُ ما يفرّق المزوَّر
        self.assertIn("maliki", [s["qawl"] for s in sheet if s["excerpt"].startswith("قول النبي")][0])


if __name__ == "__main__":
    unittest.main()
