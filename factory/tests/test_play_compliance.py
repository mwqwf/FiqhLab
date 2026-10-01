"""حارس امتثال Google Play (docs/PLAY_COMPLIANCE.md): ما يُرفض به التطبيق يُكشف في `check` قبل الرفع.

يقرأ البيان وملف البناء والشيفرة والموارد نصّاً، بلا SDK أندرويد ولا شبكة — فيعمل في الجلسة
السحابية حيث لا يُبنى `:app`. وكل بندٍ هنا له سطرٌ في الوثيقة يقول لماذا.

⛔ ما لا يراه هذا الحارس: الأذوناتُ التي تُدمجها المكتبات عند البناء (البيان المدموج). تلك تُفحص
على ناتج `app-build` بالأمر المكتوب في الوثيقة §١.
"""
import json
import re
import unittest
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "app"
MANIFEST = APP / "src/main/AndroidManifest.xml"
GRADLE = APP / "build.gradle.kts"

# أدنى ما يقبله Play لتطبيقٍ جديدٍ أو تحديثٍ في 2026-09 (يُرفع كلَّ أغسطس — الوثيقة §٢)
MIN_TARGET_SDK = 36
MIN_BILLING_MAJOR = 8

# الإنترنت وحده (STORE_LISTING: أمان البيانات)؛ وكلُّ إذنٍ غيره يُسجَّل هنا بقرار
ALLOWED_PERMISSIONS = {"android.permission.INTERNET"}

# مكتبات إعلانٍ أو تتبّعٍ أو تحليلات: وجودُ أيٍّ منها يكذّب إفصاح «لا جمع» ويخالف MONETIZATION §٤
TRACKING_SDKS = (
    "play-services-ads", "play-services-analytics", "play-services-measurement", "firebase-analytics",
    "firebase-crashlytics", "firebase-perf", "com.facebook", "appsflyer", "adjust", "applovin",
    "unity3d.ads", "ironsource", "mixpanel", "amplitude", "segment.analytics", "io.sentry",
    "com.google.android.gms:play-services-ads-identifier",
)

# عبارات إفتاءٍ أو ادّعاءٍ تخالف INV-04 وتجلب تصنيفاً دينيّاً/طبّياً/قانونياً في مراجعة Play
FORBIDDEN_CLAIMS = ("حكم الله", "فتوى معتمدة", "مفتي", "يشفي", "علاج", "استشارة قانونية", "legal advice", "cures")


def gradle_int(name: str) -> int:
    m = re.search(rf"\b{name}\s*=\s*(\d+)", GRADLE.read_text(encoding="utf-8"))
    if not m:
        raise AssertionError(f"{name} غير مذكور في app/build.gradle.kts")
    return int(m.group(1))


class PlayManifestTest(unittest.TestCase):
    manifest = MANIFEST.read_text(encoding="utf-8")

    def test_permissions_are_internet_only(self):
        perms = set(re.findall(r'<uses-permission[^>]*android:name="([^"]+)"', self.manifest))
        self.assertTrue(perms <= ALLOWED_PERMISSIONS, f"إذنٌ غير مسجَّل: {sorted(perms - ALLOWED_PERMISSIONS)}")

    def test_no_required_hardware(self):
        # درسُ منبر: كلُّ عتادٍ «مطلوب» يُخرج أجهزةً من المتجر أو يُرفض به
        for feat in re.findall(r"<uses-feature[^>]*>", self.manifest):
            self.assertIn('android:required="false"', feat, feat)

    def test_launcher_activity_is_explicitly_exported(self):
        for act in re.findall(r"<activity\b[^>]*>", self.manifest):
            self.assertIn("android:exported=", act, f"targetSdk≥31 يشترط exported صريحاً: {act}")

    def test_no_cleartext_or_legacy_storage(self):
        self.assertNotIn('usesCleartextTraffic="true"', self.manifest)
        self.assertNotIn("requestLegacyExternalStorage", self.manifest)


