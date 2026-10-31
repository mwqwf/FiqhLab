"""MH.3 (D-276): فهرسُ مواضع الحديث المقبول في كتب التخريج — عباراتٌ حتميّة، ومواضعُ بلا نصّ، وبلا انتقاء."""
import unittest

from fiqhlab_factory import takhrij
from fiqhlab_factory.arabic import normalize

T = {"dalil_id": "dalil:faraid.hadith.x1", "pack": "faraid", "query": "لا يرث القاتل شيا", "fallback": "لا يرث القاتل"}


def hit(book=1, page=10, death=852, loc="body", kind="phrase"):
    return {"bookId": book, "pageId": page, "part": "3", "page": 192, "authorDeath": death,
            "book": "كتاب", "author": "مؤلف", "location": loc, "match": {"kind": kind}}


def raw(query, status="ok", hits=()):
    return {"dalil_id": T["dalil_id"], "query": query,
            "response": {"status": status, "coverage": {"completeness": "partial"}, "hits": list(hits)}}


class TargetsTest(unittest.TestCase):
    def test_every_target_is_an_accepted_hadith_with_a_deterministic_query(self):
        rows = takhrij.targets()
        self.assertTrue(rows)
        self.assertEqual(rows, takhrij.targets())                       # حتميّ
        self.assertEqual([r["dalil_id"] for r in rows], sorted(r["dalil_id"] for r in rows))
        for r in rows:
            self.assertTrue(r["dalil_id"].startswith("dalil:") and ".hadith." in r["dalil_id"], r)
            words = normalize(r["matn"]).split()
            if "query" in r:
                self.assertEqual(" ".join(words[:takhrij.QUERY_WORDS]), r["query"])
                if "fallback" in r:
                    self.assertEqual(" ".join(words[:takhrij.MIN_QUERY_WORDS]), r["fallback"])
            else:
                self.assertLess(len(words), takhrij.MIN_QUERY_WORDS)
                self.assertIn("skip", r)


class LocateTest(unittest.TestCase):
    def test_only_body_phrase_hits_of_early_authors_are_kept_and_without_text(self):
        locs, cover = takhrij.locate([raw(T["query"], hits=[
            hit(1, 10), hit(1, 10), hit(2, 20, loc="footnote"), hit(3, 30, death=1200), hit(4, 40, kind="words")])], [T])
        self.assertEqual([("sh:1:10", "primary")], [(l["ref"], l["via"]) for l in locs])
        self.assertNotIn("snippet", locs[0])
        self.assertEqual(1, cover[0]["located"])

    def test_fallback_counts_only_when_the_first_query_was_empty(self):
        locs, cover = takhrij.locate([raw(T["query"], status="empty"), raw(T["fallback"], hits=[hit()])], [T])
        self.assertEqual(["fallback"], [l["via"] for l in locs])
        self.assertEqual(("fallback", "empty"), (cover[0]["via"], cover[0]["primary_status"]))
        with self.assertRaises(SystemExit):     # ⛔ لا انتقاء بين ردّين قائمين
            takhrij.locate([raw(T["query"], hits=[hit()]), raw(T["fallback"], hits=[hit(9, 9)])], [T])

    def test_unknown_query_is_refused_and_outage_is_not_absence(self):
        with self.assertRaises(SystemExit):
            takhrij.locate([raw("عبارة اخرى")], [T])
        _, cover = takhrij.locate([raw(T["query"], status="unavailable")], [T])
        self.assertEqual(("unavailable", 0), (cover[0]["status"], cover[0]["located"]))
        _, cover = takhrij.locate([], [T])
        self.assertEqual("not_searched", cover[0]["status"])


class AliasTest(unittest.TestCase):
    """D-278: العبارةُ البديلةُ المراجَعة لا تُقبل إلا بعد خلوّ ما قبلها كلِّه — لا انتقاء."""
    TA = {**T, "alt": "لا يرث القاتل شيئا"}

    def test_alt_counts_only_when_primary_and_fallback_were_empty(self):
        locs, cover = takhrij.locate([raw(T["query"], status="empty"), raw(T["fallback"], status="empty"),
                                      raw(self.TA["alt"], hits=[hit()])], [self.TA])
        self.assertEqual(("alt", 1), (cover[0]["via"], cover[0]["located"]))
        self.assertEqual(self.TA["alt"], locs[0]["query"])
        with self.assertRaises(SystemExit):
            takhrij.locate([raw(T["query"], status="empty"), raw(self.TA["alt"], hits=[hit()])], [self.TA])
        with self.assertRaises(SystemExit):     # بلا عبارةٍ بديلةٍ مسجَّلة يُرفض الردّ
            takhrij.locate([raw(T["query"], status="empty"), raw(T["fallback"], status="empty"),
                            raw(self.TA["alt"], hits=[hit()])], [T])

    def test_registered_aliases_are_reviewed_and_attach_to_targets(self):
        rows = {r["dalil_id"]: r for r in takhrij.targets()}
        for a in takhrij.aliases():
            self.assertTrue(a["why"].startswith("D-"), a)
            self.assertEqual(a["query"], rows[a["dalil_id"]]["alt"])


