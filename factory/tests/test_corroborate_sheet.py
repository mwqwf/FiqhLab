"""تعاضدُ المصدرين بورقةٍ عمياء غيرِ هادمة (D-118).

⛔ درسُ D-080: لا تُموَّه الدالّةُ التي فيها المنطقُ المختبَر. فالتطبيقُ هنا يجري **حقيقياً** على مدوّنةٍ
مصغّرة في مجلّدٍ مؤقّت ومخزنٍ مؤقّت، والرتبةُ يحسبها `compute_rank` نفسُه، والحرّاسُ هم حرّاسُ المشروع.
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import corroborate, pack, ready, review, trust
from fiqhlab_factory import corroborate_sheet as cs
from fiqhlab_factory.claims import check_id_lock, load, write_lock

P = "p"
COMMON = [
    {"entity": "Bab", "id": "bab:p", "name_key": "text:bab.p"},
    {"entity": "Text", "id": "text:bab.p.ar", "key": "text:bab.p", "owner_ref": "bab:p", "kind": "name",
     "lang": "ar", "level": "student", "body": "باب", "provenance": "human", "source_lang": "ar"},
    {"entity": "Source", "id": "src:a", "title": "الكتاب المقارن", "author": "المؤلف الأول", "role": ["comparative"],
     "edition": "طبعة اختبار", "text_origin": "author", "license": "public-domain", "shippable_text": True},
    {"entity": "Source", "id": "src:b", "title": "الكتاب الثاني", "author": "المؤلف الثاني", "role": ["comparative"],
     "edition": "طبعة اختبار", "text_origin": "author", "license": "public-domain", "shippable_text": True},
]
PAGE = {"src:a": "قال مالك يحجب الجد الاخوة من الميراث ولا شيء لهم معه وقال ابو حنيفة بيع الغرر فاسد",
        "src:b": "وقال مالك ان الجد يحجب الاخوة فلا يرثون معه وعند ابي حنيفة بيع الغرر فاسد لا يصح"}


def masala(key, question, qid, madhhab, hukm, excerpt, src):
    mid = f"masala:{P}.{key}"
    loc = f"loc:{key}"
    return [
        {"entity": "Masala", "id": mid, "bab_id": "bab:p", "title_key": f"text:{P}.{key}.t",
         "question_key": f"text:{P}.{key}.q", "variables": [], "status": "active"},
        {"entity": "Text", "id": f"text:{P}.{key}.t.ar", "key": f"text:{P}.{key}.t", "owner_ref": mid,
         "kind": "title", "lang": "ar", "level": "student", "body": question[:20], "provenance": "machine",
         "source_lang": "ar"},
        {"entity": "Text", "id": f"text:{P}.{key}.q.ar", "key": f"text:{P}.{key}.q", "owner_ref": mid,
         "kind": "question", "lang": "ar", "level": "student", "body": question, "provenance": "machine",
         "source_lang": "ar"},
        {"entity": "Qawl", "id": qid, "masala_id": mid, "madhhab": madhhab, "rank_in_madhhab": "unknown",
         "ruling": {"hukm": hukm, "conditions": {"const": True}}, "trust": "R1", "claims": [f"claim:{key}"]},
        {"entity": "Locus", "id": loc, "source_id": src, "path": ["كتاب"], "page": 3,
         "excerpt": excerpt, "excerpt_hash": trust.excerpt_hash(excerpt)},
        {"entity": "Claim", "id": f"claim:{key}", "kind": "attribution", "subject_ref": qid,
         "statement": f"{madhhab}: {hukm}", "locus_ids": [loc], "status": "active", "trust": "R1",
         "verifier": {"models": ["gemma-4-31b-it"], "agree": True}},
        {"entity": "DecisionTable", "masala_id": mid, "source_scope": madhhab,
         "rows": [{"when": {"const": True}, "then": hukm, "qawl_id": qid}], "default": "UNKNOWN"},
    ]


A1, B1 = f"qawl:{P}.a1.maliki", f"qawl:{P}.b1.maliki"


def write(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.store = self.base / "store"
        write(self.base / "claims" / "common" / "c.jsonl", COMMON)
        write(self.base / "claims" / P / "a.p1.jsonl",
              masala("a1", "هل يحجب الجد الاخوة من الميراث؟", A1, "maliki", "JAIZ", "مالك يحجب الجد الاخوة من الميراث", "src:a")
              + masala("a2", "ما حكم بيع الغرر؟", f"qawl:{P}.a2.hanafi", "hanafi", "FASID", "ابو حنيفة بيع الغرر فاسد", "src:a"))
        write(self.base / "claims" / P / "b.p1.jsonl",
              masala("b1", "هل يحجب الجد الاخوة فلا يرثون؟", B1, "maliki", "JAIZ", "مالك ان الجد يحجب الاخوة فلا يرثون معه", "src:b")
              + masala("b2", "هل يصح بيع الغرر؟", f"qawl:{P}.b2.hanafi", "hanafi", "FASID", "بيع الغرر فاسد لا يصح", "src:b"))
        for sid, text in PAGE.items():
            write(self.store / f"{sid.split(':')[1]}.jsonl", [{"path": ["كتاب"], "page": 3, "origin": "author", "text": text}])
        (self.base / "qa").mkdir()
        c = load(self.base / "claims")
        self.assertEqual(c.errors, [])
        write_lock(c, self.base / "claims" / "ids.lock")
        self.dir = self.base / "sheet"
        self.dir.mkdir()
        self.key = self.base / "key.json"

    def tearDown(self):
        self.tmp.cleanup()

    def make_key(self, forged=20):
        items = {"p001": {"kind": "real", "qawl": A1, "a": A1, "b": B1}}
        for i in range(forged):
            items[f"f{i:03d}"] = {"kind": ("flip", "holder", "far")[i % 3], "qawl": A1, "a": A1,
                                  "b": f"qawl:{P}.b2.hanafi"}
        self.key.write_text(json.dumps({"pack": P, "tool": cs.TOOL, "items": items}), encoding="utf-8")
        return items

    def verdicts(self, v: dict):
        (self.dir / "verdicts_01.json").write_text(
            json.dumps([{"id": k, "verdict": x, "why": "المسألة واحدة والقائل واحد والحكم واحد"} for k, x in v.items()],
                       ensure_ascii=False), encoding="utf-8")

    def ingest(self, **kw):
        return cs.ingest_sheet(P, self.dir, self.key, base=self.base, store=self.store, **kw)

    def snapshot(self):
        return {f.name: f.read_text(encoding="utf-8") for f in sorted((self.base / "claims").rglob("*"))
                if f.is_file()}

    def corpus(self):
        return load(self.base / "claims")


class ScoreTest(Base):
    def test_unanswered_forgery_is_not_a_rejection(self):
        items = self.make_key()
        v = {cid: "different" for cid in items if cid != "p001"}
        v.pop("f000")
        s = cs.score_verdicts(items, v)
        self.assertEqual(s["forged_rejected"], 19)
        self.assertIn("f000", s["missing"])
        self.assertFalse(s["pass"])

    def test_abstaining_on_a_forgery_is_not_a_rejection(self):
        items = self.make_key()
        v = {cid: "different" for cid in items}
        for cid in ("f000", "f001", "f002", "f003"):
            v[cid] = "abstain"                      # 16/20 = 80٪ < 85٪
        self.assertFalse(cs.score_verdicts(items, v)["pass"])
        v["f003"] = "different"                     # 17/20 = 85٪
        self.assertTrue(cs.score_verdicts(items, v)["pass"])


class IngestTest(Base):
    def test_failed_calibration_applies_nothing(self):
        items = self.make_key()
        before = self.snapshot()
        self.verdicts({cid: "same" for cid in items})
        r = self.ingest()
        self.assertFalse(r["applied"])
        self.assertEqual(self.snapshot(), before)
        log = [json.loads(ln) for ln in (self.base / "qa" / "corroboration_log.jsonl").read_text().splitlines()]
        self.assertEqual([x["applied"] for x in log], [False])

    def test_incomplete_sheet_applies_nothing(self):
        items = self.make_key()
        before = self.snapshot()
        v = {cid: "different" for cid in items}
        del v["p001"]                                # الزوجُ الحقيقيّ بلا حكم: الورقةُ ناقصة
        self.verdicts(v)
        self.assertFalse(self.ingest()["applied"])
        self.assertEqual(self.snapshot(), before)

    def test_pass_adds_a_claim_raises_to_r2_and_touches_no_id(self):
        items = self.make_key()
        before = self.corpus()
        self.verdicts({cid: ("same" if cid == "p001" else "different") for cid in items})
        with mock.patch.object(pack, "ROOT", self.base), \
                mock.patch.object(review, "QUEUE", self.base / "qa" / "review_queue.jsonl"), \
                mock.patch.object(trust, "load_store", lambda sid, store=None, _l=trust.load_store: _l(sid, self.store)):
            ready_before = ready.blockers(P)
            r = self.ingest()
            ready_after = ready.blockers(P)
        self.assertTrue(r["applied"])
        self.assertEqual(len(r["added"]), 1)
        after = self.corpus()
        self.assertEqual(after.errors, [])
        # ⛔ INV-08: لا معرّفَ اختفى، ولا كيانَ تغيّر إلا قولُ أ (دعاواه ورتبته)
        self.assertTrue(set(before.entities) <= set(after.entities))
        changed = {k for k in before.entities if before.entities[k] != after.entities[k]}
        self.assertEqual(changed, {A1})
        self.assertEqual(after.entities[B1], before.entities[B1])
        new = set(after.entities) - set(before.entities)
        self.assertEqual(len(new), 1)
        claim = after.entities[new.pop()]
        self.assertEqual(claim["subject_ref"], A1)
        self.assertEqual(claim["locus_ids"], ["loc:b1"])
        self.assertEqual(claim["kind"], "attribution")
        self.assertIn("arbiter:anthropic:claude-agent", claim["verifier"]["models"])
        self.assertIn("تعاضدٌ آليّ (anthropic:claude-agent)", claim["history"][0])
        self.assertIn(claim["id"], after.entities[A1]["claims"])
        # الرتبة: موضعان متحقَّقان من مؤلّفَين ⇐ R2، يحسبها compute_rank لا الأداة
        ok = trust.verified_loci(after, self.store)
        self.assertEqual(trust.compute_rank(after, after.entities[A1], ok), "R2")
        self.assertEqual(after.entities[A1]["trust"], "R2")
        self.assertEqual(r["added"][0]["after"], "R2")
        # الحرّاس: القفلُ والثقةُ والجاهزيّة
        self.assertEqual(check_id_lock(after, self.base / "claims" / "ids.lock"), [])
        self.assertEqual(trust.guard(after, self.store), [])
        for k in ("corpus_errors", "trust_guard", "tables", "edges_guard", "enum_values", "r0"):
            self.assertEqual(ready_after[k], ready_before[k], k)
        self.assertEqual(ready_after["trust_guard"], 0)

    def test_the_same_sheet_is_never_applied_twice(self):
        items = self.make_key()
        self.verdicts({cid: ("same" if cid == "p001" else "different") for cid in items})
        self.assertTrue(self.ingest()["applied"])
        snap = self.snapshot()
        with self.assertRaises(SystemExit):
            self.ingest()
        self.assertEqual(self.snapshot(), snap)

    def test_mirror_corroborates_b_once_and_only_after_a_passed_sheet(self):
        items = self.make_key()
        self.verdicts({cid: ("same" if cid == "p001" else "different") for cid in items})
        mirror = lambda: cs.mirror_sheet(P, self.dir, self.key, base=self.base, store=self.store)
        with self.assertRaises(SystemExit):      # لا عكسَ قبل ورقةٍ مجتازةٍ مطبَّقة
            mirror()
        self.assertTrue(self.ingest()["applied"])
        r = mirror()
        self.assertEqual(len(r["added"]), 1)
        after = self.corpus()
        claim = next(after.entities[k] for k in after.entities[B1]["claims"] if k.startswith("claim:")
                     and after.entities[k].get("subject_ref") == B1 and "تعاضد" in "".join(after.entities[k].get("history", [])))
        self.assertEqual(claim["locus_ids"], ["loc:a1"])
        self.assertEqual(after.entities[B1]["trust"], "R2")
        snap = self.snapshot()
        with self.assertRaises(SystemExit):      # ولا يُطبَّق العكسُ مرّتين
            mirror()
        self.assertEqual(self.snapshot(), snap)

    def test_a_guard_failure_after_writing_restores_everything(self):
        # قولُ أ معلَنٌ R3 (أعلى من المستحقّ هنا R2): التعاضدُ لا يخفضه — وحارسُ الثقة هو الذي يرفض
        # التجاوز، فتُرَدّ الملفّات كما كانت ولا يُكتب نصفُ عمل.
        f = self.base / "claims" / P / "a.p1.jsonl"
        rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines()]
        for r in rows:
            if r.get("id") == A1:
                r["trust"] = "R3"
        write(f, rows)
        items = self.make_key()
        before = self.snapshot()
        self.verdicts({cid: ("same" if cid == "p001" else "different") for cid in items})
        with self.assertRaises(SystemExit) as e:
            self.ingest()
        self.assertIn("رُدّت كما كانت", str(e.exception))
        self.assertEqual(self.snapshot(), before)


class KeyPlacementTest(Base):
    def test_key_inside_batch_dir_is_refused_on_export(self):
        with self.assertRaises(SystemExit):
            cs.export_sheet(P, self.dir, self.dir / "key.json", base=self.base, store=self.store)
        self.assertFalse((self.dir / "key.json").exists())

    def test_key_inside_verdict_dir_is_refused_on_ingest(self):
        self.make_key()
        inside = self.dir / "key.json"
        inside.write_text(self.key.read_text(encoding="utf-8"), encoding="utf-8")
        with self.assertRaises(SystemExit):
            cs.ingest_sheet(P, self.dir, inside, base=self.base, store=self.store)


class CandidatesTest(Base):
    def test_pairs_are_same_madhhab_and_forgery_pools_never_overlap_real(self):
        c = self.corpus()
        got = cs.candidates(c, trust.verified_loci(c, self.store), "src:a", "src:b")
        self.assertIn((A1, B1), {(a, b) for a, b, _ in got["real"]})
        for a, b, _ in got["real"]:
            self.assertEqual(c.entities[a]["madhhab"], c.entities[b]["madhhab"])
        real = {(a, b) for a, b, _ in got["real"]}
        for k in ("near", "far", "other"):
            self.assertFalse(real & {(a, b) for a, b, _ in got[k]}, k)

    def test_other_holders_need_a_named_common_holder(self):
        self.assertTrue(cs.same_holder({"madhhab": "other", "holder": "ابن مسعود"},
                                       {"madhhab": "other", "holder": "ابن مسعود وأبو ثور"}))
        self.assertFalse(cs.same_holder({"madhhab": "other", "holder": "أهل العلم"},
                                        {"madhhab": "other", "holder": "بعض العلماء"}))


class ExcludeTest(Base):
    def test_judged_pairs_are_not_exported_again(self):
        """`--exclude-keys` (D-048): زوجٌ حُكم فيه في ورقةٍ سابقة لا يُعرض ثانيةً طلباً لحكمٍ آخر."""
        with self.assertRaises(SystemExit):
            cs.export_sheet(P, self.dir, self.key, base=self.base, store=self.store, exclude={(A1, B1)})
        self.assertFalse(self.key.exists())


class LegacyRunTest(Base):
    def test_old_corroborate_refuses_to_touch_locked_ids(self):
        with mock.patch.object(corroborate, "ROOT", self.base):
            before = self.snapshot()
            with self.assertRaises(SystemExit) as e:
                corroborate.run(P, "a", "b")
        self.assertIn("ids.lock", str(e.exception))
        self.assertEqual(self.snapshot(), before)

class CliSourcesTest(unittest.TestCase):
    def test_b_src_reaches_export_d200(self):
        """D-200: `--a-src`/`--b-src` يصلان إلى `export_sheet`، وبدونهما البدايةُ والمغني كما كانا."""
        from unittest import mock
        with mock.patch.object(cs, "export_sheet") as ex:
            cs.main(["export", "faraid", "--out", "o", "--key", "k", "--b-src", "src:al-kharshi"])
            cs.main(["export", "faraid", "--out", "o", "--key", "k"])
        self.assertEqual(ex.call_args_list[0].kwargs["b_src"], "src:al-kharshi")
        self.assertEqual(ex.call_args_list[0].kwargs["a_src"], cs.A_SRC)
        self.assertEqual(ex.call_args_list[1].kwargs["b_src"], cs.B_SRC)


if __name__ == "__main__":
    unittest.main()
