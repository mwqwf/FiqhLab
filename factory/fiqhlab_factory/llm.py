"""عميل نماذجَ مجانيٍّ للمصنع (M3 · M3.11/D-052): **مزوّدون متعدّدون** بتدوير، بلا مكتبات.

INV-02: النموذج في المصنع لا في الحقيقة — كل ما يُخرجه مسودة لا تُقبل إلا بمقتطف حرفي متحقَّق
وبموافقة نموذج ثانٍ مستقل (من عائلة أخرى).

**لماذا تعدّدُ المزوّدين (M3.11):** العنقُ الأوّل في المشروع حصّةُ Gemini اليومية — تنفد فيقف
الاستخراجُ والتحكيمُ والتدقيق. والأخطرُ منه أن **الاستقلالَ بين العائلات** شرطُ D-048 وD-050،
ولا يتحقّق تامّاً بعائلتين من بيتٍ واحد. فصار اسمُ النموذج يقبل بادئةَ مزوّده:

    "gemini-3.6-flash"            ⇐ Gemini (الافتراضيّ بلا بادئة)
    "groq:openai/gpt-oss-120b"  ·  "github:openai/gpt-4.1-mini"  ·  "openrouter:…"  ·  "cloudflare:…"
    "file:claude-session"       ⇐ مزوّدٌ ملفّيٌّ بلا شبكة: وكلاءُ الجلسة يحكمون (D-108 · docs/FILE_PROVIDER.md)

⛔ **ومزوّدٌ لا مفتاحَ له يُتخطّى صامتاً** فلا يُعطّل الشوطَ غيابُ مفتاحٍ اختياريّ؛ ومزوّدٌ يطلب
بطاقةً أو يتدرّب على ما يُرسَل إليه **لا يُضاف هنا** (D-052) — ونصوصُنا ملكٌ عامّ على كل حال.
"""
from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# ⛔⛔ أمر المالك 2026-09-29 (D-096): **لا يُستعمل هنا أيُّ نموذجٍ يستعمله مصنعُ الأفلام** ولا
#    Gemini 3.8 بحال — المفاتيحُ مشتركة والحصّةُ لكلّ نموذجٍ على المشروع، فكلُّ نداءٍ منّا يأكل
#    من صوت الأفلام وفحصها. والمحرَّم: عائلةُ 3.8 كلُّها، و3.5-flash(-lite)، و2.5-flash، وكلُّ
#    نموذج صوت (tts)، والأسماءُ المستعارة `*-latest` (تشير إلى ما لا نعلم، وقد تشير إلى المحرَّم).
#    وما سواها (‏3.6 و3.1 وGemma) مباح عند الحاجة. والحارسُ يرفض المحرَّم **قبل أيّ نداء**.
FORBIDDEN_GEMINI = ("gemini-3.8", "gemini-3.5-flash", "gemini-2.5-flash", "tts", "-latest")
EXTRACTOR = ["gemini-3.6-flash", "gemini-3.1-flash", "gemini-3.1-flash-lite"]
VERIFIER = ["gemma-4-31b-it", "gemma-4-26b-a4b-it"]  # عائلة أخرى: استقلال التحقق (M3.3)
# ⛔ احتياطُ المحقّق حين تختنق Gemma (حصّةُ المشروع ~15/دقيقة، 2026-10-24): عائلاتٌ عند GitHub Models **ليست**
#    عائلةَ المستخرج (Gemini) ولا عائلاتِ الحَكَم (openai · mistral · meta في `adjudicate.ARBITER`)، فيبقى
#    الاستقلالُ الثلاثيّ (D-048/D-092). ما ليس في الكتالوج يموت بـ404 ويُتخطّى صامتاً.
VERIFIER_FALLBACK = ["github:deepseek/DeepSeek-V3-0324", "github:microsoft/Phi-4", "github:xai/grok-3-mini"]
KEYS_ENV = os.environ.get("FIQHLAB_KEYS", "")
DEFAULT_KEYS_FILE = Path.home() / ".claude/skills/video-factory/keys.txt"
USAGE = Path(__file__).resolve().parents[1] / "store" / "llm_usage.jsonl"  # سجل التكلفة (M3.8)
# ⛔ 429 **تمهّلٌ لا موت، والتمهّلُ بالجولات لا بالمفتاح** (قِيس 2026-10-24 في الشوطين 40131871609 و40133764258):
#    الحدُّ الدقيقيّ لـGemma حدُّ **المشروع** (نحو 15 نداءً في الدقيقة لكلّ المفاتيح معاً)، فموتُ المفتاح عند أوّل
#    429 أضاع القطعَ كلَّها، ونومُ كلّ مفتاحٍ على حدة (20/40/60ث × 43 مفتاحاً × نموذجين) علّق الشوطَ حتى سقفه.
#    فالآن: 429 ⇒ قفزةٌ قصيرة إلى المفتاح التالي (THROTTLE_SLEEP)، وجولةٌ كاملة كلُّها 429 ⇒ نومٌ واحد
#    (THROTTLE_ROUND_SLEEP) ثم جولةٌ أخرى، حتى THROTTLE_ROUNDS جولات ⇒ `Exhausted`. أقصى انتظارٍ لنداءٍ
#    واحد محدود (6 × 30ث ≈ 3 دقائق) لا ساعات.
#    (قِيس ثانيةً في الشوط 40136079901: القفزةُ ثانيتان × 43 مفتاحاً = 86ث لكلّ نداء، فصار النداءُ الواحد دقيقتين؛
#    والحدُّ مشتركٌ فالمرورُ على المفاتيح عبث ⇒ القفزةُ 0.2ث والجولةُ 10ث وأربعُ جولاتٍ ثم الاحتياطُ من عائلةٍ أخرى.)
THROTTLE_SLEEP = float(os.environ.get("FIQHLAB_429_SLEEP", "0.2"))
# D-212: كان الاحتياطُ أولى من الانتظار (جولتان × 10ث) — ثم مات احتياطُ المحقّق (GitHub Models، D-198)، وصار الشطرُ
#   يسقط بـ`Exhausted` بعد عشرين ثانيةً من 429 فتضيع قطعتُه؛ والقياسُ (2026-10-27 16:00–17:00) أن النجاحَ يعود في
#   الدقيقة نفسها (18–24 نداءً ناجحاً في كلّ عشر دقائق مع 429 بينها): حدٌّ دقيقيٌّ لا يوميّ ⇒ الانتظارُ أنفع.
THROTTLE_ROUND_SLEEP = float(os.environ.get("FIQHLAB_429_ROUND_SLEEP", "20"))
THROTTLE_ROUNDS = int(os.environ.get("FIQHLAB_429_ROUNDS", "5"))

