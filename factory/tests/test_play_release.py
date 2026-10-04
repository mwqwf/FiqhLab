"""أداةُ Play لشوط الإصدار (`scripts/play_release.py`): تُحاكى ردودُ Google بلا شبكة.

يغطّي: إقرارُ أمان البيانات (200 · 204 · 400 · 403 بلا إيصال)، وفحصُ ما قبل البناء، والرفعُ في edit واحد
مع صفحات المتجر (والناقصُ لا يُرفع)، والمنتجات (الموجودُ لا يُعاد، والغائبُ يُنشأ، وحسابُ التاجر)،
والتحقّقُ بعد الرفع (edit يُحذف دائماً)، وتطابقُ المعرّفات والأسعار مع Billing.kt وMONETIZATION.
"""
import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("play_release", ROOT / "scripts/play_release.py")
pr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pr)


class FakeGoogle:
    """يطابق (الطريقة، ذيل المسار) بتعبيرٍ نمطيّ ويعيد (الحالة، الجسم). ويسجّل كلَّ نداء."""

    def __init__(self, routes):
        self.routes = routes  # [(method, regex, status, body)]
        self.calls = []

    def __call__(self, method, url, body, headers):
        assert headers["Authorization"] == "Bearer t", "الرمزُ في الترويسة وحدها"
        path = url.split("/applications/com.ali.fiqhlab", 1)[1]
        self.calls.append((method, path, json.loads(body) if body and headers.get("Content-Type", "").startswith("application/json") else body))
        for m, rx, status, out in self.routes:
            if m == method and re.search(rx, path):
                data = out if isinstance(out, (bytes, str)) else json.dumps(out)
                return status, data.encode() if isinstance(data, str) else data
        raise AssertionError(f"نداءٌ غيرُ متوقّع: {method} {path}")

    def methods(self):
        return [(m, p.split("?")[0]) for m, p, _ in self.calls]


EDIT = [("POST", r"^/edits$", 200, {"id": "E1"}), ("DELETE", r"^/edits/E1$", 204, b"")]


def play(routes):
    g = FakeGoogle(routes)
    return pr.Play("t", send=g), g


class DataSafetyCsvTest(unittest.TestCase):
    def test_committed_csv_is_the_generated_one_with_its_fingerprint(self):
        digest = pr.data_safety_check()
        self.assertEqual(64, len(digest))

    def test_answers_match_the_measured_behaviour(self):
        import csv, io
        rows = list(csv.DictReader(io.StringIO(pr.DATA_SAFETY.read_bytes().decode("utf-8"), newline="")))
        true = {(r[pr.Q], r[pr.RID]) for r in rows if r[pr.VAL] == "true"}
        self.assertIn(("PSL_DATA_COLLECTION_COLLECTS_PERSONAL_DATA", ""), true, "سجلّاتُ تشخيص Billing جمعٌ يُعلَن")
        self.assertIn(("PSL_DATA_TYPES_APP_PERFORMANCE", "PSL_PERFORMANCE_DIAGNOSTICS"), true)
        self.assertIn(("PSL_DATA_USAGE_RESPONSES:PSL_PERFORMANCE_DIAGNOSTICS:DATA_USAGE_USER_CONTROL",
                       "PSL_DATA_USAGE_USER_CONTROL_REQUIRED"), true, "التشخيصُ التلقائيّ ليس اختيارياً")
        self.assertIn(("PSL_SUPPORTED_ACCOUNT_CREATION_METHODS", "PSL_ACM_NONE"), true)
        types = {rid for q, rid in true if q.startswith("PSL_DATA_TYPES_")}
        self.assertEqual({"PSL_PERFORMANCE_DIAGNOSTICS"}, types, "لا جمعَ غيرُه: البلاغاتُ تخرج بيد المستخدم (ACTION_SEND)")
        self.assertFalse(any("SHARING_PURPOSE" in q or rid == "PSL_DATA_USAGE_ONLY_SHARED" for q, rid in true), "لا مشاركة")

    def test_bytes_keep_the_google_export_shape(self):
        raw = pr.DATA_SAFETY.read_bytes()
        self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), "بلا BOM")
        self.assertIn(b"\r\n", raw)
        self.assertFalse(raw.endswith(b"\n"), "بلا سطرٍ فارغ في الذيل")
        self.assertEqual(pr.TEMPLATE.read_bytes().count(b"\r\n"), raw.count(b"\r\n"), "صفوفُ القالب كلُّها")

    def test_unknown_template_header_is_refused(self):
        with self.assertRaises(ValueError):
            pr.build_data_safety("a,b\r\n1,2")


