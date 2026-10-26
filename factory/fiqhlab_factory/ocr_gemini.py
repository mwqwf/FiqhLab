"""OCR صفحات طبعات الملك العام بـGemini (المستوى المجاني، P-002) — مكتبة قياسية فقط.

لكل صفحة: صورة من archive.org ← نص حرفي بلا تصحيح ولا إضافة، ويُعلَّم الهامش (حواشي المحقق/المصحح)
منفصلاً عن المتن (D-014). الناتج JSONL: {leaf, page_label, body, margin, model}.
تشغيل: python -m fiqhlab_factory.ocr_gemini <archive_id> <from_leaf> <to_leaf> <out.jsonl> [keys_file]
المفاتيح تُدوَّر، ويُتخطّى المنجز (استئناف)، ويُكتب كل سطر فور إنجازه.
"""
from __future__ import annotations

import base64
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# ⛔ لا نماذجَ مصنع الأفلام ولا 3.8 ولا الأسماء المستعارة `*-latest` (D-096)
MODELS = ["gemini-3.1-flash-lite", "gemini-3.6-flash", "gemini-3.1-flash"]
PROMPT = (
    "هذه صورة صفحة من كتاب فقه مطبوع قديم. انسخ نصّها العربي حرفياً كما هو مطبوع تماماً: "
    "لا تصحّح، ولا تكمل، ولا تشكّل ما لم يُشكَّل، ولا تضف شيئاً. احفظ ترتيب الأسطر. "
    "أعد JSON فقط بالمفاتيح: page_label (رقم الصفحة المطبوع إن ظهر وإلا \"\"), "
    "body (المتن الرئيس، سطر لكل سطر), margin (نص الهامش أو الحاشية أو الطرة إن وُجد وإلا \"\")."
)

# طبعات تجمع كتابين في الصفحة (المغني أعلى، والشرح الكبير أسفل الخط الفاصل): OCR_LAYOUT=top-bottom
PROMPT_TOP_BOTTOM = (
    "هذه صورة صفحة من طبعة قديمة تجمع كتابين: كتاب في أعلى الصفحة، وكتاب آخر في أسفلها بعد خط أفقي فاصل. "
    "انسخ النص العربي حرفياً كما هو مطبوع: لا تصحّح ولا تكمل ولا تضف. احفظ ترتيب الأسطر. "
    "أعد JSON فقط بالمفاتيح: page_label (رقم الصفحة المطبوع أو \"\"), "
    "body (نص الكتاب الأعلى وحده، فوق الخط الفاصل، مع سطر الترويسة), "
    "margin (نص الكتاب الأسفل وحده، تحت الخط الفاصل، أو \"\" إن لم يوجد). لا تخلط بين القسمين أبداً."
)


def _guard_models() -> None:
    from .llm import forbidden_model
    bad = [m for m in MODELS if forbidden_model(m)]
    if bad:
        raise SystemExit(f"⛔ نماذجُ مصنع الأفلام محرَّمةٌ في المختبر (D-096): {bad}")


def prompt() -> str:
    return PROMPT_TOP_BOTTOM if os.environ.get("OCR_LAYOUT") == "top-bottom" else PROMPT


_META: dict[str, dict] = {}


def _meta(ident: str) -> dict:
    if ident not in _META:
        with urllib.request.urlopen(f"https://archive.org/metadata/{ident}", timeout=120) as r:
            _META[ident] = json.loads(r.read())
    return _META[ident]


def page_image_url(archive_id: str, leaf: int) -> str:
    """عنوانُ صورة الورقة. يُستعمل للتنزيل وللإحالة البشرية (ورقة التدقيق) معاً،
    فلا يفترق ما يقرؤه الآلةُ عمّا يراه الإنسان."""
    ident, _, file = archive_id.partition("/")
    if file:  # صفحة من ملف بعينه: خادم صور القارئ بمسار ملف الجزء (؟file= يُتجاهل في الأرشيف)
        meta = _meta(ident)
        base = file[:-4] if file.endswith(".pdf") else file
        z = urllib.parse.quote(f"{meta['dir']}/{base}_jp2.zip")
        f = urllib.parse.quote(f"{base}_jp2/{base}_{leaf:04d}.jp2")
        url = f"https://{meta['server']}/BookReader/BookReaderImages.php?zip={z}&file={f}&id={ident}&scale=2&rotate=0"
    else:
        url = f"https://archive.org/download/{ident}/page/n{leaf}_w1000.jpg"
    return url