class SoughtTest(unittest.TestCase):
    """D-281: عبارةُ طلب الحكم على الطريق المسمّى تُضاف مواضعُها بوسمها، ولا تمسّ اختيارَ العبارة الحتميّة."""
    ASK = [{"dalil_id": T["dalil_id"], "query": "حديث ابن عباس لا يرث القاتل", "scope": "takhrij", "why": "D-281 · x"}]

    def test_sought_hits_are_added_with_their_label_and_primary_count_is_unchanged(self):
        locs, cover = takhrij.locate([raw(T["query"], hits=[hit(1, 10)]),
                                      raw(self.ASK[0]["query"], hits=[hit(1, 10), hit(5, 50), hit(6, 60, death=1100)])],
                                     [T], self.ASK)
        self.assertEqual([("sh:1:10", "primary"), ("sh:5:50", "sought")], [(l["ref"], l["via"]) for l in locs])
        self.assertEqual((1, 1), (cover[0]["located"], cover[0]["sought"]))
        with self.assertRaises(SystemExit):     # بلا سطرٍ مراجَعٍ في sought يُرفض الردّ
            takhrij.locate([raw(T["query"]), raw(self.ASK[0]["query"], hits=[hit()])], [T], [])

    def test_registered_sought_lines_are_reviewed_and_scoped(self):
        rows = {r["dalil_id"] for r in takhrij.targets()}
        for s in takhrij.sought():
            self.assertTrue(s["why"].startswith("D-"), s)
            self.assertIn(s["scope"], takhrij.SOUGHT_SCOPES)
            self.assertIn(s["dalil_id"], rows)


class ShipTest(unittest.TestCase):
    """D-279: لا يُشحن إلا الحكمُ المقبول من كتابٍ متقدّمٍ بموضعه، والمدوّنةُ لا تُمسّ."""

    def test_only_accepted_early_verdicts_ship_with_their_printed_place(self):
        import json
        import tempfile
        from pathlib import Path
        d = Path(tempfile.mkdtemp())
        loc = {"dalil_id": "dalil:x.hadith.a", "ref": "sh:1:2", "book": "كتاب", "author": "مؤلف", "death": 852,
               "part": "3", "page": 218}
        late = {**loc, "ref": "sh:1:3", "death": 1100}
        rows = [{"dalil_id": "dalil:x.hadith.a", "ref": "sh:1:2", "status": "accepted", "verdict": "متفق عليه",
                 "speaker": "author"},
                {"dalil_id": "dalil:x.hadith.a", "ref": "sh:1:3", "status": "accepted", "verdict": "صحيح",
                 "speaker": "author"},
                {"dalil_id": "dalil:x.hadith.b", "ref": "sh:1:2", "status": "queue"}]
        (d / "v.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        (d / "l.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in (loc, late)),
                                   encoding="utf-8")
        ship = takhrij.shippable(d / "v.jsonl", d / "l.jsonl")
        self.assertEqual({"dalil:x.hadith.a": [{"verdict": "متفق عليه", "book": "كتاب", "author": "مؤلف",
                                                "death": 852, "vol": "3", "page": 218, "speaker": "author"}]}, ship)

    def test_real_verdicts_ship_verbatim_from_their_passage(self):
        locs = {(l["dalil_id"], l["ref"]) for l in takhrij._read(takhrij.LOCATORS)}
        for v in takhrij._read(takhrij.VERDICTS):
            self.assertIn((v["dalil_id"], v["ref"]), locs)
        for rows in takhrij.shippable().values():
            for r in rows:
                self.assertLessEqual(r["death"], takhrij.DEATH_MAX)
                self.assertTrue(r["verdict"].strip())


