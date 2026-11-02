"""D-274: نصُّ «دلائل» إلى المخزن لكتابٍ مسجَّلٍ وحده، ووسيطُه النصّيّ في التعداد بشروط ملحق P-018 (ب).

⛔ وأوّلُ ما يُحرس أنّ ما سواه لا يتغيّر: مقاطعُ المخزن الأخرى بايتاً بايتاً، وبندُ تعدادٍ من كتابٍ غيرِ مسجَّل طريقُه
الصورةُ كما كان، وزكاةُ «بداية المجتهد» لا تُستخرج بعائلة الجلسة.
"""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import audit, audit_visual as av, dalail_store as ds, extract, session_extract

SEP_PAGE = ("قَالَ - رَحِمَهُ اللَّهُ -: (وَفِي خَمْسٍ مِنْ الْإِبِلِ شَاةٌ) لِقَوْلِهِ تَعَالَى {وَآتُوا الزَّكَاةَ} [البقرة: ٤٣] "
            "وَعِنْدَ الشَّافِعِيِّ لَا يَجِبُ فِي الْمَعْلُوفَةِ\r[بَابُ صَدَقَةِ الْبَقَرِ]\rوَقَالَ أَبُو حَنِيفَةَ يَجِبُ\rــ \r"
            "[حاشية الشِّلْبِيِّ]\r(قَوْلُهُ: شَاةٌ) أَيْ وَاحِدَةٌ قَالَهُ الْكَمَالُ\r. . . . . . .")
GOOD = {
    "key": "t-zakat", "decision": "D-274", "source_id": "src:tabyin-al-haqaiq", "book_id": 23023, "vol": 1,
    "part": "1", "kitab": "كتاب الزكاة", "pages": [10, 11], "page_id_offset": 0,
    "edition": {"card": "بولاق [ترقيم الكتاب موافق للمطبوع]", "registry": "SRC-006", "numbered_as_print": True},
    "numbering": {"measured": "x.jsonl", "n": 12, "matched": 12},
    "hashiya": {"separator": "ــ", "label": "حاشية الشِّلْبِيِّ", "origin": "other_work"},
}


def raw(pages: dict[int, str], part: str = "1", cut: int | None = None) -> dict:
    """ردُّ `get_pages` بشكله؛ و`cut` يقسم النصَّ قطعتين بإزاحتيهما كما يردّه الموصل."""
    out = []
    for pid, text in pages.items():
        chunks = [(0, text)] if cut is None else [(0, text[:cut]), (cut, text[cut:])]
        for start, t in chunks:
            out.append({"id": f"{pid}-{start}", "pageId": pid, "status": "ok",
                        "source": {"bookId": 23023, "pageId": pid, "part": part, "page": pid, "text": t,
                                   "excerpt": {"start": start, "end": start + len(t), "totalCharacters": len(text)}}})
    return {"pages": out}


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.reg = self.tmp / "reg.json"
        self.reg.write_text(json.dumps({"books": [GOOD]}, ensure_ascii=False), encoding="utf-8")
        self.store = self.tmp / "store"
        self.store.mkdir()
        p = mock.patch.object(ds, "REGISTRY", self.reg)
        p.start()
        self.addCleanup(p.stop)

    def write_raw(self, data: dict, name="r.json") -> Path:
        f = self.tmp / name
        f.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return f


