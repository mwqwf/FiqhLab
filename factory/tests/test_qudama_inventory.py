"""الجرد لا يتحول إلى نسبة أو ترجيح، ولا يخلط المتن بالشرح الكبير."""
import copy
import hashlib
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from fiqhlab_factory import qudama_inventory as q
from fiqhlab_factory.arabic import normalize
from fiqhlab_factory.claims import Corpus


def corpus():
    c = Corpus()
    rows = [
        ("Masala", {"id": "masala:faraid.a", "bab_id": "bab:faraid", "status": "active",
                    "title_key": "text:a.title", "question_key": "text:a.question", "tags": ["value_question:held"]}),
        ("Qawl", {"id": "qawl:a", "masala_id": "masala:faraid.a", "madhhab": "hanbali", "trust": "R1",
                  "ruling": {"hukm": "THABIT", "conditions": {"var": "v", "op": "eq", "value": True}}, "claims": ["claim:a"]}),
        ("Qawl", {"id": "qawl:b", "masala_id": "masala:faraid.a", "madhhab": "maliki", "trust": "R2",
                  "ruling": {"hukm": "MUNTAFI"}, "claims": ["claim:b"]}),
        ("Claim", {"id": "claim:a", "status": "active", "subject_ref": "qawl:a", "locus_ids": ["loc:a"]}),
        ("Claim", {"id": "claim:b", "status": "active", "subject_ref": "qawl:b", "locus_ids": ["loc:b"]}),
        ("Locus", {"id": "loc:a", "source_id": q.SOURCE, "page": 3, "path": ["كتاب الفرائض"], "excerpt": "قول الجماعة"}),
        ("Locus", {"id": "loc:b", "source_id": "src:other", "page": 3, "path": ["كتاب الفرائض"], "excerpt": "قول آخر"}),
        ("Text", {"id": "text:a.title.ar", "key": "text:a.title", "body": "عنوان", "lang": "ar", "level": "student"}),
        ("Text", {"id": "text:a.question.ar", "key": "text:a.question", "body": "هل يثبت؟", "lang": "ar", "level": "student"}),
    ]
    for kind, row in rows:
        c.types[row["id"]] = kind
        c.entities[row["id"]] = row
    return c


def segment(text="والصحيح قول الجماعة", **overrides):
    return {"path": ["كتاب الفرائض"], "page": 3, "leaf": 7, "origin": "author", "text": text, **overrides}


