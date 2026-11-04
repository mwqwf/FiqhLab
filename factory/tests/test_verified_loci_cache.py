"""مخبأ مواضع الثقة: تحميل واحد لكل مصدر في الاستدعاء، بلا تجاوز للتحقق أو بقاء بين الاستدعاءات."""
import json
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import call, patch

from fiqhlab_factory import trust
from fiqhlab_factory.claims import Corpus


QUOTE = "ويسجد للسهو قبل السلام"
SEGMENT = {"path": ["كتاب الصلاة", "باب السهو"], "vol": 1, "page": 10,
           "origin": "author", "text": "وَيَسْجُدُ لِلسَّهْوِ قَبْلَ السَّلَامِ فِي النَّقْصِ"}


def locus(lid, source_id="src:a", **changes):
    return {"id": lid, "source_id": source_id, "path": ["كتاب الصلاة"], "vol": 1,
            "page": 10, "excerpt": QUOTE, "excerpt_hash": trust.excerpt_hash(QUOTE), **changes}


def corpus(*loci):
    return Corpus(entities={loc["id"]: loc for loc in loci}, types={loc["id"]: "Locus" for loc in loci})


class VerifiedLociCacheTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Path(self.tmp.name)

    def write(self, source="a", segments=None, store=None):
        path = (store or self.store) / f"{source}.jsonl"
        path.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n"
                                for s in ([SEGMENT] if segments is None else segments)), encoding="utf-8")
        return path

    def test_loads_each_source_once_even_when_interleaved(self):
        self.write("a")
        self.write("b")
        c = corpus(locus("loc:1"), locus("loc:2", "src:b"),
                   locus("loc:3"), locus("loc:4", "src:b"))
        before = deepcopy(c.entities)
        with patch.object(trust, "load_store", wraps=trust.load_store) as load, \
                patch.object(trust, "verify_locus", wraps=trust.verify_locus) as verify:
            self.assertEqual({loc["id"]: None for loc in c.of("Locus")}, trust.verified_loci(c, self.store))
        self.assertEqual([call("src:a", self.store), call("src:b", self.store)], load.call_args_list)
        self.assertEqual(4, verify.call_count)
        self.assertEqual(before, c.entities)

    def test_caches_empty_and_missing_sources_without_accepting_them(self):
        self.write("empty", [])
        c = corpus(locus("loc:1", "src:missing"), locus("loc:2", "src:empty"),
                   locus("loc:3", "src:missing"), locus("loc:4", "src:empty"))
        with patch.object(trust, "load_store", wraps=trust.load_store) as load:
            result = trust.verified_loci(c, self.store)
        self.assertEqual([call("src:missing", self.store), call("src:empty", self.store)], load.call_args_list)
        self.assertEqual({loc["id"]: "لا مقطع في المخزن بهذا الموضع" for loc in c.of("Locus")}, result)

    def test_preserves_all_verification_rejections_for_shared_source(self):
        segments = [SEGMENT,
                    {**SEGMENT, "page": 11, "origin": "modern_addition"},
                    {**SEGMENT, "page": 12, "origin": "other_work"}]
        self.write(segments=segments)
        cases = [locus("loc:valid"), locus("loc:hash", excerpt_hash="sha256:" + "0" * 64),
                 locus("loc:short", excerpt="السلام", excerpt_hash=trust.excerpt_hash("السلام")),
                 locus("loc:path", path=[]), locus("loc:page", page=None),
                 locus("loc:wrong_page", page=20), locus("loc:wrong_vol", vol=2),
                 locus("loc:wrong_path", path=["كتاب الزكاة"]),
                 locus("loc:invented", excerpt="ويسجد للسهو بعد السلام",
                       excerpt_hash=trust.excerpt_hash("ويسجد للسهو بعد السلام")),
                 locus("loc:modern", page=11), locus("loc:other_work", page=12)]
        expected = {loc["id"]: trust.verify_locus(loc, segments) for loc in cases}
        self.assertIsNone(expected["loc:valid"])
        self.assertTrue(all(why is not None for lid, why in expected.items() if lid != "loc:valid"))
        with patch.object(trust, "load_store", wraps=trust.load_store) as load:
            self.assertEqual(expected, trust.verified_loci(corpus(*cases), self.store))
        self.assertEqual(1, load.call_count)

    def test_reloads_changed_source_on_next_invocation(self):
        path = self.write()
        c = corpus(locus("loc:1"), locus("loc:2"))
        with patch.object(trust, "load_store", wraps=trust.load_store) as load:
            self.assertEqual({"loc:1": None, "loc:2": None}, trust.verified_loci(c, self.store))
            self.write(segments=[{**SEGMENT, "origin": "modern_addition"}])
            result = trust.verified_loci(c, self.store)
        self.assertEqual(2, load.call_count)
        self.assertTrue(all("إضافة حديثة" in why for why in result.values()))
        self.assertIn("modern_addition", path.read_text(encoding="utf-8"))

    def test_missing_source_is_loaded_after_it_appears(self):
        c = corpus(locus("loc:1"), locus("loc:2"))
        self.assertTrue(all(trust.verified_loci(c, self.store).values()))
        self.write()
        self.assertEqual({"loc:1": None, "loc:2": None}, trust.verified_loci(c, self.store))

    def test_same_source_id_in_another_store_is_not_reused(self):
        self.write()
        other = self.store / "other"
        other.mkdir()
        self.write(segments=[{**SEGMENT, "origin": "other_work"}], store=other)
        c = corpus(locus("loc:1"))
        self.assertEqual({"loc:1": None}, trust.verified_loci(c, self.store))
        self.assertIn("other_work", trust.verified_loci(c, other)["loc:1"])

    def test_empty_corpus_never_loads_store(self):
        with patch.object(trust, "load_store") as load:
            self.assertEqual({}, trust.verified_loci(Corpus(), self.store))
        load.assert_not_called()

    def test_invalid_json_is_not_silently_accepted_or_remembered(self):
        path = self.store / "a.jsonl"
        path.write_text("{invalid\n", encoding="utf-8")
        c = corpus(locus("loc:1"), locus("loc:2"))
        with self.assertRaises(json.JSONDecodeError):
            trust.verified_loci(c, self.store)
        self.write()
        self.assertEqual({"loc:1": None, "loc:2": None}, trust.verified_loci(c, self.store))

    def test_loader_error_propagates_and_failed_request_keeps_no_cache(self):
        self.write("a")
        self.write("b")
        c = corpus(locus("loc:1"), locus("loc:2", "src:b"))
        original = trust.load_store
        def fail_b(source_id, store):
            if source_id == "src:b":
                raise PermissionError("رفض قراءة المصدر")
            return original(source_id, store)
        with patch.object(trust, "load_store", side_effect=fail_b):
            with self.assertRaisesRegex(PermissionError, "رفض قراءة المصدر"):
                trust.verified_loci(c, self.store)
        self.write("a", [{**SEGMENT, "origin": "modern_addition"}])
        with patch.object(trust, "load_store", wraps=trust.load_store) as load:
            result = trust.verified_loci(c, self.store)
        self.assertEqual([call("src:a", self.store), call("src:b", self.store)], load.call_args_list)
        self.assertIn("إضافة حديثة", result["loc:1"])
        self.assertIsNone(result["loc:2"])

    def test_malformed_locus_and_segment_still_raise(self):
        self.write()
        for field in ("source_id", "excerpt", "excerpt_hash"):
            loc = locus("loc:1")
            del loc[field]
            with self.subTest(field=field), self.assertRaises(KeyError):
                trust.verified_loci(corpus(loc), self.store)
        self.write(segments=[{"text": QUOTE}])
        with self.assertRaises(KeyError):
            trust.verified_loci(corpus(locus("loc:1")), self.store)

    def test_verifier_error_propagates_after_cache_hit(self):
        self.write()
        c = corpus(locus("loc:1"), locus("loc:2"))
        error = ValueError("فشل التحقق")
        with patch.object(trust, "verify_locus", side_effect=[None, error]), \
                patch.object(trust, "load_store", wraps=trust.load_store) as load:
            with self.assertRaisesRegex(ValueError, "فشل التحقق"):
                trust.verified_loci(c, self.store)
        self.assertEqual(1, load.call_count)


if __name__ == "__main__":
    unittest.main()
