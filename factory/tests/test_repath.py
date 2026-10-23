"""تتمّةُ القوس ليست عنواناً (2026-10-23، ص7 من الشرح الكبير) — القاعدةُ في `ingest` وإعادةُ المسارات `repath`.

⛔ العيب: «(وللأب ثلاثة أحوال حال يرث فيها بالفرض المجرد وهي مع ذكور» ثم سطرُ التتمّة «الولد أو ولد الابن
ويرث السدس والباقي للابن ومن معه )» — عدّه `ingest.heading` عنواناً مؤطّراً، فانبتر المقطعُ عند «ذكور»
وسقط سطرُ التتمّة من النصّ وصار `path` لكلّ ما بعده. وقيس المخزنُ كلُّه: 33 عنواناً زائفاً في المغني
(ومعه الشرحُ المشتقّ) و2 في بداية المجتهد.
"""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import repath
from fiqhlab_factory.ingest import continues_quote, heading, running_header, segments
from fiqhlab_factory.trust import excerpt_hash, load_store, verify_locus

STORE = Path(__file__).resolve().parents[1] / "store"
FALSE = "الولد أو ولد الابن ويرث السدس والباقي للابن ومن معه"


def _page(leaf: int, body: str, label: str | None = None) -> dict:
    return {"leaf": leaf, "page_label": label or str(leaf), "body": body}


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


class RuleTest(unittest.TestCase):
    P7 = ("*( باب ميراث الأب )*\n"
          "(فصل) قال رضي الله عنه ( وللأب ثلاثة أحوال حال يرث فيها بالفرض المجرد وهي مع ذكور\n"
          f"{FALSE} )\n"
          "لا نعلم في هذا خلافا")

    def test_p7_continuation_is_text_not_heading(self):
        segs = segments([_page(11, self.P7)])
        self.assertEqual(1, len(segs), "المقطعُ انبتر عند «ذكور»")
        self.assertEqual(["مقدمة", "باب ميراث الأب"], segs[0]["path"])
        self.assertIn(f"وهي مع ذكور\n{FALSE} )", segs[0]["text"], "سطرُ التتمّة سقط من النصّ")

    def test_old_rule_reproduces_the_defect(self):
        """`quote_guard=False` هو سلوكُ ما قبل الإصلاح — يستعمله `repath` ليتحقّق من الوصفة."""
        segs = segments([_page(11, self.P7)], quote_guard=False)
        self.assertEqual([["مقدمة", "باب ميراث الأب"], ["مقدمة", FALSE]], [s["path"] for s in segs])
        self.assertTrue(segs[0]["text"].endswith("وهي مع ذكور"))

    def test_quote_spans_pages(self):
        """التتمّةُ أوّلَ الصفحة التالية (بعد رأسها المتوازن) تبقى نصّاً — المغني ص86 (الورقة 90)."""
        pages = [_page(89, "*( باب ذوي الأرحام )*\nوعن أحمد رحمه الله رواية أخرى ( انه جعلها بمنزلة العم وكل ذي رحم لم"),
                 _page(90, "مذهب أبي عبد الله في توريث ذوي الأرحام مذهب أهل التنزيل ( المغني والشرح الكبير )\nيسم له فريضة فهو على هذا النحو )\nوبعدُ")]
        self.assertEqual({("مقدمة", "باب ذوي الأرحام")}, {tuple(s["path"]) for s in segments(pages)})

    def test_real_headings_stay(self):
        # عنوانٌ تامٌّ بعد جملةٍ تامّة وإن بقي قبله قوسٌ مفتوحٌ من خطأ قراءة (بداية المجتهد ص380)
        self.assertFalse(continues_quote("الباب الرابع )", "او غير مقتل .", 1))
        # فاتحةُ مسألةٍ سقط قوسُ فتحها (المغني الورقة 62)
        self.assertFalse(continues_quote("مسئلة ) قال ( والجدة ترث وابنها حي )", "أكثر من ثلاث", 1))
        # لا قوسَ مفتوحاً قبلها
        self.assertFalse(continues_quote("الباب الاول )", "في الصلاة ،", 0))
        # أوّلُ قوسٍ فيها فتحٌ لا إغلاق
        self.assertFalse(continues_quote("( القول في الجد )", "فقال", 1))
        self.assertTrue(continues_quote(f"{FALSE} )", "وهي مع ذكور", 1))
        segs = segments([_page(1, "كتاب الفرائض\n*( القول في الجد )*\nواختلف أهل العلم في الجد مع الإخوة فقال بعضهم ( يقاسمهم الجد ما كانت\n"
                                   "المقاسمة خيرا له )\n"
                                   "تمّ الكلام .\nالباب الرابع )\nنصّ الباب")])
        self.assertEqual([["كتاب الفرائض", "القول في الجد"], ["كتاب الفرائض", "الباب الرابع"]],
                         [s["path"] for s in segs])


