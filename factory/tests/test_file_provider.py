"""المزوّدُ الملفّيّ والمدقّقُ من عائلة `claude` (D-108): بلا شبكةٍ، والحالةُ المنتظرة ليست حكماً.

⛔ لا نداءَ نموذجٍ هنا ولا شبكة: «الوكيل» في هذه الاختبارات ملفُّ أحكامٍ يُكتب باليد.
"""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import adjudicate as adj
from fiqhlab_factory import audit_visual as av
from fiqhlab_factory import file_provider as fp
from fiqhlab_factory import llm

from test_audit_visual import pool


def client(d: Path) -> llm.Client:
    with mock.patch.dict(os.environ, {"FIQHLAB_FILE_PROVIDER": str(d)}, clear=True):
        return llm.Client(av.AUDITOR)


class FileProviderTest(unittest.TestCase):
    def setUp(self):
        self.usage = mock.patch.object(llm, "USAGE", Path(os.devnull))
        self.usage.start()

    def tearDown(self):
        self.usage.stop()

    def test_without_the_variable_it_is_skipped_like_a_provider_without_keys(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual([], llm.provider_keys("file"))
            with self.assertRaises(llm.Exhausted):
                llm.Client(av.AUDITOR)

    def test_a_folder_with_a_space_is_one_key(self):
        with mock.patch.dict(os.environ, {"FIQHLAB_FILE_PROVIDER": "/tmp/a b"}, clear=True):
            self.assertEqual(["/tmp/a b"], llm.provider_keys("file"))

    def test_the_file_provider_never_opens_the_network(self):
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.object(llm.urllib.request, "urlopen", side_effect=AssertionError("شبكة!")):
            with self.assertRaises(llm.Pending):
                client(Path(tmp)).ask('أعد JSON: {"verdict": "correct|wrong|unclear"}', image=b"IMG")

    def test_an_unanswered_case_is_written_once_with_its_image_and_is_pending(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            c = client(d)
            prompt = 'سؤال {"verdict": "correct|wrong|unclear", "why": "…"}'
            for _ in range(2):
                with self.assertRaises(llm.Pending):
                    c.ask(prompt, image=b"IMG")
            rows = fp._rows(d / "cases.jsonl")
            self.assertEqual(1, len(rows), "لا تكرارَ للحالة نفسها")
            cid = fp.case_id(prompt, b"IMG")
            self.assertEqual(cid, rows[0]["id"])
            self.assertEqual(16, len(cid))
            self.assertEqual(["correct", "wrong", "unclear"], rows[0]["allowed"])
            self.assertEqual(b"IMG", (d / "img" / f"{cid}.jpg").read_bytes())
            self.assertFalse((d / "verdicts.jsonl").exists(), "الانتظارُ لا يكتب حكماً")

    def test_a_second_image_is_its_own_case_and_travels_with_its_batch(self):
        """الصفحةُ والمجاورة (D-128): بصمتا الصورتين في المعرّف، والثانيةُ تُكتب وتُصدَّر بجوار الأولى."""
        self.assertEqual(fp.case_id("س", b"A"), fp.case_id("س", [b"A"]), "الصورةُ الواحدة بمعرّفها القديم")
        self.assertNotEqual(fp.case_id("س", [b"A", b"B"]), fp.case_id("س", b"A"))
        self.assertNotEqual(fp.case_id("س", [b"A", b"B"]), fp.case_id("س", [b"B", b"A"]))
        prompt = 'أعد JSON: {"verdict": "correct|wrong|unclear"}'
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            with mock.patch.dict(os.environ, {"FIQHLAB_FILE_PROVIDER": str(d)}, clear=True):
                with self.assertRaises(llm.Pending):
                    client(d).ask(prompt, image=[b"PAGE", b"NEXT"])
            (row,) = fp._rows(d / "cases.jsonl")
            self.assertEqual(fp.case_id(prompt, [b"PAGE", b"NEXT"]), row["id"])
            self.assertEqual(b"PAGE", (d / row["image"]).read_bytes())
            self.assertEqual(b"NEXT", (d / row["image2"]).read_bytes())
            (b,) = fp.export(d)
            (it,) = json.loads((b / "cases.json").read_text(encoding="utf-8"))["cases"]
            self.assertEqual(b"NEXT", (b / it["image2"]).read_bytes(), "الصورتان في مجلّد الدفعة")
            (d / row["image2"]).unlink()
            self.assertEqual([], fp.export(d), "⛔ لا تُعرض حالةٌ بنصف صورها")

    def test_the_image_fingerprint_is_part_of_the_case(self):
        self.assertNotEqual(fp.case_id("س", b"A"), fp.case_id("س", b"B"))
        self.assertNotEqual(fp.case_id("س", b"A"), fp.case_id("س"))

    def test_pending_is_neither_exhaustion_nor_a_swallowed_error(self):
        self.assertFalse(issubclass(llm.Pending, llm.Exhausted))
        self.assertFalse(issubclass(llm.Pending, (ValueError, OSError, KeyError)))

    def test_export_then_import_then_the_same_question_is_answered(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            c = client(d)
            img_prompts = [f'بند {i} {{"verdict": "correct|wrong|unclear"}}' for i in range(12)]
            txt_prompts = [f'نص {i} {{"verdict": "accept|reject|abstain"}}' for i in range(13)]
            for p in img_prompts:
                with self.assertRaises(llm.Pending):
                    c.ask(p, image=p.encode())
            for p in txt_prompts:
                with self.assertRaises(llm.Pending):
                    c.ask(p)
            batches = fp.export(d)
            total = 0
            for b in batches:
                items = json.loads((b / "cases.json").read_text(encoding="utf-8"))["cases"]
                total += len(items)
                kinds = {"image" in it for it in items}
                self.assertEqual(1, len(kinds), "لا تُخلط الصورُ بالنصوص في دفعة")
                if kinds == {True}:
                    self.assertTrue(1 <= len(items) <= 6)
                    for it in items:
                        self.assertTrue((b / it["image"]).exists(), "الصورةُ بجوار ملفّ دفعتها")
                else:
                    self.assertTrue(1 <= len(items) <= 12)
            self.assertEqual(25, total)

            ids = [fp.case_id(p, p.encode()) for p in img_prompts]
            tids = [fp.case_id(p) for p in txt_prompts]
            answers = [{"id": ids[0], "verdict": "wrong", "why": "القائل غيره في الصورة"},
                       {"id": tids[0], "verdict": "reject", "why": "لا يدل"},
                       {"id": "0" * 16, "verdict": "correct", "why": "معرّف مخترع"},
                       {"id": ids[1], "verdict": "accept", "why": "حكمٌ من غير قيم حالته"},
                       {"id": ids[2], "verdict": "correct", "why": "   "},
                       "ليس كائناً"]
            f = d / "answers.json"
            f.write_text("```json\n" + json.dumps(answers, ensure_ascii=False) + "\n```", encoding="utf-8")
            st = fp.import_(d, [f])
            self.assertEqual(2, st["accepted"])
            self.assertEqual(4, st["rejected"])
            log = fp._rows(d / "imports.jsonl")
            self.assertEqual(64, len(log[0]["sha256"]), "بصمةُ ملفّ الأحكام تُسجَّل")
            # الاستيرادُ مرّةً ثانيةً لا يكتب فوق الحكم الأول
            self.assertEqual(2, fp.import_(d, [f])["duplicate"])

            got, model = c.ask(img_prompts[0], image=img_prompts[0].encode())
            self.assertEqual("wrong", got["verdict"])
            self.assertEqual("file:claude-session", model)
            with self.assertRaises(llm.Pending):
                c.ask(img_prompts[1], image=img_prompts[1].encode())   # المرفوضُ يبقى منتظراً
            self.assertEqual(23, sum(len(json.loads((b / "cases.json").read_text(encoding="utf-8"))["cases"])
                                     for b in fp.export(d)), "المحكومُ لا يُعاد تصديره")


class AuditWithFileProviderTest(unittest.TestCase):
    """الدورةُ كاملة على ورقةٍ حقيقيّة البنية: تشغيلٌ ← تصديرٌ ← استيرادٌ ← إكمال."""

    def test_pending_rows_are_not_counted_then_imported_verdicts_complete_the_sheet(self):
        leaves = {"src:al-mughni": ("arch", {100 + i: [{"leaf": i, "text": f"نصُّ المقتطف رقم {i}"}]
                                             for i in range(120)})}
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.object(llm, "USAGE", Path(os.devnull)):
            d = Path(tmp) / "fp"
            sheet = av.sample("faraid", seed=1, out_dir=Path(tmp), pool=pool(), leaves_index=leaves)
            fetch = lambda a, lf: f"IMG{lf}".encode()  # noqa: E731
            st = av.run(sheet, client=client(d), fetch=fetch, leaves=leaves, titles={}, ar={})
            _, rows = av.read_sheet(sheet)
            self.assertEqual(len(rows), st["pending"])
            self.assertEqual(0, st["correct"] + st["wrong"] + st["unclear"], "⛔ المنتظرُ ليس حكماً")
            self.assertTrue(all(r.get("verdict") is None for r in rows))
            self.assertFalse(av.report(sheet, log=False)["pass"])

            # ⛔ عمى المزوّرات: الحالاتُ لا تحمل وسمَ التزوير ولا معرّفَ الدعوى
            text = (d / "cases.jsonl").read_text(encoding="utf-8")
            self.assertNotIn("_forge", text)
            self.assertNotIn("claim:", text)
            for r in fp._rows(d / "cases.jsonl"):
                self.assertLessEqual(set(r), {"id", "kind", "allowed", "prompt", "image", "image2"})

            # «الوكيل»: يرى الصورةَ فيحكم — والمحاكاةُ هنا تعرف المزوّرة من الورقة لا من الحالة
            forged = {r["_leaf"] for r in rows if r.get("_forge")}
            answers = []
            for b in fp.export(d):
                for it in json.loads((b / "cases.json").read_text(encoding="utf-8"))["cases"]:
                    leaf = int((b / it["image"]).read_bytes()[3:])
                    answers.append({"id": it["id"], "verdict": "wrong" if leaf in forged else "correct",
                                    "why": "قُرئت الصورة"})
            f = Path(tmp) / "answers.json"
            f.write_text(json.dumps(answers, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(len(rows), fp.import_(d, [f])["accepted"])

            st2 = av.run(sheet, client=client(d), fetch=fetch, leaves=leaves, titles={}, ar={})
            self.assertEqual(0, st2["pending"])
            _, rows2 = av.read_sheet(sheet)
            self.assertTrue(all(r["by"] == "machine:file:claude-session" for r in rows2))
            res = av.report(sheet, log=False)
            self.assertTrue(res["pass"], res["reasons"])
            self.assertEqual(res["forged"], res["forged_caught"])


class FamilyGuardTest(unittest.TestCase):
    def test_claude_is_its_own_family(self):
        self.assertEqual("claude", llm.model_family("file:claude-session"))
        self.assertEqual(("file", "claude-session"), llm.split_model("file:claude-session"))

    def test_the_auditor_shares_no_family_with_any_other_role(self):
        others = {llm.model_family(m) for m in
                  llm.EXTRACTOR + llm.VERIFIER + adj.ARBITER + adj.ARBITER_FALLBACK}
        self.assertEqual({"claude"}, {llm.model_family(m) for m in av.AUDITOR})
        self.assertNotIn("claude", others)

    def test_claude_is_refused_as_arbiter(self):
        """⛔ لا يجوز أن يحكم Claude ثم يدقّق: يشهد على نفسه."""
        for where in ("ARBITER", "ARBITER_FALLBACK"):
            with self.subTest(where=where), \
                 mock.patch.object(adj, where, getattr(adj, where) + ["file:claude-session"]), \
                 mock.patch.object(adj, "Client") as c:
                with self.assertRaisesRegex(RuntimeError, "ليس من عائلة ثالثة"):
                    adj._arbiter_client()
                c.assert_not_called()

    def test_an_arbiter_family_is_refused_as_auditor(self):
        for m in adj.ARBITER + adj.ARBITER_FALLBACK:
            with self.subTest(model=m), mock.patch.object(av, "AUDITOR", [m]), \
                 mock.patch.object(av, "Client") as c:
                with self.assertRaisesRegex(RuntimeError, "ليس عائلةً رابعة"):
                    av._auditor_client()
                c.assert_not_called()

    def test_the_github_arbiters_are_three_distinct_families(self):
        gh = [m for m in adj.ARBITER if m.startswith("github:")]
        fams = {llm.model_family(m) for m in gh}
        self.assertEqual(3, len(gh))
        self.assertEqual(3, len(fams))
        self.assertFalse(fams & {"gemini", "gemma", "claude"})
        self.assertEqual(adj.ARBITER[:3], gh, "GitHub Models أوّلاً")

    def test_no_specific_claude_model_id_is_written_in_the_factory(self):
        import re
        pkg = Path(llm.__file__).resolve().parent
        hits = [f"{f.name}: {m}" for f in pkg.glob("*.py")
                for m in re.findall(r"claude-(?:opus|sonnet|haiku|fable|[0-9])[\w.\-]*", f.read_text(encoding="utf-8"))]
        self.assertEqual([], hits)


class LeavesTest(unittest.TestCase):
    ARCH = "9-1341-1348/‏المغني 7 - ابن قدامة - مطبعة المنار؛ 1341-1348.pdf"

    def test_a_leaf_lives_under_its_store_slug(self):
        p = av.leaf_path(self.ARCH, 42, base=Path("/b"))
        self.assertEqual(Path("/b/al-mughni/42.jpg"), p)
        self.assertEqual("42.jpg", av.leaf_path("مجهول/ملف", 42, base=Path("/b")).name)

    def test_the_local_leaf_is_read_without_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = av.leaf_path(self.ARCH, 7, base=Path(tmp))
            p.parent.mkdir(parents=True)
            p.write_bytes(b"LOCAL")
            with mock.patch("fiqhlab_factory.ocr_gemini.page_image", side_effect=AssertionError("شبكة!")):
                self.assertEqual(b"LOCAL", av.fetch_leaf(self.ARCH, 7, base=Path(tmp)))

    def test_with_the_file_provider_a_missing_leaf_is_no_image_not_a_download(self):
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.dict(os.environ, {"FIQHLAB_FILE_PROVIDER": tmp}), \
             mock.patch("fiqhlab_factory.ocr_gemini.page_image", side_effect=AssertionError("شبكة!")):
            with self.assertRaises(FileNotFoundError):
                av.fetch_leaf(self.ARCH, 7, base=Path(tmp))

    def test_a_missing_leaf_in_run_is_no_image_and_never_correct(self):
        leaves = {"src:al-mughni": ("arch", {100 + i: [{"leaf": i, "text": f"نصُّ المقتطف رقم {i}"}]
                                             for i in range(120)})}

        def missing(a, lf):
            raise FileNotFoundError("غائبة")

        with tempfile.TemporaryDirectory() as tmp:
            sheet = av.sample("faraid", seed=1, out_dir=Path(tmp), pool=pool(), leaves_index=leaves)
            st = av.run(sheet, client=object(), fetch=missing, leaves=leaves, titles={}, ar={})
            self.assertEqual(0, st["correct"])
            self.assertGreater(st["no_image"], 0)
            self.assertFalse(av.report(sheet, log=False)["pass"])

    def test_needed_leaves_are_deduplicated_and_fetch_skips_what_exists(self):
        leaves = {"src:al-mughni": (self.ARCH, {100 + i: [{"leaf": i // 2, "text": f"نصُّ المقتطف رقم {i}"}]
                                                for i in range(20)})}
        with tempfile.TemporaryDirectory() as tmp:
            need = av.leaves_needed("faraid", pool=pool(20), leaves=leaves, base=Path(tmp))
            self.assertEqual(10, len(need))
            self.assertEqual(20, sum(x["claims"] for x in need))
            need[0]["path"].parent.mkdir(parents=True)
            need[0]["path"].write_bytes(b"HAVE")
            calls = []

            def fetch(a, lf):
                calls.append(lf)
                if lf == 9:
                    raise RuntimeError("تعذّر")
                return b"X"

            with mock.patch.object(av, "shrink", lambda b: b):
                st = av.fetch_leaves("faraid", need=need, fetch=fetch, deadline=0)
            self.assertEqual(1, st["had"])
            self.assertEqual(8, st["fetched"])
            self.assertEqual(1, st["failed"])
            self.assertNotIn(need[0]["leaf"], calls, "الموجودُ لا يُجلب ثانية")
            self.assertEqual(b"HAVE", need[0]["path"].read_bytes())
            self.assertEqual([], list(Path(tmp).rglob("*.part")), "لا تبقى ورقةٌ نصفُ مكتوبة")


class AuditorChangeTest(unittest.TestCase):
    def test_a_changed_auditor_draws_a_new_sheet_even_with_the_same_tool(self):
        """⛔ أحكامُ مدقّقٍ آخر لا تُنسب إلى الحاضر ولا تُخلط به — والورقةُ القديمة لا تُمسّ (D-128)."""
        p = pool(120)
        with tempfile.TemporaryDirectory() as tmp, \
             mock.patch.object(av.audit, "items", lambda pack, **kw: p), \
             mock.patch.object(av, "_queue_pending", lambda pack: 0), \
             mock.patch.object(av, "run", lambda sheet, limit=0: None), \
             mock.patch.object(av, "report", lambda sheet, **kw: {"pass": False, "sheet": sheet.name}):
            av.cycle("faraid", out_dir=Path(tmp))
            sheet = next(Path(tmp).glob("faraid.v*.jsonl"))
            head, rows = av.read_sheet(sheet)
            for r in rows[:5]:
                r["verdict"], r["by"] = "correct", "machine:groq:qwen/qwen3.8-27b"
            head["auditor"] = ["groq:qwen/qwen3.8-27b"]   # البصمةُ نفسُها والمدقّقُ غيرُه
            av._write(sheet, head, rows)
            frozen = sheet.read_bytes()
            res = av.cycle("faraid", out_dir=Path(tmp))
            self.assertNotEqual(sheet.name, res["sheet"])
            self.assertEqual(frozen, sheet.read_bytes())
            head2, rows2 = av.read_sheet(Path(tmp) / res["sheet"])
            self.assertEqual(av.AUDITOR, head2["auditor"])
            self.assertEqual(0, sum(1 for r in rows2 if r.get("verdict")))


if __name__ == "__main__":
    unittest.main()
