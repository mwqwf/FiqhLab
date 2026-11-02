"""D-310 · الشرط (٢): قياسُ ترقيم الكتابين الجديدين بردّ دلائل نفسِه — لا نصَّ من الشاملة في الناتج.

لكلّ صفحةٍ قُرئت بـ`get_pages` (ردودٌ خامّ خارج المستودع، INV-09) يُكتب الجزءُ والرقمُ المطبوع ومعرّفُها، وتُقاس الإزاحةُ
الثابتة للجزء: `page = page_id − offset`. الذخيرة للقرافي (1717) ج13 بالإزاحة 4953، ومختصر اختلاف العلماء للطحاوي
(6222) ج4 بالإزاحة 1379.
تشغيل: python qa/dalail_witness/2026-11-02_d310/numbering.py <raw.json…>  ⇐ ‏dhakhira_j13_numbering.jsonl وikhtilaf_j4_numbering.jsonl بجواره
"""
import json
import sys
from pathlib import Path

OFFSETS = {(1717, "13"): ("dhakhira_j13_numbering.jsonl", 4953), (6222, "4"): ("ikhtilaf_j4_numbering.jsonl", 1379)}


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
