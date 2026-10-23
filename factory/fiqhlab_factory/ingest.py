"""استيراد نص طبعة مصوّرة إلى المخزن الداخلي (M2.2) بمسارات «كتاب > باب» وأرقام الصفحات المطبوعة.

المدخل: JSONL من ocr_gemini ({leaf, page_label, body, margin}). المخرج: factory/store/<name>.jsonl
بمقاطع {path, page, leaf, origin, text}: المتن `author`، والهامش `modern_addition` (D-014: لا يُعدّ متن المؤلف).
تشغيل: python -m fiqhlab_factory.ingest <name> <ocr_glob...> [--margin=other_work] [--replace]
"""
from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

from .ocr_gemini import shape
from .trust import STORE

_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
FRAME = "()*﴿﴾«»[]{}-ـ.:،؛ "
ORNAMENT_RE = re.compile(r"^(?:ه\s+)?(.*?)(?:\s+ه)?$")  # الزخرفة حول العناوين تُقرأ «ه»


def heading(line: str) -> tuple[str, str] | None:
    """(kind, title) إن كان السطر عنواناً: kitab لـ«كتاب …»، وbab لما أحاطته أقواس أو نجوم أو زخرفة."""
    raw = line.strip()
    inner = re.sub(r"[\s0-9٠-٩۰-۹]+$", "", ORNAMENT_RE.match(raw).group(1).strip(FRAME)).strip(FRAME)
    if not inner or inner.startswith("بسم الله") or re.search(r"[0-9٠-٩۰-۹]", inner):
        return None  # البسملة وتذييل الصفحة ليسا عناوين
    framed = any(ch in raw for ch in "()*﴿﴾") and len(inner) <= 70
    if inner.startswith("كتاب") and len(inner.split()) <= 7 and (framed or len(raw.split()) <= 5):
        return "kitab", re.sub(r"\s*[:.].*$", "", inner).strip()
    if framed and len(inner.split()) <= 10 and raw.lstrip(FRAME + "ه")[:1] and inner and not inner.endswith(("?", "؟")):
        stripped = raw.strip(FRAME + "ه ")
        if stripped == inner or len(stripped) - len(inner) <= 2:
            return "bab", inner
    return None


def page_number(label: str) -> int | None:
    m = re.search(r"\d+", (label or "").translate(_DIGITS))
    return int(m.group()) if m else None


def segments(pages: list[dict], margin_origin: str = "modern_addition",
             pinned: dict[int, int] | None = None) -> list[dict]:
    """يحوّل الصفحات المرتبة إلى مقاطع؛ العناوين تغيّر المسار، والمقطع = ما بين عنوانين في الصفحة.

    `pinned` = {الورقة: الصفحةُ المطبوعة المتحقَّقة بصرياً} من `qa/repaginate.jsonl` (D-154): تُقدَّم على الإزاحة.
    """
    kitab, bab = "مقدمة", ""
    out: list[dict] = []
    # رقم الصفحة المطبوع يُقرأ خطأً أحياناً، والمجلد قد يضمّ جزأين بترقيمين؛ فالمرجع إزاحة الأغلبية
    # بين الورقة والصفحة في الجوار (±10 أوراق)، والمخالف لها يُصحَّح بها
    reads = {p["leaf"]: page_number(p.get("page_label", "")) for p in pages}

    def local_offset(leaf: int) -> int | None:
        near = [n - lf for lf, n in reads.items() if n is not None and abs(lf - leaf) <= 10]
        return max(set(near), key=near.count) if near else None

    for p in sorted(pages, key=lambda r: r["leaf"]):
        read, off = reads[p["leaf"]], local_offset(p["leaf"])
        page = p["leaf"] + off if off is not None and (read is None or read - p["leaf"] != off) else read
        # ⛔ D-154: ورقةٌ مكرّرةٌ في المسح وأخرى ساقطة تجعل القراءةَ الصحيحةَ مخالفةً للإزاحة فتُصحَّح خطأً
        #    (المغني ج7: الورقتان 126 و127 = ص124 وص125 صارتا ص122 وص123) — فالمتحقَّقُ بصرياً يُقدَّم
        if pinned and p["leaf"] in pinned:
            page = pinned[p["leaf"]]
        buf: list[str] = []

        def flush():
            if buf:
                out.append({"path": [kitab] + ([bab] if bab else []), "page": page, "leaf": p["leaf"],
                            "origin": "author", "text": "\n".join(buf)})
                buf.clear()

        for line in (p.get("body") or "").splitlines():
            if h := heading(line):
                flush()
                if h[0] == "kitab":
                    kitab, bab = h[1], ""
                else:
                    bab = h[1]
            elif line.strip():
                buf.append(line.strip())
        flush()
        if (p.get("margin") or "").strip():
            out.append({"path": [kitab] + ([bab] if bab else []), "page": page, "leaf": p["leaf"],
                        "origin": margin_origin, "text": p["margin"].strip()})
    return out


def lost_kutub(store_file: Path, new_segs: list[dict]) -> set[str]:
    """كتبُ المخزن القائم التي لا يحملها الإدخالُ الجديد (فيمحوها لو كُتب)."""
    if not store_file.exists():
        return set()
    old = {json.loads(ln)["path"][0] for ln in store_file.read_text(encoding="utf-8").splitlines() if ln.strip()}
    return old - {s["path"][0] for s in new_segs}


def main(argv: list[str]) -> int:
    # --margin=other_work: الهامش كتاب آخر (مثل الشرح الكبير تحت المغني)، لا إضافة محقق؛ ولا يُنسب إلى المصدر في الحالين
    margin_origin = next((a.split("=", 1)[1] for a in argv if a.startswith("--margin=")), "modern_addition")
    replace = "--replace" in argv
    argv = [a for a in argv if not a.startswith("--margin=") and a != "--replace"]
    name, patterns = argv[0], argv[1:]
    pages = [json.loads(ln) for pat in patterns for f in glob.glob(pat)
             for ln in Path(f).read_text(encoding="utf-8").splitlines() if ln.strip()]
    pages = [{**p, **shape(p)} for p in pages]  # سطور قديمة قبل توحيد الشكل
    from .repaginate import pins
    segs = segments(pages, margin_origin, pins(name))
    out = STORE / f"{name}.jsonl"
    # ⛔⛔ الإدخالُ يكتب المخزنَ كلَّه من جديد. فإدخالُ مجلَّدٍ آخر من الكتاب نفسه (أبوابُ الصلاة من ج1
    #    بعد الفرائض من ج6) كان سيمحو الفرائضَ صامتاً وعليها دعاوى مقفلة. فيُرفض ما لم يُطلب `--replace`.
    lost = sorted(lost_kutub(out, segs))
    if lost and not replace:
        print(f"⛔ {out.name}: الإدخالُ يمحو كتباً قائمةً في المخزن ({'، '.join(lost[:5])}"
              f"{'…' if len(lost) > 5 else ''}) — مجلَّدٌ آخر يحتاج مخزناً آخر، أو `--replace` عن علم",
              file=sys.stderr)
        return 2
    out.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in segs), encoding="utf-8")
    kutub = sorted({s["path"][0] for s in segs})
    print(f"✓ {out.name}: {len(pages)} صفحة ← {len(segs)} مقطعاً · {len(kutub)} كتاباً")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
