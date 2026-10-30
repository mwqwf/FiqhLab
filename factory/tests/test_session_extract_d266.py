"""D-266: الاستخراجُ بوكلاء الجلسة (`file:claude-session`) لحزمٍ مسمّاة — وحواجزُه بالعائلة المسجَّلة على الدعوى.

⛔ وأوّلُ ما يُحرس هنا أنّ حزم Gemini لم يتغيّر لها شيء: المستخرجُ الافتراضيّ، وصفُّ الدعوى، والرتبة، وبوّابةُ الشحن،
وقراءةُ ورقة الحَكَم، والبيان.
"""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import adjudicate, extract, llm, pack, session_extract, trust
from fiqhlab_factory.claims import Corpus
from test_taqrir_d202 import BIDAYA, MUGHNI, FakeExt, FakeVer, Workspace, masala, named_malik


def _jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


class ChoiceTest(unittest.TestCase):
    def test_default_is_global_constant(self):
        self.assertEqual("", session_extract.chosen({}))
        self.assertEqual(session_extract.MODEL, session_extract.chosen({"FIQHLAB_EXTRACTOR": "file:claude-session"}))

    def test_unknown_value_refused(self):
        with self.assertRaises(SystemExit):
            session_extract.chosen({"FIQHLAB_EXTRACTOR": "gemini-3.8-pro"})

    def test_named_packs_only(self):
        env = {"FIQHLAB_EXTRACTOR": "file:claude-session", "FIQHLAB_EXTRACT_DIR": tempfile.gettempdir()}
        for p in ("faraid", "zakat", "salah", "tahara"):
            with self.assertRaises(SystemExit, msg=p):
                session_extract.clients(p, env)
        ext, ver = session_extract.clients("sawm", env)
        self.assertEqual(("extract", "verify"), (ext.role, ver.role))

    def test_global_constants_untouched(self):
        """حارسا الحَكَم والمدقّق يقرآن الثوابتَ العامّة: لا `claude` فيها، فلا يتغيّر حكمُهما لأيّ حزمة."""
        self.assertNotIn("claude", {llm.model_family(m) for m in llm.EXTRACTOR + llm.VERIFIER})
        self.assertFalse(any("claude" in m.lower() for m in llm.VERIFIER_FALLBACK))
        self.assertEqual("claude", llm.model_family(session_extract.MODEL))


class SessionCycleTest(unittest.TestCase):
    """الدورةُ الكاملة: استخراجٌ ينتظر ⇐ تصديرٌ واستيراد ⇐ تحقّقٌ ينتظر ⇐ تصديرٌ واستيراد ⇐ القطعةُ تُكتب موسومة."""

    def setUp(self):
        self.ws = Workspace(self, source=BIDAYA)
        self.d = self.ws.root / "session"
        self.env = mock.patch.dict(os.environ, {"FIQHLAB_EXTRACTOR": "file:claude-session",
                                                "FIQHLAB_EXTRACT_DIR": str(self.d)})
        self.env.start()
        self.addCleanup(self.env.stop)

    def run_once(self):
        with mock.patch.object(extract, "ROOT", self.ws.root), \
                mock.patch.object(extract, "load_store", lambda sid: self.ws.segs), \
                mock.patch.object(extract, "Client", side_effect=AssertionError("لا عميلَ شبكة مع مستخرج الجلسة")):
            return extract.run("sawm", BIDAYA["id"], "كتاب الفرائض")

    def answer(self, make):
        batches = session_extract.export("sawm", self.d)
        for b in batches:
            got = json.loads((b / "cases.json").read_text(encoding="utf-8"))
            (b / "answer.txt").write_text(json.dumps({"answers": [{"id": c["id"], "answer": make(got["role"], c)}
                                                                  for c in got["cases"]]}, ensure_ascii=False),
                                          encoding="utf-8")
        return session_extract.import_("sawm", self.d), batches

    def test_full_cycle(self):
        claims_dir = self.ws.root / "claims" / "sawm"
        s1 = self.run_once()
        self.assertEqual(1, s1["pending"])
        self.assertFalse(claims_dir.exists() and any(claims_dir.iterdir()))
        st, b = self.answer(lambda role, c: {"masail": [masala("a", [named_malik()])]})
        self.assertEqual((1, 0), (st["accepted"], st["rejected"]))
        self.assertEqual("extract", json.loads((b[0] / "cases.json").read_text(encoding="utf-8"))["role"])

        s2 = self.run_once()   # جولةُ التحقّق: القطعةُ لا تُكتب، ولا طابورٌ ولا سجلُّ تكرار
        self.assertGreaterEqual(s2["pending"], 1)
        self.assertFalse(claims_dir.exists() and any(claims_dir.iterdir()))
        self.assertFalse((self.ws.root / "qa" / "review_queue.jsonl").exists())
        self.assertFalse((self.ws.root / "qa" / extract.DUPLICATES_LOG).exists())

        def verify(role, c):
            self.assertEqual("verify", role)   # ⛔ الدفعةُ لا تخلط الدورين
            return {"agree": True, "condition_supported": None, "why": "نعم"}
        st, _ = self.answer(verify)
        self.assertEqual(0, st["rejected"])

        s3 = self.run_once()
        self.assertNotIn("pending", s3)
        rows = [r for f in claims_dir.glob("*.jsonl") for r in _jsonl(f)]
        claims = [r for r in rows if r["entity"] == "Claim"]
        self.assertTrue(claims)
        for k in claims:
            self.assertEqual("claude", k["extractor_family"])
            self.assertEqual("file:claude-session", k["extractor"]["model"])
            self.assertEqual(["file:claude-session"], k["verifier"]["models"])
        # البصمةُ محفوظة: كلُّ جوابٍ بملفّه الخامّ
        for a in _jsonl(self.d / "answers.jsonl"):
            self.assertTrue(list((self.d / "answers").glob(f"*_{a['file_sha256'][:12]}.txt")))

    def test_bad_answers_rejected(self):
        self.run_once()
        st, _ = self.answer(lambda role, c: {"masail": "ليست قائمة"})
        self.assertEqual((0, 1), (st["accepted"], st["rejected"]))
        self.assertEqual(1, self.run_once()["pending"])   # ما رُفض يبقى منتظراً


