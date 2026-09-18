"""استيراد نص طبعة مصوّرة إلى المخزن الداخلي (M2.2) بمسارات «كتاب > باب» وأرقام الصفحات المطبوعة.

المدخل: JSONL من ocr_gemini ({leaf, page_label, body, margin}). المخرج: factory/store/<name>.jsonl
بمقاطع {path, page, leaf, origin, text}: المتن `author`، والهامش `modern_addition` (D-014: لا يُعدّ متن المؤلف).
تشغيل: python -m fiqhlab_factory.ingest <name> <ocr_glob...>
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
KITAB_RE = re.compile(r"^\s*\*?\s*\(?\s*(كتاب\s+[^()*]{2,40}?)\s*\)?\s*\*?\s*$")
HEAD_RE = re.compile(r"^\s*\*\s*\(\s*(.{3,80}?)\s*\)\s*\*\s*$")  # «*( القول في … )*»


def page_number(label: str) -> int | None:
    m = re.search(r"\d+", (label or "").translate(_DIGITS))
    return int(m.group()) if m else None


def segments(pages: list[dict]) -> list[dict]:
    """يحوّل الصفحات المرتبة إلى مقاطع؛ العناوين تغيّر المسار، والمقطع = ما بين عنوانين في الصفحة."""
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
        buf: list[str] = []

        def flush():
            if buf:
                out.append({"path": [kitab] + ([bab] if bab else []), "page": page, "leaf": p["leaf"],
                            "origin": "author", "text": "\n".join(buf)})
                buf.clear()

        for line in (p.get("body") or "").splitlines():
            if m := HEAD_RE.match(line):
                flush()
                title = m.group(1).strip()
                if title.startswith("كتاب"):
                    kitab, bab = title, ""
                else:
                    bab = title
            elif (m := KITAB_RE.match(line)) and len(line.split()) <= 6:
                flush()
                kitab, bab = m.group(1).strip(), ""
            elif line.strip():
                buf.append(line.strip())
        flush()
        if (p.get("margin") or "").strip():
            out.append({"path": [kitab] + ([bab] if bab else []), "page": page, "leaf": p["leaf"],
                        "origin": "modern_addition", "text": p["margin"].strip()})
    return out


def main(argv: list[str]) -> int:
    name, patterns = argv[0], argv[1:]
    pages = [json.loads(ln) for pat in patterns for f in glob.glob(pat)
             for ln in Path(f).read_text(encoding="utf-8").splitlines() if ln.strip()]
    pages = [{**p, **shape(p)} for p in pages]  # سطور قديمة قبل توحيد الشكل
    segs = segments(pages)
    out = STORE / f"{name}.jsonl"
    out.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in segs), encoding="utf-8")
    kutub = sorted({s["path"][0] for s in segs})
    print(f"✓ {out.name}: {len(pages)} صفحة ← {len(segs)} مقطعاً · {len(kutub)} كتاباً")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
