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

**والمناسخاتُ** (2026-10-27) بالخطوات نفسها: `gen` يولّد أيضاً `qa/fixtures/faraid_diff/munasakhat.jsonl`
(أولى وميّتٌ منها وورثتُه، ومالٌ وموقوفٌ صناعيّان)، ويصدّرها `DifferentialExportTest` إلى
`plugins/faraid/build/faraid_diff/kotlin_munasakhat.jsonl`، فتُقارَن الحالُ (لم تُحلّ الأولى · لا سهم · لم تُحلّ
الثانية) وسهامُ الميّت والنسبةُ والوفقُ والمضروبان والجامعةُ وسهمُ كلّ رأسٍ منها وبيتُ المال، وقسمةُ المال بها
(`Munasakhat.mal` ↔ `faraid_ref.munasakha_mal`). وفرقٌ مصدرُه فرقٌ معلَّلٌ في إحدى المسألتين يرث تعليلَه.

**وترتيبُ الحقوق قبل الإرث** (D-227): `gen` يولّد `qa/fixtures/faraid_diff/tarika.jsonl` (تركةٌ وتجهيزٌ ودينٌ مرسلٌ
ومتعلّقٌ بالعين، نصفُها يتزاحم فيه التجهيزُ والمتعلّقُ بالعين)، ويصدّرها `DifferentialExportTest` إلى
`plugins/faraid/build/faraid_diff/kotlin_tarika.jsonl`، فيُقارَن بـ`faraid_ref.huquq` الامتناعُ والمقضيُّ وغيرُ المقضيّ من
التجهيز والدين والباقي والاستغراقُ ورموزُ الترتيب (`HUQUQ_CODES`) بترتيبها. ولا فرقَ معلَّلاً هنا: كلُّ فرقٍ غيرُ معلَّل.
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
MUNASAKHAT = ROOT / "qa/fixtures/faraid_diff/munasakhat.jsonl"
KOTLIN_MUNASAKHAT = ROOT / "plugins/faraid/build/faraid_diff/kotlin_munasakhat.jsonl"
M_SEED = 20261027
M_COUNT = 2_000
TARIKA = ROOT / "qa/fixtures/faraid_diff/tarika.jsonl"
KOTLIN_TARIKA = ROOT / "plugins/faraid/build/faraid_diff/kotlin_tarika.jsonl"
T_SEED = 20261030
T_COUNT = 2_000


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


def generate_munasakhat(count=M_COUNT, seed=M_SEED):
    """مناسخاتٌ فريدةٌ صحيحة: أولى (نصفُها حول الأنوية) وميّتٌ من أصنافها وورثتُه (وذو رحمٍ أحياناً)، ومعها مالٌ
    وموقوفٌ صناعيّان كسراً صريحاً («n/d») تُختبر بهما القسمةُ بسهام الجامعة. وقد يكون الميّتُ محجوباً في مذهبٍ
    دون آخر — فـ«لا سهم» حالٌ تُقارَن أيضاً."""
    rng = Rng(seed)
    seen, out = set(), []
    while len(out) < count:
        first = {}
        if rng.below(2):
            first = dict(rng.pick(CORES))
            _add_random(rng, first, fr.NASAB, rng.below(2))
        else:
            _add_random(rng, first, fr.NASAB, 1 + rng.below(5))
        if not first or not _valid(first):
            continue
        deceased = rng.pick(sorted(first))
        second = {}
        _add_random(rng, second, fr.NASAB, 1 + rng.below(4))
        if rng.below(8) == 0:
            _add_random(rng, second, fr.ARHAM, 1)
        if not second or not _valid(second):
            continue
        key = (_canon(first), deceased, _canon(second))
        if key in seen:
            continue
        seen.add(key)
        pool = f"{1 + rng.below(10 ** 9)}/{1 + rng.below(7)}"
        held = "0" if rng.below(3) else f"{1 + rng.below(10 ** 6)}/{1 + rng.below(5)}"
        out.append({"id": f"n{len(out) + 1:05d}", "first": dict(_canon(first)), "deceased": deceased,
                    "second": dict(_canon(second)), "pool": pool, "held": held})
    return out