class SheetTest(unittest.TestCase):
    """MH.3.b (D-277): الورقةُ العمياء — مزوّراتٌ مخلوطة، ولا يُقبل إلا إجماعٌ بعبارةٍ حرفيّةٍ من المقطع."""
    KEY = {"t01": {"dalil_id": "d1", "ref": "sh:1:1", "forged": None, "expect": None,
                   "passage": "حديث كذا متفق عليه"},
           "t02": {"dalil_id": "d2", "ref": "sh:1:2", "forged": None, "expect": None, "passage": "حديث كذا"},
           "t03": {"dalil_id": "d3", "ref": "sh:1:3", "forged": "near", "expect": "other_hadith", "passage": "x"}}

    def run_sheet(self, answers: dict[str, list[dict]]):
        import json
        import tempfile
        from pathlib import Path
        d = Path(tempfile.mkdtemp())
        (d / "key.json").write_text(json.dumps(self.KEY, ensure_ascii=False), encoding="utf-8")
        for j, ans in answers.items():
            (d / f"judge_{j}.json").write_text(json.dumps(ans, ensure_ascii=False), encoding="utf-8")
        return takhrij.apply_sheet(d, d / "key.json")

    @staticmethod
    def ans(v1="متفق عليه", m1="same", m3="other_hadith"):
        return [{"id": "t01", "match": m1, "verdict": v1, "speaker": "author" if v1 else "none"},
                {"id": "t02", "match": "same", "verdict": "", "speaker": "none"},
                {"id": "t03", "match": m3, "verdict": "", "speaker": "none"}]

    def test_unanimous_verbatim_verdict_is_accepted(self):
        rows, rep = self.run_sheet({j: self.ans() for j in "ABC"})
        by = {r["dalil_id"]: r for r in rows}
        self.assertEqual(("accepted", "متفق عليه"), (by["d1"]["status"], by["d1"]["verdict"]))
        self.assertEqual("same_no_verdict", by["d2"]["status"])
        self.assertNotIn("d3", by)                                       # المزوّرُ لا يُكتب

    def test_a_judge_who_misses_a_forgery_voids_the_whole_sheet(self):
        rows, rep = self.run_sheet({"A": self.ans(), "B": self.ans(), "C": self.ans(m3="same")})
        self.assertEqual([], rows)
        self.assertIn("refused", rep)

    def test_verdict_not_in_passage_or_split_vote_is_queued(self):
        rows, _ = self.run_sheet({"A": self.ans(v1="صحيح"), "B": self.ans(v1="صحيح"), "C": self.ans(v1="صحيح")})
        self.assertEqual("queue", rows[0]["status"])                    # ⛔ لا حكمَ من عند الحَكَم (INV-02)
        rows, _ = self.run_sheet({"A": self.ans(), "B": self.ans(), "C": self.ans(m1="other_route")})
        self.assertEqual("queue", rows[0]["status"])

    def test_judges_who_differ_only_in_the_cut_agree_on_majority_or_common_core(self):
        """D-281: «حسن غريب» و«حسن غريب لا نعرفه» حكمٌ واحدٌ اختلف حدُّ نسخه — لا حكمان."""
        self.KEY = {**self.KEY, "t01": {**self.KEY["t01"], "passage": "والكلبي متروك الحديث بل كذاب لا نعرفه"}}
        v = ["الكلبي متروك الحديث بل كذاب", "والكلبي متروك الحديث بل كذاب", "متروك الحديث"]
        rows, _ = self.run_sheet({j: self.ans(v1=x) for j, x in zip("ABC", v)})
        self.assertEqual(("accepted", "الكلبي متروك الحديث بل كذاب", "majority"),
                         (rows[0]["status"], rows[0]["verdict"], rows[0]["agreed"]))   # واوُ العطف لا تفرّق
        v = ["الكلبي متروك الحديث بل كذاب لا نعرفه", "الكلبي متروك الحديث بل كذاب", "الكلبي متروك"]
        rows, _ = self.run_sheet({j: self.ans(v1=x) for j, x in zip("ABC", v)})
        self.assertEqual(("accepted", "الكلبي متروك", "core"), (rows[0]["status"], rows[0]["verdict"], rows[0]["agreed"]))
        v = ["الكلبي متروك الحديث", "الكلبي متروك الحديث", "لا نعرفه"]           # حكمان مختلفان ⇐ طابور
        rows, _ = self.run_sheet({j: self.ans(v1=x) for j, x in zip("ABC", v)})
        self.assertEqual("queue", rows[0]["status"])

    def test_export_shuffles_real_and_forged_without_leaking_the_key(self):
        import json
        import tempfile
        from pathlib import Path
        locs = takhrij._read(takhrij.LOCATORS)
        d = Path(tempfile.mkdtemp())
        real = sorted({l["dalil_id"]: (l["dalil_id"], l["ref"]) for l in locs}.values())[:4]   # أربعةُ أحاديث مختلفة
        (d / "p.jsonl").write_text("".join(json.dumps({"dalil_id": a, "ref": b, "passage": "مقطع"}, ensure_ascii=False)
                                           + "\n" for a, b in real), encoding="utf-8")
        r = takhrij.export_sheet(d / "p.jsonl", d / "sheet", d / "key.json")
        self.assertEqual((5, 1), (r["items"], r["forged"]))             # مزوّرٌ دوّارٌ لكلّ أربعة
        sheet = json.loads((d / "sheet" / "sheet.json").read_text(encoding="utf-8"))
        for item in sheet:
            self.assertFalse({"dalil_id", "forged", "expect", "ref"} & set(item), item)
        self.assertEqual(r, takhrij.export_sheet(d / "p.jsonl", d / "sheet", d / "key2.json"))
        self.assertEqual((d / "key.json").read_text(encoding="utf-8"), (d / "key2.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
