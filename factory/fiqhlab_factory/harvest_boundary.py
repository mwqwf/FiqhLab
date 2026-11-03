"""تشخيص قطع سقف الكلمات فقط، لا بوابة أهلية ولا شهادة تمام المعنى.

قراءة بلا كتابة: python -m fiqhlab_factory.harvest_boundary sabab|edge CANDIDATES [--store DIR]
يعاد الكشف من المصدر الحالي؛ علم المرشح الوارد لا يُصدَّق ولا يدخل الهوية.
لا يغير هذا التشخيص export/verify/apply/linker أو الأحكام القديمة.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from .arabic import normalize
from .trust import load_store

NOTICE = ("تشخيص سقف الكلمات فقط؛ عدم القطع لا يثبت اكتمال المعنى أو سلامة صدر النص. "
          "لا يمنع هذا التشخيص الاستعمال في export/verify/apply/linker ولا يغير الأحكام التاريخية.")


def print_warning(rows: list[dict]) -> None:
    """تنبيه ظاهر مع الحصاد الجديد، دون تغيير النص المنقول."""
    count = sum(r["harvest_boundary"]["word_limit_truncated"] is True for r in rows)
    print(f"⚠ مقتطفات قطعها سقف الكلمات: {count}؛ ليست جملًا مكتملة بالضرورة. {NOTICE}")


def diagnose(row: dict, kind: str, *, store: Path | None = None) -> dict:
    """يعيد قياس الحد من الموضع المصدري، ولا يستعمل metadata المرشح."""
    if kind not in ("sabab", "edge"):
        raise ValueError("نوع التشخيص غير معروف")
    from . import sabab, edges_harvest
    out = {"word_limit_truncated": None, "reason": "source_not_matched", "notice": NOTICE}
    sid, page, path = row.get("source_id"), row.get("page"), row.get("path")
    if not isinstance(sid, str) or not sid.startswith("src:") or page is None or not path:
        return {**out, "reason": "missing_location"}
    slug = sid.removeprefix("src:")
    if (not slug or slug in (".", "..") or any(c in slug for c in ("/", "\\", ":", "\0"))
            or type(page) is not int or (row.get("vol") is not None and type(row["vol"]) is not int)
            or not isinstance(path, list) or any(not isinstance(p, str) or not p for p in path)):
        return {**out, "reason": "invalid_candidate"}
    if not isinstance(row.get("excerpt"), str) or (kind == "edge" and row.get("kind") not in edges_harvest.KINDS):
        return {**out, "reason": "invalid_candidate"}
    segs = load_store(sid, store) if store is not None else load_store(sid)
    matches = []
    needle = normalize(row["excerpt"])
    for seg in segs:
        if (seg.get("page") != page or seg.get("path") != path
                or (row.get("vol") is not None and seg.get("vol") != row["vol"])
                or seg.get("origin", "author") != "author"):
            continue
        text = normalize(seg["text"])
        details = (edges_harvest.sentence_details(row["kind"], text) if kind == "edge"
                   else sabab.sentence_details(text))
        for detail in details:
            if detail[-2] == needle:
                matches.append({**detail[-1], "source_text_sha256": hashlib.sha256(seg["text"].encode()).hexdigest()})
    if not matches:
        return out
    if len({(m["word_limit_truncated"], m["stop"]) for m in matches}) != 1:
        return {**out, "reason": "ambiguous_source", "matches": len(matches)}
    return {**out, **{k: matches[0][k] for k in ("word_limit", "word_limit_truncated", "stop")},
            "reason": "source_recomputed", "matches": len(matches),
            "source_text_sha256": sorted({m["source_text_sha256"] for m in matches})}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("sabab", "edge"))
    parser.add_argument("candidates", type=Path)
    parser.add_argument("--store", type=Path)
    args = parser.parse_args(argv)
    # تُستكمل القراءة والتشخيص قبل طباعة شيء؛ لا ملف مخرجات أو كتابة جانبية.
    rows = [json.loads(line) for line in args.candidates.read_text(encoding="utf-8").splitlines() if line.strip()]
    report = [{"index": i, "source_id": row.get("source_id"), "page": row.get("page"),
               **diagnose(row, args.kind, store=args.store)} for i, row in enumerate(rows, 1)]
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
