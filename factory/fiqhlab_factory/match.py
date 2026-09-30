"""مطابقة المصادر (M3.4): من قولٍ في كتاب مقارن إلى موضعه في كتاب المذهب.

الغاية رتبيّة لا تزيينية: الرتبة R3 «منصوص في المذهب» لا تُنال إلا بمقتطف من كتاب معدود في
السجل كتابَ مذهبٍ يطابق مذهب القول (TRUST_MODEL)، فبلا هذه الخطوة يبقى كل الباب R1/R2.

والبحث هنا **حتميّ بلا نموذج**: يرشّح مقاطع كتاب المذهب بتشابه معجميّ موزون بـIDF، ويكتب
المرشَّحات في `qa/match_queue.jsonl` — **ولا يكتب دعوى ولا يرفع رتبة**، لأن الدلالة لا تُثبت
بتشابه ألفاظ (D-002): يحسمها نموذجان أو إنسان مسمّى عبر أداة المراجعة (D-023).
ومعرّف كل مرشَّح مشتقّ من موضعه فتكرار التشغيل لا يُكرّر البنود.

الاستعمال:
  python -m fiqhlab_factory.match <pack> <src:كتاب-المذهب> [--k 5] [--min 0.12]
  python -m fiqhlab_factory.match confirm <معرّف-المرشَّح> --excerpt "..." --by <اسم>
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import time
from pathlib import Path

from .arabic import normalize
from .claims import ROOT, load
from .trust import STORE, compute_rank, excerpt_hash, load_store, verified_loci, verify_locus

QUEUE = ROOT / "qa" / "match_queue.jsonl"
MIN_SCORE = 0.12   # دون هذا تشابهٌ عابر لا يستحق نظر مدقّق
STOP = {normalize(w) for w in (
    "في", "من", "على", "الى", "عن", "ان", "انه", "اذا", "لا", "ما", "هذا", "هذه", "ذلك", "قال",
    "وقال", "وقد", "قد", "كان", "لم", "لو", "ثم", "او", "الا", "به", "له", "هو", "هي", "عند",
    "بين", "كل", "غير", "بعد", "قبل", "حتى", "مع", "الذي", "التي", "وهو", "وهي", "فان", "فاذا")}


def words(text: str) -> list[str]:
    return [w for w in re.split(r"[^\w]+", normalize(text)) if len(w) > 2 and w not in STOP]


def _idf(segments: list[dict]) -> dict[str, float]:
    n, df = len(segments) or 1, {}
    for s in segments:
        for w in set(words(s["text"])):
            df[w] = df.get(w, 0) + 1
    return {w: math.log(1 + n / c) for w, c in df.items()}


def score(query: list[str], seg_words: list[str], idf: dict[str, float]) -> float:
    """تشابه جيب التمام على أوزان IDF (الاستعلام والمقطع كيسا كلمات)."""
    if not query or not seg_words:
        return 0.0
    qv: dict[str, float] = {}
    for w in query:
        qv[w] = qv.get(w, 0.0) + idf.get(w, math.log(2))
    sv: dict[str, float] = {}
    for w in seg_words:
        sv[w] = sv.get(w, 0.0) + idf.get(w, math.log(2))
    dot = sum(v * sv.get(w, 0.0) for w, v in qv.items())
    norm = math.sqrt(sum(v * v for v in qv.values())) * math.sqrt(sum(v * v for v in sv.values()))
    return dot / norm if norm else 0.0


def query_of(c, qawl: dict) -> list[str]:
    """استعلام القول: سؤال مسألته وعنوانها ومقتطف دعواه (لا اسم المذهب: لفظ عامّ يشوّش)."""
    masala = c.entities.get(qawl.get("masala_id", ""), {})
    parts = []
    for key in ("question_key", "title_key"):
        for lang in ("ar",):
            t = c.entities.get(f"{masala.get(key, '')}.{lang}")
            if t:
                parts.append(t["body"])
    for cid in qawl.get("claims", []):
        claim = c.entities.get(cid, {})
        for lid in claim.get("locus_ids", []):
            loc = c.entities.get(lid)
            if loc:
                parts.append(loc["excerpt"])
    if qawl.get("holder"):
        parts.append(qawl["holder"])
    return words(" ".join(parts))


def candidates(c, qawl: dict, segments: list[dict], k: int = 5, min_score: float = MIN_SCORE) -> list[dict]:
    idf = _idf(segments)
    q = query_of(c, qawl)
    scored = []
    for s in segments:
        if s.get("origin", "author") != "author":     # متن المؤلف وحده (D-014)
            continue
        v = score(q, words(s["text"]), idf)
        if v >= min_score:
            scored.append({"score": round(v, 4), "page": s.get("page"), "vol": s.get("vol"),
                           "path": s["path"], "text": s["text"]})
    scored.sort(key=lambda r: (-r["score"], r.get("page") or 0))
    return scored[:k]


def run(pack: str, source_id: str, k: int = 5, min_score: float = MIN_SCORE,
        base: Path | None = None, store: Path | None = None, queue: Path | None = None) -> dict:
    c = load(base or ROOT / "claims")
    if c.errors:
        raise SystemExit("✗ مدوّنة معطوبة:\n" + "\n".join(c.errors[:10]))
    src = c.entities.get(source_id)
    if not src:
        raise SystemExit(f"مصدر غير مسجَّل: {source_id}")
    if "madhhab_text" not in src.get("role", []):
        raise SystemExit(f"{source_id} ليس معدوداً كتابَ مذهب في السجل، فلا يرفع إلى R3")
    segments = load_store(source_id, store) if store else load_store(source_id)
    if not segments:
        raise SystemExit(f"لا نص في المخزن لـ{source_id} (انظر docs/LOCAL_TASKS.md بند L-03)")
    qawls = [q for q in c.of("Qawl")
             if c.entities.get(q["masala_id"], {}).get("bab_id") == f"bab:{pack}"
             and q["madhhab"] == src.get("madhhab")]
    qpath = queue or QUEUE
    known = set()
    if qpath.exists():
        known = {json.loads(ln)["id"] for ln in qpath.read_text(encoding="utf-8").splitlines() if ln.strip()}
    rows, hit = [], 0
    for q in sorted(qawls, key=lambda e: e["id"]):
        cands = candidates(c, q, segments, k, min_score)
        if not cands:
            continue
        hit += 1
        for r in cands:
            mid = f"{q['id']}@{source_id}#{r.get('vol') or 0}.{r.get('page') or 0}"
            if mid in known:
                continue
            rows.append({"id": mid, "qawl": q["id"], "madhhab": q["madhhab"], "source_id": source_id,
                         "hukm": q["ruling"]["hukm"], "vol": r.get("vol"), "page": r.get("page"),
                         "path": r["path"], "score": r["score"], "text": r["text"],
                         "why": "مرشَّح مطابقة (M3.4) — لا دعوى حتى تُتحقَّق دلالته"})
    qpath.parent.mkdir(parents=True, exist_ok=True)
    with qpath.open("a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    out = {"qawls": len(qawls), "matched": hit, "candidates": len(rows)}
    print(f"✓ مطابقة {pack} ← {source_id}: {out['matched']} من {out['qawls']} قولاً لها مرشَّحات، "
          f"و{out['candidates']} مرشَّحاً جديداً في {qpath.name}")
    return out


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    if argv[0] == "confirm":
        confirm(argv[1], opts.get("--excerpt", ""), opts.get("--by", ""))
        return 0
    run(argv[0], argv[1], int(opts.get("--k", 5)), float(opts.get("--min", MIN_SCORE)))
    return 0


def confirm(mid: str, excerpt: str, by: str, base: Path | None = None, store: Path | None = None,
            queue: Path | None = None) -> dict:
    """يثبّت مرشَّحاً بيد إنسان مسمّى: موضع ودعوى في كتاب المذهب، ثم **رتبة محسوبة** لا معلنة.

    المقتطف يجب أن يكون منسوخاً حرفياً من نص المقطع (INV-01)، ويتحقَّق منه `verify_locus` نفسه
    الذي يحرس الحزم، ثم تُعاد الرتبة من `compute_rank` — فلا يرفعها هذا الأمر بيده.
    """
    if not by.strip():
        raise SystemExit("لا تثبيت بلا اسم مراجع (--by)")
    qpath, root = queue or QUEUE, base or ROOT / "claims"
    rows = [json.loads(ln) for ln in qpath.read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if qpath.exists() else []
    item = next((r for r in rows if r["id"] == mid), None)
    if item is None:
        raise SystemExit(f"ليس في طابور المطابقة: {mid}")
    segments = load_store(item["source_id"], store or STORE)
    locus = {"source_id": item["source_id"], "path": item["path"], "page": item["page"],
             "excerpt": excerpt, "excerpt_hash": ""}
    if item.get("vol"):
        locus["vol"] = item["vol"]
    locus["excerpt_hash"] = excerpt_hash(excerpt)
    why = verify_locus(locus, segments)
    if why:
        raise SystemExit(f"✗ المقتطف لا يثبت: {why}")
    lid = "loc:" + hashlib.sha1(f"{item['source_id']}|{item['page']}|{normalize(excerpt)}".encode()).hexdigest()[:16]
    locus["id"], cid = lid, "claim:" + lid[4:]
    stamp = time.strftime("%Y-%m-%d")
    target = next((f for f in sorted(root.rglob("*.jsonl"))
                   if any(json.loads(ln).get("id") == item["qawl"]
                          for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip())), None)
    if target is None:
        raise SystemExit(f"لا ملف فيه {item['qawl']}")
    out = [json.loads(ln) for ln in target.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if any(e.get("id") == cid for e in out):
        raise SystemExit(f"مثبَّت من قبل: {cid}")
    out.append({"entity": "Locus", **locus})
    out.append({"entity": "Claim", "id": cid, "kind": "attribution", "subject_ref": item["qawl"],
                "statement": f"{item['madhhab']} (نص المذهب): {item['hukm']}", "locus_ids": [lid],
                "verifier": {"models": [f"human:{by}"], "agree": True}, "trust": "R1", "status": "active",
                "history": [f"{stamp} مطابقة مصادر (M3.4) ثبّتها {by} من {item['source_id']}"]})
    qawl = next(e for e in out if e.get("id") == item["qawl"])
    qawl["claims"] = sorted(set(qawl.get("claims", []) + [cid]))
    target.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in out), encoding="utf-8")
    c = load(root)
    if c.errors:
        raise SystemExit("✗ المدوّنة فسدت بالتثبيت:\n" + "\n".join(c.errors[:5]))
    ok = verified_loci(c, store or STORE)
    rank = compute_rank(c, c.entities[item["qawl"]], ok)
    # الرتبة المحسوبة للقول وحده؛ والدعوى الجديدة لها موضعٌ واحد ثبّته إنسان ⇒ R1
    # (‏كانت رتبة القول تُكتب على الدعوى فيُعلن بيان الحزمة دعاوى R3 لا تستحقّها)
    out = [dict(e, trust=rank) if e.get("id") == item["qawl"] else e for e in out]
    target.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in out), encoding="utf-8")
    rest = [r for r in rows if r["id"] != mid and r["qawl"] != item["qawl"]]  # بقية مرشَّحات القول تسقط
    qpath.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rest), encoding="utf-8")
    print(f"✓ {item['qawl']}: ثبّت {by} موضعه في {item['source_id']} ص{item['page']} ⇐ الرتبة {rank}")
    return {"qawl": item["qawl"], "locus": lid, "claim": cid, "rank": rank}


# ⛔ نقطةُ الدخول في آخر الملفّ: كانت قبل `confirm`، فيُنفَّذ `main` ولم يُعرَّف `confirm` بعدُ ⇒
#    `python -m fiqhlab_factory.match confirm …` كان يموت بـ`NameError`، فطريقُ R3 البشريُّ لم يكن يعمل من سطر الأوامر.
if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
