"""التحقّقُ بورقةٍ عمياء وثلاثة حكّام للسبب والحوافّ (سابقة 2026-10-02 · D-048 · D-094 · D-097).

كلُّ اختبارٍ هنا يحاول تمريرَ ما لا يستحقّ الكتابة: حَكَمٌ مرّت عليه مزوّرة، أو حكّامٌ أقلُّ من ثلاثة،
أو بندٌ بلا حكم، أو خلافٌ بين الحكّام، أو ورقةٌ تُطبَّق مرّتين — ولا يُكتب في الدعاوى إلا ما أجمعوا عليه.
"""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import edges_harvest as eh
from fiqhlab_factory import sabab
from fiqhlab_factory.arabic import normalize
from fiqhlab_factory.claims import load
try:
    from test_edges_harvest import rows_for
except ImportError:      # تشغيلٌ بالاسم المنقّط من جذر المصنع
    from tests.test_edges_harvest import rows_for

SABAB_PAGES = {
    7: "وقال احمد ينتظر به تمام تسعين سنه من يوم ولد * وسبب اختلافهم تعارض القياس والنظر في الترجيح عند اهل العلم *",
    8: "ويسقط الاخوه لام بالجد في قول الجميع * وسبب الخلاف من اقرب نسبا واقوى تعصيبا عندهم في ذلك *",
    9: "للزوج النصف وللام الثلث وللجد السدس",
}