class DataSafetySubmitTest(unittest.TestCase):
    def _submit(self, status, body=b""):
        p, g = play([("POST", r"^/dataSafety$", status, body)])
        d = Path(tempfile.mkdtemp())
        (d / "data_safety_latest.json").write_text("{}", encoding="utf-8")  # إيصالٌ قديم
        env = {"GITHUB_REPOSITORY": "mwqwf/FiqhLab", "GITHUB_RUN_ID": "42"}
        return p, g, d, lambda: pr.submit_data_safety(p, "a,b\r\n1,2".encode(), d, 2, env)

    def test_204_writes_a_receipt(self):
        _, g, d, run = self._submit(204)
        r = run()
        self.assertEqual(204, r["http_status"])
        self.assertEqual("com.ali.fiqhlab", r["package"])
        self.assertEqual(2, r["version_code"])
        self.assertEqual(pr.sha256(b"a,b\r\n1,2"), r["csv_sha256"])
        self.assertEqual("https://github.com/mwqwf/FiqhLab/actions/runs/42", r["run_url"])
        self.assertRegex(r["submitted_at_utc"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
        self.assertEqual({"safetyLabels": "a,b\r\n1,2"}, g.calls[0][2])
        self.assertEqual(r, json.loads((d / "data_safety_latest.json").read_text(encoding="utf-8")))

    def test_200_is_accepted(self):
        self.assertEqual(200, self._submit(200, b"{}")[3]()["http_status"])

    def test_400_and_403_fail_without_any_receipt(self):
        for status, hint in ((400, "نموذجٌ غيرُ صالح"), (403, "صلاحية")):
            with self.subTest(status=status):
                _, _, d, run = self._submit(status, b'{"error":{"message":"bad"}}')
                with self.assertRaises(SystemExit) as cm:
                    run()
                self.assertIn(hint, str(cm.exception))
                self.assertEqual([], list(d.iterdir()), "لا إيصالَ ولا بقاءَ للقديم")


class PreflightTest(unittest.TestCase):
    def test_used_version_code_stops_before_the_build(self):
        p, g = play(EDIT + [("GET", r"/bundles$", 200, {"bundles": [{"versionCode": 1}]}),
                            ("GET", r"/tracks/alpha$", 200, {"releases": []})])
        with self.assertRaises(SystemExit):
            pr.preflight(p, "alpha", 1)
        self.assertEqual(("DELETE", "/edits/E1"), g.methods()[-1], "edit الفحص يُحذف")
        self.assertEqual([1], pr.preflight(p, "alpha", 2)["used_version_codes"])


class ListingsTest(unittest.TestCase):
    def test_only_complete_files_are_taken(self):
        d = Path(tempfile.mkdtemp())
        good = {"title": "FiqhLab", "shortDescription": "قصير", "fullDescription": "طويل"}
        (d / "ar.json").write_text(json.dumps(good, ensure_ascii=False), encoding="utf-8")
        (d / "fr-FR.json").write_text(json.dumps({"title": "x", "shortDescription": "y"}), encoding="utf-8")
        (d / "de-DE.json").write_text(json.dumps({**good, "title": "x" * 31}), encoding="utf-8")
        (d / "tr-TR.json").write_text("{", encoding="utf-8")
        (d / "Bad_Name.json").write_text(json.dumps(good), encoding="utf-8")
        ok, skipped = pr.load_listings(d)
        self.assertEqual(["ar"], list(ok))
        self.assertEqual({"language": "ar", **good}, ok["ar"])
        self.assertEqual(4, len(skipped))
        self.assertTrue(any("fullDescription غائب" in s for s in skipped))
        self.assertTrue(any("31>30" in s for s in skipped))

    def test_missing_folder_is_empty_not_an_error(self):
        self.assertEqual(({}, []), pr.load_listings(Path(tempfile.mkdtemp()) / "none"))


class UploadTest(unittest.TestCase):
    AAB = b"PK-fake-bundle"

    def routes(self, commit=(200, {"id": "E1"}), listing_status=200):
        return EDIT + [
            ("POST", r"^/edits/E1/bundles\?uploadType=media$", 200, {"versionCode": 2, "sha256": pr.sha256(self.AAB)}),
            ("PUT", r"^/edits/E1/tracks/alpha$", 200, {}),
            ("PUT", r"^/edits/E1/listings/ar$", 200, {}),
            ("PUT", r"^/edits/E1/listings/fr-FR$", listing_status, {"error": "lang"}),
            ("POST", r"^/edits/E1:commit\?changesNotSentForReview=true$", 200, {"id": "E1"}),
            ("POST", r"^/edits/E1:commit$", commit[0], commit[1]),
        ]

    def test_one_edit_bundle_track_listings_commit(self):
        p, g = play(self.routes(listing_status=400))
        listings = {"ar": {"language": "ar", "title": "t", "shortDescription": "s", "fullDescription": "f"},
                    "fr-FR": {"language": "fr-FR", "title": "t", "shortDescription": "s", "fullDescription": "f"}}
        r = pr.upload(p, self.AAB, "alpha", "draft", listings)
        self.assertEqual(["POST /edits", "POST /edits/E1/bundles", "PUT /edits/E1/tracks/alpha",
                          "PUT /edits/E1/listings/ar", "PUT /edits/E1/listings/fr-FR", "POST /edits/E1:commit"],
                         [f"{m} {p}" for m, p in g.methods()], "edit واحدٌ للرفع والصفحات")
        self.assertEqual({"track": "alpha", "releases": [{"versionCodes": ["2"], "status": "draft"}]}, g.calls[2][2])
        self.assertEqual(self.AAB, g.calls[1][2], "الحزمةُ بايتاتٌ خامّ")
        self.assertEqual((2, ["ar"], "sent"), (r["version_code"], r["listings"], r["review"]))
        self.assertEqual(1, len(r["listings_failed"]))

    def test_incomplete_console_commits_without_review(self):
        p, g = play(self.routes(commit=(400, {"error": {"message": "... use changesNotSentForReview ..."}})))
        r = pr.upload(p, self.AAB, "alpha", "draft", {})
        self.assertEqual("not_sent", r["review"])

    def test_failed_commit_deletes_the_edit(self):
        p, g = play(self.routes(commit=(403, {"error": "denied"})))
        with self.assertRaises(pr.PlayError):
            pr.upload(p, self.AAB, "alpha", "draft", {})
        self.assertEqual(("DELETE", "/edits/E1"), g.methods()[-1])


class VerifyTest(unittest.TestCase):
    def test_reads_track_and_deletes_the_edit(self):
        p, g = play(EDIT + [("GET", r"^/edits/E1/tracks/alpha$", 200,
                             {"releases": [{"versionCodes": ["2"], "status": "draft", "name": "0.2.0"}]})])
        r = pr.verify(p, "alpha", 2)
        self.assertTrue(r["found"])
        self.assertEqual([{"versionCodes": [2], "status": "draft", "name": "0.2.0"}], r["releases"])
        self.assertEqual(("DELETE", "/edits/E1"), g.methods()[-1])
        self.assertFalse(pr.verify(p, "alpha", 3)["found"])


CFG = json.loads((ROOT / "ops/play/products.json").read_text(encoding="utf-8"))
CONVERT = {"regionVersion": {"version": "2025/03"},
           "convertedRegionPrices": {"US": {"regionCode": "US", "price": {"currencyCode": "USD", "units": "3", "nanos": 990000000}},
                                     "DZ": {"regionCode": "DZ", "price": {"currencyCode": "DZD", "units": "540"}}},
           "convertedOtherRegionsPrice": {"usdPrice": {"currencyCode": "USD", "units": "3"},
                                          "eurPrice": {"currencyCode": "EUR", "units": "3"}}}
SUB_EXISTING = {"productId": "fiqhlab_pro", "basePlans": [
    {"basePlanId": "monthly", "state": "ACTIVE", "regionalConfigs": [{"regionCode": "US"}]},
    {"basePlanId": "annual", "state": "ACTIVE", "regionalConfigs": [{"regionCode": "US"}]}]}


class ProductsTest(unittest.TestCase):
    def details(self):
        return EDIT + [("GET", r"^/edits/E1/details$", 200, {"defaultLanguage": "ar"})]

    def test_existing_products_are_not_recreated(self):
        p, g = play(self.details() + [
            ("GET", r"^/subscriptions/fiqhlab_pro$", 200, SUB_EXISTING),
            ("GET", r"/offers/trial-7d$", 200, {"state": "ACTIVE"}),
            ("GET", r"^/oneTimeProducts/fiqhlab_founders_lifetime$", 200,
             {"purchaseOptions": [{"purchaseOptionId": "lifetime", "state": "ACTIVE"}]})])
        log = pr.ensure_products(p, CFG, [])
        writes = [c for c in g.methods() if c[0] in ("POST", "PATCH", "PUT") and c[1] != "/edits"]
        self.assertEqual([], writes, "لا إنشاءَ ولا تفعيلَ لما هو قائم")
        self.assertTrue(any("موجود" in x for x in log))

    def test_missing_products_are_created_once_then_activated(self):
        state = {"created": False}
        p, g = play(self.details() + [
            ("POST", r"^/pricing:convertRegionPrices$", 200, CONVERT),
            ("GET", r"^/subscriptions/fiqhlab_pro$", 404, {"error": "nf"}),
            ("POST", r"^/subscriptions\?", 200, {**SUB_EXISTING, "basePlans": [
                {**b, "state": "DRAFT"} for b in SUB_EXISTING["basePlans"]]}),
            ("GET", r"/offers/trial-7d$", 404, {"error": "nf"}),
            ("POST", r"/offers\?", 200, {}),
            ("GET", r"^/oneTimeProducts/fiqhlab_founders_lifetime$", 404, {"error": "nf"}),
            ("PATCH", r"^/onetimeproducts/fiqhlab_founders_lifetime\?", 200, {}),
            ("POST", r":activate$", 200, {}),
            ("POST", r"purchaseOptions:batchUpdateStates$", 200, {}),
        ])
        # بعد الإنشاء تُقرأ المسوّداتُ للتفعيل: يُبدَّل الردّ على GET بقراءةٍ ثانية
        orig = g.__call__

        def send(method, url, body, headers):
            if method == "GET" and url.endswith("/subscriptions/fiqhlab_pro") and any(
                    m == "POST" and pth.startswith("/subscriptions?") for m, pth, _ in g.calls):
                g.calls.append((method, url.split("com.ali.fiqhlab", 1)[1], None))
                return 200, json.dumps({**SUB_EXISTING, "basePlans": [
                    {**b, "state": "DRAFT"} for b in SUB_EXISTING["basePlans"]]}).encode()
            if method == "GET" and "/offers/trial-7d" in url and any("/offers?" in pth for _, pth, _ in g.calls):
                g.calls.append((method, url.split("com.ali.fiqhlab", 1)[1], None))
                return 200, b'{"state": "DRAFT"}'
            if method == "GET" and url.endswith("/oneTimeProducts/fiqhlab_founders_lifetime") and any(
                    m == "PATCH" for m, _, _ in g.calls):
                g.calls.append((method, url.split("com.ali.fiqhlab", 1)[1], None))
                return 200, b'{"purchaseOptions": [{"purchaseOptionId": "lifetime", "state": "DRAFT"}]}'
            return orig(method, url, body, headers)

        p.send = send
        log = pr.ensure_products(p, CFG, [])
        creates = [c for c in g.calls if c[0] in ("POST", "PATCH") and ("subscriptions?" in c[1] or "onetimeproducts/" in c[1])]
        self.assertEqual(2, len(creates), "اشتراكٌ واحد ومنتجٌ واحد")
        sub_body = creates[0][2]
        self.assertEqual(["monthly", "annual"], [b["basePlanId"] for b in sub_body["basePlans"]])
        self.assertEqual(["P1M", "P1Y"], [b["autoRenewingBasePlanType"]["billingPeriodDuration"] for b in sub_body["basePlans"]])
        self.assertIn("regionsVersion.version=2025%2F03", creates[0][1])
        self.assertIn({"regionCode": "DZ", "newSubscriberAvailability": True,
                       "price": {"currencyCode": "DZD", "units": "540"}}, sub_body["basePlans"][0]["regionalConfigs"])
        one = creates[1][2]["purchaseOptions"][0]
        self.assertTrue(one["buyOption"]["legacyCompatible"], "يقرؤه oneTimePurchaseOfferDetails في Billing 8")
        activations = [c[1] for c in g.calls if c[1].endswith(":activate") or c[1].endswith("batchUpdateStates")]
        self.assertEqual(5, len(activations), "خطّتان وعرضان وخيارُ شراء")
        self.assertTrue(any("فُعّلت الخطّة" in x for x in log))

    def test_not_ready_keeps_drafts(self):
        p, g = play(self.details() + [
            ("GET", r"^/subscriptions/fiqhlab_pro$", 200, SUB_EXISTING),
            ("GET", r"/offers/trial-7d$", 200, {}),
            ("GET", r"^/oneTimeProducts/", 200, {})])
        log = pr.ensure_products(p, CFG, ["سببٌ ما"])
        self.assertFalse(any(c[1].endswith(":activate") for c in g.calls))
        self.assertTrue(any("غيرُ جاهز" in x for x in log))

    def test_merchant_account_error_is_explicit(self):
        p, _ = play(self.details() + [
            ("POST", r"^/pricing:convertRegionPrices$", 200, CONVERT),
            ("GET", r"^/subscriptions/fiqhlab_pro$", 404, {}),
            ("POST", r"^/subscriptions\?", 403,
             {"error": {"message": "This developer account does not have a merchant account."}})])
        with self.assertRaises(pr.MerchantRequired):
            pr.ensure_products(p, CFG, [])


class ProductsMatchTheAppTest(unittest.TestCase):
    def test_ids_match_billing_kt_and_app_is_ready(self):
        self.assertEqual([], pr.app_ready(CFG), "المعرّفاتُ ومسارُ الشراء")

    def test_prices_match_monetization(self):
        text = (ROOT / "docs/MONETIZATION.md").read_text(encoding="utf-8")
        plans = {b["basePlanId"]: b["usd"] for b in CFG["subscription"]["basePlans"]}
        self.assertIn(f"**Pro** شهري | P1 | {plans['monthly']}$", text)
        self.assertIn(f"**Pro** سنوي | P1 | {plans['annual']}$", text)
        self.assertIn(f"| {CFG['oneTime']['usd']}$ |", text)
        self.assertEqual("P7D", CFG["subscription"]["trial"]["duration"], "تجربة 7 أيام (MONETIZATION §٥)")

    def test_money_is_exact(self):
        self.assertEqual({"currencyCode": "USD", "units": "24", "nanos": 990000000}, pr._money("24.99"))
        self.assertEqual({"currencyCode": "USD", "units": "49", "nanos": 0}, pr._money("49"))


class StoreImagesTest(unittest.TestCase):
    def test_committed_assets_meet_play_rules(self):
        kinds = [k for k, _ in pr.store_images()]
        self.assertEqual(["icon", "featureGraphic"], kinds[:2])
        self.assertTrue(2 <= kinds.count("phoneScreenshots") <= 8)

    def test_alpha_screenshot_is_refused(self):
        import shutil, tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            shutil.copytree(pr.STORE_ASSETS, base, dirs_exist_ok=True)
            # لقطةٌ بقناة شفافية (نوع اللون 6) يرفضها Play
            shot = base / "screenshots/01-reference.png"
            b = bytearray(shot.read_bytes()); b[25] = 6; shot.write_bytes(bytes(b))
            with self.assertRaises(SystemExit):
                pr.store_images(base)

    def test_listing_only_touches_no_bundle_or_track(self):
        p, g = play(EDIT + [
            ("PUT", r"^/edits/E1/listings/ar$", 200, {}),
            ("GET", r"^/edits/E1/details$", 200, {"defaultLanguage": "ar"}),
            ("DELETE", r"^/edits/E1/listings/ar/phoneScreenshots$", 200, {}),
            ("POST", r"^/edits/E1/listings/ar/(icon|featureGraphic|phoneScreenshots)\?uploadType=media$", 200, {}),
            ("POST", r"^/edits/E1:commit$", 200, {"id": "E1"}),
        ])
        items = pr.store_images()
        r = pr.listing(p, {"ar": {"language": "ar", "title": "t", "shortDescription": "s", "fullDescription": "f"}}, items)
        paths = [f"{m} {x}" for m, x in g.methods()]
        self.assertFalse(any("bundles" in x or "tracks" in x for x in paths), "لا حزمةَ ولا مسار")
        self.assertLess(paths.index("DELETE /edits/E1/listings/ar/phoneScreenshots"),
                        paths.index("POST /edits/E1/listings/ar/phoneScreenshots"), "اللقطاتُ تُمحى قبل رفعها")
        self.assertEqual(len(items), len(r["images"]))
        self.assertEqual(("ar", "sent"), (r["images_lang"], r["review"]))


class EnglishShotsTest(unittest.TestCase):
    """الشعار والغلاف لكل لغة، ولقطات الواجهة الإنجليزية إلى صفحتها وحدها."""

    AR = {"language": "ar", "title": "t", "shortDescription": "s", "fullDescription": "f"}
    EN = {"language": "en-US", "title": "t", "shortDescription": "s", "fullDescription": "f"}

    def routes(self, en_listing=200):
        return EDIT + [
            ("PUT", r"^/edits/E1/listings/ar$", 200, {}),
            ("PUT", r"^/edits/E1/listings/en-US$", en_listing, {"error": "x"}),
            ("GET", r"^/edits/E1/details$", 200, {"defaultLanguage": "ar"}),
            ("DELETE", r"^/edits/E1/listings/(ar|en-US)/phoneScreenshots$", 200, {}),
            ("POST", r"^/edits/E1/listings/ar/(icon|featureGraphic|phoneScreenshots)\?uploadType=media$", 200, {}),
            ("POST", r"^/edits/E1/listings/en-US/(icon|featureGraphic|phoneScreenshots)\?uploadType=media$", 200, {}),
            ("POST", r"^/edits/E1:commit$", 200, {"id": "E1"}),
        ]

    def test_committed_english_shots_meet_play_rules(self):
        loc = pr.store_images_localized()
        supported, _ = pr.load_listings(pr.LISTINGS)
        self.assertEqual(set(supported), set(loc))
        self.assertEqual(8, len(loc["en-US"]))
        self.assertEqual({"icon", "featureGraphic", "phoneScreenshots"}, {k for k, _ in loc["en-US"]})
        ar = [f.name for k, f in pr.store_images() if k == "phoneScreenshots"]
        self.assertEqual(ar, [f.name for k, f in loc["en-US"] if k == "phoneScreenshots"], "لكلّ لقطةٍ عربيةٍ مقابلُها بالاسم والترتيب")
        for k, f in loc["en-US"]:
            if k != "phoneScreenshots":
                continue
            head = f.read_bytes()[:26]
            self.assertEqual((1080, 1920, 2), (int.from_bytes(head[16:20], "big"),
                                               int.from_bytes(head[20:24], "big"), head[25]), f.name)

    def test_alpha_or_missing_english_folder(self):
        import shutil
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            shutil.copytree(pr.STORE_ASSETS, base, dirs_exist_ok=True)
            shot = base / "screenshots_en/01-reference.png"
            b = bytearray(shot.read_bytes()); b[25] = 6; shot.write_bytes(bytes(b))
            with self.assertRaises(SystemExit):
                pr.store_images_localized(base)
            shutil.rmtree(base / "screenshots_en")
            loc = pr.store_images_localized(base)
            self.assertEqual({"icon", "featureGraphic"}, {k for k, _ in loc["en-US"]}, "بلا مجلّد تُحفظ اللقطات القائمة")

    def test_listing_puts_english_shots_on_en_us_after_deleting_them(self):
        p, g = play(self.routes())
        items, loc = pr.store_images(), pr.store_images_localized()
        r = pr.listing(p, {"ar": self.AR, "en-US": self.EN}, items, loc)
        paths = [f"{m} {x}" for m, x in g.methods()]
        en_posts = [x for x in paths if x.startswith("POST /edits/E1/listings/en-US/")]
        self.assertEqual(["POST /edits/E1/listings/en-US/icon", "POST /edits/E1/listings/en-US/featureGraphic"]
                         + ["POST /edits/E1/listings/en-US/phoneScreenshots"] * 6, en_posts)
        self.assertLess(paths.index("DELETE /edits/E1/listings/en-US/phoneScreenshots"),
                        paths.index("POST /edits/E1/listings/en-US/phoneScreenshots"), "تُمحى قبل رفعها")
        self.assertLess(paths.index("PUT /edits/E1/listings/en-US"),
                        paths.index("DELETE /edits/E1/listings/en-US/phoneScreenshots"), "النصُّ قبل الصور")
        for kind in ("icon", "featureGraphic"):
            self.assertEqual(2, sum(x.endswith(f"/{kind}") for x in paths), f"{kind} لكل صفحة مقبولة")
        uploaded = [c[2] for c in g.calls if c[0] == "POST" and "/en-US/phoneScreenshots" in c[1]]
        self.assertEqual([f.read_bytes() for k, f in loc["en-US"] if k == "phoneScreenshots"], uploaded, "اللقطاتُ الإنجليزيةُ نفسُها بترتيبها")
        self.assertEqual(len(items) + 8, len(r["images"]))
        self.assertEqual(("ar", "sent"), (r["images_lang"], r["review"]))

    def test_upload_carries_english_shots_too(self):
        aab = b"PK-fake-bundle"
        p, g = play(self.routes() + [
            ("POST", r"^/edits/E1/bundles\?uploadType=media$", 200, {"versionCode": 2, "sha256": pr.sha256(aab)}),
            ("PUT", r"^/edits/E1/tracks/alpha$", 200, {}),
        ])
        r = pr.upload(p, aab, "alpha", "draft", {"ar": self.AR, "en-US": self.EN},
                      images=pr.store_images(), localized=pr.store_images_localized())
        self.assertEqual(6, sum(x.startswith("en-US/phoneScreenshots:") for x in r["images"]))

    def test_rejected_english_listing_skips_its_shots_not_the_edit(self):
        p, g = play(self.routes(en_listing=400))
        r = pr.listing(p, {"ar": self.AR, "en-US": self.EN}, pr.store_images(), pr.store_images_localized())
        self.assertFalse(any("/en-US/phoneScreenshots" in x for _, x in g.methods()), "لا صفحةَ تحملها")
        self.assertEqual("sent", r["review"])
        self.assertEqual(1, len(r["listings_failed"]))


class AllLocaleBrandingTest(unittest.TestCase):
    """رفع الهوية لكل لغة مقبولة مع حفظ لقطات الصفحات التي لا يطلب تحديثها."""

    def test_every_supported_listing_receives_both_assets(self):
        listings, _ = pr.load_listings(pr.LISTINGS)
        p, g = play(EDIT + [
            ("PUT", r"^/edits/E1/listings/[^/]+$", 200, {}),
            ("GET", r"^/edits/E1/details$", 200, {"defaultLanguage": "ar"}),
            ("DELETE", r"^/edits/E1/listings/(ar|en-US)/phoneScreenshots$", 200, {}),
            ("POST", r"^/edits/E1/listings/[^/]+/(icon|featureGraphic|phoneScreenshots)\?uploadType=media$", 200, {}),
            ("POST", r"^/edits/E1:commit$", 200, {"id": "E1"}),
        ])
        result = pr.listing(p, listings, pr.store_images(), pr.store_images_localized())
        for lang in listings:
            for kind in ("icon", "featureGraphic"):
                self.assertEqual(1, g.methods().count(("POST", f"/edits/E1/listings/{lang}/{kind}")))
        self.assertEqual(19, len(listings))
        self.assertEqual(2 * len(listings) + 12, len(result["images"]))
        self.assertEqual({"ar", "en-US"}, {path.split("/")[4] for method, path in g.methods()
                         if method == "DELETE" and path.endswith("/phoneScreenshots")},
                         "تبقى لقطات بقية الصفحات القائمة محفوظة")
        self.assertFalse(any(lang in path.split("/") for _, path in g.methods() for lang in ("ha", "so", "uz")))

    def test_rejected_locale_receives_no_image_requests(self):
        listings, _ = pr.load_listings(pr.LISTINGS)
        p, g = play(EDIT + [
            ("PUT", r"^/edits/E1/listings/fr-FR$", 400, {"error": "rejected"}),
            ("PUT", r"^/edits/E1/listings/[^/]+$", 200, {}),
            ("GET", r"^/edits/E1/details$", 200, {"defaultLanguage": "ar"}),
            ("DELETE", r"^/edits/E1/listings/(ar|en-US)/phoneScreenshots$", 200, {}),
            ("POST", r"^/edits/E1/listings/[^/]+/(icon|featureGraphic|phoneScreenshots)\?uploadType=media$", 200, {}),
            ("POST", r"^/edits/E1:commit$", 200, {"id": "E1"}),
        ])
        result = pr.listing(p, listings, pr.store_images(), pr.store_images_localized())
        self.assertEqual("sent", result["review"])
        self.assertEqual(1, len(result["listings_failed"]))
        self.assertFalse(any(method != "PUT" and "/fr-FR/" in path for method, path in g.methods()))


class UnsupportedListingLangTest(unittest.TestCase):
    def test_play_unsupported_languages_are_skipped_with_reason(self):
        import tempfile
        from pathlib import Path
        full = {"title": "t", "shortDescription": "s", "fullDescription": "f"}
        with tempfile.TemporaryDirectory() as d:
            for lang in ("ar", "ha", "so", "uz"):
                (Path(d) / f"{lang}.json").write_text(json.dumps(full), encoding="utf-8")
            ok, skipped = pr.load_listings(Path(d))
        self.assertEqual(["ar"], list(ok))
        self.assertEqual(3, len(skipped))


class ServiceAccountTest(unittest.TestCase):
    def test_foreign_token_uri_is_refused_and_secret_never_echoed(self):
        acc = {"client_email": "a@b", "private_key": "SECRET-KEY", "token_uri": "https://evil.example/token"}
        with self.assertRaises(RuntimeError) as cm:
            pr.parse_service_account(json.dumps(acc))
        self.assertNotIn("SECRET-KEY", str(cm.exception))

    def test_base64_secret_is_accepted(self):
        import base64
        acc = {"client_email": "a@b", "private_key": "k", "token_uri": "https://oauth2.googleapis.com/token"}
        self.assertEqual(acc, pr.parse_service_account(base64.b64encode(json.dumps(acc).encode()).decode()))

    def test_standard_and_urlsafe_base64_with_plus_slash_and_wrapping(self):
        import base64
        # مفتاحٌ خاصٌّ حقيقيّ يُنتج «+» و«/» في base64 القياسية؛ والقديمُ كان يرفضهما
        acc = {"client_email": "a@b", "private_key": "-----BEGIN\n>>>???~~~\n", "token_uri": "https://oauth2.googleapis.com/token"}
        std = base64.b64encode(json.dumps(acc).encode()).decode()
        self.assertTrue("+" in std or "/" in std)
        wrapped = "\n".join(std[i:i + 76] for i in range(0, len(std), 76))
        for raw in (std, base64.urlsafe_b64encode(json.dumps(acc).encode()).decode(), wrapped,
                    "\ufeff" + json.dumps(acc), '"' + std + '"'):
            self.assertEqual(acc, pr.parse_service_account(raw))

    def test_invalid_secret_is_diagnosed_without_echo(self):
        with self.assertRaises(RuntimeError) as cm:
            pr.parse_service_account(json.dumps({"type": "service_account", "private_key": "SECRET-KEY"}))
        msg = str(cm.exception)
        self.assertIn("client_email", msg)
        self.assertNotIn("SECRET-KEY", msg)


class ReleaseWorkflowTest(unittest.TestCase):
    wf = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")

    def test_steps_in_order_and_secret_name_unchanged(self):
        order = ["play_release.py preflight", "play_release.py datasafety submit", "./gradlew :app:bundleRelease",
                 "play_release.py upload", "play_release.py verify", "play_release.py products"]
        # «play_release.py products» مرّتان: خطوةُ products_only قبل البناء، وخطوةُ ما بعد الرفع — والترتيبُ للأخيرة
        pos = [self.wf.rindex(k) if k.endswith("products") else self.wf.index(k) for k in order]
        self.assertEqual(sorted(pos), pos, "الإقرارُ قبل البناء والرفع، والمنتجاتُ بعد الرفع")
        self.assertNotIn("uses: r0adkll/upload-google-play", self.wf, "الرفعُ وصفحاتُ المتجر في edit واحد بأداتنا")
        self.assertEqual({"PLAY_SERVICE_ACCOUNT_JSON", "UPLOAD_KEYSTORE_B64", "UPLOAD_KEYSTORE_PASSWORD",
                          "UPLOAD_KEY_ALIAS", "UPLOAD_KEY_PASSWORD"}, set(re.findall(r"secrets\.(\w+)", self.wf)),
                         "لا سرَّ جديداً")

    def test_products_failure_does_not_drop_the_upload(self):
        step = self.wf[self.wf.rindex("play_release.py products") - 600:self.wf.rindex("play_release.py products")]
        self.assertIn("continue-on-error: true", step)

    def test_runner_and_ceiling_unchanged(self):
        self.assertIn("runs-on: ubuntu-latest", self.wf)
        self.assertIn("timeout-minutes: 20", self.wf)


if __name__ == "__main__":
    unittest.main()


class ReleaseNotesTest(unittest.TestCase):
    """ملاحظاتُ الإصدار من ملفّات اللغات؛ والفارغُ أو الأطولُ من 500 حرف يُرفض ولا يُقصّ."""

    def test_committed_notes_are_valid_and_long_notes_are_refused(self):
        import tempfile
        from pathlib import Path
        notes = pr.release_notes()
        self.assertEqual({"ar", "en-US"}, {n["language"] for n in notes})
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "ar.txt").write_text("x" * 501, encoding="utf-8")
            with self.assertRaises(SystemExit):
                pr.release_notes(Path(t))


class ProductsOnlyTest(unittest.TestCase):
    """`"products_only": true` في ops/release-request.json: شوطُ دقيقةٍ يشغّل `products` وحده بلا بناءٍ ولا حزمة."""

    wf = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")

    def test_request_mode_decision(self):
        self.assertEqual({"PRODUCTS_ONLY": "true", "UPLOAD": "false"},
                         pr.request_mode({"track": "alpha", "status": "draft", "upload": True, "products_only": True}))
        self.assertEqual({"PRODUCTS_ONLY": "false"}, pr.request_mode({"track": "alpha", "upload": True}),
                         "غيابُه = لا شيء يتغيّر، وUPLOAD يبقى لخطوة الحسم")
        self.assertEqual({"PRODUCTS_ONLY": "false"}, pr.request_mode({"listing_only": True, "products_only": False}))
        with self.assertRaises(SystemExit):
            pr.request_mode({"listing_only": True, "products_only": True})
        with self.assertRaises(SystemExit):
            pr.request_mode({"products_only": "true"})

    def test_request_cli_prints_env_lines_without_network(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "req.json"
            f.write_text('{"track": "alpha", "status": "draft", "upload": true, "products_only": true}', encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(0, pr.main(["request", "--file", str(f)]))
        self.assertEqual(["PRODUCTS_ONLY=true", "UPLOAD=false"], out.getvalue().split())

    def test_committed_request_file_is_valid(self):
        pr.request_mode(json.loads((ROOT / "ops/release-request.json").read_text(encoding="utf-8")))

    def test_products_command_touches_no_bundle_track_or_commit(self):
        import os
        from unittest import mock
        g = FakeGoogle(ProductsTest().details() + [
            ("GET", r"^/subscriptions/fiqhlab_pro$", 200, SUB_EXISTING),
            ("GET", r"/offers/trial-7d$", 200, {"state": "ACTIVE"}),
            ("GET", r"^/oneTimeProducts/fiqhlab_founders_lifetime$", 200,
             {"purchaseOptions": [{"purchaseOptionId": "lifetime", "state": "ACTIVE"}]})])
        with tempfile.TemporaryDirectory() as d:
            s = Path(d) / "summary.md"
            with mock.patch.object(pr, "_play", lambda: pr.Play("t", send=g)), \
                    mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(s)}):
                rc = pr.main(["products"])
            text = s.read_text(encoding="utf-8")
        self.assertEqual(0, rc)
        self.assertIn("### منتجاتُ Play", text)
        paths = [p for _, p in g.methods()]
        self.assertFalse(any("bundles" in p or "tracks" in p or ":commit" in p or "listings" in p for p in paths),
                         "لا حزمةَ ولا مسارَ ولا صفحةَ متجر ولا commit")

    def test_workflow_runs_products_alone_and_skips_the_build(self):
        wf = self.wf
        decide = wf.index("play_release.py request --file ops/release-request.json")
        self.assertLess(wf.index("- name: حسمُ طلب الإصدار"), decide, "بعد الحسم فيعلو ما كتبه")
        self.assertLess(decide, wf.index("-p 'test_play_release.py'"))
        start = wf.index("- name: منتجاتُ الاشتراك وحدها")
        step = wf[start:wf.index("- name:", start + 10)]
        self.assertIn("if: env.PRODUCTS_ONLY == 'true'", step)
        self.assertIn("play_release.py products", step)
        self.assertNotIn("continue-on-error", step, "غرضُ الشوط الوحيد: فشلُه أحمر")
        self.assertLess(wf.index("-p 'test_play_release.py'"), start, "اختباراتُ الأداة قبل نداء Google")
        # كلُّ ما يُبنى أو يُحزم يُتخطّى: ما بوّبه listing_only يبوّبه products_only أيضاً
        self.assertNotIn("if: env.LISTING_ONLY != 'true'\n", wf)
        self.assertEqual(8, wf.count("if: env.LISTING_ONLY != 'true' && env.PRODUCTS_ONLY != 'true'"))  # السبعُ + فحصُ الحزمة (16 ك.ب والأذونات)
        for key in ("play_release.py preflight", "play_release.py datasafety submit", "play_release.py upload",
                    "play_release.py verify"):
            head = wf[:wf.index(key)]
            self.assertIn("env.UPLOAD == 'true'", head[head.rindex("- name:"):], f"{key} مبوَّبٌ بـUPLOAD")
