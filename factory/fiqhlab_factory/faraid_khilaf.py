"""جسرُ الخلاف إلى المصادر في الحلّال (MW.0 · P-015 §ج · المعيار A8 · D-144(٣) · INV-01).

كلُّ رمزٍ يُخرجه حلّالُ المواريث في `Solution.khilaf` (‏`khilaf:*`) يُحسم به موضعُ خلافٍ بمذهبٍ
مسمّى؛ والحكمُ بلا مصدرٍ ممنوعٌ حتى في الحساب. فهذا الملفّ يحرس الجسرَ المحرَّر يدوياً
`claims/faraid/khilaf_map.jsonl`: لكل رمزٍ صفٌّ يربطه — **لكل مذهبٍ يُخرجه فيه الحلّال** — بقولٍ
موجودٍ في المدوّنة (‏`masala_id` + `qawl_id`) رتبتُه ≥R2، مع سببٍ مكتوب. وما لا يُربط يبقى مسجَّلاً
بلا ربطٍ **صراحةً** وبسببه، ولا يُخترع له ربط.

ورموزُ `Unsupported` (ما يُعلنه الحلّال ولا يحسمه بلا مذهب) تُحال إلى **مسائل الموضع** لا إلى قولٍ واحد.

**ما يمنع (أخطاء):** صفٌّ معطوب · رمزٌ مكرّر · رمزٌ لا يعرفه الحلّال (صفٌّ متقادم) · ربطٌ إلى معرّفٍ غير
موجود · قولٌ ليس من المسألة المسمّاة أو من غير المذهب المسمّى · قولٌ دون R2 · مسألةٌ متقاعدة ·
مذهبٌ بلا ربطٍ ولا سببٍ مسجَّل.
**ما يُبلَّغ ولا يمنع (تقرير):** رمزٌ في الحلّال بلا صفّ · (رمز × مذهب) بلا ربط · ربطٌ سقط قولُه أو مسألتُه
من الحزمة · مرشّحٌ دون R2 بلغ R2 فيُرقّى إلى ربط.

⛔ **لماذا لا تمنع الفجواتُ الإصدارَ الآن:** شاشةُ الحلّال محبوسةٌ في `dev` (D-041) فلا يرى مستخدمُ الإصدار
رمزاً واحداً؛ وA8 شرطُه «100٪ قبل أيّ عرضٍ خارج `dev`» — فيصير اكتمالُ الربط مانعاً مع MW.7 حين تخرج
الشاشة. أمّا سلامةُ ما رُبط فتمنع من اليوم: ربطٌ كاذبٌ أسوأ من غيابه.

تشغيل: python -m fiqhlab_factory.faraid_khilaf
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from .claims import ROOT, Corpus

MAP = ROOT / "claims" / "faraid" / "khilaf_map.jsonl"
_KT_DIR = ROOT / "plugins" / "faraid" / "src" / "main" / "kotlin" / "app" / "fiqhlab" / "packs" / "faraid"
HEIRS_KT = _KT_DIR / "Heirs.kt"
# MW.2: رموزُ قسمة التركة (`Tarika.kt`) وموانعِ الإرث (`Mawani.kt`) تدخل الجسرَ أيضاً — فلا يبقى رمزٌ يُخرجه الباب بلا صفّ
SOLVER_KT = (HEIRS_KT, _KT_DIR / "Tarika.kt", _KT_DIR / "Mawani.kt")
ENTITY = "KhilafLink"
MADHAHIB = ("hanafi", "maliki", "shafii", "hanbali")
RANKS = ["R0", "R1", "R2", "R3", "R3+", "R4"]
MIN_RANK = "R2"

_KHILAF_RE = re.compile(r'const\s+val\s+\w+\s*=\s*"(khilaf:[a-z0-9_]+)"')
_ENUM_RE = re.compile(r"enum\s+class\s+(?:Tarika)?Unsupported\s*\{(.*?)\}", re.S)
# خطواتٌ ليست موضعَ خلافٍ ولا امتناعاً (‏`tarika:*` · `mani:*`): تُحال إلى مسائلها أو يُسجَّل سببُ غيابها
_STEP_RE = re.compile(r'const\s+val\s+\w+\s*=\s*"((?:tarika|mani):[a-z0-9_]+)"')


def solver_codes(kotlin: str | None = None) -> dict[str, str]:
    """رموزُ الحلّال من مصدره نفسه (‏`Heirs.kt` و`Tarika.kt` و`Mawani.kt`): `khilaf:*` من الثوابت،
    و`unsupported:<NAME>` من تعدادَي `Unsupported` و`TarikaUnsupported`، و`tarika:*`/`mani:*` خطوات (‏kind=step)."""
    text = "\n".join(p.read_text(encoding="utf-8") for p in SOLVER_KT if p.exists()) if kotlin is None else kotlin
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    out = {c: "khilaf" for c in _KHILAF_RE.findall(text)}
    out |= {c: "step" for c in _STEP_RE.findall(text)}
    for m in _ENUM_RE.finditer(text):
        body = re.sub(r"//[^\n]*", "", m.group(1))
        out |= {f"unsupported:{n}": "unsupported" for n in re.findall(r"\b([A-Z][A-Z0-9_]*)\b", body)}
    return out


def load_map(path: Path = MAP) -> tuple[list[dict], list[str]]:
    rows, errors = [], []
    if not path.exists():
        return rows, [f"{path.name}: غير موجود"]
    for n, ln in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not ln.strip():
            continue
        try:
            r = json.loads(ln)
        except json.JSONDecodeError as e:
            errors.append(f"{path.name}:{n}: JSON معطوب ({e})")
            continue
        if r.get("entity") != ENTITY or not isinstance(r.get("code"), str):
            errors.append(f"{path.name}:{n}: صفٌّ بلا entity={ENTITY} أو بلا code")
            continue
        rows.append(r)
    return rows, errors


def _rank_ok(trust: str | None) -> bool:
    return trust in RANKS and RANKS.index(trust) >= RANKS.index(MIN_RANK)


def check(rows: list[dict], c: Corpus, codes: dict[str, str]) -> dict:
    """يفحص الجسر على المدوّنة `c` (ومدوّنتِها قبل إسقاطات الحزمة `c.origin` إن وُجدت)."""
    full = getattr(c, "origin", None) or c
    errors: list[str] = []
    linked: list[tuple[str, str]] = []
    linked_corpus: list[tuple[str, str]] = []   # مربوطٌ بقولٍ ≥R2 في المدوّنة وإن أسقطه البناءُ من الحزمة
    unlinked: list[tuple[str, str, str]] = []
    dropped: list[str] = []
    upgradable: list[str] = []
    seen: set[str] = set()

    def masala_err(code: str, mid: str) -> str | None:
        if full.types.get(mid) != "Masala":
            return f"{code}: المسألة {mid} غير موجودة في المدوّنة"
        if full.entities[mid].get("status") != "active":
            return f"{code}: المسألة {mid} ليست نشطة ({full.entities[mid].get('status')})"
        return None

    def qawl_err(code: str, madhhab: str, mid: str, qid: str) -> str | None:
        if e := masala_err(code, mid):
            return e
        if full.types.get(qid) != "Qawl":
            return f"{code}@{madhhab}: القول {qid} غير موجود في المدوّنة"
        q = full.entities[qid]
        if q["masala_id"] != mid:
            return f"{code}@{madhhab}: القول {qid} من مسألة {q['masala_id']} لا {mid}"
        if q["madhhab"] != madhhab:
            return f"{code}@{madhhab}: القول {qid} مذهبُه {q['madhhab']}"
        return None

    for r in rows:
        code, kind = r["code"], r.get("kind")
        if code in seen:
            errors.append(f"{code}: صفٌّ مكرّر")
            continue
        seen.add(code)
        if code not in codes:
            errors.append(f"{code}: رمزٌ لا يعرفه الحلّال (صفٌّ متقادم؟)")
            continue
        if kind != codes[code]:
            errors.append(f"{code}: kind={kind} والحلّال يجعله {codes[code]}")
            continue
        for mid in r.get("masail", []):
            if e := masala_err(code, mid):
                errors.append(e)
        if kind in ("unsupported", "step"):
            if not r.get("masail") and not (isinstance(r.get("unlinked"), str) and r["unlinked"].strip()):
                errors.append(f"{code}: بلا مسائلَ ولا سببٍ مسجَّل")
            continue
        scope = r.get("madhahib") or []
        links, why_not = r.get("links") or {}, r.get("unlinked") or {}
        if not scope or any(m not in MADHAHIB for m in scope):
            errors.append(f"{code}: madhahib يجب أن تكون من {MADHAHIB} وغيرَ فارغة")
            continue
        for m in set(links) | set(why_not):
            if m not in scope:
                errors.append(f"{code}: المذهب {m} خارج نطاق الرمز {scope}")
        for m in scope:
            ls = links.get(m) or []
            if ls and m in why_not:
                errors.append(f"{code}@{m}: مربوطٌ ومسجَّلٌ بلا ربط معاً")
            if not ls:
                if not str(why_not.get(m, "")).strip():
                    errors.append(f"{code}@{m}: بلا ربطٍ ولا سببٍ مسجَّل")
                else:
                    unlinked.append((code, m, why_not[m]))
                continue
            good_in_pack = good_in_corpus = False
            for link in ls:
                mid, qid = link.get("masala_id", ""), link.get("qawl_id", "")
                if not str(link.get("why", "")).strip():
                    errors.append(f"{code}@{m}: ربطٌ إلى {qid} بلا تبرير (why)")
                if e := qawl_err(code, m, mid, qid):
                    errors.append(e)
                    continue
                trust = full.entities[qid].get("trust")
                if not _rank_ok(trust):
                    errors.append(f"{code}@{m}: القول {qid} رتبتُه {trust} دون {MIN_RANK} — لا يُربط")
                    continue
                good_in_corpus = True
                if c.types.get(qid) != "Qawl" or c.types.get(mid) != "Masala":
                    dropped.append(f"{code}@{m}: {qid} أسقطه البناء من الحزمة")
                    continue
                good_in_pack = True
            if good_in_corpus:
                linked_corpus.append((code, m))
            if good_in_pack:
                linked.append((code, m))
            else:
                unlinked.append((code, m, "روابطُه كلُّها خارج الحزمة أو معطوبة"))
        for cand in r.get("candidates", []):
            m, mid, qid = cand.get("madhhab", ""), cand.get("masala_id", ""), cand.get("qawl_id", "")
            if m not in scope:
                errors.append(f"{code}: مرشّحٌ {qid} بمذهبٍ خارج النطاق ({m})")
                continue
            if e := qawl_err(code, m, mid, qid):
                errors.append(f"مرشّح: {e}")
                continue
            if _rank_ok(full.entities[qid].get("trust")):
                upgradable.append(f"{code}@{m}: المرشّح {qid} بلغ {full.entities[qid]['trust']} — يُرقّى إلى ربط")
    missing = sorted(set(codes) - seen)
    khilaf_rows = [r for r in rows if r.get("kind") == "khilaf" and r["code"] in codes]
    pairs = sum(len(r.get("madhahib") or []) for r in khilaf_rows)
    by_code: dict[str, int] = {}
    for code, _ in linked:
        by_code[code] = by_code.get(code, 0) + 1
    full_codes = [r["code"] for r in khilaf_rows if by_code.get(r["code"], 0) == len(r.get("madhahib") or [])]
    partial = [r["code"] for r in khilaf_rows if 0 < by_code.get(r["code"], 0) < len(r.get("madhahib") or [])]
    none = [r["code"] for r in khilaf_rows if not by_code.get(r["code"])]
    unsup = [r for r in rows if r.get("kind") == "unsupported" and r["code"] in codes]
    return {
        "errors": errors, "missing_rows": missing, "unlinked": unlinked, "dropped": dropped,
        "upgradable": upgradable,
        "stats": {
            "solver_khilaf": sum(1 for k in codes.values() if k == "khilaf"),
            "solver_unsupported": sum(1 for k in codes.values() if k == "unsupported"),
            "rows": len(rows), "pairs": pairs, "pairs_linked": len(linked),
            "pairs_linked_corpus": len(linked_corpus),
            "codes_full": len(full_codes), "codes_partial": len(partial), "codes_unlinked": len(none),
            "unsupported_with_masail": sum(1 for r in unsup if r.get("masail")),
            "unsupported_without": sum(1 for r in unsup if not r.get("masail")),
        },
    }


def guard(c: Corpus, rows_errors: tuple[list[dict], list[str]] | None = None,
          codes: dict[str, str] | None = None) -> list[str]:
    """أخطاءُ السلامة وحدها (تمنع `release_checks`)؛ الفجواتُ تقريرٌ لا مانع حتى MW.7 (انظر رأس الملف)."""
    rows, errs = rows_errors or load_map()
    return errs + check(rows, c, codes if codes is not None else solver_codes())["errors"]


def report(c: Corpus | None = None) -> dict:
    if c is None:
        from .pack import pack_corpus
        c = pack_corpus("faraid")
    rows, errs = load_map()
    r = check(rows, c, solver_codes())
    r["errors"] = errs + r["errors"]
    s = r["stats"]
    print("— جسرُ الخلاف إلى المصادر (MW.0 · A8) —")
    print(f"  الحلّال: {s['solver_khilaf']} رمزَ خلاف · {s['solver_unsupported']} رمزَ ما لا يُحسم · صفوف الجسر: {s['rows']}")
    print(f"  رموزُ الخلاف: مربوطةٌ كلُّها {s['codes_full']} · جزئياً {s['codes_partial']} · بلا ربط {s['codes_unlinked']}"
          f" — (رمز × مذهب) مربوط {s['pairs_linked']} من {s['pairs']} بقولٍ ≥{MIN_RANK} في الحزمة"
          f" ({s['pairs_linked_corpus']} في المدوّنة قبل إسقاطات البناء)")
    print(f"  رموزُ ما لا يُحسم: محالةٌ إلى مسائلها {s['unsupported_with_masail']} · بلا مسألة {s['unsupported_without']}")
    for code in r["missing_rows"]:
        print(f"  ⚠️ {code}: في الحلّال بلا صفٍّ في الجسر")
    for code, m, why in r["unlinked"]:
        print(f"  · {code}@{m}: موضعُ خلافٍ لم يُربط مصدرُه بعد — {why}")
    for x in r["dropped"] + r["upgradable"]:
        print(f"  ⚠️ {x}")
    for e in r["errors"]:
        print(f"  ✗ {e}")
    if not r["errors"]:
        print("  ✓ لا ربطَ إلى معرّفٍ غائب ولا إلى قولٍ دون R2")
    return r


def main(argv: list[str]) -> int:
    return 1 if report()["errors"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
