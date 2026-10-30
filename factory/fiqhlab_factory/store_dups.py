"""مسحُ المخزن عن صفحاتٍ متطابقة النصّ بين كتابين (D-231 ← D-221).

**لماذا:** كتابان مستقلّان لا تتطابق صفحتاهما. فإن تطابقتا فأحدُهما (أو كلاهما) نصٌّ لم يكتبه مؤلّفُه: ولّده قارئُ
الصور أو نُسخ من مخزنٍ آخر — كنصّ «فصل في بيان أحكام الصلاة» المطابق حرفاً في الخرشي ص239 والباجوري ص8 (D-221).
ودعوى تُبنى على مثله تنسب إلى الكتاب ما ليس فيه (INV-01 · INV-02).

**الطريقة (حتميّة بلا نموذج ولا شبكة):** نصُّ كلّ صفحةٍ (مقاطعُها كلُّها بأيّ أصلٍ كانت، مطبَّعةً) يُقطَّع شِراكاً من
`SHINGLE` كلمةً متتالية؛ وزوجُ صفحتين من كتابين مختلفين يُبلَّغ عنه إن غطّت الشِّراكُ المشتركةُ `MIN_COVER` فأكثر
من شِراك أصغرهما. الاقتباسُ المعتاد (آيةٌ أو حديثٌ أو نقلٌ بلفظه) يشترك ببضع شِراك من مئات فلا يبلغ الحدّ.
⛔ ولا يُقارن كتابان من أسرةٍ واحدة (‏`trust.AUTHOR_FAMILY`): «الشرح الكبير» مطبوعٌ مع «المغني» في الصفحة نفسها
ومخزنُه مشتقٌّ من مقاطع `other_work` في مخزن المغني (D-148)، والمكمِّلُ تصويرٌ آخر للمغني نفسه (D-157).

⛔ **الأداةُ تقرير لا حذف:** لا تكتب في المخزن شيئاً. إسقاطُ نصٍّ من المخزن قرارٌ بعد مقابلة الورقتين بصورتهما.
ومع كلّ زوجٍ تُسرد الدعاوى التي مواضعُها على إحدى صفحتيه وحالُها، ليُحجب ما يُشحن منها بأداته.

تشغيل: python -m fiqhlab_factory.store_dups [--json FILE]
"""
from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path

from .arabic import normalize
from .claims import ROOT, load
from .trust import AUTHOR_FAMILY, STORE

SHINGLE = 10      # كلماتُ الشريحة: أطولُ من عبارةٍ مأثورة قصيرة، وأقصرُ من أن تُفلتها فروقُ القراءة اليسيرة
MIN_COVER = 0.5   # المقيس 2026-10-30: الزوجُ المولَّد 1.0، وأعلى ما يليه بين كتابين مستقلّين 0.075 (339 زوجاً دونه)
MIN_WORDS = 40    # صفحةٌ أقصرُ من هذا (رأسٌ أو خاتمةُ مطبعة) لا يُحكم بتطابقها


def _family(name: str) -> str:
    return AUTHOR_FAMILY.get(f"src:{name}", f"src:{name}")


def page_words(store_dir: Path = STORE) -> dict[tuple, list[str]]:
    """(الكتاب، المجلّد، الصفحة، الورقة) ⇐ كلماتُ الصفحة المطبَّعة بمقاطعها كلِّها بترتيبها في المخزن."""
    pages: dict[tuple, list[str]] = {}
    for f in sorted(store_dir.glob("*.jsonl")):
        if f.name == "llm_usage.jsonl":
            continue
        for ln in f.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            key = (f.stem, r.get("vol"), r.get("page"), r.get("leaf"))
            pages.setdefault(key, []).extend(normalize(r.get("text", "")).split())
    return pages