class PlayBuildTest(unittest.TestCase):
    gradle = GRADLE.read_text(encoding="utf-8")

    def test_target_sdk_meets_play_floor(self):
        self.assertGreaterEqual(gradle_int("targetSdk"), MIN_TARGET_SDK)
        self.assertGreaterEqual(gradle_int("compileSdk"), gradle_int("targetSdk"))

    def test_billing_library_is_supported_major(self):
        m = re.search(r'com\.android\.billingclient:billing(?:-ktx)?:(\d+)\.', self.gradle)
        self.assertIsNotNone(m, "مكتبة Play Billing غير مذكورة")
        self.assertGreaterEqual(int(m.group(1)), MIN_BILLING_MAJOR)

    def test_no_ads_or_tracking_sdk(self):
        deps = " ".join(re.findall(r'"([^"]+:[^"]+)"', self.gradle))
        hits = [s for s in TRACKING_SDKS if s in deps]
        self.assertEqual([], hits, "مكتبة إعلانٍ أو تتبّع تكذّب إفصاح أمان البيانات")

    def test_no_signing_secret_in_repo(self):
        self.assertNotRegex(self.gradle, r'(store|key)Password\s*=\s*"')
        skip = {".git", ".claude", "build", ".gradle"}
        found = [p.name for p in ROOT.rglob("*") if p.suffix in {".jks", ".keystore"} and not skip & set(p.parts)]
        self.assertEqual([], found, "مفتاح توقيع في المستودع العامّ")


class PlayCodeTest(unittest.TestCase):
    sources = {p: p.read_text(encoding="utf-8") for p in (APP / "src/main/kotlin").rglob("*.kt")}

    def test_network_is_https_only(self):
        for p, text in self.sources.items():
            self.assertNotRegex(text, r'"http://', f"اتصالٌ غير مشفّر في {p.name}")

    def test_purchases_are_acknowledged(self):
        billing = next(t for p, t in self.sources.items() if p.name == "Billing.kt")
        self.assertIn("acknowledgePurchase", billing, "شراءٌ بلا إقرار يسترده Play بعد ثلاثة أيام")
        self.assertIn("enablePendingPurchases", billing)

    def test_prices_come_from_play_not_code(self):
        # السعر المحلّي (formattedPrice) من Play وحده؛ رقمٌ بعملةٍ في الشيفرة يعرض سعراً خاطئاً في بلدٍ ما
        for p, text in self.sources.items():
            self.assertNotRegex(text, r'"[^"]*(\$\s?\d|\d\s?(USD|DZD|€))', f"سعرٌ مكتوب في {p.name}")
        self.assertIn("formattedPrice", next(t for p, t in self.sources.items() if p.name == "Billing.kt"))

    def test_manage_subscription_link_exists(self):
        billing = next(t for p, t in self.sources.items() if p.name == "Billing.kt")
        self.assertIn("play.google.com/store/account/subscriptions", billing)

    def test_downloaded_packs_are_data_not_code(self):
        # سياسة إساءة الجهاز والشبكة: لا يُحمَّل كودٌ تنفيذيٌّ من خارج Play
        for p, text in self.sources.items():
            for bad in ("DexClassLoader", "PathClassLoader", "System.load(", "loadLibrary("):
                self.assertNotIn(bad, text, f"{bad} في {p.name}")


class PlayContentTest(unittest.TestCase):
    def strings(self, folder: str) -> str:
        return (APP / "src/main/res" / folder / "strings.xml").read_text(encoding="utf-8")

    def test_no_fatwa_disclaimer_in_both_languages(self):
        self.assertIn('name="not_fatwa"', self.strings("values"))
        self.assertIn('name="not_fatwa"', self.strings("values-en"))

    def test_no_religious_medical_or_legal_authority_claims(self):
        texts = self.strings("values") + self.strings("values-en") + (ROOT / "docs/STORE_LISTING.md").read_text(encoding="utf-8")
        # تُستثنى جمل النفي الصريحة («لا يقول لك هذا حكم الله»)
        for claim in FORBIDDEN_CLAIMS:
            for line in texts.splitlines():
                if claim in line and not re.search(r"(لا|ولا|ليس|ليست|never|not|no)\b[^.]*" + re.escape(claim), line):
                    self.fail(f"ادّعاءٌ ممنوع «{claim}»: {line.strip()[:120]}")

    def test_privacy_texts_name_every_network_party(self):
        # الإفصاح يُكذَّب إن اتصل التطبيق بجهةٍ لا تسمّيها سياستُه: GitHub للحزم، وGoogle Play للاشتراك
        page = (ROOT / "site/privacy.html").read_text(encoding="utf-8")  # الصفحة الوحيدة: تُولَّد من PRIVACY_POLICY (D-099)
        body = re.search(r'name="privacy_body">(.*?)</string>', self.strings("values"), re.S).group(1)
        for party in ("GitHub", "Google Play"):
            self.assertIn(party, page)
            self.assertIn(party, body)
        updater = (APP / "src/main/kotlin/app/fiqhlab/Updater.kt").read_text(encoding="utf-8")
        self.assertRegex(updater, r'BASE_URL = "https://github\.com/', "المستضيف تغيّر: حدّث سياسة الخصوصية معه")

    def test_trial_terms_are_disclosed(self):
        self.assertIn('name="pro_trial_terms"', self.strings("values"))
        pro = (APP / "src/main/kotlin/app/fiqhlab/ProScreen.kt").read_text(encoding="utf-8")
        self.assertIn("R.string.pro_trial_terms", pro)
        self.assertIn("R.string.terms_body", pro)