def judge_files(sheet: Path, key: Path, names=("A", "B", "C"), flip: dict | None = None):
    """حكّامٌ يردّون المزوّرات ويقبلون الحقيقيّ، إلا ما في `flip` = {الحَكَم: {المعرّف: الحكم}}."""
    items = json.loads(key.read_text(encoding="utf-8"))["items"]
    for n in names:
        over = (flip or {}).get(n, {})
        rows = [{"id": cid, "verdict": over.get(cid, "accept" if v["kind"] == "real" else "reject"), "why": "اختبار"}
                for cid, v in items.items() if over.get(cid) != "MISSING"]
        (sheet / f"judge_{n}.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    return items


class Base(unittest.TestCase):
    pages = None

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.store = rows_for(self.root, self.pages)
        (self.root / "qa").mkdir()
        self.queue = self.root / "qa" / "review_queue.jsonl"
        self.out = self.root / "qa" / "verify_fleet" / "d"
        self.sheet = self.out / self.what
        self.key = self.out / f"{self.what}.key.json"

    def tearDown(self):
        self.tmp.cleanup()

    def claims_text(self) -> str:
        return "".join(f.read_text(encoding="utf-8") for f in sorted((self.root / "claims").rglob("*.jsonl")))

    def real_ids(self, items):
        return [cid for cid, v in items.items() if v["kind"] == "real"]


class SababSheetTest(Base):
    what = "sabab"
    pages = SABAB_PAGES

    def setUp(self):
        super().setUp()
        self.cand = self.root / "qa" / "sabab_candidates.jsonl"
        sabab.write_candidates(sabab.harvest("p", ["bk"], claims_dir=self.root / "claims", store=self.store),
                               self.cand)

    def export(self, **kw):
        return sabab.export_sheet("p", self.sheet, self.key, root=self.root, candidates=self.cand,
                                  store=self.store, forged=4, **kw)

    def apply(self, **kw):
        return sabab.apply_sheet("p", self.sheet, self.key, root=self.root, candidates=self.cand, **kw)

    def test_sheet_is_blind_and_forgeries_are_of_three_kinds(self):
        res = self.export()
        self.assertEqual((1, 4), (res["real"], res["forged"]))
        sheet = json.loads((self.sheet / "batch_01.json").read_text(encoding="utf-8"))
        items = json.loads(self.key.read_text(encoding="utf-8"))["items"]
        self.assertTrue((self.sheet / "BRIEF.md").exists())
        self.assertFalse(any("kind" in x or "ident" in x for x in sheet))      # لا يرى الحَكَمُ ما يفرّق
        self.assertEqual({"real", "type", "other_masala"}, {v["kind"] for v in items.values()})
        for x in sheet:
            if items[x["id"]]["kind"] == "other_masala":                       # المقتطفُ ليس في صفحته
                self.assertNotIn(normalize(x["excerpt"]), normalize(x["context"]))
            else:
                self.assertIn(normalize(x["excerpt"]), normalize(x["context"]))
        self.assertEqual(sheet, json.loads((self.sheet / "batch_01.json").read_text(encoding="utf-8")))
        before = (self.sheet / "batch_01.json").read_bytes()
        self.export()
        self.assertEqual(before, (self.sheet / "batch_01.json").read_bytes())  # حتميّةٌ بالبذرة

    def test_key_inside_the_sheet_is_refused(self):
        with self.assertRaises(SystemExit):
            sabab.export_sheet("p", self.sheet, self.sheet / "k.key.json", root=self.root,
                               candidates=self.cand, store=self.store, forged=4)

    def test_unanimous_acceptance_writes_a_verified_sabab(self):
        self.export()
        judge_files(self.sheet, self.key)
        rep = self.apply()
        self.assertTrue(rep["pass"] and rep["applied"])
        c = load(self.root / "claims")
        (s,) = c.of("Sabab")
        self.assertEqual(("masala:p.b1.mafqud", "taarud_adilla"), (s["masala_id"], s["type"]))
        self.assertEqual([], sabab.unverified_sabab(c))
        claim = c.entities[s["claims"][0]]
        self.assertEqual(["panel:anthropic:claude-agent"], claim["verifier"]["models"])

    def test_a_judge_who_passes_a_forgery_blocks_everything(self):
        self.export()
        items = json.loads(self.key.read_text(encoding="utf-8"))["items"]
        forged = next(cid for cid, v in items.items() if v["kind"] != "real")
        judge_files(self.sheet, self.key, flip={"B": {forged: "accept"}})      # 3/4 = 75٪ < 85٪
        before = self.claims_text()
        rep = self.apply()
        self.assertFalse(rep["pass"] or rep["applied"])
        self.assertFalse(rep["judges"]["B"]["pass"])
        self.assertEqual(before, self.claims_text())
        self.assertFalse(self.queue.exists())

    def test_two_judges_are_not_a_panel(self):
        self.export()
        judge_files(self.sheet, self.key, names=("A", "B"))
        rep = self.apply()
        self.assertFalse(rep["pass"])
        self.assertEqual([], load(self.root / "claims").of("Sabab"))

    def test_an_unanswered_item_fails_its_judge(self):
        self.export()
        items = json.loads(self.key.read_text(encoding="utf-8"))["items"]
        judge_files(self.sheet, self.key, flip={"C": {self.real_ids(items)[0]: "MISSING"}})
        self.assertFalse(self.apply()["pass"])
        self.assertEqual([], load(self.root / "claims").of("Sabab"))

    def test_split_vote_goes_to_queue_and_is_not_written(self):
        self.export()
        items = json.loads(self.key.read_text(encoding="utf-8"))["items"]
        judge_files(self.sheet, self.key, flip={"A": {self.real_ids(items)[0]: "abstain"}})
        rep = self.apply()
        self.assertTrue(rep["pass"])
        self.assertEqual([], load(self.root / "claims").of("Sabab"))
        (q,) = [json.loads(ln) for ln in self.queue.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(sabab.REJECTED, q["why"])
        self.assertEqual("abstain", q["verifier"]["votes"]["A"])

    def test_queued_rejection_is_lifted_by_unanimous_panel(self):
        """ما ردّه المحقّقُ قبلُ يُعرض على الحكّام (ثالثٌ عند الخلاف)، فإن أجمعوا على قبوله خرج من الطابور."""
        (r,) = sabab.pending("p", self.cand, self.root)
        self.queue.write_text(json.dumps({"why": sabab.REJECTED, "masala": r["masala_id"], "excerpt": r["excerpt"],
                                          "type": r["suggested_type"]}, ensure_ascii=False) + "\n", encoding="utf-8")
        self.assertEqual(0, sabab.verify("p", candidates=self.cand, root=self.root, ver=object())["asked"])
        self.export()
        judge_files(self.sheet, self.key)
        self.assertEqual(1, self.apply()["stats"]["accepted"])
        self.assertEqual("", self.queue.read_text(encoding="utf-8"))
        self.assertEqual(1, len(load(self.root / "claims").of("Sabab")))

    def test_sheet_is_never_applied_twice(self):
        self.export()
        judge_files(self.sheet, self.key)
        self.apply()
        with self.assertRaises(SystemExit):
            self.apply()

    def test_dry_run_writes_nothing(self):
        self.export()
        judge_files(self.sheet, self.key)
        before = self.claims_text()
        rep = self.apply(dry_run=True)
        self.assertTrue(rep["pass"])
        self.assertFalse(rep["applied"])
        self.assertEqual(before, self.claims_text())
        self.assertFalse(self.key.with_name("sabab.report.json").exists())


class EdgeSheetTest(Base):
    what = "edges"

    def setUp(self):
        super().setUp()
        self.cand = self.root / "qa" / "edge_candidates.jsonl"
        eh.write_candidates(eh.harvest("p", ["bk"], claims_dir=self.root / "claims", store=self.store), self.cand)

    def export(self):
        return eh.export_sheet("p", self.sheet, self.key, root=self.root, candidates=self.cand,
                               store=self.store, forged=4)

    def apply(self):
        return eh.apply_sheet("p", self.sheet, self.key, root=self.root, candidates=self.cand)

    def test_forgeries_invert_kind_or_direction_or_move_the_excerpt(self):
        res = self.export()
        self.assertEqual((3, 4), (res["real"], res["forged"]))
        sheet = {x["id"]: x for x in json.loads((self.sheet / "batch_01.json").read_text(encoding="utf-8"))}
        items = json.loads(self.key.read_text(encoding="utf-8"))["items"]
        real = [sheet[cid] for cid in self.real_ids(items)]
        for cid, v in items.items():
            x = sheet[cid]
            if v["kind"] == "type":                     # لا تطابق دعوى مزوّرةٌ دعوى بندٍ حقيقيّ
                self.assertFalse(any((x["claim"], x["question"], x.get("target_question")) ==
                                     (y["claim"], y["question"], y.get("target_question")) for y in real))
            if v["kind"] == "other_masala":
                self.assertNotIn(normalize(x["excerpt"]), normalize(x["context"]))

    def test_unanimous_edges_are_written_and_ship(self):
        self.export()
        judge_files(self.sheet, self.key)
        rep = self.apply()
        self.assertEqual(3, rep["stats"]["accepted"])
        c = load(self.root / "claims")
        self.assertEqual({"applies_qaida", "takhrij_on", "exception_of"}, {e["type"] for e in c.of("Edge")})
        self.assertEqual([], eh.unverified_edges(c))

    def test_forgery_passed_by_one_judge_writes_nothing(self):
        self.export()
        items = json.loads(self.key.read_text(encoding="utf-8"))["items"]
        forged = next(cid for cid, v in items.items() if v["kind"] == "type")
        judge_files(self.sheet, self.key, flip={"C": {forged: "accept"}})
        self.assertFalse(self.apply()["pass"])
        self.assertEqual([], load(self.root / "claims").of("Edge"))
        self.assertFalse(self.queue.exists())

    def test_one_dissent_sends_that_edge_to_queue_only(self):
        self.export()
        items = json.loads(self.key.read_text(encoding="utf-8"))["items"]
        target = self.real_ids(items)[0]
        judge_files(self.sheet, self.key, flip={"B": {target: "reject"}})
        rep = self.apply()
        self.assertEqual((2, 1), (rep["stats"]["accepted"], rep["stats"]["rejected"]))
        (q,) = [json.loads(ln) for ln in self.queue.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(eh.REJECTED, q["why"])
        self.assertEqual(2, len(load(self.root / "claims").of("Edge")))

    def test_key_of_another_sheet_is_refused(self):
        self.export()
        judge_files(self.sheet, self.key)
        with self.assertRaises(SystemExit):
            sabab.apply_sheet("p", self.sheet, self.key, root=self.root, candidates=self.cand)


if __name__ == "__main__":
    unittest.main()
