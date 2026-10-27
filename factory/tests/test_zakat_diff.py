"""MZ: التنفيذ الثاني المستقلّ لحاسبة الزكاة (`zakat_diff`) وأداة المقارنة التفاضليّة.

التنفيذُ الثاني يُختبر هنا بنفسه — بالمجموعة الذهبيّة وبحالاتٍ من الجداول — والمقارنةُ بمحرّك Kotlin تجري
في `scripts/check.sh` بعد اختبارات JVM (`zakat_diff compare`).
"""
import copy
import json
import re
import unittest
from fractions import Fraction as F
from pathlib import Path

from fiqhlab_factory import zakat_diff as zd

KOTLIN_SRC = zd.ROOT / "plugins/zakat/src/main/kotlin/app/fiqhlab/packs/zakat"


def k_of(out, key):
    return {n: F(q) for alt in out[key]["k"][:1] for n, q in alt}


class GoldenTest(unittest.TestCase):
    def test_golden_set(self):
        self.assertEqual([], zd.golden_failures())
        n = sum(1 for line in zd.GOLDEN.read_text(encoding="utf-8").splitlines() if line.strip())
        self.assertGreaterEqual(n, 100)


class TablesTest(unittest.TestCase):
    def ibil(self, n, way=None):
        out, _ = zd.solve({"ibil": [n, True]}, None, {"zakat.ibil_fawq_120": way} if way else {}, True)
        return out["IBIL"]

    def test_ibil_table_every_count(self):
        want = {5: "SHAT", 25: "BINT_MAKHAD", 36: "BINT_LABUN", 46: "HIQQA", 61: "JADHAA", 76: "BINT_LABUN", 91: "HIQQA"}
        for n in range(5, 121):
            r = self.ibil(n)
            self.assertEqual("WAJIB", r["h"], n)
            self.assertEqual([], r["a"], n)                 # ما دون العشرين ومئة لا وجهَ فيه
        for n, naw in want.items():
            self.assertIn(naw, k_of({"IBIL": self.ibil(n)}, "IBIL"))
        self.assertEqual("DUNA_NISAB", self.ibil(4)["h"])

    def test_ibil_above_120(self):
        self.assertEqual("KHILAF_MAWQUF", self.ibil(121)["h"])
        self.assertEqual({"BINT_LABUN": 3}, k_of({"IBIL": self.ibil(121, "ARBAIN_KHAMSIN")}, "IBIL"))
        self.assertEqual(2, len(self.ibil(200, "ARBAIN_KHAMSIN")["k"]))
        self.assertEqual({"HIQQA": 3, "BINT_LABUN": 1}, k_of({"IBIL": self.ibil(186, "ISTINAF")}, "IBIL"))
        self.assertEqual({"HIQQA": 2, "SHAT": 4}, k_of({"IBIL": self.ibil(144, "ISTINAF")}, "IBIL"))
        self.assertEqual({"HIQQA": 2}, k_of({"IBIL": self.ibil(129, "ARBAIN_KHAMSIN_MIN_130")}, "IBIL"))

    def test_baqar_and_ghanam(self):
        out, _ = zd.solve({"baqar": [120, True], "ghanam": [301, True]}, None, {"zakat.ghanam_301": "ARBAA_BI_301"}, True)
        self.assertEqual(2, len(out["BAQAR"]["k"]))
        self.assertEqual({"SHAT": 4}, k_of(out, "GHANAM"))

    def test_naqd_damm_and_total(self):
        p = {"dhahab": [["50", 24]], "fidda": [["300", 1000]], "asar": {"dhahab": "100", "fidda": "2"}}
        out, total = zd.solve(p, None, {"zakat.damm_dhahab_fidda": "DAMM_BIL_AJZA", "zakat.waqas_naqd": "HISAB"}, True)
        self.assertEqual("140", total)
        out, total = zd.solve(p, "SHAFII", {}, True)              # الشافعيّة في الجدول غير المربوط: لا ضمّ
        self.assertEqual(("DUNA_NISAB", "DUNA_NISAB"), (out["DHAHAB"]["h"], out["FIDDA"]["h"]))
        out, total = zd.solve(p, "SHAFII", {}, False)             # وبلا إذن: غيرُ مربوط
        self.assertEqual("GHAYR_MARBUT", out["DHAHAB"]["h"])
        self.assertIsNone(total)


