"""MT.0 · MT.1 (D-135): مصادرُ ترجيحات العلماء في السجلّ، والمخطط (`Alim` · `Ikhtiyar` · `ikhtiyar`)،
والحرّاس: قولٌ `other` لا يتجاوز R2، ولا دعوى اختيارٍ في claims القول، والمعاصرون من قائمة المالك وحدها."""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory.claims import ROOT, check_references, load
from fiqhlab_factory.schema import validate
from fiqhlab_factory.trust import compute_rank, guard as trust_guard, verified_loci
from fiqhlab_factory.ulama import (ALLOWLIST, allowlist_errors, display_order, guard, load_allowlist)
from test_trust import corpus

MT0 = {
    "src:al-insaf": "1-2-1955-58", "src:al-muhalla": "10-1928-33", "src:al-ikhtiyarat-al-fiqhiyya": "1374-1954",
    "src:majmuat-fatawa-ibn-taymiyya": "5-1908-11", "src:nayl-al-awtar": "1344-7",
    "src:maalim-al-sunan": "AAlexandrina-150342", "src:subul-al-salam": "AAlexandrina-194194",
    "src:fath-al-bari": "FathAlbariBulagh", "src:ilam-al-muwaqqiin": "1-2-1325-1907",
    "src:zad-al-maad": "AAlexandrina-051321",
}
# كتبُ ابن تيمية وابن القيم ومن جمع اختياراتِه: الانتماءُ على العالِم لا على الكتاب (D-135 §٢)
NO_MADHHAB = {"src:al-ikhtiyarat-al-fiqhiyya", "src:majmuat-fatawa-ibn-taymiyya", "src:ilam-al-muwaqqiin",
              "src:zad-al-maad"}
# ما ثبتت طبعتُه القديمة بصورة عنوانها فصار نصُّه مشحوناً (D-210)، ومعه ما يلزم أن يحمله سطرُ طبعته دليلاً:
# العنصرُ، والسنة، والمطبعة، وموضعُ صفحة العنوان، والقرار
VERIFIED = {"src:zad-al-maad": ("AAlexandrina-051321", "1347", "المطبعة المصرية", "صفحةُ العنوان (الورقة 1)",
                                "D-210")}
ALLOW = {"included": [{"id": "alim:ok", "name": "مقبول"}], "excluded": [{"group": "م", "ids": ["alim:bad"]}]}


def sources() -> dict[str, dict]:
    rows = [json.loads(ln) for ln in (ROOT / "claims" / "common" / "sources.jsonl").read_text(encoding="utf-8")
            .splitlines() if ln.strip()]
    return {r["id"]: r for r in rows if r.get("entity") == "Source"}


class SourcesRegistryTest(unittest.TestCase):
    """MT.0: المصادرُ العشرة مسجَّلةٌ بعنصر أرشيفها، ولا يُشحن نصُّها قبل التحقق من طبعتها (R-01 · INV-09)."""

    def test_registered_with_archive_item(self):
        s = sources()
        for sid, item in MT0.items():
            with self.subTest(sid):
                self.assertIn(sid, s)
                self.assertIn(item, s[sid]["edition"])
                self.assertEqual([], validate("Source", {k: v for k, v in s[sid].items() if k != "entity"}))

    def test_not_shippable_until_edition_verified(self):
        s = sources()
        for sid in sorted(MT0.keys() - VERIFIED.keys()):
            with self.subTest(sid):
                self.assertFalse(s[sid]["shippable_text"])
                self.assertEqual("unverified", s[sid]["license"])
                self.assertIn("⏳", s[sid]["edition"])

    def test_verified_edition_ships_with_its_evidence(self):
        """D-210: طبعةٌ قديمةٌ ثبتت بصورة عنوانها (لا تحقيقَ حديثاً ولا «حقوق الطبع محفوظة») يُشحن متنُها،
        وسطرُ طبعتها يحمل دليلَه؛ وكتابُ ابن القيّم اجتهادٌ لا تقريرُ مذهب فلا `madhhab_text` (D-043 · D-202)."""
        s = sources()
        for sid, evidence in VERIFIED.items():
            with self.subTest(sid):
                self.assertTrue(s[sid]["shippable_text"])
                self.assertEqual("public-domain", s[sid]["license"])
                self.assertNotIn("⏳", s[sid]["edition"])
                for needle in evidence:
                    self.assertIn(needle, s[sid]["edition"])
                self.assertNotIn("madhhab_text", s[sid]["role"])
                self.assertNotIn("madhhab", s[sid])

    def test_madhhab_on_scholar_not_book(self):
        s = sources()
        for sid in NO_MADHHAB:
            self.assertNotIn("madhhab", s[sid])
        self.assertEqual("zahiri", s["src:al-muhalla"]["madhhab"])
        self.assertEqual("hanbali", s["src:al-insaf"]["madhhab"])

    def test_registry_ids_unique(self):
        import re
        text = (ROOT / "docs" / "SOURCES_REGISTRY.md").read_text(encoding="utf-8")
        books = text.split("## الكتب", 1)[1].split("\n## ", 1)[0]
        ids = re.findall(r"^\| (SRC-\d{3}) \|", books, re.M)
        self.assertEqual(sorted({i for i in ids if ids.count(i) > 1}), [])


