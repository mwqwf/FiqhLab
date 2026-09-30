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
  python -m fiqhlab_factory.review digest [<pack>]        # ملخّصٌ واحد للحسم السريع
  python -m fiqhlab_factory.review resolve <qawl-id> accept|reject --by <اسم> [--note "..."]
  python -m fiqhlab_factory.review reconcile <pack> [--dry-run]   # مصالحةُ الطابور مع الدعاوى (حتميّ)
  python -m fiqhlab_factory.review tables <pack>           # صفُّ جدول القرار لكلّ قولٍ متَّفقٍ عليه بلا صفّ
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


IMAMS = {
    "hanafi": ["أبو حنيفة", "أبي حنيفة", "الحنفية", "أصحاب أبي حنيفة"],
    "maliki": ["مالك", "المالكية", "أصحاب مالك"],
    "shafii": ["الشافعي", "الشافعية", "أصحاب الشافعي"],
    "hanbali": ["أحمد", "الحنابلة", "أصحاب أحمد"],
    "zahiri": ["داود", "أهل الظاهر", "الظاهرية", "ابن حزم"],
}


def _names_hint(excerpt: str, qawl: dict) -> str:
    """هل في المقتطف اسمُ صاحب القول أو إمامِ مذهبه؟ قرينةٌ للإنسان، لا حكمٌ ولا رفع رتبة."""
    from .arabic import normalize
    text = normalize(excerpt)
    holder = (qawl.get("holder") or "").strip()
    if holder and normalize(holder) in text:
        return f"المقتطف يذكر «{holder}» صراحةً"
    names = IMAMS.get(qawl.get("madhhab", ""), [])
    found = [n for n in names if normalize(n) in text]
    if found:
        return f"المقتطف يذكر «{found[0]}»"
    if qawl.get("madhhab") == "other" and not holder:
        return "⚠️ قولٌ بلا صاحبٍ مسمّى في النسبة"
    return "⚠️ لا اسمَ لصاحب القول ولا لإمام مذهبه في المقتطف"


