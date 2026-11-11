"""التصديرُ الموجَّهُ لجسر خلاف المواريث وترقيةُ المرشّحين بعده (D-201).

⛔ درسُ D-080: لا تُموَّه الدالّةُ المختبَرة. المدوّنةُ مصغّرةٌ في مجلّدٍ مؤقّت ومخزنٍ مؤقّت، والتصديرُ
والإدخالُ (‏`ingest_sheet` كما هو بلا تعديل) والترقيةُ تجري حقيقيّاً، والرتبةُ يحسبها `compute_rank`.
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import corroborate_bridge as br
from fiqhlab_factory import corroborate_sheet as cs
from fiqhlab_factory import faraid_khilaf as fk
from fiqhlab_factory import trust
from fiqhlab_factory.claims import check_id_lock, load, write_lock
from tests.test_corroborate_sheet import COMMON, P, masala, write

CODE = "khilaf:radd_ala_ahl_al_furud"
CODES = {CODE: "khilaf"}
SOURCES = [
    {"entity": "Source", "id": "src:hb", "title": "كتاب الحنفية", "author": "مؤلف حنفي", "role": ["madhhab_text"],
     "madhhab": "hanafi", "edition": "طبعة اختبار", "text_origin": "author", "license": "public-domain",
     "shippable_text": True},
    {"entity": "Source", "id": "src:mb", "title": "كتاب المالكية", "author": "مؤلف مالكي", "role": ["madhhab_text"],
     "madhhab": "maliki", "edition": "طبعة اختبار", "text_origin": "author", "license": "public-domain",
     "shippable_text": True},
]
BOOKS = ("src:hb", "src:mb")
A_RADD = f"qawl:{P}.radd.hanafi"            # «أ»: R1 من الكتاب المقارن، مرشّحٌ محرَّر
A_OPP = f"qawl:{P}.radd.hanafi.2"           # «أ» آخر في مسألة الرمز: ليس مرشّحاً (قد يكون بعكس معناه)
B_RADD = f"qawl:{P}.hb_radd.hanafi"         # «ب» الأقرب: في كتاب الحنفية عن الردّ نفسه
TOPICS = ["بيع السلم", "نكاح الشغار", "صلاة الكسوف", "زكاة الخيل", "صوم الدهر", "حد الخمر", "عتق المدبر",
          "شفعة الجار", "رهن المشاع", "وقف المنقول", "اجارة الارض", "قسمة الغنائم", "دية الجنين", "لعان الحامل",
          "ظهار الامة", "كفارة اليمين", "نذر المعصية", "صيد المحرم", "طهارة الجلد", "تيمم الجنب", "سجود السهو",
          "قصر الصلاة", "جمع المطر", "خطبة الجمعة"]


def gap_row():
    return {"entity": fk.ENTITY, "code": CODE, "kind": "khilaf", "madhahib": ["hanafi", "maliki"],
            "masail": [f"masala:{P}.radd"], "links": {},
            "unlinked": {"hanafi": "قولُه R1", "maliki": "لا قولَ منسوبٌ إلى هذا المذهب"},
            "candidates": [{"madhhab": "hanafi", "masala_id": f"masala:{P}.radd", "qawl_id": A_RADD,
                            "why": "«يرد الفاضل على ذوي الفروض» — الكتاب المقارن"}]}


class Bridge(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.store = self.base / "store"
        write(self.base / "claims" / "common" / "c.jsonl", COMMON + SOURCES)
        pages: dict[str, list[str]] = {"src:a": [], "src:hb": [], "src:mb": []}

        def add(key, q, qid, madhhab, hukm, excerpt, src):
            pages[src].append(excerpt)
            return masala(key, q, qid, madhhab, hukm, excerpt, src)

        a_rows = add("radd", "هل يرد الفاضل على ذوي الفروض اذا لم توجد عصبة؟", A_RADD, "hanafi", "THABIT",
                     "ابو حنيفة يرد الفاضل على ذوي الفروض", "src:a")
        # قولٌ ثانٍ للحنفية في المسألة نفسها (موضعٌ آخر في الكتاب المقارن)
        a_rows += [r for r in add("radd2", "x", A_OPP, "hanafi", "THABIT", "وفي رواية يرد على من سوى الزوجين", "src:a")
                   if r["entity"] in ("Qawl", "Locus", "Claim")]
        for r in a_rows:
            if r.get("id") == A_OPP:
                r["masala_id"] = f"masala:{P}.radd"
        b_rows = add("hb_radd", "هل يرد الفاضل عن ذوي الفروض على اصحابها؟", B_RADD, "hanafi", "THABIT",
                     "ويرد الفاضل على ذوي الفروض بقدر سهامهم", "src:hb")
        for i, t in enumerate(TOPICS):
            b_rows += add(f"hb{i}", f"ما حكم {t}؟", f"qawl:{P}.hb{i}.hanafi", "hanafi", "THABIT",
                          f"والصحيح في {t} انه جائز عندنا", "src:hb")
        for i, t in enumerate(TOPICS[:5]):
            b_rows += add(f"mb{i}", f"هل يرد الفاضل في {t}؟", f"qawl:{P}.mb{i}.maliki", "maliki", "MUNTAFI",
                          f"ولا يرد الفاضل في {t} عند مالك", "src:mb")
        write(self.base / "claims" / P / "a.p1.jsonl", a_rows)
        write(self.base / "claims" / P / "b.p1.jsonl", b_rows)
        self.map = self.base / "claims" / P / "khilaf_map.jsonl"
        write(self.map, [gap_row()])
        for sid, ex in pages.items():
            write(self.store / f"{sid.split(':')[1]}.jsonl",
                  [{"path": ["كتاب"], "page": 3, "origin": "author", "text": " و ".join(ex)}])
        (self.base / "qa").mkdir()
        c = load(self.base / "claims")
        self.assertEqual(c.errors, [])
        self.assertEqual(trust.guard(c, self.store), [])
        write_lock(c, self.base / "claims" / "ids.lock")
        self.dir = self.base / "sheet"
        self.key = self.base / "sheet.key.json"

    def tearDown(self):
        self.tmp.cleanup()

    def corpus(self):
        return load(self.base / "claims")

    def export(self, **kw):
        return br.export_bridge(P, self.dir, self.key, base=self.base, store=self.store, books=BOOKS, seed=7, **kw)

    def keyfile(self):
        return json.loads(self.key.read_text(encoding="utf-8"))


class ExportBridgeTest(Bridge):
    def test_a_side_is_the_gap_madhhab_below_r2_and_reasons_are_recorded(self):
        c = self.corpus()
        serves, cover = br.a_side(c, trust.verified_loci(c, self.store), [gap_row()])
        self.assertEqual(sorted(serves), sorted([A_OPP, A_RADD]))
        self.assertEqual(serves[A_RADD], [[CODE, "hanafi"]])
        maliki = next(g for g in cover if g["madhhab"] == "maliki")
        self.assertEqual(maliki["a"], [])
        self.assertIn("لا قولَ لهذا المذهب", maliki["why"])
        # صفٌّ مربوطٌ لا يُعدّ فجوة
        linked = dict(gap_row(), links={"hanafi": [{"masala_id": f"masala:{P}.radd", "qawl_id": A_RADD, "why": "x"}]},
                      unlinked={"maliki": "لا قول"})
        self.assertEqual(br.gaps([linked]), [(CODE, "maliki", [f"masala:{P}.radd"])])

    def test_export_is_blind_top6_same_madhhab_with_forgeries_and_the_export_sheet_format(self):
        r = self.export()
        key = self.keyfile()
        items = key["items"]
        real = [v for v in items.values() if v["kind"] == "real"]
        c = self.corpus()
        # الأقربُ في كتاب الحنفية حاضر، وكلُّ زوجٍ حقيقيٍّ بالمذهب نفسه، و«أ» من الفجوة، و«ب» من كتب المذاهب
        self.assertIn((A_RADD, B_RADD), {(v["a"], v["b"]) for v in real})
        for v in real:
            self.assertEqual(c.entities[v["a"]]["madhhab"], c.entities[v["b"]]["madhhab"])
            self.assertIn(v["a"], (A_RADD, A_OPP))
            self.assertIn(v["b"].split(".")[1][:2], ("hb",))
        for a in (A_RADD, A_OPP):
            self.assertEqual(sum(1 for v in real if v["a"] == a), br.TOP)   # أعلى ستّةٍ بلا عتبة
        # المزوّرات ≥ 20٪ من الورقة، وأنواعُها من `_forgeries`، ولا تتقاطع مع الحقيقيّ
        forged = [v for v in items.values() if v["kind"] != "real"]
        self.assertGreaterEqual(len(forged) / len(items), 0.2)
        self.assertTrue({v["kind"] for v in forged} <= set(cs.KINDS))
        self.assertFalse({(v["a"], v["b"]) for v in forged} & {(v["a"], v["b"]) for v in real})
        # صيغةُ البند والمفتاح هي صيغةُ `export_sheet` نفسُها، والمفتاحُ خارج مجلّد الدفعات
        batch = json.loads((self.dir / "batch_01.json").read_text(encoding="utf-8"))
        self.assertEqual(set(batch[0]), {"id", "ask", "a", "b"})
        self.assertEqual(set(batch[0]["a"]), {"title", "question", "who", "hukm", "conditions", "excerpt", "context"})
        self.assertEqual(batch[0]["ask"], cs.ASK)
        self.assertTrue(all(set(v) == {"kind", "qawl", "a", "b"} for v in items.values()))
        self.assertFalse(any(p.name.endswith(".key.json") or "bridge" in p.read_text(encoding="utf-8")
                             for p in self.dir.iterdir()))
        # التغطيةُ في المفتاح: كم «أ» لكلّ فجوة، وكم زوجاً لكلّ «أ»، وسببُ خلوّ كتاب المالكية
        cover = {(g["code"], g["madhhab"]): g for g in key["bridge"]["cover"]}
        self.assertEqual(cover[(CODE, "hanafi")]["pairs"], {A_OPP: 6, A_RADD: 6})
        self.assertEqual(key["bridge"]["books"]["src:hb"]["real"], 12)
        self.assertEqual(key["bridge"]["books"]["src:mb"]["real"], 0)
        self.assertIn("لا قولَ «أ» لمذهب الكتاب (maliki)", key["bridge"]["books"]["src:mb"]["why"])
        self.assertEqual(r["real"], 12)

    def test_key_inside_batch_dir_is_refused(self):
        with self.assertRaises(SystemExit):
            br.export_bridge(P, self.dir, self.dir / "k.json", base=self.base, store=self.store, books=BOOKS)
        self.assertFalse((self.dir / "k.json").exists())

    def test_judged_pairs_are_excluded(self):
        self.export(exclude={(A_RADD, B_RADD)})
        real = {(v["a"], v["b"]) for v in self.keyfile()["items"].values() if v["kind"] == "real"}
        self.assertNotIn((A_RADD, B_RADD), real)
        self.assertEqual(self.keyfile()["bridge"]["excluded"], 1)

    def historical_claims(self, pairs, status):
        c = self.corpus()
        ok = trust.verified_loci(c, self.store)
        rows = []
        for a, b in pairs:
            cid, lids, _ = cs.pair_claim(c, ok, c.entities[a], c.entities[b])
            rows.append({"entity": "Claim", "id": cid, "kind": "attribution", "subject_ref": a,
                         "statement": "دعوى تعاضد تاريخية", "locus_ids": lids,
                         "extractor": {"model": "test", "version": "1", "run": "history"},
                         "trust": "R1", "status": status})
        # تاريخ مستقل غير مدرج في claims القول؛ لا يُكتفى بقائمة مراجع القول لكشف التكرار.
        write(self.base / "claims" / P / "history.jsonl", rows)
        self.assertEqual(self.corpus().errors, [])

    def check_historical_claim_is_not_reexported(self, status):
        self.historical_claims([(A_RADD, B_RADD)], status)
        before = {p: p.read_bytes() for p in (self.base / "claims").rglob("*") if p.is_file()}
        self.export()
        key = self.keyfile()
        real = {(v["a"], v["b"]) for v in key["items"].values() if v["kind"] == "real"}
        self.assertNotIn((A_RADD, B_RADD), real)
        self.assertEqual(len(real), 11)
        self.assertEqual(key["bridge"]["cover"][0]["pairs"][A_RADD], 5)
        self.assertEqual(before, {p: p.read_bytes() for p in (self.base / "claims").rglob("*") if p.is_file()})

    def test_existing_active_claim_is_not_reexported_without_prior_key(self):
        self.check_historical_claim_is_not_reexported("active")

    def test_existing_retired_claim_is_not_reexported_without_prior_key(self):
        self.check_historical_claim_is_not_reexported("retired")

    def test_all_existing_claims_refuse_export_before_writing_sheet_or_key(self):
        c = self.corpus()
        got = br.bridge_candidates(c, trust.verified_loci(c, self.store), [gap_row()], BOOKS, P)
        pairs = {(a, b) for a, b, _ in got["real"]}
        self.assertTrue(pairs)
        self.historical_claims(sorted(pairs), "retired")
        with self.assertRaisesRegex(SystemExit, "لا زوجَ جديداً"):
            self.export()
        self.assertFalse(self.dir.exists())
        self.assertFalse(self.key.exists())

    def test_same_author_never_lifts(self):
        # «ب» من الكتاب المقارن نفسه (مؤلّفُ «أ») لا يرفع رتبتَه فلا يُعرض
        c = self.corpus()
        got = br.bridge_candidates(c, trust.verified_loci(c, self.store), [gap_row()], ("src:a",) + BOOKS)
        self.assertNotIn((A_RADD, A_OPP), {(a, b) for a, b, _ in got["real"]})
        self.assertNotIn((A_OPP, A_RADD), {(a, b) for a, b, _ in got["real"]})

    def test_b_side_is_limited_to_the_gap_pack(self):
        # D-226: فجوةُ حزمةٍ لا تُقرن بقولٍ من حزمةٍ أخرى (كتبُ المذاهب المستخرجةُ فرائضُ كلُّها، والزكاةُ بلا «ب»)
        c = self.corpus()
        ok = trust.verified_loci(c, self.store)
        self.assertTrue(br.bridge_candidates(c, ok, [gap_row()], BOOKS, P)["real"])
        self.assertEqual([], br.bridge_candidates(c, ok, [gap_row()], BOOKS, "ghayruha")["real"])

    def test_cli_passes_repeated_b_src_and_exclude_keys(self):
        prior = self.base / "prior.key.json"
        prior.write_text(json.dumps({"items": {"p001": {"kind": "real", "qawl": A_RADD, "a": A_RADD, "b": B_RADD},
                                               "p002": {"kind": "far", "qawl": A_RADD, "a": A_RADD, "b": "x"}}}),
                         encoding="utf-8")
        with mock.patch.object(br, "export_bridge") as ex:
            cs.main(["export-bridge", P, "--out", "o", "--key", "k", "--seed", "5", "--b-src", "src:hb",
                     "--b-src", "src:mb", "--exclude-keys", str(prior)])
            cs.main(["export-bridge", P, "--out", "o", "--key", "k"])
        self.assertEqual(ex.call_args_list[0].kwargs["books"], ("src:hb", "src:mb"))
        self.assertEqual(ex.call_args_list[0].kwargs["exclude"], {(A_RADD, B_RADD)})
        self.assertEqual(ex.call_args_list[0].args[4], 5)
        self.assertEqual(ex.call_args_list[1].kwargs["books"], br.BOOKS)


class IngestThenRelinkTest(Bridge):
    def test_ingest_unchanged_then_relink_fills_the_bridge_without_touching_ids(self):
        self.export()
        items = self.keyfile()["items"]
        self.dir.joinpath("verdicts_01.json").write_text(json.dumps(
            [{"id": cid, "verdict": "same" if (v["a"], v["b"]) == (A_RADD, B_RADD) else "different", "why": "ردّ"}
             for cid, v in items.items()], ensure_ascii=False), encoding="utf-8")
        before = self.corpus()
        r = cs.ingest_sheet(P, self.dir, self.key, base=self.base, store=self.store)
        self.assertTrue(r["applied"])
        self.assertEqual([(d["a"], d["after"]) for d in r["added"]], [(A_RADD, "R3")])   # كتابُ مذهبه ⇐ R3
        after = self.corpus()
        self.assertTrue(set(before.entities) <= set(after.entities))
        self.assertEqual(check_id_lock(after, self.base / "claims" / "ids.lock"), [])
        # قبل الترقية: الحارسُ لا يلتقط القولَ آليّاً — يُبلغ عنه مرشّحاً فقط
        rows, _ = fk.load_map(self.map)
        pre = fk.check(rows, after, CODES)
        self.assertEqual(pre["stats"]["pairs_linked"], 0)
        self.assertEqual(len(pre["upgradable"]), 1)
        out = fk.relink_main(path=self.map, c=after, codes=CODES)
        self.assertEqual([p["qawl_id"] for p in out["promoted"]], [A_RADD])
        rows, errs = fk.load_map(self.map)
        self.assertEqual(errs, [])
        row = rows[0]
        self.assertEqual([x["qawl_id"] for x in row["links"]["hanafi"]], [A_RADD])
        self.assertNotIn("hanafi", row["unlinked"])
        self.assertEqual(row["unlinked"]["maliki"], gap_row()["unlinked"]["maliki"])
        self.assertEqual(row["candidates"], gap_row()["candidates"])          # لا يُحذف مرشّح
        post = fk.check(rows, after, CODES)
        self.assertEqual(post["errors"], [])
        self.assertEqual(post["stats"]["pairs_linked"], 1)
        self.assertEqual(post["upgradable"], [])
        # حتميّ: تشغيلٌ ثانٍ لا يغيّر شيئاً
        text = self.map.read_text(encoding="utf-8")
        self.assertEqual(fk.relink_main(path=self.map, c=after, codes=CODES)["promoted"], [])
        self.assertEqual(self.map.read_text(encoding="utf-8"), text)


class RelinkTest(Bridge):
    def raise_trust(self, qid, rank):
        f = self.base / "claims" / P / "a.p1.jsonl"
        rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines()]
        for r in rows:
            if r.get("id") == qid:
                r["trust"] = rank
        write(f, rows)

    def test_a_non_candidate_at_r2_is_reported_never_linked(self):
        self.raise_trust(A_OPP, "R2")
        c = self.corpus()
        new, promoted, review = fk.relink([gap_row()], c)
        self.assertEqual(promoted, [])
        self.assertEqual(new, [gap_row()])
        self.assertEqual(len(review), 1)
        self.assertIn(A_OPP, review[0])

    def test_a_candidate_below_r2_stays_unlinked_and_the_file_is_not_rewritten(self):
        text = self.map.read_text(encoding="utf-8")
        out = fk.relink_main(path=self.map, c=self.corpus(), codes=CODES)
        self.assertEqual(out["promoted"], [])
        self.assertEqual(self.map.read_text(encoding="utf-8"), text)

    def test_dry_run_writes_nothing(self):
        self.raise_trust(A_RADD, "R2")
        text = self.map.read_text(encoding="utf-8")
        out = fk.relink_main(dry_run=True, path=self.map, c=self.corpus(), codes=CODES)
        self.assertEqual(len(out["promoted"]), 1)
        self.assertEqual(self.map.read_text(encoding="utf-8"), text)

    def test_cli_dispatches_relink(self):
        with mock.patch.object(fk, "relink_main") as rl:
            self.assertEqual(fk.main(["relink", "--dry-run"]), 0)
        rl.assert_called_once_with(dry_run=True)


if __name__ == "__main__":
    unittest.main()
