"""التعدادُ الشامل للحزمة الأولى (D-141): كلُّ دعوى تُشحن محكومةٌ من دفعةٍ موثوقة.

⛔ لا نداءَ نموذجٍ ولا شبكة: «الوكيل» هنا يقرأ ورقةَ التعداد ليعرف المزوّرة (محاكاةُ مدقّقٍ يكشفها أو تفوته)،
والأحكامُ تمرّ بالمزوّد الملفّيّ نفسه (تصديرٌ ← ملفُّ أجوبةٍ لكلّ دفعة ← استيراد) كما في الحقيقة.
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

LEAVES = {"src:al-mughni": ("arch", {100 + i: [{"leaf": i, "text": f"قال أحمد نصُّ المقتطف رقم {i}"}]
                                     for i in range(120)})}


def fetch(a, lf):
    return f"IMG{lf}".encode()


class CensusTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.d = Path(self.tmp.name) / "fp"
        self.out = Path(self.tmp.name) / "audits"
        self.out.mkdir()
        self.usage = mock.patch.object(llm, "USAGE", Path(os.devnull))
        self.usage.start()
        self.round = 0

    def tearDown(self):
        self.usage.stop()
        self.tmp.cleanup()

    def census(self, p, legacy=()):
        return av.census("faraid", provider=self.d, out_dir=self.out, pool=p, leaves_index=LEAVES,
                         fetch=fetch, titles={}, ar={}, legacy_sheets=list(legacy))

    def rows(self):
        return av.read_sheet(audit.census_path("faraid", self.out))[1]

    def agent(self, miss_in=(), wrong_real=()):
        """وكيلٌ لكلّ دفعةٍ مصدَّرة: يكشف المزوّرة إلا في `miss_in`، ويحكم بالخطأ على `wrong_real`."""
        self.round += 1
        by_case = {r["_case"]: r for r in self.rows() if r.get("_case")}
        files = []
        for b in fp.export(self.d):
            items = json.loads((b / "cases.json").read_text(encoding="utf-8"))["cases"]
            ans = []
            for it in items:
                r = by_case[it["id"]]
                if r.get("_forge"):
                    v = "correct" if r["batch"] in miss_in else "wrong"
                else:
                    v = "wrong" if r["claim"] in wrong_real else "correct"
                ans.append({"id": it["id"], "verdict": v, "why": "قُرئت الصورة"})
            f = self.d / f"answers_c{self.round}" / f"{b.name}.json"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(ans, ensure_ascii=False), encoding="utf-8")
            files.append(f)
        self.assertEqual(0, fp.import_(self.d, files)["rejected"])

    def status(self, p):
        return audit.census_status("faraid", [r["claim"] for r in p], self.out)

    # ── (١) يغطّي الكلَّ، ومزوّرةٌ في كلّ دفعة ──
    def test_the_census_covers_every_claim_and_every_batch_has_a_forgery(self):
        p = pool(23)
        st = self.census(p)
        rows = self.rows()
        real = [r for r in rows if not r.get("_forge")]
        self.assertEqual(sorted(x["claim"] for x in p), sorted(r["claim"] for r in real), "صفٌّ لكلّ دعوى تُشحن")
        forged = [r for r in rows if r.get("_forge")]
        self.assertEqual(6, st["new_batches"])          # ⌈23/4⌉
        self.assertGreaterEqual(len(forged) / len(rows), av.FORGE_RATIO)
        # ⛔ عمى المزوّرات في الحالات
        text = (self.d / "cases.jsonl").read_text(encoding="utf-8")
        self.assertNotIn("_forge", text)
        self.assertNotIn("claim:", text)
        forged_cases = {r["_case"] for r in forged}
        batches = fp.export(self.d)
        self.assertEqual(6, len(batches))
        for b in batches:
            items = json.loads((b / "cases.json").read_text(encoding="utf-8"))["cases"]
            self.assertLessEqual(len(items), fp.IMAGE_BATCH, "بحجم دفعات المزوّد")
            n = sum(1 for it in items if it["id"] in forged_cases)
            self.assertEqual(1, n, f"كلُّ دفعةٍ فيها مزوّرة ({b.name})")
            self.assertGreaterEqual(n / len(items), av.FORGE_RATIO)
        # ⛔ لا تُزوَّر دعوى في دفعةٍ فيها أصلُها الحقيقيّ
        for r in forged:
            mates = {m["claim"] for m in real if m.get("batch") == r["batch"]}
            self.assertNotIn(r["forged_from"], mates)

    def test_a_dry_run_writes_nothing(self):
        st = av.census("faraid", provider=self.d, out_dir=self.out, pool=pool(9), leaves_index=LEAVES,
                       fetch=fetch, titles={}, ar={}, legacy_sheets=[], dry_run=True)
        self.assertEqual(3, st["new_batches"])
        self.assertEqual(12, st["cases_written"])
        self.assertFalse(audit.census_path("faraid", self.out).exists())
        self.assertFalse(self.d.exists())
        self.assertFalse((self.out / "log.jsonl").exists())

    # ── (٢) دفعةٌ مرّت مزوّرتُها تُطرح أحكامُها وتُعاد بمدقّقٍ جديد ومزوّرةٍ جديدة ──
    def test_a_batch_whose_forgery_passed_loses_its_verdicts_and_is_asked_again(self):
        p = pool(12)
        self.census(p)
        first = {r["batch"] for r in self.rows() if r.get("_forge")}
        bad = sorted(first)[1]
        mates = sorted(r["claim"] for r in self.rows() if not r.get("_forge") and r["batch"] == bad)
        self.agent(miss_in={bad})
        st = self.census(p)
        self.assertEqual(1, st["settled_untrusted"])
        self.assertEqual(2, st["settled_trusted"])
        self.assertEqual(1, st["new_batches"], "الحالاتُ المطروحة في دفعةٍ جديدة")
        rows = {r["claim"]: r for r in self.rows() if not r.get("_forge")}
        for c in mates:
            r = rows[c]
            self.assertIsNone(r["verdict"], "حكمُ الدفعة غير الموثوقة لا يُحتسب")
            self.assertEqual(bad, r["withdrawn"][-1]["batch"], "ويبقى أثراً لا يُمحى")
            self.assertEqual("correct", r["withdrawn"][-1]["verdict"])
            self.assertNotEqual(bad, r["batch"])
            self.assertEqual("open", r["batch_state"])
        cs = self.status(p)
        self.assertFalse(cs["complete"])
        self.assertEqual(len(mates), cs["unjudged"])
        self.assertEqual(1, cs["missed_batches"])
        # المزوّرةُ الجديدة غيرُ القديمة، والحالةُ نفسُها بمعرّفٍ جديدٍ فيُعاد سؤالُها
        forged = [r for r in self.rows() if r.get("_forge")]
        self.assertEqual(len(forged), len({(r["forged_from"], r["_forge"]) for r in forged}))
        self.assertTrue(all(r["_case"] != r["withdrawn"][-1]["_case"] for c, r in rows.items() if c in mates))
        self.agent()
        self.census(p)
        cs = self.status(p)
        self.assertTrue(cs["complete"], cs)
        self.assertEqual(len(p), cs["correct"])

    def test_a_batch_judged_by_two_answer_files_is_not_trusted(self):
        p = pool(5)
        self.census(p)
        by_case = {r["_case"]: r for r in self.rows()}
        b = fp.export(self.d)[0]
        items = json.loads((b / "cases.json").read_text(encoding="utf-8"))["cases"]
        files = []
        for k, part in enumerate((items[:2], items[2:])):
            f = self.d / "answers_split" / f"part{k}.json"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps([{"id": it["id"], "why": "قُرئت",
                                      "verdict": "wrong" if by_case[it["id"]].get("_forge") else "correct"}
                                     for it in part], ensure_ascii=False), encoding="utf-8")
            files.append(f)
        fp.import_(self.d, files)
        st = self.census(p)
        self.assertEqual(1, st["waiting_batches"])     # الدفعةُ الثانية لم تُجَب
        self.assertEqual(1, st["settled_untrusted"], "وكيلان في دفعةٍ واحدة: لا يُعرف أنّ من حكم في الحقيقيّ واجه مزوّرة")
        self.assertFalse(self.status(p)["complete"])

    # ── (٣) البوّابة ──
    def gate(self, p):
        from fiqhlab_factory import pack
        with mock.patch.object(pack, "shippable_claims", lambda pid, c: [{"id": r["claim"]} for r in p]):
            return pack.audit_gate("faraid", None, log=self.out / "log.jsonl")

    def test_the_gate_accepts_a_complete_census_and_refuses_an_incomplete_one(self):
        p = pool(8)
        self.assertTrue(self.gate(p), "بلا عيّنةٍ ولا تعداد: مغلقة")
        self.census(p)
        errs = self.gate(p)
        self.assertTrue(any("التعدادُ الشامل" in e for e in errs), errs)
        self.agent()
        self.census(p)
        self.assertEqual([], self.gate(p))
        # والصفُّ في السجلّ وسمُه آليّ — ولا يُقرأ «آخرَ تدقيقٍ» لطريق العيّنة
        from fiqhlab_factory import pack
        self.assertEqual("machine", pack.audit_tag("faraid", self.out / "log.jsonl"))
        # دعوى جديدةٌ في الحزمة بلا حكم ⇐ ناقص
        more = pool(9)
        self.assertTrue(self.gate(more))
        # والحذفُ لا يُبطل
        self.assertEqual([], self.gate(p[:5]))

    def test_the_gate_refuses_a_census_with_a_wrong(self):
        p = pool(8)
        self.census(p)
        self.agent(wrong_real={p[3]["claim"]})
        self.census(p)
        cs = self.status(p)
        self.assertEqual(1, cs["wrong"])
        self.assertEqual([p[3]["claim"]], cs["wrong_claims"])
        self.assertFalse(cs["complete"])
        self.assertTrue(self.gate(p))
        # ⛔ والـwrong من دفعةٍ موثوقة لا يُعاد سؤالُه (لا تسوّقَ للأحكام): يُصلَح بالأنبوب
        self.assertEqual(0, self.census(p)["new_batches"])

    def test_the_gate_reverifies_trust_from_the_rows_not_from_a_label(self):
        p = pool(5)
        self.census(p)
        self.agent(miss_in={"k001"})
        self.census(p)
        path = audit.census_path("faraid", self.out)
        head, rows = av.read_sheet(path)
        for r in rows:          # تحريرٌ باليد: وسمُ «موثوق» على دفعةٍ مرّت مزوّرتُها
            if r.get("batch") == "k001" or any(w.get("batch") == "k001" for w in r.get("withdrawn") or []):
                w = (r.get("withdrawn") or [{}])[-1]
                r.update({"batch": "k001", "batch_state": "trusted",
                          "verdict": r.get("verdict") or w.get("verdict"), "file_sha256": w.get("file_sha256", r.get("file_sha256"))})
        av._write(path, head, rows)
        self.assertFalse(self.status(p)["complete"])

    # ── (٤) الأحكامُ المخزّنة من الأوراق السابقة ──
    def legacy_sheet(self, miss_batch: str):
        """ورقةُ عيّنةٍ سابقة حُكمت بالمزوّد نفسه: وكيلٌ لكلّ دفعة، وفي `miss_batch` تمرّ المزوّرة."""
        sheet = av.sample("faraid", seed=1, out_dir=self.out, pool=pool(), leaves_index=LEAVES)
        with mock.patch.dict(os.environ, {"FIQHLAB_FILE_PROVIDER": str(self.d)}, clear=True):
            client = llm.Client(av.AUDITOR)
        av.run(sheet, client=client, fetch=fetch, leaves=LEAVES, titles={}, ar={})
        _, rows = av.read_sheet(sheet)
        forged_leaf = {r["_leaf"] for r in rows if r.get("_forge")}
        files, plan = [], {}
        for b in fp.export(self.d):
            items = json.loads((b / "cases.json").read_text(encoding="utf-8"))["cases"]
            leaves_in = [int((b / it["image"]).read_bytes()[3:]) for it in items]
            plan[b.name] = leaves_in
            ans = [{"id": it["id"], "why": "قُرئت",
                    "verdict": ("correct" if b.name == miss_batch else "wrong") if lf in forged_leaf else "correct"}
                   for it, lf in zip(items, leaves_in)]
            f = self.d / "answers_v1" / f"{b.name}.json"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps(ans, ensure_ascii=False), encoding="utf-8")
            files.append(f)
        fp.import_(self.d, files)
        return sheet, rows, forged_leaf, plan

    def test_a_stored_verdict_counts_only_from_a_trusted_batch(self):
        sheet, rows, forged_leaf, plan = self.legacy_sheet(miss_batch="b002")
        leaf_claim = {r["_leaf"]: r["claim"] for r in rows if not r.get("_forge")}
        trusted, untrusted = set(), set()
        for name, lvs in plan.items():
            reals = {leaf_claim[lf] for lf in lvs if lf not in forged_leaf}
            ok = len(lvs) == av.CENSUS_BATCH and name != "b002" and any(lf in forged_leaf for lf in lvs)
            (trusted if ok else untrusted).update(reals)
        self.assertTrue(trusted and untrusted, "المثبّتُ يميّز: فيه موثوقٌ وغيرُ موثوق")
        p = pool()
        st = self.census(p, legacy=[sheet])
        self.assertEqual(len(trusted), st["legacy_reused"], "الموثوقُ وحده يُعاد استعمالُه")
        got = {r["claim"]: r for r in self.rows() if not r.get("_forge")}
        for c in trusted:
            self.assertEqual("legacy", got[c]["batch_state"])
            self.assertEqual("correct", got[c]["verdict"])
        for c in untrusted:
            self.assertIsNone(got[c]["verdict"], f"{c}: حكمٌ قديمٌ من دفعةٍ غير موثوقة احتُسب")
            self.assertEqual("open", got[c]["batch_state"])
        cs = self.status(p)
        self.assertEqual(len(trusted), cs["trusted"])
        self.assertFalse(cs["complete"])
        self.agent()
        self.census(p, legacy=[sheet])
        self.assertTrue(self.status(p)["complete"])

    def test_without_the_old_sheet_no_stored_verdict_is_trusted(self):
        sheet, *_ = self.legacy_sheet(miss_batch="none")
        st = self.census(pool(), legacy=[])
        self.assertEqual(0, st["legacy_reused"], "سجلٌّ لا يُعرف منه أين المزوّرات لا يُوثق به")
        self.assertGreater(st["legacy_untrusted"], 0)

    # ── D-153: آلةٌ جديدةٌ في المجاورة وحدها لا تطرح أحكامَ التعداد، ولا يُمسّ إلا ما تغيّرت مجاورتُه بأمرٍ صريح ──
    @mock.patch.object(av, "TOOL", "v13")
    @mock.patch.object(av, "TOOL_COMPAT", ("v7", "v8", "v9", "v10", "v11", "v12"))
    def test_historical_v13_neighbor_only_upgrade_keeps_every_verdict(self):
        """عقد v7→v13 التاريخي محفوظ؛ ليس ترخيصاً لترقية سياق v14."""
        p = pool(8)
        self.census(p)
        self.agent()
        self.census(p)
        self.assertTrue(self.status(p)["complete"])
        path = audit.census_path("faraid", self.out)
        head, rows = av.read_sheet(path)
        head["tool"] = "v7"                       # ورقةٌ حُكم فيها بالآلة السابقة
        av._write(path, head, rows)
        before = {r["claim"]: r["_leaf2"] for r in rows if not r.get("_forge")}
        self.assertEqual(4, before[p[5]["claim"]], "المقتطفُ في أوّل ورقته ⇐ السابقة")
        # المسحُ مكرَّرٌ حول الدعوى 5: مقتطفُها في ورقةٍ أخرى من المتن
        dup = {pg: [dict(s) for s in ss] for pg, ss in LEAVES["src:al-mughni"][1].items()}
        dup[150] = [{"leaf": 50, "text": "قال أحمد نصُّ المقتطف رقم 5"}]
        leaves = {"src:al-mughni": ("arch", dup)}

        def run(**kw):
            return av.census("faraid", provider=self.d, out_dir=self.out, pool=p, leaves_index=leaves,
                             fetch=fetch, titles={}, ar={}, legacy_sheets=[], **kw)

        st = run()
        self.assertEqual((1, 0, 0, 0), (st["neighbor_stale"], st["neighbor_refreshed"], st["changed"],
                                        st["new_batches"]), "يُعدّ ولا يُمسّ")
        head, rows = av.read_sheet(path)
        self.assertEqual(av.TOOL, head["tool"])
        self.assertEqual("v7", head["tool_history"][-1]["tool"], "وأثرُ الآلة السابقة يبقى")
        self.assertTrue(self.status(p)["complete"], "لا حكمَ طُرح")
        st = run(refresh_neighbors=True)
        self.assertEqual((1, 1, 1, 1), (st["neighbor_stale"], st["neighbor_refreshed"], st["changed"],
                                        st["new_batches"]))
        rows = {r["claim"]: r for r in av.read_sheet(path)[1] if not r.get("_forge")}
        r5 = rows[p[5]["claim"]]
        self.assertIsNone(r5["_leaf2"], "لا مجاورة")
        self.assertEqual(4, r5["neighbor_was"][-1]["leaf2"])
        self.assertEqual("correct", r5["withdrawn"][-1]["verdict"], "الحكمُ المطروح أثرٌ لا يُمحى")
        self.assertEqual("open", r5["batch_state"])
        for c, r in rows.items():
            if c != p[5]["claim"]:
                self.assertEqual(("correct", before[c]), (r["verdict"], r["_leaf2"]), f"{c} لم يُمسّ")
        self.assertEqual(0, run()["neighbor_stale"])

    def test_v14_refuses_v13_upgrade_without_mutating_any_evidence(self):
        p = pool(8)
        with mock.patch.object(av, "TOOL", "v13"):
            self.census(p)
            self.agent()
            self.census(p)
        root = Path(self.tmp.name)
        before = {str(f.relative_to(root)): f.read_bytes() for f in root.rglob("*") if f.is_file()}
        self.assertTrue(self.status(p)["complete"])
        with self.assertRaisesRegex(SystemExit, "لا تُخلط أحكامُ آلتين"):
            self.census(p)
        after = {str(f.relative_to(root)): f.read_bytes() for f in root.rglob("*") if f.is_file()}
        self.assertEqual(before, after, "لا كتابة للورقة أو الحالات أو الأجوبة أو بصماتها")

    # ── D-156: ما تغيّر عرضُه من المدوّنة يُطرح حكمُه ويُبنى حالةً جديدة — ولا يُطرح غيرُه ──
    def test_a_claim_whose_shown_page_changed_in_the_corpus_loses_only_its_verdict(self):
        p = pool(8)
        self.census(p)
        self.agent()
        self.census(p)
        self.assertTrue(self.status(p)["complete"])
        before = {r["claim"]: r for r in self.rows() if not r.get("_forge")}
        today = [dict(x) for x in p]
        today[3]["page"] = 150                      # رقمُ الصفحة صُحّح في المدوّنة (كـD-154)، والورقةُ هي هي
        today[5]["trust"] = "R2"                    # حقلٌ لا يُعرض: لا يُطرح به حكم
        leaves = {"src:al-mughni": ("arch", {**LEAVES["src:al-mughni"][1], 150: LEAVES["src:al-mughni"][1][103]})}

        def run(**kw):
            return av.census("faraid", provider=self.d, out_dir=self.out, pool=today, leaves_index=leaves,
                             fetch=fetch, titles={}, ar={}, legacy_sheets=[], **kw)

        st = run(dry_run=True)
        self.assertEqual((1, 1, 1), (st["changed"], st["shown_rebuilt"], st["new_batches"]), "التجربةُ الجافّةُ تعدّه")
        self.assertEqual(before, {r["claim"]: r for r in self.rows() if not r.get("_forge")}, "ولا تكتب")
        st = run()
        self.assertEqual((1, 1, 1), (st["changed"], st["shown_rebuilt"], st["new_batches"]))
        rows = {r["claim"]: r for r in self.rows() if not r.get("_forge")}
        r3 = rows[p[3]["claim"]]
        self.assertEqual(150, r3["page"], "الصفُّ على حقول اليوم")
        self.assertEqual(3, r3["_leaf"], "والورقةُ هي هي")
        self.assertEqual({"page": 103}, r3["shown_was"][-1]["fields"], "والقديمُ أثرٌ لا يُمحى")
        self.assertEqual(before[p[3]["claim"]]["_cid"], r3["shown_was"][-1]["cid"])
        self.assertEqual("correct", r3["withdrawn"][-1]["verdict"], "الحكمُ المطروح أثرٌ")
        self.assertEqual(("open", None), (r3["batch_state"], r3["verdict"]))
        self.assertNotEqual(before[p[3]["claim"]]["_cid"], r3["_cid"], "حالةٌ جديدة")
        for c, r in rows.items():
            if c != p[3]["claim"]:
                self.assertEqual(("correct", before[c]["_cid"]), (r["verdict"], r["_cid"]), f"{c} لم يُمسّ")
        self.assertEqual("MUNTAFI", rows[p[5]["claim"]]["statement"].split(": ")[-1])
        self.assertEqual(0, run()["changed"], "ولا يُطرح مرّةً ثانية")

    def test_a_duplicate_scan_page_gets_its_first_leaf_in_a_new_row(self):
        p = pool(8)
        segs = {**LEAVES["src:al-mughni"][1]}
        body = "قال أحمد نصُّ المقتطف رقم 2 " + "وهذا نصٌّ يملأ الصفحة " * 10
        segs[102] = [{"leaf": 9, "text": "رأس " + body}, {"leaf": 2, "text": body}]
        st = av.census("faraid", provider=self.d, out_dir=self.out, pool=p, fetch=fetch, titles={}, ar={},
                       legacy_sheets=[], leaves_index={"src:al-mughni": ("arch", segs)})
        self.assertEqual((0, 1), (st["no_image"], st["dup_leaf"]))
        r = next(r for r in self.rows() if r.get("claim") == p[2]["claim"] and not r.get("_forge"))
        self.assertEqual((2, [9]), (r["_leaf"], r["_leaf_dups"]))

    def test_a_sheet_of_an_unrelated_older_tool_is_still_refused(self):
        p = pool(8)
        self.census(p)
        path = audit.census_path("faraid", self.out)
        head, rows = av.read_sheet(path)
        head["tool"] = "v6"
        av._write(path, head, rows)
        with self.assertRaisesRegex(SystemExit, "بآلةٍ أخرى"):
            self.census(p)


class PromptTest(unittest.TestCase):
    """معرّفُ الحالة في التعداد يُحسب من التعليمة نفسِها التي يرسلها `run` — دالّةٌ واحدة، فلا تفترقان."""

    def test_the_prompt_is_built_by_one_function(self):
        row = pool(1)[0] | {"_leaf": 0, "_leaf2": None}
        seen = {}

        class C:
            def ask(self, prompt, tag="", image=None):
                seen["p"] = prompt
                return {"verdict": "correct", "why": "x"}, "m"
        av._ask(C(), row, "المغني", b"x", {})
        self.assertEqual(av.prompt_for(row, "المغني", {}, False), seen["p"])


if __name__ == "__main__":
    unittest.main()
