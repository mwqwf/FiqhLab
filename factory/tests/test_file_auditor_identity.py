"""هوية تعداد ملفّي صريحة بلا تغيير المعايرة أو الآثار السابقة."""
import os
import unittest
from unittest import mock

from fiqhlab_factory import audit
from fiqhlab_factory import audit_visual as av
from fiqhlab_factory import file_provider as fp
from tests import test_census as tc

GPT = "file:gpt-session"


class AuditorIdentityTest(unittest.TestCase):
    setUp = tc.CensusTest.setUp
    tearDown = tc.CensusTest.tearDown
    census = tc.CensusTest.census
    rows = tc.CensusTest.rows
    agent = tc.CensusTest.agent
    status = tc.CensusTest.status

    def identity(self):
        for module, name, value in ((fp, "MODEL", GPT), (av, "AUDITOR", [GPT]), (av, "MODEL_TAG", GPT)):
            patch = mock.patch.object(module, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def test_explicit_selection_and_legacy_default(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual("file:claude-session", fp.selected_auditor())
        with mock.patch.dict(os.environ, {"FIQHLAB_FILE_AUDITOR": GPT}):
            self.assertEqual(GPT, fp.selected_auditor())
        with mock.patch.dict(os.environ, {"FIQHLAB_FILE_AUDITOR": "human:invented"}):
            with self.assertRaises(ValueError):
                fp.selected_auditor()

    def test_gpt_correct_census_keeps_actual_identity(self):
        self.identity()
        p = tc.pool(8)
        self.census(p)
        self.agent()
        self.census(p)
        self.assertTrue(self.status(p)["complete"])
        self.assertTrue(all(row["by"] == GPT for row in fp.verdicts(self.d).values()))
        head, rows = av.read_sheet(audit.census_path("faraid", self.out))
        self.assertEqual([GPT], head["auditor"])
        self.assertTrue(all(row["by"] == "machine:" + GPT for row in rows if row.get("verdict")))

    def test_gpt_missing_forgery_is_still_rejected(self):
        self.identity()
        p = tc.pool(8)
        self.census(p)
        bad = sorted({r["batch"] for r in self.rows() if r.get("_forge")})[0]
        self.agent(miss_in={bad})
        result = self.census(p)
        self.assertEqual(1, result["settled_untrusted"])
        self.assertFalse(self.status(p)["complete"])

    def test_cannot_relabel_a_legacy_sheet_or_saved_verdict(self):
        p = tc.pool(8)
        self.census(p)
        self.agent()
        path = audit.census_path("faraid", self.out)
        before = path.read_bytes()
        verdict_before = (self.d / "verdicts.jsonl").read_bytes()
        self.identity()
        with self.assertRaises(SystemExit):
            self.census(p)
        with self.assertRaises(ValueError):
            fp.verdicts(self.d, expected_model=GPT)
        with self.assertRaises(ValueError):
            fp.import_(self.d, [])
        self.assertEqual(before, path.read_bytes())
        self.assertEqual(verdict_before, (self.d / "verdicts.jsonl").read_bytes())
