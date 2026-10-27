"""التنفيذ الثاني المستقلّ لحاسبة الزكاة، والمقارنة التفاضليّة بمحرّك Kotlin (MZ · §ك).

⛔ لا يستورد شيئاً من المحرّك ولا من حزمة المواريث: يُكتب من **المواصفة** (التعليقُ الرأسيّ في
`plugins/zakat/.../Zakat.kt` وجداولُ `Maqadir`) بأسلوبٍ آخر — الجداولُ هنا نقاطُ بدءٍ لا مدى، والتفكيكُ
بتعداد الحقاق لا بنات اللبون، والاستئنافُ بجدول عتباتٍ — فإن اتّفق التنفيذان على كلّ حالةٍ فليس
اتّفاقُهما نسخاً لخطأ واحد.

ثلاث خطوات (كالمواريث `faraid_diff`):
1. `gen`: مسائلُ مولَّدةٌ بمولّدٍ حتميٍّ ببذرة (xorshift64* مكتوبٌ هنا) حول حدود الجداول والأنصبة،
   إلى `qa/fixtures/zakat_diff/problems.jsonl` (مودَعٌ، ويحرسه اختبارٌ يعيد توليده ويطابقه).
2. اختبار JVM ‏`DifferentialExportTest` (ضمن `:plugins:zakat:test`) يحلّ كلَّ مسألةٍ بكلّ تهيئة
   (`CFGS`) — ومسائلَ المجموعة الذهبيّة بتهيئتها — ويكتب `plugins/zakat/build/zakat_diff/kotlin.jsonl`.
3. `compare`: يحلّها هنا ويقارن **كسراً بكسر** (الحال، والنصاب، والسبب ووسائطه، والواجبُ ببدائله،
   والقيمة، والأوجهُ بترتيب استشارتها، والوجهُ الموقوفُ عليه، والنواقص، والمجموع)، ويكتب
   `qa/zakat_diff/report.md`، ويسقط بفرقٍ غيرِ معلَّل.

الأوجهُ المذهبيّةُ هنا **نسخةٌ ثانيةٌ** من جدول `MadhahibGhayrMarbuta` (غيرُ مربوطةٍ كلُّها): تُقارَن
بنسخة Kotlin في كلّ تهيئةٍ بمذهب، فأيُّ تعديلٍ في أحدهما بلا الآخر يُسقط الفحص.
"""
from __future__ import annotations

import argparse
import json
import sys
import zlib
from collections import Counter, defaultdict
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROBLEMS = ROOT / "qa/fixtures/zakat_diff/problems.jsonl"
GOLDEN = ROOT / "qa/fixtures/zakat_golden/cases.jsonl"
KOTLIN_OUT = ROOT / "plugins/zakat/build/zakat_diff/kotlin.jsonl"
REPORT = ROOT / "qa/zakat_diff/report.md"
SEED = 20261027
COUNT = 3000

MADHAHIB = ("HANAFI", "MALIKI", "SHAFII", "HANBALI")
# التهيئات: «-» بلا مذهب · المذهب · «x» مذهبُ المسألة مع أوجهها الصريحة؛ و«*» = allowUnbound
CFGS = ("-", "-*") + tuple(m + s for m in MADHAHIB for s in ("", "*")) + ("x", "x*")

# ── الأوجه: المفتاح ← القيم (بترتيبٍ ثابت) ─────────────────────────────────────────────────
AWJUH = {
    "zakat.huliy": ("TAJIB", "LA_TAJIB"),
    "zakat.damm_dhahab_fidda": ("LA_DAMM", "DAMM_BIL_AJZA", "DAMM_BIL_QIMA"),
    "zakat.nisab_naqd": ("DHAHAB", "FIDDA", "ANFA"),
    "zakat.waqas_naqd": ("HISAB", "AKHMAS"),
    "zakat.dayn_yamna": ("LA_YAMNA", "YAMNA_FI_AL_ATHMAN"),
    "zakat.dayn_marju": ("YUZAKKA_AL_AN", "INDA_AL_QABD"),
    "zakat.dayn_ghayr_marju": ("YUZAKKA_AL_AN", "INDA_AL_QABD", "LA_ZAKAT"),
    "zakat.awqas": ("AFW", "HISAB"),
    "zakat.ibil_fawq_120": ("ARBAIN_KHAMSIN", "ISTINAF", "ARBAIN_KHAMSIN_MIN_130"),
    "zakat.ghanam_301": ("ARBAA_BI_400", "ARBAA_BI_301"),
    "zakat.anam_malufa": ("LA_ZAKAT", "TAJIB"),
    "zakat.nisab_zuru": ("KHAMSAT_AWSUQ", "LA_NISAB"),
    "zakat.ajnas_zuru": ("KULL_KHARIJ", "QUT_MUDDAKHAR", "MAKIL_MUDDAKHAR"),
    "zakat.saqy_mukhtalat": ("AGHLAB", "HISAB"),
    "zakat.rikaz_nisab": ("LA_NISAB", "NISAB"),
    "zakat.fitr_burr": ("SAA", "NISF_SAA"),
    "zakat.maghshush": ("KHALIS", "GHALIB"),
}

