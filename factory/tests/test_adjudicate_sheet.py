"""التحكيمُ بورقةٍ عمياء (D-111): المزوّراتُ تُصحَّح أوّلاً، ولا يُطبَّق حكمٌ بلا اجتيازها."""
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import adjudicate as adj

CASE = {"qawl": "qawl:faraid.x.hanbali", "title": "المغني", "question": "سؤال", "who": "أحمد",
        "hukm": "THABIT", "excerpt": "قال أحمد يرث", "objection": "اعتراض",
        "context": "قال أحمد يرث الجد مع الاخوة"}


def key(real=8, forged=4):
    items = {f"c{i:03d}": {"qawl": f"qawl:faraid.r{i}", "kind": "real"} for i in range(real)}
    items |= {f"f{i:03d}": {"qawl": f"qawl:faraid.f{i}", "kind": "hukm"} for i in range(forged)}
    return items


class ForgeTest(unittest.TestCase):
    def test_holder_forgery_names_someone_absent_from_the_page(self):
        f = adj._forge(CASE, "holder", random.Random(1), [CASE])
        self.assertNotEqual(f["who"], CASE["who"])
        mark = adj.FORGE_HOLDERS[f["who"]]
        self.assertNotIn(adj.normalize(mark), adj.normalize(CASE["context"]))

    def test_hukm_forgery_inverts_a_decisive_ruling(self):
        case = dict(CASE, hukm="JAIZ")
        self.assertEqual(adj._forge(case, "hukm", random.Random(1), [])["hukm"], "LA_YAJUZ")

    def test_polarity_dependent_ruling_is_not_a_fair_probe(self):
        # «ثابت/منتفٍ» تبعٌ لصيغة السؤال: قلبُه مسطرةٌ ملتبسة (سقوط v1)
        self.assertIsNone(adj._forge(CASE, "hukm", random.Random(1), []))

    def test_forgeries_follow_the_sources_of_the_real_items(self):
        """⛔ D-148: حقيقيٌّ كلُّه من «الشرح الكبير» ومزوّراتٌ كلُّها من «المغني» = مسطرةٌ يُعرف مزوَّرُها بعنوانه."""
        real = [dict(CASE, qawl=f"qawl:faraid.r{i}", title="الشرح الكبير") for i in range(10)]
        def case(tag, i, title):
            return dict(CASE, qawl=f"qawl:faraid.{tag}{i}", title=title, hukm="LA_YAJUZ",
                        excerpt=f"نص {tag} {i}", context=f"صفحة {tag} {i} قال أحمد")
        pool = [case("m", i, "المغني") for i in range(30)] + [case("s", i, "الشرح الكبير") for i in range(30)]
        random.Random(3).shuffle(pool)
        got = adj._forgeries(real, pool, 20, random.Random(1))
        self.assertEqual(20, len(got))
        self.assertEqual({"الشرح الكبير"}, {f["title"] for _, f in got}, "المزوّراتُ من غير مصدر الحقيقيّ")
        # وإن لم يكفِ مصدرُ الحقيقيّ كُمّلت من غيره ولا تنقص المسطرة
        few = [p for p in pool if p["title"] == "المغني"] + [p for p in pool if p["title"] != "المغني"][:5]
        got = adj._forgeries(real, few, 20, random.Random(1))
        self.assertEqual(20, len(got))
        self.assertGreaterEqual(sum(f["title"] == "الشرح الكبير" for _, f in got), 4)

    def test_no_forgery_from_a_retired_ancestor_sharing_the_real_items_locus(self):
        """⛔ D-151: السلفُ المتقاعد (‏`revalue`/`reframe` ينسخان موضعه) يعرض المقتطفَ نفسَه بجوار خَلَفه في الورقة."""
        ents = {
            "claim:new": {"entity": "Claim", "subject_ref": "qawl:faraid.m.maliki.3", "locus_ids": ["loc:a"],
                          "status": "disputed"},
            "claim:old": {"entity": "Claim", "subject_ref": "qawl:faraid.m.maliki.2", "locus_ids": ["loc:a"],
                          "status": "retired"},
            "claim:far": {"entity": "Claim", "subject_ref": "qawl:faraid.n.hanafi", "locus_ids": ["loc:b"],
                          "status": "active"},
        }
        ctxt = {"entities": ents, "disputed": {"qawl:faraid.m.maliki.3": [ents["claim:new"]]}}
        twins = adj._locus_twins(ctxt, [{"qawl": "qawl:faraid.m.maliki.3"}])
        self.assertIn("qawl:faraid.m.maliki.2", twins)
        self.assertNotIn("qawl:faraid.n.hanafi", twins)

    def test_excerpt_forgery_is_not_on_the_page(self):
        other = dict(CASE, context="نص آخر لا صلة له", excerpt="للزوج النصف مع عدم الولد")
        f = adj._forge(CASE, "excerpt", random.Random(1), [CASE, other])
        self.assertNotIn(adj.normalize(f["excerpt"]), adj.normalize(CASE["context"]))


class ScoreTest(unittest.TestCase):
    def test_unanswered_forgery_is_not_a_rejection(self):
        k = key()
        v = {cid: "reject" for cid in k if cid.startswith("f")}
        v.pop("f000")
        s = adj.score_sheet(k, v)
        self.assertEqual(s["forged_rejected"], 3)
        self.assertFalse(s["pass"])
        self.assertIn("f000", s["missing"])

    def test_passes_only_at_threshold(self):
        k = key(forged=20)
        v = {cid: "accept" for cid in k}
        for cid in [c for c in k if c.startswith("f")][:17]:
            v[cid] = "reject"
        self.assertTrue(adj.score_sheet(k, v)["pass"])          # 17/20 = 85٪
        v["f016"] = "abstain"
        self.assertFalse(adj.score_sheet(k, v)["pass"])         # التوقّف في مزوّرة ليس ردّاً


class IngestTest(unittest.TestCase):
    def run_ingest(self, verdicts, k):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "key.json").write_text(json.dumps({"items": k}), encoding="utf-8")
            (d / "verdicts_01.json").write_text(json.dumps(
                [{"id": cid, "verdict": v, "why": "سبب"} for cid, v in verdicts.items()]), encoding="utf-8")
            with mock.patch.object(adj, "_apply") as apply, mock.patch.object(adj, "ROOT", d), \
                 mock.patch.object(adj, "_rows", lambda q: [{"why": adj.DISPUTE, "qawl": x["qawl"]} for x in k.values()]):
                (d / "qa").mkdir()
                report = adj.ingest_sheet("faraid", d, d / "key.json")
            return report, apply

    def test_failed_calibration_applies_nothing(self):
        k = key()
        report, apply = self.run_ingest({cid: "accept" for cid in k}, k)
        self.assertFalse(report["applied"])
        apply.assert_not_called()

    def test_passed_calibration_applies_only_real_items(self):
        k = key()
        v = {cid: ("reject" if cid.startswith("f") else "accept") for cid in k}
        report, apply = self.run_ingest(v, k)
        self.assertTrue(report["applied"])
        applied = {q for q, *_ in apply.call_args[0][1]}
        self.assertEqual(applied, {x["qawl"] for x in k.values() if x["kind"] == "real"})
        self.assertTrue(all(m == adj.SHEET_ARBITER for *_, m in apply.call_args[0][1]))

    def test_sheet_arbiter_is_an_independent_family(self):
        used = {adj.model_family(m) for m in adj.EXTRACTOR + adj.VERIFIER}
        self.assertNotIn(adj.model_family(adj.SHEET_ARBITER), used)


if __name__ == "__main__":
    unittest.main()
