"""ربطُ جمل السبب والحوافّ غير المربوطة بمسألةٍ مرشّحة (M5.9 · D-308) — حتميٌّ بلا شبكة، والحكمُ للجنة.

**ما تسدّه:** `sabab.harvest` و`edges_harvest.harvest` يربطان الجملةَ بالمسألة التي يقع آخرُ مقتطفٍ من أقوالها
**قبلها في الصفحة نفسها**؛ فإن لم يسبقها مقتطفٌ في صفحتها (أوّلُ الصفحة، أو صفحةٌ بلا قولٍ مستخرَج) بقيت «بلا ربط»
(`scope: unlinked`) فلا يسأل عنها أحد. هذه الأداةُ **تقترح** لكلٍّ منها مسألةً من الحزمة، ولا تكتب ربطاً:

  ١. المرشَّحاتُ: مسائلُ الحزمة التي لأقوالها موضعٌ في المصدر نفسه على بُعد `WINDOW` صفحاتٍ من الجملة؛ فإن لم
     تكن فكلُّ مسائل الحزمة القائمة — فمسألةُ «الوصية لوارث» مستخرجةٌ من المغني وحده ولا موضعَ لها في
     بداية المجتهد، وجملةُ سببها في البداية لا تجدها لو اقتصرنا على مسائل المصدر.
  ٢. الدرجةُ: تشابهُ جيب التمام بأوزان IDF (`match.score`) بين «الجملة وما حولها في صفحتها» وبين «سؤال المسألة
     وعنوانها ومقتطفات أقوالها في هذا المصدر»، مقسوماً على **بُعدٍ صفحيّ** (`1 + 0.25·البعد`) أقصاه `WINDOW + 1`
     لما لا موضعَ له في المصدر قريباً (المسألةُ في الصفحة نفسها أو التي قبلها أولى، والبعيدةُ تحتاج لفظاً أقوى).
  ٣. لا يُقترح إلا ما تجاوز `MIN_SCORE` وفاق تاليه بـ`MARGIN` — الترجيحُ المتقارب ليس ربطاً بل تخمين.

⛔ **الاقتراحُ مرشّحٌ لا حقيقة:** يُكتب في **ملفّ مرشّحين مستقلّ** (`--out`) نسخةً من ملفّ المرشّحين كلِّه تُستبدل فيه
الصفوفُ المقترَحةُ وحدها (فتبقى مجامعُ المزوّرات كاملة)، ثم يُعرض بورقة `sabab export`/`edges_harvest export`
العمياء بـ`candidates=` على ثلاثة حكّام بمزوّرات، ولا يُكتب ربطٌ إلا بقبولهم (`apply`). ونوعُ السبب «غير ذلك»
(`other`) يُقترح له ولا يُسأل عنه (`sabab._askable`، D-094) — يُعدّ في التقرير ولا يُخفى.

تشغيل:
  python -m fiqhlab_factory.sabab_link propose <pack> sabab|edge --out FILE
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .arabic import normalize
from .claims import ROOT, load
from .match import _idf, score, words

WINDOW = 3          # صفحاتٌ قبل الجملة وبعدها تُطلب فيها مسائلُ المصدر نفسه
CONTEXT_WORDS = 60  # كلماتُ السياق حول الجملة في صفحتها
MIN_SCORE = 0.12
MARGIN = 1.25
LINKER = "sabab_link.v1"
FILES = {"sabab": ROOT / "qa" / "sabab_candidates.jsonl", "edge": ROOT / "qa" / "edge_candidates.jsonl"}


def _rows(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if path.exists() else []


def _texts(c) -> dict[str, str]:
    """سؤالُ المسألة وعنوانُها بالعربية."""
    out: dict[str, str] = {}
    for t in c.of("Text"):
        if t.get("kind") in ("question", "title") and t.get("lang") == "ar":
            out[t["owner_ref"]] = (out.get(t["owner_ref"], "") + " " + t["body"]).strip()
    return out


def masala_pages(c, pack: str, source_id: str) -> dict[str, dict]:
    """مسائلُ الحزمة القائمة التي لأقوالها موضعٌ في المصدر: {المسألة: {pages, excerpts}}."""
    masala_of_claim = {k: q["masala_id"] for q in c.of("Qawl") for k in q.get("claims", [])}
    out: dict[str, dict] = {}
    for k in c.of("Claim"):
        mid = masala_of_claim.get(k["id"])
        if not mid or not mid.startswith(f"masala:{pack}.") or c.entities.get(mid, {}).get("status") == "retired":
            continue
        for lid in k.get("locus_ids", []):
            loc = c.entities.get(lid)
            if loc and loc["source_id"] == source_id and isinstance(loc.get("page"), int):
                m = out.setdefault(mid, {"pages": set(), "excerpts": []})
                m["pages"].add(loc["page"])
                m["excerpts"].append(loc["excerpt"])
    return out


def _around(sentence: str, page_text: str, n: int = CONTEXT_WORDS) -> str:
    """الجملةُ وما حولها في صفحتها (مطبَّعاً)؛ والجملةُ وحدها إن لم تُوجد في الصفحة."""
    t, s = normalize(page_text), normalize(sentence)
    at = t.find(s[:40]) if s else -1
    if at < 0:
        return s
    before, after = t[:at].split()[-n:], t[at + len(s):].split()[:n]
    return " ".join(before + [s] + after)


def rank(row: dict, cands: dict[str, dict], texts: dict[str, str], page_text: str) -> list[tuple[float, str]]:
    """المسائلُ المرشّحةُ مرتّبةً بدرجتها (التشابه × القرب) — حتميّاً."""
    page = row["page"]
    # الجوارُ أوّلاً: إن كان للمسائل موضعٌ في المصدر نفسه قريباً من الجملة فالترتيبُ بينها وحدها (المجمعُ كلُّه
    # يُدخل ضجيجاً يغلب الصحيح)، وإلا فمسائلُ الحزمة كلُّها
    near = [m for m in texts if any(abs(p - page) <= WINDOW for p in cands.get(m, {}).get("pages", ()))]
    pool = near or list(texts)
    docs = {m: texts.get(m, "") + " " + " ".join(cands.get(m, {}).get("excerpts", [])) for m in pool}
    idf = _idf([{"text": d} for d in docs.values()])
    q = words(_around(row["excerpt"], page_text))
    out = []
    for m, d in docs.items():
        # بعدُ الجملة عن أقرب موضعٍ للمسألة في المصدر (التي بعدها أبعدُ بصفحة: السببُ يلي المسألةَ عادةً)
        gaps = [abs(p - page) if p <= page else abs(p - page) + 1 for p in cands.get(m, {}).get("pages", ())]
        gap = min(gaps + [WINDOW + 1])
        out.append((round(score(q, words(d), idf) / (1 + 0.25 * gap), 4), m))
    return sorted(out, key=lambda x: (-x[0], x[1]))


def propose(pack: str, kind: str, *, root: Path = ROOT, candidates: Path | None = None,
            store: Path | None = None) -> tuple[list[dict], list[dict]]:
    """(صفوفُ الملفّ كلّها بعد الاقتراح، تقريرُ كلِّ صفٍّ بلا ربط). لا يمسّ ملفّ المرشّحين الأصل."""
    from .sabab import page_context
    c = load(root / "claims")
    texts = {m: x for m, x in _texts(c).items() if m.startswith(f"masala:{pack}.")
             and c.entities.get(m, {}).get("status") != "retired"}
    rows = _rows(candidates or FILES[kind])
    cache: dict = {}
    out, report = [], []
    for r in rows:
        if r.get("pack", pack) != pack or r.get("masala_id") or r.get("scope") != "unlinked":
            out.append(r)
            continue
        sid = r["source_id"]
        if sid not in cache:
            cache[sid] = masala_pages(c, pack, sid)
        ctx = page_context(sid, r["page"], store)
        ranked = rank(r, cache[sid], texts, ctx)
        top = ranked[0] if ranked else (0.0, None)
        second = ranked[1][0] if len(ranked) > 1 else 0.0
        ok = top[1] is not None and top[0] >= MIN_SCORE and top[0] >= MARGIN * second \
            and (kind != "edge" or r.get("kind") != "exception" or top[1] != r.get("target"))
        rep = {"source_id": sid, "page": r["page"], "excerpt": r["excerpt"][:80], "top": ranked[:3],
               "proposed": top[1] if ok else None}
        if kind == "sabab":
            rep["type"] = r.get("suggested_type")
        else:
            rep["kind"] = r.get("kind")
        report.append(rep)
        if not ok:
            out.append(r)
            continue
        new = {**r, "masala_id": top[1], "link": {"by": LINKER, "score": top[0], "runner_up": second}}
        # الحافّةُ لا تُسأل إلا «masala» بطرفيها؛ والاستثناءُ بلا طرفٍ مسمّى يبقى بلا سؤال
        new["scope"] = "masala" if kind == "sabab" or r.get("kind") != "exception" or r.get("target") else "unlinked"
        out.append(new)
    return out, report


def main(argv: list[str]) -> int:
    if len(argv) < 3 or argv[0] != "propose" or argv[2] not in FILES or "--out" not in argv:
        print(__doc__)
        return 2
    pack, kind = argv[1], argv[2]
    dest = Path(argv[argv.index("--out") + 1])
    rows, report = propose(pack, kind)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    for x in report:
        mark = "✓" if x["proposed"] else "·"
        print(f"{mark} {x['source_id']} ص{x['page']} {x.get('type') or x.get('kind')} ⇐ {x['proposed']} "
              f"{x['top'][:2]} | {x['excerpt']}")
    print(f"✓ اقتُرح {sum(bool(x['proposed']) for x in report)} من {len(report)} بلا ربط ⇐ {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
