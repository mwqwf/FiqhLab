"""تحميل مصادر الرد الحرفي وزوج الحد مرة واحدة لكل لقطة، مع بقاء رفض الشواهد والفشل عند أول قراءة."""
import contextlib
import io
import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import call, patch

from fiqhlab_factory import trust
from fiqhlab_factory.claims import Corpus

QUOTE = "ويسجد للسهو قبل السلام"
PRINTED = "وَيَسْجُدُ لِلسَّهْوِ قَبْلَ السَّلَامِ"
SEGMENT = {"path": ["كتاب الصلاة", "باب السهو"], "vol": 1, "page": 10,
           "origin": "author", "text": PRINTED}
NEXT_QUOTE = "ويسجد للسهو بعد السلام"
PAIR = [SEGMENT, {**SEGMENT, "page": 11, "text": NEXT_QUOTE}]


def locus(lid, source_id="src:a", **changes):
    return {"entity": "Locus", "id": lid, "source_id": source_id, "path": ["كتاب الصلاة"],
            "vol": 1, "page": 10, "excerpt": QUOTE, "excerpt_hash": trust.excerpt_hash(QUOTE), **changes}


def pair(sid="src:a"):
    a = locus("loc:a", sid)
    b = locus("loc:b", sid, page=11, excerpt=NEXT_QUOTE, excerpt_hash=trust.excerpt_hash(NEXT_QUOTE))
    k = {"id": "claim:a", "locus_ids": [a["id"], b["id"]], "status": "active"}
    return Corpus(entities={a["id"]: a, b["id"]: b, k["id"]: k},
                  types={a["id"]: "Locus", b["id"]: "Locus", k["id"]: "Claim"}), k


