#!/usr/bin/env python3
"""☁️ أداةُ Google Play لشوط الإصدار (D-129) — بايثون القياسيّة وحدها، و`openssl` لتوقيع JWT.

الأوامر (كلُّها تقرأ حسابَ الخدمة من متغيّر البيئة `PLAY_SERVICE_ACCOUNT_JSON` ولا تطبعه):
  datasafety build|check            توليدُ `ops/play/data_safety.csv` من القالب وبصمتِه، أو التحقّقُ منهما (بلا شبكة)
  datasafety submit --receipt-dir   POST applications/{pkg}/dataSafety؛ إيصالٌ عند 200/204 وإلا خروجٌ بخطأ
  preflight --track                 قبل البناء: هل versionCode مرفوعٌ من قبل؟ (edit يُحذف)
  upload --aab --track --status     edit واحد: الحزمة ← المسار ← صفحاتُ المتجر وصورُها ← commit
  listing                           edit واحد بلا حزمة: صفحاتُ المتجر وصورُها (الأيقونة والغلاف واللقطات،
                                    ولقطاتُ en-US من store_assets/screenshots_en إن وُجد) ← commit
  products                          الاشتراك وخطّتاه وعرضُ التجربة ومنتجُ المؤسسين: قراءةٌ ثم إنشاءُ الغائب وحده
  verify --track                    edit جديد ← tracks.get ← طباعةُ versionCode والحالة ← حذفُ edit
  request [--file]                  حسمُ `products_only` من ops/release-request.json سطورَ KEY=VALUE لـ$GITHUB_ENV (بلا شبكة)

المرجعُ الرسميّ للمسارات: وثيقةُ الاكتشاف `https://androidpublisher.googleapis.com/$discovery/rest?version=v3`
(المراجعة 20260930). ⛔ لا يُطبع رمزٌ ولا مفتاح، ولا تُكتب الأسرارُ إلى قرص إلا مؤقّتاً لتوقيع JWT ثم تُمحى.
"""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "com.ali.fiqhlab"
HOST = "https://androidpublisher.googleapis.com"
API = HOST + "/androidpublisher/v3/applications/"
UPLOAD_API = HOST + "/upload/androidpublisher/v3/applications/"
SCOPE = "https://www.googleapis.com/auth/androidpublisher"

PLAY_DIR = ROOT / "ops/play"
TEMPLATE = PLAY_DIR / "data_safety_template.csv"
DATA_SAFETY = PLAY_DIR / "data_safety.csv"
DATA_SAFETY_SHA = PLAY_DIR / "data_safety.csv.sha256"
PRODUCTS = PLAY_DIR / "products.json"
LISTINGS = PLAY_DIR / "listings"
STORE_ASSETS = ROOT / "store_assets"
WHATSNEW = PLAY_DIR / "whatsnew"   # ملاحظاتُ الإصدار: <رمز اللغة>.txt (≤500 حرف)
GRADLE = ROOT / "app/build.gradle.kts"

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001 — بيئةٌ بلا reconfigure
        pass


# ───────────────────────────── النقل والاعتماد ─────────────────────────────

class PlayError(RuntimeError):
    """ردٌّ غيرُ ناجح من Google، بنصّه (مقصوصاً) — بلا ترويسات الطلب ولا الرمز."""

    def __init__(self, status: int, body: str, what: str):
        self.status, self.body, self.what = status, body, what
        super().__init__(f"{what}: HTTP {status} — {body[:1500]}")


class MerchantRequired(PlayError):
    """إنشاءُ المنتجات يتطلّب حسابَ تاجرٍ مفعّلاً (ملفّ دفعات) في Play Console."""


MERCHANT_RE = re.compile(r"merchant|payments? profile|payment setup|monetiz\w* (?:is )?not (?:set ?up|enabled)",
                         re.IGNORECASE)


def urllib_send(method: str, url: str, body: bytes | None, headers: dict) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=600) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()


def parse_service_account(raw: str) -> dict:
    """السرُّ JSON خامٌ أو base64 منه (قياسيٌّ أو آمنٌ للروابط)؛ ولا يُقبل عنوانُ رمزٍ غيرُ Google."""
    raw = (raw or "").strip().lstrip("\ufeff").strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "'\"" and not raw.startswith('{"'):
        raw = raw[1:-1].strip()  # سرٌّ لُصق بعلامتي اقتباس
    if not raw:
        raise RuntimeError("PLAY_SERVICE_ACCOUNT_JSON فارغ")
    seen = []
    for cand in (raw, _b64(raw)):
        try:
            acc = json.loads(cand) if cand else None
        except json.JSONDecodeError:
            continue
        if isinstance(acc, dict) and {"client_email", "private_key", "token_uri"} <= acc.keys():
            if acc["token_uri"] != "https://oauth2.googleapis.com/token":
                raise RuntimeError("عنوانُ الرمز في حساب الخدمة غيرُ عنوان Google")
            return acc
        if isinstance(acc, dict):
            seen = sorted(acc.keys())
    # تشخيصٌ بلا قيمة: الطولُ وأوّلُ حرفٍ ونجاحُ الفكّ وأسماءُ المفاتيح وحدها
    why = (f"الطول {len(raw)} · يبدأ بـ«{raw[0]}» · base64 {'يُفكّ' if _b64(raw) else 'لا يُفكّ'}"
           + (f" · مفاتيحه {seen} (يلزم client_email وprivate_key وtoken_uri)" if seen else " · ليس JSON كائناً"))
    raise RuntimeError(f"PLAY_SERVICE_ACCOUNT_JSON ليس حسابَ خدمةٍ صالحاً ({why})")


def _b64(raw: str) -> str:
    """يفكّ الأبجديتين: القياسية (+/) كما يُخرجها base64 وConvert، والآمنة للروابط (-_)."""
    body = "".join(raw.split())
    body += "=" * (-len(body) % 4)
    for alt in (None, b"-_"):
        try:
            return base64.b64decode(body, altchars=alt, validate=True).decode("utf-8")
        except (ValueError, UnicodeDecodeError):
            continue
    return ""


