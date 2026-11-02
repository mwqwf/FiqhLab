"""تصحيحُ رسم القائل بأداةٍ حتميّة (D-306 · P-019 ج1) وكاشفُ واو العطف الملتصقة بالعلَم.

قِيس: `qawl:faraid.b231taqrir.mother_share_with_grandfather.other.2` قائلُه «عمرو وابن مسعود»، والمقتطف «مروى عن عمرو
ابن مسعود رضى الله عنهما» بالتثنية، وفي صورة الورقة «عمروابن» — واوُ العطف موصولةٌ بعمر. لا أداةَ كانت تصحّح رسمَ القائل
بلا كسر INV-08، فبقي القولُ R1 بعلَمٍ خاطئ.
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import curate, lint_claims, pack, trust
from fiqhlab_factory.claims import load
from tests.test_audit import pack_dir
from tests.test_d105_resolution import _jsonl, _write

OLD, NEW = "عمرو وابن مسعود", "عمر وابن مسعود"
Q = "qawl:faraid.m01.other"


class GluedWaw(unittest.TestCase):
    def test_the_measured_case_is_caught_with_its_dual(self):
        (g,) = lint_claims.glued_waw(OLD, "وهو مروى عن عمرو ابن مسعود رضى الله عنهما")
        self.assertEqual(("عمرو", "عمر", "ابن", True), (g["bad"], g["fixed"], g["next"], g["dual"]))

    def test_a_real_amr_is_not_flagged(self):
        # «عمرو بن شعيب» علَمٌ حقيقيّ، ولا واوَ زادها المستخرج
        self.assertEqual([], lint_claims.glued_waw("سعيد بن المسيب وعمرو بن شعيب", "وعمرو بن شعيب وعطاء"))
        # والعطفُ الصريح في المقتطف («عمرو وابن») ليس التصاقاً
        self.assertEqual([], lint_claims.glued_waw(OLD, "عن عمرو وابن مسعود"))

    def test_the_whole_corpus_has_no_glued_waw_left(self):
        hits = lint_claims.glued_scan(load(lint_claims.ROOT / "claims"))
        self.assertEqual([], [(h["qawl"], h["bad"]) for h in hits])


class Reholder(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pack_dir(Path(tmp.name) / "claims", n=2)
        part = self.root / "faraid" / "part.jsonl"
        rows = _jsonl(part)
        for r in rows:   # يصير قولُ m01 قولاً «other» قائلُه الرسمُ الخاطئ، ومعه جدولُ قراره
            if r.get("id") == "qawl:faraid.m01.maliki":
                r.update(id=Q, madhhab="other", holder=OLD)
            if r.get("entity") == "Claim" and r.get("subject_ref") == "qawl:faraid.m01.maliki":
                r.update(subject_ref=Q, statement=f"{OLD}: WAJIB")
        rows.append({"entity": "DecisionTable", "masala_id": "masala:faraid.m01", "source_scope": "other",
                     "rows": [{"when": {"const": True}, "then": "WAJIB", "qawl_id": Q}], "default": "UNKNOWN"})
        _write(part, rows)
        (self.root / "ids.lock").write_text("qawl:faraid.m01.other.2\n", encoding="utf-8")   # متقاعدٌ سابقاً: لا يُعاد
        self.queue = self.root.parent / "queue.jsonl"
        _write(self.queue, [])

    def op(self, **kw):
        return {"op": "holder", "qawl": Q, "was": OLD, "holder": NEW, "why": "واوُ العطف التصقت",
                "witness": "صورةُ الورقة ودلائل", **kw}

    def apply(self, ops, guard=lambda c, store=None, exempt=None: []):
        with mock.patch.object(trust, "verified_loci", lambda c, store=None: {k: None for k in c.entities
                                                                               if k.startswith("loc:")}), \
                mock.patch.object(lint_claims, "guard", guard):
            return curate.apply(ops, base=self.root, queue_path=self.queue, stamp="2026-11-02")

    def ent(self):
        return {r.get("id") or f"table:{r['masala_id']}@{r['source_scope']}": r
                for f in (self.root / "faraid").glob("*.jsonl") for r in _jsonl(f)}

    def test_new_id_new_holder_same_locus_old_retired_with_history(self):
        s = self.apply([self.op(exempt=[{"name": "عمر", "leaf": "bk/5", "verified": "صورة"}])])
        (r,) = s["reheld"]
        new = "qawl:faraid.m01.other.3"    # .2 في القفل
        self.assertEqual((Q, new), (r["old"], r["new"]))
        e = self.ent()
        old, nq = e[Q], e[new]
        self.assertEqual(("R0", OLD), (old["trust"], old["holder"]), "القديمُ يبقى بمعرّفه ورسمه للتاريخ")
        self.assertTrue(all(e[k]["status"] == "retired" and curate.HOLDER_MARK in e[k]["history"][-1]
                            for k in old["claims"]))
        self.assertEqual((NEW, "other", "R1", old["masala_id"]), (nq["holder"], nq["madhhab"], nq["trust"], nq["masala_id"]))
        (k,) = [e[x] for x in nq["claims"]]
        self.assertEqual((f"{NEW}: WAJIB", ["loc:l01"], "active"), (k["statement"], k["locus_ids"], k["status"]))
        self.assertIn("الشاهد: صورةُ الورقة ودلائل", k["history"][-1])
        self.assertEqual(new, e["table:masala:faraid.m01@other.3"]["rows"][0]["qawl_id"])
        self.assertNotIn("table:masala:faraid.m01@other", e)
        (x,) = r["exempt"]
        self.assertEqual((k["id"], "عمر", "bk/5", "صورة"), (x["claim"], x["name"], x["leaf"], x["verified"]))
        self.assertIn(curate.HOLDER_MARK, x["why"])
        c = load(self.root)
        self.assertEqual([], c.errors)
        self.assertIn(Q, pack.rejected_qawls(c))
        self.assertEqual([], self.apply([self.op()]).get("reheld", []), "معادٌ بلا أثر")

    def test_refused_without_witness_or_on_a_changed_holder(self):
        for bad in (self.op(witness=""), self.op(why=" "), self.op(was="غيرُه"), self.op(holder=OLD)):
            with self.assertRaises(SystemExit):
                self.apply([bad])
        self.assertEqual("R1", self.ent()[Q]["trust"], "لم يُكتب شيء")

    def test_holder_guard_on_the_corrected_name_restores_the_files(self):
        before = {f: f.read_text(encoding="utf-8") for f in (self.root / "faraid").glob("*.jsonl")}

        def loud(c, store=None, exempt=None):
            return [f"qawl:faraid.m01.other.3: القائلُ «عمر» لا يرد في ص5 (claim:x) — D-134"]
        with self.assertRaises(SystemExit):
            self.apply([self.op()], guard=loud)
        self.assertEqual(before, {f: f.read_text(encoding="utf-8") for f in (self.root / "faraid").glob("*.jsonl")})

    def test_exempt_lines_are_appended_once(self):
        path = self.root.parent / "exempt.jsonl"
        line = {"claim": "claim:x", "name": "عمر", "leaf": "bk/5", "why": "س", "verified": "ص"}
        self.assertEqual(1, curate.write_exempt([line], path))
        self.assertEqual(0, curate.write_exempt([line], path))
        self.assertEqual([line], _jsonl(path))

    def test_holder_line_keeps_a_statement_it_does_not_own(self):
        self.assertEqual("عمر وابن مسعود: THABIT", curate.holder_line("عمرو وابن مسعود: THABIT", OLD, NEW))
        self.assertEqual("ابن مسعود: THABIT", curate.holder_line("ابن مسعود: THABIT", OLD, NEW))


class AddQawl(unittest.TestCase):
    """P-019 ج2: قولٌ جديدٌ R0 من موضعٍ جديد في مصدرٍ مسجَّل، والقولُ القائمُ لا يُمسّ."""
    TEXT = "حدثنا يزيد عن الشعبي وَقَالَ شُرَيْحٌ: لَا يُورَّثُ الْوَلَاءَ أُنْثَى إِلَّا شَيْئًا أَعْتَقَتْهُ ثم قال غيره"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pack_dir(Path(tmp.name) / "claims", n=2)
        self.queue = self.root.parent / "queue.jsonl"
        _write(self.queue, [])
        src = {"entity": "Source", "id": "src:athar", "title": "آثار", "author": "مؤلف", "role": ["dalil"],
               "edition": "ط", "text_origin": "author", "license": "unverified", "shippable_text": False}
        common = self.root / "common" / "athar.jsonl"
        _write(common, [src])
        self.segs = [{"path": ["كتاب الولاء"], "vol": 10, "page": 511, "origin": "author", "text": self.TEXT}]
        self.before = {r["id"]: r for f in (self.root / "faraid").glob("*.jsonl") for r in _jsonl(f) if r.get("id")}

    def op(self, **kw):
        loc = {"source": "src:athar", "vol": 10, "page": 511, "excerpt": "لا يورث الولاء انثى الا شيئا اعتقته"}
        return {"op": "add_qawl", "masala": "masala:faraid.m01", "madhhab": "other", "holder": "شريح",
                "hukm": "MUNTAFI", "locus": {**loc, **kw.pop("locus", {})}, "why": "روايةٌ ثانية", "witness": "ج10 ص511",
                **kw}

    def apply(self, ops):
        with mock.patch.object(curate, "SEGMENTS", lambda sid: self.segs), \
                mock.patch.object(curate, "_guards", lambda c: []), \
                mock.patch.object(curate, "_as_accepted", lambda c, fresh: []):
            return curate.apply(ops, base=self.root, queue_path=self.queue, stamp="2026-11-02")

    def test_new_qawl_new_locus_disputed_and_queued_old_untouched(self):
        s = self.apply([self.op()])
        (r,) = s["added_qawls"]
        e = {x["id"]: x for f in (self.root / "faraid").glob("*.jsonl") for x in _jsonl(f) if x.get("id")}
        q, k, loc = e[r["qawl"]], e[r["claim"]], e[r["locus"]]
        self.assertEqual(("other", "شريح", "MUNTAFI", "R0"), (q["madhhab"], q["holder"], q["ruling"]["hukm"], q["trust"]))
        self.assertEqual(("disputed", [r["locus"]], "شريح: MUNTAFI"), (k["status"], k["locus_ids"], k["statement"]))
        # المقتطفُ برسم المخزن حرفاً (مشكولاً)، وجزؤه وصفحتُه
        self.assertEqual(("src:athar", 10, 511), (loc["source_id"], loc["vol"], loc["page"]))
        self.assertIn("شُرَيْحٌ", self.TEXT)
        self.assertIn(loc["excerpt"], self.TEXT)
        (item,) = _jsonl(self.queue)
        self.assertEqual((r["qawl"], "النموذج الثاني لم يوافق"), (item["qawl"], item["why"]))
        for k_, v in self.before.items():   # لا يُمسّ قولٌ ولا دعوى قائمة
            self.assertEqual(v, e[k_], k_)
        self.assertEqual([], load(self.root).errors)
        self.assertEqual([], self.apply([self.op()]).get("added_qawls", []), "معادٌ بلا أثر")

    def test_refusals(self):
        for bad in (self.op(witness=""), self.op(why=""), self.op(holder=""), self.op(hukm="X"),
                    self.op(locus={"source": "src:none"}), self.op(locus={"excerpt": "قال مالك لا يرث شيئا ابدا"}),
                    self.op(locus={"page": 512}), self.op(locus={"vol": 9}),
                    self.op(conditions={"var": "var:faraid.v99", "op": "eq", "value": True})):
            with self.assertRaises(SystemExit):
                self.apply([bad])
        self.assertEqual([], _jsonl(self.queue))


class RealCorpus(unittest.TestCase):
    def test_second_shurayh_riwaya_is_a_new_qawl_and_the_first_stays(self):
        c = load(lint_claims.ROOT / "claims")
        first = c.entities["qawl:faraid.b304.wirathat_al_nisa_lil_wala.other.4"]
        new = c.entities["qawl:faraid.b304.wirathat_al_nisa_lil_wala.other.5"]
        self.assertEqual(("شريح", "THABIT", "R1"), (first["holder"], first["ruling"]["hukm"], first["trust"]))
        self.assertEqual(("شريح", "MUNTAFI"), (new["holder"], new["ruling"]["hukm"]))
        (k,) = [c.entities[x] for x in new["claims"]]
        (loc,) = [c.entities[x] for x in k["locus_ids"]]
        self.assertEqual(("src:al-sunan-al-kubra", 10, 511), (loc["source_id"], loc["vol"], loc["page"]))
    def test_the_measured_qawl_is_corrected(self):
        c = load(lint_claims.ROOT / "claims")
        old = c.entities["qawl:faraid.b231taqrir.mother_share_with_grandfather.other.2"]
        new = c.entities["qawl:faraid.b231taqrir.mother_share_with_grandfather.other.3"]
        self.assertEqual((OLD, "R0"), (old["holder"], old["trust"]))
        self.assertEqual(NEW, new["holder"])
        self.assertTrue(all(c.entities[k]["status"] == "retired" for k in old["claims"]))
        self.assertTrue(any(c.entities[k]["status"] == "active" for k in new["claims"]))


if __name__ == "__main__":
    unittest.main()
