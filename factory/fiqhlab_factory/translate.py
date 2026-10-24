"""M3.9 — طبقة الترجمة بالنماذج (فوق حرّاسها الحتميّة في `i18n.py`).

القاعدة: **الترجمة ليست مصدر حكم** (D-008). العربية أصل، والإنجليزية مشتقّة موسومة، ولا تُكتب
نسخةٌ إنجليزية إلا بعد ثلاثة شروط مجتمعة:

1. **قفل المعجم:** كل مصطلحٍ عربيّ مقفل (`Term.locked != false`) وردَ في الأصل يظهر في الترجمة
   بقفله (`gloss.en`) أو بحرفنته — وإلا رُفضت الترجمة ولم تُكتب.
2. **الترجمة العكسية:** تُعاد الترجمة إلى العربية بنموذجٍ من **عائلة أخرى**، ويُسأل: أتؤدّي المعنى
   نفسه؟ فإن اختلف المعنى رُفضت.
3. **رمز الحكم يطابق النص:** الحارس الحتميّ نفسه (`check_hukm_words`) يُطبَّق قبل الكتابة، فلا
   يدخل المدوّنةَ نصٌّ يقول `forbidden` وحكمُه `MAKRUH`.

وما رُفض يُكتب في `qa/translate_queue.jsonl` بسببه ولا يُقرَّب. والوسم `machine+verified` لما مرّ
بالشرطين الثاني والثالث، و`machine` لا يُكتب أصلاً (لا تدخل المدوّنةَ ترجمةٌ لم تُتحقَّق).

تشغيل: python -m fiqhlab_factory.translate <pack> [--limit N]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .claims import ROOT, load
from .extract import append
from .i18n import Corpus as _I18nCorpus  # noqa: F401  (تحميل الوحدة يضمن ثبات ألفاظ الأحكام)
from .i18n import check_hukm_words
from .llm import EXTRACTOR, VERIFIER, Client, affirmed, VERIFIER_FALLBACK

QUEUE = ROOT / "qa" / "translate_queue.jsonl"

TRANSLATE_PROMPT = """ترجم النصّ الفقهيّ التالي من العربية إلى الإنجليزية ترجمةً أمينة.
- لا تُفتِ ولا تشرح ولا تزد ولا تحذف: انقل المعنى كما هو.
- المصطلحات المقفلة تُترجم بقفلها حرفياً كما في الجدول، ولا تُستبدل بمرادف:
{glossary}
- أبقِ رمز الحكم على معناه: «واجب» obligatory، «مكروه» disliked، «حرام» forbidden، «جائز/مباح» permissible، «مندوب» recommended.
أعد JSON فقط: {{"en": "..."}}

النصّ: {body}"""

BACK_PROMPT = """أمامك نصّ عربيّ وترجمةٌ إنجليزية مقترحة له.
هل تؤدّي الترجمةُ **المعنى الفقهيّ نفسه** بلا زيادةٍ ولا نقصٍ ولا قلبِ حكم؟
أعد JSON فقط: {{"same": true|false, "why": "سببٌ موجز إن كان الجواب لا"}}