def access_token(env=os.environ) -> str:
    acc = parse_service_account(env.get("PLAY_SERVICE_ACCOUNT_JSON", ""))
    enc = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=")  # noqa: E731
    now = int(time.time())
    unsigned = enc(json.dumps({"alg": "RS256", "typ": "JWT"}).encode()) + b"." + enc(json.dumps({
        "iss": acc["client_email"], "scope": SCOPE, "aud": acc["token_uri"], "iat": now, "exp": now + 3600,
    }).encode())
    with tempfile.TemporaryDirectory() as tmp:
        key = Path(tmp) / "k.pem"
        key.touch(mode=0o600)
        key.write_text(acc["private_key"], encoding="utf-8")
        sig = subprocess.run(["openssl", "dgst", "-sha256", "-sign", str(key)],
                             input=unsigned, capture_output=True, check=True).stdout
    body = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                                   "assertion": (unsigned + b"." + enc(sig)).decode()}).encode()
    status, raw = urllib_send("POST", acc["token_uri"], body, {"Content-Type": "application/x-www-form-urlencoded"})
    if status != 200:
        raise PlayError(status, raw.decode("utf-8", "replace"), "رمزُ OAuth")
    return json.loads(raw)["access_token"]


class Play:
    """عميلٌ رقيق: `send` يُحقن في الاختبارات فلا شبكة."""

    def __init__(self, token: str, send=urllib_send, package: str = PACKAGE):
        self.token, self.send, self.package = token, send, package

    def call(self, method: str, path: str, payload=None, params: dict | None = None, *,
             raw: bytes | None = None, upload: bool = False, ok=(200, 204), what: str = "",
             content_type: str = "application/octet-stream") -> tuple[int, dict]:
        base = UPLOAD_API if upload else API
        url = base + self.package + ("/" + path if path else "")
        if params:
            url += "?" + urllib.parse.urlencode(params)
        headers = {"Authorization": "Bearer " + self.token, "Accept": "application/json"}
        body = raw
        if raw is not None:
            headers["Content-Type"] = content_type
        elif payload is not None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json; charset=utf-8"
        elif method in ("POST", "PUT", "PATCH"):
            body = b""
        status, data = self.send(method, url, body, headers)
        text = data.decode("utf-8", "replace") if data else ""
        if status not in ok:
            cls = MerchantRequired if MERCHANT_RE.search(text) else PlayError
            raise cls(status, text, what or f"{method} {path}")
        try:
            return status, (json.loads(text) if text.strip() else {})
        except json.JSONDecodeError:
            return status, {"_raw": text[:500]}

    # ― edits ―
    def edit_insert(self) -> str:
        return self.call("POST", "edits", {}, what="edits.insert")[1]["id"]

    def edit_delete(self, edit: str) -> None:
        try:
            self.call("DELETE", f"edits/{edit}", what="edits.delete")
        except PlayError as e:  # حذفُ edit غيرِ ملتزم لا يُسقط ما قبله
            print(f"⚠️ لم يُحذف edit التحقّق: {e}")


# ───────────────────────────── أدوات عامّة ─────────────────────────────

def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def version_code(gradle: Path = GRADLE) -> int:
    m = re.search(r"(?m)^\s*versionCode\s*=\s*(\d+)\s*$", gradle.read_text(encoding="utf-8"))
    if not m:
        raise RuntimeError(f"لا versionCode في {gradle}")
    return int(m.group(1))


def run_url(env=os.environ) -> str:
    if env.get("GITHUB_RUN_ID") and env.get("GITHUB_REPOSITORY"):
        return f"{env.get('GITHUB_SERVER_URL', 'https://github.com')}/{env['GITHUB_REPOSITORY']}/actions/runs/{env['GITHUB_RUN_ID']}"
    return "local"


def summary(lines: list[str], env=os.environ) -> None:
    """يُطبع، ويُلحق بخلاصة الشوط إن وُجدت."""
    text = "\n".join(lines)
    print(text)
    path = env.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(text + "\n")


# ───────────────────────────── ١) أمان البيانات ─────────────────────────────
# السلوكُ المقيس للإصدار (docs/PLAY_COMPLIANCE.md §١ و§٣، وتدقيق Play 2026-09-30 الملاحظات 4 و5 و9 و43):
#  • التطبيقُ نفسُه لا يجمع شيئاً: التفضيلاتُ والتقدّمُ والبلاغاتُ في SharedPreferences خاصّ ولا تغادر الجهاز.
#  • البلاغاتُ والنسخةُ الاحتياطيّة تخرج بيد المستخدم عبر ACTION_SEND إلى وجهةٍ يختارها هو ⇒ ليست «جمعاً».
#  • تحديثُ الحزم GET لملفّاتٍ عامّة من GitHub بلا بياناتٍ عن المستخدم.
#  • ⚠️ مكتبةُ Play Billing 8 ترسل إلى Google سجلّاتِ تشخيص (BillingLogger عبر datatransport/CCT، ومعها
#    ACCESS_NETWORK_STATE في البيان المدموج) تلقائياً بلا مفتاح تعطيل ⇒ تُعلَن: «أداء التطبيق ← التشخيص»،
#    مجموعةً لا مشاركة، إلزاميّةً لا اختياريّة (لا تُعدّ التشخيصاتُ التلقائيّة اختياريّة)، مشفّرةً في النقل (HTTPS).
#    والغرضُ: وظيفةُ التطبيق والتحليلات (إفصاحٌ أوسع احتياطاً، لأن إرشاد SDK Index للمكتبة لم يُقرأ — محجوب).
#  • الحذف: لا آليّة لدينا لأن السجلّات عند Google لا عندنا ⇒ DATA_DELETION_NO، ولا رابطَ حذف.
#  • لا حساب ⇒ PSL_ACM_NONE، ولا رابطَ حذف حساب.

DS_TOP = {
    "PSL_DATA_COLLECTION_COLLECTS_PERSONAL_DATA": "true",
    "PSL_DATA_COLLECTION_ENCRYPTED_IN_TRANSIT": "true",
    "PSL_ACM_SPECIFY": "",
    "PSL_ACCOUNT_DELETION_URL": "",
    "PSL_DATA_DELETION_URL": "",
    "PSL_INDEPENDENTLY_VALIDATED": "false",
    "PSL_HAS_OUTSIDE_APP_ACCOUNTS": "false",
    "PSL_OUTSIDE_APP_ACCOUNT_TYPE_SPECIFY": "",
}
DS_CHOICES = {
    "PSL_SUPPORTED_ACCOUNT_CREATION_METHODS": "PSL_ACM_NONE",
    "PSL_SUPPORT_DATA_DELETION_BY_USER": "DATA_DELETION_NO",
}
DS_TYPES = {"PSL_PERFORMANCE_DIAGNOSTICS": ["PSL_APP_FUNCTIONALITY", "PSL_ANALYTICS"]}
DS_REQUIRED_TYPES = {"PSL_PERFORMANCE_DIAGNOSTICS"}
Q, RID, VAL = "Question ID (machine readable)", "Response ID (machine readable)", "Response value"