class QudamaInventoryTest(unittest.TestCase):
    def setUp(self):
        self.c = corpus()

    def scan(self, *segs):
        return q.scan(self.c, list(segs) or [segment()], "faraid")

    def test_marker_is_not_a_choice_or_attribution(self):
        row = self.scan()["markers"][0]
        self.assertEqual("unreviewed", row["status"])
        self.assertIsNone(row["attribution"])
        self.assertIsNone(row["selected_qawl_id"])
        self.assertFalse({"entity", "hukm", "trust", "alim_id"} & row.keys())

    def test_explicit_author_only(self):
        missing = segment()
        del missing["origin"]
        for s in (missing, segment(origin="other_work"), segment(origin="editor"), segment(origin=None)):
            with self.subTest(origin=s.get("origin")):
                self.assertEqual([], self.scan(s)["markers"])

    def test_complete_literal_segment_is_preserved(self):
        text = "  وَالصَّـحِيحُ\nقَوْلُ الجَمَاعَةِ،\nوالأَوَّلُ أَصَحُّ  "
        result = self.scan(segment(text))
        self.assertEqual(text, result["segments"][0]["text"])
        self.assertEqual(hashlib.sha256(text.encode()).hexdigest(), result["segments"][0]["text_sha256"])
        self.assertEqual(2, len(result["markers"]))
        for row in result["markers"]:
            a, b = row["normalized_span"]
            self.assertEqual(normalize(text)[a:b], row["normalized_phrase"])

    def test_two_occurrences_have_distinct_positions_and_ids(self):
        rows = self.scan(segment("ظاهر المذهب ثم ظاهر المذهب"))["markers"]
        self.assertEqual(2, len(rows))
        self.assertNotEqual(rows[0]["id"], rows[1]["id"])
        self.assertNotEqual(rows[0]["normalized_span"], rows[1]["normalized_span"])

    def test_scoped_conjunction_and_word_boundaries(self):
        cases = {"الصحيح": 0, "فالصحيح": 1, "والصحيح": 1, "الصحيحة": 0,
                 "فالصحيحة": 0, "الأولى": 0, "فالأولى": 1, "والأول أصح": 1, "الأول أصحابه": 0,
                 "ظاهر المذهب": 1, "ظواهر المذهب": 0, "والأصح": 0}
        for text, count in cases.items():
            with self.subTest(text=text):
                self.assertEqual(count, len(self.scan(segment(text))["markers"]))

    def test_all_active_qawls_shown_not_only_anchor_qawl(self):
        nearby = self.scan()["markers"][0]["nearby_masail"][0]
        self.assertEqual(["qawl:a", "qawl:b"], [x["id"] for x in nearby["qawls"]])
        self.assertEqual(["qawl:a"], [x["qawl_id"] for x in nearby["anchors"]])
        self.assertEqual(["value_question:held"], nearby["tags"])
        self.assertEqual("هل يثبت؟", nearby["question"])
        self.assertEqual(self.c.entities["qawl:a"]["ruling"], nearby["qawls"][0]["ruling"])

    def test_same_page_does_not_link_an_excerpt_from_other_work(self):
        result = self.scan(segment("والصحيح أمر آخر"), segment(origin="other_work"))
        self.assertEqual([], result["markers"][0]["nearby_masail"])

    def test_same_path_different_page_does_not_link(self):
        self.assertEqual([], self.scan(segment(page=4))["markers"][0]["nearby_masail"])

    def test_same_excerpt_page_but_different_path_does_not_link(self):
        for path in (["كتاب آخر"], ["كتاب الفرائض", "باب مختلف"], []):
            self.c.entities["loc:a"]["path"] = path
            self.assertEqual([], self.scan()["markers"][0]["nearby_masail"])

    def test_normalized_equal_path_can_anchor(self):
        self.c.entities["loc:a"]["path"] = ["كِتابُ الفَرائِضِ"]
        self.assertEqual(1, len(self.scan()["markers"][0]["nearby_masail"]))

    def test_mismatched_or_missing_volumes_do_not_link(self):
        for vol in (1, 2):
            self.assertEqual([], self.scan(segment(vol=vol))["markers"][0]["nearby_masail"])
        self.c.entities["loc:a"]["vol"] = 1
        self.assertEqual(1, len(self.scan(segment(vol=1))["markers"][0]["nearby_masail"]))
        self.assertEqual([], self.scan(segment(vol=2))["markers"][0]["nearby_masail"])

    def test_missing_page_does_not_link(self):
        self.c.entities["loc:a"]["page"] = None
        self.assertEqual([], self.scan(segment(page=None))["markers"][0]["nearby_masail"])

    def test_retired_and_misdirected_claims_do_not_anchor(self):
        for field, value in (("status", "retired"), ("subject_ref", "qawl:unrelated")):
            c = corpus()
            c.entities["claim:a"][field] = value
            self.assertEqual([], q.scan(c, [segment()], "faraid")["markers"][0]["nearby_masail"])

    def test_retired_qawl_not_presented(self):
        self.c.entities["qawl:b"]["status"] = "retired"
        qs = self.scan()["markers"][0]["nearby_masail"][0]["qawls"]
        self.assertEqual(["qawl:a"], [x["id"] for x in qs])

    def test_retired_masala_does_not_link(self):
        self.c.entities["masala:faraid.a"]["status"] = "retired"
        self.assertEqual([], self.scan()["markers"][0]["nearby_masail"])

    def test_empty_excerpt_does_not_anchor(self):
        self.c.entities["loc:a"]["excerpt"] = "  "
        self.assertEqual([], self.scan()["markers"][0]["nearby_masail"])

    def test_two_masail_are_not_reduced_to_one(self):
        for old, new in (("masala:faraid.a", "masala:faraid.b"), ("qawl:a", "qawl:c"), ("claim:a", "claim:c")):
            self.c.entities[new] = copy.deepcopy(self.c.entities[old])
            self.c.entities[new]["id"] = new
            self.c.types[new] = self.c.types[old]
        self.c.entities["qawl:c"].update(masala_id="masala:faraid.b", claims=["claim:c"])
        self.c.entities["claim:c"]["subject_ref"] = "qawl:c"
        rows = self.scan()["markers"][0]["nearby_masail"]
        self.assertEqual(["masala:faraid.a", "masala:faraid.b"], [x["masala_id"] for x in rows])

    def test_unknown_pack_or_outside_kitab_has_no_markers(self):
        self.assertEqual([], q.scan(self.c, [segment()], "unknown")["markers"])
        self.assertEqual([], self.scan(segment(path=["كتاب الصلاة"]))["markers"])

    def test_neighbor_uses_leaf_not_printed_page_and_excludes_other_work(self):
        result = self.scan(segment(), segment("التالي", page=3, leaf=8),
                           segment("الشرح التالي", page=4, leaf=8, origin="other_work"),
                           segment("المطبوع التالي", page=4, leaf=30), segment("السابق", page=2, leaf=6))
        row = result["markers"][0]
        by = {s["id"]: s for s in result["segments"]}
        self.assertEqual(["التالي"], [by[x]["text"] for x in row["context"]["after"]])
        self.assertEqual(["السابق"], [by[x]["text"] for x in row["context"]["before"]])

    def test_neighbor_different_volume_or_kitab_is_excluded(self):
        result = self.scan(segment(), segment("آخر", leaf=8, vol=2), segment("آخر", leaf=6, path=["كتاب الصلاة"]))
        self.assertEqual({"before": [], "after": []}, result["markers"][0]["context"])

    def test_duplicate_segments_preserve_record_indices_without_duplicate_markers(self):
        result = self.scan(segment(), segment())
        self.assertEqual(1, len(result["markers"]))
        self.assertEqual([1, 2], result["segments"][0]["store_record_indices"])

    def test_order_does_not_change_ids_or_review_candidates(self):
        a, b = segment(), segment("والأول أصح", leaf=8, page=4)
        first, second = self.scan(a, b), self.scan(b, a)
        self.assertEqual(first["markers"], second["markers"])

    def test_inputs_and_results_are_not_mutably_shared(self):
        seg = segment()
        before = copy.deepcopy((self.c, seg))
        out = self.scan(seg)
        out["markers"][0]["nearby_masail"][0]["qawls"][0]["ruling"]["hukm"] = "FORGED"
        out["segments"][0]["path"].append("تغيير")
        self.assertEqual(before, (self.c, seg))

    def test_invalid_corpus_fails_before_reading_source(self):
        self.c.errors = ["مدونة معطوبة"]
        with patch.object(q, "load", return_value=self.c), self.assertRaises(ValueError):
            q.inventory(store_path=Path("missing-source.jsonl"))


class LiveQudamaInventoryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = q.inventory()

    def test_live_every_marker_reproduces_exact_segment_and_normalized_span(self):
        original = [json.loads(line) for line in (q.ROOT / "factory/store/al-mughni.jsonl").read_text().splitlines() if line.strip()]
        by = {s["id"]: s for s in self.result["segments"]}
        self.assertGreater(len(self.result["markers"]), 0)
        for row in self.result["markers"]:
            s = by[row["segment_id"]]
            self.assertEqual("author", s["origin"])
            self.assertEqual(s["text"], original[s["store_record_indices"][0] - 1]["text"])
            start, end = row["normalized_span"]
            self.assertEqual(row["normalized_phrase"], normalize(s["text"])[start:end])

    def test_live_164_has_two_zahir_markers_and_59_retains_next_context(self):
        by = {s["id"]: s for s in self.result["segments"]}
        rows = self.result["markers"]
        self.assertEqual(2, sum(r["kind"] == "zahir_madhhab" and by[r["segment_id"]]["page"] == 164 for r in rows))
        after = [r["context"]["after"] for r in rows if by[r["segment_id"]]["page"] == 59]
        self.assertTrue(after and all(after))


if __name__ == "__main__":
    unittest.main()
