"""مراجعةُ حكم التعداد (D-152): لا يُنقض حكمٌ سابقٌ إلا بحكمين مستقلّين متّفقين من دفعتين موثوقتين مختلفتين.

⛔ لا نداءَ نموذجٍ ولا شبكة: «الوكيل» هنا يقرأ السجلَّ ليعرف المزوّرة (محاكاةُ مدقّقٍ يكشفها أو تفوته)، والأحكامُ
تمرّ بالمزوّد الملفّيّ نفسه (تصديرٌ ← ملفُّ أجوبةٍ لكلّ دفعة ← استيراد) كما في الحقيقة.
"""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import audit
from fiqhlab_factory import audit_visual as av
from fiqhlab_factory import file_provider as fp
from fiqhlab_factory import llm

from test_audit_visual import pool
from test_census import LEAVES, fetch


class RecheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name) / "fp"
        self.out = Path(self.tmp.name) / "audits"
        self.out.mkdir()
        self.usage = mock.patch.object(llm, "USAGE", Path(os.devnull))
        self.usage.start()
        self.round = 0
        # تعدادٌ مكتمل: اثنتا عشرة دعوى، حُكم على الرابعة «wrong» بدفعةٍ موثوقة
        self.p = pool(12)
        self.target = self.p[3]["claim"]
        self.census()
        self.census_agent(wrong_real={self.target})
        self.census()
        r = self.row(self.target)
        self.assertEqual(("wrong", "trusted"), (r["verdict"], r["batch_state"]))
        # ثم «تقاعدت» احتياطاً: تخرج من الحزمة (ومن مجتمع الحشو والمزوّرات)
        self.live = [x for x in self.p if x["claim"] != self.target]

    def tearDown(self):
        self.usage.stop()
        self.tmp.cleanup()

    def census(self):
        return av.census("faraid", provider=self.d, out_dir=self.out, pool=self.p, leaves_index=LEAVES,
                         fetch=fetch, titles={}, ar={}, legacy_sheets=[])

    def recheck(self, claims=(), reason="نصُّ المخزن يشهد للدعوى", restore=(), base=None, open_only=False):
        return av.census_recheck("faraid", list(claims), reason, list(restore), provider=self.d, out_dir=self.out,
                                 pool=self.live, leaves_index=LEAVES, fetch=fetch, titles={}, ar={},
                                 base=base, rank=False, build=not open_only)

    def rows(self):
        return av.read_sheet(audit.census_path("faraid", self.out))[1]

    def row(self, c):
        return next(r for r in self.rows() if r.get("claim") == c and not r.get("_forge"))

    def ledger(self):
        return av.read_sheet(av.recheck_path("faraid", self.out))[1]

    def census_agent(self, wrong_real=()):
        self.round += 1
        by_case = {r["_case"]: r for r in self.rows() if r.get("_case")}
        files = []
        for b in fp.export(self.d):
            items = json.loads((b / "cases.json").read_text(encoding="utf-8"))["cases"]
            ans = [{"id": it["id"], "why": "قُرئت الصورة",
                    "verdict": "wrong" if by_case[it["id"]].get("_forge") or by_case[it["id"]]["claim"] in wrong_real
                    else "correct"} for it in items]
            f = self.d / f"answers_c{self.round}" / f"{b.name}.json"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(ans, ensure_ascii=False), encoding="utf-8")
            files.append(f)
        self.assertEqual(0, fp.import_(self.d, files)["rejected"])

    def agent(self, target_verdict: dict, miss_in=(), one_file=False):
        """وكيلٌ لكلّ دفعة مراجعة: `target_verdict` {الدفعة: حكمُه على الدعوى المراجَعة}، ويكشف المزوّرة إلا في `miss_in`."""
        self.round += 1
        by_case = {m["_case"]: m for m in self.ledger()}
        batches = fp.export(self.d, only="r", out_name="batches_recheck")
        self.assertTrue(all(b.parent.name == "batches_recheck" for b in batches))
        allans, files = [], []
        for b in batches:
            items = json.loads((b / "cases.json").read_text(encoding="utf-8"))["cases"]
            ans = []
            for it in items:
                m = by_case[it["id"]]
                if m["role"] == "forged":
                    v = "correct" if m["batch"] in miss_in else "wrong"
                elif m["role"] == "target":
                    v = target_verdict[m["batch"]]
                else:
                    v = "correct"
                ans.append({"id": it["id"], "verdict": v, "why": "قُرئت الصورة"})
            if one_file:
                allans += ans
                continue
            f = self.d / f"answers_recheck{self.round}" / f"{b.name}.json"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(ans, ensure_ascii=False), encoding="utf-8")
            files.append(f)
        if one_file:
            f = self.d / f"answers_recheck{self.round}" / "all.json"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(allans, ensure_ascii=False), encoding="utf-8")
            files.append(f)
        self.assertEqual(0, fp.import_(self.d, files)["rejected"])

    def status(self, ids):
        return audit.census_status("faraid", ids, self.out)

    # ── (١) الطرحُ للمراجعة لا يمحو، ويولّد دفعتين جديدتين بمعرّفاتٍ أخرى ومزوّراتهما ──
    def test_opening_marks_the_verdict_and_builds_two_new_batches(self):
        old_case = self.row(self.target)["_case"]
        st = self.recheck([self.target])
        self.assertEqual((1, 2), (st["opened"], st["new_batches"]))
        r = self.row(self.target)
        self.assertEqual("wrong", r["verdict"], "الحكمُ الأوّل باقٍ لا يُمحى")
        rq = r["rechecks"][-1]
        self.assertEqual(("open", "نصُّ المخزن يشهد للدعوى", "wrong"), (rq["state"], rq["reason"], rq["prior"]["verdict"]))
        self.assertEqual(2, len({x["batch"] for x in rq["rounds"]}))
        led = self.ledger()
        for label in {m["batch"] for m in led}:
            ms = [m for m in led if m["batch"] == label]
            self.assertEqual(av.CENSUS_BATCH, len(ms), "بحجم دفعة التعداد: الحشوُ يُتمّها")
            self.assertEqual(1, sum(1 for m in ms if m["role"] == "forged"))
            self.assertEqual(1, sum(1 for m in ms if m["role"] == "target"))
            for m in ms:
                if m["role"] == "filler":
                    self.assertEqual("correct", self.row(m["claim"])["verdict"])
        cases = {m["_case"] for m in led}
        self.assertNotIn(old_case, cases, "معرّفٌ جديدٌ فلا يُعاد الحكمُ المخزّن")
        self.assertEqual({r["_cid"]}, {m["_cid"] for m in led if m["role"] == "target"}, "والحالةُ نفسُها نصّاً وصورة")
        text = (self.d / "cases.jsonl").read_text(encoding="utf-8")
        self.assertNotIn("_forge", text)
        self.assertNotIn("claim:", text)
        # ⛔ وهي مفتوحةٌ لا تُحتسب موثوقة ولو كانت في الحزمة
        self.assertEqual(1, self.status([self.target])["unjudged"])
        # وإعادةُ الأمر لا تفتح ثانيةً ولا تولّد دفعات
        st = self.recheck([self.target])
        self.assertEqual((0, 0), (st["opened"], st["new_batches"]))

    def test_open_only_marks_without_building_then_one_call_builds_shared_batches(self):
        other = self.p[7]["claim"]
        self.recheck([self.target], open_only=True)
        st = self.recheck([other], reason="سببٌ آخر", open_only=True)
        self.assertEqual((1, 0), (st["opened"], st["new_batches"]))
        self.assertFalse(av.recheck_path("faraid", self.out).exists())
        self.assertEqual("سببٌ آخر", self.row(other)["rechecks"][-1]["reason"])
        self.assertEqual(2, self.recheck()["new_batches"], "الدعويان في دفعتين مشتركتين")

    def test_no_reason_or_no_settled_verdict_refuses(self):
        with self.assertRaises(SystemExit):
            self.recheck([self.target], reason=" ")
        with self.assertRaises(SystemExit):
            self.recheck(["claim:none"])

    # ── (٢) حكمان متّفقان من دفعتين موثوقتين ⇐ يُقبل، والأوّلُ أثر ──
    def test_two_agreeing_trusted_verdicts_overturn_the_first(self):
        self.recheck([self.target])
        self.agent({"r001": "correct", "r002": "correct"})
        st = self.recheck()
        self.assertEqual((2, 1), (st["settled_trusted"], st["accepted"]))
        r = self.row(self.target)
        self.assertEqual(("correct", "recheck", "accepted"), (r["verdict"], r["batch_state"], r["rechecks"][-1]["state"]))
        self.assertEqual("wrong", r["withdrawn"][-1]["verdict"], "الحكمُ المنقوض يبقى أثراً")
        self.assertTrue(audit._recheck_ok(r))
        cs = self.status([x["claim"] for x in self.p])
        self.assertTrue(cs["complete"], cs)
        # والتحقّقُ من الصفّ لا من الوسم: تحريرٌ يجعل الدورتين ملفّاً واحداً يُسقطه
        r["rechecks"][-1]["rounds"][1]["file_sha256"] = r["rechecks"][-1]["rounds"][0]["file_sha256"]
        self.assertFalse(audit._recheck_ok(r))

    # ── (٣) حكمان مختلفان ⇐ يبقى الحكمُ الأوّل ──
    def test_two_different_verdicts_keep_the_first(self):
        self.recheck([self.target])
        self.agent({"r001": "correct", "r002": "wrong"})
        st = self.recheck()
        self.assertEqual((0, 1), (st["accepted"], st["rejected"]))
        r = self.row(self.target)
        self.assertEqual(("wrong", "trusted", "rejected"), (r["verdict"], r["batch_state"], r["rechecks"][-1]["state"]))
        self.assertFalse(r.get("withdrawn"))
        with self.assertRaises(SystemExit):
            self.recheck(restore=[self.target])

    # ── (٤) مزوّرةٌ مرّت ⇐ لا يُقبل شيء، وتُعوَّض الدورةُ بدفعةٍ جديدة ──
    def test_a_passed_forgery_accepts_nothing(self):
        self.recheck([self.target])
        self.agent({"r001": "correct", "r002": "correct"}, miss_in={"r002"})
        st = self.recheck()
        self.assertEqual((1, 1, 0), (st["settled_trusted"], st["settled_untrusted"], st["accepted"]))
        self.assertEqual(1, st["new_batches"], "الدورةُ غيرُ الموثوقة تُعوَّض")
        r = self.row(self.target)
        self.assertEqual(("wrong", "open"), (r["verdict"], r["rechecks"][-1]["state"]))
        self.assertEqual(["trusted", "untrusted", "open"], [x["state"] for x in r["rechecks"][-1]["rounds"]])
        forged = [m for m in self.ledger() if m["role"] == "forged"]
        self.assertEqual(len(forged), len({(m["forged_from"], m["_forge"]) for m in forged}), "مزوّرةٌ جديدة")
        self.agent({"r003": "correct"})
        self.assertEqual(1, self.recheck()["accepted"])
        self.assertEqual("correct", self.row(self.target)["verdict"])

    def test_one_answer_file_for_both_batches_is_not_independent(self):
        self.recheck([self.target])
        self.agent({"r001": "correct", "r002": "correct"}, one_file=True)
        st = self.recheck()
        self.assertEqual((0, 1), (st["accepted"], st["rejected"]))
        self.assertEqual("wrong", self.row(self.target)["verdict"])

    # ── (٥) الاستعادةُ بأمرٍ صريحٍ بعد القبول وحده ──
    def test_restore_only_after_an_accepted_correct(self):
        base = Path(self.tmp.name) / "claims"
        (base / "faraid").mkdir(parents=True)
        f = base / "faraid" / "x.jsonl"
        f.write_text(json.dumps({"entity": "Claim", "id": self.target, "status": "retired", "history": []},
                                ensure_ascii=False) + "\n", encoding="utf-8")
        self.recheck([self.target])
        with self.assertRaises(SystemExit):
            self.recheck(restore=[self.target], base=base)
        self.assertEqual("retired", json.loads(f.read_text(encoding="utf-8"))["status"], "لا تعود قبل حكمٍ موثوق")
        self.agent({"r001": "correct", "r002": "correct"})
        self.recheck()
        self.assertEqual("retired", json.loads(f.read_text(encoding="utf-8"))["status"], "القبولُ وحده لا يعيدها")
        st = self.recheck(restore=[self.target], base=base)
        self.assertEqual(1, st["restored"])
        e = json.loads(f.read_text(encoding="utf-8"))
        self.assertEqual("active", e["status"])
        self.assertIn("D-152", e["history"][-1])

    def test_an_accepted_wrong_cannot_be_restored(self):
        self.recheck([self.target])
        self.agent({"r001": "wrong", "r002": "wrong"})
        self.assertEqual(1, self.recheck()["accepted"])
        self.assertEqual("wrong", self.row(self.target)["verdict"])
        with self.assertRaises(SystemExit):
            self.recheck(restore=[self.target])


if __name__ == "__main__":
    unittest.main()
