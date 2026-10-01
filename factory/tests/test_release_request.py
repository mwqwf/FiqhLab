"""حسمُ طلب الإصدار (`scripts/release_request.py`): حاجزُ الإنتاج على زناد الدفع (2026-10-01).

زنادُ push على `ops/release-request.json` تملكه كلُّ جلسةٍ آليّة؛ فلا يُقبل منه `production` إلا بتأكيدٍ
صريحٍ بالرقم `"confirm": "production:<versionCode>"`. و`workflow_dispatch` فعلٌ بشريّ فيبقى كما هو.
"""
import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("release_request", ROOT / "scripts/release_request.py")
rr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rr)

import sys  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_actions_policy import active_events  # noqa: E402


class ResolveTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.req = d / "release-request.json"
        self.gradle = d / "build.gradle.kts"
        self.gradle.write_text("android {\n    defaultConfig {\n        versionCode = 7\n    }\n}\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def push(self, **req):
        self.req.write_text(json.dumps(req), encoding="utf-8")
        return rr.resolve("push", {}, self.req, self.gradle)

    def dispatch(self, event="workflow_dispatch", **env):
        return rr.resolve(event, env, self.req, self.gradle)

    # ── الإنتاج من push ──
    def test_push_production_completed_without_confirm_is_refused(self):
        with self.assertRaises(rr.Refused) as c:
            self.push(track="production", status="completed", upload=True)
        self.assertIn("production:7", c.exception.msg)
        self.assertIn("رُفض", c.exception.msg)

    def test_push_production_draft_without_confirm_is_refused_too(self):
        with self.assertRaises(rr.Refused):
            self.push(track="production", status="draft")

    def test_push_production_with_wrong_version_is_refused(self):
        for bad in ("production:6", "production:8", "production", "production:7 ", "PRODUCTION:7", 7, True):
            with self.subTest(confirm=bad), self.assertRaises(rr.Refused):
                self.push(track="production", status="completed", confirm=bad)

    def test_push_production_with_matching_confirm_is_accepted(self):
        d = self.push(track="production", status="completed", upload=True, confirm="production:7")
        self.assertEqual({"track": "production", "status": "completed", "upload": True, "listing_only": False}, d)

    def test_repository_dispatch_production_needs_confirm(self):
        with self.assertRaises(rr.Refused):
            self.dispatch("repository_dispatch", IN_TRACK="production", IN_STATUS="completed", IN_UPLOAD="true")
        d = self.dispatch("repository_dispatch", IN_TRACK="production", IN_STATUS="completed",
                          IN_UPLOAD="true", IN_CONFIRM="production:7")
        self.assertEqual("production", d["track"])

    # ── workflow_dispatch كما هو ──
    def test_workflow_dispatch_production_is_accepted_without_confirm(self):
        d = self.dispatch(IN_TRACK="production", IN_STATUS="completed", IN_UPLOAD="true")
        self.assertEqual({"track": "production", "status": "completed", "upload": True, "listing_only": False}, d)

    def test_workflow_dispatch_upload_false(self):
        d = self.dispatch(IN_TRACK="internal", IN_STATUS="draft", IN_UPLOAD="false")
        self.assertFalse(d["upload"])

    # ── ما سوى الإنتاج لا يتغيّر ──
    def test_push_alpha_unchanged(self):
        d = self.push(track="alpha", status="completed", upload=True)
        self.assertEqual({"track": "alpha", "status": "completed", "upload": True, "listing_only": False}, d)
        d = self.push(track="alpha", status="draft", upload=False)
        self.assertFalse(d["upload"])

    def test_push_defaults(self):
        d = self.push()
        self.assertEqual({"track": "internal", "status": "draft", "upload": True, "listing_only": False}, d)

    def test_listing_only_still_works_and_disables_upload(self):
        d = self.push(track="alpha", status="draft", upload=True, listing_only=True)
        self.assertEqual({"track": "alpha", "status": "draft", "upload": False, "listing_only": True}, d)

    def test_allowed_values_do_not_widen(self):
        for req in ({"track": "qa"}, {"track": "Production"}, {"status": "inProgress"}, {"status": "halted"}):
            with self.subTest(req=req), self.assertRaises(rr.Refused):
                self.push(**req)
        with self.assertRaises(rr.Refused):
            self.dispatch(IN_TRACK="qa", IN_STATUS="draft", IN_UPLOAD="true")

    def test_env_lines_format(self):
        out = rr.env_lines({"track": "alpha", "status": "draft", "upload": False, "listing_only": True})
        self.assertEqual("TRACK=alpha\nRELEASE_STATUS=draft\nUPLOAD=false\nLISTING_ONLY=true\n", out)

    # ── على ملفّات المستودع الحقيقية ──
    def test_version_code_agrees_with_play_release(self):
        spec = importlib.util.spec_from_file_location("play_release", ROOT / "scripts/play_release.py")
        pr = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pr)
        self.assertEqual(pr.version_code(), rr.version_code())

    def test_committed_request_resolves(self):
        """الطلبُ المودَع اليوم يُحسم بلا رفض (وإلا سقط الشوطُ عند أوّل دفع)."""
        d = rr.resolve("push", {}, rr.REQUEST, rr.GRADLE)
        self.assertIn(d["track"], rr.TRACKS)


class WorkflowWiringTest(unittest.TestCase):
    TEXT = (ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")

    def test_step_calls_the_tested_script_not_inline_python(self):
        step = self.TEXT[self.TEXT.index("- name: حسمُ طلب الإصدار"):self.TEXT.index("- uses: actions/setup-python")]
        self.assertIn('python3 scripts/release_request.py >> "$GITHUB_ENV"', step)
        self.assertNotIn("<<'PY'", step, "لا بايثون مضمّنَ يتجاوز الحاجز")
        self.assertIn("IN_CONFIRM: ${{ github.event.client_payload.confirm", step)

    def test_resolution_is_the_first_step_before_any_build(self):
        steps = re.findall(r"(?m)^      - (?:name|uses): (.+)$", self.TEXT)
        self.assertEqual("actions/checkout@v7", steps[0])
        self.assertEqual("حسمُ طلب الإصدار", steps[1])

    def test_d093_trigger_unchanged(self):
        self.assertEqual({"workflow_dispatch", "repository_dispatch", "push"}, active_events(self.TEXT))
        self.assertRegex(self.TEXT, r"(?m)^  push:\n    branches: \[main\]\n    paths: \['ops/release-request\.json'\]$")
        self.assertEqual(1, self.TEXT.count("\n  push:\n"), "لا زنادَ دفعٍ ثانٍ")


if __name__ == "__main__":
    unittest.main()
