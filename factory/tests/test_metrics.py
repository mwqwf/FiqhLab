"""مؤشّرا الإنتاجيّة (M3.11 · D-052): يُحسبان من أثرٍ مكتوب، و**لا يُخمَّنان** حين يغيب الأثر."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import metrics


def claims(tmp: Path, pack="faraid", n=6):
    d = tmp / "claims" / pack
    d.mkdir(parents=True)
    for i in range(n):
        (d / f"p{i}.jsonl").write_text(
            json.dumps({"entity": "Masala", "id": f"masala:{i}", "bab_id": "bab:faraid"},
                       ensure_ascii=False) + "\n", encoding="utf-8")
    return d


class MasailPerDayTest(unittest.TestCase):
    def test_rate_counts_working_days_not_calendar_days(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            d = claims(tmp, n=6)
            days = {f: ("2026-09-01" if i < 3 else "2026-09-10") for i, f in enumerate(sorted(d.glob("*.jsonl")))}
            with mock.patch.object(metrics, "ROOT", tmp), \
                 mock.patch.object(metrics, "_first_commit_days", lambda p: days):
                m = metrics.masail_per_day("faraid")
            self.assertEqual(6, m["masail"])
            self.assertEqual(2, m["working_days"], "⛔ تسعةُ أيامٍ بين الإيداعين ليست تسعةَ أيامِ عمل")
            self.assertEqual(3.0, m["rate"])

    def test_no_git_means_no_number_invented(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            claims(tmp)
            with mock.patch.object(metrics, "ROOT", tmp), \
                 mock.patch.object(metrics, "_first_commit_days", lambda p: {}):
                m = metrics.masail_per_day("faraid")
            self.assertIsNone(m["rate"])
            self.assertIn("git", m["why"])


class PaperToPackTest(unittest.TestCase):
    def sheetlog(self, tmp: Path, rows):
        p = tmp / "qa" / "audits"
        p.mkdir(parents=True)
        (p / "log.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                     encoding="utf-8")

    def test_span_is_from_first_commit_to_the_last_passing_audit(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            d = claims(tmp, n=2)
            self.sheetlog(tmp, [{"pack": "faraid", "pass": True, "date": "2026-09-21", "audit_tag": "machine"}])
            days = {f: "2026-09-01" for f in d.glob("*.jsonl")}
            with mock.patch.object(metrics, "ROOT", tmp), \
                 mock.patch.object(metrics, "_first_commit_days", lambda p: days):
                r = metrics.paper_to_pack_days("faraid")
            self.assertEqual(20, r["days"])
            self.assertEqual("machine", r["audit"])

    def test_a_failed_audit_does_not_close_the_indicator(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            d = claims(tmp, n=2)
            self.sheetlog(tmp, [{"pack": "faraid", "pass": False, "date": "2026-09-21"}])
            days = {f: "2026-09-01" for f in d.glob("*.jsonl")}
            with mock.patch.object(metrics, "ROOT", tmp), \
                 mock.patch.object(metrics, "_first_commit_days", lambda p: days):
                r = metrics.paper_to_pack_days("faraid")
            self.assertIsNone(r["days"], "مؤشّرٌ يُخمَّن أسوأُ من مؤشّرٍ غائب")
            self.assertIn("MC.7", r["why"])


if __name__ == "__main__":
    unittest.main()
