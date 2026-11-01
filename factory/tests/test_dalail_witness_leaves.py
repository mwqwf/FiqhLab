"""D-274: عيّنةُ شاهد ترقيم ج1 من «تبيين الحقائق» بالصورة — تُجلب مع `fetch-leaves zakat --held` وحدها."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import audit_visual as av, dalail_store as ds


class WitnessLeavesTest(unittest.TestCase):
    def test_leaves_for_pack_only(self):
        with tempfile.TemporaryDirectory() as t:
            reg = Path(t) / "r.json"
            reg.write_text(json.dumps({"books": [{"key": "k", "pack": "zakat", "witness": {
                "archive": "thkd1", "dir": "j1", "pages": [252, 262], "leaf_offsets": [2, 4]}}]}), encoding="utf-8")
            got = ds.witness_leaves("zakat", base=Path(t), registry=reg)
            self.assertEqual([254, 255, 256, 264, 265, 266], [x["leaf"] for x in got])
            self.assertEqual({"thkd1"}, {x["archive"] for x in got})
            self.assertEqual(Path(t) / "j1" / "255.jpg", got[1]["path"])
            self.assertEqual([], ds.witness_leaves("salah", base=Path(t), registry=reg))

    def test_on_disk_registry_is_tabyin_j1_sample(self):
        got = ds.witness_leaves("zakat", base=Path("/x"))
        self.assertEqual(21, len(got))
        self.assertEqual({"thkd1"}, {x["archive"] for x in got})
        self.assertTrue(all(x["path"].parent == Path("/x/tabyin-al-haqaiq-j1") for x in got))
        for p in ("salah", "sawm", "hajj"):
            self.assertEqual([], ds.witness_leaves(p))
        # D-288: ورقةُ التبيين ج6 ص182 وجارتاها في `thkd6`، للجلب وحده
        got6 = ds.witness_leaves("faraid", base=Path("/x"))
        self.assertEqual([182, 183, 184], [x["leaf"] for x in got6])
        self.assertEqual({"tabeen_al7qaeq/thkd6.pdf"}, {x["archive"] for x in got6})
        self.assertTrue(all(x["path"].parent == Path("/x/tabyin-al-haqaiq") for x in got6))

    def test_gap_disclosed(self):
        self.assertEqual("", ds.numbering_gap(ds.entry("tabyin-zakat")))   # ج1 قيس بصوره (D-274)
        self.assertEqual("", ds.numbering_gap({"vol": 1, "numbering": {"vol": 1}}))

    def test_fetch_leaves_held_adds_witness(self):
        seen = {}

        def fake(pack, workers, timeout, deadline, need=None):
            seen["need"] = need
        with mock.patch.object(av, "leaves_needed", return_value=[]), \
                mock.patch.object(av, "held_pool", return_value=[]), \
                mock.patch.object(av, "fetch_leaves", side_effect=fake):
            av.main(["fetch-leaves", "zakat", "--held"])
        self.assertEqual(21, len(seen["need"]))


if __name__ == "__main__":
    unittest.main()
