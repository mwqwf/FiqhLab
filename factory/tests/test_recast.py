"""إعادةُ صياغة الأقوال المتوقَّف فيها (recast): على مدوّنةٍ ومخزنٍ وطابورٍ مؤقّتة.

- المقتطفُ غيرُ الحرفيّ والحكمُ غيرُ المسموح يُرفضان ولا يُكتب شيء (الكلُّ أو لا شيء).
- المعرّفُ الجديدُ بعد أعلى لاحقةٍ في المدوّنة والقفل (INV-08).
- القديمُ يخرج من الحزمة (‏`drop_rejected`) والجديدُ يدخل الطابور ويلتقطه `adjudicate._case`.
- التكرارُ بلا أثر، والقولُ غيرُ المتوقَّف فيه لا يُمسّ، ولا تقاعُدَ بلا بديلٍ أو سبب.
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import adjudicate as adj
from fiqhlab_factory import pack, recast
from fiqhlab_factory.claims import load
from fiqhlab_factory.review import DISPUTE
from fiqhlab_factory.trust import excerpt_hash, load_store

KITAB = "كتاب الفرائض"
P10 = ["اختلف اهل العلم في ميراث المعتق بعضه",
       "فقال الشافعي في الجديد ما كسبه بجزيه الحر لورثته ولا يرث هو ممن مات شيا وبه قال ابو ثور",
       "وقال مالك لا يرث ولا يورث"]
P11 = ["وقال احمد يرث ويورث بقدر ما فيه من الحريه"]
OLD_EXC = "فقال الشافعي في الجديد ما كسبه بجزيه الحر لورثته ولا يرث هو ممن مات شيا"
M = "masala:faraid.b10.muba"


def _w(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def _r(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def _text(owner, key, body):
    return {"entity": "Text", "id": f"{key}.ar", "key": key, "owner_ref": owner, "kind": "name", "lang": "ar",
            "level": "student", "body": body, "provenance": "human", "source_lang": "ar"}


def _qawl(qid, madhhab, hukm, exc, page, status, trust, holder=""):
    lid = "loc:" + "".join(ch for ch in qid if ch.isalnum())[-12:].lower()
    cid = "claim:" + lid[4:]
    return [
        {"entity": "Locus", "id": lid, "source_id": "src:kitab", "path": [KITAB], "page": page,
         "excerpt": exc, "excerpt_hash": excerpt_hash(exc)},
        {"entity": "Claim", "id": cid, "kind": "attribution", "subject_ref": qid, "statement": f"{madhhab}: {hukm}",
         "locus_ids": [lid], "extractor": {"model": "m", "version": "v", "run": "t"},
         "verifier": {"models": ["v"], "agree": status == "active"}, "trust": trust, "status": status},
        {"entity": "Qawl", "id": qid, "masala_id": M, "madhhab": madhhab, **({"holder": holder} if holder else {}),
         "rank_in_madhhab": "unknown", "ruling": {"hukm": hukm, "conditions": {"const": True}}, "trust": trust,
         "claims": [cid]},
    ]


STUCK = "qawl:faraid.b10.muba.shafii.2"      # R0 متوقَّفٌ فيه: هو المقصود
FRESH = "qawl:faraid.b10.muba.hanbali"       # R0 مختلفٌ فيه لم يُحكَّم بعد: لا يُمسّ
GOOD = "qawl:faraid.b10.muba.maliki"         # R1 ثابت


class Recast(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        base = self.tmp / "claims"
        _w(base / "common" / "sources.jsonl", [
            {"entity": "Bab", "id": "bab:faraid", "name_key": "text:bab.faraid"},
            _text("bab:faraid", "text:bab.faraid", "الفرائض"),
            {"entity": "Source", "id": "src:kitab", "title": "كتاب", "author": "مؤلف", "role": ["comparative"],
             "edition": "ط", "text_origin": "author", "license": "public-domain", "shippable_text": True},
            {"entity": "Term", "id": "term:hukm.jaiz", "ar": "جائز", "gloss": {"en": "permissible"}, "translit": ["jaiz"], "locked": False}])
        var = "var:faraid.b10.freedom"
        rows = [
            {"entity": "Masala", "id": M, "bab_id": "bab:faraid", "title_key": "text:faraid.b10.muba.title",
             "question_key": "text:faraid.b10.muba.q", "status": "active", "variables": [var]},
            _text(M, "text:faraid.b10.muba.title", "ميراث المبعض"),
            _text(M, "text:faraid.b10.muba.q", "هل يرث المبعض ويورث؟"),
            {"entity": "Variable", "id": var, "name_key": "text:faraid.b10.freedom.name", "type": "enum",
             "values": ["none", "partial"]},
            _text(var, "text:faraid.b10.freedom.name", "درجة الحرية"),
            _text(var, "text:faraid.b10.freedom.name.value.none", "رقيق"),
            _text(var, "text:faraid.b10.freedom.name.value.partial", "مبعض"),
        ]
        rows += _qawl(STUCK, "shafii", "JAIZ", OLD_EXC, 10, "disputed", "R0", "الشافعي في الجديد وأبو ثور")
        rows += _qawl(FRESH, "hanbali", "JAIZ", P11[0], 11, "disputed", "R0")
        rows += _qawl(GOOD, "maliki", "LA_YAJUZ", P10[2], 10, "active", "R1")
        rows.append({"entity": "DecisionTable", "masala_id": M, "source_scope": "maliki",
                     "rows": [{"when": {"const": True}, "then": "LA_YAJUZ", "qawl_id": GOOD}], "default": "UNKNOWN"})
        self.part = base / "faraid" / "p10.jsonl"
        _w(self.part, rows)
        # في القفل معرّفان شافعيّان متقاعدان سابقاً (‏.2 في المدوّنة و.5 في القفل وحده): الجديدُ بعد أعلاهما
        c = load(base)
        self.assertEqual([], c.errors)
        ids = sorted({k for k, t in c.types.items() if t not in ("DecisionTable", "Edge")}
                     | {"qawl:faraid.b10.muba.shafii.5"})
        (base / "ids.lock").write_text("\n".join(ids) + "\n", encoding="utf-8")
        store = self.tmp / "store"
        _w(store / "kitab.jsonl", [{"path": [KITAB], "page": 10, "origin": "author", "text": t} for t in P10]
           + [{"path": [KITAB], "page": 11, "origin": "author", "text": t} for t in P11]
           + [{"path": [KITAB], "page": 10, "origin": "modern_addition", "text": "حاشيه المحقق في ميراث المبعض"}])
        self.queue = self.tmp / "qa" / "review_queue.jsonl"
        _w(self.queue, [{"why": DISPUTE, "qawl": STUCK, "excerpt": OLD_EXC, "verifier": {"why": "س"}},
                        {"why": DISPUTE, "qawl": FRESH, "excerpt": P11[0], "verifier": {"why": "س"}}])
        adjd = self.tmp / "qa" / "adjudication" / "2026-09-30_v4"
        adjd.mkdir(parents=True)
        (adjd / "key.json").write_text(json.dumps({"items": {"c001": {"qawl": STUCK, "kind": "real"},
                                                             "c002": {"qawl": GOOD, "kind": "hukm"}}}), encoding="utf-8")
        (adjd / "verdicts.json").write_text(json.dumps([{"id": "c001", "verdict": "abstain", "why": "حكمٌ مركّب"},
                                                        {"id": "c002", "verdict": "reject", "why": "مزوّر"}]),
                                            encoding="utf-8")
        self.base, self.store = base, store
        self.paths = recast.Paths(base=base, queue=self.queue, log=self.tmp / "qa" / "recast_log.jsonl",
                                  adjudication=self.tmp / "qa" / "adjudication", store=store)
        self.answers = self.tmp / "answers"
        self.answers.mkdir()

    # ── أدوات ──
    def answer(self, body: dict, name: str = "out_a.json"):
        (self.answers / name).write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")

    def split_answer(self):
        self.answer({"qawl": STUCK, "aqwal": [
            {"who": "الشافعي في الجديد", "madhhab": "shafii", "hukm": "JAIZ",
             "conditions": {"var": "freedom", "op": "eq", "value": "partial"},
             "excerpt": "فقال الشافعي في الجديد ما كسبه بجزيه الحر لورثته"},
            {"who": "الشافعي في الجديد", "madhhab": "shafii", "hukm": "LA_YAJUZ",
             "conditions": {"var": "freedom", "op": "eq", "value": "none"},
             "excerpt": "ولا يرث هو ممن مات شيا وبه قال ابو ثور"}]})

    def snapshot(self):
        files = [self.part, self.queue, self.base / "ids.lock", self.paths.log]
        return {f: (f.read_bytes() if f.exists() else None) for f in files}

    def ingest(self, dry=False):
        return recast.ingest("faraid", self.answers, self.paths, dry_run=dry, stamp="2026-09-30")

    def ent(self):
        return {r["id"]: r for r in _r(self.part) if r.get("id")}

    # ── الاختبارات ──
    def test_export_only_the_stuck_opinion_with_full_page_and_variables(self):
        out = self.tmp / "facts"
        files = recast.export("faraid", out, self.paths)
        self.assertEqual(1, len(files))
        self.assertTrue((out / "README.txt").exists())
        f = json.loads(files[0].read_text(encoding="utf-8"))
        self.assertEqual(STUCK, f["qawl"])
        self.assertEqual(P10, [s["text"] for s in f["pages"]["10"]])       # متنُ المؤلف وحده، كاملاً
        self.assertIn("11", f["pages"])                                    # المقتطفُ عند حدّ الصفحة
        self.assertEqual({"none": "رقيق", "partial": "مبعض"}, f["masala"]["variables"][0]["values"])
        self.assertEqual("حكمٌ مركّب", f["stuck_why"][0])
        self.assertIn("JAIZ", f["allowed"]["hukm"])

    def test_non_literal_excerpt_is_rejected_and_nothing_is_written(self):
        before = self.snapshot()
        self.answer({"qawl": STUCK, "aqwal": [{"who": "الشافعي", "madhhab": "shafii", "hukm": "JAIZ",
                                               "conditions": {"const": True},
                                               "excerpt": "قال الشافعي يورث المبعض بقدر حريته"}]})
        s = self.ingest()
        self.assertFalse(s["applied"])
        self.assertTrue(any("INV-01" in e for e in s["errors"]))
        self.assertEqual(before, self.snapshot())

    def test_modern_addition_is_not_a_locus(self):
        self.answer({"qawl": STUCK, "aqwal": [{"who": "المحقق", "madhhab": "other", "hukm": "JAIZ",
                                               "conditions": {"const": True},
                                               "excerpt": "حاشيه المحقق في ميراث المبعض"}]})
        self.assertTrue(any("INV-01" in e for e in self.ingest()["errors"]))

    def test_disallowed_hukm_madhhab_condition_or_empty_holder_are_rejected(self):
        before = self.snapshot()
        self.answer({"qawl": STUCK, "aqwal": [
            {"who": "", "madhhab": "jafari", "hukm": "YURATH",
             "conditions": {"var": "freedom", "op": "eq", "value": "full"},
             "excerpt": "فقال الشافعي في الجديد ما كسبه بجزيه الحر لورثته"}]})
        errs = " | ".join(self.ingest()["errors"])
        for needle in ("حكمٌ غيرُ مسموح", "مذهبٌ غيرُ مسموح", "قائلٌ فارغ", "ليست من قيم"):
            self.assertIn(needle, errs)
        self.assertEqual(before, self.snapshot())

    def test_stray_variable_does_not_pass_the_condition_parser(self):
        self.answer({"qawl": STUCK, "aqwal": [{"who": "الشافعي", "madhhab": "shafii", "hukm": "JAIZ",
                                               "conditions": {"var": "gender", "op": "eq", "value": "m"},
                                               "excerpt": "فقال الشافعي في الجديد ما كسبه بجزيه الحر لورثته"}]})
        self.assertTrue(any("ليس من المسألة" in e for e in self.ingest()["errors"]))

    def test_opinion_that_is_not_stuck_is_refused(self):
        before = self.snapshot()
        for qid in (FRESH, GOOD):
            self.answer({"qawl": qid, "drop": True, "why": "تجربة"}, name=f"out_{qid[-6:]}.json")
        s = self.ingest()
        self.assertEqual(2, sum("ليس قولاً R0 متوقَّفاً فيه" in e for e in s["errors"]))
        self.assertEqual(before, self.snapshot())

    def test_no_retirement_without_replacement_or_reason(self):
        for body in ({"qawl": STUCK, "aqwal": []}, {"qawl": STUCK, "drop": True}, {"qawl": STUCK}):
            self.answer(body)
            s = self.ingest()
            self.assertFalse(s["applied"])
            self.assertTrue(s["errors"])
        self.assertEqual("disputed", self.ent()["claim:" + self.ent()[STUCK]["claims"][0][6:]]["status"])

    def test_new_ids_follow_the_highest_suffix_in_corpus_and_lock(self):
        self.split_answer()
        s = self.ingest()
        self.assertTrue(s["applied"], s["errors"])
        new = ["qawl:faraid.b10.muba.shafii.6", "qawl:faraid.b10.muba.shafii.7"]
        self.assertEqual([(STUCK, new)], s["recast"])
        lock = set((self.base / "ids.lock").read_text(encoding="utf-8").split())
        self.assertTrue(set(new) <= lock)                                   # claims --lock
        self.assertIn("qawl:faraid.b10.muba.shafii.5", lock)                # لا يخرج من القفل شيء

    def test_old_leaves_the_pack_new_enters_the_queue_and_a_blind_sheet(self):
        self.split_answer()
        self.ingest()
        e = self.ent()
        old_claim = e[e[STUCK]["claims"][0]]
        self.assertEqual("retired", old_claim["status"])
        self.assertIn("أُعيدت صياغته: qawl:faraid.b10.muba.shafii.6، qawl:faraid.b10.muba.shafii.7",
                      old_claim["history"][-1])
        nq = e["qawl:faraid.b10.muba.shafii.6"]
        k = e[nq["claims"][0]]
        self.assertEqual(("R0", "disputed", [], "anthropic:claude-agent"),
                         (nq["trust"], k["status"], k["verifier"]["models"], k["extractor"]["model"]))
        self.assertEqual("var:faraid.b10.freedom", nq["ruling"]["conditions"]["var"])
        # القديمُ يخرج بآليّة الردّ نفسها، والجديدُ في الحزمة
        c = pack.pack_corpus("faraid", self.base)
        self.assertNotIn(STUCK, c.entities)
        self.assertIn("qawl:faraid.b10.muba.shafii.6", c.entities)
        q = _r(self.queue)
        self.assertNotIn(STUCK, [r["qawl"] for r in q])
        self.assertIn(FRESH, [r["qawl"] for r in q])
        items = [r for r in q if r.get("recast_from") == STUCK]
        self.assertEqual({DISPUTE}, {r["why"] for r in items})
        # ⛔ والأهمّ: ورقةُ التحكيم العمياء تبني له حالةً فعلاً (وإلا بقي في الطابور أبداً)
        with mock.patch.object(adj, "ROOT", self.tmp), \
                mock.patch.object(adj, "load_store", lambda sid: load_store(sid, self.store)):
            ctxt = adj._load("faraid")
            cases = [adj._case(ctxt, r) for r in items]
        self.assertTrue(all(cases))
        self.assertEqual("الشافعي في الجديد", cases[0]["who"])
        self.assertIn("ما كسبه بجزيه الحر", cases[0]["excerpt"])
        (log,) = _r(self.paths.log)[:1]
        self.assertEqual((STUCK, False, True), (log["old"], log["drop"], log["machine"]))
        self.assertEqual(16, len(log["answer_sha"]))

    def test_repeat_has_no_effect(self):
        self.split_answer()
        self.assertTrue(self.ingest()["applied"])
        after = self.snapshot()
        s = self.ingest()
        self.assertEqual(([STUCK], [], False), (s["skipped"], s["errors"], s["applied"]))
        self.assertEqual(after, self.snapshot())

    def test_drop_with_reason_retires_and_leaves_the_pack(self):
        self.answer({"qawl": STUCK, "drop": True, "why": "حكمٌ مركّبٌ لا يُقال برمزٍ واحد"})
        s = self.ingest()
        self.assertEqual([STUCK], s["dropped"])
        c = load(self.base)
        self.assertIn(STUCK, pack.rejected_qawls(c))
        self.assertIn("حكمٌ مركّب", c.entities[c.entities[STUCK]["claims"][0]]["history"][-1])

    def test_split_into_contradiction_is_rejected_before_acceptance(self):
        # قسمةٌ لمذهبٍ واحدٍ بقيدٍ واحدٍ وحكمين: تمرّ R0 ثم يحمرّ حارسُ الاتّساق بعد التحكيم — فتُرفض الآن
        before = self.snapshot()
        self.answer({"qawl": STUCK, "aqwal": [
            {"who": "الشافعي في الجديد", "madhhab": "shafii", "hukm": h,
             "conditions": {"var": "freedom", "op": "eq", "value": "partial"}, "excerpt": exc}
            for h, exc in (("JAIZ", "فقال الشافعي في الجديد ما كسبه بجزيه الحر لورثته"),
                           ("LA_YAJUZ", "ولا يرث هو ممن مات شيا وبه قال ابو ثور"))]})
        s = self.ingest()
        self.assertFalse(s["applied"])
        self.assertTrue(any("حكمان متناقضان" in e for e in s["errors"]), s["errors"])
        self.assertEqual(before, self.snapshot())

    def abstain_on(self, qid, sheet="2026-10-01_v5"):
        d = self.tmp / "qa" / "adjudication" / sheet
        d.mkdir(parents=True)
        (d / "key.json").write_text(json.dumps({"items": {"c001": {"qawl": qid, "kind": "real"}}}), encoding="utf-8")
        (d / "verdicts.json").write_text(json.dumps([{"id": "c001", "verdict": "abstain", "why": "مبهم"}]),
                                         encoding="utf-8")

    def test_drop_tags_the_masala_so_the_pack_does_not_feign_consensus(self):
        self.answer({"qawl": STUCK, "drop": True, "why": "حكمٌ مركّب"})
        self.ingest()
        tag = f"unformulated:{STUCK}"
        self.assertEqual([tag], self.ent()[M]["tags"])
        (log,) = _r(self.paths.log)
        self.assertEqual((M, tag, True), (log["masala"], log["tag"], log["drop"]))
        after = self.snapshot()
        self.ingest()                                                      # التكرارُ لا يكرّر الوسم
        self.assertEqual(after, self.snapshot())

    def test_born_from_recast_is_never_recast_again(self):
        self.split_answer()
        self.ingest()
        kid = "qawl:faraid.b10.muba.shafii.6"
        self.abstain_on(kid)
        self.assertIn(kid, recast.eligible(self.paths, "faraid"))          # متوقَّفٌ فيه فعلاً
        self.assertEqual([], recast.export("faraid", self.tmp / "facts2", self.paths))
        before = self.snapshot()
        self.answer({"qawl": kid, "drop": True, "why": "تجربة"}, name="out_kid.json")
        s = self.ingest()
        self.assertTrue(any("لا يُعاد صياغتُه ثانيةً" in e for e in s["errors"]), s["errors"])
        self.assertEqual(before, self.snapshot())

    def test_finalize_drops_only_reborn_stuck_opinions_with_the_tag(self):
        self.split_answer()
        self.ingest()
        kid, sib = "qawl:faraid.b10.muba.shafii.6", "qawl:faraid.b10.muba.shafii.7"
        self.assertEqual([], recast.finalize("faraid", self.paths, stamp="2026-10-01")["dropped"])  # لم يُحكَّم بعد
        self.abstain_on(kid)
        s = recast.finalize("faraid", self.paths, stamp="2026-10-01")
        self.assertEqual([kid], s["dropped"])
        e = self.ent()
        self.assertEqual("retired", e[e[kid]["claims"][0]]["status"])
        self.assertIn(recast.FINAL_WHY, e[e[kid]["claims"][0]]["history"][-1])
        self.assertEqual([f"unformulated:{kid}"], e[M]["tags"])
        self.assertEqual("disputed", e[e[sib]["claims"][0]]["status"])      # أخوه لم يُتوقَّف فيه
        self.assertEqual("disputed", e[e[FRESH]["claims"][0]]["status"])    # وغيرُ المولود لا يُمسّ
        self.assertIn(kid, pack.rejected_qawls(load(self.base)))
        q = [r["qawl"] for r in _r(self.queue)]
        self.assertNotIn(kid, q)
        last = _r(self.paths.log)[-1]
        self.assertEqual((kid, True, "recast-finalize"), (last["old"], last["final"], last["by"]))
        after = self.snapshot()
        self.assertFalse(recast.finalize("faraid", self.paths, stamp="2026-10-01")["applied"])
        self.assertEqual(after, self.snapshot())

    def test_dry_run_writes_nothing(self):
        before = self.snapshot()
        self.split_answer()
        s = self.ingest(dry=True)
        self.assertEqual(([], False), (s["errors"], s["applied"]))
        self.assertEqual(before, self.snapshot())

    def test_new_corpus_error_restores_everything(self):
        self.split_answer()
        before = self.snapshot()
        real = recast._guard_errors
        calls = []

        def guard(p, with_lock=False):
            calls.append(1)
            return real(p, with_lock) + (["خطأٌ جديد"] if len(calls) > 1 else [])
        with mock.patch.object(recast, "_guard_errors", guard), self.assertRaises(SystemExit):
            self.ingest()
        self.assertEqual(before, self.snapshot())


if __name__ == "__main__":
    unittest.main()