# ⛔⛔ غيرُ مربوطٍ بدعوى — يُراجع عند استخراج حزمة الزكاة (نسخةٌ ثانيةٌ من MadhahibGhayrMarbuta.kt).
# الأعمدة: حنفيّ · مالكيّ · شافعيّ · حنبليّ؛ و`None` = لا قيمةَ واضحة ⇒ الحكمُ موقوف.
NISBA = {
    "zakat.huliy": ("TAJIB", "LA_TAJIB", "LA_TAJIB", "LA_TAJIB"),
    "zakat.damm_dhahab_fidda": ("DAMM_BIL_QIMA", "DAMM_BIL_AJZA", "LA_DAMM", "DAMM_BIL_AJZA"),
    "zakat.nisab_naqd": ("ANFA", None, None, "ANFA"),
    "zakat.waqas_naqd": ("AKHMAS", "HISAB", "HISAB", "HISAB"),
    "zakat.dayn_yamna": ("YAMNA_FI_AL_ATHMAN", "YAMNA_FI_AL_ATHMAN", "LA_YAMNA", "YAMNA_FI_AL_ATHMAN"),
    "zakat.dayn_marju": ("INDA_AL_QABD", "INDA_AL_QABD", "YUZAKKA_AL_AN", "INDA_AL_QABD"),
    "zakat.dayn_ghayr_marju": ("LA_ZAKAT", "INDA_AL_QABD", "INDA_AL_QABD", "INDA_AL_QABD"),
    "zakat.awqas": ("HISAB", "AFW", "AFW", "AFW"),
    "zakat.ibil_fawq_120": ("ISTINAF", None, "ARBAIN_KHAMSIN", "ARBAIN_KHAMSIN"),
    "zakat.ghanam_301": ("ARBAA_BI_400", "ARBAA_BI_400", "ARBAA_BI_400", "ARBAA_BI_400"),
    "zakat.anam_malufa": ("LA_ZAKAT", "TAJIB", "LA_ZAKAT", "LA_ZAKAT"),
    "zakat.nisab_zuru": ("LA_NISAB", "KHAMSAT_AWSUQ", "KHAMSAT_AWSUQ", "KHAMSAT_AWSUQ"),
    "zakat.ajnas_zuru": ("KULL_KHARIJ", "QUT_MUDDAKHAR", "QUT_MUDDAKHAR", "MAKIL_MUDDAKHAR"),
    "zakat.saqy_mukhtalat": ("AGHLAB", "AGHLAB", "HISAB", "AGHLAB"),
    "zakat.rikaz_nisab": ("LA_NISAB", "LA_NISAB", "NISAB", "LA_NISAB"),
    "zakat.fitr_burr": ("NISF_SAA", "SAA", "SAA", "SAA"),
    "zakat.maghshush": ("GHALIB", None, "KHALIS", "KHALIS"),
}
BOUND = False   # لا وجهَ مربوطٌ بعد، ولا نسبةَ مذهبٍ مربوطة

# ── المقادير المنصوصة (نسخةٌ ثانيةٌ مستقلّة الصياغة) ────────────────────────────────────────
MITHQAL_G = F(17, 4)          # تقديرٌ معاصر، يُعدَّل بالمدخل
SAA_KG = F(51, 25)            # تقديرٌ معاصر، يُعدَّل بالمدخل
NISAB_ZURU = 5 * 60           # خمسةُ أوسقٍ بالصاع

# الإبل إلى العشرين ومئة: (من، الواجب) — نقاطُ بدءٍ متتالية لا مدى
IBIL_FROM = (
    (5, {"SHAT": 1}), (10, {"SHAT": 2}), (15, {"SHAT": 3}), (20, {"SHAT": 4}),
    (25, {"BINT_MAKHAD": 1}), (36, {"BINT_LABUN": 1}), (46, {"HIQQA": 1}), (61, {"JADHAA": 1}),
    (76, {"BINT_LABUN": 2}), (91, {"HIQQA": 2}),
)
BAQAR_FROM = ((30, {"TABI": 1}), (40, {"MUSINNA": 1}))
GHANAM_FROM = ((40, {"SHAT": 1}), (121, {"SHAT": 2}), (201, {"SHAT": 3}))
TABLE_END = {"IBIL": 120, "BAQAR": 59, "GHANAM": 300}


class Stop(Exception):
    """توقّفُ الحساب على وجهٍ أو مدخل: (الحال، الوجه، النواقص)."""

    def __init__(self, hal, wajh=None, missing=()):
        super().__init__(hal)
        self.hal, self.wajh, self.missing = hal, wajh, tuple(sorted(missing))


class Choice:
    """حاسمُ الأوجه: الصريحُ أوّلاً ثمّ المذهب، وغيرُ المربوط لا يُستعمل إلا بالإذن؛ ويسجّل ما استُشير لكلّ وحدة."""

    def __init__(self, madhhab, awjuh, allow):
        self.madhhab, self.awjuh, self.allow = madhhab, dict(awjuh or {}), allow
        for k, v in self.awjuh.items():
            if v not in AWJUH[k]:
                raise ValueError((k, v))
        self.memo = {}
        self.seen = []

    def start(self):
        self.seen = []

    def __call__(self, key):
        if key not in self.memo:
            if key in self.awjuh:
                if not (BOUND or self.allow):
                    raise Stop("GHAYR_MARBUT", key)
                self.memo[key] = self.awjuh[key]
            else:
                if self.madhhab is None:
                    raise Stop("KHILAF_MAWQUF", key)
                v = NISBA[key][MADHAHIB.index(self.madhhab)]
                if v is None:
                    raise Stop("KHILAF_MAWQUF", key)
                if not (BOUND or self.allow):
                    raise Stop("GHAYR_MARBUT", key)
                self.memo[key] = v
        tag = f"{key}={self.memo[key]}"
        if tag not in self.seen:
            self.seen.append(tag)
        return self.memo[key]


