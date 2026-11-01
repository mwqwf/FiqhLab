"""حارس موارد الواجهة L5 (M6.9): لا مفتاح بلغةٍ دون أختها، ولا وسائط مختلفة بينهما.

ثلاثة فحوص حتميّة بلا شبكة ولا نموذج:
  ١. المفاتيح نفسها في `values` و`values-en` (لا زيادة ولا نقص).
  ٢. وسائط التنسيق نفسها في اللغتين (‏`%1$s` في العربية = `%1$s` في الإنجليزية عدداً ونوعاً)،
     فلا يسقط اسمٌ من جملةٍ في لغة ولا ينهار التنسيق وقت التشغيل.
  ٣. الموارد مولَّدة من `scripts/gen_strings.py` لا محرَّرة يدوياً (الترويسة شاهدةٌ على ذلك).
  ٤. اسمُ القائل لا يقع بعد جارٍّ ولا ظرفٍ ولا مضاف (D-286): يُدرَج كما خزّنه الكتاب مرفوعاً
     («المتأخرون»)، فـ«ما الحكم عند %1$s» تُخرج «عند المتأخرون» لحناً. فقوالبُ القائل (`HOLDER_ARGS`)
     تضعه فاعلاً بعد «قاله» أو «قال به» وحدهما، ولا قالبَ عربيٌّ آخر يضع وسيطاً بعد «عند/لدى/قول/علّة…»
     إلا ما وسيطُه اسمُ مذهبٍ أو عَلَمٍ مفردٍ لا يتغيّر رسمُه بالإعراب (`INVARIANT_ARGS`).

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

# ٤ (D-286): القالبُ ← رقمُ وسيطِه الذي يحمل اسمَ القائل كما خُزّن (مرفوعاً في الغالب: «المتأخرون»)
HOLDER_ARGS = {"hukm_at": 2, "q_facts": 1, "q_hukm": 1, "q_illa": 1, "q_what_if": 3}
# ما يسبق اسمَ القائل: فعلٌ هو فاعلُه، فيبقى مرفوعاً صحيحاً أيّاً كان صنفُه (مذهبٌ، علَمٌ، جماعة)
HOLDER_BEFORE = re.compile(r"(?:قاله|قال به)\s*$")
# البديلُ العامّ يحلّ محلّ اسم القائل في الموضع نفسه، فلا يكون مجروراً («القائلين»)
HOLDER_FALLBACK = "scope_other"
# ظرفٌ أو مضافٌ يجرّ ما بعده ويليه عادةً اسمُ قائل؛ لا الجارّاتُ العامّة («من %1$s إلى %2$s» أعداد)
GOVERNS_GENITIVE = re.compile(r"(?:^|[\s(«])(?:عند|لدى|قول|أقوال|علّة|علة|رأي|مذهب|اختيار)\s+%(\d+)\$s")
# قوالبُ وسيطُها لا يتغيّر رسمُه رفعاً وجرّاً: اسمُ مذهبٍ من `madhhab_*` (الحنفية، المالكية…)،
# أو اسمُ عالمٍ مفردٍ من كيانات `Alim` («اختيار ابن تيمية»)
INVARIANT_ARGS = {"faraid_r_secured_awwalan": {2}, "faraid_r_tajhiz_awwalan": {2},
                  "faraid_r_m_compare_la_sahm": {1}, "faraid_step_khilaf": {2}, "ikhtiyar_of": {1}}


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
    errors += holder_case(ar)
    return errors


def holder_case(ar: dict[str, str]) -> list[str]:
    """٤: اسمُ القائل فاعلٌ مرفوع لا مجرور (D-286)."""
    errors = []
    for k, n in HOLDER_ARGS.items():
        if k not in ar:   # غيابُ المفتاح يكشفه بناءُ التطبيق؛ وهذا فحصُ صياغةٍ لا وجود
            continue
        i = ar[k].find(f"%{n}$s")
        if i < 0 or not HOLDER_BEFORE.search(ar[k][:i]):
            errors.append(f"{k}: اسمُ القائل (%{n}$s) لا يأتي فاعلاً بعد «قاله/قال به» فقد يُجرّ وهو مرفوع: {ar[k]}")
    if re.search(r"ين(?:\s|$)", ar.get(HOLDER_FALLBACK, "")):
        errors.append(f"{HOLDER_FALLBACK}: البديلُ العامّ مجرورٌ وهو يحلّ محلّ القائل المرفوع: {ar[HOLDER_FALLBACK]}")
    for k, v in ar.items():
        for m in GOVERNS_GENITIVE.finditer(v):
            if int(m.group(1)) not in INVARIANT_ARGS.get(k, set()):
                errors.append(f"{k}: وسيطٌ بعد جارٍّ أو ظرفٍ أو مضاف — إن كان اسمَ قائلٍ جُرَّ وهو مرفوع "
                              f"(أعد الصياغة، أو أضفه إلى INVARIANT_ARGS إن كان اسمَ مذهبٍ أو عَلَمٍ مفرد): {v}")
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