def build_data_safety(template_text: str) -> str:
    """يملأ قالب Google بالإجابات أعلاه، ويحفظ بايتات القالب (الترويسة، CRLF، بلا سطرٍ أخير)."""
    rows = list(csv.DictReader(io.StringIO(template_text, newline="")))
    if not rows or not {Q, RID, VAL} <= rows[0].keys():
        raise ValueError("ترويسةُ قالب أمان البيانات غيرُ معروفة")
    cols = list(rows[0].keys())
    groups = {r[Q] for r in rows if r[Q].startswith("PSL_DATA_TYPES_")}
    for dtype in DS_TYPES:
        if not any(r[Q].startswith("PSL_DATA_TYPES_") and r[RID] == dtype for r in rows):
            raise ValueError(f"نوعُ البيانات {dtype} غائبٌ عن القالب")
    for r in rows:
        q, rid = r[Q], r[RID]
        if q in DS_TOP:
            r[VAL] = DS_TOP[q]
        elif q in DS_CHOICES:
            r[VAL] = "true" if rid == DS_CHOICES[q] else "false"
        elif q in groups:
            r[VAL] = "true" if rid in DS_TYPES else "false"
        elif q.startswith("PSL_DATA_USAGE_RESPONSES:"):
            _, dtype, sub = q.split(":", 2)
            if dtype not in DS_TYPES:
                r[VAL] = ""  # نوعٌ غيرُ مجموع ⇒ أسئلتُه بلا جواب (كما يصدّرها Play)
            elif sub == "PSL_DATA_USAGE_COLLECTION_AND_SHARING":
                r[VAL] = "true" if rid == "PSL_DATA_USAGE_ONLY_COLLECTED" else "false"
            elif sub == "PSL_DATA_USAGE_EPHEMERAL":
                r[VAL] = "false"
            elif sub == "DATA_USAGE_USER_CONTROL":
                want = ("PSL_DATA_USAGE_USER_CONTROL_REQUIRED" if dtype in DS_REQUIRED_TYPES
                        else "PSL_DATA_USAGE_USER_CONTROL_OPTIONAL")
                r[VAL] = "true" if rid == want else "false"
            elif sub == "DATA_USAGE_COLLECTION_PURPOSE":
                r[VAL] = "true" if rid in DS_TYPES[dtype] else "false"
            elif sub == "DATA_USAGE_SHARING_PURPOSE":
                r[VAL] = "false"
            else:
                raise ValueError(f"سؤالُ استعمالٍ غيرُ معروف: {q}")
        else:
            r[VAL] = ""  # العائلات · شارة المراجعة · أنواع الحسابات الخارجية: بلا جواب عمداً
    _validate_data_safety(rows)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\r\n")
    w.writeheader()
    w.writerows(rows)
    text = buf.getvalue()
    return text[:-2] if text.endswith("\r\n") else text


def _validate_data_safety(rows: list[dict]) -> None:
    for r in rows:
        if r["Answer requirement"] == "REQUIRED" and r[VAL] == "":
            raise ValueError(f"سؤالٌ إلزاميٌّ بلا جواب: {r[Q]}")
    single: dict[str, list[str]] = {}
    for r in rows:
        if r["Answer requirement"] == "SINGLE_CHOICE" and r[VAL] != "":
            single.setdefault(r[Q], []).append(r[VAL])
    for q, vals in single.items():
        if vals.count("true") != 1:
            raise ValueError(f"سؤالُ اختيارٍ واحد بغير جوابٍ واحد: {q}")


def data_safety_check() -> str:
    """CSV المودَع = توليدُ القالب، وبصمتُه = الملفّ. يُعيد البصمة."""
    want = build_data_safety(TEMPLATE.read_bytes().decode("utf-8"))
    have = DATA_SAFETY.read_bytes()
    if have != want.encode("utf-8"):
        raise SystemExit("⛔ ops/play/data_safety.csv لا يطابق توليدَ القالب — شغّل: python scripts/play_release.py datasafety build")
    digest = sha256(have)
    recorded = DATA_SAFETY_SHA.read_text(encoding="utf-8").split()[0]
    if recorded != digest:
        raise SystemExit("⛔ بصمةُ data_safety.csv المسجَّلة لا تطابق الملفّ")
    return digest


def data_safety_build() -> str:
    text = build_data_safety(TEMPLATE.read_bytes().decode("utf-8")).encode("utf-8")
    DATA_SAFETY.write_bytes(text)
    digest = sha256(text)
    DATA_SAFETY_SHA.write_text(f"{digest}  data_safety.csv\n", encoding="utf-8")
    return digest


def submit_data_safety(play: Play, csv_bytes: bytes, receipt_dir: Path, vc: int, env=os.environ) -> dict:
    """يرسل الإقرار؛ الإيصالُ لا يُكتب إلا عند 200/204، والإيصالُ القديم يُمحى قبل المحاولة."""
    receipt_dir.mkdir(parents=True, exist_ok=True)
    latest = receipt_dir / "data_safety_latest.json"
    latest.unlink(missing_ok=True)
    digest = sha256(csv_bytes)
    try:
        status, _ = play.call("POST", "dataSafety", {"safetyLabels": csv_bytes.decode("utf-8")},
                              what="applications.dataSafety")
    except PlayError as e:
        hint = {400: "نموذجٌ غيرُ صالح (راجع القالب والإجابات)", 401: "اعتمادٌ مرفوض",
                403: "حسابُ الخدمة بلا صلاحيةٍ على التطبيق"}.get(e.status, "ردٌّ غيرُ متوقّع")
        raise SystemExit(f"⛔ رفضت Google إقرار أمان البيانات — {hint}: HTTP {e.status} {e.body[:800]}") from None
    receipt = {
        "method": "applications.dataSafety",
        "package": play.package,
        "http_status": status,
        "submitted_at_utc": utc_now(),
        "csv_sha256": digest,
        "version_code": vc,
        "run_url": run_url(env),
    }
    text = json.dumps(receipt, ensure_ascii=False, indent=2) + "\n"
    stamp = receipt["submitted_at_utc"].replace(":", "").replace("-", "")
    (receipt_dir / f"data_safety_{stamp}_vc{vc}.json").write_text(text, encoding="utf-8")
    latest.write_text(text, encoding="utf-8")
    return receipt