def generate_tarika(count=T_COUNT, seed=T_SEED):
    """تركاتٌ بالوحدة الصغرى: إجماليٌّ (وأحياناً فوق حدّ Long)، وتجهيزٌ ودينٌ مرسلٌ ومتعلّقٌ بالعين — نحوُ نصفها يُبنى
    ليتزاحم فيه التجهيزُ والمتعلّقُ بالعين (مجموعُهما فوق الإجماليّ)، فيُختبر الترتيبُ بالمذهب وإعلانُه بلاه."""
    rng = Rng(seed)
    out = []
    while len(out) < count:
        gross = rng.below(10 ** 6) if rng.below(8) else (1 << 63) + rng.below(10 ** 9)

        def part():
            return rng.below(gross + 1)
        funeral = part() if rng.below(4) else 0
        debts = part() if rng.below(2) else 0
        if rng.below(2):
            secured = gross - funeral + 1 + rng.below(gross // 2 + 1)      # يتزاحمان: التجهيزُ والمتعلّقُ فوق الإجماليّ
        else:
            secured = part() if rng.below(3) else 0
        out.append({"id": f"t{len(out) + 1:05d}", "gross": str(gross), "funeral": str(funeral),
                    "debts": str(debts), "secured": str(secured)})
    return out


def load_tarika():
    return [json.loads(line) for line in TARIKA.read_text(encoding="utf-8").splitlines() if line.strip()]


def diff_tarika(p, m, row):
    """فروقُ صفٍّ من Kotlin عن `faraid_ref.huquq` لتركةٍ ومذهب: [(الحقل، Kotlin، المرجع)]."""
    py = fr.huquq(int(p["gross"]), int(p["funeral"]), int(p["debts"]), int(p["secured"]), m)
    if row.get("u") != py["unsupported"]:
        return [("unsupported", row.get("u"), py["unsupported"])]
    if py["unsupported"]:
        return []
    out = []
    for k, f in (("fp", "funeral_paid"), ("fu", "funeral_unpaid"), ("dp", "debts_paid"), ("du", "debts_unpaid"),
                 ("q", "baqi")):
        if int(row.get(k, -1)) != py[f]:
            out.append((f, row.get(k), py[f]))
    if bool(row.get("i")) != py["istighraq"]:
        out.append(("istighraq", row.get("i"), py["istighraq"]))
    if list(row.get("k", [])) != py["codes"]:
        out.append(("codes", row.get("k"), py["codes"]))
    return out


def compare_tarika(kotlin_path):
    probs = load_tarika()
    rows = defaultdict(dict)
    if Path(kotlin_path).exists():
        for line in Path(kotlin_path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                rows[r["id"]][r["m"]] = r
    stats, unknown = Counter(), []
    for p in probs:
        for m in MADHAHIB:
            row = rows.get(p["id"], {}).get(m)
            if row is None:
                unknown.append((p, m, [("missing", "لا صفَّ من Kotlin", None)]))
                continue
            if any(str(row.get(k)) != p[k] for k in ("gross", "funeral", "debts", "secured")):
                unknown.append((p, m, [("stale", "صفُّ Kotlin لتركةٍ أخرى: ناتجٌ قديم", row.get("gross"))]))
                continue
            stats["t_compared"] += 1
            stats["t_dayn_bi_ayn" if row.get("u") else "t_ordered"] += 1
            stats["t_khilaf"] += any(str(c).startswith("khilaf:") for c in row.get("k", []))
            d = diff_tarika(p, m, row)
            if d:
                unknown.append((p, m, d))
            else:
                stats["t_agree"] += 1
    stats["t_problems"] = len(probs)
    stats["t_unknown"] = len(unknown)
    return stats, unknown


def render_tarika(stats, unknown):
    L = ["", "## ترتيبُ الحقوق قبل الإرث (D-227)", "",
         f"- التركات: **{stats['t_problems']}** (مولَّدة بالبذرة {T_SEED} في `qa/fixtures/faraid_diff/tarika.jsonl`)",
         f"- الأزواج المقارنة (تركة × مذهب): **{stats['t_compared']}** — أُعلن فيها `DAYN_BI_AYN` {stats['t_dayn_bi_ayn']}"
         f" · رُتّبت {stats['t_ordered']} (منها برمز خلافٍ بالمذهب {stats['t_khilaf']})",
         f"- الاتفاق التامّ (الامتناع · المقضيّ وغيرُ المقضيّ من التجهيز والدين · الباقي · الاستغراق · رموزُ الترتيب): "
         f"**{stats['t_agree']}** · فروقٌ غيرُ معلَّلة: **{stats['t_unknown']}**", ""]
    if unknown:
        L += ["### فروقٌ غيرُ معلَّلة", ""] + [
            f"- `{p['id']}` {p['gross']}/{p['funeral']}/{p['debts']}/{p['secured']} · {m}: "
            + "؛ ".join(f"{a} Kotlin={_fmt(b)} المرجع={_fmt(c)}" for a, b, c in d) for p, m, d in unknown[:200]]
    return "\n".join(L) + "\n"


def load_munasakhat():
    return [json.loads(line) for line in MUNASAKHAT.read_text(encoding="utf-8").splitlines() if line.strip()]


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


# ── مقارنةُ المناسخات ───────────────────────────────────────────────────────────────────
def _kotlin_state(row):
    """حالُ صفّ Kotlin بصورة `faraid_ref.Munasakha.state`."""
    if "u1" in row:
        return ("u1", row["u1"])
    if row.get("nosahm"):
        return ("nosahm",)
    if "u2" in row:
        return ("u2", row["u2"])
    return ("ok",)


def _sub_row(row, n):
    """إحدى المسألتين من صفّ المناسخة بصورة صفّ المسألة الواحدة (لتُصنَّف فروقُها بـ`classify`)."""
    if f"c{n}" not in row:
        return None
    return {"u": None, "c": row[f"c{n}"], "b": row.get(f"b{n}", 0), "s": row.get(f"s{n}", {}), "k": row.get(f"k{n}", [])}


def diff_munasakha(p, m, row):
    """فروقُ المناسخة بين التنفيذين لمسألةٍ ومذهب، أو `None` إن خرجت عن نطاق المرجع."""
    py = fr.munasakha(p["first"], p["deceased"], p["second"], m)
    if py.out_of_scope:
        return None
    if row.get("err"):
        return [("err", row["err"], None)]
    ks = _kotlin_state(row)
    if ks != py.state:
        return [("state", ks, py.state)]
    if ks != ("ok",):
        return []
    out = []
    for name, kv, pv in (("siham", row.get("siham"), py.siham), ("nisba", row.get("nisba"), py.nisba),
                         ("wafq", row.get("wafq"), py.wafq), ("first_mult", row.get("fm"), py.first_mult),
                         ("second_mult", row.get("sm"), py.second_mult), ("jamia", row.get("j"), py.jamia),
                         ("bayt", row.get("b", 0), py.bayt)):
        if kv != pv:
            out.append((name, kv, pv))
    kf, ks2 = row.get("f", {}), row.get("s", {})
    for h, k in sorted(p["first"].items()):
        if k - (1 if h == p["deceased"] else 0) > 0 and kf.get(h, 0) != py.first.get(h, 0):
            out.append(("first:" + h, kf.get(h, 0), py.first.get(h, 0)))
    for h in sorted(p["second"]):
        if ks2.get(h, 0) != py.second.get(h, 0):
            out.append(("second:" + h, ks2.get(h, 0), py.second.get(h, 0)))
    km, pm = row.get("mal", {}), fr.munasakha_mal(py, F(p["pool"]), F(p["held"]))
    if km.get("u") != pm["unsupported"]:
        out.append(("mal:unsupported", km.get("u"), pm["unsupported"]))
    elif not pm["unsupported"]:
        for part, kk in (("per_head", "p"), ("refused", "r")):
            got = km.get(kk, {})
            for key in sorted(set(got) | set(pm[part])):
                kv, pv = F(got.get(key, "0")), pm[part].get(key, F(0))
                if kv != pv:
                    out.append((f"mal:{part}:{key}", kv, pv))
    return out


def classify_munasakha(p, m, row, diffs):
    """فرقُ مناسخةٍ مصدرُه فرقٌ معلَّلٌ في إحدى مسألتيها (كما يقارنها `diff_one`) يرث رمزَه؛ وإلا فلا تعليل."""
    for n, heirs in ((1, p["first"]), (2, p["second"])):
        sub = _sub_row(row, n)
        if sub is None:
            continue
        d = diff_one(heirs, m, sub)
        code = classify(heirs, m, d) if d else None
        if code:
            return code
    return None


def compare_munasakhat(kotlin_path):
    """يقارن المناسخات؛ ويُرجع (الإحصاء، المعلَّل، غيرَ المعلَّل). وغيابُ ملفّ Kotlin = كلُّ صفٍّ ناقص."""
    probs = load_munasakhat()
    rows = defaultdict(dict)
    if Path(kotlin_path).exists():
        for line in Path(kotlin_path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                rows[r["id"]][r["m"]] = r
    stats, known, unknown = Counter(), defaultdict(list), []
    for p in probs:
        for m in MADHAHIB:
            row = rows.get(p["id"], {}).get(m)
            if row is None:
                unknown.append((p, m, [("missing", "لا صفَّ من Kotlin", None)]))
                continue
            if (row.get("h1") != p["first"] or row.get("d") != p["deceased"] or row.get("h2") != p["second"]):
                unknown.append((p, m, [("stale", "صفُّ Kotlin لمسألةٍ أخرى: ناتجٌ قديم", row.get("h1"))]))
                continue
            d = diff_munasakha(p, m, row)
            if d is None:
                stats["m_excluded"] += 1
                continue
            stats["m_compared"] += 1
            stats["m_" + _kotlin_state(row)[0]] += 1
            if not d:
                stats["m_agree"] += 1
                continue
            code = classify_munasakha(p, m, row, d)
            if code:
                known[code].append((p, m, d))
            else:
                unknown.append((p, m, d))
    stats["m_problems"] = len(probs)
    stats["m_known"] = sum(len(v) for v in known.values())
    stats["m_unknown"] = len(unknown)
    return stats, known, unknown


def _fmt(v):
    if isinstance(v, F):
        return str(v)
    return str(v)


def run_compare(kotlin_path=KOTLIN_OUT, report_path=REPORT, munasakhat_path=None, tarika_path=None):
    """`munasakhat_path` و`tarika_path` افتراضاً جارا `kotlin_path` (`kotlin_munasakhat.jsonl` و`kotlin_tarika.jsonl`)."""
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
    mpath = munasakhat_path or Path(kotlin_path).with_name(KOTLIN_MUNASAKHAT.name)
    mstats, mknown, munknown = compare_munasakhat(mpath)
    stats.update(mstats)
    tstats, tunknown = compare_tarika(tarika_path or Path(kotlin_path).with_name(KOTLIN_TARIKA.name))
    stats.update(tstats)
    Path(report_path).parent.mkdir(parents=True, exist_ok=True)
    Path(report_path).write_text(render_report(stats, known, unknown) + render_munasakhat(mstats, mknown, munknown)
                                 + render_tarika(tstats, tunknown), encoding="utf-8")
    return stats, known, unknown + munknown + tunknown


def render_munasakhat(stats, known, unknown):
    def show(p, m, d):
        return (f"- `{p['id']}` {json.dumps(p['first'], ensure_ascii=False)} ← مات {p['deceased']} عن "
                f"{json.dumps(p['second'], ensure_ascii=False)} · {m}: "
                + "؛ ".join(f"{a} Kotlin={_fmt(b)} المرجع={_fmt(c)}" for a, b, c in d))
    L = ["", "## المناسخات (2026-10-27)", "",
         f"- المسائل: **{stats['m_problems']}** (مولَّدة بالبذرة {M_SEED} في `qa/fixtures/faraid_diff/munasakhat.jsonl`)",
         f"- الأزواج المقارنة (مسألة × مذهب): **{stats['m_compared']}** — حُلّتا {stats['m_ok']} · لم تُحلّ الأولى "
         f"{stats['m_u1']} · لا سهمَ للميّت الثاني {stats['m_nosahm']} · لم تُحلّ الثانية {stats['m_u2']}",
         f"- المستثناة (خارج نطاق المرجع: توريثُ ذوي الأرحام): {stats['m_excluded']}",
         f"- الاتفاق التامّ (الحال · سهامُ الميّت · النسبة · الوفق · المضروبان · الجامعة · سهمُ كلّ رأس · بيتُ المال · "
         f"قسمةُ المال): **{stats['m_agree']}**",
         f"- فروقٌ معلَّلةٌ بفرقٍ في إحدى المسألتين: **{stats['m_known']}** · فروقٌ غيرُ معلَّلة: **{stats['m_unknown']}**", ""]
    for code, items in sorted(known.items()):
        L += [f"### {code} — {len(items)} زوجاً", ""] + [show(*x) for x in items[:5]] + [""]
    if unknown:
        L += ["### فروقٌ غيرُ معلَّلة", ""] + [show(*x) for x in unknown[:200]]
    return "\n".join(L) + "\n"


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
        MUNASAKHAT.write_text(dump_problems(generate_munasakhat()), encoding="utf-8")
        TARIKA.write_text(dump_problems(generate_tarika()), encoding="utf-8")
        print(f"✓ {COUNT} مسألة ← {PROBLEMS.relative_to(ROOT)} · {M_COUNT} مناسخة ← {MUNASAKHAT.relative_to(ROOT)}"
              f" · {T_COUNT} تركة ← {TARIKA.relative_to(ROOT)}")
        return 0
    if not Path(a.kotlin).exists():
        print(f"⛔ لا ناتجَ من Kotlin في {a.kotlin}: شغّل :plugins:faraid:test أولاً", file=sys.stderr)
        return 2
    stats, known, unknown = run_compare(a.kotlin)
    print(f"المقارنة التفاضلية: {stats['compared']} زوجاً · اتفاق {stats['agree']} · معلَّل {stats['known']}"
          f" · غيرُ معلَّل {stats['unknown']} · مستثنى {stats['excluded']} ← {REPORT.relative_to(ROOT)}")
    print(f"والمناسخات: {stats['m_compared']} زوجاً · اتفاق {stats['m_agree']} · معلَّل {stats['m_known']}"
          f" · غيرُ معلَّل {stats['m_unknown']} · مستثنى {stats['m_excluded']}")
    print(f"وترتيبُ الحقوق: {stats['t_compared']} زوجاً · اتفاق {stats['t_agree']} · غيرُ معلَّل {stats['t_unknown']}")
    if unknown:
        for p, m, d in unknown[:10]:
            print(f"  ⛔ {p['id']} {p['heirs']} {m}: {d}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
