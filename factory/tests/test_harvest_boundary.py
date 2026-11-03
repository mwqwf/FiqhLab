"""تشخيص القطع لا يغيّر الشاهد أو الهوية أو أحكام المسارات التاريخية."""
import contextlib
import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fiqhlab_factory import sabab, edges_harvest as edges, harvest_boundary as hb
from fiqhlab_factory.arabic import normalize
from test_sabab import rows_for as sabab_fixture
from test_edges_harvest import rows_for as edge_fixture


def text_at(n, kind):
    prefix = "وسبب اختلافهم" if kind == "sabab" else "لان الاصل حياته"
    return prefix + " " + " ".join(["لفظ"] * (n - len(prefix.split())))


def details(text, kind):
    return sabab.sentence_details(text) if kind == "sabab" else edges.sentence_details("qaida", text)


class BoundaryTests(unittest.TestCase):
    def test_exact_limit_and_one_more_at_marker_and_segment_end(self):
        for kind, limit in (("sabab", 45), ("edge", 30)):
            for n in (limit - 1, limit, limit + 1):
                for end in ("", " * كلام لاحق", ": كلام لاحق"):
                    with self.subTest(kind=kind, n=n, end=end):
                        detail, = details(text_at(n, kind) + end, kind)
                        self.assertIs(detail[-1]["word_limit_truncated"], n > limit)
                        self.assertEqual(min(n, limit), len(detail[-2].split()))
                        self.assertEqual("word_limit" if n > limit else "end_marker" if end else "end_of_segment",
                                         detail[-1]["stop"])
                        legacy = sabab.sentences(text_at(n, kind) + end) if kind == "sabab" else edges.sentences("qaida", text_at(n, kind) + end)
                        self.assertEqual(tuple(detail[:-1]), legacy[0])

    def test_other_end_markers_keep_historical_boundary(self):
        for kind, endings in (("sabab", ".؟?«"), ("edge", ".؟?()،,")):
            for end in endings:
                detail, = details(text_at(10, kind) + end + " لفظ " * 60, kind)
                self.assertFalse(detail[-1]["word_limit_truncated"])
                self.assertEqual("end_marker", detail[-1]["stop"])

    def test_preceding_negation_remains_outside_excerpt(self):
        text = "وما كان " + text_at(10, "sabab")
        detail, = details(text, "sabab")
        self.assertNotIn("وما كان", detail[-2])
        self.assertFalse(detail[-1]["word_limit_truncated"])
        self.assertIn("صدر النص", hb.NOTICE)

    def test_exception_back_limit_is_not_word_limit_certificate(self):
        text = "لفظ " * 25 + "الا في الاكدريه لفظ لفظ"
        detail, = edges.sentence_details("exception", text)
        self.assertGreater(detail[0], 0)
        self.assertFalse(detail[-1]["word_limit_truncated"])

    def test_historical_whitespace_filter_preserved(self):
        self.assertEqual([], edges.sentences("qaida", "لان الاصل حياته  لفظ لفظ لفظ"))
        self.assertEqual("وسبب اختلافهم لفظ لفظ لفظ لفظ", sabab.sentences("وسبب اختلافهم  لفظ لفظ لفظ لفظ")[0][1])

    def test_warning_is_visible_even_with_no_truncated_row(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            hb.print_warning([])
        self.assertIn("سقف الكلمات: 0", out.getvalue())
        self.assertIn("لا يمنع", out.getvalue())


class DiagnoseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.row = {"source_id": "src:bk", "page": 7, "path": ["كتاب"], "kind": "qaida",
                    "excerpt": text_at(30, "edge")}

    def store(self, texts, **over):
        segs = [{"page": 7, "path": ["كتاب"], "text": t, **over} for t in texts]
        (self.root / "bk.jsonl").write_text("\n".join(json.dumps(s, ensure_ascii=False) for s in segs))

    def test_legacy_and_forged_metadata_are_ignored_both_ways(self):
        for truncated in (True, False):
            self.store([text_at(31 if truncated else 30, "edge")])
            for incoming in (None, True, False, "false", {}):
                row = copy.deepcopy(self.row)
                if incoming is not None:
                    row["harvest_boundary"] = {"word_limit_truncated": incoming}
                before = copy.deepcopy(row)
                result = hb.diagnose(row, "edge", store=self.root)
                self.assertIs(result["word_limit_truncated"], truncated)
                self.assertEqual("source_recomputed", result["reason"])
                self.assertEqual(before, row)

    def test_missing_source_or_location_or_unmatched_text_unknown(self):
        self.assertIsNone(hb.diagnose(self.row, "edge", store=self.root)["word_limit_truncated"])
        self.store(["نص آخر لا يطابق الشاهد"])
        self.assertIsNone(hb.diagnose(self.row, "edge", store=self.root)["word_limit_truncated"])
        for field in ("source_id", "page", "path"):
            row = dict(self.row); row.pop(field)
            self.assertEqual("missing_location", hb.diagnose(row, "edge", store=self.root)["reason"])

    def test_conflicting_prefix_is_unknown(self):
        self.store([text_at(30, "edge"), text_at(31, "edge")])
        result = hb.diagnose(self.row, "edge", store=self.root)
        self.assertIsNone(result["word_limit_truncated"])
        self.assertEqual("ambiguous_source", result["reason"])

    def test_conflicting_stop_with_same_flag_is_unknown(self):
        self.store([text_at(30, "edge"), text_at(30, "edge") + " * لاحق"])
        result = hb.diagnose(self.row, "edge", store=self.root)
        self.assertIsNone(result["word_limit_truncated"])
        self.assertEqual("ambiguous_source", result["reason"])

    def test_invalid_location_never_reads_store(self):
        bad = [{"source_id": sid} for sid in ("src:", "src:..", "src:.", "src:../bk", "src:a/b", "src:a\\b", "src:a:b", "src:a\0")]
        bad += [{"page": True}, {"page": "7"}, {"vol": False}, {"vol": "1"},
                {"path": "كتاب"}, {"path": [3]}, {"path": [""]}]
        for over in bad:
            with self.subTest(over=over), patch.object(hb, "load_store", side_effect=AssertionError("لا قراءة")):
                result = hb.diagnose({**self.row, **over}, "edge", store=self.root)
                self.assertEqual("invalid_candidate", result["reason"])
                self.assertIsNone(result["word_limit_truncated"])

    def test_path_volume_and_author_are_respected(self):
        for over in ({"path": ["غيره"]}, {"page": 8}, {"origin": "other_work"}):
            self.store([text_at(31, "edge")], **over)
            self.assertIsNone(hb.diagnose(self.row, "edge", store=self.root)["word_limit_truncated"])
        self.store([text_at(31, "edge")], vol=2)
        self.assertIsNone(hb.diagnose({**self.row, "vol": 1}, "edge", store=self.root)["word_limit_truncated"])
        self.assertTrue(hb.diagnose({**self.row, "vol": 2}, "edge", store=self.root)["word_limit_truncated"])

    def test_sabab_diacritics_match_without_changing_excerpt(self):
        self.store([text_at(46, "sabab")])
        row = {**self.row, "excerpt": text_at(45, "sabab").replace("وسبب", "وَسَبَبُ")}
        self.assertTrue(hb.diagnose(row, "sabab", store=self.root)["word_limit_truncated"])

    def test_cli_read_only_and_failure_no_partial_output(self):
        self.store([text_at(31, "edge")])
        candidate = self.root / "candidate.jsonl"
        candidate.write_text(json.dumps(self.row))
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(0, hb.main(["edge", str(candidate), "--store", str(self.root)]))
        self.assertTrue(json.loads(out.getvalue())[0]["word_limit_truncated"])
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir()})
        candidate.write_text(json.dumps(self.row) + '\n{')
        before = {p.name: p.read_bytes() for p in self.root.iterdir()}
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(json.JSONDecodeError):
            hb.main(["edge", str(candidate), "--store", str(self.root)])
        self.assertEqual("", out.getvalue())
        self.assertEqual(before, {p.name: p.read_bytes() for p in self.root.iterdir()})


