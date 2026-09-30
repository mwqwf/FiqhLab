"""`recast ingest` لا يلد قولاً هو قولٌ نشطٌ في مسألته (D-128 · قِيس 2026-09-30).

«أهل العراق» في b174 وُلد من recast قولاً ثانياً بالمقتطف والحكم والقيد أنفسهم، فظهر في المسألة مرّتين.
البصمة: المذهب، والقائلُ بعد التطبيع، والحكم، والقيد — لا المقتطف (قد يُنقل القولُ نفسُه من موضعٍ آخر).
"""
import json
import unittest

from fiqhlab_factory import recast
from tests.test_recast import GOOD, P10, STUCK, _Base, _r, _w


class Twins(_Base):

    def setUp(self):
        super().setUp()
        rows = _r(self.part)
        for r in rows:   # القولُ النشطُ R1 له قائلٌ مسمّى
            if r.get("id") == GOOD:
                r["holder"] = "مالك"
        _w(self.part, rows)

    def test_a_new_opinion_equal_to_an_active_one_is_refused_and_nothing_is_written(self):
        before = self.snapshot()
        self.answer({"qawl": STUCK, "aqwal": [
            {"who": "مالكٌ ", "madhhab": "maliki", "hukm": "LA_YAJUZ", "conditions": {"const": True},
             "excerpt": P10[2]}]})
        s = self.ingest()
        self.assertFalse(s["applied"])
        self.assertTrue(any("يطابق قولاً نشطاً" in e and GOOD in e for e in s["errors"]), s["errors"])
        self.assertEqual(before, self.snapshot())

    def test_two_equal_new_opinions_in_one_run_are_refused(self):
        same = {"who": "الشافعي في الجديد", "madhhab": "shafii", "hukm": "JAIZ",
                "conditions": {"var": "freedom", "op": "eq", "value": "partial"}}
        self.answer({"qawl": STUCK, "aqwal": [
            dict(same, excerpt="فقال الشافعي في الجديد ما كسبه بجزيه الحر لورثته"),
            dict(same, excerpt="ما كسبه بجزيه الحر لورثته ولا يرث هو ممن مات شيا")]})
        s = self.ingest()
        self.assertFalse(s["applied"])
        self.assertTrue(any("يطابق" in e for e in s["errors"]), s["errors"])

    def test_same_holder_under_another_condition_is_not_a_twin(self):
        self.answer({"qawl": STUCK, "aqwal": [
            {"who": "مالك", "madhhab": "maliki", "hukm": "LA_YAJUZ",
             "conditions": {"var": "freedom", "op": "eq", "value": "none"}, "excerpt": P10[2]}]})
        s = self.ingest(dry=True)
        self.assertEqual([], s["errors"])
        self.assertEqual(1, len(s["recast"]))

    def test_signature_normalizes_the_holder_only(self):
        a = recast._signature("maliki", "مالكٌ  ", "LA_YAJUZ", {"const": True})
        self.assertEqual(a, recast._signature("maliki", "مالك", "LA_YAJUZ", {"const": True}))
        self.assertNotEqual(a, recast._signature("maliki", "مالك", "JAIZ", {"const": True}))
        self.assertNotEqual(a, recast._signature("shafii", "مالك", "LA_YAJUZ", {"const": True}))
        self.assertNotEqual(a, recast._signature("maliki", "مالك", "LA_YAJUZ", json.loads('{"const": false}')))


if __name__ == "__main__":
    unittest.main()
