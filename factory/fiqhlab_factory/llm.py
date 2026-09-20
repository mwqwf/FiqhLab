"""عميل نماذج مجاني للمصنع (M3): مفاتيح Gemini المجانية للمالك مع تدوير، بلا مكتبات.

INV-02: النموذج في المصنع لا في الحقيقة — كل ما يُخرجه مسودة لا تُقبل إلا بمقتطف حرفي متحقَّق
وبموافقة نموذج ثانٍ مستقل (من عائلة أخرى).
"""
from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

EXTRACTOR = ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-flash-latest"]
VERIFIER = ["gemma-4-31b-it", "gemma-4-26b-a4b-it"]  # عائلة أخرى: استقلال التحقق (M3.3)
KEYS_FILE = Path(os.environ.get("FIQHLAB_KEYS", Path.home() / ".claude/skills/video-factory/keys.txt"))
USAGE = Path(__file__).resolve().parents[1] / "store" / "llm_usage.jsonl"  # سجل التكلفة (M3.8)


class Exhausted(RuntimeError):
    pass


class Client:
    def __init__(self, models: list[str], keys: list[str] | None = None):
        self.models = models
        if keys is None and not KEYS_FILE.exists():
            # الجلسةُ السحابية لا تحمل المفاتيح (السرُّ لـActions وحده) — فيُقال لها ما تفعل
            # بدل «FileNotFoundError» عارياً: البديلُ أمرٌ واحد (D-059).
            raise Exhausted(
                f"لا ملفَّ مفاتيح في {KEYS_FILE} — إن كنتَ جلسةً سحابية ففوِّض الخطوة: "
                "bash scripts/cloud_run.sh <الخطوة>، أو ضع المفاتيح في متغيّر FIQHLAB_KEYS (O-10)")
        self.keys = keys or KEYS_FILE.read_text().split()
        self.k = 0
        self.dead: set[tuple[int, str]] = set()

    def _call(self, model: str, key: str, parts: list[dict], json_mode: bool) -> tuple[str, dict]:
        cfg: dict = {"temperature": 0}
        if json_mode and not model.startswith("gemma"):
            cfg["responseMimeType"] = "application/json"
        body = {"contents": [{"parts": parts}], "generationConfig": cfg}
        req = urllib.request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
            data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            out = json.loads(r.read())
        parts_out = out["candidates"][0]["content"]["parts"]
        answer = [p for p in parts_out if not p.get("thought")]  # أجزاء التفكير ليست جواباً
        text = "".join(p.get("text", "") for p in (answer or parts_out[-1:]))
        return text, out.get("usageMetadata", {})

    def ask(self, prompt: str, json_mode: bool = True, tag: str = "",
            image: bytes | None = None, mime: str = "image/jpeg") -> tuple[object, str]:
        """يعيد (الناتج، النموذج). يدوّر المفاتيح والنماذج؛ 503 زحام عابر لا يُميت المفتاح.

        و`image` لسؤالٍ عن **صورةٍ** لا عن نصّ (المدقّق البصريّ، MC.7/D-050): الصورةُ تتقدّم
        النصَّ في الأجزاء لأن السؤال عنها، والنصُّ تعليمةٌ عليها.
        """
        parts = [{"text": prompt}]
        if image is not None:
            parts = [{"inline_data": {"mime_type": mime, "data": base64.b64encode(image).decode()}},
                     {"text": prompt}]
        for _ in range(len(self.keys) * len(self.models) * 2):
            i = self.k % len(self.keys)
            model = next((m for m in self.models if (i, m) not in self.dead), None)
            if model is None:
                self.k += 1
                continue
            try:
                text, usage = self._call(model, self.keys[i], parts, json_mode)
                USAGE.parent.mkdir(parents=True, exist_ok=True)
                with USAGE.open("a", encoding="utf-8") as f:
                    f.write(json.dumps({"t": int(time.time()), "tag": tag, "model": model,
                                        "in": usage.get("promptTokenCount", 0),
                                        "out": usage.get("candidatesTokenCount", 0), "cost_usd": 0}) + "\n")
                return (parse_json(text) if json_mode else text), model
            except urllib.error.HTTPError as e:
                if e.code in (400, 403, 404, 429):
                    self.dead.add((i, model))
                elif e.code >= 500:
                    time.sleep(3)
                self.k += 1
            except (ValueError, KeyError, OSError):  # ردّ معطوب، أو مهلة، أو انقطاع (URLError من OSError)
                self.k += 1
        raise Exhausted("نفدت المفاتيح أو النماذج")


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
