"""حارسُ النشر (D-046): عنوانُ التطبيق واسمُ الأصل في الناشر **اصطلاحٌ واحد**.

انفصالُهما لا يُكتشف إلا على جهاز مستخدمٍ حقيقيّ: الزرُّ يعمل، والطلبُ يرجع 404،
فيُقال «لا جديد» وهو كذب. فيُربطان هنا بنصّهما.
"""
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UPDATER = ROOT / "app/src/main/kotlin/app/fiqhlab/Updater.kt"
PUBLISH = ROOT / "scripts/publish_pack.sh"


def _pack(dir: Path, dev: bool) -> Path:
    (dir / "chunks").mkdir(parents=True)
    (dir / "chunks" / "g.000").write_text("{}\n", encoding="utf-8")
    man = {"id": "faraid", "version": 3, "engine_min": 1, "sha256": "x",
           "chunks": [{"path": "chunks/g.000", "sha256": "y"}]}
    if dev:
        man["dev"] = True
    (dir / "manifest.json").write_text(json.dumps(man, ensure_ascii=False), encoding="utf-8")
    return dir


def _run(dir: Path):
    return subprocess.run(["bash", str(PUBLISH), str(dir), "--dry-run"],
                          capture_output=True, text=True, encoding="utf-8")


class PackPublishTest(unittest.TestCase):
    def test_base_url_is_configured_and_https(self):
        url = re.search(r'BASE_URL\s*=\s*"([^"]*)"', UPDATER.read_text(encoding="utf-8")).group(1)
        self.assertTrue(url.startswith("https://"), "مستضيف الحزم يجب أن يكون https")
        self.assertTrue(url.endswith("/"), "الجذر ينتهي بشرطة مائلة وإلا التصق باسم الحزمة")

    def test_app_prefixes_pack_id(self):
        src = UPDATER.read_text(encoding="utf-8")
        self.assertIn('"$BASE_URL$packId-"', src, "أصولُ الإصدار مسطّحة: اسمُ الحزمة بادئةٌ لا مجلّد")

    def test_dev_pack_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            r = _run(_pack(Path(d), dev=True))
            self.assertNotEqual(0, r.returncode)
            self.assertIn("تطوير", r.stdout)

    def test_asset_names_match_what_the_app_asks_for(self):
        with tempfile.TemporaryDirectory() as d:
            r = _run(_pack(Path(d), dev=False))
            self.assertEqual(0, r.returncode, r.stderr)
            names = set(r.stdout.split())
            # ما يطلبه التطبيق: BASE_URL + "faraid-" + "manifest.json"، ثم + مسار القطعة المسطّح
            self.assertIn("faraid-manifest.json", names)
            self.assertIn("faraid-chunks-g.000", names)


    def test_publishing_does_not_depend_on_the_gh_cli(self):
        """⛔⛔ لا وجودَ لـ`gh` في حاويات الجلسات السحابية — وهي البيئةُ التي يُفترض أن تنشر منها.

        فسطرٌ واحدٌ يعتمد عليه كان يُعطّل MC.8 كلَّها هناك. والنصُّ يُفحص لا يُشغَّل: النشرُ
        الحقيقيُّ يكتب في مستودعٍ عامّ، ولا يُجرَّب ذلك في اختبار.
        """
        src = PUBLISH.read_text(encoding="utf-8")
        self.assertIn("command -v gh", src, "لا بدّ من فحصِ وجود gh قبل استعماله")
        self.assertIn("uploads.github.com", src, "ولا بدّ من طريقٍ ثانٍ بلا gh")
        self.assertIn("GITHUB_TOKEN", src)

    def test_the_two_paths_agree_on_the_tag(self):
        """واسمُ الوسم واحدٌ في الطريقين — فلا يختلف موضعُ النشر باختلاف الأداة."""
        src = PUBLISH.read_text(encoding="utf-8")
        tag = re.search(r'^TAG="([^"]+)"', src, re.M).group(1)
        self.assertIn(f'gh release view "$TAG"', src)
        self.assertIn('releases/tags/$TAG', src)
        self.assertTrue(tag)


if __name__ == "__main__":
    unittest.main()
