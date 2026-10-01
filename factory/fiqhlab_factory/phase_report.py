"""تقريرُ مرحلةٍ مقيس من مصدر الحقيقة، لا من أرقامٍ منسوخة في الوثائق.

تشغيل: python -m fiqhlab_factory.phase_report [<pack>] [--json]
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

from .claims import ROOT
from .ready import blockers
from .review import DISPUTE, QUEUE, _rows


def _jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def snapshot(pack: str = "faraid") -> dict:
    entities = []
    for path in sorted((ROOT / "claims" / pack).glob("*.jsonl")):
        entities.extend(_jsonl(path))
    qawls = [e for e in entities if e.get("entity") == "Qawl"]
    claims = [e for e in entities if e.get("entity") == "Claim"]
    ready = blockers(pack)
    audits = [r for r in _jsonl(ROOT / "qa" / "audits" / "log.jsonl")
              if r.get("pack") == pack and not r.get("void")]
    cands = [r for r in _rows(ROOT / "qa" / "edge_candidates.jsonl")
             if not isinstance(r.get("masala_id"), str) or r["masala_id"].startswith(f"masala:{pack}.")]
    queue = [r for r in _rows(QUEUE) if r.get("qawl", "").startswith(f"qawl:{pack}.")]
    return {
        "pack": pack,
        "entities": len(entities),
        "qawls": len(qawls),
        "qawl_trust": dict(sorted(Counter(q.get("trust", "?") for q in qawls).items())),
        "claims": len(claims),
        "claim_status": dict(sorted(Counter(c.get("status", "?") for c in claims).items())),
        # سببُ الخلاف (D-094): المتحقَّقُ في الدعاوى، والمرشَّحُ المحصود المربوط بمسألةٍ ينتظر المحقّق
        "sabab": sum(e.get("entity") == "Sabab" for e in entities),
        "sabab_candidates": sum(bool(r.get("masala_id", "").startswith(f"masala:{pack}."))
                                for r in _rows(ROOT / "qa" / "sabab_candidates.jsonl")
                                if isinstance(r.get("masala_id"), str)),
        # الحوافُّ المحكيّة (M3.12): المتحقَّقُ في الدعاوى بأنواعه، والمرشَّحُ المحصود بأنواعه (الكلّ · المربوط)
        "edges": dict(sorted(Counter(e.get("type") for e in entities
                                     if e.get("entity") == "Edge" and e.get("origin") != "computed").items())),
        "edge_candidates": {k: {"all": sum(r.get("kind") == k for r in cands),
                                "linked": sum(r.get("kind") == k and r.get("scope") == "masala" for r in cands)}
                            for k in ("qaida", "asl", "exception")},
        "queue": len(queue),
        "queue_disputed": sum(r.get("why") == DISPUTE for r in queue),
        "latest_audit": audits[-1] if audits else None,
        "ready": ready["ready"],
        "blockers": ready["reasons"],
    }


def report(pack: str = "faraid") -> dict:
    s = snapshot(pack)
    print(f"## تقرير مرحلة — {pack}")
    # ⚠️ عدُّ المدوّنة كلِّها **يشمل المقاعَدة** (قولٌ رُدّت دعاواه كلُّها — `drop_refuted`)؛
    #    و`ready` يعدّ الأقوالَ **الحيّة** وحدها بعد إسقاطه، فيختلف الرقمان عمداً.
    print(f"- الكيانات: {s['entities']} · الأقوال (تشمل المقاعَدة): {s['qawls']} · الدعاوى: {s['claims']}")
    print("- رتب الأقوال (تشمل المقاعَدة): " + " · ".join(f"{k}={v}" for k, v in s["qawl_trust"].items()))
    print(f"- أسباب الخلاف: متحقَّقة {s['sabab']} · مرشّحة مربوطة {s['sabab_candidates']}")
    ec = s["edge_candidates"]
    print("- الحوافّ المحكيّة: متحقَّقة " + (" · ".join(f"{k}={v}" for k, v in s["edges"].items()) or "0")
          + " · مرشّحة " + " · ".join(f"{k}={v['all']} (مربوط {v['linked']})" for k, v in ec.items()))
    print(f"- الطابور: {s['queue']} · المختلف عليه: {s['queue_disputed']}")
    if s["latest_audit"]:
        a = s["latest_audit"]
        print(f"- آخر تدقيق صالح: pass={a.get('pass')} · {a.get('date', 'بلا تاريخ')}")
    else:
        print("- آخر تدقيق صالح: لا يوجد")
    if s["ready"]:
        print("- بوابة الحزمة: ✅ جاهزة")
    else:
        print("- بوابة الحزمة: ⛔ " + " | ".join(s["blockers"]))
    return s


def main(argv: list[str]) -> int:
    pack = next((a for a in argv if not a.startswith("--")), "faraid")
    s = snapshot(pack) if "--json" in argv else report(pack)
    if "--json" in argv:
        print(json.dumps(s, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
