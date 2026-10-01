#!/usr/bin/env python3
"""🔑 حسمُ طلب الإصدار لشوط `release.yml` — بايثون القياسيّة وحدها، بلا شبكة.

يطبع أسطرَ `TRACK` و`RELEASE_STATUS` و`UPLOAD` و`LISTING_ONLY` لتُلحق بـ`$GITHUB_ENV`:
  push                 من `ops/release-request.json` ({"track","status","upload","listing_only","confirm"})
  repository_dispatch  من `client_payload` (عبر IN_TRACK/IN_STATUS/IN_CONFIRM)
  workflow_dispatch    من مدخلات واجهة GitHub (IN_TRACK/IN_STATUS/IN_UPLOAD)

⛔ حاجزُ الإنتاج (2026-10-01): زنادُ الدفع تملكه كلُّ جلسةٍ آليّة، فلا يُقبل منه `track=production`
إلا بحقلٍ صريح `"confirm": "production:<versionCode>"` يطابق versionCode الحاليّ في `app/build.gradle.kts`
(والأمرُ نفسه لـ`repository_dispatch`). و`workflow_dispatch` فعلٌ بشريّ من الواجهة فيبقى كما هو.
الرفضُ يُسقط الشوط في أوّل خطوة، قبل أيّ بناء.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUEST = ROOT / "ops/release-request.json"
GRADLE = ROOT / "app/build.gradle.kts"

TRACKS = ("internal", "alpha", "beta", "production")
STATUSES = ("draft", "completed")
# الأحداثُ التي لا يطلقها إنسانٌ من الواجهة: يلزمها التأكيدُ للإنتاج
MACHINE_EVENTS = ("push", "repository_dispatch")


class Refused(SystemExit):
    """رفضٌ برسالةٍ عربية ورمز خروج 1."""

    def __init__(self, msg: str):
        super().__init__(msg)
        self.msg = msg


def version_code(gradle: Path = GRADLE) -> int:
    m = re.search(r"(?m)^\s*versionCode\s*=\s*(\d+)\s*$", gradle.read_text(encoding="utf-8"))
    if not m:
        raise Refused(f"⛔ لا versionCode في {gradle}")
    return int(m.group(1))


def resolve(event: str, env: dict, request: Path = REQUEST, gradle: Path = GRADLE) -> dict:
    """يعيد {track, status, upload, listing_only} أو يرفع Refused."""
    listing_only = False
    if event == "push":
        try:
            r = json.loads(request.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            raise Refused(f"⛔ تعذّرت قراءةُ {request.name}: {e}")
        if not isinstance(r, dict):
            raise Refused(f"⛔ {request.name} ليس كائنَ JSON")
        track, status = r.get("track", "internal"), r.get("status", "draft")
        upload = bool(r.get("upload", True))
        # listing_only: صفحةُ المتجر وصورُها وحدها، بلا بناءٍ ولا حزمةٍ ولا مسار
        listing_only = bool(r.get("listing_only", False))
        upload = upload and not listing_only
        confirm = r.get("confirm")
    else:
        track = env.get("IN_TRACK") or "internal"
        status = env.get("IN_STATUS") or "draft"
        upload = env.get("IN_UPLOAD") == "true"
        confirm = env.get("IN_CONFIRM") or None

    if track not in TRACKS:
        raise Refused(f"⛔ مسارٌ غيرُ مسموح: {track!r} — المسموح {', '.join(TRACKS)}")
    if status not in STATUSES:
        raise Refused(f"⛔ حالةٌ غيرُ مسموحة: {status!r} — المسموح {', '.join(STATUSES)}")

    if track == "production" and event in MACHINE_EVENTS:
        vc = version_code(gradle)
        want = f"production:{vc}"
        if confirm != want:
            got = "غائب" if confirm is None else repr(confirm)
            raise Refused(
                f"⛔ رُفض النشرُ إلى الإنتاج من حدث {event}: حقلُ التأكيد {got}، والمطلوب "
                f'"confirm": "{want}" مطابقاً versionCode الحاليّ في app/build.gradle.kts. '
                "النشرُ إلى الإنتاج قرارُ المالك: من واجهة GitHub (workflow_dispatch) أو بتأكيدٍ صريحٍ بالرقم."
            )

    return {"track": track, "status": status, "upload": upload, "listing_only": listing_only}


def env_lines(d: dict) -> str:
    b = lambda x: "true" if x else "false"  # noqa: E731
    return (f"TRACK={d['track']}\nRELEASE_STATUS={d['status']}\n"
            f"UPLOAD={b(d['upload'])}\nLISTING_ONLY={b(d['listing_only'])}\n")


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
    try:
        d = resolve(os.environ.get("EVENT", ""), dict(os.environ))
    except Refused as e:
        print(e.msg, file=sys.stderr)
        summ = os.environ.get("GITHUB_STEP_SUMMARY")
        if summ:
            with open(summ, "a", encoding="utf-8") as f:
                f.write(e.msg + "\n")
        return 1
    sys.stdout.write(env_lines(d))
    return 0


if __name__ == "__main__":
    sys.exit(main())
