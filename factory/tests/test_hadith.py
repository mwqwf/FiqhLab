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

    def test_batched_sheet_is_judged_per_batch_and_merged_per_judge(self):
        """D-225: ورقةٌ مقسومةٌ دفعاتٍ بمفتاحٍ واحد، والحَكَمُ يكتب لكلّ دفعةٍ ملفّاً فيُجمع حَكَماً واحداً."""
        self.harvest()
        out, key = self.root / "sheet", self.root / "sheet.key.json"
        res = hadith.export_sheet("p", out, key, root=self.root, candidates=self.cand, store=self.store, forged=1,
                                  batch_size=1)
        items = json.loads(key.read_text(encoding="utf-8"))["items"]
        files = sorted(out.glob("batch_*.json"))
        self.assertEqual(len(items), len(files))
        self.assertEqual(res["batches"], len(files))
        self.assertIn("judge_<حرفك>_<رقم الدفعة>.json", (out / "BRIEF.md").read_text(encoding="utf-8"))
        for judge in "ABC":
            for n, f in enumerate(files, 1):
                got = [{"id": x["id"], "verdict": "accept" if items[x["id"]]["kind"] == "real" else "reject", "why": "—"}
                       for x in json.loads(f.read_text(encoding="utf-8"))]
                (out / f"judge_{judge}_{n:02d}.json").write_text(json.dumps(got, ensure_ascii=False), encoding="utf-8")
        rep = hadith.apply_sheet("p", out, key, root=self.root, candidates=self.cand)
        self.assertEqual(["A", "B", "C"], sorted(rep["judges"]))       # لا «A_01» حَكَماً مستقلّاً ناقصاً
        self.assertTrue(rep["pass"])
        self.assertEqual(1, rep["stats"]["accepted"])
        self.assertEqual(1, len(load(self.root / "claims").of("Istidlal")))

    def test_reexport_leaves_no_stale_batch(self):
        self.harvest()
        out, key = self.root / "sheet", self.root / "sheet.key.json"
        hadith.export_sheet("p", out, key, root=self.root, candidates=self.cand, store=self.store, forged=1, batch_size=1)
        hadith.export_sheet("p", out, key, root=self.root, candidates=self.cand, store=self.store, forged=1)
        self.assertEqual(["batch_01.json"], [f.name for f in out.glob("batch_*.json")])


class ForgeryPoolTest(unittest.TestCase):
    def test_forgeries_come_from_this_pack_and_look_like_real_items(self):
        """D-225: ملفٌّ واحدٌ لحزمٍ عدّة — لا مزوّرةَ من حزمةٍ أخرى، ولا إحالةَ بلا متن، ولا مقطعاً عارياً."""
        row = {"scope": "qawl", "qawl_id": "qawl:salah.x.a", "masala_id": "masala:salah.x", "matn": "متن"}
        every = [dict(row, pack="salah", excerpt="1"),
                 dict(row, pack="faraid", excerpt="2", masala_id="masala:faraid.y"),
                 {**row, "excerpt": "3", "masala_id": "masala:faraid.y"},                  # صفٌّ قديمٌ بلا حزمة = الفرائض
                 dict(row, pack="salah", excerpt="4", matn=""),                            # «حديثُ فلان» بلا متن
                 dict(row, pack="salah", excerpt="5", scope="bare")]                       # آيةٌ بلا صيغة استشهاد
        self.assertEqual(["1"], [r["excerpt"] for r in hadith.forgery_pool(every, "salah")])
        self.assertEqual(["2", "3"], [r["excerpt"] for r in hadith.forgery_pool(every, "faraid")])