العربية: {ar}
الإنجليزية: {en}"""


def glossary(c) -> list[dict]:
    """المصطلحات المقفلة وحدها تُلزم الترجمة (D-034)."""
    return [t for t in c.of("Term") if t.get("locked") is not False and t.get("gloss", {}).get("en")]


def _has(text: str, word: str) -> bool:
    from .arabic import normalize
    return normalize(word) in normalize(text)


def locked_terms_in(body: str, terms: list[dict]) -> list[dict]:
    return [t for t in terms if _has(body, t["ar"])]


def missing_locks(en: str, terms: list[dict]) -> list[str]:
    out = []
    for t in terms:
        allowed = [t["gloss"]["en"]] + list(t.get("translit", []))
        if not any(a and a.lower() in en.lower() for a in allowed):
            out.append(t["id"])
    return out


def untranslated(c, pack: str) -> list[dict]:
    """نصوص الباب التي لها أصلٌ عربيّ ولا نسخة إنجليزية."""
    by_key: dict[str, list[dict]] = {}
    for t in c.of("Text"):
        by_key.setdefault(t["key"], []).append(t)
    out = []
    for key, texts in sorted(by_key.items()):
        ar = next((t for t in texts if t["lang"] == "ar"), None)
        if ar is None or any(t["lang"] == "en" for t in texts):
            continue
        owner = c.entities.get(ar.get("owner_ref", ""), {})
        masala = c.entities.get(owner.get("masala_id", owner.get("id", "")), {})
        if masala.get("bab_id") not in (f"bab:{pack}", None) and owner.get("bab_id") != f"bab:{pack}":
            continue
        out.append(ar)
    return out


def translate_one(ar: dict, terms: list[dict], writer: Client, checker: Client) -> tuple[dict | None, str]:
    """يعيد (النصّ الإنجليزي أو None، السبب)."""
    locks = locked_terms_in(ar["body"], terms)
    table = "\n".join(f"  · {t['ar']} = {t['gloss']['en']}" for t in locks) or "  (لا مصطلح مقفل في هذا النص)"
    draft, _ = writer.ask(TRANSLATE_PROMPT.format(glossary=table, body=ar["body"]), tag=f"tr:{ar['id']}")
    en = (draft or {}).get("en", "").strip() if isinstance(draft, dict) else ""
    if not en:
        return None, "لم تُقرأ ترجمة"
    missing = missing_locks(en, locks)
    if missing:
        return None, f"مصطلح مقفل لم يظهر بقفله: {', '.join(missing)}"
    back, _ = checker.ask(BACK_PROMPT.format(ar=ar["body"], en=en), tag=f"back:{ar['id']}")
    # ⛔ «"false"» نصّاً ليس موافقة: `true` صريحةٌ وحدها تُجيز الكتابة (‏`llm.affirmed`)
    if not isinstance(back, dict) or not affirmed(back.get("same")):
        return None, "الترجمة العكسية لا تؤدّي المعنى: " + str((back or {}).get("why", ""))
    row = dict(ar, id=ar["id"].rsplit(".", 1)[0] + ".en" if ar["id"].endswith(".ar") else ar["id"] + ".en",
               lang="en", body=en, provenance="machine+verified", source_lang=ar.get("source_lang", "ar"))
    return row, ""


def run(pack: str, limit: int = 0, base: Path | None = None) -> dict:
    c = load(base or ROOT / "claims")
    if c.errors:
        raise SystemExit("✗ مدوّنة معطوبة، لا تُترجم قبل إصلاحها:\n" + "\n".join(c.errors[:10]))
    terms = glossary(c)
    todo = untranslated(c, pack)
    if limit:
        todo = todo[:limit]
    writer, checker = Client(EXTRACTOR), Client(VERIFIER, fallback=VERIFIER_FALLBACK)
    stats = {"done": 0, "rejected": 0, "candidates": len(todo)}
    written: dict[Path, list[dict]] = {}
    for ar in todo:
        row, why = translate_one(ar, terms, writer, checker)
        if row is None:
            stats["rejected"] += 1
            append(QUEUE, {"why": why, "text": ar["id"], "body": ar["body"]})
            continue
        # حارس «رمز الحكم يطابق النص» قبل الكتابة: يُبنى مصغَّرٌ من القول ونصّيه
        probe = _probe_corpus(c, ar, row)
        errs = check_hukm_words(probe)
        if errs:
            stats["rejected"] += 1
            append(QUEUE, {"why": "رمز الحكم لا يطابق النص: " + errs[0], "text": ar["id"], "body": row["body"]})
            continue
        path = _file_of(c, ar, base or ROOT / "claims")
        written.setdefault(path, []).append(row)
        stats["done"] += 1
    for path, rows in written.items():
        with path.open("a", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps({"entity": "Text", **r}, ensure_ascii=False) + "\n")
    print(f"✓ ترجمة {pack}: {stats['done']} نصاً، ورُفض {stats['rejected']} من {stats['candidates']}")
    return stats


def _probe_corpus(c, ar: dict, en: dict):
    """مدوّنةٌ مصغّرة فيها القول ونصّاه، ليُطبَّق عليها حارس ألفاظ الأحكام وحده."""
    from .claims import Corpus
    p = Corpus()
    owner = c.entities.get(ar.get("owner_ref", ""), {})
    if owner:
        p.entities[owner["id"]], p.types[owner["id"]] = owner, c.types.get(owner["id"], "Qawl")
    for t in (ar, en):
        p.entities[t["id"]], p.types[t["id"]] = t, "Text"
    return p


def _file_of(c, ar: dict, base: Path) -> Path:
    """تُكتب الترجمة في ملف أصلها إن عُرف، وإلا في ملفٍ للترجمات."""
    for f in sorted(base.rglob("*.jsonl")):
        if ar["id"] in f.read_text(encoding="utf-8"):
            return f
    out = base / "common" / "translations.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    return out


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    run(argv[0], int(opts.get("--limit", 0)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
