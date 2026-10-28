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

    def test_normalized_patterns_and_imam_two_views_d205(self):
        # البداية ص231 (الحليّ المتّخذ للكراء): «واختلف قول مالك … فمرّة … ومرّة …» — قولان للإمام
        self.assertEqual("qawl", curate._rank_word("واختلف قول مالك في الحلى المتخذ للكراء ففرة شبهه")[0])
        self.assertEqual("qawl", curate._rank_word("وهو مالك في قوله الآخر")[0])
        # كانت بالتاء المربوطة فلا تطابق النصَّ المطبَّع قطّ
        self.assertEqual("riwaya", curate._rank_word("وعنه رواية أخرى أنه لا يرث")[0])
        self.assertEqual("riwaya", curate._rank_word("واختلفت الرواية عن أحمد في ذلك")[0])

    def test_plural_riwayat_of_zad_al_maad(self):
        # زاد المعاد ص102: «ثلاثة أقوال وهي روايات منصوصات عن أحمد» — الأقربُ إلى المقتطف «روايات» فهي روايات
        self.assertEqual("riwaya", curate._rank_word(
            "واما قبله فللعلماء ثلاثة اقوال وهي روايات منصوصات عن احمد احدها لا يجوز والثاني يجوز")[0])
        # ص133: «فجعل الشافعي وأحمد في إحدى الروايات عنه…» و«وأحمد في الرواية الأخرى عنه»
        self.assertEqual("riwaya", curate._rank_word("فجعل الشافعي وأحمد في إحدى الروايات عنه التأثير للسفر الطويل")[0])
        self.assertEqual("wajh", curate._rank_word("وفي المسألة ثلاثة أوجه أحدها")[0])
        # ⛔ وروايات الحديث وأقوال الصحابة ليست خلافاً داخل المذهب
        self.assertIsNone(curate._rank_word("وفي بعض الروايات أنه صلى ركعتين"))
        self.assertIsNone(curate._rank_word("وهذه أقوال الصحابة في المسألة"))

    def test_every_alternative_matches_its_own_normalized_phrase_d205(self):
        from fiqhlab_factory.arabic import normalize
        for rank, rx in curate._RANK_WORDS:
            for alt in rx.pattern.split("|"):
                if "(" in alt:
                    continue
                with self.subTest(rank=rank, alt=alt):
                    self.assertEqual(normalize(alt), alt, "النمطُ ليس بصيغته المطبَّعة فلن يطابق نصَّ الصفحة")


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
