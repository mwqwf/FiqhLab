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


if __name__ == "__main__":
    unittest.main()
