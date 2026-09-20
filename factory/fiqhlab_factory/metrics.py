"""مقياسُ الإنتاجيّة (M3.11 · D-052): **مسألة/يوم** و**أيامُ الباب من الورقة إلى الحزمة**.

**لماذا:** كانت حصيلةُ الخطّ تُقدَّر بالانطباع («تقدَّم قليلاً اليوم»)، فلا يُعرف أيُّ تغييرٍ
سرَّع العملَ وأيُّه أبطأه. وهذان مؤشّران يُحسبان من **أثرٍ مكتوب** لا من ذاكرة:

- **مسألة/يوم** = عددُ المسائل مقسوماً على عدد الأيام التي عمل فيها الخطُّ فعلاً (لا أيامِ
  الرزنامة: يومٌ لم يجرِ فيه شوطٌ ليس بطئاً بل توقّفاً، وخلطُهما يكذب في الاتجاهين).
  وتاريخُ المسألة = **أوّلُ إيداعٍ أدخل ملفَّها** (‏`git log --diff-filter=A`) — فالمدوّنةُ لا
  تحمل تاريخاً لكلّ كيان، والإيداعُ أثرٌ لا يُنتحل.
- **أيامُ الباب من الورقة إلى الحزمة** = من أوّل إيداعٍ لدعاوى الباب إلى **آخر تدقيقٍ مجتاز**
  له في `qa/audits/log.jsonl`. ⛔ وما لم يجتز تدقيقاً فالمؤشّر **«—» مع سببه**، ولا يُكتب
  رقمٌ مؤقّت: مؤشّرٌ يُخمَّن أسوأُ من مؤشّرٍ غائب.

تشغيل: python -m fiqhlab_factory.metrics [<pack>]
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import date
from pathlib import Path

from .claims import ROOT


def _first_commit_days(paths: list[Path]) -> dict[Path, str]:
    """{الملفّ: تاريخُ أوّلِ إيداعٍ أضافه} — وما لا يعرفه git يُترك خارج الحساب لا يُخمَّن."""
    out: dict[Path, str] = {}
    for p in paths:
        try:
            r = subprocess.run(
                ["git", "log", "--diff-filter=A", "--follow", "--format=%ad", "--date=short", "--", str(p)],
                cwd=ROOT, capture_output=True, text=True, timeout=60)
        except (OSError, subprocess.SubprocessError):
            return {}          # لا git ⇒ لا مؤشّر (ولا رقمَ مخترَع)
        days = [ln for ln in r.stdout.splitlines() if ln.strip()]
        if days:
            out[p] = days[-1]  # آخرُ سطرٍ هو الأقدم
    return out


def masail_per_day(pack: str = "faraid") -> dict:
    d = ROOT / "claims" / pack
    files = sorted(d.glob("*.jsonl"))
    if not files:
        return {"rate": None, "why": f"لا دعاوى في claims/{pack}"}
    per_file: dict[Path, int] = {}
    for f in files:
        n = 0
        for ln in f.read_text(encoding="utf-8").splitlines():
            if ln.strip() and json.loads(ln).get("entity") == "Masala":
                n += 1
        per_file[f] = n
    days = _first_commit_days(files)
    if not days:
        return {"rate": None, "why": "تعذّرت قراءةُ تواريخ الإيداع من git"}
    by_day: dict[str, int] = {}
    for f, day in days.items():
        by_day[day] = by_day.get(day, 0) + per_file.get(f, 0)
    working = {d: n for d, n in by_day.items() if n}      # يومٌ بلا مسألةٍ جديدة ليس يومَ عمل
    total = sum(working.values())
    return {"rate": round(total / len(working), 2) if working else None,
            "masail": total, "working_days": len(working),
            "first": min(by_day) if by_day else None, "last": max(by_day) if by_day else None,
            "by_day": dict(sorted(working.items()))}


def paper_to_pack_days(pack: str = "faraid") -> dict:
    files = sorted((ROOT / "claims" / pack).glob("*.jsonl"))
    days = _first_commit_days(files)
    if not days:
        return {"days": None, "why": "تعذّرت قراءةُ تواريخ الإيداع من git"}
    start = min(days.values())
    log = ROOT / "qa" / "audits" / "log.jsonl"
    passed = []
    if log.exists():
        for ln in log.read_text(encoding="utf-8").splitlines():
            if ln.strip() and (r := json.loads(ln)).get("pass") and pack in (r.get("pack"), r.get("audit")):
                passed.append(r)
    if not passed:
        return {"days": None, "start": start,
                "why": f"لم يجتز {pack} تدقيقاً بعد — المؤشّر لا يُقفل قبل بوّابة الشحن (MC.7)"}
    end = passed[-1].get("date") or str(date.today())
    span = (date.fromisoformat(end) - date.fromisoformat(start)).days
    return {"days": span, "start": start, "end": end, "audit": passed[-1].get("audit_tag", "human")}


def report(pack: str = "faraid") -> dict:
    m, p = masail_per_day(pack), paper_to_pack_days(pack)
    print(f"— مؤشّرا الإنتاجيّة للباب «{pack}» (D-052) —")
    if m.get("rate") is None:
        print(f"  مسألة/يوم: — ({m.get('why')})")
    else:
        print(f"  مسألة/يوم: {m['rate']} ({m['masail']} مسألة في {m['working_days']} يومَ عمل، "
              f"من {m['first']} إلى {m['last']})")
        if m["working_days"] < 3:
            # ⛔ ولا يُنقل هذا الرقمُ إلى STATE معدّلاً: يومٌ أو يومان يقيسان إيداعاً لا وتيرة
            print("    ⚠️ يومٌ أو يومان لا يصنعان معدّلاً — هذا رقمُ إيداعٍ لا وتيرةُ إنتاج")
    if p.get("days") is None:
        print(f"  أيامُ الباب من الورقة إلى الحزمة: — ({p.get('why')})")
    else:
        print(f"  أيامُ الباب من الورقة إلى الحزمة: {p['days']} يوماً "
              f"({p['start']} ← {p['end']}، تدقيقٌ {p['audit']})")
    return {"pack": pack, "masail_per_day": m, "paper_to_pack": p}


def main(argv: list[str]) -> int:
    report(argv[0] if argv else "faraid")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
