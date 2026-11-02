"""قياسُ M5.3 بتعريف الخارطة حرفاً (D-307): «الرسمُ المرجعيّ لمسائل المواريث بدعاوى لا تقلّ رتبتها عن R2».

يقرأ **الحزمةَ المبنيّة** (`packs/<pack>/graph.jsonl`) لا المدوّنة: فالرسمُ المرجعيّ هو ما يُشحن. ثم يعدّ حتمياً:
  ١. **المسائل:** ما كلُّ أقواله ≥R2، وما فيه قولٌ R1 واحدٌ على الأقلّ، وما كلُّ أقواله R1؛ وكذلك للخلافيّة
     وحدها (مفتاحا حكمٍ فأكثر بين أقوالها، `claims.ruling_key`).
  ٢. **الأقوال R1:** مفصّلةً بالمذاهب الأربعة و`other` والظاهريّة.
  ٣. **الحوافّ المحكيّة** (`Sabab` · `Qaida` · `Edge` ذاتُ الدعوى): رتبةُ أعلى دعوى نشطةٍ لكلٍّ. والمحسوبةُ
     (`similar_to`، D-063) ليست دعوى فلا رتبةَ لها، فتُعدّ ولا تُحكم.
  ٤. **أثرُ الحاسبة:** أقوالُ المذاهب الأربعة R1 في مسائل جسر الخلاف (`claims/faraid/khilaf_map.jsonl`: `masail`
     و`links` و`candidates`)، مرتّبةً بعدد رموز الحلّال التي تمسّ مسألتَها، ثم كونِ القولِ مرشَّحاً لوجه.

⛔ أداةُ قياسٍ لا تكتب شيئاً ولا تغيّر تعريف المرحلة؛ والحكمُ بالأرقام في D-307.

تشغيل: python -m fiqhlab_factory.graph_r2 [<pack>] [--json] [--top N]
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from .claims import ROOT, ruling_key

RANKS = ["R0", "R1", "R2", "R3", "R3+", "R4"]
FOUR = ("hanafi", "maliki", "shafii", "hanbali")
GROUPS = FOUR + ("other", "zahiri")


def _at_least(rank: str | None, floor: str = "R2") -> bool:
    return rank in RANKS and RANKS.index(rank) >= RANKS.index(floor)


def _jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def measure(graph: list[dict], bridge: list[dict] | None = None, top: int = 15) -> dict:
    """القياسُ على كيانات الحزمة (`graph`) وصفوف الجسر (`bridge`). دالّةٌ نقيّة: لا تقرأ ملفّاً."""
    by = defaultdict(list)
    for e in graph:
        by[e.get("entity")].append(e)
    claims = {c["id"]: c for c in by["Claim"]}
    masail = {m["id"]: m for m in by["Masala"]}
    qawls_of = defaultdict(list)
    for q in by["Qawl"]:
        qawls_of[q["masala_id"]].append(q)

    # ١) المسائل
    rows = {"all": Counter(), "khilafi": Counter()}
    r1_masail = []
    for mid, qs in sorted(qawls_of.items()):
        ranks = [q.get("trust") for q in qs]
        # الرتبةُ المفقودة أو R0 ليست R1؛ تبقى عائقاً ظاهراً ولا تُطمس في عدّها.
        state = ("below_r1_or_unknown" if any(r not in RANKS or r == "R0" for r in ranks)
                 else "all_r2" if all(_at_least(r) for r in ranks)
                 else "only_r1" if all(r == "R1" for r in ranks) else "some_r1")
        khilafi = len({ruling_key(q.get("ruling")) for q in qs}) > 1
        for scope in ("all", "khilafi") if khilafi else ("all",):
            rows[scope][state] += 1
            rows[scope]["total"] += 1
        if "R1" in ranks:
            r1_masail.append(mid)
    no_qawl = sorted(m for m in masail if m not in qawls_of)

    # ٢) الأقوال R1 بالمذهب
    qawl_ranks = {g: Counter() for g in GROUPS}
    for q in by["Qawl"]:
        g = q.get("madhhab") if q.get("madhhab") in GROUPS else "other"
        qawl_ranks[g][q.get("trust") or "?"] += 1
    r1_by = {g: qawl_ranks[g].get("R1", 0) for g in GROUPS}

    # ٣) الحوافّ المحكيّة: رتبةُ أعلى دعوى نشطة
    def best(ids):
        rs = [claims[k].get("trust") for k in ids if k in claims and claims[k].get("status", "active") == "active"]
        rs = [r for r in rs if r in RANKS]
        return max(rs, key=RANKS.index) if rs else None

    edges = {}
    for kind, ents in (("Sabab", by["Sabab"]), ("Qaida", by["Qaida"]),
                       ("Edge", [e for e in by["Edge"] if e.get("origin") != "computed"])):
        got = Counter(best(e.get("claims", [])) or "بلا دعوى" for e in ents)
        edges[kind] = {"total": len(ents), "ge_r2": sum(v for k, v in got.items() if _at_least(k)),
                       "ranks": dict(sorted(got.items()))}
    computed = sum(1 for e in by["Edge"] if e.get("origin") == "computed")

    # ٤) أثرُ الحاسبة: أقوالُ الأربعة R1 في مسائل الجسر
    codes_of = defaultdict(set)
    cand = set()
    for r in bridge or []:
        ms = set(r.get("masail", []))
        for lst in (r.get("links") or {}).values():
            ms |= {x.get("masala_id") for x in lst}
        for x in r.get("candidates") or []:
            ms.add(x.get("masala_id"))
            cand.add(x.get("qawl_id"))
        for m in ms:
            codes_of[m].add(r.get("code"))
    impact = []
    for q in by["Qawl"]:
        if q.get("madhhab") in FOUR and q.get("trust") == "R1" and q["masala_id"] in codes_of:
            impact.append({"qawl": q["id"], "madhhab": q["madhhab"], "masala": q["masala_id"],
                           "hukm": ruling_key(q.get("ruling")), "codes": sorted(codes_of[q["masala_id"]]),
                           "candidate": q["id"] in cand})
    impact.sort(key=lambda x: (-x["candidate"], -len(x["codes"]), x["qawl"]))
    r1_four_total = sum(r1_by[g] for g in FOUR)
    return {
        "qawls": len(by["Qawl"]),
        "qawl_ranks": {g: dict(sorted(c.items())) for g, c in qawl_ranks.items()},
        "r1_by": r1_by, "r1_four": r1_four_total, "r1_total": sum(r1_by.values()),
        "masail": {k: dict(v) for k, v in rows.items()}, "masail_without_qawl": len(no_qawl),
        "r1_masail": r1_masail,
        "edges": edges, "computed_edges": computed,
        "bridge_masail": len(codes_of),
        "calculator_r1_four": len(impact), "calculator_top": impact[:top],
        "met_literal": bool(masail) and bool(qawls_of) and not no_qawl
        and all(mid in masail for mid in qawls_of)
        and rows["all"]["all_r2"] == rows["all"]["total"]
        and all(v["ge_r2"] == v["total"] for v in edges.values()),
    }


def run(pack: str = "faraid", top: int = 15, root: Path = ROOT) -> dict:
    graph = _jsonl(root / "packs" / pack / "graph.jsonl")
    if not graph:
        raise SystemExit(f"✗ لا حزمةَ مبنيّة: packs/{pack}/graph.jsonl")
    bridge = _jsonl(root / "claims" / pack / "khilaf_map.jsonl")
    return measure(graph, bridge, top)


def report(s: dict) -> None:
    a, k = s["masail"]["all"], s["masail"].get("khilafi", {})
    print("## M5.3 بتعريف الخارطة — الرسمُ المرجعيّ بدعاوى ≥R2 (من الحزمة المبنيّة)")
    print(f"- المسائل ذاتُ الأقوال: {a.get('total', 0)} — كلُّ أقوالها ≥R2: {a.get('all_r2', 0)}"
          f" · فيها R1: {a.get('some_r1', 0)} · كلُّها R1: {a.get('only_r1', 0)}"
          f" · فيها R0 أو رتبةٌ مجهولة: {a.get('below_r1_or_unknown', 0)}"
          f" (ومسائلُ بلا قولٍ في الحزمة: {s['masail_without_qawl']})")
    print(f"- الخلافيّةُ منها: {k.get('total', 0)} — كلُّ أقوالها ≥R2: {k.get('all_r2', 0)}"
          f" · فيها R1: {k.get('some_r1', 0)} · كلُّها R1: {k.get('only_r1', 0)}"
          f" · فيها R0 أو رتبةٌ مجهولة: {k.get('below_r1_or_unknown', 0)}")
    print(f"- الأقوال: {s['qawls']} · R1: {s['r1_total']} — الأربعة {s['r1_four']} ("
          + " · ".join(f"{g} {s['r1_by'][g]}" for g in FOUR)
          + f") · other {s['r1_by']['other']} · الظاهريّة {s['r1_by']['zahiri']}")
    for kind, v in s["edges"].items():
        print(f"- حوافّ {kind}: {v['total']} — ≥R2: {v['ge_r2']} · الرتب: {v['ranks']}")
    print(f"- حوافُّ similar_to المحسوبة (لا دعوى ولا رتبة، D-063): {s['computed_edges']}")
    print(f"- مسائلُ جسر الخلاف: {s['bridge_masail']} · أقوالُ الأربعة R1 فيها: {s['calculator_r1_four']}")
    for x in s["calculator_top"]:
        print(f"  · {x['qawl']} ({x['hukm']}){' ★مرشَّح' if x['candidate'] else ''} ⇐ {', '.join(x['codes'])}")
    print("- الحكم بالتعريف الحرفيّ: " + ("✅ متحقّق" if s["met_literal"] else "⛔ لم يتحقّق — الرسم ناقص أو فيه رتب دون R2 أو مجهولة"))


def main(argv: list[str]) -> int:
    pack = next((a for a in argv if not a.startswith("--") and not a.isdigit()), "faraid")
    top = int(argv[argv.index("--top") + 1]) if "--top" in argv else 15
    s = run(pack, top)
    if "--json" in argv:
        print(json.dumps({k: v for k, v in s.items() if k != "r1_masail"}, ensure_ascii=False, indent=1))
    else:
        report(s)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
