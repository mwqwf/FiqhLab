"""D-293: ‏`fetch-leaves --leaves al-kharshi:224,225` — أوراقٌ بعينها لا تراها الدعاوى الحيّةُ ولا المحجوبة. بلا شبكة."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory import audit_visual as av

ROOT = Path(__file__).resolve().parents[2]


class NamedLeavesTest(unittest.TestCase):
    def test_kharshi_slug_maps_to_its_archive_and_folder(self):
        got = av.named_leaves("al-kharshi:224,225", base=Path("/x"))
        self.assertEqual([224, 225], [x["leaf"] for x in got])
        self.assertEqual({"khrchi-00/khrchi-8.pdf"}, {x["archive"] for x in got})
        self.assertEqual([Path("/x/al-kharshi/224.jpg"), Path("/x/al-kharshi/225.jpg")], [x["path"] for x in got])

    def test_source_id_range_groups_and_witness_dir(self):
        got = av.named_leaves("src:al-kharshi:224-226;al-kharshi:225  tabyin-al-haqaiq-j1:30", base=Path("/x"))
        self.assertEqual([224, 225, 226, 30], [x["leaf"] for x in got], "المكرّرُ يُجلب مرّةً")
        self.assertEqual("thkd1", got[-1]["archive"])
        self.assertEqual(Path("/x/tabyin-al-haqaiq-j1/30.jpg"), got[-1]["path"])

    def test_bad_specs_refuse_before_any_fetch(self):
        for spec in ("al-kharshi", "no-such-book:1", "al-kharshi:22a", "al-kharshi:5-"):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                av.named_leaves(spec)

    def test_fetch_only_the_missing_named_leaves_offline(self):
        with tempfile.TemporaryDirectory() as t:
            need = av.named_leaves("al-kharshi:224,225", base=Path(t))
            need[0]["path"].parent.mkdir(parents=True)
            need[0]["path"].write_bytes(b"old")
            calls = []

            def fetch(a, lf):
                calls.append((a, lf))
                return b"\xff\xd8jpg"
            with mock.patch.object(av, "shrink", side_effect=lambda d: d):
                st = av.fetch_leaves("", need=need, fetch=fetch, deadline=0)
            self.assertEqual([("khrchi-00/khrchi-8.pdf", 225)], calls)
            self.assertEqual({"needed": 2, "had": 1, "fetched": 1, "failed": 0, "late": 0},
                             {k: st[k] for k in ("needed", "had", "fetched", "failed", "late")})
            self.assertEqual(b"\xff\xd8jpg", need[1]["path"].read_bytes())

    def test_cli_without_pack_fetches_named_only(self):
        seen = {}
        with mock.patch.object(av, "fetch_leaves", side_effect=lambda *a, **k: seen.update(k)), \
                mock.patch.object(av, "leaves_needed", side_effect=AssertionError("لا دعاوى بلا حزمة")):
            self.assertEqual(0, av.main(["fetch-leaves", "--leaves", "al-kharshi:224,225", "--deadline", "300"]))
        self.assertEqual([224, 225], [x["leaf"] for x in seen["need"]])
        self.assertEqual(2, av.main(["fetch-leaves", "--leaves", "nowhere:1"]))

    def test_cli_with_pack_adds_named_to_the_held_set(self):
        seen = {}
        with mock.patch.object(av, "fetch_leaves", side_effect=lambda *a, **k: seen.update(k)), \
                mock.patch.object(av, "leaves_needed", return_value=[]), \
                mock.patch.object(av, "held_pool", return_value=[]), \
                mock.patch("fiqhlab_factory.dalail_store.witness_leaves", return_value=[]):
            av.main(["fetch-leaves", "faraid", "--held", "--leaves", "al-kharshi:224"])
        self.assertEqual([224], [x["leaf"] for x in seen["need"]])

    def test_workflow_passes_the_optional_input_through_env(self):
        wf = (ROOT / ".github/workflows/fetch-leaves.yml").read_text(encoding="utf-8")
        self.assertIn("      leaves:\n", wf)
        self.assertIn("if: inputs.leaves != ''", wf)
        self.assertIn("LEAVES: ${{ inputs.leaves }}", wf, "المُدخلُ يمرّ بالبيئة لا بالحقن في السطر")
        self.assertIn('fetch-leaves --leaves "$LEAVES"', wf)


if __name__ == "__main__":
    unittest.main()
