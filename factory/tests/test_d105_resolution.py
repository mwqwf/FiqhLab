"""حسمُ مشتبهات D-105 (← D-107): كلُّ اختبارٍ هنا يصف عطباً قِيس على المدوّنة قبل إصلاحه.

- تصادمُ معرّفَي متغيّرين (أو مسألتين) في القطعة الواحدة كان `dedupe` يُسقط ثانيَهما صامتاً.
- المسألةُ بلا قولٍ والمسألةُ المتقاعدة كانتا تُشحنان.
- التصحيحُ الحتميّ (`curate`): نقلُ قولٍ إلى مذهبه/مسألته بلا محوِ معرّف، وتقاعدُ المكرَّر، ودمجُ مسألتين.
- ووقائعُ المدوّنة نفسها بعد التصحيح (لا يعود قولُ «الخرقي» حنبلياً، ولا تُشحن مسألةٌ فارغة).
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import curate, extract, pack, trust
from fiqhlab_factory.claims import ROOT, Corpus, load
from tests.test_audit import pack_dir

PAGE = ("وقال مالك في الخرقاء للام الثلث والباقي بين الجد والاخت * "
        "وقال مالك في المسالة الاخرى للبنت النصف والباقي بين الجد والاخت")


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


class ChunkCollisions(unittest.TestCase):
    """⛔ قِيس: «الخرقاء» (ص292) قرأت اسمَ متغيّر «الأكدرية»، وقيمةُ «بنت وأخت وجد» (ص78) سقطت."""

    def run_extract(self, masail):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        _write(root / "claims" / "common" / "sources.jsonl", [
            {"entity": "Source", "id": "src:bk", "title": "كتاب", "author": "مؤلف", "role": ["comparative"],
             "edition": "ط", "text_origin": "author", "license": "public-domain", "shippable_text": True}])
        segs = [{"path": ["كتاب الفرائض"], "page": 5, "origin": "author", "text": PAGE}]

        class Ext:
            def ask(self, prompt, tag=""):
                return {"masail": masail}, "fake"

        class Ver:
            def ask(self, prompt, tag=""):
                return {"agree": True}, "v"
        clients = iter([Ext(), Ver()])
        with mock.patch.object(extract, "ROOT", root), mock.patch.object(extract, "load_store", lambda sid: segs), \
                mock.patch.object(extract, "Client", lambda models, **kw: next(clients)):
            extract.run("q", "src:bk", "كتاب الفرائض")
        return {r.get("id") or json.dumps(r, sort_keys=True): r
                for f in (root / "claims" / "q").glob("*.jsonl") for r in _jsonl(f)}

    @staticmethod
    def masala(key, var_ar, values, value, excerpt):
        return {"key": key, "question_ar": "سؤال", "variables": [
            {"key": "heirs", "type": "enum", "values": values, "ar": var_ar, "values_ar": {values[0]: "ق"}}],
            "aqwal": [{"madhhab": "maliki", "hukm": "WAJIB", "page": 5, "excerpt": excerpt,
                       "conditions": {"var": "heirs", "op": "eq", "value": value}}]}

    def test_same_key_other_definition_gets_its_own_variable(self):
        out = self.run_extract([
            self.masala("kharqa", "أم وأخت وجد", ["umm_ukht_jadd"], "umm_ukht_jadd", "للام الثلث والباقي بين الجد والاخت"),
            self.masala("bint", "بنت وأخت وجد", ["bint_ukht_jadd"], "bint_ukht_jadd", "للبنت النصف والباقي بين الجد والاخت"),
        ])
        first, second = out["masala:q.b5.kharqa"], out["masala:q.b5.bint"]
        self.assertEqual(["var:q.b5.heirs"], first["variables"])
        self.assertEqual(["var:q.b5.bint.heirs"], second["variables"])
        self.assertEqual(["bint_ukht_jadd"], out["var:q.b5.bint.heirs"]["values"])
        q = out["qawl:q.b5.bint.maliki"]
        self.assertEqual("var:q.b5.bint.heirs", q["ruling"]["conditions"]["var"])
        self.assertIn("text:q.b5.bint.heirs.name.value.bint_ukht_jadd.ar", out)

    def test_identical_definition_stays_shared(self):
        a = self.masala("kharqa", "الورثة", ["x"], "x", "للام الثلث والباقي بين الجد والاخت")
        b = self.masala("bint", "الورثة", ["x"], "x", "للبنت النصف والباقي بين الجد والاخت")
        out = self.run_extract([a, b])
        self.assertEqual(["var:q.b5.heirs"], out["masala:q.b5.bint"]["variables"])

    def test_same_masala_key_twice_is_numbered_not_dropped(self):
        a = self.masala("jadd", "الورثة", ["x"], "x", "للام الثلث والباقي بين الجد والاخت")
        b = self.masala("jadd", "الورثة", ["x"], "x", "للبنت النصف والباقي بين الجد والاخت")
        out = self.run_extract([a, b])
        self.assertIn("masala:q.b5.jadd", out)
        self.assertIn("masala:q.b5.jadd.2", out)
        self.assertIn("qawl:q.b5.jadd.2.maliki", out)

    def test_repair_tools_bind_to_the_masala_own_variable(self):
        m = {"id": "masala:q.b5.bint", "variables": ["var:q.b5.bint.heirs"]}
        cond = extract.bind_to_masala({"var": "var:q.b5.heirs", "op": "eq", "value": "x"}, m)
        self.assertEqual("var:q.b5.bint.heirs", cond["var"])
        shared = {"id": "masala:q.b5.kharqa", "variables": ["var:q.b5.heirs"]}
        self.assertEqual("var:q.b5.heirs", extract.bind_to_masala({"var": "var:q.b5.heirs", "op": "eq",
                                                                   "value": "x"}, shared)["var"])


class EmptyAndRetiredMasailDoNotShip(unittest.TestCase):
    def corpus(self):
        c = Corpus()

        def add(t, e):
            k = e.get("id")
            c.entities[k], c.types[k] = e, t
        for mid, status, var in (("masala:a", "active", "var:shared"), ("masala:empty", "active", "var:own"),
                                 ("masala:old", "retired", "var:shared")):
            add("Masala", {"id": mid, "bab_id": "bab:x", "title_key": f"text:{mid[7:]}.t", "status": status,
                           "variables": [var]})
            add("Text", {"id": f"text:{mid[7:]}.t.ar", "key": f"text:{mid[7:]}.t", "owner_ref": mid, "lang": "ar"})
        for v in ("var:shared", "var:own"):
            add("Variable", {"id": v, "name_key": f"text:{v[4:]}.n", "type": "bool"})
            add("Text", {"id": f"text:{v[4:]}.n.ar", "key": f"text:{v[4:]}.n", "owner_ref": v, "lang": "ar"})
        for q, m in (("qawl:a.maliki", "masala:a"), ("qawl:old.maliki", "masala:old")):
            add("Qawl", {"id": q, "masala_id": m, "trust": "R1", "claims": [f"claim:{q[5:]}"]})
            add("Claim", {"id": f"claim:{q[5:]}", "status": "active", "locus_ids": [f"loc:{q[5:]}"]})
            add("Locus", {"id": f"loc:{q[5:]}"})
        c.entities["table:masala:old@maliki"] = {"masala_id": "masala:old", "source_scope": "maliki", "rows": []}
        c.types["table:masala:old@maliki"] = "DecisionTable"
        return c

    def test_empty_and_retired_are_left_out_with_what_lives_only_by_them(self):
        c = self.corpus()
        self.assertEqual(["masala:empty", "masala:old"], pack.drop_unshippable_masail(c))
        for gone in ("masala:empty", "masala:old", "var:own", "text:own.n.ar", "text:empty.t.ar", "qawl:old.maliki",
                     "claim:old.maliki", "loc:old.maliki", "table:masala:old@maliki"):
            self.assertNotIn(gone, c.entities, gone)
        for kept in ("masala:a", "var:shared", "text:shared.n.ar", "qawl:a.maliki", "loc:a.maliki"):
            self.assertIn(kept, c.entities, kept)

    def test_pack_of_the_real_bab_has_no_empty_or_retired_masala(self):
        c = pack.pack_corpus("faraid")
        self.assertEqual([], c.errors)
        with_qawl = {q["masala_id"] for q in c.of("Qawl")}
        self.assertEqual([], [m["id"] for m in c.of("Masala") if m["id"] not in with_qawl or m["status"] == "retired"])


class Curate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pack_dir(Path(tmp.name) / "claims", n=3)
        self.part = self.root / "faraid" / "part.jsonl"
        rows = _jsonl(self.part)
        for r in rows:  # الأوّل حنبليٌّ صاحبُه «الخرقي»، ومعه جدولُ قراره
            if r.get("id") == "qawl:faraid.m01.maliki":
                r.update(madhhab="hanbali", holder="الخرقي")
            if r.get("id") == "qawl:faraid.m02.maliki":   # شرطٌ على متغيّر مسألته
                r["ruling"]["conditions"] = {"var": "var:faraid.v02", "op": "eq", "value": True}
        rows.append({"entity": "DecisionTable", "masala_id": "masala:faraid.m01", "source_scope": "maliki",
                     "rows": [{"when": {"const": True}, "then": "WAJIB", "qawl_id": "qawl:faraid.m01.maliki"}],
                     "default": "UNKNOWN"})
        _write(self.part, rows)
        # معرّفٌ متقاعدٌ سابقاً في القفل: لا يُعاد استعماله (INV-08)
        (self.root / "ids.lock").write_text("qawl:faraid.m01.other\n", encoding="utf-8")
        self.queue = self.root.parent / "queue.jsonl"
        _write(self.queue, [{"why": "النموذج الثاني لم يوافق", "qawl": "qawl:faraid.m00.maliki", "verifier": {"why": "س"}}])

    def apply(self, ops):
        with mock.patch.object(trust, "verified_loci", lambda c, store=None: {k: None for k in c.entities
                                                                               if k.startswith("loc:")}):
            return curate.apply(ops, base=self.root, queue_path=self.queue, stamp="2026-09-29")

    def ent(self):
        return {r.get("id") or f"table:{r['masala_id']}@{r['source_scope']}": r
                for f in (self.root / "faraid").glob("*.jsonl") for r in _jsonl(f)}

    def test_rehome_to_other_keeps_the_old_id_and_moves_claim_locus_and_table(self):
        s = self.apply([{"op": "rehome", "qawl": "qawl:faraid.m01.maliki", "madhhab": "other", "why": "D-021"}])
        new = "qawl:faraid.m01.other.2"   # «other» في القفل: لا يُعاد
        self.assertEqual([("qawl:faraid.m01.maliki", new)], s["rehomed"])
        e = self.ent()
        old, nq = e["qawl:faraid.m01.maliki"], e[new]
        self.assertEqual("R0", old["trust"])
        self.assertEqual(["retired"], [e[k]["status"] for k in old["claims"]])
        self.assertEqual(("other", "الخرقي", "R1"), (nq["madhhab"], nq["holder"], nq["trust"]))
        (k,) = [e[x] for x in nq["claims"]]
        self.assertEqual((new, ["loc:l01"], "active"), (k["subject_ref"], k["locus_ids"], k["status"]))
        self.assertNotIn("table:masala:faraid.m01@maliki", e)
        self.assertEqual(new, e["table:masala:faraid.m01@other.2"]["rows"][0]["qawl_id"])
        # والقديمُ يخرج من الحزمة بآليّة الردّ نفسها
        c = load(self.root)
        self.assertEqual([], c.errors)
        self.assertIn("qawl:faraid.m01.maliki", pack.rejected_qawls(c))
        # ومعادُ التطبيق بلا أثر
        again = self.apply([{"op": "rehome", "qawl": "qawl:faraid.m01.maliki", "madhhab": "other"}])
        self.assertEqual([], again["rehomed"])

    def test_disputed_item_follows_its_qawl(self):
        self.apply([{"op": "rehome", "qawl": "qawl:faraid.m00.maliki", "madhhab": "other"}])
        (item,) = _jsonl(self.queue)
        self.assertEqual(("qawl:faraid.m00.other", "qawl:faraid.m00.maliki", "س"),
                         (item["qawl"], item["moved_from"], item["verifier"]["why"]))
        self.assertEqual("R0", self.ent()["qawl:faraid.m00.other"]["trust"])   # مختلفٌ فيه يبقى R0

    def test_merge_moves_opinions_retires_duplicates_then_the_masala(self):
        ops = [{"op": "rehome", "qawl": "qawl:faraid.m02.maliki", "masala": "masala:faraid.m01"},
               {"op": "retire_masala", "masala": "masala:faraid.m02", "into": "masala:faraid.m01"}]
        self.apply(ops)
        e = self.ent()
        self.assertIn("var:faraid.v02", e["masala:faraid.m01"]["variables"])     # شرطُ المنقول يُقرأ في الباقية
        self.assertEqual("masala:faraid.m01", e["qawl:faraid.m01.maliki.2"]["masala_id"])
        self.assertEqual(("retired", ["merged_into:masala:faraid.m01"]),
                         (e["masala:faraid.m02"]["status"], e["masala:faraid.m02"]["tags"]))

    def test_masala_with_a_live_opinion_is_not_retired(self):
        with self.assertRaises(SystemExit):
            self.apply([{"op": "retire_masala", "masala": "masala:faraid.m02", "into": "masala:faraid.m01"}])
        self.assertEqual("active", self.ent()["masala:faraid.m02"]["status"], "لم تُردّ الملفّات")

    def test_duplicate_retires_claims_and_its_queue_item(self):
        self.apply([{"op": "duplicate", "qawl": "qawl:faraid.m00.maliki", "of": "qawl:faraid.m01.maliki"}])
        self.assertEqual("retired", self.ent()["claim:l00"]["status"])
        self.assertEqual(curate.RETIRED_ITEM, _jsonl(self.queue)[0]["why"])

    def test_rank_from_text_only(self):
        with self.assertRaises(SystemExit):
            self.apply([{"op": "rank", "qawl": "qawl:faraid.m01.maliki", "rank": "mashhur"}])
        self.apply([{"op": "rank", "qawl": "qawl:faraid.m01.maliki", "rank": "riwaya"}])
        self.assertEqual("riwaya", self.ent()["qawl:faraid.m01.maliki"]["rank_in_madhhab"])


class CorpusAfterResolution(unittest.TestCase):
    """وقائعُ المدوّنة الحقيقية بعد D-107."""

    @classmethod
    def setUpClass(cls):
        cls.c = load(ROOT / "claims")

    def live(self, q):
        return [k for k in q["claims"] if self.c.entities[k]["status"] != "retired"]

    def test_no_live_hanbali_opinion_held_by_al_kharaqi_alone(self):
        bad = [q["id"] for q in self.c.of("Qawl") if q["madhhab"] == "hanbali" and self.live(q)
               and (q.get("holder") or "").split(" (")[0] == "الخرقي"]
        self.assertEqual([], bad)

    def test_merged_masail_are_retired_and_point_to_their_kept_twin(self):
        for old, kept in (("b210.ishtibah_al_nikah_al_sahih_bi_al_fasid", "b174.ishtibah_al_nikah_al_sahih_bil_fasid_fii_al_mirath"),
                          ("b26.ibna_amm_ahaduhuma_akh_li_um", "b58.ibna_amm_ahaduhuma_akh_li_umm"),
                          ("b58.adad_al_jaddat_al_warithat", "b54.maximum_number_of_inheriting_grandmothers")):
            m = self.c.entities[f"masala:faraid.{old}"]
            self.assertEqual("retired", m["status"])
            self.assertIn(f"merged_into:masala:faraid.{kept}", m["tags"])
            # الباقيةُ قد تُدمج بعدُ في توأمٍ أوفى (D-1xx-held-g1: b58 ⇐ b295): تُتبع السلسلةُ حتى مسألةٍ حيّة
            k, seen = self.c.entities[f"masala:faraid.{kept}"], set()
            while k["status"] == "retired" and k["id"] not in seen:
                seen.add(k["id"])
                nxt = [t[len("merged_into:"):] for t in k.get("tags", []) if t.startswith("merged_into:")]
                self.assertEqual(1, len(nxt), f"{k['id']}: متقاعدةٌ بلا مسألةٍ باقيةٍ واحدة")
                k = self.c.entities[nxt[0]]
            self.assertEqual("active", k["status"])

    def test_no_condition_reads_a_value_its_variable_does_not_declare(self):
        """التصادمان المقيسان (ص78 وص292) لا يعودان."""
        for q in self.c.of("Qawl"):
            if "b78.mirath_bint" in q["id"] or "b292.kharqa" in q["id"]:
                v = self.c.entities[q["ruling"]["conditions"]["var"]]
                self.assertIn(q["masala_id"][len("masala:faraid."):].split(".", 1)[1], v["id"])


if __name__ == "__main__":
    unittest.main()
