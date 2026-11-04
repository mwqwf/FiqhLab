"""جرد بحثي لصيغ الترجيح في متن المغني، تنفيذًا لبند MT في خطة الاستئناف.

الأربع المقيسة فقط: والصحيح، والأولى، والأول أصح، ظاهر المذهب؛ الفاء بديل
الواو، وصيغة «ظاهر المذهب» تقبل الحرف وغيابه. وجود اللفظ ليس
نسبة اختيار إلى ابن قدامة: قد يكون تصحيح رواية أو حكاية اختيار غيره. لا ينتج
الجرد Claim أو Ikhtiyar، ولا يختار قولًا أو يغيّر رتبة أو حجبًا. النص الخام
كاملًا بحدود مقطعه، ومواقع اللفظ في النص المطبّع لا في النص الخام.

تشغيل بلا شبكة أو كتابة: python -m fiqhlab_factory.qudama_inventory faraid --json
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from .arabic import normalize
from .claims import Corpus, ROOT, in_kitab, load, pack_kitabs

SOURCE = "src:al-mughni"
VERSION = "qudama-inventory.v1"
PATTERNS = {
    "sahih": r"[وف]الصحيح",
    "awla": r"[وف]الاولي",
    "awwal_asahh": r"[وف]الاول\s+اصح",
    "zahir_madhhab": r"[وف]?ظاهر\s+المذهب",
}
# الواو والفاء حرفا وصل؛ حدّ الكلمة يمنع «الصحيحة» ونحوها.
MATCHERS = {k: re.compile(r"(?<!\w)(?:" + p + r")(?!\w)") for k, p in PATTERNS.items()}


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _segment_id(seg: dict) -> str:
    return "segment:" + _sha(SOURCE + "|" + _json(seg))[:24]


def _same_page(a: dict, b: dict) -> bool:
    # لا نساوي جزءًا معلومًا بجزء مفقود، ولا صفحتين مجهولتين.
    return a.get("page") is not None and a.get("page") == b.get("page") and a.get("vol") == b.get("vol")


def _same_path(a: dict, b: dict) -> bool:
    return bool(a.get("path")) and [normalize(p) for p in a["path"]] == [normalize(p) for p in b.get("path", [])]


def scan(c: Corpus, segs: list[dict], pack: str) -> dict:
    """دالة قراءة نقيّة؛ سياق مكاني للمراجعة لا ربط دلالي ولا حكم فقهي."""
    kitabs = pack_kitabs(c, pack)
    masail = {m["id"]: m for m in c.of("Masala")
              if m.get("bab_id") == f"bab:{pack}" and m.get("status", "active") == "active"}
    qawls = defaultdict(list)
    for q in c.of("Qawl"):
        if q.get("masala_id") in masail and q.get("status", "active") == "active":
            qawls[q["masala_id"]].append(q)
    texts = {t["key"]: t["body"] for t in c.of("Text")
             if t.get("lang") == "ar" and t.get("level") == "student"}
    anchors = []
    for mid, qs in qawls.items():
        for q in qs:
            for cid in q.get("claims", []):
                claim = c.entities.get(cid, {})
                if (c.types.get(cid) != "Claim" or claim.get("status") != "active"
                        or claim.get("subject_ref") != q["id"]):
                    continue
                for lid in claim.get("locus_ids", []):
                    loc = c.entities.get(lid, {})
                    if c.types.get(lid) == "Locus" and loc.get("source_id") == SOURCE and normalize(loc.get("excerpt", "")):
                        anchors.append((mid, q["id"], cid, lid, loc))

    author = {}
    lines = defaultdict(list)
    for line, seg in enumerate(segs, 1):
        if seg.get("origin") == "author" and in_kitab(seg, kitabs) and isinstance(seg.get("text"), str):
            sid = _segment_id(seg)
            author[sid] = seg
            lines[sid].append(line)
    rows = []
    used = set()
    for sid, seg in sorted(author.items()):
        normalized = normalize(seg["text"])
        hits = sorted((m.start(), m.end(), kind, m.group())
                      for kind, regex in MATCHERS.items() for m in regex.finditer(normalized))
        if not hits:
            continue
        matched = defaultdict(list)
        for mid, qid, cid, lid, loc in anchors:
            if _same_page(seg, loc) and _same_path(seg, loc) and normalize(loc["excerpt"]) in normalized:
                matched[mid].append({"qawl_id": qid, "claim_id": cid, "locus_id": lid,
                                     "excerpt": loc["excerpt"]})
        nearby = []
        for mid in sorted(matched):
            m = masail[mid]
            nearby.append({"masala_id": mid, "title": texts.get(m.get("title_key"), ""),
                           "question": texts.get(m.get("question_key"), ""),
                           "tags": copy.deepcopy(m.get("tags", [])),
                           "anchors": sorted(matched[mid], key=_json),
                           "qawls": [copy.deepcopy(q) for q in sorted(qawls[mid], key=lambda q: q["id"])]})
        # المجاورة بالورقة الفيزيائية فقط، لا page+1 ولا ترتيب السطور أو ورقة من الشرح الكبير.
        neighbors = {"before": [], "after": []}
        leaf = seg.get("leaf")
        if type(leaf) is int:
            for nid, other in sorted(author.items()):
                if (other.get("vol") == seg.get("vol") and other.get("path", [])[:1] == seg.get("path", [])[:1]
                        and type(other.get("leaf")) is int):
                    for direction, step in (("before", -1), ("after", 1)):
                        if other["leaf"] == leaf + step:
                            neighbors[direction].append(nid)
                            used.add(nid)
        used.add(sid)
        for start, end, kind, phrase in hits:
            rows.append({"id": "marker:" + _sha(f"{sid}|{kind}|{start}|{end}")[:24],
                         "source_id": SOURCE, "segment_id": sid, "kind": kind,
                         "normalized_phrase": phrase, "normalized_span": [start, end],
                         "status": "unreviewed", "attribution": None, "selected_qawl_id": None,
                         "context": copy.deepcopy(neighbors), "nearby_masail": copy.deepcopy(nearby)})
    rows.sort(key=lambda r: (author[r["segment_id"]].get("leaf") is None,
                             str(author[r["segment_id"]].get("vol", "")),
                             author[r["segment_id"]].get("leaf") or 0,
                             r["segment_id"], r["normalized_span"][0]))
    segments = [{"id": sid, "source_id": SOURCE, "store_record_indices": lines[sid],
                 **copy.deepcopy(author[sid]), "text_sha256": _sha(author[sid]["text"])} for sid in sorted(used)]
    return {"version": VERSION, "pack": pack, "source_id": SOURCE,
            "limitations": ["جرد الصيغ الأربع فقط؛ لا قياس لاسترجاع سائر صيغ الترجيح.",
                            "كل لفظ غير محكّم، وقد يكون حكاية رواية أو ترجيح غير المؤلف.",
                            "المسائل سياق مكاني من مقتطفات في المقطع نفسه، بمصدر وجزء وصفحة ومسار مطابق؛ لا ربط دلالي.",
                            "النص وحدته مقطع المخزن، لا جملة مكتملة ولا مقابلة صورة جديدة.",
                            "لا إنشاء دعوى أو اختيار، ولا تعديل رتبة أو حجب أو حزمة."],
            "summary": {"store_segments": len(segs), "author_segments_in_scope": len(author),
                        "markers": len(rows), "by_kind": dict(sorted(Counter(r["kind"] for r in rows).items())),
                        "with_nearby_masail": sum(bool(r["nearby_masail"]) for r in rows),
                        "without_nearby_masail": sum(not r["nearby_masail"] for r in rows)},
            "segments": segments, "markers": rows}


def inventory(pack: str = "faraid", *, claims_dir: Path | None = None, store_path: Path | None = None) -> dict:
    c = load(claims_dir or ROOT / "claims")
    if c.errors:
        raise ValueError("تعذّر الجرد: مدوّنة غير سليمة: " + "; ".join(c.errors[:3]))
    path = store_path or ROOT / "factory/store/al-mughni.jsonl"
    raw = path.read_bytes()
    segs = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    result = scan(c, segs, pack)
    result["store_sha256"] = hashlib.sha256(raw).hexdigest()
    result["corpus_sha256"] = _sha(_json({"entities": c.entities, "types": c.types}))
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pack", nargs="?", default="faraid")
    parser.add_argument("--json", action="store_true", help="الجرد كاملًا بصيغة JSON على المخرج القياسي")
    args = parser.parse_args(argv)
    result = inventory(args.pack)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("جرد غير محكّم لصيغ الترجيح في متن المغني؛ لا اختيار منسوب ولا تغيير للدعاوى.")
        print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
