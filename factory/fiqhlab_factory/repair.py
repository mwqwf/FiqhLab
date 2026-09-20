"""إصلاح آليّ لصنفٍ واحدٍ من أعطاب الاستخراج: «شرطٌ يقرأ متغيّراً ليس من المسألة».

**العلّة:** النموذج المستخرِج يكتب أحياناً شرطاً على مفتاحٍ لم يُعرّفه في `variables`،
فيُحتجز القول في الطابور صوناً لسلامة الرسم (شرطٌ على متغيّرٍ غير معرَّف لا يُقيَّم).
وهذه **علّةُ إعلانٍ ناقص لا علّةُ حقيقة**: المقتطف موجود، والنسبة لم تُدقَّق بعد.

**العلاج:** نسأل النموذج عن **تعريف المتغيّرات الغائبة وحدها** (نوعها وقيمها واسمها
بالعربية والإنجليزية) في سياق سؤال المسألة ونصّ صفحتها، ثم نُعلنها في المسألة
ونمرّر القول على **المسار العاديّ نفسه**: تدقيقٌ دلاليّ بنموذجٍ من عائلةٍ أخرى،
ورتبةُ R1 عند الموافقة وR0 عند النزاع، وبندُ طابورٍ عند عدم الموافقة.

⛔ ولا يُخترع هنا شيء: لا مقتطف، ولا حكم، ولا نسبة — المخترَع تعريفُ متغيّرٍ
كان النموذج نفسه قد بنى شرطه عليه، ولولا نسيانُه إعلانَه لَمَا وقع العطب.
⛔ ولا يُسقط الشرط ويُكتب القول مطلقاً: ذاك تحريفٌ للنصّ لا إصلاحٌ له.

تشغيل: python -m fiqhlab_factory.repair <pack> <source-id> "<كتاب>"
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from .arabic import normalize
from .claims import ROOT, expr_vars
from .extract import HUKMS, MADHHABS, VERIFY_PROMPT, arabic_condition, bind, slug, snap, texts
from .llm import EXTRACTOR, VERIFIER, Client
from .trust import excerpt_hash, load_store

VARS_PROMPT = """أنت مساعد في مصنع بيانات فقهية. عندنا مسألة من كتاب «{title}»، وشرطٌ على قولٍ فيها
يذكر مفاتيح متغيّرات **لم تُعرَّف**. عرّفها لنا من سياق النص، ولا تضف مسائل ولا أقوالاً ولا أحكاماً.

سؤال المسألة: {question}
المفاتيح الناقصة: {keys}
الشرط كما كُتب: {cond}

لكل مفتاح أعد: key (كما هو حرفاً بحرف)، type من bool|enum|int، values (قائمة نصوص، لـenum وحده)،
ar: اسم الواقعة بالعربية في كلمتين أو ثلاث (سؤالاً عن حال، مثل «استهلّ الجنين»)، en: مقابله الإنجليزي،
role اختياري من shart|mani|sabab.
أعد JSON فقط: {{"variables":[...]}}

