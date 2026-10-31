"""⛔ كلُّ بابٍ في الحزم المشحونة له مسائل فيها — فلا تعرض شاشةُ المرجع بطاقةَ «لا مسائل».

رسمُ كلِّ حزمةٍ يحمل الأبوابَ كلَّها (الفرائض والحجّ والصلاة والصيام والزكاة)، والتطبيقُ يدمج الحزمَ المشحونة
رسماً واحداً (D-177). فلمّا حمّل اختبارُ لقطات المتجر حزمةَ الفرائض وحدها ظهرت الأبوابُ الأخرى «لا مسائل»
(الإيداع 8cc9e71). وهذا الحارسُ يعمل بلا Gradle: يقرأ `packs/` كما يضمّها `app/build.gradle.kts` أصولاً،
ويطبّق قاعدةَ `Packs.shipped` (لا `dev` ولا `_preview`)، ثم يتحقّق أنّ كلَّ بابٍ مسمّى فيها له مسألةٌ واحدةٌ على الأقلّ.
وحارسُ JVM المقابل: `StoreShotsTest.everyBookOnTheReferenceShotHasMasail`.
"""
import json
import unittest
from collections import Counter

from fiqhlab_factory.claims import ROOT

PACKS = ROOT / "packs"
TEST = ROOT / "app/src/test/kotlin/app/fiqhlab/StoreShotsTest.kt"


def _shipped() -> list[str]:
    return sorted(p.name for p in PACKS.iterdir()
                  if (p / "manifest.json").is_file() and p.name != "dev" and not p.name.endswith("_preview"))


def _rows(pack: str):
    with open(PACKS / pack / "graph.jsonl", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


class ShippedBabsTest(unittest.TestCase):
    def test_every_bab_has_masail(self):
        ids = _shipped()
        self.assertTrue(ids, "لا حزمةَ مشحونة في packs/")
        babs: set[str] = set()
        masail: Counter = Counter()
        for pack in ids:
            for r in _rows(pack):
                if r.get("entity") == "Bab":
                    babs.add(r["id"])
                elif r.get("entity") == "Masala":
                    masail[r.get("bab_id")] += 1
        empty = sorted(b for b in babs if masail[b] == 0)
        self.assertEqual(empty, [], f"أبوابٌ بلا مسائل في الحزم المشحونة {ids} تظهر «لا مسائل» في المرجع")

    def test_store_shots_load_every_shipped_pack(self):
        """لقطاتُ المتجر تحمّل الحزمَ بقاعدة الإصدار، لا حزمةً مسمّاةً بعينها."""
        src = TEST.read_text(encoding="utf-8")
        self.assertIn("Packs.shipped(", src)
        self.assertIn("PackLoader.loadAll(", src)
        self.assertNotIn('assets.open("faraid/', src)


if __name__ == "__main__":
    unittest.main()