# مزوّدون مجانيّون بلا بطاقة (D-052). `kind`: شكلُ الطلب — `gemini` الأصليّ، أو المتوافقُ مع
# OpenAI الذي تتكلّمه البقيّةُ كلُّها. و`url` دالّةٌ لأن حسابَ Cloudflare جزءٌ من عنوانه.
PROVIDERS: dict[str, dict] = {
    "gemini": {"kind": "gemini", "env": ("FIQHLAB_GEMINI_KEYS",),
               "url": lambda m, k: f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={k}"},
    "groq": {"kind": "openai", "env": ("GROQ_API_KEY",),
             "url": lambda m, k: "https://api.groq.com/openai/v1/chat/completions"},
    # GitHub Models (D-108): رمزُ الشوط نفسُه (`GITHUB_TOKEN` بإذن `models: read`) فلا سرَّ جديداً.
    # ⛔ و`host` حارسٌ: لا يُرسَل هذا الرمزُ إلى مضيفٍ غيرِه ولو عُدّل العنوانُ خطأً.
    "github": {"kind": "openai", "env": ("GITHUB_MODELS_TOKEN", "GITHUB_TOKEN"),
               "host": "models.github.ai",
               "url": lambda m, k: "https://models.github.ai/inference/chat/completions"},
    "openrouter": {"kind": "openai", "env": ("OPENROUTER_API_KEY",),
                   "url": lambda m, k: "https://openrouter.ai/api/v1/chat/completions"},
    "cloudflare": {"kind": "openai", "env": ("CLOUDFLARE_API_TOKEN",),
                   "url": lambda m, k: "https://api.cloudflare.com/client/v4/accounts/"
                                       f"{os.environ.get('CLOUDFLARE_ACCOUNT_ID', '')}/ai/v1/chat/completions"},
    # مزوّدٌ ملفّيٌّ بلا شبكة (D-108): «مفتاحُه» مجلّدُ الحالات في `FIQHLAB_FILE_PROVIDER`، وبدونه
    # يُتخطّى كسائر المزوّدين بلا مفتاح. يحكم فيه وكلاءُ الجلسة من عائلة `claude` (docs/FILE_PROVIDER.md).
    "file": {"kind": "file", "env": ("FIQHLAB_FILE_PROVIDER",), "url": None},
}


class Exhausted(RuntimeError):
    pass


class Pending(RuntimeError):
    """الحالةُ كُتبت في ملفّ المزوّد الملفّيّ وتنتظر حكمَ الوكيل — **ليست حكماً** ولا نفادَ حصّة.

    ⛔ لا يرثُ `Exhausted` عمداً: نفادُ الحصّة يوقف الشوطَ كلَّه، والانتظارُ يخصّ بندَه وحده.
    ولا يرثُ `ValueError`/`OSError` كي لا يبتلعه تدويرُ `ask` فيُجرَّب نموذجٌ آخر.
    """


class HostRefused(RuntimeError):
    """مضيفٌ غيرُ المسجَّل لمزوّدٍ مقيَّد المضيف — يُرفض قبل أيّ اتصال (لا يُبتلع في التدوير)."""


def split_model(name: str) -> tuple[str, str]:
    """`groq:llama-3.3` ⇒ («groq», «llama-3.3»)؛ وبلا بادئةٍ فالمزوّدُ Gemini (توافقُ ما مضى)."""
    provider, _, model = name.partition(":")
    return (provider, model) if model and provider in PROVIDERS else ("gemini", name)


def model_family(name: str) -> str:
    """اسمُ العائلة المستقلة، لا اسمُ المضيف الذي يشغّلها.

    لا يكفي اختلافُ المزوّد: تشغيلُ Llama نفسه عند Groq وCloudflare لا يصنع شاهدين مستقلّين.
    وما لم تُعرف عائلته يُرفض بدل أن يُعدّ مستقلاً بالتخمين.
    """
    model = split_model(name)[1].lower()
    for marker, family in (("claude", "claude"), ("gpt-oss", "gpt-oss"), ("gemini", "gemini"), ("gemma", "gemma"),
                           ("qwen", "qwen"), ("llama", "llama"), ("mistral", "mistral"),
                           ("deepseek", "deepseek"), ("gpt", "gpt")):
        if marker in model:
            return family
    raise ValueError(f"عائلةُ النموذج غير معروفة فلا تُعدّ مستقلة: {name}")


def provider_keys(provider: str) -> list[str]:
    """مفاتيحُ مزوّدٍ من بيئته، أو [] إن لم يُهيَّأ (فيُتخطّى صامتاً).

    ومفاتيحُ Gemini تُقبل **مساراً أو قيمةً** في `FIQHLAB_KEYS`: المسارُ عادةُ جهاز المالك،
    والقيمةُ هي ما يفتح O-10 للجلسات السحابية. ولا يُطبع المفتاحُ في أي رسالة بحال.
    """
    if provider == "gemini":
        if KEYS_ENV:
            p = Path(KEYS_ENV)
            if p.exists():
                return p.read_text().split()
            return [k for k in KEYS_ENV.replace(",", " ").split() if k]
        if DEFAULT_KEYS_FILE.exists():
            return DEFAULT_KEYS_FILE.read_text().split()
    for env in PROVIDERS.get(provider, {}).get("env", ()):
        if val := os.environ.get(env, "").strip():
            if provider == "file":
                return [val]   # مسارُ مجلّدٍ واحد، وقد يحوي مسافة فلا يُقسَّم
            return [k for k in val.replace(",", " ").split() if k]
    return []


def affirmed(value) -> bool:
    """أوافق النموذجُ **صراحةً**؟ — `true` في JSON وحدَه، لا كلُّ قيمةٍ «صادقة» في بايثون.

    ⛔ كان `bool(verdict.get("agree"))` يجعل الجوابَ النصّيَّ `"false"` موافقةً (نصٌّ غيرُ فارغ)،
    فيُكتب قولٌ نازع فيه المحقّقُ R1 ودعواه `active`. والشكُّ على الدعوى لا لها.
    """
    return value is True


def forbidden_model(model: str) -> bool:
    """أهذا نموذجٌ من نماذج مصنع الأفلام أو من عائلة 3.8؟ (D-096)"""
    provider, name = split_model(model)
    return provider == "gemini" and name.startswith("gemini") and any(x in name for x in FORBIDDEN_GEMINI)


class Client:
    def __init__(self, models: list[str], keys: list[str] | None = None,
                 fallback: list[str] | None = None):
        """`fallback`: نماذجُ احتياطٍ لا تُسأل إلا إذا ماتت نماذجُ `models` كلُّها في هذا الشوط.

        والتدويرُ يجري **داخل** كلّ طبقةٍ لا بينهما (فتتوزّع حصصُ الدقيقة على الأساسيّات).
        """
        fallback = list(fallback or [])
        bad = [m for m in models + fallback if forbidden_model(m)]
        if bad:
            raise ValueError(f"⛔ نماذجُ مصنع الأفلام أو Gemini 3.8 محرَّمةٌ في المختبر (D-096): {bad}")
        self.models = models + fallback
        # لكلّ مزوّدٍ مفاتيحُه؛ و`keys` الصريحة تخصّ Gemini (توافقُ ما مضى ومدارُ الاختبارات)
        self.by_provider = {p: (keys if p == "gemini" and keys else provider_keys(p))
                            for p in {split_model(m)[0] for m in self.models}}
        self.primary = [m for m in models if self.by_provider.get(split_model(m)[0])]
        self.backup = [m for m in fallback if self.by_provider.get(split_model(m)[0])]
        self.usable = self.primary + self.backup
        if not self.usable:
            # الجلسةُ السحابية لا تحمل المفاتيح (السرُّ لـActions وحده) — فيُقال لها ما تفعل
            # بدل «FileNotFoundError» عارياً: البديلُ أمرٌ واحد (D-059).
            raise Exhausted(
                "لا مفاتيحَ لأيّ مزوّدٍ من: " + "، ".join(sorted(self.by_provider)) +
                " — إن كنتَ جلسةً سحابية ففوِّض الخطوة: bash scripts/cloud_run.sh <الخطوة>، "
                "أو ضع المفاتيح في FIQHLAB_KEYS (O-10) أو في بيئة مزوّدٍ آخر (D-052)")
        self.keys = self.by_provider.get("gemini") or []
        self.k = 0
        self.dead: set[tuple[int, str]] = set()
        self.throttled: dict[tuple[int, str], int] = {}   # عدّادُ 429 لكلّ (مفتاح، نموذج)

    def _keys(self, model: str) -> list[str]:
        return self.by_provider.get(split_model(model)[0]) or []

    def _call(self, model: str, key: str, parts: list[dict], json_mode: bool) -> tuple[str, dict]:
        provider, name = split_model(model)
        spec = PROVIDERS[provider]
        if spec["kind"] == "file":
            # بلا شبكة: حكمٌ مسجَّلٌ يُعاد، أو تُكتب الحالةُ ويُرفع `Pending` (D-108)
            from . import file_provider
            return file_provider.answer(Path(key), parts), {}
        url = spec["url"](name, key)
        if (want := spec.get("host")) and urllib.parse.urlsplit(url).hostname != want:
            raise HostRefused(f"⛔ مزوّد {provider} لا يُرسَل إلا إلى {want}، لا إلى {url.split('/')[2]}")
        if spec["kind"] == "gemini":
            cfg: dict = {"temperature": 0}
            if json_mode and not name.startswith("gemma"):
                cfg["responseMimeType"] = "application/json"
            body: dict = {"contents": [{"parts": parts}], "generationConfig": cfg}
            headers = {"Content-Type": "application/json"}
        else:
            body = {"model": name, "temperature": 0, "messages": [{"role": "user", "content": _openai_parts(parts)}]}
            # ⛔ GitHub Models لا يقبل `response_format` إلا في نماذج OpenAI، ورفضُه 400 يُميت
            #    النموذجَ للشوط كلِّه؛ و`parse_json` يستخرج الكائنَ من النصّ الحرّ على كل حال.
            if json_mode and (provider != "github" or name.startswith("openai/")):
                body["response_format"] = {"type": "json_object"}
            headers = {"Content-Type": "application/json", "Authorization": f"Bearer {key}"}
            if provider == "github":
                # D-198: الترويستان الموثّقتان لواجهة GitHub Models؛ وبدونهما ردّ الحَكَمُ 2026-10-27
                #        «HTTP 200 · text/plain · OK» على النماذج الثلاثة بلا جوابٍ واحد
                headers |= {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers)
        with urllib.request.urlopen(req, timeout=300) as r:
            raw, status = r.read(), getattr(r, "status", "?")
            ctype = (getattr(r, "headers", None) or {}).get("Content-Type", "?")
            final = getattr(r, "url", None) or url   # D-198: تحويلٌ صامتٌ يُسقط جسمَ POST يظهر هنا
        # D-197: ردٌّ ناجحٌ غيرُ JSON (فارغٌ أو صفحة) كان يُسجَّل «JSONDecodeError char 0» بلا قرينة (الحَكَم 2026-10-27)
        try:
            out = json.loads(raw)
        except json.JSONDecodeError:
            snippet = _redact(raw[:200].decode("utf-8", "replace"), [key]) or "‹فارغ›"
            moved = "" if final == url else f" · حُوِّل إلى {urllib.parse.urlsplit(final).hostname}{urllib.parse.urlsplit(final).path}"
            raise ValueError(f"ردٌّ غيرُ JSON: HTTP {status} · {ctype} · {snippet}{moved}") from None
        if spec["kind"] == "gemini":
            parts_out = out["candidates"][0]["content"]["parts"]
            answer = [p for p in parts_out if not p.get("thought")]  # أجزاء التفكير ليست جواباً
            text = "".join(p.get("text", "") for p in (answer or parts_out[-1:]))
            return text, out.get("usageMetadata", {})
        u = out.get("usage") or {}
        return (out["choices"][0]["message"]["content"],
                {"promptTokenCount": u.get("prompt_tokens", 0), "candidatesTokenCount": u.get("completion_tokens", 0)})

    def ask(self, prompt: str, json_mode: bool = True, tag: str = "",
            image: bytes | list[bytes] | None = None, mime: str = "image/jpeg",
            case_namespace: str | None = None) -> tuple[object, str]:
        """يعيد (الناتج، النموذج). يدوّر المفاتيح والنماذج؛ 503 زحام عابر لا يُميت المفتاح.

        و`image` لسؤالٍ عن **صورةٍ** لا عن نصّ (المدقّق البصريّ، MC.7/D-050): الصورةُ تتقدّم
        النصَّ في الأجزاء لأن السؤال عنها، والنصُّ تعليمةٌ عليها. وقد تكون **قائمةَ صور** بترتيبها
        (الصفحةُ ثم المجاورةُ حين يعبر الموضعُ حدَّ الصفحة · D-128).
        """
        parts = [{"text": prompt}]
        if image is not None:
            images = image if isinstance(image, list) else [image]
            parts = [{"inline_data": {"mime_type": mime, "data": base64.b64encode(im).decode()}}
                     for im in images] + [{"text": prompt}]
        # جولةٌ على كل (نموذج، مفتاحِ مزوّده): مفتاحٌ نفد عند مزوّدٍ لا يُميت نماذجَ غيره.
        # والترتيبُ يبدأ من `self.k` فتتوزّع الأسئلةُ على المفاتيح بالتناوب لا تتكدّس على الأول.
        # والطبقاتُ بالترتيب: الاحتياطُ لا يُسأل إلا إذا ماتت الأساسيّاتُ كلُّها.
        # ⛔ سببُ موت كلّ نموذجٍ يُحفظ ويُذكر في `Exhausted`: كان الشوط 36683592890 يقول «نفدت الحصة»
        #    بعد صفر نداءٍ ناجح، فلا يُعرف أهي حصّةٌ أم اسمُ نموذجٍ خاطئ أم إذنٌ ناقص.
        why: dict[str, str] = {}
        for group in (g for g in (self.primary, self.backup) if g):
            attempts = [(m, i) for m in group for i in range(len(self._keys(m)))]
            for rnd in range(THROTTLE_ROUNDS):
                throttled = False
                for step in range(len(attempts)):
                    model, i = attempts[(self.k + step) % len(attempts)]
                    if (i, model) in self.dead:
                        continue
                    try:
                        if case_namespace is not None and split_model(model)[0] == "file":
                            # عزل إعادة استعمال الحكم فقط؛ المعروض والمسارات الأخرى بلا تغيير.
                            from . import file_provider
                            text = file_provider.answer(Path(self._keys(model)[i]), parts, namespace=case_namespace)
                            usage = {}
                        else:
                            text, usage = self._call(model, self._keys(model)[i], parts, json_mode)
                        self.k += step + 1
                        USAGE.parent.mkdir(parents=True, exist_ok=True)
                        with USAGE.open("a", encoding="utf-8") as f:
                            f.write(json.dumps({"t": int(time.time()), "tag": tag, "model": model,
                                                "in": usage.get("promptTokenCount", 0),
                                                "out": usage.get("candidatesTokenCount", 0), "cost_usd": 0}) + "\n")
                        return (parse_json(text) if json_mode else text), model
                    except urllib.error.HTTPError as e:
                        raw = _body(e)
                        why[model] = f"HTTP {e.code} {_redact(raw, self._keys(model))}"
                        if e.code == 429 and "PerDay" in raw:
                            # D-291: جسمُ 429 يُقرأ (درسُ مصنع المتفائل): الحدُّ اليوميُّ وحده يُميت (المفتاح، النموذج)،
                            #   وما سواه حدٌّ دقيقيٌّ = استراحةٌ لا نفاد.
                            self.dead.add((i, model))
                        elif e.code == 429:
                            throttled = True
                            self.throttled[(i, model)] = self.throttled.get((i, model), 0) + 1
                            time.sleep(THROTTLE_SLEEP)      # إلى المفتاح التالي، لا موت
                        elif e.code in (400, 401, 403, 404):
                            self.dead.add((i, model))
                        elif e.code >= 500:
                            time.sleep(3)   # زحامٌ عابر لا يُميت المفتاح
                    except (ValueError, KeyError, OSError) as e:  # ردّ معطوب، أو مهلة، أو انقطاع (URLError من OSError)
                        why[model] = f"{type(e).__name__} {_redact(str(e), self._keys(model))}"  # و`step` يتقدّم وحده
                if not throttled:
                    break                        # لا 429 في الجولة: الباقي ميّتٌ أو معطوب ⇒ الطبقةُ التالية
                if rnd + 1 < THROTTLE_ROUNDS:
                    time.sleep(THROTTLE_ROUND_SLEEP)
        detail = " · ".join(f"{m}: {w}" for m, w in sorted(why.items()))
        raise Exhausted("نفدت المفاتيح أو النماذج" + (f" — {detail}" if detail else ""))


def _body(e: urllib.error.HTTPError) -> str:
    try:
        return e.read().decode("utf-8", "replace")
    except Exception:  # noqa: BLE001 — جسمُ الخطأ للتشخيص وحده، وغيابُه لا يغيّر شيئاً
        return ""


def _redact(text: str, keys: list[str]) -> str:
    """نصُّ خطأٍ قصيرٌ على سطرٍ واحد بلا أيّ مفتاح (قد يُعاد المفتاح في رسالة المزوّد أو عنوانه)."""
    for k in keys or []:
        if k:
            text = text.replace(k, "***")
    return " ".join(text.split())[:160]


def _openai_parts(parts: list[dict]) -> object:
    """أجزاءُ Gemini ⇐ محتوى رسالةٍ متوافقٍ مع OpenAI (نصٌّ وحده، أو نصٌّ وصورة)."""
    if len(parts) == 1 and "text" in parts[0]:
        return parts[0]["text"]
    out = []
    for p in parts:
        if "text" in p:
            out.append({"type": "text", "text": p["text"]})
        elif d := p.get("inline_data"):
            out.append({"type": "image_url",
                        "image_url": {"url": f"data:{d['mime_type']};base64,{d['data']}"}})
    return out


def parse_json(text: str):
    t = text.strip()
    if t.startswith("```"):
        t = t.split("\n", 1)[1].rsplit("```", 1)[0]
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        pass
    # آخر كائن JSON متوازن في النص (بعض النماذج تسبق الجواب بشرح)
    dec = json.JSONDecoder()
    for i in range(len(t) - 1, -1, -1):
        if t[i] in "{[":
            try:
                obj, end = dec.raw_decode(t[i:])
                if isinstance(obj, (dict, list)) and obj:
                    return obj
            except json.JSONDecodeError:
                continue
    raise ValueError("لا JSON في الرد")