class StoreFixture(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.claims, self.store = self.root / "claims", self.root / "store"
        self.claims.mkdir()
        self.store.mkdir()

    def write(self, path, rows):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return path

    def source(self, sid="a", segments=None, store=None):
        return self.write((store or self.store) / f"{sid}.jsonl", [SEGMENT] if segments is None else segments)

    def run_literalize(self, store=None):
        with contextlib.redirect_stdout(io.StringIO()):
            return trust.literalize(self.claims, store or self.store)


class LiteralizeCacheTest(StoreFixture):
    def test_interleaved_sources_across_files_load_once_and_verify_every_locus(self):
        self.source("a")
        self.source("b")
        extra = {"entity": "Text", "id": "text:a", "body": "نص لا يتغير"}
        self.write(self.claims / "a.jsonl", [extra, locus("loc:a"), locus("loc:b", "src:b")])
        self.write(self.claims / "nested/b.jsonl", [locus("loc:c"), locus("loc:d", "src:b")])
        with patch.object(trust, "load_store", wraps=trust.load_store) as load, \
                patch.object(trust, "verify_locus", wraps=trust.verify_locus) as verify:
            self.assertEqual({"changed": 4, "kept": 0, "unrecovered": 0}, self.run_literalize())
        self.assertEqual([call("src:a", self.store), call("src:b", self.store)], load.call_args_list)
        self.assertEqual(4, verify.call_count)
        rows = [json.loads(x) for p in sorted(self.claims.rglob("*.jsonl")) for x in p.read_text().splitlines()]
        self.assertEqual(extra, rows[0])
        for row in rows[1:]:
            self.assertEqual(PRINTED, row["excerpt"])
            self.assertEqual(trust.excerpt_hash(QUOTE), row["excerpt_hash"])
        self.assertEqual({"changed": 0, "kept": 4, "unrecovered": 0}, self.run_literalize())

    def test_empty_and_missing_sources_are_cached_without_recovering_text(self):
        self.source("empty", [])
        file = self.write(self.claims / "a.jsonl", [locus("loc:a", "src:missing"),
            locus("loc:b", "src:empty"), locus("loc:c", "src:missing"), locus("loc:d", "src:empty")])
        before = file.read_bytes()
        with patch.object(trust, "load_store", wraps=trust.load_store) as load:
            self.assertEqual({"changed": 0, "kept": 0, "unrecovered": 4}, self.run_literalize())
        self.assertEqual([call("src:missing", self.store), call("src:empty", self.store)], load.call_args_list)
        self.assertEqual(before, file.read_bytes())

    def test_shared_source_rejections_and_unchanged_rows_keep_original_bytes(self):
        self.source(segments=[SEGMENT, {**SEGMENT, "page": 11, "origin": "modern_addition"},
                              {**SEGMENT, "page": 12, "origin": "other_work"}])
        changes = [{"excerpt_hash": "sha256:" + "0" * 64}, {"path": []}, {"page": None}, {"page": 20},
                   {"vol": 2}, {"path": ["كتاب الزكاة"]}, {"page": 11}, {"page": 12},
                   {"excerpt": "السلام", "excerpt_hash": trust.excerpt_hash("السلام")},
                   {"excerpt": NEXT_QUOTE, "excerpt_hash": trust.excerpt_hash(NEXT_QUOTE)}]
        file = self.write(self.claims / "bad.jsonl", [locus(f"loc:{i}", **x) for i, x in enumerate(changes)])
        before = file.read_bytes()
        with patch.object(trust, "load_store", wraps=trust.load_store) as load:
            self.assertEqual({"changed": 0, "kept": 0, "unrecovered": len(changes)}, self.run_literalize())
        self.assertEqual(1, load.call_count)
        self.assertEqual(before, file.read_bytes())

    def test_each_invocation_reloads_changed_source_and_different_store(self):
        file = self.write(self.claims / "a.jsonl", [locus("loc:a"), locus("loc:b")])
        self.source(segments=[{**SEGMENT, "origin": "modern_addition"}])
        self.assertEqual(2, self.run_literalize()["unrecovered"])
        other = self.root / "other"
        self.source(store=other)
        self.assertEqual(2, self.run_literalize(other)["changed"])
        self.source(segments=[SEGMENT])
        self.assertEqual(2, self.run_literalize()["kept"])
        self.assertTrue(file.exists())

    def test_missing_source_is_loaded_after_appearing(self):
        self.write(self.claims / "a.jsonl", [locus("loc:a")])
        self.assertEqual(1, self.run_literalize()["unrecovered"])
        self.source()
        self.assertEqual(1, self.run_literalize()["changed"])

    def test_loader_error_propagates_and_current_file_is_not_partially_written(self):
        file = self.write(self.claims / "a.jsonl", [locus("loc:a"), locus("loc:b", "src:b")])
        before = file.read_bytes()
        with patch.object(trust, "load_store", side_effect=[[SEGMENT], PermissionError("رفض القراءة")]):
            with self.assertRaisesRegex(PermissionError, "رفض القراءة"):
                self.run_literalize()
        self.assertEqual(before, file.read_bytes())
        self.source("a")
        self.source("b")
        self.assertEqual(2, self.run_literalize()["changed"])

    def test_verifier_error_after_cache_hit_is_not_hidden(self):
        self.source()
        file = self.write(self.claims / "a.jsonl", [locus("loc:a"), locus("loc:b")])
        before = file.read_bytes()
        with patch.object(trust, "literal_excerpt", side_effect=[PRINTED, ValueError("فشل التحقق")]), \
                patch.object(trust, "load_store", wraps=trust.load_store) as load:
            with self.assertRaisesRegex(ValueError, "فشل التحقق"):
                self.run_literalize()
        self.assertEqual(1, load.call_count)
        self.assertEqual(before, file.read_bytes())

    def test_recovered_text_with_wrong_hash_is_never_written(self):
        self.source()
        file = self.write(self.claims / "a.jsonl", [locus("loc:a")])
        before = file.read_bytes()
        with patch.object(trust, "literal_excerpt", return_value=NEXT_QUOTE):
            self.assertEqual(1, self.run_literalize()["unrecovered"])
        self.assertEqual(before, file.read_bytes())

    def test_malformed_store_fails_then_fresh_run_can_recover(self):
        file = self.write(self.claims / "a.jsonl", [locus("loc:a")])
        before = file.read_bytes()
        (self.store / "a.jsonl").write_text("{invalid\n", encoding="utf-8")
        with self.assertRaises(json.JSONDecodeError):
            self.run_literalize()
        self.assertEqual(before, file.read_bytes())
        self.source()
        self.assertEqual(1, self.run_literalize()["changed"])

    def test_non_locus_files_are_not_rewritten_or_loaded(self):
        file = self.claims / "a.jsonl"
        file.write_text('  {"entity": "Text", "body": "نص"}\n\n', encoding="utf-8")
        before = file.read_bytes()
        with patch.object(trust, "load_store") as load:
            self.assertEqual({"changed": 0, "kept": 0, "unrecovered": 0}, self.run_literalize())
        load.assert_not_called()
        self.assertEqual(before, file.read_bytes())


class PairProblemCacheTest(StoreFixture):
    def test_shared_empty_cache_is_filled_in_place_and_sources_load_once(self):
        self.source("a", PAIR)
        self.source("b", PAIR)
        cache = {}
        with patch.object(trust, "load_store", wraps=trust.load_store) as load:
            for sid in ("src:a", "src:b", "src:a", "src:b"):
                c, k = pair(sid)
                self.assertIsNone(trust.pair_problem(c, k, self.store, cache))
        self.assertEqual([call("src:a", self.store), call("src:b", self.store)], load.call_args_list)
        self.assertEqual({"src:a": PAIR, "src:b": PAIR}, cache)

    def test_missing_and_empty_sources_load_once_and_remain_rejected(self):
        self.source("empty", [])
        cache = {}
        with patch.object(trust, "load_store", wraps=trust.load_store) as load:
            for sid in ("src:missing", "src:empty", "src:missing", "src:empty"):
                c, k = pair(sid)
                self.assertIn("لا متن", trust.pair_problem(c, k, self.store, cache))
        self.assertEqual(2, load.call_count)
        self.assertEqual({"src:missing": [], "src:empty": []}, cache)

    def test_supplied_nonempty_and_empty_snapshots_do_not_read_disk(self):
        c, k = pair()
        for segments, expected in ((PAIR, None), ([], "لا متن")):
            with self.subTest(segments=segments):
                cache = {"src:a": deepcopy(segments)}
                before = deepcopy((c.entities, cache))
                with patch.object(trust, "load_store", side_effect=PermissionError("لا قراءة للقطة جاهزة")) as load:
                    result = trust.pair_problem(c, k, self.store, cache)
                load.assert_not_called()
                if expected is None:
                    self.assertIsNone(result)
                else:
                    self.assertIn(expected, result)
                self.assertEqual(before, (c.entities, cache))

    def test_first_load_failure_propagates_without_poisoning_shared_cache(self):
        c, k = pair()
        cache = {}
        with patch.object(trust, "load_store", side_effect=PermissionError("رفض القراءة")):
            with self.assertRaisesRegex(PermissionError, "رفض القراءة"):
                trust.pair_problem(c, k, self.store, cache)
        self.assertEqual({}, cache)
        self.source(segments=PAIR)
        self.assertIsNone(trust.pair_problem(c, k, self.store, cache))
        self.assertEqual({"src:a": PAIR}, cache)

    def test_malformed_json_fails_without_cache_entry_then_retries(self):
        c, k = pair()
        cache = {}
        (self.store / "a.jsonl").write_text("{invalid\n", encoding="utf-8")
        with self.assertRaises(json.JSONDecodeError):
            trust.pair_problem(c, k, self.store, cache)
        self.assertEqual({}, cache)
        self.source(segments=PAIR)
        self.assertIsNone(trust.pair_problem(c, k, self.store, cache))

    def test_independent_calls_reload_changes_and_never_share_store_paths(self):
        c, k = pair()
        self.source(segments=PAIR)
        with patch.object(trust, "load_store", wraps=trust.load_store) as load:
            self.assertIsNone(trust.pair_problem(c, k, self.store))
            self.source(segments=[])
            self.assertIn("لا متن", trust.pair_problem(c, k, self.store))
            other = self.root / "other"
            self.source(segments=PAIR, store=other)
            self.assertIsNone(trust.pair_problem(c, k, other))
        self.assertEqual(3, load.call_count)

    def test_pair_guard_owns_fresh_cache_each_time(self):
        c, k = pair()
        c.entities["claim:b"] = {**k, "id": "claim:b"}
        c.types["claim:b"] = "Claim"
        self.source(segments=PAIR)
        with patch.object(trust, "load_store", wraps=trust.load_store) as load:
            self.assertEqual([], trust.pair_guard(c, self.store))
            self.source(segments=[])
            self.assertEqual(2, len(trust.pair_guard(c, self.store)))
        self.assertEqual(2, load.call_count)

    def test_early_returns_never_load_store(self):
        c, k = pair()
        cases = [[], ["loc:a"], ["loc:a", "loc:b", "loc:c"], ["loc:a", "loc:missing"]]
        with patch.object(trust, "load_store") as load:
            for ids in cases:
                trust.pair_problem(c, {**k, "locus_ids": ids}, self.store)
            trust.pair_problem(c, {**k, "extractor": {"model": "deterministic:corroborate_sheet"}}, self.store)
            for field, value in (("source_id", "src:b"), ("vol", 2), ("path", ["كتاب الزكاة"]), ("page", 13)):
                probe = deepcopy(c)
                probe.entities["loc:b"][field] = value
                self.assertIsNotNone(trust.pair_problem(probe, k, self.store))
        load.assert_not_called()

    def test_pair_rejections_are_still_checked_after_cache_hits(self):
        c, k = pair()
        samples = [([], "لا متن"), ([{**s, "origin": "modern_addition"} for s in PAIR], "لا متن"),
                   ([{**s, "origin": "other_work"} for s in PAIR], "لا متن"),
                   ([{**PAIR[0], "text": QUOTE + " كلام" * 100}, PAIR[1]], "آخر متن"),
                   ([PAIR[0], {**PAIR[1], "text": "كلام " * 100 + NEXT_QUOTE}], "أوّل متن")]
        with patch.object(trust, "load_store") as load:
            for segments, expected in samples:
                with self.subTest(expected=expected):
                    self.assertIn(expected, trust.pair_problem(c, k, self.store, {"src:a": segments}))
        load.assert_not_called()

    def test_shared_cache_is_a_snapshot_not_a_cross_store_refresh(self):
        c, k = pair()
        self.source(segments=PAIR)
        other = self.root / "other"
        self.source(segments=[], store=other)
        cache = {}
        self.assertIsNone(trust.pair_problem(c, k, self.store, cache))
        self.assertIsNone(trust.pair_problem(c, k, other, cache))
        self.assertIn("لا متن", trust.pair_problem(c, k, other, {}))

    def test_malformed_cached_segment_error_is_not_hidden(self):
        c, k = pair()
        bad = deepcopy(PAIR)
        del bad[0]["text"]
        with self.assertRaises(KeyError):
            trust.pair_problem(c, k, self.store, {"src:a": bad})


if __name__ == "__main__":
    unittest.main()
