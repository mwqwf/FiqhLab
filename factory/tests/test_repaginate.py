"""ترقيمُ الأوراق التي كرّرها المسحُ (D-154): الصفحةُ المعروضة = الصفحةُ المطبوعة في ورقتها.

⛔ قيس 2026-10-23: مسحُ المغني ج7 كرّر ص124 (الورقتان 126 و128) وص125 (127 و129) وأسقط ص122 وص123،
فصحّح `ingest` القراءتين الصحيحتين بإزاحة الأغلبية إلى ص122 وص123، وعُرضت 7 مواضع (12 دعوى) بصفحةٍ
لا وجود لها في المسح. كلُّ اختبارٍ هنا يمنع وجهاً من رجوع ذلك.
"""
import difflib
import glob
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import repaginate
from fiqhlab_factory.ingest import segments
from fiqhlab_factory.ocr_gemini import shape
from fiqhlab_factory.trust import excerpt_hash

FACTORY = Path(__file__).resolve().parents[1]
STORE = FACTORY / "store"
KITAB = ["كتاب الفرائض"]


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def _raw_mughni() -> list[dict]:
    pages = [json.loads(ln) for f in sorted(glob.glob(str(STORE / "raw" / "mughni7_gemini_*.jsonl")))
             for ln in Path(f).read_text(encoding="utf-8").splitlines() if ln.strip()]
    return [{**p, **shape(p)} for p in pages]


class RealStoreTest(unittest.TestCase):
    def test_duplicated_leaves_carry_their_printed_page(self):
        pages = {}
        for s in _jsonl(STORE / "al-mughni.jsonl"):
            pages.setdefault(s["leaf"], set()).add(s["page"])
        self.assertEqual({121}, pages[125])
        self.assertEqual({124}, pages[126])
        self.assertEqual({125}, pages[127])
        self.assertEqual({124}, pages[128])
        self.assertEqual({125}, pages[129])
        self.assertEqual({126}, pages[130])
        self.assertFalse({122, 123} & set().union(*pages.values()), "ص122 وص123 غائبتان عن المسح")

    def test_near_identical_leaves_share_one_page(self):
        """ورقتان نصُّهما واحدٌ (تكرارُ المسح) لا تحملان رقمي صفحتين — وهذا ما أخفته الإزاحة."""
        raw = {p["leaf"]: p.get("body") or "" for p in _raw_mughni()}
        pages = {}
        for s in _jsonl(STORE / "al-mughni.jsonl"):
            pages.setdefault(s["leaf"], set()).add(s["page"])
        def grams(t):
            w = t.split()
            return {tuple(w[i:i + 3]) for i in range(len(w) - 2)}

        g = {lf: grams(t[:1500]) for lf, t in raw.items()}
        dups = []
        for a in sorted(raw):
            for b in range(a + 1, a + 5):
                x, y = raw[a][:1500], raw.get(b, "")[:1500]
                if len(x) > 200 and len(y) > 200 and len(g[a] & g[b]) > 0.3 * min(len(g[a]), len(g[b])):
                    if difflib.SequenceMatcher(None, x, y, autojunk=False).ratio() > 0.6:
                        dups.append((a, b))
                        self.assertEqual(pages[a], pages[b], f"الورقتان {a} و{b} نسختان والصفحتان مختلفتان")
        self.assertEqual([(126, 128), (127, 129)], dups)

    def test_reingest_with_pins_reproduces_the_store_numbering(self):
        got = {(s["leaf"], s["page"]) for s in segments(_raw_mughni(), "other_work", repaginate.pins("al-mughni"))}
        want = {(s["leaf"], s["page"]) for s in _jsonl(STORE / "al-mughni.jsonl")}
        self.assertEqual(want, got)
        # وبلا التثبيت ترجع الإزاحةُ — فالتثبيتُ هو ما يمنعها
        bare = {(s["leaf"], s["page"]) for s in segments(_raw_mughni(), "other_work")}
        self.assertIn((126, 122), bare)

    def test_guard_is_green_and_tool_is_idempotent(self):
        self.assertEqual([], repaginate.check())
        self.assertEqual([], repaginate.apply(dry_run=True))