class GeminiUnchangedTest(unittest.TestCase):
    def test_default_run_uses_global_clients_and_no_tag(self):
        ws = Workspace(self, source=BIDAYA)
        with mock.patch.dict(os.environ, {"FIQHLAB_EXTRACTOR": ""}):
            ext, ver = FakeExt([masala("a", [named_malik()])]), FakeVer()
            seen = []

            def client(models, **kw):
                seen.append(models)
                return ext if models is extract.EXTRACTOR else ver
            with mock.patch.object(extract, "ROOT", ws.root), \
                    mock.patch.object(extract, "load_store", lambda sid: ws.segs), \
                    mock.patch.object(extract, "Client", client):
                extract.run("faraid", BIDAYA["id"], "كتاب الفرائض")
        self.assertEqual([extract.EXTRACTOR, extract.VERIFIER], seen)
        rows = [r for f in (ws.root / "claims" / "faraid").glob("*.jsonl") for r in _jsonl(f)]
        self.assertTrue(rows)
        self.assertFalse(any("extractor_family" in r for r in rows))

    def test_claim_rows_keys_unchanged_for_gemini(self):
        seg = {"path": ["x"], "text": "نص"}
        for model in ("gemini-3.6-flash", "fake-extractor", "m"):
            rows = extract.claim_rows(qid="qawl:a.b.c.maliki", mid="masala:a.b.c", madhhab="maliki", holder="",
                                      hukm="WAJIB", cond={"const": True}, excerpt="نص", page=1, seg=seg,
                                      source_id="src:x", model=model, run="r", vmodel="gemma-4-31b-it",
                                      verdict={"agree": True})
            claim = next(r for r in rows if r["entity"] == "Claim")
            self.assertEqual(["entity", "id", "kind", "subject_ref", "statement", "locus_ids", "extractor", "verifier", "trust",
                              "status"], list(claim))
        self.assertEqual("claude", extract.extractor_family("file:claude-session"))


def _corpus(claims: list[dict], sources=(BIDAYA, MUGHNI), bab="bab:sawm") -> Corpus:
    c = Corpus()

    def put(t, e):
        c.entities[e["id"]] = e
        c.types[e["id"]] = t
    for s in sources:
        put("Source", dict(s, role=["comparative"]))
    put("Masala", {"id": "masala:sawm.p1.a", "bab_id": bab, "status": "active"})
    put("Qawl", {"id": "qawl:sawm.p1.a.maliki", "masala_id": "masala:sawm.p1.a", "madhhab": "maliki",
                 "claims": [k["id"] for k in claims], "trust": "R1"})
    for i, k in enumerate(claims):
        put("Locus", {"id": f"loc:{i}", "source_id": sources[i % len(sources)]["id"]})
        put("Claim", dict({"kind": "attribution", "subject_ref": "qawl:sawm.p1.a.maliki", "locus_ids": [f"loc:{i}"],
                           "status": "active"}, **k))
    return c


def _claim(i, fam="claude", ver="file:claude-session"):
    k = {"id": f"claim:{i}", "verifier": {"models": [ver], "agree": True}}
    if fam:
        k["extractor_family"] = fam
    return k


class RankCapTest(unittest.TestCase):
    def rank(self, claims):
        c = _corpus(claims)
        return trust.compute_rank(c, c.entities["qawl:sawm.p1.a.maliki"], {f"loc:{i}": None for i in range(len(claims))})

    def test_same_family_capped_at_r1(self):
        self.assertEqual("R1", self.rank([_claim(0), _claim(1)]))
        self.assertEqual("R1", self.rank([_claim(0), _claim(1, ver="arbiter:anthropic:claude-agent")]))

    def test_independent_verifier_lifts_cap(self):
        self.assertEqual("R2", self.rank([_claim(0), _claim(1, ver="gemma-4-31b-it")]))
        self.assertEqual("R2", self.rank([_claim(0), _claim(1, fam=None, ver="gemma-4-31b-it")]))

    def test_untagged_unchanged(self):
        self.assertEqual("R2", self.rank([_claim(0, fam=None, ver="gemma-4-31b-it"),
                                          _claim(1, fam=None, ver="gemma-4-31b-it")]))