def digest(pack: str = "", out: Path | None = None, base: Path | None = None, path: Path | None = None) -> Path:
    """
    ملخّصٌ واحد يحسم به الإنسان الطابور بأقلّ وقت (M3.6): لكل دعوى مختلفٍ فيها **سؤالُ مسألتها**،
    والقولُ ومَن يُنسب إليه وحكمُه، والمقتطفُ بنصّه، وعلّةُ اعتراض النموذج الثاني، وأمرا الحسم
    جاهزين للنسخ. وما لا يحسمه الإنسان (مقتطفٌ مختلق أو شرطٌ غريب) يُعدّ ولا يُفصَّل: علاجُه
    إعادةُ الاستخراج لا المراجعة.
    """
    base = base or ROOT / "claims"
    rows = queue(pack, path)
    ent: dict[str, dict] = {}
    for f in _claim_files(base):
        for ln in f.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            e = json.loads(ln)
            key = e.get("id") or ""
            if key:
                ent[key] = e
    texts: dict[str, str] = {}
    for e in ent.values():
        if e.get("entity") == "Text" and e.get("lang") == "ar":
            texts.setdefault(e.get("key", ""), e.get("body", ""))

    disputed = [r for r in rows if r.get("why") == DISPUTE]
    other: dict[str, int] = {}
    for r in rows:
        if r.get("why") != DISPUTE:
            other[r.get("why", "—")] = other.get(r.get("why", "—"), 0) + 1

    # ترتيبٌ يُقصِّر الوقت: ما يذكر المقتطفُ صاحبَه أولاً (أقربُ إلى القبول)، وما لا اسم فيه آخِراً
    def flagged(r: dict) -> bool:
        q = ent.get(r.get("qawl", ""), {})
        return _names_hint(r.get("excerpt") or (r.get("draft") or {}).get("excerpt", ""), q).startswith("⚠️")

    disputed.sort(key=flagged)
    n_flagged = sum(1 for r in disputed if flagged(r))
    lines = [f"# طابور المراجعة — ملخّص الحسم ({time.strftime('%Y-%m-%d')})", "",
             f"يحسمه الإنسان: **{len(disputed)}** — منها {len(disputed) - n_flagged} يذكر مقتطفُها صاحبَ القول، "
             f"و**{n_flagged}** بلا اسمٍ فيه (مرشَّحةٌ للرفض، وهي في آخر الملف).",
             "ولكلّ بندٍ أمرٌ جاهز: انسخه وبدّل الاسم.", ""]
    for i, r in enumerate(disputed, 1):
        qid = r.get("qawl", "")
        q = ent.get(qid, {})
        masala = ent.get(q.get("masala_id", ""), {})
        question = texts.get(f"text:{q.get('masala_id', '')[7:]}.q", "") or masala.get("name_key", "")
        hukm = (q.get("ruling") or {}).get("hukm", "—")
        who = q.get("holder") or q.get("madhhab") or "—"
        # قرينةٌ حتميّة لا حكم: أيذكر المقتطفُ صاحبَ القول أو إمامَ مذهبه؟ (تُسرِّع نظر الإنسان)
        excerpt = r.get("excerpt") or (r.get("draft") or {}).get("excerpt", "")
        hint = _names_hint(excerpt, q)
        lines += [
            f"## {i}. `{qid}`",
            f"- **المسألة:** {question or '—'}",
            f"- **القول:** {who} ⇐ {hukm}",
            f"- **قرينة:** {hint}",
            f"- **المقتطف:** «{r.get('excerpt') or (r.get('draft') or {}).get('excerpt', '—')}»",
            f"- **اعتراض المدقّق:** {(r.get('verifier') or {}).get('why', '—')}",
            "",
            "```bash",
            f"python -m fiqhlab_factory.review resolve {qid} accept --by <اسمك>   # المقتطف يدلّ على النسبة",
            f"python -m fiqhlab_factory.review resolve {qid} reject --by <اسمك>   # لا يدلّ",
            "```",
            "",
        ]
    if other:
        lines += ["## ما لا يحسمه الإنسان (إعادة استخراج لا مراجعة)", ""]
        lines += [f"- {n} · {why}" for why, n in sorted(other.items(), key=lambda kv: -kv[1])] + [""]
    p = out or ROOT / "qa" / "review_digest.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"✓ ملخّص الطابور: {p} ({len(disputed)} للحسم، و{sum(other.values())} لإعادة الاستخراج)")
    return p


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
    # كل بنود هذا القول تخرج من الطابور: الاستخراج إلحاقيّ فقد يتكرّر البند، فيبقى توأمُه
    # فيفشل حسمُه بعدها بـ«لا دعوى مختلفاً عليها»
    rest = [r for r in rows if r.get("qawl") != qawl]
    qpath.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rest), encoding="utf-8")
    print(f"✓ {qawl}: {verdict} بيد {by} ({touched} دعوى) — بقي في الطابور {len(rest)}")
    return {"qawl": qawl, "verdict": verdict, "claims": touched, "queue": len(rest)}


ORPHAN = "بند يتيم: لا دعوى مختلفٌ فيها لقوله في الدعاوى (أُعيد استخراج قطعته؟)"