class RematnTest(unittest.TestCase):
    """D-277: متنٌ قصّه الحصاد عند «:» يُمدّ في موضعه حرفاً من المخزن، والمعرّفاتُ باقية."""
    SEG = ("لعموم ما روي من قوله عليه الصلاة والسلام وقد سئل أى الأعمال أفضل قال : الصلاة لأول ميقاتها والحديث متفق "
           "عليه وهذه الزيادة فيه أعني لأول ميقاتها مختلف فيها . المسئلة الثانية اختلفوا من صلاة العصر في موضعين")

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        (self.d / "store").mkdir()
        (self.d / "store" / "kitab.jsonl").write_text(json.dumps(
            {"path": ["كتاب الصلاة"], "page": 7, "text": self.SEG}, ensure_ascii=False) + "\n", encoding="utf-8")
        ex = "قوله عليه الصلاة والسلام وقد سئل"
        rows = [{"entity": "Locus", "id": "loc:1", "source_id": "src:kitab", "path": ["كتاب الصلاة"], "page": 7,
                 "excerpt": ex, "excerpt_hash": excerpt_hash(ex)},
                {"entity": "Dalil", "id": "dalil:salah.hadith.x", "kind": "hadith", "text_locus": "loc:1"},
                {"entity": "Text", "id": "text:wajh.salah.hadith.x.ar", "owner_ref": "dalil:salah.hadith.x",
                 "kind": "wajh", "body": "وقد سئل"}]
        (self.d / "claims" / "salah").mkdir(parents=True)
        self.f = self.d / "claims" / "salah" / "hadith.kitab.jsonl"
        self.f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")

    def run_fix(self, matn):
        return hadith.rematn([{"dalil_id": "dalil:salah.hadith.x", "matn": matn, "why": "اختبار"}],
                             claims_dir=self.d / "claims", store=self.d / "store")

    def test_matn_after_colon_extends_the_excerpt_literally_and_keeps_ids(self):
        self.assertEqual(1, len(self.run_fix("الصلاة لاول ميقاتها")))
        rows = {r["id"]: r for r in map(json.loads, self.f.read_text(encoding="utf-8").splitlines())}
        loc = rows["loc:1"]
        self.assertEqual("قوله عليه الصلاة والسلام وقد سئل أى الأعمال أفضل قال : الصلاة لأول ميقاتها", loc["excerpt"])
        self.assertEqual(excerpt_hash(loc["excerpt"]), loc["excerpt_hash"])
        self.assertEqual("الصلاة لأول ميقاتها", rows["text:wajh.salah.hadith.x.ar"]["body"])   # بهمزته كالأصل
        self.assertEqual([], self.run_fix("الصلاة لاول ميقاتها"))                              # ثابتٌ عند الإعادة

    def test_matn_not_in_the_page_or_far_after_the_opener_is_refused(self):
        for matn in ("الصلاة في وقتها", "اختلفوا من صلاة العصر", "صلاه"):   # غائب · بعيدٌ عن الصيغة · كلمةٌ واحدة
            with self.subTest(matn=matn), self.assertRaises(SystemExit):
                self.run_fix(matn)
        self.assertIn('"body": "وقد سئل"', self.f.read_text(encoding="utf-8"))             # لا كتابةَ عند الرفض


def _qawl(pack: str, name: str) -> dict:
    return {"entity": "Qawl", "id": f"qawl:{pack}.{name}.hanafi", "masala_id": f"masala:{pack}.{name}",
            "madhhab": "hanafi", "rank_in_madhhab": "unknown", "ruling": {"hukm": "THABIT", "conditions": {"const": True}},
            "trust": "R1", "claims": []}