class SchemaTest(unittest.TestCase):
    def test_new_entities(self):
        self.assertEqual([], validate("Alim", {"id": "alim:ibn-taymiyya", "name_key": "text:alim.ibn-taymiyya",
                                                "era": "mutaqaddim", "death_ah": 728, "affiliation": "hanbali"}))
        self.assertTrue(validate("Alim", {"id": "alim:x", "name_key": "text:x", "era": "modern"}))
        self.assertTrue(validate("Alim", {"id": "alim:x", "name": "اسم", "era": "muasir"}))  # الاسم مفتاحُ نصّ (INV-11)
        x = {"id": "ikhtiyar:a", "alim_id": "alim:a", "masala_id": "masala:m", "target_qawl_ids": ["qawl:q"],
             "claim_id": "claim:c"}
        self.assertEqual([], validate("Ikhtiyar", x))
        self.assertTrue(validate("Ikhtiyar", dict(x, target_qawl_ids=[])))
        self.assertTrue(validate("Ikhtiyar", dict(x, trust="R3")))

    def test_kind_and_role_and_alim_id(self):
        claim = {"id": "claim:c", "kind": "ikhtiyar", "subject_ref": "qawl:q", "statement": "s",
                 "locus_ids": ["loc:a"], "trust": "R1", "status": "active"}
        self.assertEqual([], validate("Claim", claim))
        qawl = {"id": "qawl:q", "masala_id": "masala:m", "madhhab": "other", "holder": "ابن تيمية",
                "alim_id": "alim:ibn-taymiyya", "rank_in_madhhab": "unknown",
                "ruling": {"hukm": "THABIT", "conditions": {"const": True}}, "trust": "R1", "claims": []}
        self.assertEqual([], validate("Qawl", qawl))
        self.assertTrue(validate("Qawl", dict(qawl, alim_id="ibn-taymiyya")))


class GuardTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def other_corpus(self, spec, trust="R1"):
        c = corpus(self.store, spec, qawl_trust=trust)
        c.entities["qawl:q"]["madhhab"] = "other"
        return c

    def test_other_capped_at_r2_even_with_madhhab_source(self):
        # مصدرٌ سُجّل بالخطأ `madhhab = other` ودوره نصُّ مذهبٍ وترجيح: لا يرفع قولَ other فوق R2
        spec = [("claim:1", "ruling", "src:m", "active", True), ("claim:2", "tarjih", "src:t", "active", True)]
        c = self.other_corpus(spec)
        for s in ("src:m", "src:t"):
            c.entities[s]["madhhab"] = "other"
        self.assertEqual("R2", compute_rank(c, c.entities["qawl:q"], verified_loci(c, self.store)))
        # ورتبةُ المذهب كما هي: القولُ نفسُه منسوباً إلى مذهبه يبلغ R3+
        c.entities["qawl:q"]["madhhab"] = "shafii"
        for s in ("src:m", "src:t"):
            c.entities[s]["madhhab"] = "shafii"
        self.assertEqual("R3+", compute_rank(c, c.entities["qawl:q"], verified_loci(c, self.store)))

    def test_declared_other_above_r2_rejected(self):
        c = self.other_corpus([("claim:1", "attribution", "src:a", "active", True)], trust="R3")
        self.assertTrue(any("other" in e and "R2" in e for e in guard(c, ALLOW)))
        self.assertTrue(any("D-135" in e for e in trust_guard(c, self.store)))

    def test_ikhtiyar_claim_inside_qawl_rejected(self):
        # لولا الحارس لرفعت دعوى الاختيار القولَ من R1 إلى R2 بمؤلّفٍ ثانٍ
        c = corpus(self.store, [("claim:1", "attribution", "src:a", "active", True),
                                ("claim:2", "ikhtiyar", "src:b", "active", True)])
        self.assertTrue(any("دعوى اختيارٍ" in e for e in guard(c, ALLOW)))
        c = corpus(self.store, [("claim:1", "attribution", "src:a", "active", True)])
        self.assertEqual([], guard(c, ALLOW))

    def put(self, c, t, e):
        c.entities[e["id"]], c.types[e["id"]] = e, t

    def test_ikhtiyar_entity(self):
        c = corpus(self.store, [("claim:1", "attribution", "src:a", "active", True)])
        self.put(c, "Alim", {"id": "alim:t", "name_key": "text:alim.t", "era": "mutaqaddim", "death_ah": 728})
        self.put(c, "Claim", {"id": "claim:x", "kind": "tarjih", "subject_ref": "qawl:q", "statement": "s",
                              "locus_ids": ["loc:b"], "trust": "R1", "status": "active"})
        x = {"id": "ikhtiyar:1", "alim_id": "alim:t", "masala_id": "masala:m", "target_qawl_ids": ["qawl:q"],
             "claim_id": "claim:x"}
        self.put(c, "Ikhtiyar", x)
        self.assertTrue(any("ليست من نوع ikhtiyar" in e for e in guard(c, ALLOW)))
        c.entities["claim:x"]["kind"] = "ikhtiyar"
        self.assertEqual([], guard(c, ALLOW))
        # والاختيارُ في كيانه لا يمسّ رتبة القول
        self.assertEqual("R1", compute_rank(c, c.entities["qawl:q"], verified_loci(c, self.store)))
        x["masala_id"] = "masala:other"
        self.assertTrue(any("من مسألةٍ أخرى" in e for e in guard(c, ALLOW)))

    def test_dangling_alim_reference(self):
        c = corpus(self.store, [])
        self.put(c, "Ikhtiyar", {"id": "ikhtiyar:1", "alim_id": "alim:ghost", "masala_id": "masala:m",
                                 "target_qawl_ids": ["qawl:q"], "claim_id": "claim:ghost"})
        errs = check_references(c)
        self.assertTrue(any("alim:ghost" in e for e in errs))
        self.assertTrue(any("claim:ghost" in e for e in errs))

    def test_contemporaries_allowlist(self):
        c = corpus(self.store, [])
        self.put(c, "Alim", {"id": "alim:ok", "name_key": "text:a", "era": "muasir"})
        self.assertEqual([], guard(c, ALLOW))
        self.put(c, "Alim", {"id": "alim:stranger", "name_key": "text:b", "era": "muasir"})
        self.assertTrue(any("خارج قائمة المالك" in e for e in guard(c, ALLOW)))
        del c.entities["alim:stranger"], c.types["alim:stranger"]
        # والمستبعَدُ لا يدخل ولو وُسم متقدّماً
        self.put(c, "Alim", {"id": "alim:bad", "name_key": "text:c", "era": "mutaqaddim"})
        self.assertTrue(any("مستبعَد" in e for e in guard(c, ALLOW)))

    def test_allowlist_file(self):
        data = load_allowlist(ALLOWLIST)
        self.assertEqual([], allowlist_errors(data))
        inc = {r["id"] for r in data["included"]}
        care = {r["id"] for r in data["included"] if r.get("special_care")}
        self.assertEqual({"alim:ibn-uthaymin", "alim:al-munajjid", "alim:al-tarifi", "alim:al-alwan"}, care)
        self.assertLessEqual({"alim:ibn-baz", "alim:al-albani"}, inc)
        groups = {g["group"] for g in data["excluded"]}
        self.assertEqual({"المدخلي وحزبه", "الحازمية", "الإخوان"}, groups)
        self.assertTrue(allowlist_errors({"included": [{"id": "alim:a", "name": "أ"}],
                                          "excluded": [{"group": "g", "ids": ["alim:a"]}]}))

    def test_display_order_by_death_then_birth(self):
        got = display_order([{"id": "alim:c"}, {"id": "alim:b", "death_ah": 1421},
                             {"id": "alim:a", "death_ah": 1420, "birth_ah": 1333},
                             {"id": "alim:d", "death_ah": 1420, "birth_ah": 1330}])
        self.assertEqual(["alim:d", "alim:a", "alim:b", "alim:c"], [a["id"] for a in got])

    def test_live_corpus_clean(self):
        c = load(ROOT / "claims")
        self.assertEqual([], c.errors)
        self.assertEqual([], guard(c))


if __name__ == "__main__":
    unittest.main()