def num(v):
    """كسرٌ من نصٍّ أو عددٍ صحيح؛ العائمُ مرفوض."""
    if v is None:
        return F(0)
    if isinstance(v, bool) or isinstance(v, float):
        raise ValueError(v)
    if isinstance(v, int):
        return F(v)
    s = str(v).strip()
    if "/" in s:
        a, b = s.split("/")
        return F(int(a), int(b))
    return F(s)                      # Fraction يقرأ «12.75» تامّاً


def res(hal, **kw):
    r = {"h": hal, "n": None, "s": "", "sa": [], "k": [], "v": None, "a": [], "m": None, "x": []}
    r.update(kw)
    return r


# ── وعاءُ الأثمان ───────────────────────────────────────────────────────────────────────
def _nisab_value(p, pick):
    """نصابُ النقد بالعملة بحسب وجهه؛ يرفع نقصاً بسعرٍ غائب."""
    gold_g = MITHQAL_G_of(p) * 20
    silver_g = MITHQAL_G_of(p) * F(7, 10) * 200
    pg, ps = price(p, "dhahab"), price(p, "fidda")
    v = pick("zakat.nisab_naqd")
    if v == "DHAHAB":
        if pg is None:
            raise Stop("NAQIS", missing=["asar.dhahab"])
        return gold_g * pg
    if v == "FIDDA":
        if ps is None:
            raise Stop("NAQIS", missing=["asar.fidda"])
        return silver_g * ps
    miss = [k for k, x in (("asar.dhahab", pg), ("asar.fidda", ps)) if x is None]
    if miss:
        raise Stop("NAQIS", missing=miss)
    return min(gold_g * pg, silver_g * ps)


def MITHQAL_G_of(p):
    return num(p.get("awzan", {}).get("mithqal")) if p.get("awzan", {}).get("mithqal") is not None else MITHQAL_G


def SAA_KG_of(p):
    return num(p.get("awzan", {}).get("saa")) if p.get("awzan", {}).get("saa") is not None else SAA_KG


def price(p, k):
    a = p.get("asar") or {}
    return num(a[k]) if a.get(k) is not None else None


def _grams(items):
    return sum((num(g) for g, _ in items or []), F(0))


def athman(p, pick):
    keys = (("NAQD", None), ("DHAHAB", "dhahab"), ("HULIY_DHAHAB", "huliy_dhahab"),
            ("FIDDA", "fidda"), ("HULIY_FIDDA", "huliy_fidda"))
    cash_in = sum((num(p.get(k)) for k in ("naqd", "urud", "dayn_marju", "dayn_ghayr_marju")), F(0))
    present = [s for s, f in keys if (cash_in > 0 if f is None else _grams(p.get(f)) > 0)]
    if not present:
        return {}
    if p.get("haul", True) is False:
        return {s: res("LA_ZAKAT", s="haul") for s in present}
    pick.start()
    try:
        out = _athman(p, pick, present)
        for r in out.values():
            r["a"] = list(pick.seen)
        return out
    except Stop as e:
        return {s: res(e.hal, m=e.wajh, x=list(e.missing), a=list(pick.seen)) for s in present}