# ───────────────────────────── ٢) فحصٌ قبل البناء ─────────────────────────────

def preflight(play: Play, track: str, vc: int) -> dict:
    edit = play.edit_insert()
    try:
        _, bl = play.call("GET", f"edits/{edit}/bundles", what="edits.bundles.list")
        used = sorted(int(b["versionCode"]) for b in bl.get("bundles", []) if "versionCode" in b)
        _, tr = play.call("GET", f"edits/{edit}/tracks/{track}", ok=(200, 404), what="edits.tracks.get")
    finally:
        play.edit_delete(edit)
    if vc in used:
        raise SystemExit(f"⛔ versionCode {vc} مرفوعٌ من قبل (المرفوع: {used}) — ارفعه في app/build.gradle.kts قبل الشوط")
    return {"used_version_codes": used, "track": tr.get("releases", [])}


# ───────────────────────────── ٣) صفحاتُ المتجر ─────────────────────────────

LISTING_LIMITS = {"title": 30, "shortDescription": 80, "fullDescription": 4000}
LANG_RE = re.compile(r"^[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$")
# لغاتٌ يردّها Play بـ400 «The requested language is not currently supported» (قِيس في الشوط 36838986903).
# التطبيقُ يبقى مترجماً إليها؛ وصفحةُ المتجر تقع على اللغة الافتراضية.
PLAY_UNSUPPORTED_LANGS = frozenset({"ha", "so", "uz"})


def load_listings(folder: Path) -> tuple[dict[str, dict], list[str]]:
    """يُقبل الملفّ التامّ وحده: الحقولُ الثلاثة نصوصٌ غيرُ فارغة ضمن حدود Play. ويُعاد سببُ كلّ مرفوض."""
    ok: dict[str, dict] = {}
    skipped: list[str] = []
    if not folder.is_dir():
        return ok, skipped
    for path in sorted(folder.glob("*.json")):
        lang = path.stem
        if not LANG_RE.match(lang):
            skipped.append(f"{path.name}: اسمُ الملفّ ليس رمزَ لغةٍ BCP-47")
            continue
        if lang.split("-")[0] in PLAY_UNSUPPORTED_LANGS:
            skipped.append(f"{path.name}: لغةٌ لا يدعمها Play في صفحات المتجر")
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            skipped.append(f"{path.name}: JSON غيرُ صالح ({e.__class__.__name__})")
            continue
        bad = []
        for field, limit in LISTING_LIMITS.items():
            v = data.get(field) if isinstance(data, dict) else None
            if not isinstance(v, str) or not v.strip():
                bad.append(f"{field} غائب")
            elif len(v) > limit:
                bad.append(f"{field} {len(v)}>{limit}")
        if bad:
            skipped.append(f"{path.name}: " + "، ".join(bad))
            continue
        ok[lang] = {"language": lang, **{f: data[f] for f in LISTING_LIMITS}}
    return ok, skipped


# ───────────────────────────── ٤) الرفع في edit واحد ─────────────────────────────

def release_notes(base: Path = WHATSNEW) -> list[dict]:
    """ملاحظاتُ الإصدار من ملفّات اللغات؛ والملفُّ الفارغ أو الأطول من 500 حرف يُرفض لا يُقصّ."""
    out = []
    for f in sorted(base.glob("*.txt")) if base.exists() else []:
        text = f.read_text(encoding="utf-8").strip()
        if not text or len(text) > 500:
            raise SystemExit(f"⛔ ملاحظاتُ الإصدار {f.name}: فارغة أو أطول من 500 حرف ({len(text)})")
        out.append({"language": f.stem, "text": text})
    return out


def _image_faults(items: list[tuple[str, Path]], shots: int | None) -> list[str]:
    """شروطُ Play: أيقونةٌ 512 بقناة شفافية (32-bit)، وغلافٌ 1024×500 ولقطاتٌ بلا شفافية (24-bit) ونسبةٍ ≤ 2:1."""
    bad = []
    for kind, f in items:
        if not f.is_file():
            bad.append(f"{f.name}: غائب")
            continue
        head = f.read_bytes()[:26]
        if head[:8] != b"\x89PNG\r\n\x1a\n":
            bad.append(f"{f.name}: ليس PNG")
            continue
        w, h = int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
        alpha = head[25] in (4, 6)
        if kind == "icon" and ((w, h) != (512, 512) or not alpha):
            bad.append(f"{f.name}: الأيقونة 512×512 بشفافية")
        elif kind == "featureGraphic" and ((w, h) != (1024, 500) or alpha):
            bad.append(f"{f.name}: الغلاف 1024×500 بلا شفافية")
        elif kind == "phoneScreenshots" and (alpha or max(w, h) > 2 * min(w, h) or min(w, h) < 320):
            bad.append(f"{f.name}: اللقطة بلا شفافية ونسبةٍ ≤ 2:1")
    if shots is not None and not 2 <= shots <= 8:
        bad.append(f"اللقطات {shots} (يلزم 2–8)")
    return bad


def store_images(base: Path = STORE_ASSETS) -> list[tuple[str, Path]]:
    """صورُ اللغة الافتراضية: الأيقونةُ والغلافُ واللقطاتُ العربية. والمخالفُ يُوقف قبل أيّ نداء."""
    shots = sorted((base / "screenshots").glob("*.png"))
    items = [("icon", base / "icon_512_rgba.png"), ("featureGraphic", base / "feature_1024x500.png")]
    items += [("phoneScreenshots", f) for f in shots]
    bad = _image_faults(items, len(shots))
    if bad:
        raise SystemExit("⛔ صورُ المتجر لا تطابق شروط Play: " + " · ".join(bad))
    return items


# لقطاتٌ مترجمةٌ لصفحة لغةٍ بعينها: <لغة Play> ← مجلّدُها في store_assets. وبلا مجلّدٍ تقع اللغةُ على الافتراضية.
LOCALIZED_SHOTS = {"en-US": "screenshots_en"}


