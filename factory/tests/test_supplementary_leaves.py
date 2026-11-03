"""الأوراقُ المكمِّلة (D-155): صفحةٌ مطبوعةٌ غائبةٌ من المسح المسجَّل تُعرض صورةً مجاورةً من تصويرٍ للطبعة نفسها.

⛔ لا نداءَ نموذجٍ ولا شبكة. والمكمِّلةُ لا تُغيّر مصدرَ موضعٍ ولا مقتطفَه: صورةٌ مجاورةٌ في التدقيق البصريّ وحده.
"""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import audit
from fiqhlab_factory import audit_visual as av
from fiqhlab_factory import trust

import test_audit_visual as tav
import test_census_recheck as tcr

ROOT = Path(__file__).resolve().parents[2]
KEY = "supp:al-mughni:j7:p123"


class RegistryTest(unittest.TestCase):
    """السجلُّ الملتزم نفسُه: كلُّ صفٍّ كاملٌ وصورتُه ببصمتها، ولا يمسّ المدوّنة."""

    def test_every_entry_is_complete_and_its_image_matches_its_fingerprint(self):
        entries = av.supplements()
        self.assertIn(KEY, entries)
        books = {b["source_id"]: b for b in json.loads((ROOT / "factory" / "books.json").read_text(encoding="utf-8"))["books"]}
        for key, e in entries.items():
            data = (ROOT / e["image"]).read_bytes()
            self.assertEqual(e["image_sha256"], hashlib.sha256(data).hexdigest(), key)
            self.assertEqual(data, av.supplement_image(key))
            self.assertEqual(books[e["source"]]["archive"], e["archive"], "أرشيفُ المسح المسجَّل للمصدر نفسه")
            self.assertTrue(e["image"].startswith("qa/audits/leaves/"), "بنمط مجلّد الأوراق القائم")
        e = entries[KEY]
        self.assertEqual("تصويرُ دار الكتاب العربي عن طبعة المنار", e["edition"])
        self.assertEqual(("src:al-mughni", 7, 123, [126], []), (e["source"], e["volume"], e["page"], e["prev_of"],
                                                              e["next_of"]))
        self.assertEqual(("112370", 123), (e["substitute"]["item"], e["substitute"]["pdf_page"]))
        self.assertTrue(e["substitute"]["file"].endswith("/07_16684.pdf"))
        self.assertIn("أبو الزناد", e["verified"])
        e = entries["supp:al-mughni:j7:p122"]
        self.assertEqual((122, [], [125], 122), (e["page"], e["prev_of"], e["next_of"], e["substitute"]["pdf_page"]))
        self.assertIn("والرواية الثانية", e["verified"])
        ix = av.supp_index(av._leaves())["src:al-mughni"]
        self.assertEqual({"prev": {126: KEY}, "next": {125: "supp:al-mughni:j7:p122"}}, ix,
                         "تُفهرس على أرشيف المسح المسجَّل نفسه")

    def test_the_registry_does_not_touch_any_locus(self):
        """⛔ لا موضعَ ولا مقتطفَ يُشير إلى المكمِّلة صورةً (`supp:`)، ولا يُذكر عنصرُ التصوير إلا في كيان
        المصدر المكمِّل وحده (D-157 نسخ D-155 في هذا وحده): مواضعُه على مصدرِه بمخزنه لا على المكمِّلة."""
        for f in (ROOT / "claims").rglob("*.jsonl"):
            for ln in f.read_text(encoding="utf-8").splitlines():
                self.assertNotIn(av.SUPP_PREFIX, ln, f.name)
                if "112370" in ln:
                    r = json.loads(ln)
                    self.assertEqual(("Source", trust.SUPP_SOURCE), (r.get("entity"), r.get("id")), f.name)


