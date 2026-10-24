"""التحقّق المجمَّع (2026-10-24): أقوالُ المسألة في نداءٍ واحد، وما غاب حكمُه يُسأل عنه وحده، والقولُ الواحد بالمسار الفرديّ."""
import unittest

from fiqhlab_factory import extract


def item(qid, hukm="WAJIB"):
    return {"qid": qid, "shown": "نص " + qid, "who": "مالك", "hukm": hukm, "cond_line": "ولا قيد مع هذا القول."}


class FakeVer:
    def __init__(self, batch_reply):
        self.batch_reply, self.asked = batch_reply, []

    def ask(self, prompt, tag=""):
        self.asked.append(tag)
        if tag.startswith("verify-batch:"):
            return self.batch_reply, "batch-model"
        return {"agree": False, "why": "فردي"}, "single-model"


class BatchVerdictsTest(unittest.TestCase):
    def test_one_call_covers_all_present_ids(self):
        ver = FakeVer({"verdicts": [{"id": "qawl:p.a.maliki", "agree": True, "condition_supported": None, "why": "س"},
                                    {"id": "qawl:p.a.shafii", "agree": False, "condition_supported": None, "why": "ص"}]})
        got = extract.batch_verdicts(ver, title="ك", question="س؟", items=[item("qawl:p.a.maliki"), item("qawl:p.a.shafii")], tag="t")
        self.assertEqual(1, len(ver.asked), "نداءٌ واحد للمسألة")
        self.assertTrue(got["qawl:p.a.maliki"][0]["agree"])
        self.assertFalse(got["qawl:p.a.shafii"][0]["agree"])
        self.assertEqual("batch-model", got["qawl:p.a.maliki"][1])

    def test_missing_or_foreign_ids_fall_back_to_single_calls(self):
        ver = FakeVer({"verdicts": [{"id": "qawl:p.a.maliki", "agree": True}, {"id": "qawl:p.zzz.other", "agree": True}]})
        got = extract.batch_verdicts(ver, title="ك", question="س؟", items=[item("qawl:p.a.maliki"), item("qawl:p.a.hanafi")], tag="t")
        self.assertEqual(["verify-batch:qawl:p.a", "verify:qawl:p.a.hanafi"], ver.asked)
        self.assertEqual("single-model", got["qawl:p.a.hanafi"][1])
        self.assertNotIn("qawl:p.zzz.other", got)        # معرّفٌ غريب لا يُدخَل

    def test_single_item_uses_the_single_prompt(self):
        ver = FakeVer({"verdicts": []})
        got = extract.batch_verdicts(ver, title="ك", question="س؟", items=[item("qawl:p.a.maliki")], tag="t")
        self.assertEqual(["verify:qawl:p.a.maliki"], ver.asked)
        self.assertIn("qawl:p.a.maliki", got)

    def test_malformed_reply_never_guesses(self):
        ver = FakeVer("ليس JSON")
        got = extract.batch_verdicts(ver, title="ك", question="س؟", items=[item("qawl:p.a.maliki"), item("qawl:p.a.shafii")], tag="t")
        self.assertEqual({"single-model"}, {m for _, m in got.values()})


if __name__ == "__main__":
    unittest.main()