def store_images_localized(base: Path = STORE_ASSETS,
                           listings_dir: Path = LISTINGS) -> dict[str, list[tuple[str, Path]]]:
    """الشعار والغلاف بلا كتابة لكل لغة مدعومة، مع اللقطات المترجمة حيث توجد."""
    listings, _ = load_listings(listings_dir)
    branding = [("icon", base / "icon_512_rgba.png"),
                ("featureGraphic", base / "feature_1024x500.png")]
    bad = _image_faults(branding, None) if listings else []
    out = {lang: list(branding) for lang in listings}
    for lang, folder in LOCALIZED_SHOTS.items():
        if not (base / folder).is_dir():
            continue
        shots = sorted((base / folder).glob("*.png"))
        items = [("phoneScreenshots", f) for f in shots]
        bad += [f"{folder}/{x}" for x in _image_faults(items, len(shots))]
        if lang in out:
            out[lang].extend(items)
    if bad:
        raise SystemExit("⛔ أصولُ اللغات لا تطابق شروط Play: " + " · ".join(bad))
    return out


def put_images(play: Play, edit: str, items: list[tuple[str, Path]],
               localized: dict[str, list[tuple[str, Path]]] | None = None) -> tuple[str, list[str]]:
    """أصول اللغة الافتراضية ثم أصول كل صفحة مقبولة؛ تُستبدل اللقطات إن كانت ضمن الطلب فقط."""
    _, det = play.call("GET", f"edits/{edit}/details", what="edits.details.get")
    lang = det.get("defaultLanguage") or "ar"
    done = []
    plan = [(lang, items)] + [(l, x) for l, x in (localized or {}).items() if l != lang]
    for target, group in plan:
        if any(kind == "phoneScreenshots" for kind, _ in group):
            play.call("DELETE", f"edits/{edit}/listings/{target}/phoneScreenshots",
                      what=f"edits.images.deleteall {target}")
        for kind, f in group:
            play.call("POST", f"edits/{edit}/listings/{target}/{kind}", raw=f.read_bytes(), upload=True,
                      params={"uploadType": "media"}, content_type="image/png",
                      what=f"edits.images.upload {target} {kind}")
            done.append(f"{kind}:{f.name}" if target == lang else f"{target}/{kind}:{f.name}")
    return lang, done


def _put_listings(play: Play, edit: str, listings: dict[str, dict]) -> tuple[list[str], list[str]]:
    done, failed = [], []
    for lang, body in listings.items():
        try:
            play.call("PUT", f"edits/{edit}/listings/{lang}", body, what=f"edits.listings.update {lang}")
            done.append(lang)
        except PlayError as e:
            failed.append(f"{lang}: HTTP {e.status} {e.body[:200]}")
    return done, failed


def _with_listing(localized: dict | None, done: list[str]) -> dict:
    """لقطاتُ لغةٍ رفضت Google نصَّ صفحتها لا تُرفع: لا صفحةَ تحملها فيسقط الـedit كلُّه بـ404."""
    return {l: x for l, x in (localized or {}).items() if l in done}


def _commit(play: Play, edit: str) -> str:
    try:
        play.call("POST", f"edits/{edit}:commit", what="edits.commit")
        return "sent"
    except PlayError as e:
        # تطبيقٌ جديد بإقراراتٍ ناقصة في Console: يُلتزم بلا إرسالٍ للمراجعة بدل إسقاط كلّ شيء
        if e.status == 400 and "changesNotSentForReview" in e.body:
            play.call("POST", f"edits/{edit}:commit", params={"changesNotSentForReview": "true"},
                      what="edits.commit (changesNotSentForReview)")
            return "not_sent"
        raise


def listing(play: Play, listings: dict[str, dict], items: list[tuple[str, Path]],
            localized: dict[str, list[tuple[str, Path]]] | None = None) -> dict:
    """صفحةُ المتجر وصورُها وحدها في edit واحد، بلا حزمةٍ ولا مسار: لا يمسّ إصداراً ينتظر الطرح."""
    edit = play.edit_insert()
    committed = False
    try:
        done, failed = _put_listings(play, edit, listings)
        lang, images = put_images(play, edit, items, _with_listing(localized, done))
        review = _commit(play, edit)
        committed = True
        return {"listings": done, "listings_failed": failed, "images_lang": lang, "images": images, "review": review}
    finally:
        if not committed:
            play.edit_delete(edit)


def upload(play: Play, aab: bytes, track: str, status: str, listings: dict[str, dict],
           notes: list[dict] | None = None, images: list[tuple[str, Path]] | None = None,
           localized: dict[str, list[tuple[str, Path]]] | None = None) -> dict:
    edit = play.edit_insert()
    committed = False
    try:
        _, bundle = play.call("POST", f"edits/{edit}/bundles", raw=aab, upload=True,
                              params={"uploadType": "media"}, what="edits.bundles.upload")
        vc = int(bundle["versionCode"])
        if bundle.get("sha256") and bundle["sha256"] != sha256(aab):
            raise SystemExit("⛔ بصمةُ الحزمة عند Google لا تطابق الملفّ المرفوع")
        play.call("PUT", f"edits/{edit}/tracks/{track}",
                  {"track": track, "releases": [dict({"versionCodes": [str(vc)], "status": status},
                                                    **({"releaseNotes": notes} if notes else {}))]},
                  what="edits.tracks.update")
        done, failed = _put_listings(play, edit, listings)
        img = put_images(play, edit, images, _with_listing(localized, done))[1] if images else []
        review = _commit(play, edit)
        committed = True
        return {"version_code": vc, "track": track, "status": status, "listings": done,
                "listings_failed": failed, "images": img, "review": review, "aab_sha256": sha256(aab)}
    finally:
        if not committed:
            play.edit_delete(edit)


# ───────────────────────────── ٥) التحقّق بعد الرفع ─────────────────────────────

def verify(play: Play, track: str, vc: int | None = None) -> dict:
    edit = play.edit_insert()
    try:
        _, tr = play.call("GET", f"edits/{edit}/tracks/{track}", what="edits.tracks.get")
    finally:
        play.edit_delete(edit)
    releases = [{"versionCodes": [int(c) for c in r.get("versionCodes", [])], "status": r.get("status"),
                 "name": r.get("name")} for r in tr.get("releases", [])]
    found = vc is None or any(vc in r["versionCodes"] for r in releases)
    return {"track": track, "releases": releases, "found": found}


# ───────────────────────────── ٦) المنتجات ─────────────────────────────

