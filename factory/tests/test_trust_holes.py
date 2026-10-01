"""ثلاث ثغرات كشفتها مراجعةٌ نقدية مستقلّة (D-037): رتبةٌ تُعلَن بلا استحقاق، وموضعٌ بلا مكان، وبوّابةُ تدقيقٍ لا تمنع."""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory.claims import Corpus
from fiqhlab_factory.pack import audit_gate
from fiqhlab_factory.schema import validate
from fiqhlab_factory.trust import compute_rank, excerpt_hash, guard, verified_loci, verify_locus

SEG = [{"path": ["كتاب الصلاة", "باب السهو"], "page": 12, "vol": 1, "origin": "author",
        "text": "ويسجد للسهو قبل السلام عند الشافعي وبعده عند أبي حنيفة"}]


def locus(excerpt, path=("كتاب الصلاة",), page=12, lid="loc:l1"):
    e = {"entity": "Locus", "id": lid, "source_id": "src:s", "path": list(path),
         "excerpt": excerpt, "excerpt_hash": excerpt_hash(excerpt)}
    if page is not None:
        e["page"] = page
    return e


def corpus(qawl_trust="R0", claims=()):
    c = Corpus()
    c.entities["qawl:q"] = {"id": "qawl:q", "masala_id": "masala:m", "madhhab": "maliki",
                            "ruling": {"hukm": "WAJIB"}, "trust": qawl_trust, "claims": [x["id"] for x in claims]}
    c.types["qawl:q"] = "Qawl"
    for x in claims:
        c.entities[x["id"]], c.types[x["id"]] = x, "Claim"
    return c


class TrustHolesTest(unittest.TestCase):
    def test_r4_no_longer_escapes_the_rank_guard(self):
        c = corpus(qawl_trust="R4")                       # لا دعوى ولا موضع
        self.assertEqual("R0", compute_rank(c, c.entities["qawl:q"], {}))
        errors = guard(c, Path(tempfile.gettempdir()))
        self.assertTrue(any("qawl:q" in e for e in errors), f"R4 مرّت بلا اعتراض: {errors}")

    def test_locus_without_path_is_rejected(self):
        bad = locus("ويسجد للسهو قبل السلام", path=())
        self.assertIsNotNone(verify_locus(bad, SEG), "موضع بلا مسار قُبل (INV-01)")
        self.assertTrue(validate("Locus", {k: v for k, v in bad.items() if k != "entity"}),
                        "المخطط يقبل مساراً فارغاً")

    def test_locus_without_page_is_rejected_when_store_has_pages(self):
        self.assertIsNotNone(verify_locus(locus("ويسجد للسهو قبل السلام", page=None), SEG))

    def test_valid_locus_still_passes(self):
        self.assertIsNone(verify_locus(locus("ويسجد للسهو قبل السلام"), SEG))

    # ── بوّابة التدقيق ──
    @staticmethod
    def _sheet(tmp, ids, name="faraid.v1.jsonl"):
        """ورقةٌ تشهد لمجموعة `ids` (D-140): رأسٌ بمجموعته، كما يكتبه `sample`."""
        from fiqhlab_factory.audit import write_pool
        p = Path(tmp) / name
        head = {"_audit": "faraid", "population": len(ids)}
        write_pool(p, head, ids)
        p.write_text(json.dumps(head, ensure_ascii=False) + "\n", encoding="utf-8")
        return p.name

    def _gate(self, rows, population=5):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "log.jsonl"
            for r in rows:
                # كلُّ صفٍّ يسمّي ورقةً تشهد لمجتمعه المعلَن بعينه: claim:c0 … claim:c{population−1}
                r.setdefault("sheet", self._sheet(tmp, [f"claim:c{i}" for i in range(r.get("population", 0))],
                                                  f"faraid.p{r.get('population', 0)}.jsonl"))
            log.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
            c = Corpus()
            # المجتمعُ دعاوى أقوالٍ في الباب — كما يسحبها `audit.items` نفسُه
            c.entities["masala:faraid.m"], c.types["masala:faraid.m"] = {"id": "masala:faraid.m",
                                                                          "bab_id": "bab:faraid"}, "Masala"
            c.entities["qawl:faraid.m.x"], c.types["qawl:faraid.m.x"] = {"id": "qawl:faraid.m.x",
                                                                          "masala_id": "masala:faraid.m"}, "Qawl"
            for i in range(population):
                c.entities[f"claim:c{i}"] = {"id": f"claim:c{i}", "status": "active", "subject_ref": "qawl:faraid.m.x"}
                c.types[f"claim:c{i}"] = "Claim"
            return audit_gate("faraid", c, log=log)

    def test_pack_without_any_audit_is_blocked(self):
        self.assertTrue(self._gate([]))

    def test_failed_audit_blocks_even_if_an_earlier_one_passed(self):
        rows = [{"pack": "faraid", "pass": True, "population": 5},
                {"pack": "faraid", "pass": False, "population": 5, "reasons": ["الدقّة 90%"]}]
        self.assertTrue(self._gate(rows), "سحبٌ فاشلٌ بعد ناجحٍ لم يمنع")

    def test_stale_audit_on_a_grown_corpus_is_rejected(self):
        rows = [{"pack": "faraid", "pass": True, "population": 3}]
        self.assertTrue(self._gate(rows, population=9), "عيّنة قديمة على مدوّنة كبرت قُبلت")

    def test_edge_and_sabab_claims_do_not_outgrow_every_possible_sample(self):
        """⛔ العطبُ: دعوى حافّةٍ أو سببٍ لا تسحبها العيّنة، فعدُّها في المجتمع كان يحجب الشحن أبداً."""
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "log.jsonl"
            log.write_text(json.dumps({"pack": "faraid", "pass": True, "population": 1,
                                       "sheet": self._sheet(tmp, ["claim:q"])}) + "\n", encoding="utf-8")
            c = Corpus()
            for k, t, e in (("masala:faraid.m", "Masala", {"bab_id": "bab:faraid"}),
                            ("qawl:faraid.m.x", "Qawl", {"masala_id": "masala:faraid.m"}),
                            ("claim:q", "Claim", {"status": "active", "subject_ref": "qawl:faraid.m.x"}),
                            ("claim:e", "Claim", {"status": "active", "subject_ref": "qaida:faraid.q"}),
                            ("claim:s", "Claim", {"status": "active", "subject_ref": "sabab:faraid.m"})):
                c.entities[k], c.types[k] = {"id": k, **e}, t
            self.assertEqual([], audit_gate("faraid", c, log=log))

    def test_current_passing_audit_opens_the_gate(self):
        rows = [{"pack": "faraid", "pass": True, "population": 5}]
        self.assertEqual([], self._gate(rows, population=5))


if __name__ == "__main__":
    unittest.main()