class AwjuhTest(unittest.TestCase):
    def test_tables_consistent(self):
        self.assertEqual(set(zd.AWJUH), set(zd.NISBA))
        for k, row in zd.NISBA.items():
            self.assertEqual(4, len(row))
            for v in row:
                self.assertTrue(v is None or v in zd.AWJUH[k], (k, v))
        self.assertFalse(zd.BOUND)

    def test_same_tables_as_kotlin_source(self):
        """النسختان من الأوجه ونسبها متطابقتان حرفاً (والمقارنةُ تكشف ما يُستعمل منها، وهذا يكشف الباقي)."""
        awjuh = (KOTLIN_SRC / "Awjuh.kt").read_text(encoding="utf-8")
        consts = {}
        for name, key, vals in re.findall(r'val (\w+) = Wajh\("([^"]+)", listOf\(([^)]*)\)\)', awjuh):
            consts[name] = key
            self.assertEqual(tuple(re.findall(r'"([A-Z0-9_]+)"', vals)), zd.AWJUH[key], key)
        self.assertEqual(set(consts.values()), set(zd.AWJUH))
        table = (KOTLIN_SRC / "MadhahibGhayrMarbuta.kt").read_text(encoding="utf-8")
        rows = re.findall(r'Awjuh\.(\w+)\.key to row\(([^)]*)\)', table)
        self.assertEqual(len(zd.NISBA), len(rows))
        for name, args in rows:
            got = tuple(None if a.strip() == "null" else a.strip().strip('"') for a in args.split(","))
            self.assertEqual(zd.NISBA[consts[name]], got, name)

    def test_unknown_value_rejected(self):
        with self.assertRaises(ValueError):
            zd.solve({"naqd": "1"}, None, {"zakat.huliy": "NAAM"}, True)


class IndependenceTest(unittest.TestCase):
    def test_no_engine_or_faraid_import(self):
        src = (zd.ROOT / "factory/fiqhlab_factory/zakat_diff.py").read_text(encoding="utf-8")
        imports = [l for l in src.splitlines() if l.startswith(("import ", "from "))]
        for l in imports:
            self.assertNotIn("faraid", l)
            self.assertNotIn("fiqhlab_factory", l)
            self.assertNotIn("plugins", l)


class GeneratorTest(unittest.TestCase):
    def test_reproducible_and_committed(self):
        self.assertEqual(zd.dump_problems(zd.generate()), zd.PROBLEMS.read_text(encoding="utf-8"))

    def test_rng_deterministic(self):
        a, b = zd.Rng(7), zd.Rng(7)
        self.assertEqual([a.next() for _ in range(5)], [b.next() for _ in range(5)])


class CompareTest(unittest.TestCase):
    """المقارِنُ يرى الفرق: صفٌّ مطابقٌ لا فرقَ فيه، وصفٌّ عُبث بكسرٍ واحدٍ فيه يُكشف."""

    def test_detects_tampering(self):
        p = json.loads(zd.PROBLEMS.read_text(encoding="utf-8").splitlines()[0])
        p = dict(p, ibil=[200, True], naqd="12000.5", asar={"dhahab": "100"})
        out, total = zd.solve(p, "SHAFII", {}, True)
        row = {"r": copy.deepcopy(out), "t": total}
        self.assertEqual([], zd.diff_one(p, "SHAFII*", row))
        row["r"]["IBIL"]["k"][0][0][1] = "6"
        self.assertTrue(zd.diff_one(p, "SHAFII*", row))
        row = {"r": copy.deepcopy(out), "t": "1"}
        self.assertTrue(zd.diff_one(p, "SHAFII*", row))

    def test_run_compare_flags_missing_rows(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            empty = Path(d) / "k.jsonl"
            empty.write_text("", encoding="utf-8")
            stats, _, unknown = zd.run_compare(empty, Path(d) / "r.md")
            self.assertEqual(0, stats["compared"])
            self.assertGreater(len(unknown), 30000)


if __name__ == "__main__":
    unittest.main()
