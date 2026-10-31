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


if __name__ == "__main__":
    unittest.main()
