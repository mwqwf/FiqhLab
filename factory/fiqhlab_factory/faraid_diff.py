"""المقارنة التفاضلية بين حلّال المواريث (Kotlin) والتنفيذ الثاني المستقلّ (`faraid_ref`) — MW.4 · P-015 A5.

ثلاث خطوات:
1. `gen`: يولّد مسائلَ كثيرة بمولّدٍ حتميٍّ ببذرة (xorshift64* مكتوبٌ هنا، فلا يتغيّر بتغيّر إصدار بايثون)
   إلى `qa/fixtures/faraid_diff/problems.jsonl` (مودَعٌ، ويحرسه اختبارٌ يعيد توليده ويطابقه).
2. اختبار JVM ‏`DifferentialExportTest` (ضمن `:plugins:faraid:test` في `check.sh`) يحلّ كلَّ مسألةٍ
   — ومسائلَ المجموعة الذهبية — بلا مذهب وبالمذاهب الأربعة، ويكتب الناتج إلى
   `plugins/faraid/build/faraid_diff/kotlin.jsonl`.
3. `compare`: يحلّها هنا ويقارن **كسراً بكسر** (نصيبُ كل رأسٍ من التركة، وبيتُ المال، ورمزُ ما لا يُدعم،
   ورموزُ الخلاف، والمصحّ)، ويكتب التقرير `qa/faraid_diff/report.md`، ويسقط إن وُجد فرقٌ غيرُ معلَّل.

الفروقُ المعلَّلة في `KNOWN` أدناه: كلُّ صنفٍ منها بحكمه (أيُّ التنفيذين على خطأ) وتعليله من القاعدة.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path

from . import faraid_ref as fr

ROOT = Path(__file__).resolve().parents[2]
PROBLEMS = ROOT / "qa/fixtures/faraid_diff/problems.jsonl"
GOLDEN = ROOT / "qa/fixtures/faraid_golden/cases.jsonl"
KOTLIN_OUT = ROOT / "plugins/faraid/build/faraid_diff/kotlin.jsonl"
REPORT = ROOT / "qa/faraid_diff/report.md"
SEED = 20261001
COUNT = 10_000
MADHAHIB = (None,) + fr.MADHAHIB


# ── المولّد ─────────────────────────────────────────────────────────────────────────
class Rng:
    """xorshift64*: حتميٌّ بالبذرة ومستقلٌّ عن `random` في بايثون (تغيّرت خوارزميّاته بين الإصدارات)."""
    MASK = (1 << 64) - 1

    def __init__(self, seed):
        self.s = (seed or 1) & self.MASK

    def next(self):
        x = self.s
        x ^= (x >> 12)
        x ^= (x << 25) & self.MASK
        x ^= (x >> 27)
        self.s = x
        return (x * 0x2545F4914F6CDD1D) & self.MASK

    def below(self, n):
        return (self.next() >> 11) % n

    def pick(self, seq):
        return seq[self.below(len(seq))]


# أقصى عددٍ لكل صنف (المتعدّدون حتى أربعة؛ وولدُ الأم حتى ثلاثة؛ ومَن لا يتعدّد واحد)
def _max_count(h):
    if h in fr.SINGLE:
        return 1
    if h == "MAT_SIBLING":
        return 3
    return 4


# أنويةٌ تستهدف مواضعَ الدقّة والخلاف، يُضاف إليها وارثٌ أو اثنان عشوائياً
CORES = (
    {"GRANDFATHER": 1, "FULL_BROTHER": 1},
    {"GRANDFATHER": 1, "FULL_SISTER": 1},
    {"GRANDFATHER": 1, "FULL_SISTER": 1, "PAT_BROTHER": 1},
    {"GRANDFATHER": 1, "FULL_SISTER": 2, "PAT_SISTER": 1},
    {"GRANDFATHER": 1, "PAT_BROTHER": 2},
    {"GRANDFATHER": 1, "PAT_SISTER": 1, "DAUGHTER": 1},
    {"HUSBAND": 1, "MOTHER": 1, "GRANDFATHER": 1, "FULL_SISTER": 1},              # الأكدرية
    {"HUSBAND": 1, "MOTHER": 1, "GRANDFATHER": 1, "PAT_SISTER": 1},
    {"HUSBAND": 1, "MOTHER": 1, "GRANDFATHER": 1, "MAT_SIBLING": 2, "PAT_BROTHER": 1},   # المالكيّة
    {"HUSBAND": 1, "MOTHER": 1, "GRANDFATHER": 1, "MAT_SIBLING": 2, "FULL_BROTHER": 1},  # شبهها
    {"HUSBAND": 1, "MOTHER": 1, "MAT_SIBLING": 2, "FULL_BROTHER": 1},                   # المشرّكة
    {"HUSBAND": 1, "GRANDMOTHER_MAT": 1, "MAT_SIBLING": 2, "FULL_BROTHER": 1},
    {"HUSBAND": 1, "MOTHER": 1, "FATHER": 1},                                          # العمريّتان
    {"WIFE": 1, "MOTHER": 1, "FATHER": 1},
    {"FATHER": 1, "GRANDMOTHER_PAT": 1},                                               # أمّ الأب مع ابنها
    {"DAUGHTER": 1, "MOTHER": 1},                                                      # الردّ
    {"DAUGHTER": 2, "SON_DAUGHTER": 1, "SON_SON_LOWER": 1},                            # القريب المبارك
    {"DAUGHTER": 1, "SON_DAUGHTER": 1},
    {"FULL_SISTER": 1, "PAT_SISTER": 1},
    {"DAUGHTER": 1, "FULL_SISTER": 1, "PAT_BROTHER": 1},
    {"DAUGHTER": 1, "PAT_SISTER": 1, "FULL_NEPHEW": 1},
    {"HUSBAND": 1, "FULL_SISTER": 2, "MAT_SIBLING": 2, "MOTHER": 1},                    # عولٌ إلى عشرة
    {"WIFE": 1, "DAUGHTER": 2, "FATHER": 1, "MOTHER": 1},                              # المنبرية
)


def _canon(heirs):
    return tuple(sorted(heirs.items()))


def _valid(heirs):
    try:
        fr.validate(heirs)
        return True
    except ValueError:
        return False


def _add_random(rng, heirs, pool, k):
    for _ in range(k):
        h = rng.pick(pool)
        if h in ("HUSBAND", "WIFE") and ({"HUSBAND", "WIFE"} & set(heirs)):
            continue
        if h in heirs:
            continue
        heirs[h] = 1 + rng.below(_max_count(h))


def generate(count=COUNT, seed=SEED):
    """مسائلُ فريدةٌ صحيحة: نصفُها عشوائيٌّ محض، ونحو ثلثها حول الأنوية، والباقي بذوي أرحام."""
    rng = Rng(seed)
    seen, out = set(), []
    while len(out) < count:
        r = rng.below(10)
        heirs = {}
        if r < 5:
            _add_random(rng, heirs, fr.NASAB, 1 + rng.below(6))
        elif r < 9:
            heirs = dict(rng.pick(CORES))
            for h in list(heirs):
                if h not in fr.SINGLE and rng.below(3) == 0:
                    heirs[h] = 1 + rng.below(_max_count(h))
            _add_random(rng, heirs, fr.NASAB, rng.below(3))
        else:
            _add_random(rng, heirs, fr.NASAB, rng.below(3))
            _add_random(rng, heirs, fr.ARHAM, 1 + rng.below(2))
        if not heirs or not _valid(heirs):
            continue
        key = _canon(heirs)
        if key in seen:
            continue
        seen.add(key)
        out.append({"id": f"d{len(out) + 1:05d}", "heirs": dict(key)})
    return out


def dump_problems(problems):
    return "".join(json.dumps(p, ensure_ascii=False, separators=(",", ":")) + "\n" for p in problems)


def load_problems():
    """المسائل المولَّدة ومسائلُ المجموعة الذهبية (غيرُ مجهولة الحال؛ فالتقديرُ خارج نطاق المرجع)."""
    probs = [json.loads(line) for line in PROBLEMS.read_text(encoding="utf-8").splitlines() if line.strip()]
    for line in GOLDEN.read_text(encoding="utf-8").splitlines():
        if line.strip():
            c = json.loads(line)
            if "majhul" not in c:
                p = {"id": c["id"], "heirs": c["heirs"]}
                if c.get("wasait"):
                    p["wasait"] = c["wasait"]          # عددُ المُدلى بهم لفروع ذوي الأرحام
                probs.append(p)
    return probs


# ── المقارنة ────────────────────────────────────────────────────────────────────────
def kotlin_view(row, heirs):
    """صفُّ Kotlin بالصورة نفسها: نصيبُ الرأس كسراً من التركة."""
    if row.get("err"):
        return {"err": row["err"]}
    if row.get("u"):
        return {"u": row["u"]}
    c = row["c"]
    return {
        "per_head": {h: F(row["s"].get(h, 0), c) for h in heirs},
        "bayt": F(row.get("b", 0), c),
        "khilaf": frozenset(row.get("k", [])),
        "corrected": c,
    }


def diff_one(heirs, m, row, wasait=None):
    """قائمةُ الفروق بين التنفيذين لمسألةٍ ومذهب، أو `None` إن كانت خارج نطاق المرجع."""
    py = fr.solve(heirs, m, wasait)
    if py.out_of_scope:
        return None
    kv = kotlin_view(row, heirs)
    if "err" in kv:
        return [("err", kv["err"], None)]
    if py.unsupported or "u" in kv:
        if py.unsupported != kv.get("u"):
            return [("unsupported", kv.get("u"), py.unsupported)]
        return []
    out = []
    for h in sorted(heirs):
        if kv["per_head"][h] != py.per_head.get(h, F(0)):
            out.append(("share:" + h, kv["per_head"][h], py.per_head.get(h, F(0))))
    if kv["bayt"] != py.bayt_al_mal:
        out.append(("bayt_al_mal", kv["bayt"], py.bayt_al_mal))
    if kv["khilaf"] != py.khilaf:
        out.append(("khilaf", sorted(kv["khilaf"]), sorted(py.khilaf)))
    if not out and kv["corrected"] != py.corrected:
        out.append(("corrected", kv["corrected"], py.corrected))
    return out


# ── الفروق المعلَّلة: (الرمز، المحمول، الحكم، التعليل) ─────────────────────────────────
# `wrong`: أيُّ التنفيذين على خطأ (`kotlin` · `python` · `none` = اصطلاحٌ لا خطأ). وكلُّ صنفٍ هنا
# مسجَّلٌ في FAILED_EXPERIMENTS/STATE بتفصيله؛ وما لم يطابقه صنفٌ يُسقط الفحص.
def _malikiyya_maa_akhawat(heirs, m, diffs):
    """المالكيّة وفي الإخوة العصبة أختٌ: المرجعُ يطبّقها والحلّالُ يشترط خلوَّها من الأخوات."""
    kh = [d for d in diffs if d[0] == "khilaf"]
    return (m == "MALIKI" and kh and fr.K_MALIKIYYA in kh[0][2] and fr.K_MALIKIYYA not in kh[0][1]
            and (heirs.get("FULL_SISTER", 0) + heirs.get("PAT_SISTER", 0)) > 0
            and all(d[0] in ("khilaf", "share:GRANDFATHER") or d[0].startswith("share:")
                    and d[0][6:] in ("FULL_BROTHER", "FULL_SISTER", "PAT_BROTHER", "PAT_SISTER") for d in diffs))


KNOWN: list = [
    {
        "code": "MALIKIYYA_MAA_AKHAWAT",
        "wrong": "Kotlin (مرجَّحٌ بالعلّة؛ ⏳ يُحسم بموضعٍ من الخرشي/الدردير SRC-007 قبل الإصلاح)",
        "why": (
            "زوجٌ وأمٌّ (أو جدّة) وجدٌّ وولدا أمٍّ فأكثر وإخوةٌ عصبةٌ **فيهم أخت**: أختٌ مع أخيها (شقيقين أو لأب)، "
            "أو أختٌ لأبٍ مع الشقيق. الحلّال (`Faraid.kt`، شرط `malikiyya`) يشترط `n(FULL_SISTER) + n(PAT_SISTER) == 0` "
            "فيرجع إلى قول زيد (للجدّ السدس، وللإخوة السدس)؛ والمرجعُ يطبّق المالكيّة (للجدّ الثلث، ويسقط الإخوة). "
            "**علّةُ مالكٍ** كما في شرح الحلّال نفسه: «لولا الجدُّ لأخذ ولدُ الأم الثلث ولم يبقَ للإخوة شيء، فالجدُّ حجبهم "
            "فأخذ ما كان لهم» — وهي قائمةٌ بعينها هنا: الأختُ مع أخيها عصبةٌ بالغير لا فرضَ لها، والأختُ لأبٍ محجوبةٌ "
            "بالشقيق، فلولا الجدُّ لم يرثوا شيئاً (1/2 + 1/6 + 1/3 = 1). أمّا الشقيقةُ مع الأخ لأب فلها النصفُ فرضاً "
            "لولا الجدّ (تعول)، فليست مالكيّةً — وفيها يتّفق التنفيذان. فالمرجَّح أنّ شرط الحلّال أضيقُ من العلّة، "
            "لكنّ نصَّ «الإخوة لأب» في المختصر يُذكر بالذكور، فلا يُصلَح الحلّال قبل موضعٍ صريحٍ من شروح خليل "
            "(الخرشي SRC-007 أو الدردير والدسوقي) في المالكيّة مع الأخوات."
        ),
        "when": _malikiyya_maa_akhawat,
    },
]


def classify(heirs, m, diffs):
    for k in KNOWN:
        if k["when"](heirs, m, diffs):
            return k["code"]
    return None


def _fmt(v):
    if isinstance(v, F):
        return str(v)
    return str(v)


def run_compare(kotlin_path=KOTLIN_OUT, report_path=REPORT):
    probs = load_problems()
    rows = defaultdict(dict)
    for line in Path(kotlin_path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            rows[r["id"]][r["m"]] = r
    stats = Counter()
    known = defaultdict(list)
    unknown = []
    for p in probs:
        for m in MADHAHIB:
            row = rows.get(p["id"], {}).get(m)
            if row is None:
                unknown.append((p, m, [("missing", "لا صفَّ من Kotlin", None)]))
                continue
            if ({h: k for h, k in row.get("h", {}).items() if k > 0} != {h: k for h, k in p["heirs"].items() if k > 0}
                    or row.get("w", {}) != p.get("wasait", {})):
                unknown.append((p, m, [("stale", "صفُّ Kotlin لمسألةٍ أخرى: ناتجٌ قديم", row.get("h"))]))
                continue
            d = diff_one(p["heirs"], m, row, p.get("wasait"))
            if d is None:
                stats["excluded"] += 1
                continue
            stats["compared"] += 1
            if not d:
                stats["agree"] += 1
                continue
            code = classify(p["heirs"], m, d)
            if code:
                known[code].append((p, m, d))
            else:
                unknown.append((p, m, d))
    stats["problems"] = len(probs)
    stats["known"] = sum(len(v) for v in known.values())
    stats["unknown"] = len(unknown)
    Path(report_path).parent.mkdir(parents=True, exist_ok=True)
    Path(report_path).write_text(render_report(stats, known, unknown), encoding="utf-8")
    return stats, known, unknown


def render_report(stats, known, unknown):
    L = ["# تقرير المقارنة التفاضلية للمواريث (MW.4)", "",
         "> مولَّدٌ آلياً بـ`python -m fiqhlab_factory.faraid_diff compare` (يُشغَّل في `scripts/check.sh`). لا يُحرَّر باليد.", "",
         f"- المسائل: **{stats['problems']}** ({COUNT} مولَّدة بالبذرة {SEED} + المجموعة الذهبية غيرُ مجهولة الحال)",
         f"- الأزواج المقارنة (مسألة × مذهب، والمذاهب: بلا مذهب + الأربعة): **{stats['compared']}**",
         f"- المستثناة (خارج نطاق المرجع: توريث ذوي الأرحام): {stats['excluded']}",
         f"- الاتفاق التامّ: **{stats['agree']}**",
         f"- فروقٌ معلَّلة: **{stats['known']}** · فروقٌ غيرُ معلَّلة: **{stats['unknown']}**", ""]
    for k in KNOWN:
        items = known.get(k["code"], [])
        L += [f"## {k['code']} — {len(items)} زوجاً · الخطأ في: {k['wrong']}", "", k["why"], ""]
        for p, m, d in items[:5]:
            L.append(f"- `{p['id']}` {json.dumps(p['heirs'], ensure_ascii=False)} · {m}: "
                     + "؛ ".join(f"{a} Kotlin={_fmt(b)} المرجع={_fmt(c)}" for a, b, c in d))
        L.append("")
    if unknown:
        L += ["## فروقٌ غيرُ معلَّلة", ""]
        for p, m, d in unknown[:200]:
            L.append(f"- `{p['id']}` {json.dumps(p['heirs'], ensure_ascii=False)} · {m}: "
                     + "؛ ".join(f"{a} Kotlin={_fmt(b)} المرجع={_fmt(c)}" for a, b, c in d))
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="المقارنة التفاضلية للمواريث (MW.4)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("gen", help="توليد المسائل إلى qa/fixtures/faraid_diff/problems.jsonl")
    c = sub.add_parser("compare", help="مقارنة ناتج Kotlin بالمرجع وكتابة التقرير")
    c.add_argument("--kotlin", default=str(KOTLIN_OUT))
    a = ap.parse_args(argv)
    if a.cmd == "gen":
        PROBLEMS.parent.mkdir(parents=True, exist_ok=True)
        PROBLEMS.write_text(dump_problems(generate()), encoding="utf-8")
        print(f"✓ {COUNT} مسألة ← {PROBLEMS.relative_to(ROOT)}")
        return 0
    if not Path(a.kotlin).exists():
        print(f"⛔ لا ناتجَ من Kotlin في {a.kotlin}: شغّل :plugins:faraid:test أولاً", file=sys.stderr)
        return 2
    stats, known, unknown = run_compare(a.kotlin)
    print(f"المقارنة التفاضلية: {stats['compared']} زوجاً · اتفاق {stats['agree']} · معلَّل {stats['known']}"
          f" · غيرُ معلَّل {stats['unknown']} · مستثنى {stats['excluded']} ← {REPORT.relative_to(ROOT)}")
    if unknown:
        for p, m, d in unknown[:10]:
            print(f"  ⛔ {p['id']} {p['heirs']} {m}: {d}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
