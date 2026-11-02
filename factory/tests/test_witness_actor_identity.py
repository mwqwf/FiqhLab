"""هوية المقترح والحكم منفصلتان؛ تسمية العائلة لا تمنح استقلالًا."""
import json
from fiqhlab_factory import corroborate_witness as cw
from tests.test_corroborate_witness_d300 import WitnessBase
from tests.test_corroborate_sheet import A1, P, write

SESSION = "openai:gpt-session"


class ActorIdentityTest(WitnessBase):
    def prepare(self, family="claude", model="anthropic:claude-agent"):
        f = self.base / "claims" / P / "a.p1.jsonl"
        rows = [json.loads(line) for line in f.read_text().splitlines()]
        for row in rows:
            if row.get("id") == "claim:a1":
                row["extractor_family"] = family
                row["verifier"] = {"models": [model], "agree": True}
        write(f, rows)
        self.export()
        self.answer()

    def test_gpt_proposal_and_gpt_judge_keep_family_cap(self):
        self.prepare("gpt", SESSION)
        result = cw.ingest(P, self.dir, self.key, base=self.base, store=self.store,
                           proposal_model=SESSION, model=SESSION)
        self.assertEqual(["R1"], [x["after"] for x in result["added"]])
        c = self.corpus()
        claim = c.entities[c.entities[A1]["claims"][-1]]
        self.assertEqual("gpt", claim["extractor_family"])
        self.assertEqual(["arbiter:" + SESSION], claim["verifier"]["models"])
        self.assertEqual(SESSION, result["proposal_model"])
        self.assertEqual(SESSION, result["arbiter"])
        self.assertIn(SESSION, claim["history"][0])
        self.assertEqual([], c.errors)

    def test_different_proposers_with_only_self_family_verification_are_not_independent(self):
        self.prepare()
        result = cw.ingest(P, self.dir, self.key, base=self.base, store=self.store,
                           proposal_model=SESSION, model=SESSION)
        self.assertEqual(["R1"], [x["after"] for x in result["added"]])

    def test_unknown_identity_is_rejected_without_application(self):
        self.prepare()
        before = (self.base / "claims" / P / "a.p1.jsonl").read_bytes()
        for fields in ({"proposal_model": "unknown-session"}, {"model": "unknown-session"},
                       {"proposal_model": "gemini-3.6-flash"}):
            with self.assertRaises(ValueError):
                cw.ingest(P, self.dir, self.key, base=self.base, store=self.store, **fields)
        self.assertEqual(before, (self.base / "claims" / P / "a.p1.jsonl").read_bytes())

    def test_cross_family_judge_does_not_change_proposer_family(self):
        self.prepare()
        result = cw.ingest(P, self.dir, self.key, base=self.base, store=self.store, model=SESSION)
        c = self.corpus()
        claim = c.entities[c.entities[A1]["claims"][-1]]
        self.assertEqual("claude", claim["extractor_family"])
        self.assertEqual(["arbiter:" + SESSION], claim["verifier"]["models"])
        self.assertEqual("anthropic:claude-agent", result["proposal_model"])
