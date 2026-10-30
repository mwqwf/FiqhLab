"""خطُّ الكتب لبابٍ غير الفرائض (تحضير M9): الافتراضيُّ لا يتغيّر، والنطاقُ يمنع التصادم، والحرّاسُ تمسك
ما كان يُفسد الخطَّ بعد إنفاقٍ لا قبله."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import books, ingest
from fiqhlab_factory.extract import chunk_tag, parse_args, part_name, select_segments
from fiqhlab_factory.trust import load_store

ROOT = Path(__file__).resolve().parents[2]


def seg(kitab, leaf, page, origin="author"):
    return {"path": [kitab], "leaf": leaf, "page": page, "origin": origin, "text": "نص"}


class ExtractParamsTest(unittest.TestCase):
    def test_default_names_unchanged(self):
        # ⛔ استئنافُ الفرائض يقوم على هذه الأسماء بعينها: تغيُّرها يعني إعادةَ استخراجٍ مدفوعة
        self.assertEqual("b10", chunk_tag(10))
        self.assertEqual("al_mughni.p10", part_name("src:al-mughni", 10))
        self.assertEqual({"pack": "faraid", "source_id": "src:al-mughni", "kitab": "كتاب الفرائض",
                          "per_chunk": 4, "scope": "", "leaves": None, "deadline": 0},
                         parse_args(["faraid", "src:al-mughni", "كتاب الفرائض"]))

    def test_deadline_flag_and_env(self):
        # D-178: المهلةُ علمٌ أو بيئةٌ، والافتراضيُّ صفرٌ (بلا مهلة) كي لا يتغيّر سلوكُ الاستدعاء القديم
        self.assertEqual(900.0, parse_args(["salah", "src:x", "كتاب", "--deadline=900"])["deadline"])
        import os
        from unittest import mock
        with mock.patch.dict(os.environ, {"FIQHLAB_X_DEADLINE": "1260"}):
            self.assertEqual(1260.0, parse_args(["salah", "src:x", "كتاب"])["deadline"])

    def test_scope_and_leaves_flags(self):
        a = parse_args(["salah", "src:bidayat-al-mujtahid", "كتاب الوضوء", "3", "--scope=wudu", "--leaves=10-38"])
        self.assertEqual(("salah", 3, "wudu", (10, 38)), (a["pack"], a["per_chunk"], a["scope"], a["leaves"]))
        self.assertEqual("b5wudu", chunk_tag(5, "wudu"))
        self.assertEqual("bidayat_al_mujtahid.p5wudu", part_name("src:bidayat-al-mujtahid", 5, "wudu"))

    def test_bad_scope_and_range_rejected(self):
        for bad in ("Wudu", "1x", "a.b", "a_b"):
            with self.assertRaises(SystemExit):
                chunk_tag(5, bad)
        with self.assertRaises(SystemExit):
            parse_args(["salah", "src:x", "كتاب الصلاة", "--leaves=9-3"])
        with self.assertRaises(SystemExit):
            parse_args(["salah", "src:x"])

    def test_scoped_ids_keep_two_leading_components(self):
        # repair وreextract يقرآن نطاقَ المسألة من أول مكوّنين: <pack>.b<page>…
        mid = f"masala:salah.{chunk_tag(5, 'wudu')}.niyya"
        self.assertEqual("salah.b5wudu", ".".join(mid[len("masala:"):].split(".")[:2]))

    def test_leaves_exclude_toc(self):
        segs = [seg("كتاب الوضوء", 10, 5), seg("كتاب الوضوء", 38, 33), seg("كتاب الوضوء", 395, 390),
                seg("كتاب الوضوء", 12, 7, "modern_addition"), seg("كتاب الغسل", 39, 34)]
        self.assertEqual([10, 38, 395], [s["leaf"] for s in select_segments(segs, "كتاب الوضوء")])
        self.assertEqual([10, 38], [s["leaf"] for s in select_segments(segs, "كتاب الوضوء", (10, 38))])


class BooksConfigTest(unittest.TestCase):
    def test_repo_books_json_is_clean(self):
        # D-215: بسطور السجلّ كما يفحصها `books check` (نطاقُ كتب الاختيار ووسمُها)
        self.assertEqual([], books.check(books.load(), books.source_ids(), books.source_rows(), books.bab_ids()))

    def test_store_must_equal_source_suffix(self):
        cfg = {"books": [{"source_id": "src:hashiyat-al-bajuri-shanshuri", "store": "bajuri-shanshuri",
                          "archive": "x", "leaves": [0, 1]}]}
        errs = books.check(cfg)
        self.assertTrue(any("لاحقة المصدر" in e for e in errs), errs)

    def test_store_names_resolve_for_extract(self):
        # ما يُدخله الخطُّ باسم store يجب أن يجده load_store باسم المصدر
        for b in books.load()["books"]:
            self.assertEqual(b["store"], b["source_id"].split(":", 1)[1])

    def test_zad_range_stays_inside_one_pack(self):
        """D-210: «زاد المعاد» بلا عنوانِ «كتاب …»، فمداه كلُّه يُدخَل تحت كتابٍ واحد (D-189) ويُستخرج في حزمةٍ
        واحدة — فلا يُمدّ إلى قراءة القرآن والجنائز (ص133–146) ولا صلاة الخوف والزكاة (ص146–151) وإلا استُخرجت في `salah`."""
        [zad] = [b for b in books.load()["books"] if b["source_id"] == "src:zad-al-maad"]
        self.assertEqual(("AAlexandrina-051321", "salah", "كتاب الطهارة والصلاة"),
                         (zad["archive"], zad["pack"], zad["kitab"]))
        self.assertTrue(48 <= zad["leaves"][0] <= zad["leaves"][1] <= 133, zad["leaves"])
        self.assertNotIn("candidates", zad)   # مرشّحاتُ `m9` تُقرأ من مخزن البداية وحده (test_m9_plan_has_no_part_collisions)

    def test_candidate_needs_measurement(self):
        cfg = {"books": [{"source_id": "src:x", "store": "x", "archive": "x", "leaves": [0, 0], "done": True,
                          "candidates": {"m9": [{"pack": "salah", "kitab": "كتاب الصلاة", "scope": "s",
                                                 "leaves": [1, 2]}]}}]}
        self.assertTrue(any("measured" in e for e in books.check(cfg)))

    def test_pending_defaults_are_faraid(self):
        cfg = {"books": [{"source_id": "src:x", "store": "x", "archive": "a", "leaves": [3, 9]},
                         {"source_id": "src:y", "store": "y", "archive": "b", "leaves": [0, 0], "done": True}]}
        [b] = books.pending(cfg)
        self.assertEqual(("faraid", "كتاب الفرائض", "", "", 3, 9),
                         (b["pack"], b["kitab"], b["scope"], b["margin"], b["from"], b["to"]))

    def test_bash_reads_empty_columns_without_shifting(self):
        # نطاقٌ فارغ ثم margin: بالجدولة كان bash يطوي الحقلين فيُقرأ النطاقُ other_work
        b = books.with_defaults({"store": "s", "archive": "a", "source_id": "src:s", "margin": "other_work"})
        line = books.SEP.join(str({**b, "from": 0, "to": 1}[k]) for k in books.COLUMNS)
        out = subprocess.run(
            ["bash", "-c", "IFS=$'\\x1f' read -r store archive a z layout source_id pack kitab scope margin"
             " <<<\"$1\"; printf '%s|%s|%s' \"$kitab\" \"$scope\" \"$margin\"", "_", line],
            capture_output=True, text=True, check=True).stdout
        self.assertEqual("كتاب الفرائض||other_work", out)

    def test_m9_plan_has_no_part_collisions(self):
        """المرشّحاتُ المقيسة في مخزن بداية المجتهد: بلا نطاقٍ تتصادم قطعُها، وبالنطاق لا تتصادم."""
        cfg = books.load()
        cands = [c for b in cfg["books"] for c in (b.get("candidates") or {}).get("m9", [])]
        self.assertGreaterEqual(len(cands), 7)
        self.assertEqual(len(cands), len(books.plan(cfg, "m9")))   # D-196: الزكاة وزكاة الفطر أُضيفتا (9)
        segs = load_store("src:bidayat-al-mujtahid")
        if not segs:
            self.skipTest("مخزن بداية المجتهد غير موجود")
        scoped, bare = [], []
        for c in cands:
            got = select_segments(segs, c["kitab"], tuple(c["leaves"]))
            self.assertTrue(got, c["kitab"])  # المدى المقيس يحوي نصّاً فعلاً
            self.assertTrue(all(s["leaf"] < 394 for s in got))  # لا فهرسَ فيه
            pages = sorted({s["page"] for s in got})
            firsts = pages[::4]
            scoped += [part_name("src:bidayat-al-mujtahid", p, c["scope"]) for p in firsts]
            bare += [part_name("src:bidayat-al-mujtahid", p) for p in firsts]
        self.assertEqual(len(scoped), len(set(scoped)))
        self.assertLess(len(set(bare)), len(bare))  # الشاهد: بلا نطاقٍ تتخطّى قطعةٌ أختَها


class M11CandidatesTest(unittest.TestCase):
    """D-237: حزمتا الصيام والحجّ (M11) — بابان مسجَّلان، ومدياتٌ مقيسةٌ من مخزن البداية، ولا تصادمَ مع M9."""
    PACKS = {"sawm": ("كتاب الصيام", "كتاب الاعتكاف"), "hajj": ("كتاب الحج",)}

    def test_babs_registered_for_m11_packs(self):
        babs = books.bab_ids()
        for pack in self.PACKS:
            self.assertIn(f"bab:{pack}", babs)
        rows = [json.loads(ln) for ln in books.SOURCES.read_text(encoding="utf-8").splitlines() if ln.strip()]
        for pack in self.PACKS:
            names = {r["lang"] for r in rows if r.get("entity") == "Text" and r.get("owner_ref") == f"bab:{pack}"}
            self.assertEqual({"ar", "en"}, names, pack)   # INV-11: لكلّ بابٍ اسمٌ بالعربية والإنجليزية

    def test_unregistered_bab_is_caught(self):
        cfg = {"books": [{"source_id": "src:x", "store": "x", "archive": "x", "leaves": [0, 0], "done": True,
                          "candidates": {"m11": [{"pack": "nikah", "kitab": "كتاب النكاح", "scope": "n",
                                                  "leaves": [1, 2], "measured": "م"}]}},
                         {"source_id": "src:y", "store": "y", "archive": "y", "leaves": [0, 1], "pack": "nikah"}]}
        errs = books.check(cfg, babs={"bab:faraid"})
        self.assertEqual(2, sum("bab:nikah" in e for e in errs), errs)
        self.assertFalse(any("bab:" in e for e in books.check(cfg, babs={"bab:nikah"})))
        self.assertFalse(any("bab:" in e for e in books.check(cfg)))   # بلا سجلٍّ لا يُفحص (كما كان)

    def test_m11_plan_is_measured_and_routed(self):
        cfg = books.load()
        [bid] = [b for b in cfg["books"] if b["source_id"] == "src:bidayat-al-mujtahid"]
        cands = bid["candidates"]["m11"]
        self.assertEqual({p: list(k) for p, k in self.PACKS.items()},
                         {p: [c["kitab"] for c in cands if c["pack"] == p] for p in self.PACKS})
        self.assertEqual(3, len(books.plan(cfg, "m11")))
        for c in cands:
            self.assertTrue(c["measured"].startswith("D-237"), c)
            self.assertEqual("m11", books.axis_of(cfg, c["pack"], c["scope"]))   # السلسلةُ تمضي في محورها
        self.assertEqual("m9", books.axis_of(cfg, "zakat", "zakat"))            # الزكاةُ كما كانت

    def test_m11_ranges_hold_text_without_toc_or_collision(self):
        cfg = books.load()
        segs = load_store("src:bidayat-al-mujtahid")
        if not segs:
            self.skipTest("مخزن بداية المجتهد غير موجود")
        [bid] = [b for b in cfg["books"] if b["source_id"] == "src:bidayat-al-mujtahid"]
        parts: dict[str, list[str]] = {}
        for axis in ("m9", "m11"):
            for c in bid["candidates"][axis]:
                got = select_segments(segs, c["kitab"], tuple(c["leaves"]))
                self.assertTrue(got, c["kitab"])
                self.assertTrue(all(s["leaf"] < 394 for s in got), c["kitab"])   # لا فهرسَ فيه
                if axis == "m11":   # المدى هو أدنى ورقةٍ وأقصاها للكتاب دون الفهرس — لا أوسع ولا أضيق
                    body = [s["leaf"] for s in segs if s["path"][0] == c["kitab"] and s["leaf"] < 394]
                    self.assertEqual([min(body), max(body)], c["leaves"], c["kitab"])
                pages = sorted({s["page"] for s in got})
                parts.setdefault(c["pack"], []).extend(
                    part_name("src:bidayat-al-mujtahid", p, c["scope"]) for p in pages[::2])
        for pack, names in parts.items():
            self.assertEqual(len(names), len(set(names)), pack)


class DailyDefaultsTest(unittest.TestCase):
    def test_daily_extract_defaults_are_the_old_literal_step(self):
        # بلا متغيّرات بيئة يبقى الخطُّ اليوميّ: المغني > كتاب الفرائض في faraid، ولا علمَ زائد
        sh = (ROOT / "scripts" / "factory_daily.sh").read_text(encoding="utf-8")
        # D-177: الحزمةُ متغيّرٌ واحد `PACK` في الخطّ كلّه، وافتراضيُّه الفرائض حرفاً
        for line in ('PACK="${FIQHLAB_PACK:-faraid}"', 'X_PACK="$PACK"', 'X_SOURCE="${FIQHLAB_SOURCE:-src:al-mughni}"',
                     'X_KITAB="${FIQHLAB_KITAB:-كتاب الفرائض}"',
                     '[ -n "${FIQHLAB_SCOPE:-}" ] && x_flags+=("--scope=$FIQHLAB_SCOPE")'):
            self.assertIn(line, sh)
        pipe = (ROOT / "scripts" / "books_pipeline.sh").read_text(encoding="utf-8")
        self.assertIn("python -m fiqhlab_factory.books pending", pipe)
        self.assertNotIn("extract faraid", pipe)  # لا بابَ مكتوباً حرفاً في خطّ الكتب
        # D-189: الإدخالُ بكتاب البند، ولا وسمَ منجزاً إلا بعد استخراجٍ ناجح، ومخزنٌ بلا مقطعٍ من الكتاب تعثّرٌ لا وسم
        self.assertIn('--kitab="$kitab"', pipe)
        # D-191: الاستخراجُ بمهلةٍ نظيفة من بقيّة الشوط، والتقدّمُ بعدد القطع المتبقّية قبلُ وبعدُ، والوسمُ عند الصفر وحده
        self.assertIn('"--deadline=$left"', pipe)
        self.assertIn("from fiqhlab_factory.extract import remaining", pipe)
        self.assertIn('if [ "${after_c:-1}" = "0" ]; then', pipe)
        self.assertLess(pipe.index('"--deadline=$left"'), pipe.index("books mark-done"))
        self.assertIn('[ "$after_c" -lt "$before_c" ]', pipe)
        # والعدُّ والاستخراجُ بحجم القطعة نفسِه (وإلا لم يبلغ العدُّ صفراً قطّ)
        self.assertIn('"$kitab" "$BOOK_CHUNK" ${scope:+--scope=$scope}', pipe)
        self.assertIn('"$scope" "$BOOK_CHUNK" 2>/dev/null', pipe)
        self.assertIn('stall "no-kitab"', pipe)
        self.assertIn('stall "ingest"', pipe)   # D-192: إدخالٌ مرفوضٌ يوقف الكتابَ بعلامة، لا يُعاد كلَّ خمس دقائق
        self.assertIn('stall "extract"', pipe)
        self.assertIn('[ "$before_n" -lt "$want" ] && [ "$done_n" -le "$before_n" ]', pipe)
        # ولا خطوةٌ بعد الاستخراج مثبَّتةٌ على الفرائض حرفاً (كانت كذلك فلم يكن لبابٍ جديدٍ طريقٌ إلى الحزمة)
        for step in ("adjudicate faraid", "repair faraid", "reextract faraid", "audit_visual cycle faraid",
                     "ready faraid", "pack faraid", "translate faraid"):
            self.assertNotIn(step, sh)


class IngestGuardTest(unittest.TestCase):
    def test_folding_the_muqaddima_placeholder_is_not_a_loss(self):
        # D-192: «مقدمة» مسارُ ما قبل أوّل عنوان؛ إعادةُ الإدخال بكتاب البداية تطويها ولا تُعدّ محواً
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "x.jsonl"
            f.write_text(json.dumps(seg("مقدمة", 1, 1), ensure_ascii=False) + "\n"
                         + json.dumps(seg("كتاب النكاح", 2, 2), ensure_ascii=False) + "\n", encoding="utf-8")
            self.assertEqual(set(), ingest.lost_kutub(f, [seg("كتاب الفرائض", 1, 1), seg("كتاب النكاح", 2, 2)]))
            self.assertEqual({"كتاب النكاح"}, ingest.lost_kutub(f, [seg("كتاب الفرائض", 1, 1)]))

    def test_refuses_to_drop_existing_kutub(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            old_store = ingest.STORE
            ingest.STORE = d
            try:
                (d / "x.jsonl").write_text(json.dumps(seg("كتاب الفرائض", 1, 1), ensure_ascii=False) + "\n",
                                           encoding="utf-8")
                ocr = d / "ocr.jsonl"
                ocr.write_text(json.dumps({"leaf": 5, "page_label": "5", "body": "(كتاب الصلاة)\nنص الباب",
                                           "margin": ""}, ensure_ascii=False) + "\n", encoding="utf-8")
                self.assertEqual({"كتاب الفرائض"}, ingest.lost_kutub(d / "x.jsonl", [seg("كتاب الصلاة", 5, 5)]))
                self.assertEqual(2, ingest.main(["x", str(ocr)]))
                self.assertIn("كتاب الفرائض", (d / "x.jsonl").read_text(encoding="utf-8"))  # لم يُمحَ
                self.assertEqual(0, ingest.main(["x", str(ocr), "--replace"]))
                self.assertEqual(0, ingest.main(["y", str(ocr)]))  # مخزنٌ جديد: لا شيء يُمحى
            finally:
                ingest.STORE = old_store


if __name__ == "__main__":
    unittest.main()


class ChainTest(unittest.TestCase):
    """D-178: السلسلةُ الذاتيّة — البقيّةُ تُحسب حتميّاً من الملفّات، والكتابُ التالي من مرشّحي books.json."""

    def test_remaining_counts_unwritten_chunks(self):
        from unittest import mock
        from fiqhlab_factory import extract
        segs = [seg("كتاب الوضوء", p, p) for p in range(10, 16)]   # 6 صفحات → 3 قطع بصفحتين
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(extract, "load_store", lambda src: segs), \
                mock.patch.object(extract, "ROOT", Path(d)):
            out = Path(d) / "claims" / "salah"
            out.mkdir(parents=True)
            self.assertEqual(3, extract.remaining("salah", "src:b", "كتاب الوضوء", 2, "wudu", (10, 15)))
            (out / "b.p12wudu.jsonl").write_text("", encoding="utf-8")
            self.assertEqual(2, extract.remaining("salah", "src:b", "كتاب الوضوء", 2, "wudu", (10, 15)))

    def test_next_candidate_prefers_current_then_following_then_stops(self):
        from unittest import mock
        cfg = {"books": [{"source_id": "src:b", "candidates": {"m9": [
            {"pack": "salah", "kitab": "أ", "scope": "a", "leaves": [1, 2]},
            {"pack": "salah", "kitab": "ب", "scope": "b", "leaves": [3, 4]},
            {"pack": "zakat", "kitab": "ز", "scope": "z", "leaves": [5, 6]}]}}]}
        left = {"a": 2, "b": 5, "z": 1}
        with mock.patch("fiqhlab_factory.extract.remaining", lambda pack, src, kitab, pc, scope, leaves: left[scope]):
            self.assertEqual("a", books.next_candidate(cfg, "m9", "salah", "a")["scope"])      # الحاليُّ أوّلاً
            left["a"] = 0
            nxt = books.next_candidate(cfg, "m9", "salah", "a")
            self.assertEqual(("b", "3-4", 5, "src:b"), (nxt["scope"], nxt["leaves"], nxt["remaining"], nxt["source"]))
            left["b"] = 0
            self.assertIsNone(books.next_candidate(cfg, "m9", "salah", "a"))                     # لا شيءَ باقياً: تقف
            self.assertEqual("z", books.next_candidate(cfg, "m9", "zakat", "")["scope"])        # حزمةٌ أخرى لا تختلط


class PurgedIdsTest(unittest.TestCase):
    def test_purged_ids_leave_lock_and_check(self):
        # D-179: معرّفٌ في ids.purged لا يُنذَر باختفائه ولا يعود إلى القفل عند الكتابة
        from fiqhlab_factory import claims as cl
        with tempfile.TemporaryDirectory() as d:
            lock = Path(d) / "ids.lock"
            lock.write_text("claim:a\nclaim:gone\n", encoding="utf-8")
            (Path(d) / "ids.purged").write_text("# حادثة\nclaim:gone\n", encoding="utf-8")
            c = type("C", (), {"types": {"claim:a": "Claim"}})()
            self.assertEqual([], cl.check_id_lock(c, lock))
            cl.write_lock(c, lock)
            self.assertEqual(["claim:a"], lock.read_text(encoding="utf-8").split())


class RepairValuesDedupeTest(unittest.TestCase):
    def test_duplicate_text_rows_are_dropped_before_naming(self):
        # D-179: الصفوفُ النصيّةُ المكرّرة بمعرّفها (أثرُ الشوط 30/31) تُنظَّف حتميّاً ولا تُستدعى النماذج لها
        from unittest import mock
        from fiqhlab_factory import repair
        rows = [{"entity": "Variable", "id": "var:s.b1.v", "name_key": "text:s.b1.v.name", "type": "bool"},
                {"entity": "Text", "id": "text:s.b1.v.name.ar", "key": "text:s.b1.v.name", "lang": "ar", "body": "أ"},
                {"entity": "Text", "id": "text:s.b1.v.name.en", "key": "text:s.b1.v.name", "lang": "en", "body": "A"},
                {"entity": "Text", "id": "text:s.b1.v.name.en", "key": "text:s.b1.v.name", "lang": "en", "body": "B"}]
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "claims" / "s").mkdir(parents=True)
            f = Path(d) / "claims" / "s" / "x.jsonl"
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
            with mock.patch.object(repair, "ROOT", Path(d)), mock.patch.object(repair, "Client", lambda *a, **k: None):
                st = repair.repair_values("s")
            self.assertEqual(1, st.get("deduped"))
            self.assertEqual(3, len(f.read_text(encoding="utf-8").splitlines()))


class MarkDoneTest(unittest.TestCase):
    def test_mark_done_sets_flag_once_and_keeps_format(self):
        cfg = {"_": "ع", "books": [{"store": "x", "source_id": "src:x", "archive": "a", "leaves": [0, 1]}]}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "books.json"
            self.assertTrue(books.mark_done(cfg, "x", path=p, when="2026-10-25"))
            back = json.loads(p.read_text(encoding="utf-8"))
            self.assertTrue(back["books"][0]["done"])
            self.assertIn("آليّاً 2026-10-25", back["books"][0]["note"])
            self.assertIn("\n \"books\"", p.read_text(encoding="utf-8"))        # مسافةٌ واحدة كما في الملفّ
            self.assertFalse(books.mark_done(back, "x", path=p))                 # لا يُوسم مرّتين
