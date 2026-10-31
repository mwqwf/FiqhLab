"""إعادةُ صياغة الأقوال المتوقَّف فيها (recast): على مدوّنةٍ ومخزنٍ وطابورٍ مؤقّتة.

- المقتطفُ غيرُ الحرفيّ والحكمُ غيرُ المسموح يُرفضان ولا يُكتب شيء (الكلُّ أو لا شيء).
- المعرّفُ الجديدُ بعد أعلى لاحقةٍ في المدوّنة والقفل (INV-08).
- القديمُ يخرج من الحزمة (‏`drop_rejected`) والجديدُ يدخل الطابور ويلتقطه `adjudicate._case`.
- التكرارُ بلا أثر، والقولُ غيرُ المتوقَّف فيه لا يُمسّ، ولا تقاعُدَ بلا بديلٍ أو سبب.
- المولودُ من `curate reframe` مولودٌ بعلامته المسجّلة (لا باسمه)، فيُسقطه `finalize` كالمولود من recast.
- المُعادُ الذي زال عيبُه بإصلاحٍ آخر يُحسم بسطر سجلٍّ وحده بلا مسٍّ للمدوّنة ولا وسم.
- كلُّ دعوى تتقاعد بـrecast تفكّ ربطَ الشرح الذي تُسند جملُه إليها، ويُسجَّل السببُ في سجلّ الشروح.
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import adjudicate as adj
from fiqhlab_factory import curate, pack, recast
from fiqhlab_factory.claims import load
from fiqhlab_factory.explain import corpus_guard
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


class _Base(unittest.TestCase):
    """مدوّنةٌ ومخزنٌ وطابورٌ مؤقّتة، وأدواتُ الأجوبة واللقطات."""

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
        self.explain_file = base / "faraid" / "explain.jsonl"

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
        files = [self.part, self.queue, self.base / "ids.lock", self.paths.log, self.explain_file,
                 self.paths.explain_log]
        return {f: (f.read_bytes() if f.exists() else None) for f in files}

    def ingest(self, dry=False):
        return recast.ingest("faraid", self.answers, self.paths, dry_run=dry, stamp="2026-09-30")

    def ent(self):
        return {r["id"]: r for r in _r(self.part) if r.get("id")}

    def abstain_on(self, qid, sheet="2026-10-01_v5"):
        d = self.tmp / "qa" / "adjudication" / sheet
        d.mkdir(parents=True)
        (d / "key.json").write_text(json.dumps({"items": {"c001": {"qawl": qid, "kind": "real"}}}), encoding="utf-8")
        (d / "verdicts.json").write_text(json.dumps([{"id": "c001", "verdict": "abstain", "why": "مبهم"}]),
                                         encoding="utf-8")

    def claim_of(self, qid):
        return self.ent()[qid]["claims"][0]

    def add_explanation(self, cites: list[str]):
        """شرحا المسألة (ميسَّرٌ ومتخصّص، بلغتين) متحقَّقان مربوطان، وجملتُهما الوحيدة تُسند إلى `cites`."""
        rows = []
        for level in ("simple", "expert"):
            key = f"text:faraid.b10.muba.explain_{level}.v1"
            for lang, body in (("ar", "في المسألة خلاف."), ("en", "The question is disputed.")):
                rows.append({"entity": "Text", "id": f"{key}.{lang}", "key": key, "owner_ref": M,
                             "kind": f"explain_{level}", "lang": lang, "level": level, "body": body,
                             "provenance": "machine+verified", "source_lang": "ar", "sentence_claims": [cites]})
        _w(self.explain_file, rows)
        part = _r(self.part)
        for r in part:
            if r.get("id") == M:
                r["explain_simple_key"] = "text:faraid.b10.muba.explain_simple.v1"
                r["explain_expert_key"] = "text:faraid.b10.muba.explain_expert.v1"
        _w(self.part, part)
        self.assertEqual([], load(self.base).errors)

    def retire_elsewhere(self, cid: str, reason: str):
        """ما يفعله إصلاحٌ آخر (‏`retag` أو `curate reframe`) بدعوى: يقاعدها بسببه، ويُنزل قولَها R0 إن لم تبقَ له دعوى."""
        rows = _r(self.part)
        e = {r["id"]: r for r in rows if r.get("id")}
        k = e[cid]
        k["status"], k["history"] = "retired", k.get("history", []) + [f"2026-09-30 تقاعد: {reason}"]
        q = e[k["subject_ref"]]
        if all(e[c]["status"] == "retired" for c in q["claims"]):
            q["trust"] = "R0"
        _w(self.part, rows)


class Recast(_Base):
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


# ══ المولودُ من `curate reframe`: مولودٌ بعلامته، ويُسقطه finalize ════════════════════════════════
RF = "qawl:faraid.b10.muba.hanafi"          # وُلد من reframe (علامتُه في دعواه لا في اسمه)
RF_OLD = "qawl:faraid.b10.muba.hanafi.9"    # القديمُ الذي أُعيد ترميزه: دعواه متقاعدةٌ بعلامة التقاعد


class Reframed(_Base):
    def add_reframed(self):
        rows = _r(self.part)
        old = _qawl(RF_OLD, "hanafi", "THABIT", P10[0], 10, "retired", "R0", "أبو حنيفة")
        old[1]["history"] = [f"2026-09-30 تقاعد: {curate.REFRAME_MARK}: {RF} (THABIT←JAIZ) — س"]
        new = _qawl(RF, "hanafi", "JAIZ", P10[0], 10, "disputed", "R0", "أبو حنيفة")
        new[1]["verifier"] = {"models": [], "agree": False}
        new[1]["extractor"] = {"model": curate.REFRAME_WRITER, "version": curate.REFRAME_VERSION,
                               "run": "curate:2026-09-30"}
        new[1]["history"] = [f"2026-09-30 {curate.REFRAME_MARK} من {RF_OLD} (THABIT←JAIZ) بعد صياغة السؤال "
                             "ثنائياً: س — ينتظر تحكيماً أعمى"]
        _w(self.part, rows + old + new)
        _w(self.queue, _r(self.queue) + [{"why": DISPUTE, "qawl": RF, "excerpt": P10[0], "recoded_from": RF_OLD,
                                          "model": curate.REFRAME_WRITER, "verifier": {"agree": False, "why": "س"}}])
        self.assertEqual([], load(self.base).errors)

    def test_the_mark_not_the_name_makes_it_born(self):
        mark = f"2026-09-30 {curate.REFRAME_MARK} من qawl:x — ينتظر تحكيماً أعمى"
        for k, want in (({"extractor": {"version": curate.REFRAME_VERSION}}, True),
                        ({"history": [mark]}, True),
                        ({"history": [f"2026-09-30 تقاعد: {curate.REFRAME_MARK}: qawl:y (JAIZ←THABIT)"]}, False),
                        ({"extractor": {"version": "v"}, "history": ["2026-09-30 تحكيمٌ آليّ"]}, False)):
            self.assertEqual(want, recast._reframe_born(k), k)
        self.add_reframed()
        kids = recast.born(self.paths)
        self.assertIn(RF, kids)
        self.assertEqual(set(), {RF_OLD, STUCK, FRESH, GOOD} & kids)          # القديمُ والمعتادُ ليسا مولودين
        self.assertEqual(kids, recast.born(self.paths, recast._pack_rows(self.paths, "faraid")))

    def test_reframe_born_stuck_opinion_is_dropped_for_good_with_the_tag(self):
        self.add_reframed()
        self.assertEqual([], recast.finalize("faraid", self.paths, stamp="2026-10-01")["dropped"])  # لم يُحكَّم بعد
        self.abstain_on(RF)
        self.assertIn(RF, recast.eligible(self.paths, "faraid"))
        # ⛔ لا يُصدَّر لإعادة الصياغة ولا يُقبل له جواب: مسارُه finalize
        self.assertEqual([], [f for f in recast.export("faraid", self.tmp / "facts", self.paths) if "hanafi" in f.name])
        before = self.snapshot()
        self.answer({"qawl": RF, "drop": True, "why": "تجربة"}, name="out_rf.json")
        self.assertTrue(any("لا يُعاد صياغتُه ثانيةً" in e for e in self.ingest()["errors"]))
        self.assertEqual(before, self.snapshot())
        dry = recast.finalize("faraid", self.paths, dry_run=True, stamp="2026-10-01")
        self.assertEqual(([RF], False), (dry["dropped"], dry["applied"]))
        self.assertEqual(before, self.snapshot())
        s = recast.finalize("faraid", self.paths, stamp="2026-10-01")
        self.assertEqual([RF], s["dropped"])                                  # والمتوقَّفُ فيه غيرُ المولود لا يُمسّ
        e = self.ent()
        k = e[e[RF]["claims"][0]]
        self.assertEqual("retired", k["status"])
        self.assertIn(f"{curate.REFRAME_MARK} ثم أُسقط نهائياً: {recast.FINAL_WHY_REFRAME}", k["history"][-1])
        self.assertEqual([f"unformulated:{RF}"], e[M]["tags"])
        self.assertEqual("disputed", e[e[STUCK]["claims"][0]]["status"])
        self.assertIn(RF, pack.rejected_qawls(load(self.base)))
        self.assertNotIn(RF, [r["qawl"] for r in _r(self.queue)])
        last = _r(self.paths.log)[-1]
        self.assertEqual((RF, True, True, "recast-finalize"), (last["old"], last["drop"], last["final"], last["by"]))
        after = self.snapshot()
        self.assertFalse(recast.finalize("faraid", self.paths, stamp="2026-10-01")["applied"])
        self.assertEqual(after, self.snapshot())


# ══ الشرحُ المربوطُ الذي يُسند إلى دعوى تقاعدت ═══════════════════════════════════════════════════
KEYS = (f"{M}:explain_expert_key", f"{M}:explain_simple_key")


class Explanations(_Base):
    def test_retiring_a_cited_claim_unlinks_the_explanation_and_logs_why(self):
        stuck = self.claim_of(STUCK)
        self.add_explanation([stuck, self.claim_of(GOOD)])
        self.answer({"qawl": STUCK, "drop": True, "why": "حكمٌ مركّب"})
        self.assertEqual([STUCK], self.ingest()["dropped"])
        e = self.ent()
        self.assertEqual(set(), set(recast.EXPLAIN_FIELDS) & set(e[M]))       # المفتاحان رُفعا عن المسألة…
        self.assertEqual(4, len(_r(self.explain_file)))                       # …والنصُّ باقٍ تاريخاً
        logs = _r(self.paths.explain_log)
        self.assertEqual(({"unlink_explain"}, {"recast"}, [[stuck]] * 2),
                         ({x["op"] for x in logs}, {x["by"] for x in logs}, [x["claims"] for x in logs]))
        self.assertEqual(sorted(KEYS), sorted(_r(self.paths.log)[-1]["unlinked"]))
        self.assertEqual([], [x for x in corpus_guard(load(self.base)) if "ليست نشطةً" in x])

    def test_explanation_citing_no_retired_claim_stays_linked(self):
        self.add_explanation([self.claim_of(GOOD)])
        self.answer({"qawl": STUCK, "drop": True, "why": "حكمٌ مركّب"})
        self.ingest()
        self.assertEqual("text:faraid.b10.muba.explain_expert.v1", self.ent()[M]["explain_expert_key"])
        self.assertFalse(self.paths.explain_log.exists())
        self.assertNotIn("unlinked", _r(self.paths.log)[-1])

    def test_unlink_stale_repairs_what_an_earlier_settle_left_linked(self):
        good = self.claim_of(GOOD)
        self.add_explanation([good])
        self.retire_elsewhere(good, "أُعيدت صياغته: qawl:x — كشفه مسحُ D-128: س")   # حسمٌ قديمٌ لم يفكّ الشرح
        self.assertTrue(any("ليست نشطةً" in x for x in corpus_guard(load(self.base))))
        before = self.snapshot()
        self.assertEqual(2, len(recast.unlink_stale("faraid", self.paths, dry_run=True, stamp="2026-10-01")))
        self.assertEqual(before, self.snapshot())
        got = recast.unlink_stale("faraid", self.paths, stamp="2026-10-01")
        self.assertEqual(sorted(KEYS), sorted(f"{u['masala']}:{u['field']}" for u in got))
        after = self.snapshot()
        for f in (self.queue, self.base / "ids.lock", self.paths.log, self.explain_file):   # لا أثرَ آخر
            self.assertEqual(before[f], after[f])
        self.assertEqual([], [x for x in corpus_guard(load(self.base)) if "ليست نشطةً" in x])
        self.assertEqual({"recast-unlink-explain"}, {x["by"] for x in _r(self.paths.explain_log)})
        self.assertEqual([], recast.unlink_stale("faraid", self.paths, stamp="2026-10-01"))  # التكرارُ بلا أثر
        self.assertEqual(after, self.snapshot())


# ══ الإعادةُ المسبَّبة (‏requeue): قولٌ مقبولٌ كشف مسحٌ خطأه ═══════════════════════════════════════
GOOD_WHY = "قطبية: «لا يرث ولا يورث» والسؤال عن ميراث المبعض"
CORR = "qawl:faraid.b10.muba.other"                  # قولٌ بدعويين: أصلٌ وموضعُ تعاضدٍ أوسعُ قائلاً
RETAG_WHY = "المقتطف من الشرح الكبير لا من متن المغني — D-014 (ص10، `retag`)"


class Requeue(_Base):
    def setUp(self):
        super().setUp()
        e = {r["id"]: r for r in _r(self.part) if r.get("id")}
        self.good_claim = e[GOOD]["claims"][0]
        self.scan = self.tmp / "qa" / "scan" / "requeue_ranked.json"
        self.scan.parent.mkdir(parents=True)
        self.write_scan({"tier1_requeue_high": [{"claim": self.good_claim[:14], "why": GOOD_WHY}],
                         "tier1b_other": "لا يُقرأ", "tier2_recast_masala": ["نصٌّ بلا دعوى"]})

    def write_scan(self, body):
        self.scan.write_text(json.dumps(body, ensure_ascii=False), encoding="utf-8")

    def requeue(self, tiers=("1",), dry=False):
        return recast.requeue("faraid", self.scan, list(tiers), self.paths, dry_run=dry, stamp="2026-09-30")

    def snapshot(self):
        d = super().snapshot()
        d[self.paths.requeue] = self.paths.requeue.read_bytes() if self.paths.requeue.exists() else None
        return d

    def accept(self, qid, verdict="accept"):
        """ما يفعله `adjudicate._apply` بحكم الورقة العمياء على بديلٍ R0."""
        rows = _r(self.part)
        for r in rows:
            if r.get("entity") == "Claim" and r.get("subject_ref") == qid and r["status"] == "disputed":
                r["status"] = "active" if verdict == "accept" else "retired"
                if verdict == "accept":
                    r["verifier"], r["trust"] = {"models": ["arbiter:x"], "agree": True}, "R1"
            if r.get("id") == qid and verdict == "accept":
                r["trust"] = "R1"
        _w(self.part, rows)

    def opposite_answer(self):
        # البديلُ يعاكس القديمَ للمذهب نفسه بالقيد نفسه: هو الإصلاحُ لا تناقضٌ
        self.answer({"qawl": GOOD, "aqwal": [{"who": "مالك", "madhhab": "maliki", "hukm": "JAIZ",
                                              "conditions": {"const": True},
                                              "excerpt": "وقال مالك لا يرث ولا يورث"}]}, name="out_good.json")

    def test_requeue_records_the_reason_and_touches_neither_rank_nor_claim(self):
        before = self.snapshot()
        self.assertFalse(self.requeue(dry=True)["applied"])                  # التجربةُ لا تكتب
        self.assertEqual(before, self.snapshot())
        s = self.requeue()
        self.assertEqual(([GOOD], [], True), (s["requeued"], s["errors"], s["applied"]))
        (rec,) = _r(self.paths.requeue)
        self.assertEqual((GOOD, self.good_claim, "R1"), (rec["qawl"], rec["claim"], rec["trust"]))
        self.assertEqual(f"كشفه مسحُ D-128: {GOOD_WHY}", rec["why"])
        self.assertEqual(16, len(rec["scan_sha"]))
        after = self.snapshot()
        for f in (self.part, self.queue, self.base / "ids.lock"):          # المدوّنةُ والطابورُ والقفلُ كما هي
            self.assertEqual(before[f], after[f])
        self.assertEqual([GOOD], [r["qawl"] for r in recast.held("faraid", self.paths)])
        t = recast.eligible(self.paths, "faraid")[GOOD]
        self.assertEqual(("requeue", self.good_claim), (t["verdict"][1], t["claim"]["id"]))
        self.assertEqual([GOOD], self.requeue()["skipped"])                  # التكرارُ بلا أثر
        self.assertEqual(after, self.snapshot())

    def test_requeue_refuses_unknown_ambiguous_r0_textless_and_born_all_or_nothing(self):
        fresh_claim = self.ent()[FRESH]["claims"][0]
        self.write_scan({"tier1_a": [{"claim": self.good_claim, "why": "س"},
                                     {"claim": "claim:ffffffff", "why": "س"},
                                     {"claim": "claim:", "why": "س"},
                                     {"claim": fresh_claim, "why": "س"},
                                     {"claim": self.good_claim, "why": ""}],
                         "tier2_b": ["مسألةٌ بلا دعوى"]})
        before = self.snapshot()
        errs = " | ".join(self.requeue(("1", "2", "9"))["errors"])
        for needle in ("لا دعوى بها", "بادئةٌ غامضة", "R0 مسارُه", "بلا سبب", "بندٌ بلا دعوى", "لا مفتاحَ"):
            self.assertIn(needle, errs)
        self.assertEqual(before, self.snapshot())
        # والمولودُ من recast لا يُعاد
        self.split_answer()
        self.ingest()
        kid = "qawl:faraid.b10.muba.shafii.6"
        self.accept(kid)
        self.write_scan({"tier3_x": [{"claim": self.ent()[kid]["claims"][0], "why": "س"}]})
        self.assertTrue(any("لا يُعاد صياغتُه ثانيةً" in e for e in self.requeue(("3",))["errors"]))

    def test_export_carries_the_scan_reason_and_the_adjacent_page(self):
        self.requeue()
        files = recast.export("faraid", self.tmp / "facts", self.paths)
        self.assertEqual(2, len(files))                                      # المتوقَّفُ فيه والمُعاد
        f = next(json.loads(x.read_text(encoding="utf-8")) for x in files if "maliki" in x.name)
        self.assertEqual(GOOD, f["qawl"])
        self.assertEqual(f"كشفه مسحُ D-128: {GOOD_WHY}", f["scan_why"])
        self.assertEqual(f["scan_why"], f["stuck_why"][0])
        self.assertEqual((self.good_claim, "R1", []),
                         (f["requeue"]["claim"], f["current"]["trust"], f["requeue"]["other_claims"]))
        self.assertIn("11", f["pages"])                                      # المقتطفُ في آخر الصفحة
        self.assertIn("scan_why", (self.tmp / "facts" / "README.txt").read_text(encoding="utf-8"))

    def test_ingest_keeps_the_old_until_its_replacement_is_judged(self):
        self.requeue()
        self.opposite_answer()
        s = self.ingest()
        self.assertTrue(s["applied"], s["errors"])                           # لا «حكمان متناقضان» كاذب
        new = "qawl:faraid.b10.muba.maliki.2"
        self.assertEqual([(GOOD, [new])], s["recast"])
        e = self.ent()
        self.assertEqual(("R1", "active"), (e[GOOD]["trust"], e[self.good_claim]["status"]))
        self.assertIn(GOOD, pack.pack_corpus("faraid", self.base).entities)  # القديمُ باقٍ في الحزمة…
        self.assertEqual([GOOD], [r["qawl"] for r in recast.held("faraid", self.paths)])   # …والحزمةُ محجوزة
        self.assertEqual("R0", e[new]["trust"])
        (item,) = [r for r in _r(self.queue) if r.get("recast_from") == GOOD]
        self.assertEqual((new, DISPUTE, True), (item["qawl"], item["why"], item["requeue"]))
        log = _r(self.paths.log)[-1]
        self.assertEqual((GOOD, [new], True, self.good_claim), (log["old"], log["new"], log["requeue"], log["claim"]))
        self.assertEqual([], [x for x in recast.export("faraid", self.tmp / "f2", self.paths) if "maliki" in x.name])
        after = self.snapshot()
        self.assertEqual([GOOD], self.ingest()["skipped"])                  # التكرارُ بلا أثر
        self.assertEqual(after, self.snapshot())
        self.assertEqual([GOOD], recast.finalize("faraid", self.paths, stamp="2026-10-01")["pending"])
        self.assertEqual(after, self.snapshot())                             # البديلُ لم يُحكَّم: لا حسم

    def test_accepted_replacement_retires_the_old_and_releases_the_hold(self):
        self.requeue()
        self.opposite_answer()
        self.ingest()
        new = "qawl:faraid.b10.muba.maliki.2"
        self.accept(new)
        before = set(recast._guard_errors(self.paths))
        s = recast.finalize("faraid", self.paths, stamp="2026-10-01")
        self.assertEqual([(GOOD, [new])], s["settled"])
        e = self.ent()
        self.assertEqual(("retired", "R0"), (e[self.good_claim]["status"], e[GOOD]["trust"]))
        self.assertIn(f"{recast.MARK}: {new} — كشفه مسحُ D-128", e[self.good_claim]["history"][-1])
        self.assertNotIn("tags", e[M])                                       # له بديلٌ مقبول: لا وسم
        c = pack.pack_corpus("faraid", self.base)
        self.assertNotIn(GOOD, c.entities)
        self.assertIn(new, c.entities)
        self.assertEqual([], recast.held("faraid", self.paths))
        self.assertEqual(set(), set(recast._guard_errors(self.paths)) - before)
        after = self.snapshot()
        self.assertFalse(recast.finalize("faraid", self.paths, stamp="2026-10-01")["applied"])
        self.assertEqual(after, self.snapshot())

    def test_rejected_replacements_drop_the_old_with_the_tag(self):
        self.requeue()
        self.opposite_answer()
        self.ingest()
        self.accept("qawl:faraid.b10.muba.maliki.2", verdict="reject")
        s = recast.finalize("faraid", self.paths, stamp="2026-10-01")
        self.assertEqual([(GOOD, [])], s["settled"])
        e = self.ent()
        self.assertEqual(("retired", "R0"), (e[self.good_claim]["status"], e[GOOD]["trust"]))
        self.assertEqual([f"unformulated:{GOOD}"], e[M]["tags"])
        self.assertIn("ردّ الحكّامُ بدائلَه", e[self.good_claim]["history"][-1])
        self.assertIn(GOOD, pack.rejected_qawls(load(self.base)))
        self.assertEqual([], recast.held("faraid", self.paths))

    def test_writer_drop_retires_at_once_with_the_tag(self):
        self.requeue()
        self.answer({"qawl": GOOD, "drop": True, "why": "سؤالٌ ذو شقّين لا يسعه رمز"}, name="out_good.json")
        s = self.ingest()
        self.assertEqual([GOOD], s["dropped"], s["errors"])
        e = self.ent()
        self.assertEqual(("retired", "R0"), (e[self.good_claim]["status"], e[GOOD]["trust"]))
        self.assertEqual([f"unformulated:{GOOD}"], e[M]["tags"])
        self.assertIn("كشفه مسحُ D-128", e[self.good_claim]["history"][-1])
        self.assertEqual([], recast.held("faraid", self.paths))
        self.assertTrue(_r(self.paths.log)[-1]["requeue"])

    def add_corroborated(self):
        """قولٌ بدعويين من المصدر نفسه: الأولى صحيحة، والثانيةُ موضعُ تعاضدٍ يسمّي أقلَّ من القائل."""
        rows = _r(self.part)
        loc1, loc2 = "loc:corr1", "loc:corr2"
        rows += [
            {"entity": "Locus", "id": loc1, "source_id": "src:kitab", "path": [KITAB], "page": 10,
             "excerpt": P10[2], "excerpt_hash": excerpt_hash(P10[2])},
            {"entity": "Locus", "id": loc2, "source_id": "src:kitab", "path": [KITAB], "page": 10,
             "excerpt": P10[0], "excerpt_hash": excerpt_hash(P10[0])}]
        for cid, lid in (("claim:corr1", loc1), ("claim:corr2", loc2)):
            rows.append({"entity": "Claim", "id": cid, "kind": "attribution", "subject_ref": CORR,
                         "statement": "other: LA_YAJUZ", "locus_ids": [lid],
                         "extractor": {"model": "m", "version": "v", "run": "t"},
                         "verifier": {"models": ["v"], "agree": True}, "trust": "R1", "status": "active"})
        rows.append({"entity": "Qawl", "id": CORR, "masala_id": M, "madhhab": "other", "holder": "مالك وأهل المدينة",
                     "rank_in_madhhab": "unknown", "ruling": {"hukm": "LA_YAJUZ", "conditions": {"const": True}},
                     "trust": "R1", "claims": ["claim:corr1", "claim:corr2"]})
        _w(self.part, rows)
        self.write_scan({"tier3_holder_overreach": [{"claim": "claim:corr2", "why": "القائلُ أوسعُ من المقتطف"}]})

    def test_corroboration_locus_is_detached_and_the_opinion_stays(self):
        self.add_corroborated()
        self.requeue(("3",))
        f = json.loads(next(x for x in recast.export("faraid", self.tmp / "facts", self.paths)
                            if "other" in x.name).read_text(encoding="utf-8"))
        self.assertEqual(["claim:corr1"], [c["claim"] for c in f["requeue"]["other_claims"]])
        self.assertEqual(P10[0], f["current"]["excerpt"])                   # موضعُ الدعوى المسمّاة لا الأولى
        self.answer({"qawl": CORR, "drop": True, "why": "الموضعُ لا يسمّي القائل"}, name="out_corr.json")
        s = self.ingest()
        self.assertEqual([CORR], s["dropped"], s["errors"])
        e = self.ent()
        self.assertEqual(("retired", "active", "R1"),
                         (e["claim:corr2"]["status"], e["claim:corr1"]["status"], e[CORR]["trust"]))
        self.assertNotIn("tags", e[M])                                       # القولُ باقٍ: لا إيهامَ اتفاق
        self.assertIn(CORR, pack.pack_corpus("faraid", self.base).entities)
        self.assertEqual([], recast.held("faraid", self.paths))

    # ── زال العيبُ بإصلاحٍ آخر قبل الحسم ──
    def cured_why(self, rest=""):
        return f"زال العيب بإصلاحٍ آخر: الدعوى المسمّاة تقاعدت ({RETAG_WHY}){rest}"

    def test_named_claim_retired_by_another_fix_settles_by_a_log_line_alone(self):
        self.requeue()
        self.retire_elsewhere(self.good_claim, RETAG_WHY)
        self.assertEqual([GOOD], [r["qawl"] for r in recast.held("faraid", self.paths)])   # كان عالقاً أبداً
        before = self.snapshot()
        dry = recast.finalize("faraid", self.paths, dry_run=True, stamp="2026-10-01")
        why = self.cured_why("؛ ولم تبقَ للقول دعوى حيّة")
        self.assertEqual(([(GOOD, why)], False), (dry["cured"], dry["applied"]))
        self.assertEqual(before, self.snapshot())                            # التجربةُ لا تكتب
        s = recast.finalize("faraid", self.paths, stamp="2026-10-01")
        self.assertEqual(([(GOOD, why)], [], [], True), (s["cured"], s["settled"], s["dropped"], s["applied"]))
        after = self.snapshot()
        for f, b in before.items():                                          # ⛔ بلا مسٍّ للمدوّنة ولا الطابور ولا القفل
            if f != self.paths.log:
                self.assertEqual(b, after[f], f)
        (line,) = _r(self.paths.log)
        self.assertEqual((GOOD, self.good_claim, True, True, True, False, why, "recast-finalize"),
                         (line["old"], line["claim"], line["requeue"], line["settled"], line["cured"], line["drop"],
                          line["why"], line["by"]))
        self.assertEqual([], recast.held("faraid", self.paths))
        self.assertNotIn("tags", self.ent()[M])                              # لا وسمَ: الإصلاحُ الآخرُ صاحبُ القرار
        self.assertFalse(recast.finalize("faraid", self.paths, stamp="2026-10-01")["applied"])   # التكرارُ بلا أثر
        self.assertEqual(after, self.snapshot())

    def test_cured_corroboration_locus_keeps_the_opinion_with_its_other_claim(self):
        self.add_corroborated()
        self.requeue(("3",))
        self.retire_elsewhere("claim:corr2", RETAG_WHY)
        part = self.part.read_bytes()
        s = recast.finalize("faraid", self.paths, stamp="2026-10-01")
        self.assertEqual([(CORR, self.cured_why())], s["cured"])             # بقيت له دعوى حيّة
        self.assertEqual(part, self.part.read_bytes())
        e = self.ent()
        self.assertEqual(("active", "R1"), (e["claim:corr1"]["status"], e[CORR]["trust"]))
        self.assertNotIn("tags", e[M])
        self.assertEqual([], recast.held("faraid", self.paths))

    def test_cure_precedes_a_replacement_still_awaiting_its_sheet(self):
        self.requeue()
        self.opposite_answer()
        self.ingest()
        new = "qawl:faraid.b10.muba.maliki.2"
        self.retire_elsewhere(self.good_claim, RETAG_WHY)
        s = recast.finalize("faraid", self.paths, stamp="2026-10-01")
        self.assertEqual(([GOOD], [], []), ([o for o, _ in s["cured"]], s["pending"], s["settled"]))
        e = self.ent()
        self.assertEqual("disputed", e[e[new]["claims"][0]]["status"])      # البديلُ يُحكَّم لذاته
        self.assertIn(new, [r["qawl"] for r in _r(self.queue)])
        self.assertEqual([], recast.held("faraid", self.paths))
        self.accept(new)
        again = recast.finalize("faraid", self.paths, stamp="2026-10-02")
        self.assertEqual(([], [], False), (again["settled"], again["cured"], again["applied"]))   # لا حسمَ ثانٍ

    def test_settle_unlinks_the_explanation_that_cites_the_retired_claim(self):
        # حالةُ b283: حُسم القديمُ ببديله فتقاعدت دعواه المسمّاة، وشرحا المسألة يحيلان إليها
        self.requeue()
        self.opposite_answer()
        self.ingest()
        new = "qawl:faraid.b10.muba.maliki.2"
        self.accept(new)
        self.add_explanation([self.good_claim, self.claim_of(FRESH)])
        before = self.snapshot()
        dry = recast.finalize("faraid", self.paths, dry_run=True, stamp="2026-10-01")
        self.assertEqual(sorted(KEYS), dry["unlinked"])
        self.assertEqual(before, self.snapshot())
        s = recast.finalize("faraid", self.paths, stamp="2026-10-01")
        self.assertEqual(([(GOOD, [new])], sorted(KEYS)), (s["settled"], s["unlinked"]))
        self.assertEqual(set(), set(recast.EXPLAIN_FIELDS) & set(self.ent()[M]))
        self.assertEqual([[self.good_claim]] * 2, [x["claims"] for x in _r(self.paths.explain_log)])
        self.assertEqual([], [x for x in corpus_guard(load(self.base)) if "ليست نشطةً" in x])

    def test_pack_build_refuses_while_an_opinion_is_held(self):
        self.requeue()
        c = pack.pack_corpus("faraid", self.base)
        with mock.patch.object(recast, "held", lambda p: [{"qawl": GOOD, "why": "كشفه مسحُ D-128: س"}]), \
                self.assertRaises(ValueError) as cm:
            pack.build("faraid", c, self.tmp / "out", dev=False)
        self.assertIn(f"{GOOD}: كشفه مسحُ D-128", str(cm.exception))


# ══ مسألةُ القيمة (D-273): الجوابُ في `value` لا في القيد ═══════════════════════════════════════════
class ValueQuestion(_Base):
    def setUp(self):
        super().setUp()
        rows = _r(self.part)
        for r in rows:
            if r.get("id") == "var:faraid.b10.freedom":
                r["role"] = "jawab"          # درجةُ الحرية جوابُ المسألة لا واقعتُها
        _w(self.part, rows)

    def test_value_is_required_and_written_into_the_ruling(self):
        exc = "فقال الشافعي في الجديد ما كسبه بجزيه الحر لورثته"
        self.answer({"qawl": STUCK, "aqwal": [{"who": "الشافعي في الجديد", "madhhab": "shafii", "hukm": "JAIZ",
                                               "conditions": {"const": True}, "excerpt": exc}]})
        self.assertTrue(any("مسألةُ قيمة" in e for e in self.ingest(dry=True)["errors"]))
        self.answer({"qawl": STUCK, "aqwal": [{"who": "الشافعي في الجديد", "madhhab": "shafii", "hukm": "JAIZ",
                                               "conditions": {"const": True}, "value": "partial", "excerpt": exc}]})
        s = self.ingest()
        self.assertEqual([], s["errors"])
        new = self.ent()[s["recast"][0][1][0]]
        self.assertEqual({"var": "var:faraid.b10.freedom", "value": "partial"}, new["ruling"]["value"])
        self.assertEqual({"const": True}, new["ruling"]["conditions"])

    def test_export_names_the_answer_variable(self):
        f = json.loads(recast.export("faraid", self.tmp / "facts", self.paths)[0].read_text(encoding="utf-8"))
        self.assertEqual("jawab", f["masala"]["variables"][0]["role"])


if __name__ == "__main__":
    unittest.main()
