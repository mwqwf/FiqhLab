"""هوية كاتب الترميز الجديد لا تُورث من الدعوى القديمة؛ لا ترحيل للبيانات."""
import copy
from unittest import mock

from fiqhlab_factory import curate, trust
from tests.test_p012_phase2 import _ValueBase, Revalue
from tests import test_value_answer as tva
from tests.test_d105_resolution import _jsonl, _write


class WriterFamilyTest(_ValueBase):
    def check_writer(self, operation, writer, inherited=None):
        rows = _jsonl(self.part)
        for row in rows:
            if row.get("entity") == "Claim":
                row["extractor"]["model"] = "gemini-3.6-flash"
                if inherited:
                    row["extractor_family"] = inherited
        _write(self.part, rows)
        before = copy.deepcopy(self.ent())
        with mock.patch.object(curate, "REFRAME_WRITER", writer):
            result = self.apply([operation])
        after = self.ent()
        for old, new in result["recoded"]:
            for cid in after[old]["claims"]:
                self.assertEqual(before[cid]["extractor"], after[cid]["extractor"])
                self.assertEqual(before[cid].get("extractor_family"), after[cid].get("extractor_family"))
            for cid in after[new]["claims"]:
                claim = after[cid]
                self.assertEqual(writer, claim["extractor"]["model"])
                self.assertEqual({"models": [], "agree": False}, claim["verifier"])
                self.assertEqual("R0", after[new]["trust"])
                if "claude" in writer:
                    self.assertEqual("claude", claim["extractor_family"])
                    approved = dict(claim, verifier={"models": ["arbiter:anthropic:claude-agent"], "agree": True})
                    self.assertTrue(trust.same_family_only([approved]))
                else:
                    self.assertEqual("gpt", claim["extractor_family"])
                    approved = dict(claim, verifier={"models": ["openai:gpt-session"], "agree": True})
                    self.assertTrue(trust.same_family_only([approved]))

    def test_revalue_tags_new_claude_writer_not_legacy(self):
        self.check_writer(Revalue.OP, "anthropic:claude-agent")

    def test_reframe_tags_new_claude_writer_not_legacy(self):
        self.check_writer(self.reframe_op(), "anthropic:claude-agent")

    def test_revalue_does_not_mislabel_openai_as_inherited_claude(self):
        self.check_writer(Revalue.OP, "openai:gpt-5", inherited="claude")

    def test_reframe_does_not_mislabel_openai_as_inherited_claude(self):
        self.check_writer(self.reframe_op(), "openai:gpt-5", inherited="claude")

    @staticmethod
    def reframe_op():
        return {"op": "reframe", "masala": tva.M, "why": "اختبار هوية الكاتب",
                "question_ar": "هل يثبت الحكم؟", "question_en": "Does it hold?",
                "recode": {tva.A: {"hukm": "THABIT"}}}