class IngestPinTest(unittest.TestCase):
    def test_majority_offset_overrides_a_true_read_unless_pinned(self):
        # الورقتان 6 و7 نسختا 4 و5، وصفحتا 2 و3 ساقطتان: القراءةُ «4» و«5» صحيحةٌ وتخالف الإزاحة
        reads = [(5, 1), (6, 4), (7, 5), (8, 4), (9, 5), (10, 6), (11, 7), (12, 8)]
        pages = [{"leaf": lf, "page_label": str(n), "body": f"نص {lf}"} for lf, n in reads]
        self.assertEqual([1, 2, 3, 4, 5, 6, 7, 8], [s["page"] for s in segments(pages)])
        self.assertEqual([1, 4, 5, 4, 5, 6, 7, 8], [s["page"] for s in segments(pages, pinned={6: 4, 7: 5})])


TEXT_A = "قال ابن قدامة الرد على ذوي الفروض أولى من بيت المال"
TEXT_B = "وقال زيد الباقي لبيت المال"


class ToolTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.store = self.tmp / "store"
        self.claims = self.tmp / "claims"
        self.retag = self.tmp / "store_retag.jsonl"
        _write(self.retag, [])
        _write(self.store / "bk.jsonl", [
            {"path": KITAB, "page": 1, "leaf": 5, "origin": "author", "text": "أول"},
            {"path": KITAB, "page": 2, "leaf": 6, "origin": "author", "text": TEXT_A},
            {"path": KITAB, "page": 4, "leaf": 8, "origin": "author", "text": TEXT_A},
            {"path": KITAB, "page": 5, "leaf": 9, "origin": "author", "text": TEXT_B},
        ])
        self.loc = {"entity": "Locus", "id": "loc:aaaaaaaaaaaaaaaa", "source_id": "src:bk", "path": KITAB,
                    "page": 2, "excerpt": TEXT_A, "excerpt_hash": excerpt_hash(TEXT_A)}
        self.other = {"entity": "Locus", "id": "loc:bbbbbbbbbbbbbbbb", "source_id": "src:bk", "path": KITAB,
                      "page": 5, "excerpt": TEXT_B, "excerpt_hash": excerpt_hash(TEXT_B)}
        claim = {"entity": "Claim", "id": "claim:cccccccccccccccc", "locus_ids": [self.loc["id"]]}
        _write(self.claims / "x.jsonl", [self.loc, self.other, claim])
        self.spec = self.tmp / "repaginate.jsonl"
        _write(self.spec, [{"store": "bk", "leaf": 6, "from": 2, "to": 4, "why": "اختبار", "verified": "صورة"}])
        self.log = self.tmp / "log.jsonl"

    def _apply(self, **kw):
        return repaginate.apply(self.spec, self.store, self.claims, self.retag, self.log, **kw)

    def test_moves_page_keeps_id_and_excerpt_and_logs(self):
        changes = self._apply()
        self.assertEqual({"store": 1, "locus": 1}, {op: sum(c["op"] == op for c in changes) for op in ("store", "locus")})
        rows = _jsonl(self.claims / "x.jsonl")
        self.assertEqual(4, rows[0]["page"])
        self.assertEqual({k: v for k, v in self.loc.items() if k != "page"}, {k: v for k, v in rows[0].items() if k != "page"})
        self.assertEqual(self.other, rows[1])
        self.assertEqual([4], [s["page"] for s in _jsonl(self.store / "bk.jsonl") if s["leaf"] == 6])
        log = _jsonl(self.log)
        self.assertEqual(["claim:cccccccccccccccc"], [r for r in log if r["op"] == "locus"][0]["claims"])
        self.assertTrue(all(r["why"] for r in log))
        self.assertEqual([], self._apply())            # معادٌ بلا أثر
        self.assertEqual(len(log), len(_jsonl(self.log)))
        self.assertEqual([], repaginate.check(self.spec, self.store, self.claims))

    def test_guard_sees_a_reingest_that_lost_the_pin(self):
        self._apply()
        segs = _jsonl(self.store / "bk.jsonl")
        segs[1]["page"] = 2
        _write(self.store / "bk.jsonl", segs)
        self.assertTrue(repaginate.check(self.spec, self.store, self.claims))

    def test_refuses_a_leaf_on_a_third_page(self):
        segs = _jsonl(self.store / "bk.jsonl")
        segs[1]["page"] = 3
        _write(self.store / "bk.jsonl", segs)
        before = (self.claims / "x.jsonl").read_text(encoding="utf-8")
        with self.assertRaises(ValueError):
            self._apply()
        self.assertEqual(before, (self.claims / "x.jsonl").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