class RealStoreTest(unittest.TestCase):
    def test_sharh_p7_segment_is_whole(self):
        p7 = [s for s in load_store("src:al-sharh-al-kabir") if s["page"] == 7]
        self.assertEqual(1, len(p7), "مقطعُ الشرح في ص7 منقسمٌ بعنوانٍ زائف")
        self.assertIn(f"وهي مع ذكور\n{FALSE} )", p7[0]["text"])
        self.assertNotIn(FALSE, p7[0]["path"][-1])

    def test_no_false_heading_left_in_any_store(self):
        for name in ("al-mughni", "al-sharh-al-kabir", "bidayat-al-mujtahid", "al-mughni-supp"):
            paths = {s["path"][-1] for s in load_store(f"src:{name}")}
            for bad in (FALSE, "وما بقي فللخال", "رحيماً) فذكر ذلك للنبي عليه الصلاة والسلام فلم يعنف"):
                self.assertNotIn(bad, paths, f"{name}: «{bad}» ما زال عنواناً")

    def test_guard_is_green_on_the_real_store(self):
        self.assertEqual([], repath.check())


class RepathTest(unittest.TestCase):
    """الأداةُ على مخزنٍ مصغّر: الوصفةُ القديمة تعيد المخزن، والجديدُ يُكتب، والمواضعُ تنتقل بمعرّفاتها."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.store, self.claims, self.golden = d / "store", d / "claims", d / "golden.jsonl"
        _write(self.store / "raw" / "x_0.jsonl", [_page(11, RuleTest.P7, "7"), _page(12, "ويرث بالتعصيب المجرد", "8")])
        old = segments([_page(11, RuleTest.P7, "7"), _page(12, "ويرث بالتعصيب المجرد", "8")], quote_guard=False)
        _write(self.store / "x.jsonl", old)
        self.excerpt = "لا نعلم في هذا خلافا"
        self.loc = {"entity": "Locus", "id": "loc:aaaaaaaaaaaaaaaa", "source_id": "src:x",
                    "path": ["مقدمة", FALSE], "page": 7, "excerpt": self.excerpt,
                    "excerpt_hash": excerpt_hash(self.excerpt)}
        _write(self.claims / "faraid" / "x.p7.jsonl", [self.loc])
        _write(self.golden, [{"id": "g1", "locus": dict(self.loc)}])
        self.spec = Path(self.tmp.name) / "retag.jsonl"
        self.spec.write_text("", encoding="utf-8")
        self.kw = dict(store_dir=self.store, claims_dir=self.claims, golden=self.golden, retag_spec=self.spec,
                       recipes={"x": (("raw/x_*.jsonl",), "modern_addition")}, followers={})

    def tearDown(self):
        self.tmp.cleanup()

    def test_apply_moves_store_and_loci_and_is_idempotent(self):
        self.assertIsNone(verify_locus(self.loc, load_store("src:x", self.store)))
        changes = repath.apply(log=None, **self.kw)
        self.assertEqual(1, sum(c["op"] == "store" for c in changes))
        segs = load_store("src:x", self.store)
        self.assertNotIn(("مقدمة", FALSE), {tuple(s["path"]) for s in segs})
        loc = json.loads((self.claims / "faraid" / "x.p7.jsonl").read_text(encoding="utf-8"))
        self.assertEqual(["مقدمة", "باب ميراث الأب"], loc["path"])
        self.assertEqual(self.loc["id"], loc["id"])
        self.assertEqual(self.loc["excerpt_hash"], loc["excerpt_hash"])
        self.assertIsNone(verify_locus(loc, segs))
        g = json.loads(self.golden.read_text(encoding="utf-8"))
        self.assertEqual(["مقدمة", "باب ميراث الأب"], g["locus"]["path"])
        self.assertEqual([], repath.apply(log=None, **self.kw), "التشغيلُ الثاني غيّر شيئاً")

    def test_refuses_a_store_edited_by_hand(self):
        segs = load_store("src:x", self.store)
        segs[0]["text"] += " زيادةٌ باليد"
        _write(self.store / "x.jsonl", segs)
        before = (self.store / "x.jsonl").read_text(encoding="utf-8")
        with self.assertRaises(ValueError):
            repath.apply(log=None, **self.kw)
        self.assertEqual(before, (self.store / "x.jsonl").read_text(encoding="utf-8"))

    def test_text_problem_admits_only_restored_heading_lines(self):
        old = segments([_page(11, RuleTest.P7)], quote_guard=False)
        new = segments([_page(11, RuleTest.P7)])
        self.assertIsNone(repath.text_problem(old, new))
        bad = [dict(new[0], text=new[0]["text"] + "\nسطرٌ لم يكن")]
        self.assertIsNotNone(repath.text_problem(old, bad))


class RunningHeaderTest(unittest.TestCase):
    """رأسُ الصفحة الجاري «(المغني والشرح الكبير) <موضوع>» ليس عنوانَ باب (2026-10-23، لقطة المسألة:
    «كتاب الفرائض > المغني والشرح الكبير · 11»): يُطوى من النصّ كما كان، ويرث المقطعُ آخرَ عنوانٍ حقيقيّ."""
    BAB = "*( باب ميراث الجد )*"

    def _pages(self, header: str) -> list[dict]:
        return [_page(70, f"{self.BAB}\nواختلف أهل العلم في الجد مع الإخوة ."),
                _page(71, f"{header}\nفذهب أبو بكر الصديق إلى أنه يحجبهم .")]

    def test_header_alone_or_with_topic_keeps_the_real_path(self):
        for header in ("(المغني والشرح الكبير)", "( المغني والشرح الكبير )",
                       "(المغني والشرح الكبير) توريث ذوي الارحام مع الزوج والزوجة",
                       "المغنى والشرح الكبير ) أم أو جدة واختان وجدة",
                       "فروع في ميراث المفقود وأحكامه ( المغني والشرح الكبير"):
            segs = segments(self._pages(header))
            self.assertEqual([["مقدمة", "باب ميراث الجد"]] * 2, [s["path"] for s in segs], header)
            self.assertNotIn("الشرح الكبير", "\n".join(s["text"] for s in segs), "الرأسُ صار نصّاً")

    def test_header_mid_page_does_not_split_the_segment(self):
        segs = segments([_page(70, f"{self.BAB}\nأوّلُ الكلام .\n( المغني والشرح الكبير )\nتتمّةُ الكلام .")])
        self.assertEqual(1, len(segs))
        self.assertEqual("أوّلُ الكلام .\nتتمّةُ الكلام .", segs[0]["text"])

    def test_signature_is_not_a_path(self):
        """توقيعُ الملزمة «( الجزء السابع )» و«( V )» أسفلَ الصفحة (المغني ص49 وص177) كان الرأسُ يغطّيه."""
        segs = segments([_page(53, f"{self.BAB}\nكلامٌ .\n( الجزء السابع )\n( V )"),
                         _page(54, "بعده .")])
        self.assertEqual({("مقدمة", "باب ميراث الجد")}, {tuple(s["path"]) for s in segs})

    def test_real_headings_are_not_headers(self):
        self.assertFalse(running_header("باب ميراث الجد"))
        self.assertFalse(running_header("مسألة ) ( وإن استغرقت الفروض المال فلا شيء للعصبة"))
        self.assertTrue(running_header("المغني والشرح الكبير) زوجة وام واخت وجد"))
        self.assertEqual("header", heading("( المغني والشرح الكبير )")[0])

    def test_old_rule_reproduces_the_defect(self):
        segs = segments(self._pages("(المغني والشرح الكبير)"), header_guard=False)
        self.assertEqual([["مقدمة", "باب ميراث الجد"], ["مقدمة", "المغني والشرح الكبير"]], [s["path"] for s in segs])

    def test_no_header_path_left_in_any_store(self):
        for name in ("al-mughni", "al-sharh-al-kabir", "bidayat-al-mujtahid", "al-mughni-supp"):
            for s in load_store(f"src:{name}"):
                self.assertFalse(any(running_header(t) for t in s["path"][1:]), f"{name} ص{s['page']}: {s['path']}")

    def test_no_locus_path_is_a_header(self):
        from fiqhlab_factory.claims import ROOT
        for f in (ROOT / "claims").rglob("*.jsonl"):
            for ln in f.read_text(encoding="utf-8").splitlines():
                r = json.loads(ln) if ln.strip() else {}
                if r.get("entity") == "Locus":
                    self.assertFalse(any(running_header(t) for t in r.get("path", [])[1:]), f"{r['id']}: {r['path']}")


class RepathHeaderTest(unittest.TestCase):
    """مخزنٌ بُني برأس الصفحة عنواناً (‏`header_guard=False`): تعرفه `LEGACY` وتنقل مواضعَه وتسجّل علّتَه."""

    def test_apply_moves_loci_with_the_header_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            pages = RunningHeaderTest()._pages("(المغني والشرح الكبير) كيفية توريث الاخوة مع الجد")
            for p, n in zip(pages, ("66", "67")):
                p["page_label"] = n
            _write(d / "store" / "raw" / "x_0.jsonl", pages)
            _write(d / "store" / "x.jsonl", segments(pages, header_guard=False))
            excerpt = "فذهب أبو بكر الصديق إلى أنه يحجبهم"
            loc = {"entity": "Locus", "id": "loc:bbbbbbbbbbbbbbbb", "source_id": "src:x",
                   "path": ["مقدمة", "المغني والشرح الكبير) كيفية توريث الاخوة مع الجد"], "page": 67,
                   "excerpt": excerpt, "excerpt_hash": excerpt_hash(excerpt)}
            _write(d / "claims" / "faraid" / "x.jsonl", [loc])
            _write(d / "golden.jsonl", [])
            (d / "retag.jsonl").write_text("", encoding="utf-8")
            kw = dict(store_dir=d / "store", claims_dir=d / "claims", golden=d / "golden.jsonl",
                      retag_spec=d / "retag.jsonl", recipes={"x": (("raw/x_*.jsonl",), "modern_addition")},
                      followers={})
            before = load_store("src:x", d / "store")
            changes = repath.apply(log=d / "log.jsonl", stamp="2026-10-23", **kw)
            self.assertTrue(all(c["why"] == repath.WHY_HEADER for c in changes))
            got = json.loads((d / "claims" / "faraid" / "x.jsonl").read_text(encoding="utf-8"))
            self.assertEqual(["مقدمة", "باب ميراث الجد"], got["path"])
            self.assertEqual({k: v for k, v in loc.items() if k != "path"}, {k: v for k, v in got.items() if k != "path"})
            after = load_store("src:x", d / "store")
            self.assertEqual([s["text"] for s in before], [s["text"] for s in after], "تغيّر النصّ")
            log = [json.loads(ln) for ln in (d / "log.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual({repath.WHY_HEADER}, {r["why"] for r in log})
            self.assertEqual([], repath.apply(log=None, **kw), "التشغيلُ الثاني غيّر شيئاً")


class InlineQuoteTest(unittest.TestCase):
    """سطرُ متنٍ فيه آيةٌ مقوَّسة ليس عنواناً (2026-10-23، ص63 من المغني): «والزوجة ثبت بقوله تعالى ( ولهن
    الربع مما تركتم )» صار مسارَ ص63–64. ومسحُ الوصفتين: سطرٌ في المغني وخمسةٌ في بداية المجتهد."""
    P63 = "والزوجة ثبت بقوله تعالى ( ولهن الربع مما تركتم )"
    BAB = "*( باب ميراث الزوجين )*"

    def _pages(self):
        return [_page(67, f"{self.BAB}\nوالزوج ثبت ميراثه بقوله تعالى ( ولكم نصف ما ترك أزواجكم )\n{self.P63}\nوهذا مجمع عليه .", "63")]

    def test_p63_is_text_not_heading(self):
        self.assertIsNone(heading(self.P63))
        segs = segments(self._pages())
        self.assertEqual([["مقدمة", "باب ميراث الزوجين"]], [s["path"] for s in segs])
        self.assertIn(self.P63, segs[0]["text"])

    def test_old_rule_reproduces_the_defect(self):
        self.assertEqual(("bab", "والزوجة ثبت بقوله تعالى ( ولهن الربع مما تركتم"), heading(self.P63, aside_guard=False))
        segs = segments(self._pages(), aside_guard=False)
        self.assertEqual(["مقدمة", "والزوجة ثبت بقوله تعالى ( ولهن الربع مما تركتم"], segs[-1]["path"])

    def test_same_shape_elsewhere(self):
        for ln in ("تعالى (فاسعوا الى ذكر الله) وقالوا هو الخطبة .", "الشهير بـ ( ابن رشد الحفيد ) المتوفى",
                   "الشهير ﴿ بابن رشد الحفيد ﴾ المتوفى", "ه والزوجة ثبت بقوله تعالى ( ولهن الربع مما تركتم ) ه"):
            self.assertIsNone(heading(ln), ln)

    def test_real_headings_stay(self):
        """المؤطَّرُ يُفتح بقوسه، وما أوّلُه كلمةٌ بنيويّة يبقى، والقوسُ الأوّلُ إغلاقاً يبقى، ورأسُ الصفحة يبقى رأساً."""
        for ln, want in (("*( باب ميراث الجد )*", "bab"), ("( القول في الجد )", "bab"),
                         ("مسئلة ) قال ( والجدة ترث وابنها حي )", "bab"), ("فصل ( في الرد )", "bab"),
                         ("مسألة ) ( وإن استغرقت الفروض المال فلا شيء للعصبة )", "bab"),
                         ("الباب الخامس ﴿", "bab"), ("بيان من يرث من الرجال والنساء ( المغني والشرح الكبير )", "header")):
            self.assertEqual(want, (heading(ln) or ("",))[0], ln)

    def test_no_inline_quote_path_left_in_any_store(self):
        from fiqhlab_factory.ingest import inline_quote
        for name in ("al-mughni", "al-sharh-al-kabir", "bidayat-al-mujtahid", "al-mughni-supp"):
            for s in load_store(f"src:{name}"):
                self.assertFalse(any(inline_quote(t + " )") for t in s["path"][1:]), f"{name} ص{s['page']}: {s['path']}")

    def test_apply_moves_loci_with_the_aside_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            pages = self._pages() + [_page(68, "وللزوجة الربع إن لم يكن ولد .", "64")]
            _write(d / "store" / "raw" / "x_0.jsonl", pages)
            _write(d / "store" / "x.jsonl", segments(pages, aside_guard=False))
            excerpt = "وللزوجة الربع إن لم يكن ولد"
            loc = {"entity": "Locus", "id": "loc:cccccccccccccccc", "source_id": "src:x",
                   "path": ["مقدمة", "والزوجة ثبت بقوله تعالى ( ولهن الربع مما تركتم"], "page": 64,
                   "excerpt": excerpt, "excerpt_hash": excerpt_hash(excerpt)}
            _write(d / "claims" / "faraid" / "x.jsonl", [loc])
            _write(d / "golden.jsonl", [])
            (d / "retag.jsonl").write_text("", encoding="utf-8")
            kw = dict(store_dir=d / "store", claims_dir=d / "claims", golden=d / "golden.jsonl",
                      retag_spec=d / "retag.jsonl", recipes={"x": (("raw/x_*.jsonl",), "modern_addition")},
                      followers={})
            changes = repath.apply(log=d / "log.jsonl", stamp="2026-10-23", **kw)
            self.assertTrue(changes and all(c["why"] == repath.WHY_ASIDE for c in changes))
            got = json.loads((d / "claims" / "faraid" / "x.jsonl").read_text(encoding="utf-8"))
            self.assertEqual(["مقدمة", "باب ميراث الزوجين"], got["path"])
            self.assertEqual({k: v for k, v in loc.items() if k != "path"}, {k: v for k, v in got.items() if k != "path"})
            self.assertIn(self.P63, load_store("src:x", d / "store")[0]["text"], "سطرُ الآية لم يُسترجع نصّاً")
            self.assertEqual([], repath.apply(log=None, **kw), "التشغيلُ الثاني غيّر شيئاً")


class LongHeaderTest(unittest.TestCase):
    """رأسُ الصفحة الطويل يُطوى مهما طال (2026-10-23): موضوعُه فوق 70 حرفاً أو 10 كلمات أو فيه رقمُ الصفحة
    فلم يكن «مؤطّراً» عند `heading`، فبقي 107 أسطرٍ في نصّ متن المغني (منها «المغنى» ص74 وص104 وص189)
    وسطرٌ في المخزن المكمِّل ص122."""
    BAB = "*( باب ميراث الجد )*"
    LONG = ("(المغني والشرح الكبير) حكم ما اذا غرق أخوان أحدهما مولى زيد والآخر مولى عمرو",   # كلماتٌ فوق 10
            "(المغنى والشرح الكبير) حكم ما اذا غرق أخوان أحدهما مولى زيد والآخر مولى عمرو",    # ص189
            "حكم ما إذا كان بنت أخ لام وبنت ابن أخ لاب (المغنى والشرح الكبير)",              # ص104
            "٤٢\tالقسمة على قراريط الدينار\t( المغني والشرح الكبير )",                        # رقمُ الصفحة أوّلَه
            "( المغني والشرح الكبير ) فروع تتعلق بالميراث في النكاح الفاسد ٢١٥",              # ورقمُها آخرَه
            "حكم ما اذا كان أربع إخوة قتل أكبرهم الثاني إلخ (المغني والشرح الكبير",           # قوسُ الإغلاق ساقط
            "المغني والشرح الكبير) فروع في ميراث المفقود وأحكامها")                           # قوسُ الفتح ساقط

    def test_long_headers_are_folded(self):
        from fiqhlab_factory.ingest import long_running_header
        for ln in self.LONG:
            self.assertTrue(long_running_header(ln), ln)
            self.assertEqual("header", (heading(ln) or ("",))[0], ln)
            segs = segments([_page(70, f"{self.BAB}\nأوّلُ الكلام .\n{ln}\nتتمّةُ الكلام .")])
            self.assertEqual([("مقدمة", "باب ميراث الجد")], [tuple(s["path"]) for s in segs], ln)
            self.assertEqual("أوّلُ الكلام .\nتتمّةُ الكلام .", segs[0]["text"], ln)

    def test_old_rule_reproduces_the_defect(self):
        for ln in self.LONG[:5]:   # (السطران الأخيران قصيران: كانت القاعدةُ القديمة تطويهما)
            self.assertIsNone(heading(ln, long_header=False), ln)
            segs = segments([_page(70, f"{self.BAB}\n{ln}\nكلام .")], long_header_guard=False)
            self.assertIn(ln.strip(), segs[0]["text"])

    def test_the_edition_name_mid_line_is_not_a_header(self):
        """أضيقُ قاعدة: الاسمُ على طرف السطر ملاصقاً قوسَه — لا في أثنائه، ولا بلا قوس."""
        from fiqhlab_factory.ingest import long_running_header
        for ln in ("قال صاحب المغني والشرح الكبير في هذا الموضع كذا",
                   "ذكره في (المغني والشرح الكبير) وغيره من كتب المذهب",
                   "المغني والشرح الكبير كتابان", "باب ميراث الجد", "( القول في الجد )"):
            self.assertFalse(long_running_header(ln), ln)


    def test_no_running_header_line_left_in_author_text(self):
        from fiqhlab_factory.ingest import RUNNING_HEADER_RE
        for name in ("al-mughni", "al-mughni-supp", "bidayat-al-mujtahid"):
            for s in load_store(f"src:{name}"):
                if s.get("origin", "author") == "author":
                    bad = [ln for ln in s["text"].split("\n") if RUNNING_HEADER_RE.search(ln)]
                    self.assertEqual([], bad, f"{name} ص{s['page']}")

    def test_text_problem_admits_only_folded_header_lines(self):
        pages = [_page(70, f"{self.BAB}\nأوّلُ الكلام .\n{self.LONG[0]}\nتتمّةُ الكلام .")]
        old, new = segments(pages, long_header_guard=False), segments(pages)
        self.assertIsNone(repath.text_problem(old, new))
        self.assertIn("سقط", repath.text_problem(old, [dict(new[0], text="أوّلُ الكلام .")]))
        # ⛔ لا يسقط إلا سطرٌ على طرفه اسمُ الطبعة: لا سطرُ متن، ولا سطرٌ ذُكر الاسمُ في أثنائه
        for ln in ("أوّلُ الكلام .", "ذكره في (المغني والشرح الكبير) وغيره من كتب المذهب"):
            self.assertFalse(repath._folded(ln), ln)

    def test_header_after_an_open_quote_is_folded(self):
        """ص207 من المغني: «المغني والشرح الكبير) فروع في ميراث المفقود وأحكامها» بعد قوسٍ مفتوح أوّلُ قوسٍ فيه
        إغلاقٌ فعدّه `continues_quote` تتمّةً فبقي نصّاً — ورأسُ الطبعة على طرف السطر لا يكون تتمّة."""
        ln = self.LONG[-1]
        pages = [_page(70, f"{self.BAB}\nقال ( والمفقود يوقف ماله"), _page(71, f"{ln}\nحتى يعلم موته فيقسم بين ورثته .")]
        self.assertIn(ln, "\n".join(s["text"] for s in segments(pages, long_header_guard=False)))
        segs = segments(pages)
        self.assertEqual("قال ( والمفقود يوقف ماله\nحتى يعلم موته فيقسم بين ورثته .", "\n".join(s["text"] for s in segs))
        self.assertEqual({("مقدمة", "باب ميراث الجد")}, {tuple(s["path"]) for s in segs})
        old = segments(pages, long_header_guard=False)
        self.assertIsNone(repath.text_problem(old, segs))

    def test_apply_folds_store_and_follower_text_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            pages = [_page(70, f"{self.BAB}\nأوّلُ الكلام .\n{self.LONG[0]}\nتتمّةُ الكلام .", "66"),
                     _page(71, f"{self.LONG[2]}\nفذهب أبو بكر الصديق إلى أنه يحجبهم .", "67")]
            _write(d / "store" / "raw" / "x_0.jsonl", pages)
            old = segments(pages, long_header_guard=False)
            _write(d / "store" / "x.jsonl", old)
            _write(d / "store" / "x-supp.jsonl",
                   [{"path": ["مقدمة", "باب ميراث الجد"], "page": 68, "leaf": 68, "origin": "author",
                     "text": "١٢٢ أحكام ميراث ابن الملاعنة (المغني والشرح الكبير)\nنصُّ المكمِّل ."}])
            excerpt = "فذهب أبو بكر الصديق إلى أنه يحجبهم"
            loc = {"entity": "Locus", "id": "loc:dddddddddddddddd", "source_id": "src:x",
                   "path": ["مقدمة", "باب ميراث الجد"], "page": 67, "excerpt": excerpt,
                   "excerpt_hash": excerpt_hash(excerpt)}
            _write(d / "claims" / "faraid" / "x.jsonl", [loc])
            _write(d / "golden.jsonl", [])
            (d / "retag.jsonl").write_text("", encoding="utf-8")
            kw = dict(store_dir=d / "store", claims_dir=d / "claims", golden=d / "golden.jsonl",
                      retag_spec=d / "retag.jsonl", recipes={"x": (("raw/x_*.jsonl",), "modern_addition")},
                      followers={"x-supp": "x"})
            changes = repath.apply(log=d / "log.jsonl", stamp="2026-10-23", **kw)
            self.assertTrue(changes and all(c["why"] == repath.WHY_LONG for c in changes))
            self.assertEqual([2, 1], [c["folded_headers"] for c in changes])
            new = load_store("src:x", d / "store")
            self.assertEqual([(s["path"], s["page"]) for s in old], [(s["path"], s["page"]) for s in new])
            self.assertNotIn("الشرح الكبير", "\n".join(s["text"] for s in new))
            self.assertEqual("نصُّ المكمِّل .", load_store("src:x-supp", d / "store")[0]["text"])
            self.assertEqual(loc, json.loads((d / "claims" / "faraid" / "x.jsonl").read_text(encoding="utf-8")))
            self.assertIsNone(verify_locus(loc, new))
            self.assertEqual([], repath.apply(log=None, **kw), "التشغيلُ الثاني غيّر شيئاً")


if __name__ == "__main__":
    unittest.main()
