"""حارس موارد الواجهة L5 (M6.9): لا مفتاح بلغةٍ دون أختها، ولا وسائط مختلفة بينهما.

ثلاثة فحوص حتميّة بلا شبكة ولا نموذج:
  ١. المفاتيح نفسها في `values` و`values-en` (لا زيادة ولا نقص).
  ٢. وسائط التنسيق نفسها في اللغتين (‏`%1$s` في العربية = `%1$s` في الإنجليزية عدداً ونوعاً)،
     فلا يسقط اسمٌ من جملةٍ في لغة ولا ينهار التنسيق وقت التشغيل.
  ٣. الموارد مولَّدة من `scripts/gen_strings.py` لا محرَّرة يدوياً (الترويسة شاهدةٌ على ذلك).

تشغيل: python -m fiqhlab_factory.strings_guard
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "app/src/main/res"
ARG = re.compile(r"%(\d+)\$([sd])")
STRING = re.compile(r'<string name="([^"]+)">(.*?)</string>', re.S)


def read(folder: str, base: Path | None = None) -> dict[str, str]:
    p = (base or RES) / folder / "strings.xml"
    if not p.exists():
        return {}
    text = p.read_text(encoding="utf-8")
    if "gen_strings.py" not in text.split("\n")[1]:
        raise SystemExit(f"✗ {folder}/strings.xml ليست مولَّدة — شغّل scripts/gen_strings.py")
    return dict(STRING.findall(text))


def check(base: Path | None = None) -> list[str]:
    ar, en = read("values", base), read("values-en", base)
    if not ar or not en:
        return ["✗ موارد الواجهة غير موجودة"]
    errors = []
    for k in sorted(set(ar) - set(en)):
        errors.append(f"{k}: بالعربية بلا إنجليزية")
    for k in sorted(set(en) - set(ar)):
        errors.append(f"{k}: بالإنجليزية بلا عربية")
    for k in sorted(set(ar) & set(en)):
        a, b = sorted(ARG.findall(ar[k])), sorted(ARG.findall(en[k]))
        if a != b:
            errors.append(f"{k}: وسائط مختلفة بين اللغتين ({a} ≠ {b})")
    return errors


def main() -> int:
    errors = check()
    for e in errors:
        print(f"✗ {e}")
    if not errors:
        ar = read("values")
        print(f"✓ حارس الموارد: {len(ar)} مفتاحاً بلغتيه، ووسائطه متطابقة")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
