"""قطع الحزمة (M6.1): تُركَّب بترتيبها فتعطي الرسم نفسه، وبصماتها في البيان صحيحة."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from fiqhlab_factory.pack import build, dev_corpus


class PackChunksTest(unittest.TestCase):
    def test_chunks_reassemble_to_graph(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            manifest = build("dev", dev_corpus(), out, dev=True)
            graph = (out / "graph.jsonl").read_bytes()
            self.assertTrue(manifest["chunks"], "حزمة بلا قطع")
            joined = b"".join((out / c["path"]).read_bytes() for c in manifest["chunks"])
            self.assertEqual(graph, joined, "القطع لا تُركِّب الرسم نفسه")
            self.assertEqual(manifest["sha256"], hashlib.sha256(joined).hexdigest())
            for c in manifest["chunks"]:
                self.assertEqual(c["sha256"], hashlib.sha256((out / c["path"]).read_bytes()).hexdigest())

    def test_manifest_is_readable_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            build("dev", dev_corpus(), out, dev=True)
            m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
            self.assertIn("chunks", m)
            self.assertTrue(m["dev"])


if __name__ == "__main__":
    unittest.main()
