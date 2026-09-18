"""M2.4–M2.6: متحقِّق المقتطف (مع حالات سلبية مصطنعة) وحاسب الرتبة والحراس — بمخزن اصطناعي."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory.claims import Corpus
from fiqhlab_factory.compile import compile_corpus
from fiqhlab_factory.trust import compute_rank, excerpt_hash, guard, verified_loci, verify_locus

SEG = [
    {"path": ["كتاب الصلاة", "باب السهو"], "vol": 1, "page": 10, "origin": "author",
     "text": "وَيَسْجُدُ لِلسَّهْوِ قَبْلَ السَّلَامِ فِي النَّقْصِ"},
    {"path": ["كتاب الصلاة", "باب السهو"], "vol": 1, "page": 10, "origin": "modern_addition",
     "text": "قال المحقق: هذا قول الجمهور في المسألة"},
]


def locus(excerpt, **kw):
    base = {"id": "loc:a", "source_id": "src:a", "path": ["كتاب الصلاة", "باب السهو"], "vol": 1, "page": 10,
            "excerpt": excerpt, "excerpt_hash": excerpt_hash(excerpt)}
    return base | kw


class ExcerptVerifierTest(unittest.TestCase):
    def test_accepts_plain_quote_of_vocalized_text(self):
        self.assertIsNone(verify_locus(locus("ويسجد للسهو قبل السلام"), SEG))

    def test_negative_cases(self):
        cases = {
            "مختلق": locus("ويسجد للسهو بعد السلام"),
            "صفحة خاطئة": locus("ويسجد للسهو قبل السلام", page=11),
            "باب خاطئ": locus("ويسجد للسهو قبل السلام", path=["كتاب الصلاة", "باب الأذان"]),
            "بصمة مزوّرة": locus("ويسجد للسهو قبل السلام", excerpt_hash="sha256:" + "0" * 64),
            "إضافة المحقق": locus("هذا قول الجمهور في المسألة"),
            "قصير": locus("السلام"),
        }
        for name, loc in cases.items():
            with self.subTest(name):
                self.assertIsNotNone(verify_locus(loc, SEG))


def corpus(store: Path, claims_spec, qawl_trust="R1", body="نص عادي"):
    """claims_spec: [(claim_id, kind, source_id, status, agree)]."""
    c = Corpus()

    def put(t, e, k=None):
        k = k or e["id"]
        c.entities[k], c.types[k] = e, t

    for sid, author, role, madhhab in [("src:a", "أ", ["comparative"], None), ("src:b", "ب", ["comparative"], None),
                                       ("src:m", "م", ["madhhab_text"], "shafii"), ("src:t", "ت", ["tarjih"], "shafii")]:
        put("Source", {"id": sid, "title": sid, "author": author, "role": role, "edition": "e", "text_origin": "author",
                       "license": "pd", "shippable_text": sid != "src:b", **({"madhhab": madhhab} if madhhab else {})})
        (store / f"{sid[4:]}.jsonl").write_text(json.dumps(SEG[0], ensure_ascii=False), encoding="utf-8")
        put("Locus", locus("ويسجد للسهو قبل السلام", id=f"loc:{sid[4:]}", source_id=sid))
    ids = []
    for cid, kind, sid, status, agree in claims_spec:
        put("Claim", {"id": cid, "kind": kind, "subject_ref": "qawl:q", "statement": "s", "locus_ids": [f"loc:{sid[4:]}"],
                      "trust": "R1", "status": status, "verifier": {"models": ["x", "y"], "agree": agree}})
        ids.append(cid)
    put("Qawl", {"id": "qawl:q", "masala_id": "masala:m", "madhhab": "shafii", "rank_in_madhhab": "unknown",
                 "ruling": {"hukm": "THABIT", "conditions": {"const": True}}, "trust": qawl_trust, "claims": ids})
    put("Text", {"id": "text:q.ar", "key": "text:q", "owner_ref": "qawl:q", "kind": "rationale", "lang": "ar",
                 "level": "student", "body": body, "provenance": "human", "source_lang": "ar"})
    return c


class RankTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def rank(self, spec):
        c = corpus(self.store, spec)
        return compute_rank(c, c.entities["qawl:q"], verified_loci(c, self.store))

    def test_ladder(self):
        a = ("claim:1", "attribution", "src:a", "active", True)
        self.assertEqual("R0", self.rank([]))
        self.assertEqual("R0", self.rank([a[:4] + (False,)]))  # النموذجان اختلفا
        self.assertEqual("R1", self.rank([a]))
        self.assertEqual("R2", self.rank([a, ("claim:2", "attribution", "src:b", "active", True)]))
        self.assertEqual("R3", self.rank([a, ("claim:3", "ruling", "src:m", "active", True)]))
        self.assertEqual("R3+", self.rank([("claim:3", "ruling", "src:m", "active", True),
                                           ("claim:4", "tarjih", "src:t", "active", True)]))
        self.assertEqual("R0", self.rank([a, ("claim:2", "attribution", "src:b", "disputed", True)]))

    def test_guard_overclaimed_rank_and_tarjih_words(self):
        c = corpus(self.store, [("claim:1", "attribution", "src:a", "active", True)], qawl_trust="R2")
        self.assertTrue(any("أعلى من المستحقة" in e for e in guard(c, self.store)))
        c = corpus(self.store, [("claim:1", "attribution", "src:a", "active", True)], body="وهو المعتمد")
        self.assertTrue(any("INV-03" in e for e in guard(c, self.store)))
        c = corpus(self.store, [("claim:1", "attribution", "src:a", "active", True)])
        self.assertEqual([], guard(c, self.store))

    def test_non_shippable_excerpt_not_compiled(self):
        c = corpus(self.store, [])
        out = self.store / "p.sqlite"
        compile_corpus(c, out)
        db = sqlite3.connect(out)
        rows = dict(db.execute("SELECT id, json FROM entity WHERE type='Locus'").fetchall())
        db.close()
        self.assertNotIn("excerpt\"", rows["loc:b"])
        self.assertIn("excerpt\"", rows["loc:a"])


if __name__ == "__main__":
    unittest.main()
