"""D-311 · الشرط (٢): قياسُ ترقيم الأجزاء الجديدة من الكتب المسجَّلة بردّ دلائل نفسِه — لا نصَّ من الشاملة في الناتج.

لكلّ صفحةٍ قُرئت بـ`get_pages` (ردودٌ خامّ خارج المستودع، INV-09، مستخرَجةٌ آلياً من سجلّ الجلسة) يُكتب الجزءُ والرقمُ
المطبوع ومعرّفُها، وتُقاس الإزاحةُ الثابتة للجزء: `page = page_id − offset`.
  · الحاوي الكبير (6157) ج7 بالإزاحة 2819 (باب إقرار الوارث بوارث) وج10 بالإزاحة 4526 (باب طلاق المريض)
  · مختصر اختلاف العلماء (6222) ج2 بالإزاحة 365 (العدّة · طلاق المريض)
  · الذخيرة (1717) ج13 بالإزاحة 4953 (ص51–52، الباب السابع في العصبات) — إزاحةُ D-310 نفسُها
تشغيل: python qa/dalail_witness/2026-11-02_d311/numbering.py <raw.json…>  ⇐ ملفّاتُ ‎*_numbering.jsonl بجواره
"""
import json
import sys
from pathlib import Path

OFFSETS = {(6157, "7"): ("hawi_j7_numbering.jsonl", 2819), (6157, "10"): ("hawi_j10_numbering.jsonl", 4526),
           (6222, "2"): ("ikhtilaf_j2_numbering.jsonl", 365), (1717, "13"): ("dhakhira_j13_numbering.jsonl", 4953)}


def main(raws: list[str]) -> None:
    seen: dict[tuple, dict] = {}
    for f in raws:
        for p in json.loads(Path(f).read_text(encoding="utf-8")).get("pages", []):
            s = p.get("source") or {}
            key = (s.get("bookId"), str(s.get("part")))
            if p.get("status") != "ok" or key not in OFFSETS:
                continue
            off = OFFSETS[key][1]
            seen[(key, s["pageId"])] = {"book_id": s["bookId"], "page_id": s["pageId"], "part": str(s["part"]),
                                        "page": s["page"], "offset": off,
                                        "breadcrumb": [b.get("title") for b in s.get("breadcrumb") or []][-2:],
                                        "matched": s["pageId"] - off == s["page"]}
    here = Path(__file__).parent
    for key, (name, _) in OFFSETS.items():
        rows = [v for (k, _), v in sorted(seen.items(), key=lambda kv: kv[0][1]) if k == key]
        (here / name).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        print(name, len(rows), "مطابقة:", sum(r["matched"] for r in rows))


if __name__ == "__main__":
    main(sys.argv[1:])
