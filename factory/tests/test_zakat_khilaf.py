"""جسرُ أوجه الزكاة (D-226): يطابق مفاتيحَ المحرّك بالصفوف، ويمنع الربطَ الكاذب ومخالفةَ قيمة المحرّك."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory import faraid_khilaf as fk
from fiqhlab_factory import zakat_diff as zd
from fiqhlab_factory import zakat_khilaf as zk
from fiqhlab_factory.claims import Corpus
from fiqhlab_factory.pack import KHILAF_MAP, PACKS, ship_khilaf_map

AWJUH = '''
    val HULIY = Wajh("zakat.huliy", listOf("TAJIB", "LA_TAJIB"))
    val NISAB_NAQD = Wajh("zakat.nisab_naqd", listOf("DHAHAB", "FIDDA", "ANFA"))
'''
TABLE = '''
        Awjuh.HULIY.key to row("TAJIB", "LA_TAJIB", "LA_TAJIB", "LA_TAJIB"),
        Awjuh.NISAB_NAQD.key to row("ANFA", null, null, "ANFA"),
'''
VALUES, TAB = zk.engine(AWJUH, TABLE)
M1 = "masala:zakat.b229zakat.huli"


def corpus(trust="R2"):
    c = Corpus()
    for i, t, e in [
        (M1, "Masala", {"id": M1, "status": "active"}),
        ("masala:faraid.m1", "Masala", {"id": "masala:faraid.m1", "status": "active"}),
        (M1 + ".hanafi", "Qawl", {"id": M1 + ".hanafi", "masala_id": M1, "madhhab": "hanafi", "trust": trust}),
        (M1 + ".maliki", "Qawl", {"id": M1 + ".maliki", "masala_id": M1, "madhhab": "maliki", "trust": "R1"}),
        ("q:f.maliki", "Qawl", {"id": "q:f.maliki", "masala_id": "masala:faraid.m1", "madhhab": "maliki", "trust": "R2"}),
    ]:
        c.entities[i], c.types[i] = e, t
    return c


def link(value="TAJIB", q=M1 + ".hanafi", m=M1):
    return {"masala_id": m, "qawl_id": q, "value": value, "why": "«فيه الزكاة» ص230"}


def rows(huliy_links=None, cands=None, nisab_links=None, scope=zk.MADHAHIB):
    why = {m: "سبب" for m in scope}
    h_links = {"hanafi": [link()]} if huliy_links is None else huliy_links
    h = {"entity": fk.ENTITY, "code": "zakat.huliy", "kind": "khilaf", "madhahib": list(scope), "masail": [M1],
         "links": h_links, "unlinked": {m: w for m, w in why.items() if m not in h_links},
         "candidates": [{"madhhab": "maliki", "masala_id": M1, "qawl_id": M1 + ".maliki", "value": "LA_TAJIB",
                         "why": "نصّ"}] if cands is None else cands}
    n_links = nisab_links or {}
    n = {"entity": fk.ENTITY, "code": "zakat.nisab_naqd", "kind": "khilaf", "madhahib": list(zk.MADHAHIB),
         "masail": [], "links": n_links, "unlinked": {m: "سبب" for m in zk.MADHAHIB if m not in n_links}}
    return [h, n]


def check(rs, c=None):
    return zk.check(rs, c or corpus(), VALUES, TAB)


class EngineSourceTest(unittest.TestCase):
    def test_reads_keys_values_and_madhhab_table(self):
        self.assertEqual({"zakat.huliy": ("TAJIB", "LA_TAJIB"), "zakat.nisab_naqd": ("DHAHAB", "FIDDA", "ANFA")}, VALUES)
        self.assertEqual({"hanafi": "ANFA", "maliki": None, "shafii": None, "hanbali": "ANFA"}, TAB["zakat.nisab_naqd"])

    def test_real_engine_matches_the_second_implementation(self):
        values, table = zk.engine()
        self.assertEqual(21, len(values))
        self.assertEqual(zd.AWJUH, values)
        self.assertEqual({k: dict(zip(zk.MADHAHIB, v)) for k, v in zd.NISBA.items()}, table)

    def test_every_engine_key_has_exactly_one_row(self):
        rows_, errs = fk.load_map(zk.MAP)
        self.assertEqual([], errs)
        self.assertEqual(set(zk.engine()[0]), {r["code"] for r in rows_}, "وجهٌ في المحرّك بلا صفٍّ أو صفٌّ متقادم")
        self.assertEqual(len(rows_), len({r["code"] for r in rows_}))


class CheckTest(unittest.TestCase):
    def test_a_sound_bridge_counts_84_style_pairs(self):
        r = check(rows())
        self.assertEqual([], r["errors"])
        self.assertEqual((8, 1, 1), (r["stats"]["pairs"], r["stats"]["pairs_linked"], r["stats"]["candidates"]))
        self.assertEqual(2, r["stats"]["engine_null"])

    def test_link_below_r2_is_refused(self):
        self.assertTrue(any("دون R2" in e for e in check(rows(), corpus(trust="R1"))["errors"]))

    def test_value_must_equal_the_engine_value(self):
        errs = check(rows(huliy_links={"hanafi": [link(value="LA_TAJIB")]}))["errors"]
        self.assertTrue(any("والمحرّك يحسب TAJIB" in e for e in errs), errs)

    def test_value_must_be_present_and_known(self):
        lk = link()
        del lk["value"]
        self.assertTrue(any("بلا value" in e for e in check(rows(huliy_links={"hanafi": [lk]}))["errors"]))
        self.assertTrue(any("ليست من قيم الوجه" in e
                            for e in check(rows(huliy_links={"hanafi": [link(value="NAAM")]}))["errors"]))

    def test_candidates_are_held_to_the_same_value_rule(self):
        bad = [{"madhhab": "maliki", "masala_id": M1, "qawl_id": M1 + ".maliki", "value": "TAJIB", "why": "x"}]
        self.assertTrue(any("مرشّح" in e and "يحسب LA_TAJIB" in e for e in check(rows(cands=bad))["errors"]))

    def test_no_link_where_the_engine_has_no_value(self):
        c = corpus()
        c.entities[M1 + ".maliki"]["trust"] = "R2"
        errs = check(rows(nisab_links={"maliki": [link("ANFA", q=M1 + ".maliki")]}), c)["errors"]
        self.assertTrue(any("null" in e for e in errs), errs)

    def test_scope_is_the_four_madhahib_and_masail_are_zakat(self):
        self.assertTrue(any("المذاهبَ الأربعة" in e
                            for e in check(rows(scope=("hanafi", "maliki", "shafii")))["errors"]))
        bad = rows()
        bad[1]["masail"] = ["masala:faraid.m1"]
        self.assertTrue(any("ليست من الزكاة" in e for e in check(bad)["errors"]))

    def test_relink_promotes_a_candidate_with_its_value(self):
        c = corpus()
        c.entities[M1 + ".maliki"]["trust"] = "R2"
        new, promoted, _ = fk.relink(rows(), c)
        self.assertEqual([{"code": "zakat.huliy", "madhhab": "maliki", "qawl_id": M1 + ".maliki", "trust": "R2"}],
                         promoted)
        got = new[0]["links"]["maliki"][0]
        self.assertEqual("LA_TAJIB", got["value"])
        self.assertNotIn("maliki", new[0]["unlinked"])
        self.assertEqual([], check(new, c)["errors"])


class ShippedMapTest(unittest.TestCase):
    def test_ship_copies_the_map_and_returns_its_hash(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            (base / "claims" / "p").mkdir(parents=True)
            (base / "claims" / "p" / KHILAF_MAP).write_text('{"a": 1}\n', encoding="utf-8")
            out = base / "out"
            out.mkdir()
            sha = ship_khilaf_map("p", out, base / "claims")
            self.assertEqual(hashlib.sha256(b'{"a": 1}\n').hexdigest(), sha)
            self.assertEqual('{"a": 1}\n', (out / KHILAF_MAP).read_text(encoding="utf-8"))
            self.assertIsNone(ship_khilaf_map("ghayr", out, base / "claims"))
            self.assertFalse((out / KHILAF_MAP).exists(), "حزمةٌ بلا جسرٍ لا تحمل نسخةً قديمة")

    def test_the_zakat_pack_ships_the_current_map(self):
        # ⛔ تعديلُ الجسر لا يصل التطبيقَ إلا ببناء الحزمة: يسقط هذا حتى تُبنى
        shipped = (PACKS / "zakat" / KHILAF_MAP).read_text(encoding="utf-8")
        self.assertEqual(zk.MAP.read_text(encoding="utf-8"), shipped,
                         "packs/zakat/khilaf_map.jsonl قديم — python -m fiqhlab_factory.pack zakat")
        manifest = json.loads((PACKS / "zakat" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(hashlib.sha256(shipped.encode("utf-8")).hexdigest(), manifest["khilaf_map"])

    def test_real_map_is_sound_against_the_built_pack(self):
        from fiqhlab_factory.pack import pack_corpus
        self.assertEqual([], zk.guard(pack_corpus("zakat")))


if __name__ == "__main__":
    unittest.main()