class SplitTest(unittest.TestCase):
    def test_main_hashiya_and_shamela_additions(self):
        main, hashiya = ds.split(SEP_PAGE)
        main = ds.clean_main(main)
        self.assertNotIn("[البقرة", main)                 # إحالةُ الآية عملُ الصافّ
        self.assertNotIn("[بَابُ", main)                  # والعنوانُ المعقوف كذلك
        self.assertIn("وَقَالَ أَبُو حَنِيفَةَ يَجِبُ", main)
        self.assertNotIn("قَوْلُهُ", main)                 # الحاشيةُ ليست متناً
        self.assertTrue(hashiya.startswith("(قَوْلُهُ"))
        self.assertNotIn("حاشية", hashiya)                 # سطرُ الوسم يُطرح
        self.assertNotIn(". . .", hashiya)                 # ونقاطُ الحاشية الفارغة
        self.assertEqual(["وَفِي خَمْسٍ مِنْ الْإِبِلِ شَاةٌ"], ds.matn_spans(main))

    def test_no_separator_all_main(self):
        self.assertEqual(("أ ب", ""), ds.split("أ ب"))

    def test_underscore_separator_d298(self):
        """كشّاف القناع ط وزارة العدل (622): الحاشيةُ بعد سطر «_________» — والصفُّ يسمّي فاصلَه (D-298)."""
        page = "(وهو) مصدر وقف (¬١).\r_________\r(¬١) سبل: جعله في سبيل الله."
        self.assertEqual(("(وهو) مصدر وقف (¬١).", "(¬١) سبل: جعله في سبيل الله."), ds.split(page, "_________"))
        # فاصلُ كتابٍ لا يقطع نصَّ كتابٍ آخر: بالفاصل الافتراضيّ «ــ» يبقى السطرُ كلُّه متناً
        self.assertEqual("", ds.split(page)[1])
        self.assertEqual("", ds.split("أ\nــ\nب", "_________")[1])
        self.assertEqual([], ds.conditions({**GOOD, "hashiya": {**GOOD["hashiya"], "separator": "_________"}}))
        self.assertTrue(ds.conditions({**GOOD, "hashiya": {**GOOD["hashiya"], "separator": "***"}}))


class IngestTest(Tmp):
    def test_chunks_joined_and_other_rows_untouched(self):
        other = [{"path": ["كتاب الفرائض"], "page": 10, "leaf": 11, "origin": "author", "text": "نصّ الفرائض"},
                 {"path": ["كتاب الفرائض"], "page": 11, "leaf": 12, "origin": "modern_addition", "text": "هامش"}]
        f = self.store / "tabyin-al-haqaiq.jsonl"
        before = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in other)
        f.write_text(before, encoding="utf-8")
        r = self.write_raw(raw({10: SEP_PAGE, 11: SEP_PAGE}, cut=40))
        ds.ingest("t-zakat", [r], store=self.store, registry=self.reg)
        text = f.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(before))           # ما ليس من الصفّ بايتاً بايتاً وبترتيبه
        rows = [json.loads(x) for x in text.splitlines()]
        mine = [x for x in rows if x.get("vol") == 1]
        self.assertEqual([("author", 10), ("other_work", 10), ("author", 11), ("other_work", 11)],
                         [(x["origin"], x["page"]) for x in mine])
        self.assertTrue(all(x["dalail"] == f"23023:{x['page']}" and x["path"] == ["كتاب الزكاة"] for x in mine))
        self.assertIn("وَعِنْدَ الشَّافِعِيِّ", mine[0]["text"])   # القطعتان جُمعتا
        # وإعادةُ الإدخال تستبدل مقاطعَ الصفّ وحدها ولا تكرّرها
        ds.ingest("t-zakat", [r], store=self.store, registry=self.reg)
        self.assertEqual(text, f.read_text(encoding="utf-8"))
        self.assertEqual([], ds.check(store=self.store, registry=self.reg))

    def test_incomplete_or_wrong_part_refused(self):
        d = raw({10: SEP_PAGE, 11: SEP_PAGE}, cut=40)
        d["pages"] = [p for p in d["pages"] if not (p["pageId"] == 11 and p["source"]["excerpt"]["start"])]
        with self.assertRaises(SystemExit):          # ص11 بلا قطعتها الثانية
            ds.ingest("t-zakat", [self.write_raw(d)], store=self.store, registry=self.reg)
        with self.assertRaises(SystemExit):          # جزءٌ آخر
            ds.ingest("t-zakat", [self.write_raw(raw({10: SEP_PAGE, 11: SEP_PAGE}, part="6"), "b.json")],
                      store=self.store, registry=self.reg)
        self.assertFalse((self.store / "tabyin-al-haqaiq.jsonl").exists())

    def test_unregistered_key_refused(self):
        with self.assertRaises(SystemExit):
            ds.ingest("bidaya-zakat", [self.write_raw(raw({10: SEP_PAGE}))], store=self.store, registry=self.reg)