# ⛔ D-187: ميزانيةُ الورقة الواحدة. ثلاثةَ عشرَ شوطاً (98–110) قرأت صفرَ ورقةٍ من الخرشي وأكل كلٌّ منها قاطعَه كاملاً (16 د)
#    صامتاً: الإخفاقاتُ كانت تُبتلع (`except Exception: k += 1`) ولا يُطبع سببٌ ولا زمن، ومهلةُ Gemini 300ث × المفاتيح
#    تتجاوز الشوط. فالآن: كلُّ إخفاقٍ يُسمّى بنوعه وزمنه في السجلّ (يصل ذيلُه إلى `ops/out/last_run.md`)، ومهلُ الشبكة
#    أقصر، وورقةٌ تتجاوز `LEAF_BUDGET` تُنهي الشوطَ برمزٍ مميَّز بدل أن تلتهمه كلَّه.
IMAGE_TIMEOUT = 60
IMAGE_ATTEMPTS = 3
OCR_TIMEOUT = 150
LEAF_BUDGET = 420          # ثوانٍ لكلّ ورقة (تنزيلاً وقراءة) — بعدها يُعلَن التعثّرُ ويُغلق الشوط
EXIT_STALLED = 3
KEYS_PER_MODEL = 3         # محاولاتُ الشبكة لكلّ نموذج قبل الانتقال إلى التالي (الردُّ المعطوب ينتقل فوراً)


def _err(e: BaseException) -> str:
    msg = str(e).replace("\n", " ")
    return f"{type(e).__name__}: {msg[:160]}"


def page_image(archive_id: str, leaf: int, timeout: int = IMAGE_TIMEOUT, attempts: int = IMAGE_ATTEMPTS) -> bytes:
    url = page_image_url(archive_id, leaf)
    for attempt in range(attempts):
        t0 = time.monotonic()
        try:
            with urllib.request.urlopen(url, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001 — الشبكة؛ نعيد
            print(f"✗ تنزيل الورقة {leaf} (محاولة {attempt + 1}/{attempts}) بعد {time.monotonic() - t0:.0f}ث: {_err(e)}", flush=True)
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"تعذّر تنزيل الورقة {leaf}")


def ocr(img: bytes, key: str, model: str) -> dict:
    body = {
        "contents": [{"parts": [{"text": prompt()},
                                {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(img).decode()}}]}],
        # D-188: سقفُ المخرجات صريحٌ وعالٍ: صفحةٌ كثيفة (الخرشي 204) قُطع JSONها عند ~4.7 ألف حرف فجاء «Unterminated string»
        "generationConfig": {"temperature": 0, "responseMimeType": "application/json", "maxOutputTokens": 16384},
    }
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
        data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=OCR_TIMEOUT) as r:
        out = json.loads(r.read())
    cand = out["candidates"][0]
    text = cand["content"]["parts"][0]["text"]
    try:
        return shape(json.loads(text, strict=False))
    except (ValueError, TypeError) as e:   # JSON مقطوع أو معطوب: علّةٌ في **النموذج** لا في المفتاح (حتميّةٌ بحرارة 0)
        raise ContentError(f"finishReason={cand.get('finishReason')} · {type(e).__name__}: {str(e)[:120]}") from e


class ContentError(ValueError):
    """ردُّ النموذج نفسُه معطوب (لا الشبكةُ ولا المفتاح): يُجرَّب النموذجُ التالي لا المفتاحُ التالي."""


def shape(r) -> dict:
    """النموذج يعيد أحياناً قائمةً أو أسطراً في قائمة؛ نوحّد الشكل إلى {page_label, body, margin} نصوصاً."""
    if isinstance(r, list):
        r = r[0] if r and isinstance(r[0], dict) else {"body": r}
    def txt(v):
        return "\n".join(map(str, v)) if isinstance(v, list) else str(v or "")
    return {"page_label": txt(r.get("page_label")), "body": txt(r.get("body")), "margin": txt(r.get("margin"))}


