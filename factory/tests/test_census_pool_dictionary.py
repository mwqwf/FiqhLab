"""المجتمع الممرر لا يسقط معجم أسماء القيود من حارس المزوّرات."""
import unittest
from unittest import mock
from pathlib import Path
from types import SimpleNamespace
from fiqhlab_factory import claims
from fiqhlab_factory import audit_visual as av
from tests import test_census as tc


class PoolDictionaryTest(unittest.TestCase):
    setUp = tc.CensusTest.setUp
    tearDown = tc.CensusTest.tearDown
    rows = tc.CensusTest.rows

    def test_pool_conditions_named_in_question_are_not_forged(self):
        p = tc.pool(12)
        for r in p:
            r["question"] = "هل ينقطع التوارث إذا تم اللعان وفرّق الحاكم؟"
            r["conditions"] = {"var": "var:liaan", "op": "eq", "value": True}
        ar = {"var": {"var:liaan": "تمام اللعان وتفريق الحاكم"}, "val": {}, "hukm": {}}
        av.census("faraid", provider=self.d, out_dir=self.out, pool=p, leaves_index=tc.LEAVES,
                  fetch=tc.fetch, titles={}, ar=ar, legacy_sheets=[])
        forged = [r for r in self.rows() if r.get("_forge")]
        self.assertTrue(forged)
        self.assertTrue(all(r["_forge"] != "condition" for r in forged))

    def test_dictionary_detects_actual_round_one_liaan_case(self):
        r = {"var": "var:faraid.b118.tamam_liaan_wa_tafriq", "op": "eq", "value": True}
        ar = {"var": {r["var"]: "تمام اللعان وتفريق الحاكم"}, "val": {}}
        self.assertTrue(av._in_question(r, "هل ينقطع التوارث بين الزوجين إذا تمّ اللعان وفرّق الحاكم بينهما؟", ar))

    def test_default_dictionary_uses_explicit_base_in_both_paths(self):
        p = tc.pool(12)
        base = Path(self.tmp.name) / "alternative-claims"
        corpus = SimpleNamespace(of=lambda kind: [])
        av.census("faraid", provider=self.d, out_dir=self.out, pool=p,
                  leaves_index=tc.LEAVES, fetch=tc.fetch, titles={}, ar={}, legacy_sheets=[])
        with mock.patch.object(claims, "load", return_value=corpus) as load, \
             mock.patch.object(av, "_arabic", return_value={}) as arabic:
            av.census("faraid", provider=self.d, out_dir=self.out, pool=p, base=base,
                      leaves_index=tc.LEAVES, fetch=tc.fetch, titles={}, ctx={},
                      legacy_sheets=[], dry_run=True)
            arabic.assert_called_with(corpus)
            load.assert_called_with(base)
            arabic.reset_mock(); load.reset_mock()
            av.census_recheck("faraid", provider=self.d, out_dir=self.out, pool=p, base=base,
                              leaves_index=tc.LEAVES, fetch=tc.fetch, titles={}, ctx={},
                              dry_run=True, rank=False, build=False)
            arabic.assert_called_with(corpus)
            load.assert_called_with(base)

    def test_no_manifest_does_not_load_corpus_just_for_status(self):
        with mock.patch.object(claims, "load", side_effect=AssertionError("unnecessary corpus load")):
            result = av.census("faraid", provider=self.d, out_dir=self.out, pool=tc.pool(12),
                               leaves_index=tc.LEAVES, fetch=tc.fetch, titles={}, ar={},
                               ctx={}, legacy_sheets=[])
        self.assertIn("status", result)