def _athman(p, pick, present):
    out = {}
    has_huliy = "HULIY_DHAHAB" in present or "HULIY_FIDDA" in present
    huliy_in = has_huliy and pick("zakat.huliy") == "TAJIB"
    if has_huliy and not huliy_in:
        for s in ("HULIY_DHAHAB", "HULIY_FIDDA"):
            if s in present:
                out[s] = res("LA_ZAKAT", s="huliy")
    metal = []      # (الصنف، الجنس، القطع)
    for s, f, j in (("DHAHAB", "dhahab", "G"), ("HULIY_DHAHAB", "huliy_dhahab", "G"),
                    ("FIDDA", "fidda", "S"), ("HULIY_FIDDA", "huliy_fidda", "S")):
        if s in present and (not s.startswith("HULIY") or huliy_in):
            metal.append((s, j, [(num(g), F(i, 24 if j == "G" else 1000)) for g, i in p.get(f) or []]))
    if any(g > 0 and F(1, 2) < pu < 1 for _, _, items in metal for g, pu in items):
        ghalib = pick("zakat.maghshush") == "GHALIB"
    else:
        ghalib = False
    cash = num(p.get("naqd")) + num(p.get("urud"))
    if num(p.get("dayn_marju")) > 0 and pick("zakat.dayn_marju") == "YUZAKKA_AL_AN":
        cash += num(p.get("dayn_marju"))
    if num(p.get("dayn_ghayr_marju")) > 0 and pick("zakat.dayn_ghayr_marju") == "YUZAKKA_AL_AN":
        cash += num(p.get("dayn_ghayr_marju"))
    # المكوّنات: [الصنف، الجنس، المعدود، الخالص]
    parts = []
    if "NAQD" in present:
        if cash > 0:
            parts.append(["NAQD", "C", cash, cash])
        else:
            out["NAQD"] = res("LA_ZAKAT", s="dayn_kharij")
    for s, j, items in metal:
        counted = sum(((g if (ghalib and pu > F(1, 2)) else g * pu) for g, pu in items), F(0))
        pure = sum((g * pu for g, pu in items), F(0))
        parts.append([s, j, counted, pure])
    debt = num(p.get("dayn_alayh"))
    if debt > 0 and parts and pick("zakat.dayn_yamna") == "YAMNA_FI_AL_ATHMAN":
        for c in parts:
            if debt <= 0:
                break
            if c[1] == "C":
                worth = c[3]
            else:
                pr = price(p, "dhahab" if c[1] == "G" else "fidda")
                if pr is None:
                    raise Stop("NAQIS", missing=["asar.dhahab" if c[1] == "G" else "asar.fidda"])
                worth = c[3] * pr
            taken = debt if debt < worth else worth
            keep = (worth - taken) / worth
            c[2], c[3] = c[2] * keep, c[3] * keep
            debt -= taken
    for c in parts:
        if c[2] <= 0:
            out[c[0]] = res("LA_ZAKAT", s="dayn_istighraq")
    alive = [c for c in parts if c[2] > 0]
    kinds = [j for j in ("C", "G", "S") if any(c[1] == j for c in alive)]
    gold_nisab = MITHQAL_G_of(p) * 20
    silver_nisab = MITHQAL_G_of(p) * F(7, 10) * 200
    if len(kinds) <= 1:
        groups, mode = [kinds] if kinds else [], None
    else:
        mode = pick("zakat.damm_dhahab_fidda")
        groups = [[j] for j in kinds] if mode == "LA_DAMM" else [kinds]

    def tot(group_parts, j):
        return sum((c[2] for c in group_parts if c[1] == j), F(0))

    for g in groups:
        mem = [c for c in alive if c[1] in g]
        if len(g) == 1 and g[0] == "C":
            t = _nisab_value(p, pick)
            u, sabab, args = tot(mem, "C") / t, "qima", [tot(mem, "C"), t]
        elif len(g) == 1:
            ng = gold_nisab if g[0] == "G" else silver_nisab
            u, sabab, args = tot(mem, g[0]) / ng, "wazn", [tot(mem, g[0]), ng]
        elif mode == "DAMM_BIL_AJZA":
            u = F(0)
            for j in g:
                u += tot(mem, j) / (_nisab_value(p, pick) if j == "C" else (gold_nisab if j == "G" else silver_nisab))
            sabab, args = "damm_ajza", [u]
        else:
            t = _nisab_value(p, pick)
            v = F(0)
            for j in g:
                if j == "C":
                    v += tot(mem, j)
                else:
                    pr = price(p, "dhahab" if j == "G" else "fidda")
                    if pr is None:
                        raise Stop("NAQIS", missing=["asar.dhahab" if j == "G" else "asar.fidda"])
                    v += tot(mem, j) * pr
            u, sabab, args = v / t, "damm_qima", [v, t]
        sa = [str(a) for a in args]
        if u < 1:
            for c in mem:
                out[c[0]] = res("DUNA_NISAB", n=False, s=sabab, sa=sa)
            continue
        scale = F(1)
        if (u * 5).denominator != 1 and pick("zakat.waqas_naqd") == "AKHMAS":
            scale = F(int(u * 5)) / (u * 5)          # u موجبٌ فـint أرضيّ
        for c in mem:
            qty = c[2] * scale / 40
            if c[1] == "C":
                out[c[0]] = res("WAJIB", n=True, s=sabab, sa=sa, k=[[["NAQD", str(qty)]]], v=str(qty))
            else:
                key = "dhahab" if c[1] == "G" else "fidda"
                pr = price(p, key)
                out[c[0]] = res("WAJIB", n=True, s=sabab, sa=sa,
                                k=[[["DHAHAB_GHRAM" if c[1] == "G" else "FIDDA_GHRAM", str(qty)]]],
                                v=None if pr is None else str(c[3] * scale / 40 * pr),
                                x=[] if pr is not None else ["asar." + key])
    return {s: out[s] for s in present}


# ── الزروع ──────────────────────────────────────────────────────────────────────────────
def zar(z, p, pick):
    q = num(z.get("q"))
    unit = z.get("u", "SAA")
    qut, idd, kayl = z.get("qut", True), z.get("idd", True), z.get("kayl", True)
    verdicts = {"KULL_KHARIJ": True, "QUT_MUDDAKHAR": bool(qut and idd), "MAKIL_MUDDAKHAR": bool(kayl and idd)}
    ok = verdicts["KULL_KHARIJ"] if len(set(verdicts.values())) == 1 else verdicts[pick("zakat.ajnas_zuru")]
    if not ok:
        return res("LA_ZAKAT", s="jins")
    saa = q if unit == "SAA" else q / SAA_KG_of(p)
    reached = True
    if saa < NISAB_ZURU:
        if pick("zakat.nisab_zuru") == "KHAMSAT_AWSUQ":
            return res("DUNA_NISAB", n=False, s="awsuq", sa=[str(saa), str(NISAB_ZURU)])
        reached = None
    share = num(z["p"]) if z.get("p") is not None else F(1)
    fixed = {F(1): F(1, 10), F(0): F(1, 20), F(1, 2): F(3, 40)}
    if share in fixed:
        rate = fixed[share]
    elif pick("zakat.saqy_mukhtalat") == "AGHLAB":
        rate = F(1, 10) if share > F(1, 2) else F(1, 20)
    else:
        rate = share / 10 + (1 - share) / 20
    sa = [saa, NISAB_ZURU, rate] if reached else [saa, rate]
    return res("WAJIB", n=reached, s="awsuq" if reached else "la_nisab", sa=[str(x) for x in sa],
               k=[[[unit, str(q * rate)]]])


