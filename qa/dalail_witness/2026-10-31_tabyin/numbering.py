"""D-274 · الشرط (٢) من ملحق P-018 (ب): قياسُ ترقيم دلائل 23023 على مواضع المخزن — لا نصَّ من الشاملة في الناتج.

لكلّ صفحةٍ من «تبيين الحقائق» ج6 في `claims/faraid` يؤخذ موضعٌ حيٌّ (نصُّه من صور طبعة بولاق نفسها، D-020) ويُقاس
ثلاثيُّ كلماته المطبَّعة على صفحة دلائل **بالرقم المطبوع نفسه** (page_id = 1588 + الصفحة) وعلى جارتيها.
الموضعُ «مقيس» إن بلغت أعلى الثلاث ≥20٪ من ثلاثيّاته (دون ذلك قراءةٌ آليّةٌ مشوّهة لا تشهد لشيء)، و«مطابق» إن
كانت صفحتُه وحدها أعلى الثلاث. ⚠️ كان المعيارُ الأوّل «≥60٪ في صفحته» فأعطى 5 من 14 وكلُّ الـ14 أعلاها صفحتُها:
الفرقُ رسمُ المطبوع القديم وأخطاءُ القراءة لا الترقيم، فعُدّل إلى «أيُّ الصفحات تحويه» وهو ما يُقاس به الترقيم. المدخل: ردودُ `get_pages` الخامُ (خارج المستودع، INV-09).
تشغيل: python qa/dalail_witness/2026-10-31_tabyin/numbering.py <raw.json…>  ⇐ numbering.jsonl بجواره
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "factory"))
from fiqhlab_factory.arabic import normalize  # noqa: E402

OFFSET = 1588   # ج6 في دلائل يبدأ page_id 1590 بالصفحة 2


def grams(t: str) -> set:
    w = normalize(t).split()
    return {" ".join(w[i:i + 3]) for i in range(len(w) - 2)}


def main(raws: list[str]) -> None:
    pages = {}
    for f in raws:
        for p in json.loads(Path(f).read_text(encoding="utf-8"))["pages"]:
            s = p["source"]
            if s["part"] == "6":
                pages[s["page"]] = grams(s["text"].split("ــ")[0])
    loci = {}
    for f in sorted((ROOT / "claims" / "faraid").glob("tabyin_al_haqaiq*.jsonl")):
        for ln in f.read_text(encoding="utf-8").splitlines():
            r = json.loads(ln)
            if r.get("entity") == "Locus" and r.get("page") in pages and len(r["excerpt"].split()) >= 8:
                loci[r["id"]] = r
    out = []
    for r in sorted(loci.values(), key=lambda x: (x["page"], x["id"])):
        page, g = r["page"], grams(r["excerpt"])
        score = {q: round(len(g & pages[q]) / len(g), 3) for q in (page - 1, page, page + 1) if q in pages}
        top = max(score.values())
        if top < 0.2:
            continue
        best = [q for q, v in score.items() if v == top]
        out.append({"locus": r["id"], "store_page": page, "dalail_page_id": OFFSET + page, "scores": score,
                    "match": best == [page]})
    dst = Path(__file__).with_name("numbering.jsonl")
    dst.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in out), encoding="utf-8")
    print(f"✓ {sum(x['match'] for x in out)} من {len(out)} موضعاً مقيساً على الصفحة نفسها (من {len(loci)} موضعاً) ⇐ {dst.name}")


if __name__ == "__main__":
    main(sys.argv[1:])
