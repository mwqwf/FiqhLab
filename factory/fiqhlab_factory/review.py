"""أداة المراجعة المكتبية لطابور الدعاوى المختلف عليها (M3.6).

الطابور `qa/review_queue.jsonl` يكتبه الاستخراج لثلاث علل: مقتطف مختلق (INV-01)، أو شرط يقرأ
متغيّراً غريباً، أو اختلاف النموذج الثاني. والأوّلان لا دعوى لهما أصلاً (رُفضا قبل الكتابة) فلا
يُقبلان إلا بإعادة الاستخراج؛ وأما الثالث فدعوى مكتوبة `disputed` يحسمها الإنسان بمقابلة المقتطف
بالدعوى.

`accept` ليس تعطيلاً لحارس: المقتطف محفوظ حرفياً من المخزن كما هو (D-021)، والذي يتغيّر هو
**شهادة الدلالة** وحدها — تُسجَّل `human` في `verifier.models` وفي `history` باسم المراجع، فترتفع
الرتبة المستحقة بعمل إنسان مسمّى لا بتخفيض عتبة.

الاستعمال:
  python -m fiqhlab_factory.review list [<pack>]
  python -m fiqhlab_factory.review show <qawl-id>
  python -m fiqhlab_factory.review resolve <qawl-id> accept|reject --by <اسم> [--note "..."]
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from .claims import ROOT

QUEUE = ROOT / "qa" / "review_queue.jsonl"
LOG = ROOT / "qa" / "review_log.jsonl"
DISPUTE = "النموذج الثاني لم يوافق"


def _rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def queue(pack: str = "", path: Path | None = None) -> list[dict]:
    rows = _rows(path or QUEUE)
    return [r for r in rows if not pack or r.get("qawl", "").startswith(f"qawl:{pack}.")]


def listing(pack: str = "", path: Path | None = None) -> dict[str, int]:
    rows = queue(pack, path)
    by: dict[str, int] = {}
    for r in rows:
        by[r.get("why", "—")] = by.get(r.get("why", "—"), 0) + 1
    for why, n in sorted(by.items(), key=lambda kv: -kv[1]):
        mark = "يحسمه الإنسان" if why == DISPUTE else "يحتاج إعادة استخراج"
        print(f"{n:4d} · {why} ({mark})")
    print(f"المجموع: {len(rows)}")
    return by


def show(qawl: str, path: Path | None = None) -> dict | None:
    for r in queue("", path):
        if r.get("qawl") == qawl:
            print(json.dumps(r, ensure_ascii=False, indent=1))
            return r
    print(f"ليس في الطابور: {qawl}")
    return None


def _claim_files(base: Path):
    return sorted(p for p in base.rglob("*.jsonl"))


def resolve(qawl: str, verdict: str, by: str, note: str = "",
            base: Path | None = None, path: Path | None = None, log: Path | None = None) -> dict:
    """يحسم دعوى مختلفاً عليها: accept (شهادة إنسان) أو reject (تُتقاعد الدعوى، ولا تُحذف INV-08)."""
    if verdict not in ("accept", "reject"):
        raise SystemExit("الحكم accept أو reject")
    if not by.strip():
        raise SystemExit("لا حسم بلا اسم مراجع (--by)")
    qpath, base = path or QUEUE, base or ROOT / "claims"
    rows = _rows(qpath)
    item = next((r for r in rows if r.get("qawl") == qawl), None)
    if item is None:
        raise SystemExit(f"ليس في الطابور: {qawl}")
    if item.get("why") != DISPUTE:
        raise SystemExit(f"هذه العلّة لا تُحسم بالمراجعة بل بإعادة الاستخراج: {item.get('why')}")
    stamp = time.strftime("%Y-%m-%d")
    entry = f"{stamp} مراجعة بشرية ({by}): {verdict}" + (f" — {note}" if note else "")
    touched = 0
    for f in _claim_files(base):
        out, changed = [], False
        for ln in f.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            e = json.loads(ln)
            if e.get("entity") == "Claim" and e.get("subject_ref") == qawl and e.get("status") == "disputed":
                e["history"] = e.get("history", []) + [entry]
                if verdict == "accept":
                    v = e.get("verifier") or {"models": [], "agree": False}
                    e["verifier"] = {"models": sorted(set(v.get("models", []) + [f"human:{by}"])), "agree": True}
                    e["status"], e["trust"] = "active", "R1"
                else:
                    e["status"] = "retired"
                changed = True
                touched += 1
            elif e.get("entity") == "Qawl" and e.get("id") == qawl and verdict == "accept":
                e["trust"] = "R1"
                changed = True
            out.append(e)
        if not changed:
            continue
        if verdict == "accept":
            out = _with_table(out, qawl)
        f.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in out), encoding="utf-8")
    if not touched:
        raise SystemExit(f"لا دعوى مختلفاً عليها لـ{qawl} في claims/ (أُعيد الاستخراج؟)")
    (log or LOG).parent.mkdir(parents=True, exist_ok=True)
    with (log or LOG).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"date": stamp, "qawl": qawl, "verdict": verdict, "by": by, "note": note,
                             "why": item.get("why"), "claims": touched}, ensure_ascii=False) + "\n")
    rest = [r for r in rows if r is not item]
    qpath.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rest), encoding="utf-8")
    print(f"✓ {qawl}: {verdict} بيد {by} ({touched} دعوى) — بقي في الطابور {len(rest)}")
    return {"qawl": qawl, "verdict": verdict, "claims": touched, "queue": len(rest)}


def _with_table(rows: list[dict], qawl: str) -> list[dict]:
    """جدول القرار لا يُكتب إلا للقول المقبول (كما في الاستخراج)، ولا يُكرَّر."""
    q = next((e for e in rows if e.get("entity") == "Qawl" and e.get("id") == qawl), None)
    if q is None:
        return rows
    scope = qawl.rsplit(".", 1)[-1] if qawl.rsplit(".", 1)[-1].isdigit() else ""
    source_scope = q["madhhab"] + (f".{scope}" if scope else "")
    for e in rows:
        if e.get("entity") == "DecisionTable" and e.get("masala_id") == q["masala_id"] \
                and e.get("source_scope") == source_scope:
            if any(r.get("qawl_id") == qawl for r in e.get("rows", [])):
                return rows
            e["rows"] = e.get("rows", []) + [{"when": q["ruling"]["conditions"], "then": q["ruling"]["hukm"],
                                              "qawl_id": qawl}]
            return rows
    return rows + [{"entity": "DecisionTable", "masala_id": q["masala_id"], "source_scope": source_scope,
                    "rows": [{"when": q["ruling"]["conditions"], "then": q["ruling"]["hukm"], "qawl_id": qawl}],
                    "default": "UNKNOWN"}]


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    cmd, args = argv[0], argv[1:]
    opts = {a: b for a, b in zip(args, args[1:]) if a.startswith("--")}
    if cmd == "list":
        listing(args[0] if args and not args[0].startswith("--") else "")
    elif cmd == "show":
        return 0 if show(args[0]) else 1
    elif cmd == "resolve":
        resolve(args[0], args[1], opts.get("--by", ""), opts.get("--note", ""))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
