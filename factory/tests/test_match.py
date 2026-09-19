"""M3.4: ترشيح مواضع كتاب المذهب لقول في كتاب مقارن — حتميّ، ولا يكتب دعوى."""
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import match, trust
from fiqhlab_factory.claims import load
from fiqhlab_factory.trust import excerpt_hash

MADHHAB_SRC = "src:mukhtasar-khalil"
SEGMENTS = [
    {"path": ["كتاب الفرائض"], "page": 12, "origin": "author",
     "text": "ولا ترث الجدة مع الأم بحال وترث مع الأب السدس على المشهور"},
    {"path": ["كتاب الفرائض"], "page": 13, "origin": "author",
     "text": "وفي زكاة الحلي المتخذ للباس قولان والمشهور سقوطها عنه"},
    {"path": ["كتاب الفرائض"], "page": 14, "origin": "modern_addition",
     "text": "قال المحقق في الحاشية ولا ترث الجدة مع الأم بحال وهو نص المدونة"},
]


def corpus(root: Path) -> Path:
    d = root / "faraid"
    d.mkdir(parents=True)
    (root / "common").mkdir(parents=True)
    exc = "وقال مالك لا ترث الجده مع الام"
    rows_common = [
        {"entity": "Bab", "id": "bab:faraid", "name_key": "text:bab.faraid.name"},
        {"entity": "Text", "id": "text:bab.faraid.name.ar", "key": "text:bab.faraid.name",
         "owner_ref": "bab:faraid", "kind": "name", "lang": "ar", "level": "student", "body": "الفرائض",
         "provenance": "human", "source_lang": "ar"},
        {"entity": "Source", "id": "src:bidayat-al-mujtahid", "title": "بداية المجتهد", "author": "ابن رشد",
         "role": ["comparative"], "edition": "1909", "text_origin": "author", "license": "public-domain",
         "shippable_text": True},
        {"entity": "Source", "id": MADHHAB_SRC, "title": "مختصر خليل", "author": "خليل", "madhhab": "maliki",
         "role": ["madhhab_text"], "edition": "ط قديمة", "text_origin": "author", "license": "public-domain",
         "shippable_text": True},
        {"entity": "Source", "id": "src:mughni", "title": "المغني", "author": "ابن قدامة",
         "role": ["comparative"], "edition": "المنار", "text_origin": "author", "license": "public-domain",
         "shippable_text": True},
    ]
    (root / "common" / "c.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows_common), encoding="utf-8")
    rows = [
        {"entity": "Masala", "id": "masala:faraid.jadda", "bab_id": "bab:faraid",
         "title_key": "text:faraid.jadda.title", "question_key": "text:faraid.jadda.q", "status": "active",
         "variables": []},
        {"entity": "Text", "id": "text:faraid.jadda.title.ar", "key": "text:faraid.jadda.title",
         "owner_ref": "masala:faraid.jadda", "kind": "title", "lang": "ar", "level": "student",
         "body": "ميراث الجدة", "provenance": "human", "source_lang": "ar"},
        {"entity": "Text", "id": "text:faraid.jadda.q.ar", "key": "text:faraid.jadda.q",
         "owner_ref": "masala:faraid.jadda", "kind": "question", "lang": "ar", "level": "student",
         "body": "هل ترث الجدة مع الأم؟", "provenance": "human", "source_lang": "ar"},
        {"entity": "Locus", "id": "loc:a1", "source_id": "src:bidayat-al-mujtahid", "path": ["كتاب الفرائض"],
         "page": 5, "excerpt": exc, "excerpt_hash": excerpt_hash(exc)},
        {"entity": "Claim", "id": "claim:a1", "kind": "attribution", "subject_ref": "qawl:faraid.jadda.maliki",
         "statement": "maliki: MUNTAFI", "locus_ids": ["loc:a1"], "trust": "R1", "status": "active"},
        {"entity": "Qawl", "id": "qawl:faraid.jadda.maliki", "masala_id": "masala:faraid.jadda",
         "madhhab": "maliki", "rank_in_madhhab": "unknown",
         "ruling": {"hukm": "MUNTAFI", "conditions": {"const": True}}, "trust": "R1", "claims": ["claim:a1"]},
        {"entity": "Qawl", "id": "qawl:faraid.jadda.hanafi", "masala_id": "masala:faraid.jadda",
         "madhhab": "hanafi", "rank_in_madhhab": "unknown",
         "ruling": {"hukm": "THABIT", "conditions": {"const": True}}, "trust": "R0", "claims": []},
    ]
    d.joinpath("p.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                     encoding="utf-8")
    return root


class MatchTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.base = corpus(self.tmp / "claims")
        self.store = self.tmp / "store"
        self.store.mkdir()
        (self.store / "bidayat-al-mujtahid.jsonl").write_text(json.dumps(
            {"path": ["كتاب الفرائض"], "page": 5, "origin": "author",
             "text": "وقال مالك لا ترث الجدة مع الأم واختلفوا في ميراثها مع الأب"},
            ensure_ascii=False) + "\n", encoding="utf-8")
        (self.store / "mukhtasar-khalil.jsonl").write_text(
            "".join(json.dumps(s, ensure_ascii=False) + "\n" for s in SEGMENTS), encoding="utf-8")
        self.q = self.tmp / "match_queue.jsonl"
        self.kw = {"base": self.base, "store": self.store, "queue": self.q}

    def rows(self):
        return [json.loads(ln) for ln in self.q.read_text(encoding="utf-8").splitlines() if ln.strip()]

    def test_ranks_the_right_page_first(self):
        out = match.run("faraid", MADHHAB_SRC, **self.kw)
        self.assertEqual({"qawls": 1, "matched": 1}, {k: out[k] for k in ("qawls", "matched")})  # الحنفي لا يُطابق بمالكي
        self.assertEqual(12, self.rows()[0]["page"])
        self.assertTrue(self.rows()[0]["score"] > 0)

    def test_modern_addition_is_never_a_candidate(self):
        match.run("faraid", MADHHAB_SRC, **self.kw)
        self.assertNotIn(14, [r["page"] for r in self.rows()])  # حاشية المحقق (D-014)

    def test_no_claim_and_no_rank_is_written(self):
        before = (self.base / "faraid" / "p.jsonl").read_text(encoding="utf-8")
        match.run("faraid", MADHHAB_SRC, **self.kw)
        self.assertEqual(before, (self.base / "faraid" / "p.jsonl").read_text(encoding="utf-8"))
        self.assertEqual("R1", next(q for q in load(self.base).of("Qawl")
                                    if q["id"] == "qawl:faraid.jadda.maliki")["trust"])

    def test_rerun_does_not_duplicate(self):
        match.run("faraid", MADHHAB_SRC, **self.kw)
        n = len(self.rows())
        match.run("faraid", MADHHAB_SRC, **self.kw)
        self.assertEqual(n, len(self.rows()))

    def test_refuses_a_source_that_is_not_a_madhhab_text(self):
        with self.assertRaises(SystemExit):
            match.run("faraid", "src:mughni", **self.kw)     # مقارن: لا يرفع إلى R3
        with self.assertRaises(SystemExit):
            match.run("faraid", "src:none", **self.kw)

    def test_deterministic(self):
        match.run("faraid", MADHHAB_SRC, **self.kw)
        first = self.rows()
        self.q.unlink()
        match.run("faraid", MADHHAB_SRC, **self.kw)
        self.assertEqual(first, self.rows())


if __name__ == "__main__":
    unittest.main()


class ConfirmTest(MatchTest):
    def setUp(self):
        super().setUp()
        match.run("faraid", MADHHAB_SRC, **self.kw)
        self.mid = self.rows()[0]["id"]

    def test_confirm_lifts_rank_to_r3_by_computation(self):
        out = match.confirm(self.mid, "ولا ترث الجدة مع الأم بحال", by="مالك المشروع",
                            base=self.base, store=self.store, queue=self.q)
        self.assertEqual("R3", out["rank"])           # نصّ مذهب مالكي لقول مالكي
        c = load(self.base)
        self.assertEqual([], c.errors)
        self.assertEqual("R3", c.entities["qawl:faraid.jadda.maliki"]["trust"])
        self.assertIn(out["claim"], c.entities["qawl:faraid.jadda.maliki"]["claims"])
        self.assertIn("human:مالك المشروع", c.entities[out["claim"]]["verifier"]["models"])
        self.assertEqual([], trust.guard(c, self.store))   # حارس الرتبة راضٍ
        self.assertEqual([], self.rows())                  # سقطت بقية مرشَّحات القول

    def test_fabricated_excerpt_is_refused(self):
        with self.assertRaises(SystemExit):
            match.confirm(self.mid, "ولا ترث الجدة البتة عند مالك", by="م",
                          base=self.base, store=self.store, queue=self.q)
        self.assertEqual("R1", load(self.base).entities["qawl:faraid.jadda.maliki"]["trust"])

    def test_confirm_needs_a_named_reviewer_and_a_real_candidate(self):
        for args in ((self.mid, "ولا ترث الجدة مع الأم بحال", " "), ("qawl:x@y#0.1", "ولا ترث", "م")):
            with self.assertRaises(SystemExit):
                match.confirm(args[0], args[1], by=args[2], base=self.base, store=self.store, queue=self.q)

    def test_confirm_twice_is_refused(self):
        match.confirm(self.mid, "ولا ترث الجدة مع الأم بحال", by="م",
                      base=self.base, store=self.store, queue=self.q)
        self.q.write_text(json.dumps({"id": self.mid, "qawl": "qawl:faraid.jadda.maliki", "madhhab": "maliki",
                                      "source_id": MADHHAB_SRC, "hukm": "MUNTAFI", "vol": None, "page": 12,
                                      "path": ["كتاب الفرائض"], "score": 1.0, "text": "", "why": ""},
                                     ensure_ascii=False) + "\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            match.confirm(self.mid, "ولا ترث الجدة مع الأم بحال", by="م",
                          base=self.base, store=self.store, queue=self.q)