# ── الأنعام ─────────────────────────────────────────────────────────────────────────────
def _from_table(rows, n):
    hit = None
    for i, (start, w) in enumerate(rows):
        if n >= start:
            hit = (start, rows[i + 1][0] - 1 if i + 1 < len(rows) else None, w)
    return hit


def _alts(n, small, small_naw, big, big_naw):
    """كلُّ (عددُ الكبار، عددُ الصغار) يبلغ أقصى تغطية — بتعداد الكبار هنا (والمحرّكُ يعدّ الصغار)."""
    cover = {}
    for y in range(n // big + 1):
        x = (n - y * big) // small
        cover.setdefault(x * small + y * big, []).append((x, y))
    best = max(cover)
    return [{k: v for k, v in ((small_naw, x), (big_naw, y)) if v} for x, y in cover[best]]


# الاستئنافُ: عتباتُ الباقي في كلّ خمسين (ما يُضاف إلى الحقاق)
ISTINAF_STEPS = ((46, {"HIQQA": 1}), (36, {"BINT_LABUN": 1}), (25, {"BINT_MAKHAD": 1}),
                 (20, {"SHAT": 4}), (15, {"SHAT": 3}), (10, {"SHAT": 2}), (5, {"SHAT": 1}), (0, {}))


def _istinaf(n):
    if n < 150:
        hiqaq, rest = 2, min(n - 120, 29)          # الحزمةُ الأولى لا تبلغ ستّاً وثلاثين
    else:
        hiqaq, rest = n // 50, n % 50
    for start, extra in ISTINAF_STEPS:
        if rest >= start:
            w = {"HIQQA": hiqaq}
            for k, v in extra.items():
                w[k] = w.get(k, 0) + v
            return w


def anam(kind, spec, p, pick):
    n, saima = int(spec[0]), (spec[1] if len(spec) > 1 else True)
    if p.get("haul", True) is False:
        return res("LA_ZAKAT", s="haul")
    if not saima and pick("zakat.anam_malufa") == "LA_ZAKAT":
        return res("LA_ZAKAT", s="malufa")
    first = {"IBIL": 5, "BAQAR": 30, "GHANAM": 40}[kind]
    if n < first:
        return res("DUNA_NISAB", n=False, s="adad", sa=[str(n), str(first)])
    if kind == "BAQAR" and 40 < n < 60 and pick("zakat.awqas") == "HISAB":
        return res("WAJIB", n=True, s="awqas_hisab", sa=[str(n)], k=[[["MUSINNA", str(1 + F(n - 40, 40))]]])
    if n <= TABLE_END[kind]:
        start, end, w = _from_table({"IBIL": IBIL_FROM, "BAQAR": BAQAR_FROM, "GHANAM": GHANAM_FROM}[kind], n)
        end = TABLE_END[kind] if end is None else end
        return res("WAJIB", n=True, s="jadwal", sa=[str(n), str(start), str(end)], k=[_pairs(w)])
    if kind == "IBIL":
        way = pick("zakat.ibil_fawq_120")
        if way == "ISTINAF":
            alts = [_istinaf(n)]
        elif way == "ARBAIN_KHAMSIN_MIN_130" and n < 130:
            alts = [{"HIQQA": 2}]
        else:
            alts = _alts(n, 40, "BINT_LABUN", 50, "HIQQA")
        return res("WAJIB", n=True, s="fawq_120", sa=[str(n)], k=[_pairs(a) for a in alts])
    if kind == "BAQAR":
        return res("WAJIB", n=True, s="thalathin_arbain", sa=[str(n)], k=[_pairs(a) for a in _alts(n, 30, "TABI", 40, "MUSINNA")])
    if n < 400:
        four = pick("zakat.ghanam_301") == "ARBAA_BI_301"
        return res("WAJIB", n=True, s="ghanam_301", sa=[str(n)], k=[[["SHAT", "4" if four else "3"]]])
    return res("WAJIB", n=True, s="kull_mia", sa=[str(n)], k=[[["SHAT", str(n // 100)]]])


def _pairs(w):
    return [[k, str(v)] for k, v in w.items() if v]


# ── الركاز والفطرة ──────────────────────────────────────────────────────────────────────
def rikaz(p, pick):
    r = num(p.get("rikaz"))
    fifth = r / 5
    if pick("zakat.rikaz_nisab") == "LA_NISAB":
        return res("WAJIB", s="khums", sa=[str(r)], k=[[["NAQD", str(fifth)]]], v=str(fifth))
    t = _nisab_value(p, pick)
    if r < t:
        return res("DUNA_NISAB", n=False, s="khums_nisab", sa=[str(r), str(t)])
    return res("WAJIB", n=True, s="khums_nisab", sa=[str(r), str(t)], k=[[["NAQD", str(fifth)]]], v=str(fifth))


def fitr(p, pick):
    nf = int(p.get("nufus") or 0)
    per = F(1, 2) if p.get("fitr_burr") and pick("zakat.fitr_burr") == "NISF_SAA" else F(1)
    return res("WAJIB", s="fitr", sa=[str(nf), str(per)], k=[[["SAA", str(per * nf)]]])


# ── الحلّ كلُّه ─────────────────────────────────────────────────────────────────────────
def _unit(pick, fn, *a):
    pick.start()
    try:
        r = fn(*a)
        r["a"] = list(pick.seen)
        return r
    except Stop as e:
        return res(e.hal, m=e.wajh, x=list(e.missing), a=list(pick.seen))


def solve(p, madhhab=None, awjuh=None, allow=False):
    """المسألةُ بصيغة `ZakatData` ← {مفتاح الصنف: نتيجته}، والمجموعُ نقداً (أو None)."""
    pick = Choice(madhhab, awjuh, allow)
    out = dict(athman(p, pick))
    for i, z in enumerate(p.get("zuru") or []):
        if num(z.get("q")) > 0:
            out[f"ZAR#{i}"] = _unit(pick, zar, z, p, pick)
    for kind, key in (("IBIL", "ibil"), ("BAQAR", "baqar"), ("GHANAM", "ghanam")):
        if p.get(key) and int(p[key][0]) > 0:
            out[kind] = _unit(pick, anam, kind, p[key], p, pick)
    if num(p.get("rikaz")) > 0:
        out["RIKAZ"] = _unit(pick, rikaz, p, pick)
    if int(p.get("nufus") or 0) > 0:
        out["FITR"] = _unit(pick, fitr, p, pick)
    money = [r for k, r in out.items() if k in ("NAQD", "DHAHAB", "HULIY_DHAHAB", "FIDDA", "HULIY_FIDDA", "RIKAZ")]
    total = None
    if not any(r["h"] in ("KHILAF_MAWQUF", "GHAYR_MARBUT", "NAQIS") for r in money):
        due = [r for r in money if r["h"] == "WAJIB"]
        if all(r["v"] is not None for r in due):
            total = str(sum((num(r["v"]) for r in due), F(0)))
    return out, total


def cfg_args(cfg, p):
    """التهيئة ← (المذهب، الأوجه الصريحة، الإذن بغير المربوط)."""
    allow = cfg.endswith("*")
    base = cfg.rstrip("*")
    if base == "-":
        return None, {}, allow
    if base == "x":
        return p.get("madhhab"), p.get("awjuh") or {}, allow
    return base, {}, allow


# ── المولّد ─────────────────────────────────────────────────────────────────────────────
class Rng:
    """xorshift64*: حتميٌّ بالبذرة ومستقلٌّ عن `random` في بايثون."""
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

    def chance(self, num_, den):
        return self.below(den) < num_


def _dec(rng, lo, hi, places=2):
    """عددٌ عشريٌّ نصّاً في [lo, hi] بخانتين."""
    scale = 10 ** places
    v = lo * scale + rng.below((hi - lo) * scale + 1)
    s = str(v // scale) if v % scale == 0 else f"{v // scale}.{v % scale:0{places}d}".rstrip("0")
    return s


IBIL_EDGES = (1, 4, 5, 9, 10, 14, 15, 19, 20, 24, 25, 35, 36, 45, 46, 60, 61, 75, 76, 90, 91, 120, 121, 124,
              125, 129, 130, 139, 140, 144, 145, 149, 150, 155, 159, 160, 170, 175, 185, 186, 195, 196, 199,
              200, 201, 205, 230, 240, 250, 290, 300, 400, 1000)
BAQAR_EDGES = (1, 29, 30, 39, 40, 41, 45, 50, 59, 60, 69, 70, 79, 80, 89, 90, 100, 110, 119, 120, 121, 150, 240)
GHANAM_EDGES = (1, 39, 40, 41, 120, 121, 200, 201, 299, 300, 301, 350, 399, 400, 401, 499, 500, 999, 1000)
GOLD_G = ("10", "40", "84.99", "85", "85.01", "100", "113.33", "250", "1000")
SILVER_G = ("50", "300", "594.99", "595", "595.01", "700", "1190", "2000")
GOLD_IYAR = (24, 24, 22, 21, 18, 14, 12, 9)
SILVER_IYAR = (1000, 999, 925, 900, 800, 600, 500, 400)
SHARES = ("1", "0", "1/2", "1/3", "2/3", "3/4", "1/4", "0.6", "0.4")


def _items(rng, choices, iyars, k):
    return [[rng.pick(choices) if rng.chance(2, 3) else _dec(rng, 1, 1500), rng.pick(iyars)] for _ in range(k)]


def gen_one(rng, i):
    p = {"id": f"z{i:05d}"}
    if rng.chance(7, 10):                                         # وعاءُ الأثمان
        for k, hi in (("naqd", 40000), ("urud", 30000), ("dayn_marju", 8000), ("dayn_ghayr_marju", 8000),
                      ("dayn_alayh", 20000)):
            if rng.chance(2, 5):
                p[k] = _dec(rng, 0, hi)
        for k, ch, iy in (("dhahab", GOLD_G, GOLD_IYAR), ("fidda", SILVER_G, SILVER_IYAR),
                          ("huliy_dhahab", GOLD_G, GOLD_IYAR), ("huliy_fidda", SILVER_G, SILVER_IYAR)):
            if rng.chance(1, 3):
                p[k] = _items(rng, ch, iy, 1 + rng.below(3))
        asar = {}
        if rng.chance(4, 5):
            asar["dhahab"] = _dec(rng, 40, 400)
        if rng.chance(4, 5):
            asar["fidda"] = _dec(rng, 0, 6) if rng.chance(9, 10) else "1"
            if num(asar["fidda"]) == 0:
                asar["fidda"] = "0.75"
        if asar:
            p["asar"] = asar
    if rng.chance(1, 20):
        p["haul"] = False
    if rng.chance(2, 5):                                          # الزروع
        zs = []
        for _ in range(1 + rng.below(2)):
            unit = rng.pick(("SAA", "SAA", "KG"))
            base = rng.pick((("299", "300", "300.01", "150", "1000", "5"), ("611.99", "612", "612.01", "200", "3000")))
            q = rng.pick(base if unit == "SAA" or rng.chance(1, 2) else ("611.99", "612", "612.01", "100"))
            if rng.chance(1, 3):
                q = _dec(rng, 1, 2000)
            zs.append({"q": q, "u": unit, "p": rng.pick(SHARES), "qut": rng.chance(3, 4), "idd": rng.chance(3, 4),
                       "kayl": rng.chance(3, 4)})
        p["zuru"] = zs
    for key, edges in (("ibil", IBIL_EDGES), ("baqar", BAQAR_EDGES), ("ghanam", GHANAM_EDGES)):
        if rng.chance(2, 5):
            n = rng.pick(edges) if rng.chance(3, 4) else 1 + rng.below(600)
            p[key] = [n, rng.chance(17, 20)]
    if rng.chance(1, 5):
        p["rikaz"] = _dec(rng, 1, 60000)
    if rng.chance(3, 10):
        p["nufus"] = 1 + rng.below(12)
        p["fitr_burr"] = rng.chance(1, 2)
    if rng.chance(1, 10):
        p["awzan"] = {"mithqal": rng.pick(("4.25", "4.2", "4.457", "4.68")), "saa": rng.pick(("2.04", "2.176", "3.25", "2.5"))}
    p["madhhab"] = rng.pick((None,) + MADHAHIB)
    aw = {}
    for k, vals in AWJUH.items():
        if rng.chance(3, 10):
            aw[k] = rng.pick(vals)
    p["awjuh"] = aw
    return p


def generate(count=COUNT, seed=SEED):
    rng = Rng(seed)
    return [gen_one(rng, i + 1) for i in range(count)]


def dump_problems(problems):
    return "".join(json.dumps(p, ensure_ascii=False, separators=(",", ":")) + "\n" for p in problems)


def load_problems():
    """المسائلُ المولَّدة بكلّ تهيئة، ومسائلُ الذهبيّة بتهيئتها («g»): (المعرّف، التهيئة، المسألة، السطر الخامّ)."""
    out = []
    for line in PROBLEMS.read_text(encoding="utf-8").splitlines():
        if line.strip():
            p = json.loads(line)
            out += [(p["id"], c, p, line) for c in CFGS]
    for line in GOLDEN.read_text(encoding="utf-8").splitlines():
        if line.strip():
            c = json.loads(line)
            p = dict(c["in"], madhhab=c.get("madhhab"), awjuh=c.get("awjuh") or {})
            out.append((c["id"], "g*" if c.get("allow_unbound") else "g", p, line))
    return out


def golden_failures():
    """المجموعةُ الذهبيّة على هذا التنفيذ: كلُّ حقلٍ منصوصٍ في `expect` (و`total`) يطابق ناتجَه كسراً بكسر."""
    bad = []
    for line in GOLDEN.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        c = json.loads(line)
        out, total = solve(c["in"], c.get("madhhab"), c.get("awjuh"), c.get("allow_unbound", False))
        for key, want in c["expect"].items():
            got = out.get(key)
            if got is None:
                bad.append((c["id"], key, "لا صنف"))
                continue
            g, w = _norm(got), _norm(dict(res(want["h"]), **want))
            for f in want:
                if g[f] != w[f]:
                    bad.append((c["id"], f"{key}.{f}", g[f], w[f]))
        if "total" in c and (total is None or num(total) != num(c["total"])):
            bad.append((c["id"], "total", total, c["total"]))
    return bad


# ── المقارنة ────────────────────────────────────────────────────────────────────────────
def _norm_k(k):
    return sorted(tuple(sorted((n, num(q)) for n, q in alt)) for alt in k)


def _norm(r):
    return {
        "h": r["h"], "n": r["n"], "s": r["s"], "sa": [num(x) for x in r["sa"]], "k": _norm_k(r["k"]),
        "v": None if r["v"] is None else num(r["v"]), "a": list(r["a"]), "m": r["m"], "x": sorted(r["x"]),
    }


def diff_one(p, cfg, row):
    madhhab, aw, allow = cfg_args("x" + ("*" if cfg.endswith("*") else "") if cfg.startswith("g") else cfg, p)
    mine, total = solve(p, madhhab, aw, allow)
    if row.get("err"):
        return [("err", row["err"], None)]
    theirs = row["r"]
    out = []
    for key in sorted(set(mine) | set(theirs)):
        if key not in theirs or key not in mine:
            out.append(("sinf:" + key, key in theirs, key in mine))
            continue
        a, b = _norm(theirs[key]), _norm(mine[key])
        for f in ("h", "n", "s", "sa", "k", "v", "a", "m", "x"):
            if a[f] != b[f]:
                out.append((f"{key}.{f}", a[f], b[f]))
    if (None if row["t"] is None else num(row["t"])) != (None if total is None else num(total)):
        out.append(("total", row["t"], total))
    return out


# الفروقُ المعلَّلة: لا شيء الآن — كلُّ فرقٍ يُسقط الفحص.
KNOWN: list = []


def classify(p, cfg, diffs):
    for k in KNOWN:
        if k["when"](p, cfg, diffs):
            return k["code"]
    return None


def crc(line):
    return zlib.crc32(line.encode("utf-8")) & 0xFFFFFFFF


def run_compare(kotlin_path=KOTLIN_OUT, report_path=REPORT):
    rows = {}
    for line in Path(kotlin_path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            rows[(r["id"], r["cfg"])] = r
    stats = Counter()
    known = defaultdict(list)
    unknown = []
    hal = Counter()
    for pid, cfg, p, line in load_problems():
        row = rows.get((pid, cfg))
        if row is None:
            unknown.append((pid, cfg, [("missing", "لا صفَّ من Kotlin", None)]))
            continue
        if row.get("crc") != crc(line):
            unknown.append((pid, cfg, [("stale", "صفُّ Kotlin لمسألةٍ أخرى: ناتجٌ قديم", row.get("crc"))]))
            continue
        d = diff_one(p, cfg, row)
        stats["compared"] += 1
        for r in (row.get("r") or {}).values():
            hal[r["h"]] += 1
        if not d:
            stats["agree"] += 1
            continue
        code = classify(p, cfg, d)
        if code:
            known[code].append((pid, cfg, d))
        else:
            unknown.append((pid, cfg, d))
    stats["known"] = sum(len(v) for v in known.values())
    stats["unknown"] = len(unknown)
    Path(report_path).parent.mkdir(parents=True, exist_ok=True)
    Path(report_path).write_text(render_report(stats, known, unknown, hal), encoding="utf-8")
    return stats, known, unknown


def render_report(stats, known, unknown, hal):
    L = ["# تقرير المقارنة التفاضليّة للزكاة (MZ)", "",
         "> مولَّدٌ آليّاً بـ`python -m fiqhlab_factory.zakat_diff compare` (يُشغَّل في `scripts/check.sh`). لا يُحرَّر باليد.", "",
         f"- المسائل: {COUNT} مولَّدة بالبذرة {SEED} × {len(CFGS)} تهيئة ({' · '.join(CFGS)}) + المجموعة الذهبيّة بتهيئتها",
         f"- الأزواج المقارنة (مسألة × تهيئة): **{stats['compared']}**",
         f"- الاتفاق التامّ: **{stats['agree']}**",
         f"- فروقٌ معلَّلة: **{stats['known']}** · فروقٌ غيرُ معلَّلة: **{stats['unknown']}**",
         "- توزيعُ الأحوال في صفوف Kotlin: " + " · ".join(f"{k} {v}" for k, v in sorted(hal.items())), ""]
    for k in KNOWN:
        items = known.get(k["code"], [])
        L += [f"## {k['code']} — {len(items)}", "", k["why"], ""]
    if unknown:
        L += ["## فروقٌ غيرُ معلَّلة", ""]
        for pid, cfg, d in unknown[:200]:
            L.append(f"- `{pid}` · {cfg}: " + "؛ ".join(f"{a} Kotlin={b} المرجع={c}" for a, b, c in d[:6]))
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="المقارنة التفاضليّة للزكاة (MZ)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("gen", help="توليد المسائل إلى qa/fixtures/zakat_diff/problems.jsonl")
    c = sub.add_parser("compare", help="مقارنة ناتج Kotlin بالتنفيذ الثاني وكتابة التقرير")
    c.add_argument("--kotlin", default=str(KOTLIN_OUT))
    a = ap.parse_args(argv)
    if a.cmd == "gen":
        PROBLEMS.parent.mkdir(parents=True, exist_ok=True)
        PROBLEMS.write_text(dump_problems(generate()), encoding="utf-8")
        print(f"✓ {COUNT} مسألة ← {PROBLEMS.relative_to(ROOT)}")
        return 0
    if not Path(a.kotlin).exists():
        print(f"⛔ لا ناتجَ من Kotlin في {a.kotlin}: شغّل :plugins:zakat:test أولاً", file=sys.stderr)
        return 2
    stats, known, unknown = run_compare(a.kotlin)
    print(f"المقارنة التفاضليّة للزكاة: {stats['compared']} زوجاً · اتفاق {stats['agree']} · معلَّل {stats['known']}"
          f" · غيرُ معلَّل {stats['unknown']} ← {REPORT.relative_to(ROOT)}")
    if unknown:
        for pid, cfg, d in unknown[:10]:
            print(f"  ⛔ {pid} {cfg}: {d[:4]}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
