#!/usr/bin/env python3
"""أرشفة مداخل الوثائق الطويلة (DECISIONS/STATE/CHANGELOG) التي مضى عليها N يوماً.

- لا يحذف شيئاً: ينقل المدخل كما هو إلى docs/archive/<اسم الملف>.<السنة-الشهر>.md
  ويضيف سطراً إلى docs/archive/INDEX.md (العنوان ⇐ الملف) ليبقى البحث بـ`rg` ممكناً.
- المدخل = عنوان بالمستوى المحدَّد (افتراضياً ##) فيه تاريخ YYYY-MM-DD، حتى العنوان التالي من المستوى نفسه أو أعلى.
  العناوين بلا تاريخ (مثل «DONE» أو «NEXT») تبقى في مكانها.
- الافتراض تشغيل جافّ (يطبع ما سيُنقل)؛ `--apply` للكتابة. شغّله على `main` بعد دمج الفروع النشطة
  التي تعدّل الملف نفسه، تجنّباً لتعارض الدمج.

مثال:
  python3 tools/rotate-docs.py docs/DECISIONS.md --days 14            # جافّ
  python3 tools/rotate-docs.py docs/DECISIONS.md --days 14 --apply
  python3 tools/rotate-docs.py docs/STATE.md --level 3 --days 14 --apply
"""
import argparse, datetime as dt, pathlib, re, sys

DATE = re.compile(r"(20\d\d-\d\d-\d\d)")

def split(lines, level):
    head = re.compile(r"^(#{1,%d}) " % level)
    blocks, cur = [], {"title": None, "date": None, "lines": []}
    for ln in lines:
        m = head.match(ln)
        if m:
            blocks.append(cur)
            d = DATE.search(ln) if len(m.group(1)) == level else None
            cur = {"title": ln.rstrip("\n"), "date": d.group(1) if d else None, "lines": [ln]}
        else:
            cur["lines"].append(ln)
    blocks.append(cur)
    return blocks

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--level", type=int, default=2)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    src = pathlib.Path(a.file)
    arch = src.parent / "archive" if src.parent.name != "archive" else src.parent
    cutoff = dt.date.today() - dt.timedelta(days=a.days)
    blocks = split(src.read_text(encoding="utf-8").splitlines(keepends=True), a.level)
    keep, moved = [], {}
    for b in blocks:
        if b["date"] and dt.date.fromisoformat(b["date"]) < cutoff:
            moved.setdefault(b["date"][:7], []).append(b)
        else:
            keep.append(b)
    n = sum(len(v) for v in moved.values())
    print(f"{src}: {n} مدخلاً أقدم من {cutoff} ⇐ {arch}/ ({', '.join(sorted(moved)) or '—'})")
    if not a.apply or not n:
        return 0
    arch.mkdir(parents=True, exist_ok=True)
    idx = arch / "INDEX.md"
    idx_lines = [] if idx.exists() else ["# فهرس الأرشيف — العنوان ⇐ الملف (ابحث بـ`rg`)\n\n"]
    for ym, bs in sorted(moved.items()):
        out = arch / f"{src.stem}.{ym}.md"
        with out.open("a", encoding="utf-8") as f:
            for b in bs:
                f.write("".join(b["lines"]))
                if not b["lines"][-1].endswith("\n"):
                    f.write("\n")
                idx_lines.append(f"- {b['title'].lstrip('# ').strip()} ⇐ `{out.name}`\n")
    with idx.open("a", encoding="utf-8") as f:
        f.writelines(idx_lines)
    src.write_text("".join("".join(b["lines"]) for b in keep), encoding="utf-8")
    print(f"نُقل {n}؛ الحجم الآن {src.stat().st_size} بايت")
    return 0

if __name__ == "__main__":
    sys.exit(main())