def reconcile_rows(pack: str, entities: dict[str, dict], disputed: dict[str, list[dict]],
                   rows: list[dict]) -> tuple[list[dict], dict]:
    """يُصالح طابورَ «النموذج الثاني لم يوافق» مع الدعاوى — حتميّاً بلا نموذج.

    ⛔⛔ **قفلان دائمان كشفهما القياسُ (2026-09-29) يسدّهما هذا:**
      ١. **قولٌ R0 مختلفٌ فيه خارجَ الطابور** (أربعة عشر قولاً كتبها `repair` ونسي بندها): الحَكَمُ
         لا يرى إلا الطابور، فلا يُحسم أبداً، ويحجز الحزمةَ بـ«R0 لا يُشحن». ⇐ يُضاف بندُه بمقتطفه.
      ٢. **بندٌ لا قولَ له في الدعاوى** (اثنا عشر بنداً من قطعٍ أُعيد استخراجها): الحَكَمُ يتخطّاه كلَّ
         شوطٍ بلا نداء، فيبقى عددُ الطابور فوق الصفر أبداً — **والتدقيقُ البصريّ ينتظر خلوَّه**
         (‏`audit_visual.cycle`). ⇐ يُعاد تصنيفُه `ORPHAN` ويبقى في الطابور للتاريخ، ولا يُحذف.
    ⛔ ومدوّنةٌ فارغةٌ لا يُحكم بها: بلا كيانات لا يُعرف يتيمٌ من غيره، فلا يُمسّ شيء.
    """
    stats = {"added": 0, "orphaned": 0}
    if not entities:
        return rows, stats
    prefix = f"qawl:{pack}."
    live = {q for q, cl in disputed.items() if q.startswith(prefix) and q in entities and cl}
    queued = set()
    out = []
    for r in rows:
        q = r.get("qawl", "")
        if r.get("why") == DISPUTE and q.startswith(prefix):
            if q not in live:
                r = dict(r, why=ORPHAN, was=DISPUTE)
                stats["orphaned"] += 1
            else:
                queued.add(q)
        out.append(r)
    for q in sorted(live - queued):
        claim = disputed[q][0]
        locus = next((entities[li] for li in claim.get("locus_ids", []) if li in entities), {})
        out.append({"why": DISPUTE, "qawl": q, "excerpt": locus.get("excerpt", ""),
                    "verifier": {"agree": False, "why": "لم يُحفظ سببُ الاعتراض (بندٌ أُعيد إلى الطابور)"},
                    "model": (claim.get("verifier") or {}).get("models", [""])[0], "restored": True})
        stats["added"] += 1
    return out, stats


def reconcile(pack: str, base: Path | None = None, path: Path | None = None) -> dict:
    """`python -m fiqhlab_factory.review reconcile <pack>` — المصالحةُ نفسُها على الملفّات."""
    base, qpath = base or ROOT / "claims", path or QUEUE
    entities: dict[str, dict] = {}
    disputed: dict[str, list[dict]] = {}
    for f in _claim_files(base):
        for ln in f.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            e = json.loads(ln)
            if e.get("id"):
                entities[e["id"]] = e
            if e.get("entity") == "Claim" and e.get("status") == "disputed":
                disputed.setdefault(e["subject_ref"], []).append(e)
    rows, stats = reconcile_rows(pack, entities, disputed, _rows(qpath))
    if stats["added"] or stats["orphaned"]:
        qpath.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"✓ مصالحةُ الطابور ({pack}): أُعيد {stats['added']} قولاً مختلفاً فيه، وصُنّف {stats['orphaned']} بنداً يتيماً")
    return stats


def restore_tables(pack: str, base: Path | None = None) -> int:
    """`review tables <pack>` — لكلّ قولٍ متَّفقٍ عليه (فوق R0) بلا صفٍّ في جدول القرار صفُّه (حتميّ).

    ⛔ سدٌّ لما أسقطه نطاقُ `madhhab` في `repair`/`reextract` (القولُ الثاني يصطدم بجدول الأوّل)
    ولما رفعه التحكيمُ R1 بلا جدول. الصفُّ من شرط القول وحكمه كما هما، فلا يُخترع شيء.
    """
    base = base or ROOT / "claims"
    added = 0
    for f in sorted((base / pack).glob("*.jsonl")):
        rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
        tabled = {r["qawl_id"] for e in rows if e.get("entity") == "DecisionTable" for r in e.get("rows", [])}
        todo = [e["id"] for e in rows if e.get("entity") == "Qawl" and e.get("trust") != "R0" and e["id"] not in tabled]
        for q in todo:
            rows = _with_table(rows, q)
        if todo:
            f.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in rows), encoding="utf-8")
            added += len(todo)
    print(f"✓ جداول القرار ({pack}): أُضيف صفٌّ لـ{added} قولاً")
    return added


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
    elif cmd == "digest":
        digest(args[0] if args and not args[0].startswith("--") else "")
    elif cmd == "show":
        return 0 if show(args[0]) else 1
    elif cmd == "reconcile":
        reconcile(args[0] if args else "faraid")
    elif cmd == "resolve":
        resolve(args[0], args[1], opts.get("--by", ""), opts.get("--note", ""))
    elif cmd == "tables":
        restore_tables(args[0] if args else "faraid")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