class MatnIndexTest(unittest.TestCase):
    """MH.5 (D-284): الفهرسُ العكسيّ — المتنُ الواحدُ يُجمع بمطابقةٍ مطبَّعةٍ تامّة، والمتقاربان لا يُجمعان."""

    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.claims = self.d / "claims"

    def write(self, pack: str, items: list[tuple[str, str, int]], *, agree: bool = True) -> None:
        """items: (اسمُ المسألة، المتن، الصفحة) — لكلٍّ قولٌ ودليلٌ مقبول."""
        (self.claims / pack).mkdir(parents=True, exist_ok=True)
        qs, rows = [], []
        for name, matn, page in items:
            q = _qawl(pack, name)
            qs += [q, {"entity": "Masala", "id": q["masala_id"], "bab_id": f"bab:{pack}", "title_key": "text:t",
                       "question_key": "text:q", "status": "active", "variables": []}]
            r = {"kind": "qala", "source_id": "src:bk", "page": page, "path": KITAB, "matn": matn,
                 "excerpt": "قال النبي ﷺ " + matn, "qawl_id": q["id"]}
            rows += hadith.hadith_rows(r, pack=pack, vmodel="panel", run="t")
        for r in rows:
            if r["entity"] == "Claim":
                r["verifier"]["agree"] = agree
        for f, es in (("qawl.jsonl", qs), (f"hadith.bk{len(list((self.claims / pack).glob('hadith.*')))}.jsonl", rows)):
            with (self.claims / pack / f).open("a", encoding="utf-8") as fh:
                fh.write("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in es))

    def test_key_drops_diacritics_hamzas_ta_alif_salla_and_non_letters(self):
        self.assertEqual(hadith.matn_key("لا يَرِثُ القاتِلُ شيئاً."), hadith.matn_key("«لا يرث القاتل شيئا»"))
        self.assertEqual(hadith.matn_key("هو الطَّهورُ ماؤُه، الحِلُّ مَيْتَتُه"), hadith.matn_key("هو الطهور ماوه الحل ميتته"))
        self.assertEqual(hadith.matn_key("الصلاةُ لأوّلِ وقتِها ﷺ (1)"), hadith.matn_key("الصلاه لاول وقتها"))
        self.assertEqual("انما الولا لمن اعتق", hadith.matn_key("إنّما الوَلاءُ لِمَن أعتَقَ صلى الله عليه وسلم"))

    def test_the_same_matn_across_packs_and_masail_is_one_group(self):
        self.write("faraid", [("b1.kafir", "لا يَرِثُ الكافرُ المسلمَ", 10)])
        self.write("salah", [("b9.x", "لا يرث الكافر المسلم.", 77)])
        (g,) = hadith.matn_index(self.claims)
        self.assertEqual(["faraid", "salah"], [m["pack"] for m in g["members"]])
        self.assertEqual({"masala:faraid.b1.kafir", "masala:salah.b9.x"}, {m["masala_id"] for m in g["members"]})
        s = hadith.index_summary([g])
        self.assertEqual((1, 1, 2), (s["grouped"], s["cross_masail"], s["masail_in_cross"]))

    def test_close_matns_are_not_grouped(self):
        # صدرٌ مشترك لحديثين مختلفين، وكلماتٌ واحدةٌ بترتيبٍ يقلب المعنى، وزيادةُ حرفٍ واحد
        self.write("faraid", [("b1.a", "من ترك مالا فلورثته ومن ترك كلا فإلي", 1),
                              ("b2.b", "من ترك مالا فلورثته وأنا وارث من لا وارث له", 2),
                              ("b3.c", "لا يرث الكافر المسلم", 3),
                              ("b4.d", "لا يرث المسلم الكافر", 4),
                              ("b5.e", "لا يتوارث أهل ملتين شتى", 5),
                              ("b6.f", "لا يتوارث أهل ملتين", 6)])
        rows = hadith.matn_index(self.claims)
        self.assertEqual(6, len(rows))
        self.assertTrue(all(len(g["members"]) == 1 for g in rows))

    def test_short_matn_is_never_merged_and_unverified_dalil_is_left_out(self):
        self.write("faraid", [("b1.a", "التصفيق للنساء", 1), ("b2.b", "التصفيق للنساء", 2)])
        self.write("salah", [("b3.c", "لا يرث القاتل شيئا", 3)], agree=False)
        rows = hadith.matn_index(self.claims)
        self.assertEqual(2, len(rows))
        self.assertTrue(all(len(g["members"]) == 1 and g["members"][0]["pack"] == "faraid" for g in rows))

    def test_ship_index_keeps_only_this_packs_shipped_dalils_and_cross_masail_rows(self):
        self.write("faraid", [("b1.kafir", "لا يرث الكافر المسلم", 10), ("b2.qatil", "لا يرث القاتل شيئا", 11)])
        self.write("salah", [("b9.x", "لا يرث الكافر المسلم", 77)])
        rows = hadith.matn_index(self.claims)
        c = load(self.claims / "faraid")
        out = self.d / "pack"
        out.mkdir()
        sha = hadith.ship_index("faraid", c, out, rows)
        (r,) = [json.loads(l) for l in (out / hadith.INDEX_FILE).read_text(encoding="utf-8").splitlines()]
        self.assertEqual({"masala:faraid.b1.kafir", "masala:salah.b9.x"}, {m["masala_id"] for m in r["members"]})
        self.assertEqual(64, len(sha))
        # مسألةُ هذه الحزمة محجوبةٌ من نسختها ⇐ لا صفّ، ويُزال الملفُّ القديم
        del c.entities["masala:faraid.b1.kafir"]
        self.assertIsNone(hadith.ship_index("faraid", c, out, rows))
        self.assertFalse((out / hadith.INDEX_FILE).exists())

    def test_committed_index_is_fresh(self):
        want = [json.loads(l) for l in hadith.INDEX.read_text(encoding="utf-8").splitlines() if l.strip()]
        self.assertEqual(want, hadith.matn_index(), "qa/hadith_index.jsonl قديم — python -m fiqhlab_factory.hadith index")


if __name__ == "__main__":
    unittest.main()