نصّ الصفحة:
{text}
"""


def _queue_rows(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def repair(pack: str, source_id: str, kitab: str) -> dict:
    root = ROOT / "claims" / pack
    qpath = ROOT / "qa" / "review_queue.jsonl"
    rows = _queue_rows(qpath)
    targets = [r for r in rows if r.get("why") == "شرط يقرأ متغيّراً ليس من المسألة" and r.get("qawl", "").startswith(f"qawl:{pack}.")]
    if not targets:
        print("✓ لا بند من هذا الصنف")
        return {}
    segs = [s for s in load_store(source_id) if s.get("kitab") == kitab]
    pages: dict[int, list[dict]] = {}
    for s in segs:
        pages.setdefault(s["page"], []).append(s)
    src = next(json.loads(ln) for ln in (ROOT / "claims" / "common" / "sources.jsonl").read_text(encoding="utf-8").splitlines()
               if ln.strip() and json.loads(ln)["id"] == source_id)
    title = src["title"]
    ext, ver = Client(EXTRACTOR), Client(VERIFIER)

    # القول يُعرف مسألته من معرّفه: qawl:<pack>.b<page>.<masala>.<madhhab>[.n]
    by_masala: dict[str, list[dict]] = {}
    for r in targets:
        mid = "masala:" + r["qawl"][len("qawl:"):].rsplit(".", 1)[0]
        if mid.rsplit(".", 1)[-1].isdigit():
            mid = mid.rsplit(".", 1)[0]
        mid = mid.rsplit(".", 1)[0] if mid.rsplit(".", 1)[-1] in MADHHABS else mid
        by_masala.setdefault(mid, []).append(r)

    stats = {"masail": 0, "declared": 0, "fixed": 0, "agreed": 0, "disputed": 0, "failed": 0}
    fixed_qawls: set[str] = set()
    for mid, items in sorted(by_masala.items()):
        page = int(mid.split(".b", 1)[1].split(".", 1)[0])
        f = next((p for p in sorted(root.glob("*.jsonl")) if f'"{mid}"' in p.read_text(encoding="utf-8")), None)
        if f is None:
            stats["failed"] += len(items)
            continue
        chunk_rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
        masala = next((r for r in chunk_rows if r.get("entity") == "Masala" and r.get("id") == mid), None)
        if masala is None:
            stats["failed"] += len(items)
            continue
        scope = mid[len("masala:"):].split(".")[0] + "." + mid[len("masala:"):].split(".")[1]  # <pack>.b<page>
        stray = sorted({v for r in items for v in (r.get("stray_vars") or [])} |
                       {v for r in items if not r.get("stray_vars")
                        for v in expr_vars(bind(r["draft"].get("conditions") or {}, scope) or {})})
        stray = [v for v in stray if v not in masala.get("variables", [])]
        if not stray:
            continue
        keys = [v.rsplit(".", 1)[-1] for v in stray]
        question = next((r.get("body", "") for r in chunk_rows
                         if r.get("entity") == "Text" and r.get("key") == masala.get("question_key", "")
                         and r.get("lang") == "ar"), "")
        text = "\n".join(s["text"] for s in pages.get(page, []))[:6000]
        # اللصقُ يجري على صفحات الكتاب كلّها لا على صفحة المسألة وحدها: المقتطفُ قد يكون من جارتها
        page_text = {p: "\n".join(s["text"] for s in segs_of) for p, segs_of in pages.items()}
        got, _ = ext.ask(VARS_PROMPT.format(title=title, question=question, keys="، ".join(keys),
                                            cond=json.dumps(items[0]["draft"].get("conditions"), ensure_ascii=False),
                                            text=text), tag=f"repair-vars:{mid}")
        defs = {slug(str(v.get("key", ""))): v for v in ((got or {}).get("variables") or []) if isinstance(v, dict)}
        new_rows: list[dict] = []
        declared = []
        for vid, key in zip(stray, keys):
            v = defs.get(key)
            if not v or not (v.get("ar") or "").strip():
                continue
            new_rows.append({"entity": "Variable", "id": vid, "name_key": f"text:{vid[4:]}.name",
                             "type": v.get("type") if v.get("type") in ("bool", "enum", "int") else "bool",
                             **({"values": [str(x) for x in v["values"]]} if v.get("values") else {}),
                             **({"role": v["role"]} if v.get("role") in ("shart", "mani", "sabab") else {})})
            new_rows += texts(vid, f"{vid[4:]}.name", "name", v.get("ar", ""), v.get("en", ""))
            declared.append(vid)
        if not declared:
            stats["failed"] += len(items)
            continue
        stats["masail"] += 1
        stats["declared"] += len(declared)
        masala["variables"] = sorted(set(masala.get("variables", [])) | set(declared))
        var_ids = set(masala["variables"])
        vardefs = [{"key": v["id"].rsplit(".", 1)[-1],
                    "ar": next((t["body"] for t in new_rows if t.get("entity") == "Text"
                                and t.get("key") == v["name_key"] and t.get("lang") == "ar"), "")}
                   for v in new_rows if v.get("entity") == "Variable"]

        for r in items:
            qid, q = r["qawl"], r["draft"]
            cond = bind(q.get("conditions") or {"const": True}, scope)
            if cond is None or not expr_vars(cond) <= var_ids:
                stats["failed"] += 1
                continue
            # المقتطف يُلصق بنصّ المخزن بالمسار نفسه (INV-01): لا تُقبل دعوى بلا موضع
            snapped = snap(q.get("excerpt", ""), page_text, q.get("page"))
            if not snapped:
                stats["failed"] += 1
                continue
            pg, excerpt = snapped
            seg = next((sg for sg in pages[pg] if excerpt in normalize(sg["text"])), None)
            if seg is None:
                stats["failed"] += 1
                continue
            madhhab = q.get("madhhab") if q.get("madhhab") in MADHHABS else "other"
            hukm = q.get("hukm") if q.get("hukm") in HUKMS else None
            if not hukm:
                stats["failed"] += 1
                continue
            who = q.get("holder") or madhhab
            cond_ar = arabic_condition(cond, q.get("conditions"), vardefs)
            verdict, vmodel = ver.ask(VERIFY_PROMPT.format(title=title, excerpt=excerpt, who=who, question=question,
                                                           hukm=hukm, cond=(f"القيد المذكور مع القول: {cond_ar}" if cond_ar
                                                                            else "ولا قيد مع هذا القول.")),
                                      tag=f"repair-verify:{qid}")
            agree = bool((verdict or {}).get("agree"))
            cond_ok = (verdict or {}).get("condition_supported")
            stats["agreed" if agree else "disputed"] += 1
            lid = "loc:" + hashlib.sha1(f"{source_id}|{pg}|{excerpt}".encode()).hexdigest()[:16]
            cid = "claim:" + hashlib.sha1(f"{lid}|{qid}".encode()).hexdigest()[:16]
            new_rows.append({"entity": "Locus", "id": lid, "source_id": source_id, "path": seg["path"], "page": pg,
                             "excerpt": excerpt, "excerpt_hash": excerpt_hash(excerpt)})
            new_rows.append({"entity": "Claim", "id": cid, "kind": "attribution", "subject_ref": qid,
                             "statement": f"{who}: {hukm}", "locus_ids": [lid],
                             "extractor": {"model": "repair", "version": "m3.v1.repair", "run": f.stem},
                             "verifier": {"models": [vmodel], "agree": agree,
                                          **({"condition_supported": bool(cond_ok)} if cond_ok is not None else {})},
                             "trust": "R1" if agree else "R0", "status": "active" if agree else "disputed"})
            new_rows.append({"entity": "Qawl", "id": qid, "masala_id": mid, "madhhab": madhhab,
                             **({"holder": q["holder"]} if q.get("holder") else {}), "rank_in_madhhab": "unknown",
                             "ruling": {"hukm": hukm, "conditions": cond}, "trust": "R1" if agree else "R0",
                             "claims": [cid]})
            if agree:
                new_rows.append({"entity": "DecisionTable", "masala_id": mid, "source_scope": madhhab,
                                 "rows": [{"when": cond, "then": hukm, "qawl_id": qid}], "default": "UNKNOWN"})
            else:
                rows.append({"why": "النموذج الثاني لم يوافق", "qawl": qid, "excerpt": excerpt,
                             "verifier": verdict, "model": vmodel})
            fixed_qawls.add(qid)
            stats["fixed"] += 1

        have = {(r.get("entity"), r.get("id") or r.get("key"), r.get("lang")) for r in chunk_rows}
        # جدولُ القرار بلا معرّف: يُميَّز بمسألته ونطاقه حتى لا يتكرّر
        have |= {("DecisionTable", r.get("masala_id"), r.get("source_scope")) for r in chunk_rows if r.get("entity") == "DecisionTable"}
        for r in new_rows:
            k = (("DecisionTable", r.get("masala_id"), r.get("source_scope")) if r.get("entity") == "DecisionTable"
                 else (r.get("entity"), r.get("id") or r.get("key"), r.get("lang")))
            if k not in have:
                have.add(k)
                chunk_rows.append(r)
        f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in chunk_rows), encoding="utf-8")
        print(f"✓ {mid}: أُعلن {len(declared)} متغيّراً، وأُصلح {len([r for r in items if r['qawl'] in fixed_qawls])} قولاً", flush=True)

    kept = [r for r in rows if not (r.get("why") == "شرط يقرأ متغيّراً ليس من المسألة" and r.get("qawl") in fixed_qawls)]
    qpath.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept), encoding="utf-8")
    print(f"✓ الإصلاح: {stats}")
    return stats


def main(argv: list[str] | None = None) -> int:
    a = argv if argv is not None else sys.argv[1:]
    if len(a) < 3:
        print(__doc__)
        return 2
    repair(a[0], a[1], a[2])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
