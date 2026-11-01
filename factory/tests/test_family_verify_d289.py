"""D-289: طريقُ سقف العائلة (D-266) — حَكَمٌ من غير عائلة Claude لدعاوى قائمة، بمعايرةٍ عمياء قبل أيّ تطبيق.

يُحرس هنا المنطقُ الحتميّ وحده (بلا نموذج): الأهداف، والمعايرة، والتطبيق، والسقف بعده.
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import family_verify as fv, llm, trust
from test_session_extract_d266 import _claim, _corpus

Q = "qawl:sawm.p1.a.maliki"


def ok(n):
    return {f"loc:{i}": None for i in range(n)}


class CapTest(unittest.TestCase):
    """`family_capped` يسمّي ما يحبسه السقفُ وحده، و`compute_rank` لم يتغيّر بالتقسيم."""

    def test_capped_only_when_source_rank_is_above_r1(self):
        c = _corpus([_claim(0), _claim(1)])            # مؤلّفان ⇐ R2 لولا السقف
        self.assertEqual("R1", trust.compute_rank(c, c.entities[Q], ok(2)))
        self.assertEqual(["claim:0", "claim:1"], [k["id"] for k in trust.family_capped(c, c.entities[Q], ok(2))])
        one = _corpus([_claim(0)])                      # مؤلّفٌ واحد ⇐ R1 بمصدره، لا بالسقف
        self.assertEqual([], trust.family_capped(one, one.entities[Q], ok(1)))

    def test_untagged_or_already_independent_is_not_a_target(self):
        for claims in ([_claim(0, fam=None, ver="gemma-4-31b-it"), _claim(1, fam=None, ver="gemma-4-31b-it")],
                       [_claim(0), _claim(1, ver="arbiter:gemini-3.6-flash")]):
            c = _corpus(claims)
            self.assertEqual("R2", trust.compute_rank(c, c.entities[Q], ok(2)))
            self.assertEqual([], trust.family_capped(c, c.entities[Q], ok(2)))

    def test_disputed_is_r0_and_not_a_target(self):
        c = _corpus([_claim(0), dict(_claim(1), status="disputed")])
        self.assertEqual("R0", trust.compute_rank(c, c.entities[Q], ok(2)))
        self.assertEqual([], trust.family_capped(c, c.entities[Q], ok(2)))


def key(real=2, forged=20):
    k = {f"r{i}": {"kind": "real", "qawl": Q, "claim": f"claim:{i}"} for i in range(real)}
    k |= {f"f{i:02d}": {"kind": "holder", "qawl": f"qawl:sawm.f{i}"} for i in range(forged)}
    return k


def verdicts(k, forged_reject=20, real="accept", model="gemini-3.6-flash"):
    out, n = {}, 0
    for cid, v in k.items():
        if v["kind"] == "real":
            out[cid] = {"verdict": real, "why": "يدلّ", "model": model}
        else:
            out[cid] = {"verdict": "reject" if n < forged_reject else "accept", "why": "مزوّرة", "model": model}
            n += 1
    return out


class CalibrationTest(unittest.TestCase):
    def test_pass_yields_the_real_claims_only(self):
        score, d = fv.decide(key(), verdicts(key()))
        self.assertTrue(score["pass"])
        self.assertEqual({"claim:0", "claim:1"}, set(d))
        self.assertEqual(Q, d["claim:0"]["qawl"])

    def test_below_threshold_applies_nothing(self):
        score, d = fv.decide(key(), verdicts(key(), forged_reject=16))   # 80٪ < 85٪
        self.assertFalse(score["pass"])
        self.assertEqual({}, d)

    def test_missing_item_applies_nothing(self):
        v = verdicts(key())
        del v["f05"]                                     # لم يُعرض ≠ رُدّ (D-075)
        self.assertEqual({}, fv.decide(key(), v)[1])
        v = verdicts(key())
        del v["r0"]                                      # ورقةٌ ناقصةٌ بحقيقيّها أيضاً
        self.assertEqual({}, fv.decide(key(), v)[1])

    def test_exhausted_mid_sheet_leaves_the_rest_unjudged(self):
        class Half:
            n = 0

            def ask(self, *a, **k):
                self.n += 1
                if self.n > 3:
                    raise llm.Exhausted("نفدت")
                return {"verdict": "reject", "why": "-"}, "gemini-3.6-flash"
        sheet = [{"id": f"c{i}", **{f: "" for f in ("title", "question", "who", "hukm", "value", "conditions",
                                                     "excerpt", "objection", "context")}} for i in range(6)]
        self.assertEqual(["c0", "c1", "c2"], sorted(fv.ask_sheet(Half(), sheet)))


class JudgeTest(unittest.TestCase):
    def test_judge_is_not_claude_nor_a_film_model(self):
        self.assertNotIn("claude", {llm.model_family(m) for m in fv.JUDGE + fv.JUDGE_FALLBACK})
        self.assertFalse(any(llm.forbidden_model(m) for m in fv.JUDGE + fv.JUDGE_FALLBACK))
        with mock.patch.object(fv, "JUDGE", ["file:claude-session"]):
            with self.assertRaises(RuntimeError):
                fv.judge_client()
        with mock.patch.object(fv, "JUDGE", ["gemini-3.8-flash"]):
            with self.assertRaises(ValueError):                      # D-096 قبل أيّ نداء
                fv.judge_client()


class ApplyTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        rows = [dict(_claim(i), entity="Claim", status="active", subject_ref=Q, locus_ids=[f"loc:{i}"]) for i in range(2)]
        rows.append(dict(_claim(2), entity="Claim", status="retired", subject_ref=Q, locus_ids=["loc:2"]))
        self.file = self.base / "sawm" / "x.jsonl"
        self.file.parent.mkdir(parents=True)
        self.file.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")

    def rows(self):
        return {r["id"]: r for r in map(json.loads, self.file.read_text(encoding="utf-8").splitlines())}

    def d(self, verdict, model="gemini-3.6-flash"):
        return {"verdict": verdict, "why": "سبب", "model": model, "qawl": Q}

    def test_accept_lifts_the_cap_and_reject_does_not(self):
        st = fv.apply("sawm", {"claim:0": self.d("accept"), "claim:1": self.d("reject"), "claim:2": self.d("accept")},
                      stamp="2026-11-01", base=self.base)
        self.assertEqual({"accept": 1, "reject": 1, "abstain": 0, "skipped": 1}, st)
        r = self.rows()
        self.assertIn("arbiter:gemini-3.6-flash", r["claim:0"]["verifier"]["models"])
        self.assertTrue(r["claim:0"]["verifier"]["agree"])
        self.assertIn(fv.MARK, r["claim:0"]["history"][-1])
        self.assertEqual(["file:claude-session"], r["claim:1"]["verifier"]["models"], "الردُّ لا يرفع ولا يُسقط")
        self.assertEqual("active", r["claim:1"]["status"])
        self.assertNotIn("history", r["claim:2"], "المتقاعدةُ لا تُمسّ")
        # والسقفُ بعده بقاعدة D-266 نفسها
        c = _corpus([r["claim:0"], r["claim:1"]])
        self.assertEqual("R2", trust.compute_rank(c, c.entities[Q], ok(2)))
        self.assertEqual([], trust.family_capped(c, c.entities[Q], ok(2)))

    def test_same_family_judge_and_abstain_change_nothing(self):
        before = self.file.read_text(encoding="utf-8")
        st = fv.apply("sawm", {"claim:0": self.d("accept", model="file:claude-session"),
                               "claim:1": self.d("abstain")}, base=self.base)
        self.assertEqual(1, st["skipped"])
        self.assertEqual(before, self.file.read_text(encoding="utf-8"))

    def test_second_run_is_idempotent(self):
        fv.apply("sawm", {"claim:0": self.d("accept")}, stamp="2026-11-01", base=self.base)
        once = self.rows()["claim:0"]["verifier"]["models"]
        fv.apply("sawm", {"claim:0": self.d("accept")}, stamp="2026-11-01", base=self.base)
        self.assertEqual(once, self.rows()["claim:0"]["verifier"]["models"])


class PipelineTest(unittest.TestCase):
    """الخطوةُ على نسق خطوات `cloud_run.sh` و`factory-daily.yml`، ونتيجتُها إلى فرعٍ لا إلى main (نسقُ `leaves-fetched`)."""
    root = Path(__file__).resolve().parents[2]

    def test_step_is_known_everywhere_and_pushes_to_a_branch(self):
        wf = (self.root / ".github/workflows/factory-daily.yml").read_text(encoding="utf-8")
        sh = (self.root / "scripts/factory_daily.sh").read_text(encoding="utf-8")
        cr = (self.root / "scripts/cloud_run.sh").read_text(encoding="utf-8")
        self.assertIn("verify-family", wf[wf.index("options: ["):wf.index("]", wf.index("options: ["))])
        for text in (sh, cr):
            self.assertIn("|verify-family|", text)
        block = sh[sh.index('if [ "$STEP" = verify-family ]'):]
        block = block[:block.index("exit 0")]
        order = ["fiqhlab_factory.family_verify", "fiqhlab_factory.trust --reindex", "fiqhlab_factory.claims --lock"]
        self.assertEqual(sorted(block.index(k) for k in order), [block.index(k) for k in order])
        commit = wf[wf.index("إيداعُ ما أنتجه الخطّ ودفعُه"):]
        self.assertIn("claude/family-verified", commit)
        branch = commit[commit.index("claude/family-verified") - 400:commit.index("git push -f origin claude/family-verified")]
        self.assertNotIn("HEAD:main", branch, "نتيجةُ الخطوة لا تُدفع إلى main")


if __name__ == "__main__":
    unittest.main()
