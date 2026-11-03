"""إفصاح الورقة من عائلات دعاواها، مع إبقاء اللجنة ومعايرتها والتقرير التاريخي."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import adjudicate


class ActualFamilyDisclosureTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.sheet = self.root / "sheet"
        self.sheet.mkdir()
        self.part = self.root / "claims" / "zakat" / "part.jsonl"
        self.part.parent.mkdir(parents=True)
        self.key_path = self.root / "key.json"
        self.queue = self.root / "queue.jsonl"

    def report(self, families, model="anthropic:claude-agent"):
        qawls = {f"r{i}": f"qawl:zakat.test.m{i}" for i in range(len(families))}
        key = {cid: {"kind": "real", "qawl": qid} for cid, qid in qawls.items()}
        key.update({f"f{i}": {"kind": "holder", "qawl": f"qawl:zakat.forged.m{i}"} for i in range(20)})
        self.key_path.write_text(json.dumps({"items": key}), encoding="utf-8")
        rows = [{"entity": "Claim", "id": f"claim:{i}", "subject_ref": qawls[f"r{i}"],
                 **({"extractor_family": family} if family else {})} for i, family in enumerate(families)]
        # دعوى خارج الورقة لا يجوز أن تُلوّث الإفصاحَ بعائلتها.
        rows.append({"entity": "Claim", "id": "claim:outside", "subject_ref": "qawl:zakat.outside.maliki",
                     "extractor_family": "claude" if families == ["gpt"] else "gpt"})
        self.part.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        self.queue.write_text("", encoding="utf-8")
        votes = [{"id": cid, "verdict": "accept" if cid in qawls else "reject", "why": "اختبار"} for cid in key]
        for name in ("judge_A_01", "judge_B_01", "judge_C_01", "verdicts_single"):
            (self.sheet / f"{name}.json").write_text(json.dumps(votes), encoding="utf-8")
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        with mock.patch.object(adjudicate, "ROOT", self.root), mock.patch.object(adjudicate, "QUEUE", self.queue):
            report = adjudicate.ingest_sheet("zakat", self.sheet, self.key_path, model=model, dry_run=True)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})
        self.assertTrue(report["calibration"]["pass"])
        return report

    def test_gpt_is_disclosed_and_matches_gpt_judge(self):
        report = self.report(["gpt"], "openai:gpt-session")
        self.assertEqual("gpt", report["extractor_family"])
        self.assertNotIn("extractor_families", report)
        self.assertTrue(report["same_family_as_arbiter"])
        self.assertEqual(1, report["family_items"])

    def test_gpt_is_not_described_as_same_family_as_claude(self):
        report = self.report(["gpt"])
        self.assertEqual("gpt", report["extractor_family"])
        self.assertFalse(report["same_family_as_arbiter"])

    def test_mixed_families_are_all_disclosed_and_match_either_judge(self):
        for model in ("anthropic:claude-agent", "openai:gpt-session"):
            with self.subTest(model=model):
                report = self.report(["gpt", "claude"], model)
                self.assertEqual(["claude", "gpt"], report["extractor_families"])
                self.assertNotIn("extractor_family", report)
                self.assertTrue(report["same_family_as_arbiter"])
                self.assertEqual(2, report["family_items"])

    def test_mixed_families_do_not_match_another_family(self):
        self.assertFalse(self.report(["claude", "gpt"], "github:mistral-ai/mistral-small-2503")
                         ["same_family_as_arbiter"])

    def test_legacy_claude_report_shape_is_preserved(self):
        report = self.report(["claude"])
        self.assertEqual("claude", report["extractor_family"])
        self.assertNotIn("extractor_families", report)
        self.assertTrue(report["same_family_as_arbiter"])
        self.assertTrue(report["panel"]["pass"])

    def test_untagged_sheet_keeps_legacy_single_judge_report(self):
        report = self.report([None])
        for field in ("extractor_family", "extractor_families", "same_family_as_arbiter", "panel", "family_items"):
            self.assertNotIn(field, report)


if __name__ == "__main__":
    unittest.main()