class PanelTest(unittest.TestCase):
    """ما يولد R0 من دعاوى العائلة لا يحسمه حَكَمٌ واحد: ثلاثةُ حكّامٍ كلٌّ يُعايَر وحده."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.sheet = self.root / "sheet"
        self.sheet.mkdir()
        self.key = {"r1": {"kind": "real", "qawl": "qawl:sawm.p1.a.maliki"}}
        self.key |= {f"f{i}": {"kind": "holder", "qawl": f"qawl:sawm.p1.f{i}"} for i in range(5)}
        (self.root / "key.json").write_text(json.dumps({"items": self.key}), encoding="utf-8")
        good = [{"id": "r1", "verdict": "accept", "why": "نعم"}] + \
               [{"id": f"f{i}", "verdict": "reject", "why": "مزوّرة"} for i in range(5)]
        self.good = good
        (self.sheet / "verdicts_single.json").write_text(json.dumps(good), encoding="utf-8")

    def tag(self, pack_id, tagged):
        k = {"entity": "Claim", "id": "claim:x", "subject_ref": "qawl:sawm.p1.a.maliki"}
        if tagged:
            k["extractor_family"] = "claude"
        p = self.root / "claims" / pack_id / "x.jsonl"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(k) + "\n", encoding="utf-8")

    def ingest(self, pack_id="sawm"):
        with mock.patch.object(adjudicate, "ROOT", self.root), \
                mock.patch.object(adjudicate, "QUEUE", self.root / "qa" / "q.jsonl"):
            return adjudicate.ingest_sheet(pack_id, self.sheet, self.root / "key.json", dry_run=True)

    def judges(self, *names, forged_pass="reject"):
        for x in names:
            rows = [dict(r, verdict=forged_pass if r["id"].startswith("f") else r["verdict"]) for r in self.good]
            (self.sheet / f"judge_{x}_01.json").write_text(json.dumps(rows), encoding="utf-8")

    def test_untagged_sheet_reads_single_verdicts_as_before(self):
        self.tag("sawm", tagged=False)
        r = self.ingest()
        self.assertTrue(r["calibration"]["pass"])
        self.assertNotIn("panel", r)
        self.assertNotIn("same_family_as_arbiter", r)

    def test_tagged_single_arbiter_refused(self):
        self.tag("sawm", tagged=True)
        r = self.ingest()   # verdicts_single.json وحده لا يكفي
        self.assertFalse(r["calibration"]["pass"])
        self.assertTrue(r["same_family_as_arbiter"])

    def test_tagged_two_judges_refused(self):
        self.tag("sawm", tagged=True)
        self.judges("A", "B")
        self.assertFalse(self.ingest()["calibration"]["pass"])

    def test_tagged_failing_judge_refused(self):
        self.tag("sawm", tagged=True)
        self.judges("A", "B")
        self.judges("C", forged_pass="accept")
        r = self.ingest()
        self.assertFalse(r["calibration"]["pass"])
        self.assertFalse(r["panel"]["judges"]["C"]["pass"])

    def test_tagged_full_panel_passes_and_discloses(self):
        self.tag("sawm", tagged=True)
        self.judges("A", "B", "C")
        r = self.ingest()
        self.assertTrue(r["calibration"]["pass"])
        self.assertEqual(1, r["stats"]["accept"])
        self.assertEqual("claude", r["extractor_family"])
        self.assertTrue(r["same_family_as_arbiter"])


class GateTest(unittest.TestCase):
    def test_family_needs_census_not_sample(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        log = Path(tmp.name) / "log.jsonl"
        tagged = _corpus([_claim(0)])
        out = pack.audit_gate("sawm", tagged, log)
        self.assertEqual(1, len(out))
        self.assertIn("D-266", out[0])
        self.assertIn("تعدادٍ", out[0])
        # بلا الوسم: البوّابةُ كما كانت (العيّنةُ أوّلاً)
        plain = _corpus([_claim(0, fam=None, ver="gemma-4-31b-it")])
        self.assertEqual(pack._sample_gate("sawm", plain, log), pack.audit_gate("sawm", plain, log))

    def test_manifest_disclosure(self):
        self.assertEqual({}, pack.family_disclosure("sawm", _corpus([_claim(0, fam=None, ver="gemma-4-31b-it")])))
        got = pack.family_disclosure("sawm", _corpus([_claim(0)]))
        self.assertEqual({"extractor_families": ["claude"], "same_family_as_arbiter": True, "same_family_claims": 1}, got)


if __name__ == "__main__":
    unittest.main()