class PlayHonestyTest(unittest.TestCase):
    """ما كانت الوثيقةُ تقوله خلافَ الشيفرة (مراجعة 2026-10-01): يُثبَّت هنا فلا يعود الخلاف."""

    def test_edge_to_edge_is_enabled(self):
        # PLAY_COMPLIANCE §٧ بند 16: منذ targetSdk 35 يُفرض العرضُ من حافّةٍ إلى حافّة على Android 15+
        main = (APP / "src/main/kotlin/app/fiqhlab/MainActivity.kt").read_text(encoding="utf-8")
        self.assertIn("enableEdgeToEdge()", main)
        self.assertIn("safeDrawingPadding", main, "الحوافُّ بلا حواشٍ تُوقع «رجوع» تحت شريط الحالة")

    def test_privacy_url_lives_on_published_site(self):
        # PLAY_COMPLIANCE بند 8: الرابطُ في التطبيق يجب أن يشير إلى الموقع المنشور نفسِه (site/site.json)
        base = json.loads((ROOT / "site/site.json").read_text(encoding="utf-8"))["base_url"]
        pro = (APP / "src/main/kotlin/app/fiqhlab/ProScreen.kt").read_text(encoding="utf-8")
        url = re.search(r'PRIVACY_URL\s*=\s*"([^"]+)"', pro).group(1)
        self.assertEqual(urlparse(url).netloc, urlparse(base).netloc, "مضيفُ رابط الخصوصية غيرُ مضيف الموقع")
        self.assertTrue(url.startswith(base), f"{url} ليس تحت {base}")

    def test_release_notes_say_machine_audit(self):
        # D-050 (٥) صدقُ الوسم: الحزمةُ `audit: machine` والتطبيقُ يقول «دُقّق آلياً ولم يراجعه بشر»؛
        # فملاحظةُ إصدارٍ تقول «دُقّق» بلا «آلياً» توهم مراجعةً بشرية
        notes = sorted((ROOT / "ops/play/whatsnew").glob("*.txt"))
        self.assertTrue(notes, "لا ملاحظات إصدار")
        for f in notes:
            text = f.read_text(encoding="utf-8")
            if f.stem.startswith("ar"):
                self.assertIn("آلياً", text, f.name)
            else:
                self.assertRegex(text.lower(), r"automatically|machine", f.name)


class PlayReleaseArtifactTest(unittest.TestCase):
    """شوطُ الإصدار يفحص الحزمةَ المبنيّة نفسَها (§١ البيان المدموج و§٢ صفحات 16 ك.ب) قبل أيّ رفع."""
    workflow = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")

    def steps(self) -> list[tuple[str, str]]:
        # (الاسم، نصُّ الخطوة كاملاً) بترتيب الملفّ
        parts = re.split(r"\n      - ", self.workflow.split("\n    steps:\n", 1)[1])
        out = []
        for part in parts:
            m = re.search(r"name: (.+)", part)
            out.append((m.group(1).strip() if m else part.split("\n", 1)[0], part))
        return out

    def test_artifact_check_runs_after_signature_verify_and_before_upload(self):
        names = [n for n, _ in self.steps()]
        check = next(i for i, n in enumerate(names) if "check_release_artifact" in self.steps()[i][1])
        verify = names.index("التحقّقُ من التوقيع")
        upload = next(i for i, n in enumerate(names) if n.startswith("الرفعُ إلى Google Play"))
        self.assertEqual(verify + 1, check, "الفحصُ يلي التحقّقَ من التوقيع مباشرة")
        self.assertLess(check, upload)
        body = self.steps()[check][1]
        self.assertIn("if: env.LISTING_ONLY != 'true'", body)
        self.assertNotIn("continue-on-error", body, "فحصُ الحزمة يُسقط الشوطَ لا يُعلَّم فقط")
        self.assertIn("app/build/outputs/bundle/release/*.aab", body)
        self.assertTrue((ROOT / "scripts/check_release_artifact.py").is_file())

    def test_artifact_check_is_in_the_same_job(self):
        jobs = re.findall(r"^  (\w[\w-]*):\s*$", self.workflow.split("\njobs:\n", 1)[1], re.M)
        self.assertEqual(["bundle"], jobs, "لا شوطَ إضافيّ (D-129)")


if __name__ == "__main__":
    unittest.main()
