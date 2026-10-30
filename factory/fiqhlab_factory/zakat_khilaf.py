"""جسرُ أوجه الزكاة إلى المصادر (MZ · §ك المعيار ٢ · D-199 · D-226 · INV-01).

كلُّ وجهٍ مذهبيٍّ في محرّك الزكاة (‏`Awjuh.kt`: 21 مفتاحاً `zakat.*`) تُسند فيه قيمةٌ إلى مذهبٍ في
`MadhahibGhayrMarbuta.kt`؛ وتلك النسبةُ كُتبت من حفظٍ عامٍّ لا من موضع. فهذا الجسرُ يربط كلَّ
(مفتاح × مذهب) — 21 × 4 = 84 — بقولٍ من حزمة `zakat` رتبتُه ≥R2 **يشهد للقيمة نفسها التي يُسندها
المحرّك**، أو يسجّل غيابَ الربط بسببٍ مكتوب. والمحرّكُ (‏`ZakatRabt` في `plugins/zakat`) لا يعرض للمستخدم
ناتجاً حسمه وجهٌ إلا إن كان مربوطاً هنا.

هو **قالبُ جسر المواريث نفسُه** (`faraid_khilaf`، MW.0 · D-201): الصفوفُ بالصيغة ذاتها (‏`KhilafLink`،
`links` · `unlinked` · `candidates`)، والفحصُ العامّ بـ`faraid_khilaf.check` حرفاً، والترقيةُ بـ`relink`
نفسها، والورقةُ العمياء بـ`corroborate_sheet export-bridge zakat` بلا تعديل. والفرقُ ثلاثة:
1. الرموزُ مفاتيحُ `Awjuh.kt` (لا ثوابتُ `khilaf:*`) ونطاقُ كلّ صفٍّ المذاهبُ الأربعةُ كلُّها.
2. كلُّ ربطٍ ومرشّحٍ يحمل `value`: قيمةَ الوجه التي يشهد لها القول. ⛔ ويجب أن تساوي قيمةَ المحرّك لذلك
   المذهب في `MadhahibGhayrMarbuta.kt` — فلا يُربط قولٌ يشهد لغير ما يحسبه المحرّك (ذلك تصحيحٌ للجدول أوّلاً)،
   ولا يُربط مذهبٌ لا يُسند إليه المحرّكُ قيمة (`null`).
3. المسائلُ والأقوالُ من مدوّنة الزكاة وحدها (‏`masala:zakat.*`).

**ما يمنع (أخطاء، فتمنع بناءَ الحزمة):** ما يمنعه جسرُ المواريث كلُّه، ومعه: صفٌّ نطاقُه غيرُ المذاهب الأربعة ·
ربطٌ أو مرشّحٌ بلا `value` أو بقيمةٍ ليست من قيم الوجه أو تخالف قيمةَ المحرّك أو لمذهبٍ قيمتُه `null` ·
مسألةٌ من غير الزكاة.
**ما يُبلَّغ ولا يمنع:** (مفتاح × مذهب) بلا ربطٍ بسببه · مرشّحٌ بلغ R2 فيُرقّى بـ`relink`.

⛔ لا تخمين: المرشّحُ قولٌ قُرئ نصُّه ومقتطفُه من المخزن فشهد للقيمة؛ وما لم يشهد يبقى بلا ربطٍ بسببه.

تشغيل: python -m fiqhlab_factory.zakat_khilaf
       python -m fiqhlab_factory.zakat_khilaf relink [--dry-run]
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from . import faraid_khilaf as fk
from .claims import ROOT, Corpus

MAP = ROOT / "claims" / "zakat" / "khilaf_map.jsonl"
KT_DIR = ROOT / "plugins" / "zakat" / "src" / "main" / "kotlin" / "app" / "fiqhlab" / "packs" / "zakat"
AWJUH_KT = KT_DIR / "Awjuh.kt"
TABLE_KT = KT_DIR / "MadhahibGhayrMarbuta.kt"
MADHAHIB = fk.MADHAHIB   # ترتيبُ أعمدة `row(...)` في الجدول: حنفيّ · مالكيّ · شافعيّ · حنبليّ
PREFIX = "masala:zakat."

_WAJH_RE = re.compile(r'val (\w+) = Wajh\("(zakat\.[a-z0-9_]+)", listOf\(([^)]*)\)\)')
_ROW_RE = re.compile(r'Awjuh\.(\w+)\.key to row\(([^)]*)\)')


def engine(awjuh_kt: str | None = None, table_kt: str | None = None) -> tuple[dict[str, tuple[str, ...]],
                                                                             dict[str, dict[str, str | None]]]:
    """(قيمُ كلّ وجه، قيمةُ المحرّك لكلّ وجهٍ × مذهب) من مصدر Kotlin نفسه — لا نسخةَ ثالثة تنحرف."""
    a = AWJUH_KT.read_text(encoding="utf-8") if awjuh_kt is None else awjuh_kt
    t = TABLE_KT.read_text(encoding="utf-8") if table_kt is None else table_kt
    names, values = {}, {}
    for name, key, vals in _WAJH_RE.findall(a):
        names[name] = key
        values[key] = tuple(re.findall(r'"([A-Z0-9_]+)"', vals))
    table: dict[str, dict[str, str | None]] = {}
    for name, args in _ROW_RE.findall(t):
        cells = [None if x.strip() == "null" else x.strip().strip('"') for x in args.split(",")]
        if name in names and len(cells) == len(MADHAHIB):
            table[names[name]] = dict(zip(MADHAHIB, cells))
    return values, table


def codes_of(values: dict[str, tuple[str, ...]]) -> dict[str, str]:
    """رموزُ الجسر بصيغة `faraid_khilaf`: كلُّ مفتاح وجهٍ رمزُ خلاف."""
    return {k: "khilaf" for k in values}


def check(rows: list[dict], c: Corpus, values: dict[str, tuple[str, ...]] | None = None,
          table: dict[str, dict[str, str | None]] | None = None) -> dict:
    if values is None or table is None:
        values, table = engine()
    r = fk.check(rows, c, codes_of(values))
    errors = r["errors"]
    for row in rows:
        key = row.get("code")
        if key not in values:
            continue
        if sorted(row.get("madhahib") or []) != sorted(MADHAHIB):
            errors.append(f"{key}: نطاقُ الصفّ يجب أن يكون المذاهبَ الأربعة {MADHAHIB}")
        for mid in row.get("masail") or []:
            if not mid.startswith(PREFIX):
                errors.append(f"{key}: المسألة {mid} ليست من الزكاة")
        entries = [(m, x, "ربط") for m, ls in (row.get("links") or {}).items() for x in ls or []]
        entries += [(x.get("madhhab", ""), x, "مرشّح") for x in row.get("candidates") or []]
        for m, x, kind in entries:
            v, want = x.get("value"), (table.get(key) or {}).get(m)
            where = f"{key}@{m}: {kind} {x.get('qawl_id')}"
            if not x.get("masala_id", "").startswith(PREFIX):
                errors.append(f"{where} من مسألةٍ ليست من الزكاة")
            if v is None:
                errors.append(f"{where} بلا value (قيمةُ الوجه التي يشهد لها)")
            elif v not in values[key]:
                errors.append(f"{where}: القيمة {v} ليست من قيم الوجه {values[key]}")
            elif want is None:
                errors.append(f"{where}: المحرّك لا يُسند لهذا المذهب قيمةً (null) — لا ربطَ قبل تصحيح الجدول")
            elif v != want:
                errors.append(f"{where} يشهد لـ{v} والمحرّك يحسب {want} — يُصحَّح الجدولُ أو يُترك بلا ربط")
    r["stats"]["engine_awjuh"] = len(values)
    r["stats"]["engine_null"] = sum(1 for k in values for m in MADHAHIB if (table.get(k) or {}).get(m) is None)
    r["stats"]["candidates"] = sum(len(row.get("candidates") or []) for row in rows)
    return r


def guard(c: Corpus, path: Path = MAP) -> list[str]:
    """أخطاءُ السلامة وحدها (تمنع بناءَ حزمة الزكاة)؛ والفجواتُ تقرير — والمحرّكُ يحجب غيرَ المربوط بنفسه."""
    rows, errs = fk.load_map(path)
    return errs + check(rows, c)["errors"]


def report(c: Corpus | None = None, path: Path = MAP) -> dict:
    if c is None:
        from .pack import pack_corpus
        c = pack_corpus("zakat")
    rows, errs = fk.load_map(path)
    r = check(rows, c)
    r["errors"] = errs + r["errors"]
    s = r["stats"]
    print("— جسرُ أوجه الزكاة إلى المصادر (MZ · المعيار ٢) —")
    print(f"  المحرّك: {s['engine_awjuh']} وجهاً × {len(MADHAHIB)} مذاهب = {s['pairs']} زوجاً"
          f" (منها {s['engine_null']} لا يُسند فيها المحرّكُ قيمة) · صفوفُ الجسر: {s['rows']}")
    print(f"  (مفتاح × مذهب) مربوط {s['pairs_linked']} من {s['pairs']} بقولٍ ≥{fk.MIN_RANK} في الحزمة"
          f" ({s['pairs_linked_corpus']} في المدوّنة) · أوجهٌ مربوطةٌ كلُّها {s['codes_full']} · جزئياً"
          f" {s['codes_partial']} · بلا ربط {s['codes_unlinked']} · مرشّحون محرَّرون {s['candidates']}")
    for code in r["missing_rows"]:
        print(f"  ⚠️ {code}: وجهٌ في المحرّك بلا صفٍّ في الجسر")
    for code, m, why in r["unlinked"]:
        print(f"  · {code}@{m}: {why}")
    for x in r["dropped"] + r["upgradable"]:
        print(f"  ⚠️ {x}")
    for e in r["errors"]:
        print(f"  ✗ {e}")
    if not r["errors"]:
        print("  ✓ لا ربطَ إلى معرّفٍ غائب ولا إلى قولٍ دون R2 ولا إلى قيمةٍ يخالفها المحرّك")
    return r


def relink_main(dry_run: bool = False, path: Path = MAP, c: Corpus | None = None) -> dict:
    """ترقيةُ المرشّحين المحرَّرين الذين بلغوا ≥R2 — بأداة المواريث نفسها، وبفحص الزكاة قبلها وبعدها."""
    if c is None:
        from .pack import pack_corpus
        c = pack_corpus("zakat")
    rows, errs = fk.load_map(path)
    if errs:
        raise SystemExit("✗ الجسرُ معطوب فلا يُرقّى:\n" + "\n".join(errs[:5]))
    before = check(rows, c)
    new, promoted, review = fk.relink(rows, c)
    after = check(new, c)
    if set(after["errors"]) - set(before["errors"]):
        raise SystemExit("✗ الترقيةُ تُحدث أخطاءً فلم يُكتب شيء:\n"
                         + "\n".join(sorted(set(after["errors"]) - set(before["errors"]))[:10]))
    if promoted and not dry_run:
        fk.write_map(new, path)
    b, a = before["stats"]["pairs_linked"], after["stats"]["pairs_linked"]
    print(f"✓ relink: رُقّي {len(promoted)} ربطاً — (مفتاح × مذهب) مربوط {b} ⇐ {a} من {after['stats']['pairs']}"
          + (" (تجربةٌ بلا كتابة)" if dry_run else ""))
    for p in promoted:
        print(f"  + {p['code']}@{p['madhhab']}: {p['qawl_id']} ({p['trust']})")
    for x in review:
        print(f"  ⚠️ {x}")
    return {"promoted": promoted, "review": review, "before": b, "after": a}


def main(argv: list[str]) -> int:
    if argv and argv[0] == "relink":
        relink_main(dry_run="--dry-run" in argv)
        return 0
    return 1 if report()["errors"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
