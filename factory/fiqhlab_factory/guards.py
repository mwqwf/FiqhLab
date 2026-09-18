"""حراس الوثائق والبيانات. يشغّلها scripts/check.sh وتفشل بخطأ صريح."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DECISION_RE = re.compile(r"^- \*\*D-(\d{3})\*\*", re.MULTILINE)
INV_RE = re.compile(r"^\| INV-(\d{2}) \|", re.MULTILINE)


def decision_ids(text: str) -> list[int]:
    return [int(n) for n in DECISION_RE.findall(text)]


def check_decisions(text: str) -> list[str]:
    """أرقام القرارات: بلا تكرار، وتصاعدية، وبلا ثغرات (M0.6)."""
    ids = decision_ids(text)
    errors: list[str] = []
    if not ids:
        return ["لا قرارات في DECISIONS.md"]
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        errors.append(f"قرارات مكررة: {', '.join(f'D-{d:03d}' for d in dupes)}")
    if ids != sorted(ids):
        errors.append("القرارات ليست بترتيب تصاعدي")
    missing = sorted(set(range(min(ids), max(ids) + 1)) - set(ids))
    if missing:
        errors.append(f"ثغرات في الترقيم: {', '.join(f'D-{m:03d}' for m in missing)}")
    return errors


def check_invariants(text: str) -> list[str]:
    ids = [int(n) for n in INV_RE.findall(text)]
    if ids != list(range(1, len(ids) + 1)):
        return [f"ترقيم الثوابت غير متصل: {ids}"]
    return []


def check_state(text: str) -> list[str]:
    """STATE.md يجب أن يحوي الأقسام الخمسة دائماً."""
    return [f"STATE.md بلا قسم {s}" for s in ("DONE", "CURRENT", "NEXT", "BLOCKED", "DEFERRED") if s not in text]


def main() -> int:
    docs = ROOT / "docs"
    errors = (
        check_decisions((docs / "DECISIONS.md").read_text(encoding="utf-8"))
        + check_invariants((docs / "INVARIANTS.md").read_text(encoding="utf-8"))
        + check_state((docs / "STATE.md").read_text(encoding="utf-8"))
    )
    for e in errors:
        print(f"✗ {e}")
    if not errors:
        print("✓ حراس الوثائق: القرارات، والثوابت، وأقسام STATE")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