class ConditionsTest(unittest.TestCase):
    def test_four_conditions(self):
        self.assertEqual([], ds.conditions(GOOD))
        for broken in ({"edition": {**GOOD["edition"], "card": "بولاق"}},
                       {"numbering": {"measured": "x", "n": 9, "matched": 9}},
                       {"numbering": {"measured": "x", "n": 12, "matched": 11}},
                       {"hashiya": {}}):
            self.assertTrue(ds.conditions({**GOOD, **broken}), broken)

    def test_registry_on_disk_is_tabyin_only_and_sound(self):
        books = ds.books()
        # D-274 زكاةُ ج1، وD-288 وصايا ج6 ص182، وD-295 صفحاتٌ مفردة (جنايات التبيين ج6 ص102 · وصايا الخرشي ج8 ص171 ·
        #   وصايا الشرح الكبير ج6 ص432)، وD-297 وصايا الإنصاف ج7 ص193–194 (ترقيمُه مقيسٌ بالصورة 13/13)،
        #   وD-298 وصايا كشّاف القناع ج10 ص214 (ط وزارة العدل، مقيسٌ بالصورة 16/16، وفاصلُ حواشيه «_________»)
        #   وD-300 كتابُ الخنثى من التبيين ج6 ص214–218 وفصلُ الولاء من الخرشي ج8 ص161–166 (بإزاحتَي صفّيهما المقيستين)
        #   وD-302 مجلّداتُ شاهدٍ بلا وسيط: التبيين ج3 (المفقود) وج5 (الإقرار · الولاء)، والخرشي ج4 (المفقود)
        #   وD-303 أبوابٌ أخرى من المجلّدين نفسيهما: التبيين ج3 (اللعان · المرتدّون) وج5 (موت المكاتب)
        #   وD-304 كتابُ آثارٍ بنمط الفواصل ⦗N⦘: السنن الكبرى للبيهقي (7861) ج6 (الجدّ · ولد الملاعنة) وج10 (الولاء)
        #   وD-308 أبوابُ شاهدٍ للأقوال الأربعة: ميراثُ القاتل من الشرح الكبير ج7 ص217–220 (مقيسٌ على صور ج7 12/12)
        #   وكتابُ الفرائض من كشّاف القناع ج10 ص329–331 (مقيسٌ بالصورة 11/11)
        #   وD-309 كتابان جديدان بإزاحةٍ ثابتة معلَّقٍ تأكيدُ صورتها: الحاوي الكبير (6157) ج8 والاستذكار (1722) ج5
        #   وD-310 كتابان آخران بإزاحةٍ ثابتة معلَّقٍ تأكيدُ صورتها: الذخيرة للقرافي (1717) ج13 ومختصر اختلاف العلماء (6222) ج4
        #   وD-311 أجزاءٌ أخرى من الكتب نفسها بإزاحةٍ ثابتة: الحاوي ج7 (إقرار الوارث) وج10 (طلاق المريض)، واختلاف العلماء ج2
        #   وD-312 أبوابٌ أخرى من جزأين مسجَّلين: ميراثُ المفقود من كشّاف القناع ج10 ص459–461 (بإزاحته المقيسة بالصورة)
        #   وباب من لا يرث من الحاوي ج8 ص81 (بإزاحة D-309) — فلا يتغيّر طقمُ الكتب والأجزاء
        #   — ولا كتابَ ولا مدىً غيرُها بلا قرار
        self.assertEqual({("src:al-sharh-al-kabir", 1153, 7), ("src:tabyin-al-haqaiq", 23023, 1), ("src:tabyin-al-haqaiq", 23023, 6),
                          ("src:al-dhakhira", 1717, 13), ("src:ikhtilaf-al-ulama", 6222, 4),
                          ("src:al-hawi-al-kabir", 6157, 7), ("src:al-hawi-al-kabir", 6157, 10), ("src:ikhtilaf-al-ulama", 6222, 2),
                          ("src:al-kharshi", 91, 8), ("src:al-sharh-al-kabir", 1153, 6), ("src:al-insaf", 21609, 7),
                          ("src:kashshaf-al-qina", 622, 10), ("src:tabyin-al-haqaiq", 23023, 3),
                          ("src:tabyin-al-haqaiq", 23023, 5), ("src:al-kharshi", 91, 4),
                          ("src:al-sunan-al-kubra", 7861, 6), ("src:al-sunan-al-kubra", 7861, 10),
                          ("src:al-hawi-al-kabir", 6157, 8), ("src:al-istidhkar", 1722, 5)},
                         {(b["source_id"], b["book_id"], b["vol"]) for b in books})
        self.assertEqual({"D-274", "D-288", "D-295", "D-297", "D-298", "D-300", "D-302", "D-303", "D-304", "D-305", "D-308", "D-309", "D-310", "D-311", "D-312"}, {b["decision"] for b in books})
        self.assertEqual([193, 194], ds.entry("insaf-wasaya-j7")["pages"])
        self.assertEqual("", ds.numbering_gap(ds.entry("insaf-wasaya-j7")))   # قيس في ج7 نفسه
        self.assertEqual([214, 214], ds.entry("kashshaf-wasaya-j10")["pages"])
        self.assertEqual("", ds.numbering_gap(ds.entry("kashshaf-wasaya-j10")))
        self.assertEqual("_________", ds.entry("kashshaf-wasaya-j10")["hashiya"]["separator"])
        self.assertEqual([182, 182], ds.entry("tabyin-wasaya-j6")["pages"])
        self.assertEqual({"tabyin-jinayat-j6": [102, 102], "kharshi-wasaya-j8": [171, 171],
                          "sharh-kabir-wasaya-j6": [432, 432], "tabyin-khuntha-j6": [214, 218],
                          "kharshi-wala-j8": [161, 166]},
                         {k: ds.entry(k)["pages"] for k in ("tabyin-jinayat-j6", "kharshi-wasaya-j8",
                                                            "sharh-kabir-wasaya-j6", "tabyin-khuntha-j6",
                                                            "kharshi-wala-j8")})
        self.assertEqual([], [e for b in books for e in ds.conditions(b)])
        # الصفحةُ وحدها وسيطٌ نصّيّ في ج6، وما سواها من ج6 (الفرائض ص231–253 بقراءة الصور) لا
        self.assertIsNotNone(ds.medium("src:tabyin-al-haqaiq", 6, 182))
        self.assertIsNone(ds.medium("src:tabyin-al-haqaiq", 6, 241))
        self.assertIsNone(ds.medium("src:tabyin-al-haqaiq", None, 182))


