"""كاشفُ «المتغيّرُ هو الرأي نفسه» (D-128) — حتميٌّ بلا نموذج، على المدوّنة كلّها.

**العلّة:** سؤالُ قيمةٍ («بالتفاضل أم بالتسوية؟»، «على ترتيب العصبات أم بالتنزيل؟») يُرمَّز بحكمٍ ثنائيّ، فيضع
المستخرِجُ الفرقَ بين المعسكرين في **قيدٍ** متغيّرُه منهجُ الفقيه لا واقعةٌ يذكرها السائل
(‏`division_rule = tafdil` لقولٍ و`taswiya` لآخر)، والحكمُ واحدٌ للجميع. فتقول الواجهة «الأقوال المدخلة كلها:
جائز»، ويُسأل المتعلّم في المختبر عن «واقعةٍ» هي في الحقيقة اختيارُ المذهب.

**التوقيع الحتميّ** (لا قائمةَ أسماءٍ ولا ألفاظ): في مسألةٍ حيّةٍ كلُّ أقوالها الحيّة **بحكمٍ واحد** (الرمزُ والقيمة معاً، ‏`claims.ruling_key`) وقيودُها
مختلفة، متغيّرٌ `V` من متغيّراتها بحيث:
  ١. كلُّ قولٍ يقبل من قيم `V` مجموعةً **غيرَ فارغةٍ ولا كاملة** (يقرؤه قيداً حقيقياً)؛
  ٢. والمجموعاتُ إمّا متطابقةٌ أو متباينة (‏`V` يقسم الأقوالَ معسكراتٍ)، ومعسكران فأكثر؛
  ٣. واتّحادُها **كلُّ قيم `V`**.
أي: الحكمُ لا يتغيّر بقيمة `V` أبداً — كلُّ قيمةٍ يقول فيها معسكرٌ الحكمَ نفسه — و`V` لا يفعل إلا أن يختار
**من يُنقل عنه**. فإن كان `V` رأياً فهذا سؤالُ قيمة؛ وإن كان واقعةً حقيقيّةً (‏«وجود ذكرٍ يعصّبهن») فالحكمُ
نفسُه مرمَّزٌ خطأً (واقعتان متقابلتان بحكمٍ واحد). وفي الحالين لا يُشحن كما هو.

الإصلاح (قاعدةٌ واحدة): معسكران ⇐ `curate reframe` بسؤالٍ ثنائيٍّ و`drop_var` (يُحذف `V` من قيود الأقوال
ومتغيّرات المسألة، وكلُّ قولٍ تغيّر حكمُه أو قيدُه قولٌ جديد R0)؛ ثلاثةٌ فأكثر ⇐ `curate hold` حتى P-012.

تشغيل: python -m fiqhlab_factory.value_questions [<pack>]
"""
from __future__ import annotations

import itertools
import json
import sys

from .claims import ROOT, Corpus, load, ruling_key


def holds(e: dict, facts: dict) -> bool:
    """مقيِّمُ القيد (كالمحرك): المتغيّرُ الغائبُ لا يحقّق مقارنةً عددية."""
    if "const" in e:
        return bool(e["const"])
    if "all" in e:
        return all(holds(x, facts) for x in e["all"])
    if "any" in e:
        return any(holds(x, facts) for x in e["any"])
    if "not" in e:
        return not holds(e["not"], facts)
    v, op, x = facts.get(e["var"]), e["op"], e["value"]
    if op == "eq":
        return v == x
    if op == "ne":
        return v != x
    if op == "in":
        return v in x
    if op == "has":
        return isinstance(v, (list, set, tuple)) and x in v
    if v is None:
        return False
    return {"lt": v < x, "le": v <= x, "gt": v > x, "ge": v >= x}[op]


def _literals(e: dict, var: str) -> list:
    if "var" in e:
        return [e["value"]] if e["var"] == var else []
    return [y for k in ("all", "any") for x in e.get(k, []) for y in _literals(x, var)] + \
        (_literals(e["not"], var) if "not" in e else [])


def domain(c: Corpus, vid: str, conds: list[dict]) -> list | None:
    """قيمُ المتغيّر: نعم/لا، أو قيمُ المعدود، أو أعدادٌ حول ما تذكره القيود (كـ`ExerciseGen.domain` وأوسع)."""
    v = c.entities.get(vid) or {}
    t = v.get("type")
    if t == "bool":
        return [True, False]
    if t == "enum":
        return list(v.get("values") or [])
    if t == "int":
        s = {0, 1, 2}
        for e in conds:
            s |= {y for x in _literals(e, vid) if isinstance(x, int) and not isinstance(x, bool)
                  for y in (x - 1, x, x + 1)}
        return sorted(i for i in s if i >= 0)
    return None


def admits(c: Corpus, masala: dict, cond: dict, var: str, conds: list[dict] | None = None) -> list:
    """قيمُ `var` التي يصدق معها القيدُ لواقعةٍ ما من بقيّة متغيّرات المسألة."""
    conds = conds or [cond]
    others = [v for v in masala.get("variables", []) if v != var]
    doms = {v: domain(c, v, conds) for v in masala.get("variables", [])}
    if any(d is None for d in doms.values()) or var not in doms:
        return []
    out = []
    for val in doms[var]:
        for combo in itertools.product(*[doms[o] for o in others]):
            f = dict(zip(others, combo))
            f[var] = val
            if holds(cond, f):
                out.append(val)
                break
    return out


def _live(c: Corpus, q: dict) -> bool:
    return any(c.entities.get(k, {}).get("status") != "retired" for k in q.get("claims", []))


