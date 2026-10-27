"""D-193: وسمُ الخلاف داخل المذهب آليّاً من نصّ الصفحة — التصريحُ يُقدَّم، والمختلطُ والمجهولُ للحَكَم."""
import unittest
from pathlib import Path

from fiqhlab_factory import curate

ROOT = Path(__file__).resolve().parents[2]


class RankWordTest(unittest.TestCase):
    def test_declaration_beats_the_nearest_word(self):
        # المهذّب: «ففيه وجهان بناء على القولين … أحدهما» — وجهان لا قولان
        self.assertEqual("wajh", curate._rank_word("ففيه وجهان بناء على القولين فيما يفدى به أحدهما لا يجب")[0])

    def test_each_kind_and_none(self):
        self.assertEqual("qawl", curate._rank_word("ففيه قولان أحدهما أن القربى تحجب")[0])
        self.assertEqual("riwaya", curate._rank_word("وفيه روايتان إحداهما")[0])
        self.assertEqual("wajh", curate._rank_word("وهو قول بعض أصحابنا لان الاكثر")[0])
        self.assertEqual("qawl", curate._rank_word("وهو أحد قولي الشافعي")[0])
        self.assertIsNone(curate._rank_word("واختلف الناس في هذا"))


class PipelineHookTest(unittest.TestCase):
    def test_autorank_runs_after_extraction_and_after_books(self):
        sh = (ROOT / "scripts" / "factory_daily.sh").read_text(encoding="utf-8")
        x = sh[sh.index("if want extract"):sh.index("# (1ب)")]
        self.assertIn('curate autorank "$X_PACK"', x)
        b = sh[sh.index("if want books"):]
        b = b[:b.index("\nfi\n")]
        self.assertLess(b.index('curate autorank "$ap"'), b.index('chain_env="$root/factory/store/raw/chain.env"'))


if __name__ == "__main__":
    unittest.main()
