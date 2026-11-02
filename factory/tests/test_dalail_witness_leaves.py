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
        # D-295: وجنايات التبيين ج6 ص102 (102–104) ووصايا الخرشي ج8 ص171 (169–171 في khrchi-8، أوراقُ الفرائض نفسها)؛
        #   والشرح الكبير ج6 بلا شاهد (طبعةُ المنار ج6 لا مسحَ لها في السجلّ)
        # D-297: ووصايا الإنصاف ج7 ص193–194 = الورقتان 220–221 في ملفّ ج7–8 (الورقةُ = الصفحة + 27)
        # D-298: ووصايا الكشّاف ج10 ص214 = الورقة 213 في keame10 (الورقةُ = الصفحة − 1)
        # D-308: وفرائضُ الكشّاف ج10 ص330 = الورقة 329 في keame10 نفسه (لتأكيد ترقيم ص329–331 بالصورة)
        # D-302: وعيّناتُ مجلّدات الشاهد بلا وسيط (ج3 وج5 من التبيين وج4 من الخرشي) في مجلّداتها؛ تُفحص في test_dalail_volume_d302
        new = {"tabyin-al-haqaiq-j3", "tabyin-al-haqaiq-j5", "al-kharshi-j4"}
        self.assertEqual(new, {x["path"].parent.name for x in got6 if x["path"].parent.name in new})
        got6 = [x for x in got6 if x["path"].parent.name not in new]
        self.assertEqual([182, 183, 184, 102, 103, 104, 169, 170, 171, 220, 221, 213, 329], [x["leaf"] for x in got6])
        ks = [x for x in got6 if x["archive"] == "keame/keame10.pdf"]
        self.assertEqual([(213, Path("/x/kashshaf-al-qina")), (329, Path("/x/kashshaf-al-qina"))], [(x["leaf"], x["path"].parent) for x in ks])
        got6 = [x for x in got6 if x["archive"] != "keame/keame10.pdf"]
        ins = [x for x in got6 if x["leaf"] in (220, 221)]
        self.assertTrue(all(x["path"].parent == Path("/x/al-insaf") for x in ins))
        got6 = [x for x in got6 if x["leaf"] not in (220, 221)]
        tab = [x for x in got6 if x["leaf"] not in (169, 170, 171)]
        self.assertEqual({"tabeen_al7qaeq/thkd6.pdf"}, {x["archive"] for x in tab})
        self.assertTrue(all(x["path"].parent == Path("/x/tabyin-al-haqaiq") for x in tab))
        kh = [x for x in got6 if x["leaf"] in (169, 170, 171)]
        self.assertEqual({"khrchi-00/khrchi-8.pdf"}, {x["archive"] for x in kh})
        self.assertTrue(all(x["path"].parent == Path("/x/al-kharshi") for x in kh))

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