def scan(c: Corpus, pack: str | None = None) -> list[dict]:
    """كلُّ مسألةٍ حيّةٍ فيها متغيّرٌ هو الرأيُ نفسُه (التوقيع في رأس الوحدة)."""
    by: dict[str, list[dict]] = {}
    for q in c.of("Qawl"):
        if (pack is None or q["id"].startswith(f"qawl:{pack}.")) and _live(c, q):
            by.setdefault(q["masala_id"], []).append(q)
    out = []
    for mid, qs in sorted(by.items()):
        m = c.entities.get(mid)
        if not m or m.get("status") == "retired" or len(qs) < 2:
            continue
        # الحكمُ هو الرمزُ والقيمة (‏`ruling_key`، D-147 §٥): قولان THABIT بقيمتين مختلفتين حكمان لا حكمٌ واحد
        if len({ruling_key(q["ruling"]) for q in qs}) != 1:
            continue
        conds = [q["ruling"]["conditions"] for q in qs]
        if len({json.dumps(x, sort_keys=True) for x in conds}) < 2:
            continue
        for var in m.get("variables", []):
            dom = domain(c, var, conds)
            if not dom:
                continue
            key = [json.dumps(x) for x in dom]
            sets = [frozenset(json.dumps(x) for x in admits(c, m, e, var, conds)) for e in conds]
            full = frozenset(key)
            camps = set(sets)
            if all(s and s != full for s in sets) and len(camps) >= 2 \
                    and all(a == b or not (a & b) for a in camps for b in camps) and frozenset().union(*camps) == full:
                groups: dict[str, list[str]] = {}
                for q, s in zip(qs, sets):
                    groups.setdefault(",".join(sorted(s)), []).append(q["id"])
                out.append({"masala": mid, "var": var, "hukm": qs[0]["ruling"]["hukm"],
                            "camps": {k: sorted(v) for k, v in sorted(groups.items())},
                            "explained": any(m.get(f) for f in ("explain_simple_key", "explain_expert_key")),
                            "tags": list(m.get("tags") or [])})
                break
    return out


def guard(c: Corpus) -> list[str]:
    """حارسُ الشحن: لا تُشحن مسألةٌ متغيّرُها هو الرأي (أو واقعتان متقابلتان بحكمٍ واحد) — تُصاغ أو تُحجب
    أو يُنقل الجوابُ إلى `ruling.value` (‏`curate valuate`، P-012)."""
    return [f"{f['masala']}: المتغيّرُ {f['var']} يفرّق القائلين ولا يغيّر الحكم ({f['hukm']}) — سؤالُ قيمةٍ "
            f"لم يُصَغ ثنائياً (‏`curate reframe … drop_var`) ولم يُحجب (‏`curate hold`)" for f in scan(c)]


def valued(c: Corpus, mid: str) -> bool:
    """مسألةٌ صيغ جوابُها قيمةً (P-012): كلُّ أقوالها الحيّة لها `ruling.value` — فسؤالُها «ما/كم/كيف» جوابُه
    القيمة لا نعم/لا، ولا يُعدّ سؤالاً غيرَ ثنائيٍّ بحكمٍ ثنائيّ (‏`lint_claims.nonbinary`/`no_hal`)."""
    qs = [q for q in c.of("Qawl") if q.get("masala_id") == mid and _live(c, q)]
    return bool(qs) and all(isinstance((q.get("ruling") or {}).get("value"), dict) for q in qs)


def value_guard(c: Corpus) -> list[str]:
    """حارسُ الشحن لقيمة الجواب (P-012 · D-147) فوق التحقّق البنيويّ في `claims.check_values`:
    مسألةٌ لها متغيّرُ جواب (أو قولٌ حيٌّ بقيمة) **وقولٌ حيٌّ بلا قيمة** لا تُشحن — يُعرض ذاك «واجب» بلا جواب
    بجانب «واجب: نصيب أربعة» فيوهم اتفاقاً أو يُسقط الجواب. ومتغيّرُ الجواب لا يُعرض واقعةً في مسألةٍ أخرى."""
    from .claims import JAWAB
    jawab = {v["id"] for v in c.of("Variable") if v.get("role") == JAWAB}
    out = []
    for m in c.of("Masala"):
        if m.get("status") == "retired":
            continue
        qs = [q for q in c.of("Qawl") if q.get("masala_id") == m["id"] and _live(c, q)]
        has = [q for q in qs if isinstance((q.get("ruling") or {}).get("value"), dict)]
        mine = jawab & set(m.get("variables", []))
        if not (has or mine):
            continue
        for q in qs:
            if q not in has:
                out.append(f"{q['id']}: قولٌ حيٌّ بلا قيمة جواب في مسألةٍ جوابُها قيمة ({', '.join(sorted(mine)) or 'value'}) — "
                           f"‏`curate valuate` أو قولٌ جديدٌ R0 بورقةٍ عمياء (P-012)")
        used = {q["ruling"]["value"]["var"] for q in has}
        if len(used) > 1:
            out.append(f"{m['id']}: أقوالُها الحيّة تجيب بمتغيّرَي جوابٍ مختلفين {sorted(used)} (P-012)")
    return out


def main(argv: list[str]) -> int:
    pack = argv[0] if argv else None
    found = scan(load(ROOT / "claims"), pack)
    for f in found:
        n = len(f["camps"])
        rule = "reframe (معسكران)" if n == 2 else f"hold ({n} معسكرات)"
        print(f"  {f['masala']}  {f['var']}  {f['hukm']}  ⇐ {rule}"
              + ("  [مشروحة]" if f["explained"] else "") + ("  [value_question:held]" if "value_question:held" in f["tags"] else ""))
    print(f"✓ متغيّرُ الرأي: {len(found)} مسألة (معسكران: {sum(len(f['camps']) == 2 for f in found)} · "
          f"ثلاثةٌ فأكثر: {sum(len(f['camps']) > 2 for f in found)})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