def scan(store_dir: Path = STORE, shingle: int = SHINGLE, min_cover: float = MIN_COVER,
         min_words: int = MIN_WORDS) -> list[dict]:
    """أزواجُ الصفحات المتطابقة بين كتابين من أسرتين مختلفتين، مرتّبةً حتميّاً."""
    pages = {k: w for k, w in page_words(store_dir).items() if len(w) >= min_words}
    shingles = {k: {" ".join(w[i:i + shingle]) for i in range(len(w) - shingle + 1)} for k, w in pages.items()}
    index: dict[str, set[tuple]] = defaultdict(set)
    for k, sh in shingles.items():
        for s in sh:
            index[s].add(k)
    shared: dict[tuple, int] = defaultdict(int)
    for keys in index.values():
        if len({_family(k[0]) for k in keys}) < 2:
            continue
        ks = sorted(keys, key=repr)
        for i, a in enumerate(ks):
            for b in ks[i + 1:]:
                if _family(a[0]) != _family(b[0]):
                    shared[(a, b)] += 1
    out = []
    for (a, b), n in shared.items():
        cover = n / min(len(shingles[a]), len(shingles[b]))
        if cover >= min_cover:
            out.append({"a": _page(a), "b": _page(b), "shared": n, "cover": round(cover, 3)})
    return sorted(out, key=lambda x: (-x["cover"], json.dumps([x["a"], x["b"]], ensure_ascii=False)))


def _page(k: tuple) -> dict:
    book, vol, page, leaf = k
    return {"source_id": f"src:{book}", "vol": vol, "page": page, "leaf": leaf}


def claims_on(findings: list[dict], base: Path | None = None) -> dict[str, list[dict]]:
    """لكلّ صفحةٍ مبلَّغٍ عنها: الدعاوى التي مواضعُها عليها، وحالُها، ومسألتُها ووسومُها."""
    c = load(base or ROOT / "claims")
    owner = {}
    for t in ("Qawl", "Sabab"):
        for e in c.of(t):
            for cid in e.get("claims", []):
                owner[cid] = e
    on: dict[str, list[dict]] = {}
    want = {(p["source_id"], p["vol"], p["page"]) for f in findings for p in (f["a"], f["b"])}
    for k in c.of("Claim"):
        for li in k.get("locus_ids", []):
            lo = c.entities.get(li) or {}
            at = (lo.get("source_id"), lo.get("vol"), lo.get("page"))
            if at in want:
                e = owner.get(k["id"]) or {}
                m = c.entities.get(e.get("masala_id"), {})
                on.setdefault(f"{at[0]} ص{at[2]}", []).append(
                    {"claim": k["id"], "status": k.get("status"), "subject": k.get("subject_ref"),
                     "masala": e.get("masala_id"), "masala_status": m.get("status"), "tags": m.get("tags", [])})
    return {p: sorted(v, key=lambda x: x["claim"]) for p, v in sorted(on.items())}


def main(argv: list[str]) -> int:
    findings = scan()
    print(f"صفحاتٌ متطابقةُ النصّ بين كتابين (شريحة {SHINGLE} كلمات · تغطيةٌ ≥ {MIN_COVER}): {len(findings)}")
    for f in findings:
        a, b = f["a"], f["b"]
        print(f"  {a['source_id']} ص{a['page']} (ورقة {a['leaf']}) ⇔ {b['source_id']} ص{b['page']} (ورقة {b['leaf']})"
              f" · تغطية {f['cover']} · {f['shared']} شريحة")
    on = claims_on(findings) if findings else {}
    for p, rows in on.items():
        print(f"  دعاوى على {p}: {len(rows)}")
        for r in rows:
            print(f"    {r['claim']} {r['status']} · {r['masala']} {r['masala_status']} {' '.join(r['tags'])}")
    if "--json" in argv:
        out = Path(argv[argv.index("--json") + 1])
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"shingle": SHINGLE, "min_cover": MIN_COVER, "min_words": MIN_WORDS,
                                   "findings": findings, "claims_on": on}, ensure_ascii=False, indent=1) + "\n",
                       encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
