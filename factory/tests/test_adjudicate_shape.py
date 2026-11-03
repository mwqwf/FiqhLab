"""معايرة المصدر وشكل الجواب: بملفات حقيقية، دون تمويه بانِي الحالة أو التزوير."""
import json
import random
import tempfile
import unittest
from collections import Counter
from contextlib import ExitStack
from functools import partial
from pathlib import Path
from unittest import mock

from fiqhlab_factory import adjudicate as adj, audit_visual, family_verify, trust


class CalibrationFixture:
    def __init__(self, root):
        self.root = root
        self.entities, self.rows, self.sources, self.segments = [], [], {}, {}
        self.real = set()
        self.index = 0
        self.entities.extend([
            {"entity": "Variable", "id": "var:zakat.answer", "role": "jawab",
             "name_key": "text:answer", "values": ["one", "two"]},
            {"entity": "Text", "key": "text:answer.value.one", "lang": "ar", "body": "واحد"},
            {"entity": "Text", "key": "text:answer.value.two", "lang": "ar", "body": "اثنان"},
        ])

    def add(self, source="أ", value=True, real=False, rank="R1", status="active", twin=None):
        self.index += 1
        i = self.index
        qid, mid, lid, cid = f"qawl:zakat.p{i}", f"masala:zakat.p{i}", f"loc:p{i}", f"claim:p{i}"
        sid = f"src:{source}"
        self.sources[sid] = {"entity": "Source", "id": sid, "title": f"مصدر {source}"}
        ruling = {"hukm": "THABIT" if value else "JAIZ", "conditions": {"const": True}}
        if value:
            ruling["value"] = {"var": "var:zakat.answer", "value": "one"}
        q = {"entity": "Qawl", "id": qid, "masala_id": mid, "holder": "أحمد",
             "claims": [cid], "ruling": ruling, "trust": "R0" if real else rank, "status": status}
        claim = {"entity": "Claim", "id": cid, "subject_ref": qid,
                 "locus_ids": [twin or lid], "status": "disputed" if real else "active"}
        self.entities.extend([q, claim,
            {"entity": "Masala", "id": mid, "question_key": f"text:p{i}.question"},
            {"entity": "Text", "key": f"text:p{i}.question", "lang": "ar",
             "body": "ما مقدار الجواب؟" if value else "هل يجوز الفعل؟"},
        ])
        if not twin:
            excerpt = f"قال أحمد في المسألة {i} واحد" if value else f"قال أحمد في المسألة {i} يجوز الفعل"
            self.entities.append({"entity": "Locus", "id": lid, "source_id": sid,
                                  "page": i, "path": ["الزكاة"], "excerpt": excerpt})
            self.segments.setdefault(sid, []).append({"page": i, "path": ["الزكاة"],
                                                       "origin": "author", "text": excerpt + " في هذا النص."})
        if real:
            self.real.add(qid)
            self.rows.append({"qawl": qid, "why": adj.DISPUTE, "verifier": {"why": "مختلف فيه"}})
        return qid, lid

    def write(self):
        def rows(path, data):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in data), encoding="utf-8")
        rows(self.root / "claims/common/sources.jsonl", self.sources.values())
        rows(self.root / "claims/zakat/fixture.jsonl", self.entities)
        rows(self.root / "qa/review_queue.jsonl", self.rows)
        for sid, segments in self.segments.items():
            rows(self.root / "factory/store" / f"{sid.split(':', 1)[1]}.jsonl", segments)

    def patches(self):
        self.write()
        stack = ExitStack()
        stack.enter_context(mock.patch.object(adj, "ROOT", self.root))
        stack.enter_context(mock.patch.object(audit_visual, "ROOT", self.root))
        stack.enter_context(mock.patch.object(adj, "QUEUE", self.root / "qa/review_queue.jsonl"))
        stack.enter_context(mock.patch.object(adj, "load_store", partial(trust.load_store, store=self.root / "factory/store")))
        return stack


class ShapeCalibrationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.fixture = CalibrationFixture(self.root / "repo")

    def add(self, n, **kw):
        return [self.fixture.add(**kw) for _ in range(n)]

    def export(self, name="sheet", **kw):
        out, key = self.root / name, self.root / f"{name}.key.json"
        with self.fixture.patches():
            report = adj.export_sheet("zakat", out, key, seed=20261103, **kw)
        if kw.get("dry_run"):
            return report, [], {}
        sheet = [c for p in sorted(out.glob("batch_*.json")) for c in json.loads(p.read_text())]
        return report, sheet, json.loads(key.read_text())

    def assert_no_output(self):
        self.assertFalse((self.root / "sheet").exists())
        self.assertFalse((self.root / "sheet.key.json").exists())

    def test_all_value_real_has_twenty_distinct_value_forgeries(self):
        self.add(3, real=True)
        self.add(25)
        self.add(40, value=False)
        report, sheet, key = self.export()
        self.assertEqual((3, 20), (report["real"], report["forged"]))
        self.assertTrue(all(c["value"] != adj.NO_VALUE for c in sheet))
        origins = [v["qawl"] for v in key["items"].values() if v["kind"] != "real"]
        self.assertEqual(20, len(set(origins)))
        self.assertFalse(set(origins) & self.fixture.real)
        self.assertEqual("v8", key["tool"])
        self.assertTrue(all(set(c) == {"id", "title", "question", "who", "hukm", "value",
                                      "conditions", "excerpt", "objection", "context"} for c in sheet))
        self.assertEqual({adj.NEUTRAL}, {c["objection"] for c in sheet})

    def test_all_no_value_real_never_receives_value_forgeries(self):
        self.add(3, real=True, value=False)
        self.add(25, value=False)
        self.add(40)
        _, sheet, _ = self.export()
        self.assertTrue(all(c["value"] == adj.NO_VALUE for c in sheet))

    def test_joint_source_and_shape_quotas_with_largest_remainders(self):
        for source, value, count in [("أ", True, 3), ("أ", False, 2), ("ب", True, 1)]:
            self.add(count, source=source, value=value, real=True)
            self.add(25, source=source, value=value)
        self.add(30, source="ب", value=False)
        self.add(30, source="ج")
        _, sheet, key = self.export()
        counts = Counter((c["title"], c["value"] != adj.NO_VALUE) for c in sheet
                         if key["items"][c["id"]]["kind"] != "real")
        self.assertEqual({("مصدر أ", True): 10, ("مصدر أ", False): 7, ("مصدر ب", True): 3}, counts)
        self.assertEqual(20, sum(counts.values()))

    def test_joint_not_just_marginal_balance(self):
        self.add(1, real=True, source="أ", value=True)
        self.add(1, real=True, source="ب", value=False)
        self.add(30, source="أ", value=False)
        self.add(30, source="ب", value=True)
        with self.assertRaisesRegex(SystemExit, "0/10"):
            self.export()
        self.assert_no_output()

    def test_eighteen_do_not_become_twenty_by_source_fallback_or_reuse(self):
        self.add(3, real=True)
        self.add(18)
        self.add(40, source="ب")
        self.add(40, value=False)
        with self.assertRaisesRegex(SystemExit, "18/20"):
            self.export()
        self.assert_no_output()

    def test_shortage_in_one_shape_does_not_borrow_the_other_shapes_quota(self):
        self.add(1, real=True)
        self.add(1, real=True, value=False)
        self.add(9)
        self.add(40, value=False)
        with self.assertRaisesRegex(SystemExit, "9/10"):
            self.export()
        self.assert_no_output()

    def test_r0_retired_real_and_live_locus_twin_cannot_fill_shortage(self):
        q, locus = self.add(1, real=True)[0]
        self.add(19)
        self.add(10, rank="R0")
        self.add(10, status="retired")
        self.add(10, twin=locus)
        with self.assertRaisesRegex(SystemExit, "19/20"):
            self.export()
        self.assert_no_output()

    def test_seed_replay_and_dry_run(self):
        self.add(2, real=True)
        self.add(30)
        _, first, key1 = self.export("one")
        _, second, key2 = self.export("two")
        self.assertEqual(first, second)
        self.assertEqual(key1, key2)
        report, _, _ = self.export(dry_run=True)
        self.assertEqual((2, 20, []), (report["real"], report["forged"], report["batches"]))
        self.assert_no_output()

    def test_shortage_also_fails_dry_run(self):
        self.add(1, real=True)
        self.add(18)
        with self.assertRaisesRegex(SystemExit, "18/20"):
            self.export(dry_run=True)
        self.assert_no_output()

    def test_d134_no_hukm_forgery_for_value_answers(self):
        self.add(1, real=True)
        self.add(25)
        _, _, key = self.export()
        self.assertNotIn("hukm", {v["kind"] for v in key["items"].values()})
        self.assertNotIn("value", {v["kind"] for v in key["items"].values()})
        self.assertEqual({"holder", "excerpt"}, {v["kind"] for v in key["items"].values()} - {"real"})

    def test_family_verify_can_build_with_sufficient_matching_support(self):
        self.add(1, real=True)
        self.add(25)
        with self.fixture.patches():
            ctxt = adj._load("zakat")
            target = [(ctxt["entities"][q], ctxt["disputed"][q]) for q in self.fixture.real]
            sheet, key, skipped = family_verify.build_sheet("zakat", target, ctxt=ctxt)
        self.assertEqual((21, 21, []), (len(sheet), len(key), skipped))
        self.assertEqual(20, sum(v["kind"] != "real" for v in key.values()))
        self.assertTrue(all(c["value"] != adj.NO_VALUE for c in sheet))

    def test_key_inside_batches_is_rejected_before_writing(self):
        self.add(1, real=True)
        self.add(25)
        out = self.root / "sheet"
        with self.fixture.patches(), self.assertRaisesRegex(SystemExit, "المفتاحُ داخل"):
            adj.export_sheet("zakat", out, out / "key.json", seed=20261103)
        self.assertFalse(out.exists())

    def test_shortage_preserves_existing_v5_sheet_and_key_bytes(self):
        self.add(1, real=True)
        self.add(18)
        out, key = self.root / "sheet", self.root / "sheet.key.json"
        out.mkdir()
        old_batch = b'[{"id":"c001","value":"legacy"}]\n'
        old_key = b'{"tool":"v5","items":{}}\n'
        (out / "batch_01.json").write_bytes(old_batch)
        key.write_bytes(old_key)
        with self.assertRaisesRegex(SystemExit, "18/20"):
            self.export()
        self.assertEqual(old_batch, (out / "batch_01.json").read_bytes())
        self.assertEqual(old_key, key.read_bytes())
        self.assertEqual(["batch_01.json"], [p.name for p in out.iterdir()])

    def test_family_verify_shared_selector_is_also_strict(self):
        self.add(1, real=True)
        self.add(18)
        self.add(30, source="ب")
        with self.fixture.patches():
            ctxt = adj._load("zakat")
            target = [(ctxt["entities"][q], ctxt["disputed"][q]) for q in self.fixture.real]
            with self.assertRaisesRegex(SystemExit, "18/20"):
                family_verify.build_sheet("zakat", target, ctxt=ctxt)
        self.assert_no_output()

    def test_family_verify_shortage_never_calls_judge_or_apply_or_writes_log(self):
        self.add(1, real=True)
        self.add(18)
        self.add(30, source="ب")
        log = self.root / "family/log.jsonl"
        with self.fixture.patches():
            ctxt = adj._load("zakat")
            target = [(ctxt["entities"][q], ctxt["disputed"][q]) for q in self.fixture.real]
            with mock.patch.object(family_verify, "targets", return_value=target), \
                    mock.patch.object(family_verify, "judge_client") as judge, \
                    mock.patch.object(family_verify, "ask_sheet") as ask, \
                    mock.patch.object(family_verify, "apply") as apply:
                with self.assertRaisesRegex(SystemExit, "18/20"):
                    family_verify.run("zakat", seed=20261103, log=log)
                judge.assert_not_called()
                ask.assert_not_called()
                apply.assert_not_called()
        self.assertFalse(log.parent.exists())



