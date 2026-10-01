"""المسألةُ التي أُسقط منها قولٌ لم يُصَغ (`unformulated:`)، وحارسُ انحراف الشروح المشحونة (INV-12).

(‏`recast drop` يُسقط قولاً ناقصَ الصياغة ويَسِم مسألتَه؛ فإن بقي فيها حكمٌ واحد والنصُّ يحكي خلافاً
كانت الواجهةُ تقول «الأقوال المدخلة كلها: …» فتوهم الاتفاق. والشرحُ كُتب على أنّ الأقوال تامّة.)
"""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from fiqhlab_factory.claims import Corpus
from fiqhlab_factory.explain import (LEVEL_OF, drift_guard, drop_unverified_explanations, eligible,
                                     is_unformulated, unformulated_guard)
from fiqhlab_factory import pack
from fiqhlab_factory.pack import build, dev_corpus, drop_refuted, pack_corpus

TAG = "unformulated:qawl:faraid.b1.x.other"


def corpus(rows: list[dict]) -> Corpus:
    c = Corpus()
    for r in rows:
        c.entities[r["id"]] = r
        c.types[r["id"]] = r["entity"]
    return c


M = {"entity": "Masala", "id": "masala:faraid.b1.x"}
Q = {"entity": "Qawl", "id": "qawl:faraid.b1.x.hanbali", "masala_id": M["id"], "trust": "R2"}


class TagTest(unittest.TestCase):
    def test_tag_is_read_by_prefix(self):
        self.assertTrue(is_unformulated(dict(M, tags=["merged_into:masala:y", TAG])))
        self.assertFalse(is_unformulated(M))
        self.assertFalse(is_unformulated(dict(M, tags=["merged_into:masala:y"])))

    def test_tagged_masala_is_not_eligible_for_explanation(self):
        self.assertIn(M["id"], eligible(corpus([M, Q])))
        self.assertEqual({}, eligible(corpus([dict(M, tags=[TAG]), Q])))

    def test_tagged_masala_with_explanation_blocks_shipping(self):
        for f in ("explain_simple_key", "explain_expert_key"):
            errs = unformulated_guard(corpus([dict(M, tags=[TAG], **{f: "text:x"})]))
            self.assertEqual(1, len(errs), errs)
            self.assertIn(f, errs[0])
        self.assertEqual([], unformulated_guard(corpus([dict(M, tags=[TAG])])))
        self.assertEqual([], unformulated_guard(corpus([dict(M, explain_simple_key="text:x")])))


class ManifestTest(unittest.TestCase):
    def test_tag_ships_as_is_and_is_counted(self):
        c = dev_corpus()
        k = next(k for k, t in c.types.items() if t == "Masala")
        c.entities[k] = dict(c.entities[k], tags=[TAG])
        with tempfile.TemporaryDirectory() as d:
            m = build("dev", c, Path(d), dev=True)
            rows = [json.loads(ln) for ln in (Path(d) / "graph.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(1, m["unformulated"])
        shipped = next(r for r in rows if r.get("id") == k)
        self.assertEqual([TAG], shipped["tags"])

    def test_untagged_pack_counts_zero(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(0, build("dev", dev_corpus(), Path(d), dev=True)["unformulated"])


class DriftGuardTest(unittest.TestCase):
    """الحارسُ على المدوّنة الحقيقية كما يراها `pack.build` قبل الشحن، وطفراتٌ تثبت أنه يمسك الانحراف."""

    @classmethod
    def setUpClass(cls):
        c = pack_corpus("faraid")
        drop_refuted(c)
        drop_unverified_explanations(c)
        cls.base = c

    def fresh(self) -> Corpus:
        c = Corpus()
        c.entities, c.types = copy.deepcopy(self.base.entities), dict(self.base.types)
        return c

    def explained(self, c: Corpus) -> str:
        return sorted(t["owner_ref"] for t in c.of("Text") if t["kind"] in LEVEL_OF)[0]

    def test_real_corpus_has_no_drift(self):
        self.assertTrue([t for t in self.base.of("Text") if t["kind"] in LEVEL_OF], "لا شروح في المدوّنة")
        self.assertEqual([], drift_guard(self.base))

    def test_flipped_hukm_is_caught(self):
        """طفرة: قلبُ حكمِ قولٍ في مسألةٍ مشروحة ⇐ الشرحُ المربوط يخالفه."""
        c = self.fresh()
        m = self.explained(c)
        caught = False
        for q in [q for q in c.of("Qawl") if q["masala_id"] == m]:
            for new in ("HARAM", "WAJIB", "JAIZ", "SAHIH", "BATIL"):
                if new == q["ruling"]["hukm"]:
                    continue
                old = q["ruling"]["hukm"]
                q["ruling"]["hukm"] = new
                errs = drift_guard(c)
                q["ruling"]["hukm"] = old
                if errs:
                    caught = True
                    self.assertTrue(all("انحرف" in e for e in errs), errs)
                    break
            if caught:
                break
        self.assertTrue(caught, f"قلبُ الحكم في {m} لم يُمسك")

    def test_retired_claim_is_caught(self):
        """طفرة: سحبُ دعوى يحيل إليها الشرح ⇐ معرّفٌ ليس من دعاوى المسألة النشطة."""
        c = self.fresh()
        t = next(t for t in sorted(c.of("Text"), key=lambda t: t["id"]) if t["kind"] in LEVEL_OF)
        cid = t["sentence_claims"][0][0]
        c.entities[cid]["status"] = "retired"
        errs = drift_guard(c)
        self.assertTrue(any(t["id"] in e and "(أ)" in e for e in errs), errs)

    def test_dropped_qawl_is_caught(self):
        """طفرة: خروجُ قولٍ تحيل الشروحُ إلى دعواه (كما يفعل `recast drop`) ⇐ يُمسك."""
        c = self.fresh()
        t = next(t for t in sorted(c.of("Text"), key=lambda t: t["id"]) if t["kind"] in LEVEL_OF)
        cid = t["sentence_claims"][0][0]
        q = next(q for q in c.of("Qawl") if cid in q.get("claims", []))
        del c.entities[q["id"]], c.types[q["id"]]
        self.assertTrue(drift_guard(c))


class WiringTest(unittest.TestCase):
    """الحارسان موصولان ببناء الحزمة غير dev (وحزمةُ dev لا تمرّ بهما)."""

    def test_guards_block_non_dev_build(self):
        for name in ("drift_guard", "unformulated_guard"):
            with mock.patch.object(pack, name, lambda c, n=name: [f"طفرة-{n}"]), \
                    tempfile.TemporaryDirectory() as d:
                with self.assertRaises(ValueError) as e:
                    build("faraid", pack_corpus("faraid"), Path(d), dev=False)
                self.assertIn(f"طفرة-{name}", str(e.exception))


if __name__ == "__main__":
    unittest.main()