class MediumTest(Tmp):
    def setUp(self):
        super().setUp()
        segs = ds.segments(GOOD, ds.page_texts([self.write_raw(raw({10: SEP_PAGE, 11: SEP_PAGE}))], 23023))
        (self.store / "tabyin-al-haqaiq.jsonl").write_text(
            "".join(json.dumps(s, ensure_ascii=False) + "\n" for s in segs), encoding="utf-8")
        for p in (mock.patch.object(av, "TEXT_STORE", self.store), mock.patch.dict(av._TEXT_SEGS, clear=True)):
            p.start()
            self.addCleanup(p.stop)
        self.row = {"claim": "claim:x", "source": "src:tabyin-al-haqaiq", "vol": 1, "page": 10,
                    "excerpt": "وقال ابو حنيفه يجب", "question": "هل تجب؟", "holder": "أبو حنيفة",
                    "statement": "أبو حنيفة: WAJIB", "madhhab": "hanafi"}

    def test_only_registered_book_volume_and_range(self):
        self.assertIsNotNone(ds.medium("src:tabyin-al-haqaiq", 1, 10))
        for args in (("src:tabyin-al-haqaiq", None, 10), ("src:tabyin-al-haqaiq", 6, 10),
                     ("src:tabyin-al-haqaiq", 1, 12), ("src:bidayat-al-mujtahid", 1, 10)):
            self.assertIsNone(ds.medium(*args), args)

    def test_text_case_and_evidence(self):
        cid, imgs, prompt = av._case_of(self.row, {}, {}, {}, fetch=None)
        self.assertTrue(cid)
        self.assertEqual([], imgs)
        self.assertIn("وَقَالَ أَبُو حَنِيفَةَ يَجِبُ", prompt)
        self.assertIn("حاشية الشِّلْبِيِّ", prompt)
        self.assertIn("الجزء 1 الصفحة 10", prompt)
        row = dict(self.row)
        av._place(row, "", {}, {}, {}, {}, None)
        self.assertEqual(("dalail:23023:10", None, None), (row["evidence"], row["_leaf"], row["_leaf2"]))

    def test_condition4_excerpt_must_be_in_main(self):
        bad = {**self.row, "excerpt": "قوله شاه اي واحده قاله الكمال"}      # في الحاشية لا في المتن
        cid, _, why = av._case_of(bad, {}, {}, {}, fetch=None)
        self.assertIsNone(cid)
        self.assertIn("الشرط (٤)", why)
        forged = {**bad, "_forge": "excerpt"}                              # المزوّرةُ تُعرض كما زُوّرت
        self.assertTrue(av._case_of(forged, {}, {}, {}, fetch=None)[0])

    def test_pair_across_page_shows_both_pages(self):
        """D-283: زوجُ حدٍّ نصّيّ (‏`page2`/`excerpt2`) يُعرض معه متنُ الصفحة التالية وحاشيتُها؛ وبلا زوجٍ لا يتغيّر حرفٌ."""
        _, _, alone = av._case_of(self.row, {}, {}, {}, fetch=None)
        self.assertNotIn("متنُ الصفحة 11", alone)
        self.assertTrue(alone.rstrip().endswith('"سبب قصير"}'))
        pair = {**self.row, "excerpt": "وعند الشافعي لا يجب في المعلوفه", "page2": 11, "excerpt2": "وقال ابو حنيفه يجب"}
        cid, imgs, prompt = av._case_of(pair, {}, {}, {}, fetch=None)
        self.assertTrue(cid)
        self.assertEqual([], imgs)
        self.assertIn("===== متنُ الصفحة 10 =====", prompt)
        self.assertIn("===== متنُ الصفحة 11 (التالية: فيها تمامُ المقتطف) =====", prompt)
        self.assertEqual(2, prompt.count("حاشية الشِّلْبِيِّ (ليست من كلام صاحب المتن)"))
        self.assertIn("ثم في أوّل الصفحة 11", prompt)
        self.assertNotEqual(cid, av._case_of({**pair, "page2": None, "excerpt2": ""}, {}, {}, {}, fetch=None)[0])
        # والشطرُ الثاني يُشترط فيه الشرط (٤) كالأوّل
        bad = {**pair, "excerpt2": "قوله شاه اي واحده قاله الكمال"}
        cid, _, why = av._case_of(bad, {}, {}, {}, fetch=None)
        self.assertIsNone(cid)
        self.assertIn("زوج الحدّ", why)
        # وصفحةٌ ثانيةٌ خارج مدى الكتاب المسجَّل لا وسيطَ لها: لا يُعرض شطرٌ وحده
        self.assertIsNone(av._case_of({**pair, "page2": 12}, {}, {}, {}, fetch=None)[0])
        # ونصُّ الصفحة الثانية في سياق المزوّرة (D-134) كي لا يُزوَّر علَمٌ مذكورٌ فيها
        self.assertEqual(2, av._page_texts({"c": pair}, {})["c"].count("قَالَهُ الْكَمَالُ"))

    def test_unregistered_row_keeps_image_path(self):
        """بندٌ من كتابٍ غيرِ مسجَّل: لا وسيطَ نصّيّ، فيذهب إلى طريق الصورة كما كان (هنا: لا ورقة)."""
        row = {**self.row, "source": "src:bidayat-al-mujtahid", "vol": None}
        cid, imgs, why = av._case_of(row, {}, {}, {}, fetch=None)
        self.assertIsNone(cid)
        self.assertIn("ورقة", why)
        self.assertIsNone(av.text_evidence(row))