def _money(usd: str) -> dict:
    units, _, frac = usd.partition(".")
    return {"currencyCode": "USD", "units": units, "nanos": int((frac + "000000000")[:9])}


def app_ready(cfg: dict, root: Path = ROOT) -> list[str]:
    """ما يمنع تفعيلَ الخطط: معرّفاتٌ لا تطابق الشيفرة، أو مسارُ شراءٍ لم يُصلَح. الفارغُ = جاهز."""
    why = []
    billing = (root / "app/src/main/kotlin/app/fiqhlab/Billing.kt").read_text(encoding="utf-8")
    const = dict(re.findall(r'const val (\w+) = "([^"]+)"', billing))
    sub = cfg["subscription"]
    if const.get("PRODUCT_SUB") != sub["productId"]:
        why.append("PRODUCT_SUB في Billing.kt ≠ products.json")
    if const.get("PRODUCT_LIFETIME") != cfg["oneTime"]["productId"]:
        why.append("PRODUCT_LIFETIME في Billing.kt ≠ products.json")
    if {const.get("BASE_MONTHLY"), const.get("BASE_YEARLY")} != {b["basePlanId"] for b in sub["basePlans"]}:
        why.append("معرّفا الخطّتين في Billing.kt ≠ products.json")
    if "manageUrl" not in billing:
        why.append("لا رابطَ لإدارة الاشتراك")
    pro = root / "app/src/main/kotlin/app/fiqhlab/ProScreen.kt"
    if "findActivity()" not in pro.read_text(encoding="utf-8"):
        why.append("زرُّ الشراء لا يصل النشاط (تدقيق Play، الملاحظة 3)")
    strings = (root / "app/src/main/res/values/strings.xml").read_text(encoding="utf-8")
    if sub.get("trial") and 'name="pro_trial_terms"' not in strings:
        why.append("لا إفصاحَ لشرط التجربة المجانية بجوار الشراء")
    return why


def _listing_list(listings: dict, default_lang: str, *, benefits: bool) -> list[dict]:
    langs = dict(listings)
    if default_lang and default_lang not in langs:
        prefix = default_lang.split("-")[0]
        src = next((l for l in langs if l.split("-")[0] == prefix), None)
        if src is None:
            raise SystemExit(f"⛔ لغةُ التطبيق الافتراضيّة {default_lang} بلا نصٍّ في products.json")
        langs[default_lang] = langs[src]
    out = []
    for lang, t in langs.items():
        item = {"languageCode": lang, "title": t["title"], "description": t["description"]}
        if benefits and t.get("benefits"):
            item["benefits"] = t["benefits"][:4]
        out.append(item)
    return out