class IntegrationTests(unittest.TestCase):
    def test_harvest_metadata_identity_and_export_compatibility(self):
        for kind, module, fixture in (("sabab", sabab, sabab_fixture), ("edge", edges, edge_fixture)):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                built = fixture(root)
                store = built[1] if kind == "sabab" else built
                rows = module.harvest("p", ["bk"], claims_dir=root / "claims", store=store)
                self.assertTrue(rows)
                identity = sabab.sabab_ident if kind == "sabab" else edges.edge_ident
                for row in rows:
                    old = {k: v for k, v in row.items() if k != "harvest_boundary"}
                    self.assertEqual(identity(old), identity(row))
                    self.assertEqual(row["harvest_boundary"]["word_limit_truncated"],
                                     hb.diagnose(row, kind, store=store)["word_limit_truncated"])
                files = []
                for i, rs in enumerate((rows, [{k: v for k, v in r.items() if k != "harvest_boundary"} for r in rows])):
                    candidate = root / f"cand{i}.jsonl"
                    module.write_candidates(rs, candidate)
                    out, key = root / f"sheet{i}", root / f"key{i}.json"
                    module.export_sheet("p", out, key, root=root, candidates=candidate, store=store, forged=1)
                    files.append(({p.name: p.read_bytes() for p in out.iterdir()}, key.read_bytes()))
                self.assertEqual(files[0], files[1])

    def test_normal_harvest_cli_prints_warning(self):
        for module in (sabab, edges):
            out = io.StringIO()
            with patch.object(module, "harvest", return_value=[]), patch.object(module, "write_candidates"), contextlib.redirect_stdout(out):
                self.assertEqual(0, module.main(["harvest", "p"]))
            self.assertIn("سقف الكلمات", out.getvalue())
            self.assertIn("لا يمنع", out.getvalue())
