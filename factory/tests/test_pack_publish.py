"""حارسُ النشر (D-046): عنوانُ التطبيق واسمُ الأصل في الناشر **اصطلاحٌ واحد**.

انفصالُهما لا يُكتشف إلا على جهاز مستخدمٍ حقيقيّ: الزرُّ يعمل، والطلبُ يرجع 404،
فيُقال «لا جديد» وهو كذب. فيُربطان هنا بنصّهما.
"""
import json
import os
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


    def test_the_rest_path_really_uploads(self):
        """⛔⛔ الطريقُ بلا `gh` **لم يعمل قطّ** حين كُتب: سلسلةُ f فيها اقتباسٌ متداخلٌ خطأٌ
        نحويٌّ في بايثون 3.11، فيموت السكربتُ بعد إنشاء الإصدار ولا يُرفع أصلٌ واحد.

        ولم يكشفه اختبارُ «هل في النصّ `uploads.github.com`؟» — فالنصُّ موجودٌ والسلوكُ معطوب.
        فيُشغَّل هنا بـ`curl` مزيَّفٍ يردّ ما يردّه GitHub، ويُقاس **ما فُعل** لا ما كُتب:
        أأُنشئ الإصدار؟ أحُذف الأصلُ القديمُ قبل الجديد؟ أرُفع الاثنان باسميهما المسطّحين؟
        """
        fake = """#!/usr/bin/env bash
echo "$*" >> "$CALLS"
case "$*" in
  *"releases/tags/"*) echo '{"message":"Not Found"}'; exit 22;;
  *"assets?per_page=100&page=1"*) echo '[{"id":7,"name":"faraid-manifest.json"}]';;
  *"assets?per_page=100&page="*) echo '[]';;
  *"-X DELETE"*) echo '';;
  *"uploads.github.com"*) echo '{"id":1,"name":"ok"}';;
  *"/releases"*) echo '{"id": 999}';;
  *) echo '{}';;
esac
"""
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            (bin_dir / "curl").write_text(fake, encoding="utf-8")
            (bin_dir / "curl").chmod(0o755)
            # ⛔ مشغّلُ Actions فيه `gh` حقيقيّ، فكان الاختبارُ يسلك طريقَ `gh` برمزٍ مزيّف فيسقط بـ401
            #    (الشوط 36684336047) بينما يمرّ في حاويةٍ بلا `gh`. فيُزرع `gh` فاشلٌ ويُفرض الطريقُ صراحةً:
            #    إن سُلك `gh` سقط الاختبار، فهو يقيس الطريقَ بلا `gh` في كل بيئة.
            (bin_dir / "gh").write_text("#!/usr/bin/env bash\necho 'gh لا يُستعمل هنا' >&2; exit 97\n", encoding="utf-8")
            (bin_dir / "gh").chmod(0o755)
            calls = root / "calls.txt"
            env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}",
                   "CALLS": str(calls), "GITHUB_TOKEN": "fake", "GH_TOKEN": "fake",
                   "FIQHLAB_PACKS_REPO": "mwqwf/fiqhlab-packs", "FIQHLAB_PUBLISH_VIA": "rest"}
            env.pop("FIQHLAB_REPO", None)
            r = subprocess.run(["bash", str(PUBLISH), str(_pack(root / "pack", dev=False))],
                               capture_output=True, text=True, encoding="utf-8", env=env, timeout=120)
            self.assertEqual(0, r.returncode, r.stdout + r.stderr)
            self.assertIn("نُشرت", r.stdout)
            log = calls.read_text(encoding="utf-8")
            self.assertIn("-X DELETE", log, "لم يُحذف الأصلُ القديم ⇒ يصطدم الرفعُ ويبقى القديم")
            self.assertIn("name=faraid-manifest.json", log)
            self.assertIn("name=faraid-chunks-g.000", log)
            self.assertLess(log.count("assets?per_page"), 5, "حلقةُ التصفّح لا تنتهي")


if __name__ == "__main__":
    unittest.main()