def ensure_products(play: Play, cfg: dict, ready_reasons: list[str]) -> list[str]:
    """يقرأ ثم يُنشئ الغائبَ وحده؛ لا يعدّل موجوداً ولا يحذف. ويفعّل المسوّدات إن كان التطبيق جاهزاً."""
    log: list[str] = []
    pkg = play.package
    edit = play.edit_insert()
    try:
        _, details = play.call("GET", f"edits/{edit}/details", what="edits.details.get")
    finally:
        play.edit_delete(edit)
    default_lang = details.get("defaultLanguage", "")
    log.append(f"لغةُ التطبيق الافتراضيّة: {default_lang or '؟'}")

    prices: dict[str, dict] = {}

    def convert(usd: str) -> dict:
        if usd not in prices:
            _, r = play.call("POST", "pricing:convertRegionPrices", {"price": _money(usd)},
                             what=f"convertRegionPrices {usd}$")
            prices[usd] = r
        return prices[usd]

    # ― الاشتراك ―
    sub = cfg["subscription"]
    sid = sub["productId"]
    status, existing = play.call("GET", f"subscriptions/{sid}", ok=(200, 404), what="subscriptions.get")
    if status == 200:
        log.append(f"✓ الاشتراك {sid} موجود — لا يُعاد إنشاؤه")
        subscription = existing
        have = {b.get("basePlanId") for b in existing.get("basePlans", [])}
        missing = [b["basePlanId"] for b in sub["basePlans"] if b["basePlanId"] not in have]
        if missing:
            log.append(f"⚠️ خططٌ غائبةٌ عن الاشتراك الموجود: {missing} (لا تعديلَ آليّ لموجود)")
    else:
        plans, version = [], None
        for b in sub["basePlans"]:
            conv = convert(b["usd"])
            version = conv.get("regionVersion", {}).get("version") or version
            other = conv.get("convertedOtherRegionsPrice", {})
            plans.append({
                "basePlanId": b["basePlanId"],
                "autoRenewingBasePlanType": {"billingPeriodDuration": b["billingPeriod"]},
                "regionalConfigs": [{"regionCode": rc, "newSubscriberAvailability": True, "price": p["price"]}
                                    for rc, p in sorted(conv.get("convertedRegionPrices", {}).items())],
                "otherRegionsConfig": {"usdPrice": other.get("usdPrice"), "eurPrice": other.get("eurPrice"),
                                       "newSubscriberAvailability": True},
            })
        if not version:
            raise SystemExit("⛔ لم تُرجع convertRegionPrices نسخةَ المناطق")
        body = {"packageName": pkg, "productId": sid, "basePlans": plans,
                "listings": _listing_list(sub["listings"], default_lang, benefits=True)}
        _, subscription = play.call("POST", "subscriptions", body,
                                    params={"productId": sid, "regionsVersion.version": version},
                                    what="subscriptions.create")
        log.append(f"＋ أُنشئ الاشتراك {sid} بخطّتين ({', '.join(b['basePlanId'] for b in sub['basePlans'])}) — مسوّدة")

    # ― عرضُ التجربة المجانية ―
    trial = sub.get("trial")
    plan_regions = {b.get("basePlanId"): [c["regionCode"] for c in b.get("regionalConfigs", [])]
                    for b in subscription.get("basePlans", [])}
    offers_ok: list[str] = []
    if trial:
        for bp in trial["basePlans"]:
            if bp not in plan_regions:
                continue
            path = f"subscriptions/{sid}/basePlans/{bp}/offers/{trial['offerId']}"
            st, _ = play.call("GET", path, ok=(200, 404), what="offers.get")
            if st == 200:
                log.append(f"✓ عرضُ التجربة {trial['offerId']} على {bp} موجود")
            else:
                regions = plan_regions[bp]
                version = convert(next(b["usd"] for b in sub["basePlans"] if b["basePlanId"] == bp)) \
                    .get("regionVersion", {}).get("version")
                body = {
                    "packageName": pkg, "productId": sid, "basePlanId": bp, "offerId": trial["offerId"],
                    "phases": [{"recurrenceCount": 1, "duration": trial["duration"],
                                "regionalConfigs": [{"regionCode": r, "free": {}} for r in regions],
                                "otherRegionsConfig": {"free": {}}}],
                    "regionalConfigs": [{"regionCode": r, "newSubscriberAvailability": True} for r in regions],
                    "otherRegionsConfig": {"otherRegionsNewSubscriberAvailability": True},
                    "targeting": {"acquisitionRule": {"scope": {"thisSubscription": {}}}},
                }
                play.call("POST", f"subscriptions/{sid}/basePlans/{bp}/offers", body,
                          params={"offerId": trial["offerId"], "regionsVersion.version": version},
                          what="offers.create")
                log.append(f"＋ أُنشئ عرضُ التجربة {trial['duration']} على {bp} — مسوّدة")
            offers_ok.append(bp)

    # ― منتجُ المؤسسين ―
    one = cfg["oneTime"]
    oid = one["productId"]
    st, product = play.call("GET", f"oneTimeProducts/{oid}", ok=(200, 404), what="onetimeproducts.get")
    legacy = False
    if st == 200:
        log.append(f"✓ المنتج {oid} موجود — لا يُعاد إنشاؤه")
    else:
        conv = convert(one["usd"])
        other = conv.get("convertedOtherRegionsPrice", {})
        body = {
            "packageName": pkg, "productId": oid,
            "listings": _listing_list(one["listings"], default_lang, benefits=False),
            "purchaseOptions": [{
                "purchaseOptionId": one["purchaseOptionId"],
                "buyOption": {"legacyCompatible": True},  # يقرؤه oneTimePurchaseOfferDetails في Billing.kt
                "regionalPricingAndAvailabilityConfigs": [
                    {"regionCode": rc, "price": p["price"], "availability": "AVAILABLE"}
                    for rc, p in sorted(conv.get("convertedRegionPrices", {}).items())],
                "newRegionsConfig": {"usdPrice": other.get("usdPrice"), "eurPrice": other.get("eurPrice"),
                                     "availability": "AVAILABLE"},
            }],
        }
        try:
            _, product = play.call("PATCH", f"onetimeproducts/{oid}", body, params={
                "allowMissing": "true", "updateMask": "listings,purchaseOptions",
                "regionsVersion.version": conv.get("regionVersion", {}).get("version", "")},
                what="onetimeproducts.patch")
            log.append(f"＋ أُنشئ المنتج {oid} ({one['usd']}$) — مسوّدة")
        except MerchantRequired:
            raise
        except PlayError as e:
            if e.status != 404:
                raise
            # الواجهةُ الجديدة غيرُ متاحةٍ للحساب ⇒ الواجهةُ القديمة
            legacy_body = {
                "packageName": pkg, "sku": oid, "status": "active" if not ready_reasons and cfg.get("activate") else "inactive",
                "purchaseType": "managedUser", "defaultLanguage": default_lang or "ar",
                "defaultPrice": {"priceMicros": str(int(round(float(one["usd"]) * 1_000_000))), "currency": "USD"},
                "listings": {l["languageCode"]: {"title": l["title"], "description": l["description"]}
                             for l in _listing_list(one["listings"], default_lang, benefits=False)},
            }
            play.call("POST", "inappproducts", legacy_body, params={"autoConvertMissingPrices": "true"},
                      what="inappproducts.insert")
            legacy = True
            log.append(f"＋ أُنشئ المنتج {oid} بالواجهة القديمة inappproducts (onetimeproducts ردّت 404)")

    # ― التفعيل ―
    if not cfg.get("activate"):
        log.append("⏸ التفعيلُ مطفأٌ في products.json — تبقى مسوّدات")
        return log
    if ready_reasons:
        log.append("⏸ لم تُفعَّل الخطط — التطبيق غيرُ جاهز: " + "؛ ".join(ready_reasons))
        return log
    _, subscription = play.call("GET", f"subscriptions/{sid}", what="subscriptions.get")
    for b in subscription.get("basePlans", []):
        bp = b.get("basePlanId")
        if b.get("state") in ("DRAFT", "INACTIVE"):
            play.call("POST", f"subscriptions/{sid}/basePlans/{bp}:activate",
                      {"packageName": pkg, "productId": sid, "basePlanId": bp}, what="basePlans.activate")
            log.append(f"▶ فُعّلت الخطّة {bp}")
    if trial:
        for bp in offers_ok:
            path = f"subscriptions/{sid}/basePlans/{bp}/offers/{trial['offerId']}"
            _, offer = play.call("GET", path, what="offers.get")
            if offer.get("state") in ("DRAFT", "INACTIVE"):
                play.call("POST", path + ":activate", {"packageName": pkg, "productId": sid, "basePlanId": bp,
                                                       "offerId": trial["offerId"]}, what="offers.activate")
                log.append(f"▶ فُعّل عرضُ التجربة على {bp}")
    if not legacy:
        _, product = play.call("GET", f"oneTimeProducts/{oid}", what="onetimeproducts.get")
        for opt in product.get("purchaseOptions", []):
            if opt.get("state") in ("DRAFT", "INACTIVE"):
                play.call("POST", f"oneTimeProducts/{oid}/purchaseOptions:batchUpdateStates", {"requests": [
                    {"activatePurchaseOptionRequest": {"packageName": pkg, "productId": oid,
                                                       "purchaseOptionId": opt["purchaseOptionId"]}}]},
                          what="purchaseOptions.batchUpdateStates")
                log.append(f"▶ فُعّل خيارُ الشراء {opt['purchaseOptionId']} للمنتج {oid}")
    return log


def request_mode(req: dict) -> dict[str, str]:
    """`"products_only": true` في `ops/release-request.json`: شوطُ دقيقةٍ يُنشئ المنتجاتِ ويفعّلها وحدها.

    يضبط `PRODUCTS_ONLY` ويُطفئ `UPLOAD` (فلا فحصَ قبل البناء ولا إقرارَ ولا بناءَ ولا حزمةَ ولا مسار)،
    ويُكتب بعد خطوة «حسمُ طلب الإصدار» فيعلو ما كتبته. ⛔ ومع `listing_only` معاً تناقضٌ يُرفض لا يُخمَّن.
    """
    po = req.get("products_only", False)
    if not isinstance(po, bool):
        raise SystemExit(f"⛔ products_only يجب أن يكون true أو false لا {po!r}")
    if po and req.get("listing_only"):
        raise SystemExit("⛔ listing_only وproducts_only معاً: شوطٌ واحدٌ لغرضٍ واحد")
    out = {"PRODUCTS_ONLY": "true" if po else "false"}
    if po:
        out["UPLOAD"] = "false"
    return out