class SuppSourceTest(unittest.TestCase):
    """D-157: تصويرُ دار الكتاب العربي مصدرُ موضعٍ للصفحتين الغائبتين (ج7 ص122 وص123) وحدهما."""

    def setUp(self):
        from fiqhlab_factory.claims import load
        self.c = load(ROOT / "claims")
        self.store = ROOT / "factory" / "store"

    def test_the_real_store_and_loci_pass(self):
        self.assertEqual([], trust.supp_check(self.c))
        src = self.c.entities[trust.SUPP_SOURCE]
        self.assertIn("تصويرُ دار الكتاب العربي عن طبعة المنار", src["edition"], "الطبعةُ موسومةٌ بصدق")
        self.assertIn("ليس مسحَ طبعة المنار المسجَّل نفسَه", src["edition"])
        mughni = self.c.entities["src:al-mughni"]
        self.assertEqual((mughni["license"], mughni["shippable_text"]), (src["license"], src["shippable_text"]))
        segs = trust.load_store(trust.SUPP_SOURCE)
        self.assertTrue(segs)
        self.assertTrue(all(s["transcribed_by"] == "anthropic:claude-agent" for s in segs))
        self.assertEqual({"author", "other_work"}, {s["origin"] for s in segs}, "المتنُ والشرحُ منفصلان")

    def test_same_author_as_al_mughni_for_r2(self):
        """طفرة: لو عُدّ مؤلّفاً ثانياً لرفع قولَ المغني إلى R2 بلا شاهدٍ ثانٍ."""
        self.assertEqual("src:al-mughni", trust.AUTHOR_FAMILY.get(trust.SUPP_SOURCE))
        self.assertEqual(trust.author_of(self.c, "src:al-mughni"), trust.author_of(self.c, trust.SUPP_SOURCE))

    def _with(self, mutate):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            segs = [dict(s) for s in trust.load_store(trust.SUPP_SOURCE)]
            mutate(segs)
            (d / f"{trust.SUPP_SOURCE.split(':', 1)[1]}.jsonl").write_text(
                "".join(json.dumps(s, ensure_ascii=False) + "\n" for s in segs), encoding="utf-8")
            return trust.supp_check(self.c, d)

    def test_a_segment_outside_the_two_pages_or_without_writer_or_image_stops(self):
        self.assertTrue(self._with(lambda s: s[0].update(page=124)))
        self.assertTrue(self._with(lambda s: s[0].update(volume=6)))
        self.assertTrue(self._with(lambda s: s[0].pop("transcribed_by")))
        self.assertTrue(self._with(lambda s: s[0].update(image_sha256="0" * 64)))
        self.assertTrue(self._with(lambda s: s[0].update(supp="supp:none")))

    def test_a_locus_outside_the_two_pages_stops(self):
        loc = next(x for x in self.c.of("Locus") if x["source_id"] == trust.SUPP_SOURCE)
        loc = dict(loc, page=124)
        self.c.entities[loc["id"]] = loc
        self.c.types[loc["id"]] = "Locus"
        self.assertTrue(any("D-157" in e for e in trust.supp_check(self.c)))

    def test_an_incomplete_or_duplicate_entry_stops_the_tool(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "s.json"
            good = av.supplements()[KEY]
            for bad in ({**good, "reason": ""}, {**good, "image_sha256": None}, {**good, "id": "x:1"},
                        {**good, "prev_of": [], "next_of": []},
                        {**good, "substitute": {**good["substitute"], "item": ""}}):
                p.write_text(json.dumps({"leaves": [bad]}, ensure_ascii=False), encoding="utf-8")
                with self.assertRaises(SystemExit):
                    av.supplements(p)
            p.write_text(json.dumps({"leaves": [good, good]}, ensure_ascii=False), encoding="utf-8")
            with self.assertRaises(SystemExit):
                av.supplements(p)


def _registry(tmp: Path, archive: str, prev_of: list, key: str = "supp:t:1", data: bytes = b"SUPPIMG") -> Path:
    img = tmp / "qa" / "audits" / "leaves" / "supp-t" / "1.jpg"
    img.parent.mkdir(parents=True, exist_ok=True)
    img.write_bytes(data)
    reg = tmp / "supplementary_leaves.json"
    reg.write_text(json.dumps({"leaves": [{
        "id": key, "source": "src:al-mughni", "archive": archive, "volume": 7, "page": 123, "prev_of": prev_of,
        "next_of": [], "edition": "تصويرُ دار الكتاب العربي عن طبعة المنار",
        "substitute": {"item": "112370", "file": "x/07_16684.pdf", "pdf_page": 123},
        "image": "qa/audits/leaves/supp-t/1.jpg", "image_sha256": hashlib.sha256(data).hexdigest(),
        "reason": "سبب", "verified": "نُظر فيها"}]}, ensure_ascii=False), encoding="utf-8")
    return reg


class SuppNeighborTest(unittest.TestCase):
    B122 = tav.NeighborPageTest.B122

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        t = Path(self.tmp.name)
        self.p = [mock.patch.object(av, "SUPPLEMENTS", _registry(t, "arch", [126])),
                  mock.patch.object(av, "SUPP_ROOT", t)]
        for x in self.p:
            x.start()
        self.by_page = tav.NeighborPageTest.b122(tav.NeighborPageTest())

    def tearDown(self):
        for x in self.p:
            x.stop()
        self.tmp.cleanup()

    def test_b122_the_missing_previous_page_is_shown_from_the_supplement(self):
        segs, known, texts = self.by_page[122], set(range(125, 130)), av._author_texts(self.by_page)
        ix = av.supp_index({"src:al-mughni": ("arch", self.by_page)})
        self.assertEqual({"prev": {126: "supp:t:1"}, "next": {}}, ix["src:al-mughni"])
        self.assertIsNone(av.neighbor_leaf(segs, 126, self.B122, "الشافعي", known, texts),
                          "بلا المكمِّلة (v8): لا مجاورة حول المسح المكرَّر")
        self.assertEqual("supp:t:1", av.neighbor_leaf(segs, 126, self.B122, "الشافعي", known, texts,
                                                      ix["src:al-mughni"]),
                         "والسابقةُ الحقيقيّة الغائبة من المسح تُعرض من المكمِّلة")
        self.assertIsNone(av.neighbor_leaf(self.by_page[124], 128, self.B122, "الشافعي", known, texts,
                                           ix["src:al-mughni"]), "128 لم تُسجَّل لها مكمِّلة فلا تُمسّ")
        mid = tav.NeighborPageTest.BODY + self.B122 + " " + tav.NeighborPageTest.BODY
        self.assertIsNone(av.neighbor_leaf([{"leaf": 126, "text": mid}], 126, self.B122, "الشافعي", known, None,
                                           ix["src:al-mughni"]), "موضعٌ في وسط الورقة لا مجاورةَ له أصلاً")

    def test_a_supplement_of_another_archive_is_not_indexed(self):
        self.assertEqual({}, av.supp_index({"src:al-mughni": ("other-scan", self.by_page)}))

    def test_the_image_is_read_only_when_it_matches_its_fingerprint(self):
        self.assertEqual(b"SUPPIMG", av._fetch_neighbor(lambda a, lf: 1 / 0, "arch", "supp:t:1"))
        self.assertEqual(b"IMG5", av._fetch_neighbor(lambda a, lf: f"IMG{lf}".encode(), "arch", 5))
        (Path(self.tmp.name) / "qa/audits/leaves/supp-t/1.jpg").write_bytes(b"tampered")
        with self.assertRaises(FileNotFoundError):
            av.supplement_image("supp:t:1")
        with self.assertRaises(FileNotFoundError):
            av.supplement_image("supp:none")

    def test_the_prompt_line_is_the_same_as_a_scan_neighbor(self):
        """⛔ العمى: سطرُ الصورة الثانية حرفاً كمجاورة المسح، فلا تُعرف المكمِّلةُ من التعليمة."""
        self.assertEqual(av._neighbor_note({"_leaf": 126, "_leaf2": 125}),
                         av._neighbor_note({"_leaf": 126, "_leaf2": "supp:t:1"}))

    def test_no_forgery_is_made_from_a_row_whose_neighbor_is_a_supplement(self):
        """نصُّ المكمِّلة ليس في المخزن فلا يُضمن غيابُ العلَم المزوَّر عنها (D-134) ⇐ لا تُصنع منها مزوّرة."""
        import random
        real = {"a": {"masala": "m1", "_leaf2": None}, "b": {"masala": "m2", "_leaf2": "supp:t:1"}}
        self.assertIsNone(av._forgery_for(["a"], real, ["a", "b"], random.Random(1), 0, set(), [], {}))


class SuppSourceImageTest(unittest.TestCase):
    """D-158 §٢: دعاوى المصدر المكمِّل (‏`src:al-mughni-supp`) تُعرض صورتُها من السجلّ ببصمتها، ومجاورتُها من السجلّ."""
    HANAFI = "claim:e97d6ae40a6e10e5"
    P122, P123 = "supp:al-mughni:j7:p122", KEY

    def setUp(self):
        from fiqhlab_factory.claims import load
        self.c = load(ROOT / "claims")
        self.leaves = av._leaves()

    def row(self, cid: str) -> dict:
        k = self.c.entities[cid]
        L, q = self.c.entities[k["locus_ids"][0]], self.c.entities[k["subject_ref"]]
        r = {"claim": cid, "source": L["source_id"], "page": L["page"], "excerpt": L["excerpt"],
             "holder": q.get("holder"), "madhhab": q.get("madhhab"), "statement": k["statement"], "question": "س"}
        known = {s: av._known(bp) for s, (_, bp) in self.leaves.items()}
        body = {s: av._author_texts(bp) for s, (_, bp) in self.leaves.items()}
        return av._census_row(r, self.leaves, known, body, av.supp_index(self.leaves))

    def test_the_supp_source_is_indexed_by_its_registry_rows(self):
        archive, by_page = self.leaves[trust.SUPP_SOURCE]
        self.assertEqual(self.leaves["src:al-mughni"][0], archive, "أرشيفُ المسح الذي تكمّله: منه تُجلب مجاورتُه")
        self.assertEqual({122: {self.P122}}, {p: {s["leaf"] for s in v} for p, v in by_page.items()})
        self.assertEqual(av.supp_index({"src:al-mughni": self.leaves["src:al-mughni"]}), av.supp_index(self.leaves),
                         "ولا يمسّ فهرسَ المكمِّلات مجاورةً لبنود المسح")

    def test_b118_hanafi_claim_gets_its_page_and_the_real_previous_page(self):
        """ص122: الصورةُ المكمِّلة نفسُها، والسابقةُ الورقة 125 (= ص121 من المسح المسجَّل) — آخرُها «ففيه روايتان…»."""
        r = self.row(self.HANAFI)
        self.assertEqual((self.P122, 125), (r["_leaf"], r["_leaf2"]))
        cid, imgs, prompt = av._case_of(r, self.leaves, {}, {}, lambda a, lf: av.fetch_leaf(a, lf, network=False))
        self.assertIsNotNone(cid, prompt)
        self.assertEqual(av.supplement_image(self.P122), imgs[0])
        self.assertEqual((ROOT / "qa/audits/leaves/al-mughni/125.jpg").read_bytes(), imgs[1])
        self.assertIn("السابقةُ لها", prompt)

    def test_registry_neighbors_of_a_supp_page(self):
        self.assertEqual(125, av.supp_neighbor(self.P122, "prev"))
        self.assertEqual(self.P123, av.supp_neighbor(self.P122, "next"))
        self.assertEqual(self.P122, av.supp_neighbor(self.P123, "prev"))
        self.assertEqual(126, av.supp_neighbor(self.P123, "next"))
        self.assertIsNone(av.supp_neighbor("supp:none", "prev"))
        note = av._neighbor_note
        self.assertEqual(note({"_leaf": 126, "_leaf2": 125}), note({"_leaf": self.P122, "_leaf2": 125}))
        self.assertEqual(note({"_leaf": 126, "_leaf2": 125}), note({"_leaf": self.P123, "_leaf2": self.P122}))
        self.assertEqual(note({"_leaf": 125, "_leaf2": 126}), note({"_leaf": self.P122, "_leaf2": self.P123}))
        self.assertEqual(note({"_leaf": 125, "_leaf2": 126}), note({"_leaf": self.P123, "_leaf2": 126}))

    def test_no_leaves_to_fetch_and_no_forgery_from_a_supp_page(self):
        import random
        real = {"a": {"masala": "m1", "_leaf": 5, "_leaf2": None}, "b": {"masala": "m2", "_leaf": self.P122}}
        self.assertIsNone(av._forgery_for(["a"], real, ["a", "b"], random.Random(1), 0, set(), [], {}))
        r = self.row(self.HANAFI)
        need = av.leaves_needed("faraid", pool=[r], leaves=self.leaves)
        self.assertEqual([125], [x["leaf"] for x in need], "المكمِّلةُ مودَعةٌ لا تُجلب؛ والمجاورةُ من المسح")

    def test_v14_does_not_automatically_reinterpret_previous_census_versions(self):
        self.assertEqual("v14", av.TOOL)
        self.assertEqual((), av.TOOL_COMPAT)
        for version in ("v11", "v12", "v13", "v14", "v99"):
            head = {"tool": version, "forgery": av.FORGERY, "auditor": av.AUDITOR}
            before = json.dumps(head, sort_keys=True)
            with self.subTest(version=version):
                self.assertEqual(version == "v14", av._census_machine(head))
                self.assertEqual(before, json.dumps(head, sort_keys=True))
        # التوافق القديم يظل موثقًا كحد تاريخي، لا مسارًا حاليًا لإعادة تفسير أحكامه.
        with mock.patch.object(av, "TOOL", "v13"), mock.patch.object(av, "TOOL_COMPAT", ("v11", "v12")):
            for version in ("v11", "v12", "v13"):
                self.assertTrue(av._census_machine({"tool": version, "forgery": av.FORGERY, "auditor": av.AUDITOR}))


class SuppRecheckTest(unittest.TestCase):
    """`census-recheck --refresh-neighbors`: دعوى حُكم فيها بلا المجاورة الحقيقيّة تُراجع على الحالة الجديدة."""

    setUp_base = tcr.RecheckTest.setUp
    tearDown_base = tcr.RecheckTest.tearDown
    census = tcr.RecheckTest.census
    rows = tcr.RecheckTest.rows
    row = tcr.RecheckTest.row
    ledger = tcr.RecheckTest.ledger
    census_agent = tcr.RecheckTest.census_agent
    agent = tcr.RecheckTest.agent
    status = tcr.RecheckTest.status

    def setUp(self):
        self.setUp_base()
        t = Path(self.tmp.name)
        self.patches = [mock.patch.object(av, "SUPPLEMENTS", _registry(t, "arch", [3])),
                        mock.patch.object(av, "SUPP_ROOT", t)]
        for x in self.patches:
            x.start()

    def tearDown(self):
        for x in self.patches:
            x.stop()
        self.tearDown_base()

    def recheck(self, claims=(), refresh=False, reason="ص123 الغائبة سُجّلت مكمِّلة"):
        from test_census import LEAVES, fetch
        return av.census_recheck("faraid", list(claims), reason, [], provider=self.d, out_dir=self.out,
                                 pool=self.live, leaves_index=LEAVES, fetch=fetch, titles={}, ar={},
                                 rank=False, refresh_neighbors=refresh)

    def test_the_recheck_is_opened_on_the_new_case_and_accepted_by_two_agreeing_rounds(self):
        before = self.row(self.target)
        self.assertEqual(2, before["_leaf2"], "مجاورةُ المسح التي حُكم بها")
        st = self.recheck([self.target], refresh=True)
        self.assertEqual((1, 2), (st["opened"], st["new_batches"]))
        r = self.row(self.target)
        rq = r["rechecks"][-1]
        self.assertEqual("supp:t:1", r["_leaf2"])
        self.assertNotEqual(before["_cid"], r["_cid"], "حالةٌ جديدة: الصورةُ الثانية تغيّرت")
        self.assertEqual({"was": 2, "now": "supp:t:1", "cid_was": before["_cid"], "tool": av.TOOL}, rq["neighbor"])
        self.assertEqual(before["_cid"], rq["prior"]["_cid"], "والحكمُ الأوّل بحالته")
        self.assertEqual("wrong", r["verdict"], "لا يُطرح الحكمُ الأوّل حتى الحسم")
        self.assertEqual({r["_cid"]}, {m["_cid"] for m in self.ledger() if m["role"] == "target"})
        # الحالةُ المكتوبة للمزوّد صورتاها: الورقةُ ثم المكمِّلة
        from fiqhlab_factory.file_provider import case_id
        from test_census import LEAVES, fetch
        cid, imgs, prompt = av._case_of(r, LEAVES, {}, {}, fetch)
        self.assertEqual((r["_cid"], [b"IMG3", b"SUPPIMG"]), (cid, imgs))
        self.assertEqual(cid, case_id(prompt, imgs))
        self.agent({"r001": "correct", "r002": "correct"})
        st = self.recheck()
        self.assertEqual(1, st["accepted"])
        r = self.row(self.target)
        self.assertEqual(("correct", "recheck", "supp:t:1"), (r["verdict"], r["batch_state"], r["_leaf2"]))
        self.assertTrue(audit._recheck_ok(r))
        # والتعدادُ يأخذه بحكم المراجعة نفسه: الحالةُ لم تتغيّر، والمجاورةُ هي التي تختارها الآلة
        st = self.census()
        self.assertEqual((0, 0), (st["changed"], st["neighbor_stale"]))

    def test_a_rejected_recheck_restores_the_old_neighbor_and_case(self):
        before = self.row(self.target)
        self.recheck([self.target], refresh=True)
        self.agent({"r001": "correct", "r002": "wrong"})
        self.assertEqual(1, self.recheck()["rejected"])
        r = self.row(self.target)
        self.assertEqual(("wrong", 2, before["_cid"]), (r["verdict"], r["_leaf2"], r["_cid"]),
                         "الحكمُ الأوّل باقٍ على الحالة التي رآها مدقّقُه")
        self.assertTrue(r["rechecks"][-1]["neighbor"]["reverted"])

    def test_the_new_case_shows_todays_page_and_a_rejection_restores_the_old_one(self):
        """D-154: صفُّ التعداد يحمل رقمَ الصفحة الذي عُرض يومَ الحكم؛ والحالةُ الجديدة برقم الموضع اليوم."""
        path = audit.census_path("faraid", self.out)
        head, rows = av.read_sheet(path)
        for r in rows:
            if r.get("claim") == self.target and not r.get("_forge"):
                r["page"] = 999   # رقمٌ قديمٌ لا يحمل الورقةَ في المخزن
        av._write(path, head, rows)
        with mock.patch.object(av, "_locus_page", return_value=103):
            self.recheck([self.target], refresh=True)
        r = self.row(self.target)
        self.assertEqual((103, "supp:t:1"), (r["page"], r["_leaf2"]))
        self.assertEqual((999, 103), (r["rechecks"][-1]["neighbor"]["page_was"], r["rechecks"][-1]["neighbor"]["page_now"]))
        self.agent({"r001": "correct", "r002": "wrong"})
        self.recheck()
        r = self.row(self.target)
        self.assertEqual((999, 2), (r["page"], r["_leaf2"]), "الرفضُ يعيد الحالةَ التي حُكم فيها كلَّها")

    def test_refresh_needs_named_claims_and_a_changed_neighbor(self):
        with self.assertRaises(SystemExit):
            self.recheck([], refresh=True)
        other = self.p[5]["claim"]
        with self.assertRaisesRegex(SystemExit, "لا حاجةَ"):
            self.recheck([other], refresh=True)
        self.assertFalse(self.row(other).get("rechecks"), "لا يُفتح شيءٌ ولا يُكتب")


if __name__ == "__main__":
    unittest.main()