def main(argv: list[str]) -> int:
    _guard_models()
    pos = [x for x in argv if not x.startswith("--")]
    archive_id, a, b, out = pos[0], int(pos[1]), int(pos[2]), Path(pos[3])
    keys_src = pos[4] if len(pos) > 4 else None
    # ⛔ كان يطلب `GEMINI_KEYS` وحدها بينما سيرُ العمل يضع `FIQHLAB_KEYS` (مساراً أو قيمة، D-062) فسقط شوطُ
    #    الكتب 40132635038 فوراً «قُرئ 0 من 23» بلا سببٍ ظاهر. فالمفاتيحُ من الطبقة نفسها التي يقرأ منها العميل.
    if keys_src:
        keys = Path(keys_src).read_text().split()
    elif os.environ.get("GEMINI_KEYS"):
        keys = os.environ["GEMINI_KEYS"].split()
    else:
        from .llm import provider_keys
        keys = provider_keys("gemini")
    if not keys:
        print("✗ لا مفاتيحَ للقراءة البصرية (FIQHLAB_KEYS أو GEMINI_KEYS)", flush=True)
        return 2
    done = set()
    retry = "--retry-failed" in argv
    if out.exists():
        rows = [json.loads(ln) for ln in out.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if retry:   # الأوراقُ الموسومة خطأً تُحذف من الملفّ لتُقرأ ثانيةً (بنموذجٍ أو إصدارٍ أصلح)
            keep = [r for r in rows if not r.get("error")]
            if len(keep) < len(rows):
                out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in keep), encoding="utf-8")
                print(f"↻ أُزيلت {len(rows) - len(keep)} ورقةً موسومةً خطأً لإعادة قراءتها", flush=True)
            rows = keep
        done = {r["leaf"] for r in rows}
    k = a  # كل عامل يبدأ بمفتاح مختلف
    dead: set[tuple[int, str]] = set()
    with out.open("a", encoding="utf-8") as f:
        for leaf in range(a, b + 1):
            if leaf in done:
                continue
            t_leaf = time.monotonic()
            try:
                img = page_image(archive_id, leaf)
            except RuntimeError as e:
                print(f"✗ {e} — يُغلق الشوط (D-187)", flush=True)
                return EXIT_STALLED
            result, last_err = None, ""
            # D-188: الدورانُ نموذجاً فنموذجاً: ردٌّ معطوبٌ (JSON مقطوع) حتميٌّ بحرارة 0 فلا يُعاد بمفتاحٍ آخر (أربعةُ مفاتيح
            #   أعادت الحرفَ 4729 نفسَه في الشوط 112) بل بالنموذج التالي؛ وأخطاءُ الشبكة والمهلة تُعاد بمفتاحٍ آخر حتى KEYS_PER_MODEL.
            for model in MODELS:
                tries = 0
                while tries < KEYS_PER_MODEL and result is None:
                    if time.monotonic() - t_leaf > LEAF_BUDGET:
                        print(f"✗ الورقة {leaf} تجاوزت ميزانيتها ({LEAF_BUDGET}ث) — يُغلق الشوط (D-187)", flush=True)
                        return EXIT_STALLED
                    if all((i, model) in dead for i in range(len(keys))):
                        break
                    while (k % len(keys), model) in dead:
                        k += 1
                    t0 = time.monotonic()
                    try:
                        result = ocr(img, keys[k % len(keys)], model)
                    except urllib.error.HTTPError as e:
                        if e.code in (429, 403, 400, 404):  # 503 زحام عابر فلا يُميت المفتاح
                            dead.add((k % len(keys), model))
                        last_err = f"HTTP {e.code}"
                        print(f"✗ الورقة {leaf} · {model} · مفتاح {k % len(keys)} بعد {time.monotonic() - t0:.0f}ث: {last_err}", flush=True)
                        k += 1
                        tries += 1
                    except ContentError as e:
                        last_err = _err(e)
                        print(f"✗ الورقة {leaf} · {model} · مفتاح {k % len(keys)} بعد {time.monotonic() - t0:.0f}ث: {last_err} — إلى النموذج التالي", flush=True)
                        k += 1
                        break
                    except Exception as e:  # noqa: BLE001 — مهلة أو شبكة
                        last_err = _err(e)
                        print(f"✗ الورقة {leaf} · {model} · مفتاح {k % len(keys)} بعد {time.monotonic() - t0:.0f}ث: {last_err}", flush=True)
                        k += 1
                        tries += 1
                if result is not None:
                    break
            if result is None:
                if all((i, m) in dead for i in range(len(keys)) for m in MODELS):
                    print(f"✗ نفدت المفاتيح عند الورقة {leaf}", flush=True)
                    return 2
                # D-188: ورقةٌ أعيت كلَّ النماذج لا تحبس الكتابَ كلَّه: تُسجَّل فارغةً بعلامة خطأ (يُعاد طلبُها بـ`--retry-failed`)
                #   ويمضي الخطُّ إلى الورقة التالية — 36 ورقةً بعد الخرشي 204 انتظرت 13 شوطاً بسببها.
                print(f"✗ الورقة {leaf} أعيت كلَّ النماذج ({last_err}) — تُسجَّل فارغةً بعلامة خطأ ويُمضى", flush=True)
                f.write(json.dumps({"leaf": leaf, "page_label": "", "body": "", "margin": "", "model": "",
                                    "error": last_err}, ensure_ascii=False) + "\n")
                f.flush()
                continue
            f.write(json.dumps({"leaf": leaf, "page_label": result["page_label"],
                                "body": result["body"], "margin": result["margin"],
                                "model": model}, ensure_ascii=False) + "\n")
            f.flush()
            print(f"✓ {leaf} ({time.monotonic() - t_leaf:.0f}ث · {model})", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