# ───────────────────────────── سطرُ الأوامر ─────────────────────────────

def _play() -> Play:
    return Play(access_token())


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    ds = sp.add_parser("datasafety")
    ds.add_argument("action", choices=["build", "check", "submit"])
    ds.add_argument("--receipt-dir", type=Path, default=PLAY_DIR / "receipts")
    pf = sp.add_parser("preflight")
    pf.add_argument("--track", required=True)
    up = sp.add_parser("upload")
    up.add_argument("--aab", type=Path, required=True)
    up.add_argument("--track", required=True)
    up.add_argument("--status", required=True, choices=["draft", "completed", "inProgress", "halted"])
    up.add_argument("--listings-dir", type=Path, default=LISTINGS)
    ls = sp.add_parser("listing")
    ls.add_argument("--listings-dir", type=Path, default=LISTINGS)
    pr = sp.add_parser("products")
    pr.add_argument("--config", type=Path, default=PRODUCTS)
    vf = sp.add_parser("verify")
    vf.add_argument("--track", required=True)
    rq = sp.add_parser("request")
    rq.add_argument("--file", type=Path, default=ROOT / "ops/release-request.json")
    a = ap.parse_args(argv)

    if a.cmd == "request":
        # سطورُ KEY=VALUE لـ$GITHUB_ENV (بلا شبكة ولا سرّ)
        for k, v in request_mode(json.loads(a.file.read_text(encoding="utf-8"))).items():
            print(f"{k}={v}")
        return 0

    if a.cmd == "datasafety":
        if a.action == "build":
            print("✓ data_safety.csv sha256:", data_safety_build())
            return 0
        digest = data_safety_check()
        if a.action == "check":
            print("✓ data_safety.csv يطابق القالب والإجابات · sha256:", digest)
            return 0
        r = submit_data_safety(_play(), DATA_SAFETY.read_bytes(), a.receipt_dir, version_code())
        summary(["### إقرار أمان البيانات ✓", "```json", json.dumps(r, ensure_ascii=False, indent=2), "```"])
        return 0
    if a.cmd == "preflight":
        vc = version_code()
        r = preflight(_play(), a.track, vc)
        summary([f"### فحصُ ما قبل البناء ✓ — versionCode {vc} غيرُ مستعمل",
                 f"- المرفوعُ من قبل: {r['used_version_codes'] or 'لا شيء'}",
                 f"- مسار {a.track} الآن: {json.dumps(r['track'], ensure_ascii=False)}"])
        return 0
    if a.cmd == "upload":
        listings, skipped = load_listings(a.listings_dir)
        r = upload(_play(), a.aab.read_bytes(), a.track, a.status, listings, release_notes(), store_images(),
                   store_images_localized(listings_dir=a.listings_dir))
        lines = [f"### الرفعُ إلى Play ✓ — versionCode {r['version_code']} على {r['track']} ({r['status']})",
                 f"- المراجعة: {'أُرسلت' if r['review'] == 'sent' else '⚠️ لم تُرسل (changesNotSentForReview) — إقراراتُ Console ناقصة'}",
                 f"- sha256 الحزمة: `{r['aab_sha256']}`",
                 f"- صفحاتُ المتجر المرفوعة ({len(r['listings'])}): {', '.join(r['listings']) or 'لا شيء'}"]
        lines.append(f"- الصور ({len(r['images'])}): {', '.join(r['images']) or 'لا شيء'}")
        lines += [f"- ⚠️ لم تُرفع (ناقصة): {s}" for s in skipped]
        lines += [f"- ⚠️ رفضتها Google: {s}" for s in r["listings_failed"]]
        summary(lines)
        return 0
    if a.cmd == "listing":
        listings, skipped = load_listings(a.listings_dir)
        r = listing(_play(), listings, store_images(), store_images_localized(listings_dir=a.listings_dir))
        lines = ["### صفحةُ المتجر وصورُها ✓ (بلا حزمة)",
                 f"- المراجعة: {'أُرسلت' if r['review'] == 'sent' else '⚠️ لم تُرسل (changesNotSentForReview)'}",
                 f"- النصوص ({len(r['listings'])}): {', '.join(r['listings'])}",
                 f"- الصور إلى {r['images_lang']} ({len(r['images'])}): {', '.join(r['images'])}"]
        lines += [f"- ⚠️ لم تُرفع (ناقصة): {s}" for s in skipped]
        lines += [f"- ⚠️ رفضتها Google: {s}" for s in r["listings_failed"]]
        summary(lines)
        return 0
    if a.cmd == "products":
        cfg = json.loads(a.config.read_text(encoding="utf-8"))
        try:
            log = ensure_products(_play(), cfg, app_ready(cfg))
        except MerchantRequired as e:
            summary(["### منتجاتُ Play ⛔ تتطلّب حسابَ تاجرٍ مفعّلاً",
                     "Play Console ← الإعداد ← ملفّ الدفعات: يُربط حسابُ تاجر ثم يُعاد الشوط أو هذه الخطوة.",
                     f"نصُّ Google: HTTP {e.status} {e.body[:400]}"])
            return 3
        except PlayError as e:
            summary([f"### منتجاتُ Play ⛔ {e.what}: HTTP {e.status}", e.body[:800]])
            return 1
        summary(["### منتجاتُ Play"] + [f"- {x}" for x in log])
        return 0
    if a.cmd == "verify":
        vc = version_code()
        r = verify(_play(), a.track, vc)
        lines = [f"### التحقّقُ من مسار {a.track} (edit جديد حُذف بعد القراءة)"]
        lines += [f"- versionCodes {x['versionCodes']} · الحالة {x['status']} · {x['name'] or ''}" for x in r["releases"]]
        if not r["found"]:
            lines.append(f"⛔ versionCode {vc} غيرُ ظاهرٍ في المسار")
        summary(lines)
        return 0 if r["found"] else 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