class StatusTest(unittest.TestCase):
    def test_text_evidence_counted(self):
        with tempfile.TemporaryDirectory() as d:
            head = {"_audit": "zakat", "kind": "census"}
            rows = [{"claim": "claim:a", "verdict": "correct", "batch": "k001", "batch_state": "trusted",
                     "evidence": "dalail:23023:10", "file_sha256": "s"},
                    {"claim": "claim:b", "verdict": "correct", "batch": "k001", "batch_state": "trusted", "file_sha256": "s"},
                    {"claim": "claim:f", "_forge": "holder", "verdict": "wrong", "batch": "k001", "batch_state": "trusted",
                     "file_sha256": "s"}]
            Path(d, "zakat.census.jsonl").write_text(
                "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in [head] + rows), encoding="utf-8")
            st = audit.census_status("zakat", ["claim:a", "claim:b"], Path(d))
            self.assertTrue(st["complete"])
            self.assertEqual(1, st["text_evidence"])


class ExtractTest(unittest.TestCase):
    def test_zakat_session_for_tabyin_only(self):
        env = {"FIQHLAB_EXTRACTOR": "file:claude-session", "FIQHLAB_EXTRACT_DIR": tempfile.gettempdir()}
        for src in (None, "src:bidayat-al-mujtahid"):
            with self.assertRaises(SystemExit, msg=src):
                session_extract.clients("zakat", env, source_id=src)
        ext, _ = session_extract.clients("zakat", env, source_id="src:tabyin-al-haqaiq")
        self.assertEqual("extract", ext.role)
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("FIQHLAB_EXTRACTOR", None)
            self.assertEqual("", session_extract.chosen())

    def test_locus_carries_vol_only_when_segment_has_it(self):
        kw = dict(qid="qawl:zakat.b10tabyin.x.hanafi", mid="masala:zakat.b10tabyin.x", madhhab="hanafi", holder="",
                  hukm="WAJIB", cond={"const": True}, excerpt="وقال ابو حنيفه يجب", page=10, source_id="src:t",
                  model="file:claude-session", run="t", vmodel="file:claude-session", verdict={"agree": True})
        with_vol = extract.claim_rows(seg={"path": ["كتاب الزكاة"], "vol": 1, "text": "وَقَالَ أَبُو حَنِيفَةَ يَجِبُ"}, **kw)
        without = extract.claim_rows(seg={"path": ["كتاب الزكاة"], "text": "وَقَالَ أَبُو حَنِيفَةَ يَجِبُ"}, **kw)
        loc = next(r for r in with_vol if r["entity"] == "Locus")
        loc0 = next(r for r in without if r["entity"] == "Locus")
        self.assertEqual(1, loc["vol"])
        self.assertNotIn("vol", loc0)
        self.assertEqual(loc["id"], loc0["id"])            # المعرّفُ لا يتغيّر بالجزء


class NumberingGapTest(unittest.TestCase):
    """ترقيمٌ مقيسٌ في جزءٍ غير جزء الصفّ يُعلَن ولا يُدّعى، وعيّنةُ صوره تُجلب مع الباب."""

    def test_gap_only_when_measured_in_another_volume(self):
        b = {"vol": 1, "numbering": {"vol": 6, "gap": "ج6 لا ج1"}}
        self.assertEqual("ج6 لا ج1", ds.numbering_gap(b))
        self.assertEqual("", ds.numbering_gap({"vol": 1, "numbering": {"vol": 1}}))
        self.assertEqual("", ds.numbering_gap({"vol": 1, "numbering": {}}))

    def test_on_disk_tabyin_j1_measured_no_gap(self):
        b = ds.entry("tabyin-zakat")
        self.assertEqual("", ds.numbering_gap(b))            # ج1 مقيسٌ بصوره نفسها (j1_numbering)
        self.assertEqual((1, 14, 14), (b["numbering"]["vol"], b["numbering"]["n"], b["numbering"]["matched"]))

    def test_witness_leaves_for_pack_only(self):
        with tempfile.TemporaryDirectory() as t:
            reg = Path(t) / "r.json"
            reg.write_text(json.dumps({"books": [{"key": "k", "pack": "zakat", "witness": {
                "archive": "thkd1", "dir": "j1", "pages": [252, 262], "leaf_offsets": [2, 4]}}]}), encoding="utf-8")
            got = ds.witness_leaves("zakat", base=Path(t), registry=reg)
            self.assertEqual([254, 255, 256, 264, 265, 266], [x["leaf"] for x in got])
            self.assertEqual({"thkd1"}, {x["archive"] for x in got})
            self.assertEqual(Path(t) / "j1" / "255.jpg", got[1]["path"])
            self.assertEqual([], ds.witness_leaves("salah", base=Path(t), registry=reg))


class BorrowedTextualTest(unittest.TestCase):
    """D-295: مصدرُ مزوّرة الدفعة النصّيّة من ورقة حزمةٍ أخرى — الموثوقُ الصحيحُ النصّيُّ وحده، ولا تُمسّ تلك الورقة."""

    def test_only_trusted_correct_textual_rows_of_other_packs(self):
        d = Path(tempfile.mkdtemp())
        head = json.dumps({"_audit": "x", "kind": "census"})
        rows = {
            "zakat": [{"claim": "claim:ok", "evidence": "dalail:23023:251", "verdict": "correct", "batch_state": "trusted",
                       "withdrawn": [{"x": 1}]},
                      {"claim": "claim:img", "verdict": "correct", "batch_state": "trusted"},
                      {"claim": "claim:wrong", "evidence": "dalail:23023:252", "verdict": "wrong", "batch_state": "trusted"},
                      {"claim": "claim:open", "evidence": "dalail:23023:253", "verdict": None, "batch_state": "open"},
                      {"claim": "claim:forged", "evidence": "dalail:23023:254", "verdict": "correct",
                       "batch_state": "trusted", "_forge": "holder"}],
            "faraid": [{"claim": "claim:own", "evidence": "dalail:23023:102", "verdict": "correct", "batch_state": "trusted"}],
        }
        for p, rs in rows.items():
            (d / f"{p}.census.jsonl").write_text("\n".join([head] + [json.dumps(r) for r in rs]) + "\n", encoding="utf-8")
        before = (d / "zakat.census.jsonl").read_text(encoding="utf-8")
        got = av._borrowed_textual("faraid", d)
        self.assertEqual(["claim:ok"], sorted(got))
        self.assertNotIn("withdrawn", got["claim:ok"])
        self.assertEqual(before, (d / "zakat.census.jsonl").read_text(encoding="utf-8"), "كُتب في ورقة الحزمة الأخرى")


if __name__ == "__main__":
    unittest.main()