class QuotaAndSelectionTest(unittest.TestCase):
    def case(self, qid, title="أ", value="واحد"):
        return {"qawl": qid, "title": title, "value": value, "question": "ما المقدار؟",
                "who": "أحمد", "hukm": "THABIT", "excerpt": "قال أحمد واحد", "context": "قال أحمد واحد"}

    def test_rounding_ties_are_stable_and_do_not_depend_on_real_order(self):
        real = [self.case("r1", "أ"), self.case("r2", "ب"), self.case("r3", "ج")]
        expected = {("أ", True): 7, ("ب", True): 7, ("ج", True): 6}
        self.assertEqual(expected, adj._calibration_quotas(real, 20))
        self.assertEqual(expected, adj._calibration_quotas(list(reversed(real)), 20))

    def test_rounding_does_not_silently_drop_a_rare_real_stratum(self):
        real = [self.case(f"r{i}") for i in range(100)] + [self.case("rare", "ب")]
        with self.assertRaisesRegex(SystemExit, "التقريب"):
            adj._calibration_quotas(real, 20)

    def test_empty_real_has_no_defined_strata(self):
        with self.assertRaises(SystemExit):
            adj._calibration_quotas([], 20)

    def test_duplicate_origins_and_real_case_are_not_reused(self):
        real = [self.case("real")]
        pool = [real[0]] + [self.case(f"p{i}") for i in range(18)] * 3
        with self.assertRaisesRegex(SystemExit, "18/20"):
            adj._forgeries(real, pool, 20, random.Random(20261103))

    def test_empty_alternate_value_does_not_change_output_shape(self):
        real = [self.case("real")]
        pool = [dict(self.case(f"p{i}"), value_ref={"var": "var:x", "value": "one"}) for i in range(20)]
        forged = adj._forgeries(real, pool, 20, random.Random(20261103), {"var:x": [("one", "واحد"), ("two", "")]})
        self.assertTrue(all(adj._calibration_stratum(f) == ("أ", True) for _, f in forged))
        self.assertNotIn("value", {kind for kind, _ in forged})


if __name__ == "__main__":
    unittest.main()
