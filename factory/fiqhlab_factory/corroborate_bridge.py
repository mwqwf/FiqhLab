"""تصديرٌ موجَّهٌ لجسر خلاف المواريث (D-201): ورقةُ تعاضدٍ عمياء لا تبدأ من كتابٍ بل من **فجوة**.

**لماذا:** أوراقُ D-200 العامّة رشّحت من «بداية المجتهد» إلى كتاب كلّ مذهب بأقرب ثلاث مسائل وتشابهٍ
≥0.2، فحكم ثلاثةُ حكّامٍ في 28 زوجاً حقيقيّاً: 3 فقط same، ولا واحدَ منها من الجسر — لأنّ التشابهَ
اللفظيّ العامّ يقرن مسائلَ مختلفة («إقرارُ أحد الابنين بأخ» ↔ «بول الخنثى»)، ولأنّ أكثرَ أقوال الجسر
الناقصة ليست في البداية أصلاً (هي في المغني R1).

**ما تفعله:** لكلّ (رمز، مذهب) **غير مربوط** في `claims/<pack>/khilaf_map.jsonl`:
- (أ) أقوالُ ذلك المذهب في مسائل الرمز (‏`masail`) رتبتُها R1 (دون R2) ولها دعوى متحقَّقة وليست مختلَفاً
  فيها — من أيّ مصدر. ⛔ لا R0: `apply_pairs` يتخطّاه فلا يُعرض على الحَكَم ما لا يُطبَّق.
- (ب) أقوالُ **المذهب نفسه** (R1 فما فوق بدعوى متحقَّقة) من كتب المذاهب (‏`BOOKS`: التبيين للحنفيّ ·
  الخرشي للمالكيّ · المهذّب والباجوري للشافعيّ · المغني للحنبليّ) — من كتاب مذهبه فيبلغ «أ» R3، أو من كتاب
  مذهبٍ آخر يحكيه بمؤلّفٍ ثانٍ فيبلغ R2؛ وما لا يرفع رتبةَ «أ» (المؤلّفُ نفسُه) لا يُعرض. تُرتَّب بقرب سؤال
  مسألتها من سؤال مسألة «أ» **مضافاً إليه مفرداتٌ دالّةٌ على الرمز** (‏`LEXICON`)، وتؤخذ أعلى `TOP` لكلّ «أ»
  **بلا عتبةٍ دنيا**: الحكّامُ هم المصفاة. وزوجٌ طرفاه كلاهما «أ» يُعرض باتّجاهٍ واحد.
- المزوّراتُ ≥20٪ بـ`_forgeries` نفسها، والمفتاحُ خارج مجلّد الدفعات، والدفعاتُ والمفتاحُ بـ`write_sheet`
  نفسها — فيعمل `corroborate_sheet ingest` كما هو. ويُلحق بالمفتاح (بعد `items`) حقلُ `bridge`: لكلّ
  «أ» أيَّ (رمز، مذهب) يخدم، وتغطيةُ كلّ فجوةٍ وكلّ كتابٍ بسبب الغياب.

**بعد الإدخال:** `faraid_khilaf` لا يلتقط القولَ الذي بلغ R2 آليّاً (يقرأ `links` وحدها، ويُبلغ عن المرشّح
فقط)؛ فيُشغَّل `python -m fiqhlab_factory.faraid_khilaf relink` فيرقّي **المرشّحين المحرَّرين** إلى روابط.

⛔ لا نداءَ نموذجٍ هنا، ولا حكم: الحكمُ لحكّامٍ عميانٍ خارجيّين (D-111).

تشغيل: python -m fiqhlab_factory.corroborate_sheet export-bridge <pack> --out DIR --key KEY [--seed S]
           [--batch N] [--exclude-keys K1,K2] [--b-src SRC …]
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

from .claims import ROOT, load
from .corroborate_sheet import (FAR_SCORE, NEAR, SHORTLIST, TOOL, _context, _eligible, _forgeries, _text,
                                pair_claim, same_holder, write_sheet)
from .match import _idf, score, words
from .trust import STORE, author_of, good_claims

TOP = 6   # مرشّحو «ب» لكلّ «أ» بلا عتبة
BOOKS = ("src:tabyin-al-haqaiq", "src:al-kharshi", "src:al-muhadhdhab", "src:hashiyat-al-bajuri-shanshuri",
         "src:al-mughni")
MADHAHIB = ("hanafi", "maliki", "shafii", "hanbali")
# مفرداتٌ دالّةٌ على الرمز: تُضاف إلى سؤال مسألة «أ» حين يُقاس قربُ مسائل «ب» — مفتاحُها لفظٌ من الرمز
LEXICON = {
    "akdariyya": "الأكدرية الجد الأخت الزوج الأم العول",
    "jadd": "الجد الإخوة",
    "muqasama": "المقاسمة يقاسم الجد الإخوة ثلث الباقي",
    "muadda": "المعادة يعاد الجد الإخوة لأب الأشقاء",
    "malikiyya": "المالكية الجد الإخوة لأم الزوج الأم الأخ الشقيق الأشقاء يسقط",
    "tashrik": "المشركة الحمارية التشريك الإخوة لأم الأشقاء الثلث",
    "haml": "الحمل يوقف الوقف يولد",
    "qatil": "القاتل القتل الخطأ العمد الدية",
    "wasiyya": "الوصية لوارث الورثة إجازة",
    "radd": "الرد يرد الفاضل بيت المال ذوي الفروض",
    "fadil": "الفاضل بيت المال الرد",
    "arham": "ذوي الأرحام الأرحام",
    "khuntha": "الخنثى المشكل",
    "adarr": "الأضر اليقين الوقف",
    "aswa": "أسوأ حاليه",
    "nisf": "نصف الميراثين",
    "gharqa": "الغرقى الهدمى الغرق الهدم",
    "jadda": "الجدة أم الأب ابنها",
    "awl": "العول",
    "mafqud": "المفقود",
}


def code_words(code: str) -> list[str]:
    toks = code.split(":", 1)[-1].split("_")
    return [w for t in toks if t in LEXICON for w in words(LEXICON[t])]


def load_rows(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def gaps(rows: list[dict]) -> list[tuple[str, str, list[str]]]:
    """(رمز، مذهب، مسائل) لكلّ موضعِ خلافٍ بلا ربط."""
    return [(r["code"], m, list(r.get("masail") or [])) for r in rows if r.get("kind") == "khilaf"
            for m in r.get("madhahib") or [] if not (r.get("links") or {}).get(m)]


def _live(c, q: dict) -> bool:
    return q.get("status") != "retired" and c.entities.get(q.get("masala_id", ""), {}).get("status") == "active"


def a_side(c, ok, rows: list[dict]) -> tuple[dict[str, list[list[str]]], list[dict]]:
    """أقوالُ «أ» وأيُّ فجوةٍ يخدمها كلٌّ منها، وتغطيةُ كلّ فجوةٍ بسببها إن خلت."""
    by_masala: dict[str, list[dict]] = {}
    for q in c.of("Qawl"):
        by_masala.setdefault(q.get("masala_id", ""), []).append(q)
    serves: dict[str, list[list[str]]] = {}
    cover = []
    for code, m, masail in gaps(rows):
        qs = [q for mid in masail for q in by_masala.get(mid, []) if q.get("madhhab") == m and _live(c, q)]
        picked, high, weak = [], [], []
        for q in sorted(qs, key=lambda q: q["id"]):
            disputed = any(c.entities[k]["status"] == "disputed" for k in q["claims"] if k in c.entities)
            if q.get("trust") not in ("R0", "R1", None):
                high.append(f"{q['id']} {q['trust']}")
            elif q.get("trust") == "R1" and not disputed and good_claims(c, q, ok):
                picked.append(q["id"])
                serves.setdefault(q["id"], []).append([code, m])
            else:
                weak.append(q["id"])
        why = None
        if not picked:
            if not masail:
                why = "لا مسائلَ للرمز في المدوّنة"
            elif not qs:
                why = "لا قولَ لهذا المذهب في مسائل الرمز"
            else:
                parts = []
                if high:
                    parts.append("أقوالُه ≥R2 أصلاً وتُرك بلا ربطٍ لمعنىً في سبب الصفّ (" + "، ".join(high) + ")")
                if weak:
                    parts.append("أقوالُه R0 أو بلا دعوى متحقَّقة أو مختلَفٌ فيها (" + "، ".join(weak) + ")")
                why = " · ".join(parts)
        cover.append({"code": code, "madhhab": m, "a": picked, **({"why": why} if why else {})})
    return serves, cover


def bridge_candidates(c, ok, rows: list[dict], books: tuple[str, ...] = BOOKS, pack: str | None = None) -> dict:
    """الترشيحُ الحتميّ للجسر: `real` أعلى `TOP` من «ب» بالمذهب نفسه لكلّ «أ» بلا عتبة، ومعه ما تُبنى منه
    المزوّرات ولا يتقاطع مع الحقيقيّ: `near` (المرتبة بعدها) و`far` (مسائل بعيدة) و`other` (مذهبٌ معيَّنٌ آخر).
    و`pack` يقصر «ب» على مسائل الحزمة نفسها (D-226): كتبُ المذاهب المستخرجةُ اليوم فرائضُ كلُّها، فبلا هذا القيد
    قُرن قولٌ في الزكاة بقولٍ في المواريث — زوجٌ لا معنى له يُعرض على الحَكَم."""
    serves, cover = a_side(c, ok, rows)
    mad = {s: c.entities.get(s, {}).get("madhhab") for s in books}
    pool: dict[str, list[dict]] = {}   # مذهب ← أقوالُ كتبه المؤهَّلة
    per_book: dict[str, dict[str, int]] = {}
    book_of: dict[str, str] = {}
    for s in books:
        # «ب»: قولُ المذهب نفسه من أيّ كتابٍ من كتب المذاهب — كتابِ مذهبه (فيبلغ R3) أو كتابٍ آخر يحكيه (فيبلغ R2)
        got = [q for q in _eligible(c, ok, s, strict_trust=True) if _live(c, q) and q["madhhab"] in MADHAHIB
               and (pack is None or q.get("masala_id", "").startswith(f"masala:{pack}."))]
        per_book[s] = {m: sum(1 for q in got if q["madhhab"] == m) for m in MADHAHIB}
        for q in got:
            pool.setdefault(q["madhhab"], []).append(q)
            book_of[q["id"]] = s
    masail = sorted({q["masala_id"] for qs in pool.values() for q in qs})

    def qtext(mid: str) -> str:
        m = c.entities.get(mid, {})
        return _text(c, m.get("question_key", "")) + " " + _text(c, m.get("title_key", ""))

    idf = _idf([{"text": qtext(m)} for m in masail])
    bw = {m: words(qtext(m)) for m in masail}

    def loci(q: dict) -> set[str]:
        return {li for k in good_claims(c, q, ok) for li in k["locus_ids"]}

    def lifts(a: dict, b: dict) -> bool:
        """هل يرفع «ب» قولَ «أ» إلى R2 لو حُكم same؟ كتابُ مذهبه (R3)، أو مؤلّفٌ ثانٍ (R2) — كما يحسبها `compute_rank`."""
        srcs = {c.entities[li]["source_id"] for li in loci(b)}
        if any("madhhab_text" in c.entities[x].get("role", []) and c.entities[x].get("madhhab") == a["madhhab"]
               for x in srcs):
            return True
        mine = {author_of(c, c.entities[li]["source_id"]) for li in loci(a)}
        return bool({author_of(c, x) for x in srcs} - mine)

    out: dict[str, list[tuple[str, str, float]]] = {"real": [], "near": [], "far": [], "other": []}
    for a_id in sorted(serves):
        a = c.entities[a_id]
        qw = words(qtext(a["masala_id"])) + [w for code, _ in serves[a_id] for w in code_words(code)]
        have = {li for k in a["claims"] if k in c.entities for li in c.entities[k].get("locus_ids", [])}
        own = [b for b in pool.get(a["madhhab"], []) if b["id"] != a_id and loci(b) - have and lifts(a, b)]
        ranked = sorted(((score(qw, bw[b["masala_id"]], idf), b["id"]) for b in own), key=lambda x: (-x[0], x[1]))
        for rank, (s, b) in enumerate(ranked):
            bucket = "real" if rank < TOP else "near" if rank < TOP + NEAR else "far" if s < FAR_SCORE else None
            if bucket:
                out[bucket].append((a_id, b, round(s, 4)))
        others = [b for qs in pool.values() for b in qs if not same_holder(a, b)]
        ranked = sorted(((score(qw, bw[b["masala_id"]], idf), b["id"]) for b in others), key=lambda x: (-x[0], x[1]))
        out["other"] += [(a_id, b, round(s, 4)) for s, b in ranked[:SHORTLIST]]
    # زوجان من «أ» كلاهما (‏(أ، ب) و(ب، أ)) حكمٌ واحد: يُعرض مرّةً، و`mirror` بعد الإدخال يعاضد الطرفَ الآخر
    real = {(a, b) for a, b, _ in out["real"]}
    out["real"] = [x for x in out["real"] if not ((x[1], x[0]) in real and x[0] > x[1])]
    real = {(a, b) for a, b, _ in out["real"]} | {(b, a) for a, b, _ in out["real"]}
    for k in ("near", "far", "other"):
        out[k] = [x for x in out[k] if (x[0], x[1]) not in real]
    return {**out, "serves": serves, "cover": cover, "book_of": book_of,
            "books": {s: {"madhhab": mad[s], "eligible": per_book[s]} for s in books}}


def _book_why(info: dict, cover: list[dict]) -> str | None:
    """سببُ خلوّ كتابٍ من الأزواج الحقيقيّة."""
    if info["real"]:
        return None
    with_a = sorted({g["madhhab"] for g in cover if g["a"]})
    parts = []
    if info["madhhab"] and info["madhhab"] not in with_a:
        parts.append(f"لا قولَ «أ» لمذهب الكتاب ({info['madhhab']}): فجواتُه كلُّها بلا قولٍ R1 متحقَّقٍ في مسائل رموزها")
    usable = {m: n for m, n in info["eligible"].items() if m in with_a and n}
    if not usable:
        parts.append("ولا قولَ مؤهَّلٌ فيه (R1 فما فوق بدعوى متحقَّقة) لمذهبٍ آخرَ له «أ» ("
                     + "، ".join(with_a) + ")")
    else:
        parts.append("أقوالُه المؤهَّلة (" + "، ".join(f"{m} {n}" for m, n in usable.items())
                     + ") لم تبلغ أعلى " + str(TOP) + " لأيّ «أ»، أو لا ترفع رتبتَه (المؤلّفُ نفسُه)، أو حُكم فيها سابقاً")
    return " · ".join(parts)


def export_bridge(pack: str, out: Path, key_path: Path, batch: int = 20, seed: int = 101,
                  forged_share: float = 0.2, base: Path = ROOT, store: Path = STORE,
                  books: tuple[str, ...] = BOOKS, exclude: set[tuple[str, str]] | None = None,
                  map_path: Path | None = None) -> dict:
    """الورقةُ العمياءُ الموجَّهةُ للجسر: الصيغةُ والمسطرةُ والمفتاحُ كـ`export_sheet` حرفاً."""
    if key_path.resolve().is_relative_to(out.resolve()):
        raise SystemExit("✗ المفتاحُ داخل مجلّد الدفعات فيراه الحَكَم — ضعه خارجه")
    rnd = random.Random(seed)
    c = load(base / "claims")
    if c.errors:
        raise SystemExit("✗ مدوّنة معطوبة:\n" + "\n".join(c.errors[:5]))
    rows = load_rows(map_path or base / "claims" / pack / "khilaf_map.jsonl")
    ctx = _context(c, store)
    cands = bridge_candidates(c, ctx["ok"], rows, books, pack)
    real = []
    for a, b, _ in cands["real"]:
        if (a, b) in (exclude or set()):
            continue
        # حارس export-all نفسه: ما لا يكتبه apply_pairs لا يُعاد عرضه، ولو تقاعدت دعواه.
        pc = pair_claim(c, ctx["ok"], c.entities[a], c.entities[b])
        if pc is None or pc[0] in c.entities:
            continue
        real.append(("real", a, b, None))
    if not real:
        raise SystemExit("✗ لا زوجَ جديداً للجسر لم يُحكم فيه")
    need = max(20, math.ceil(forged_share / (1 - forged_share) * len(real)))
    forged = _forgeries(c, {k: cands[k] for k in ("near", "far", "other")}, need, rnd)
    if len(forged) < need:
        raise SystemExit(f"✗ تعذّر بناءُ {need} مزوّرة (بُني {len(forged)}) — لا ورقةَ بلا مسطرة")
    items = real + forged
    rnd.shuffle(items)
    shown = {(a, b) for _, a, b, _ in real}
    per_a = {a: sum(1 for x, _ in shown if x == a) for a in cands["serves"]}
    for g in cands["cover"]:
        g["pairs"] = {a: per_a.get(a, 0) for a in g["a"]}
    for s, v in cands["books"].items():
        v["real"] = sum(1 for _, b in shown if cands["book_of"].get(b) == s)
    books_info = {s: {**v, **({"why": w} if (w := _book_why(v, cands["cover"])) else {})}
                  for s, v in cands["books"].items()}
    extra = {"bridge": {"serves": cands["serves"], "cover": cands["cover"], "books": books_info,
                        "excluded": sum(1 for a, b, _ in cands["real"] if (a, b) in (exclude or set()))}}
    key, files = write_sheet(ctx, items, out, key_path, batch,
                             {"pack": pack, "seed": seed, "tool": TOOL, "mode": "bridge", "a_src": "*",
                              "b_src": list(books)}, extra)
    n_real = sum(1 for v in key.values() if v["kind"] == "real")
    n_forged = len(key) - n_real
    if n_forged / max(len(key), 1) < forged_share:
        raise SystemExit("✗ نسبةُ المزوّرات دون الحدّ بعد الكتابة")
    print(f"✓ ورقةُ الجسر العمياء: {n_real} زوجاً حقيقياً + {n_forged} مزوّرة "
          f"({n_forged / max(len(key), 1):.0%}) في {len(files)} دفعة")
    for g in cands["cover"]:
        line = (f"{len(g['a'])} «أ»: " + "، ".join(f"{a} ({g['pairs'][a]})" for a in g["a"])) if g["a"] else g["why"]
        print(f"  · {g['code']}@{g['madhhab']}: {line}")
    for s, v in books_info.items():
        print(f"  · {s}: {v['real']} زوجاً" + (f" — {v['why']}" if v.get("why") else ""))
    return {"real": n_real, "forged": n_forged, "batches": files, "cover": cands["cover"], "books": books_info,
            "by_kind": {k: sum(1 for v in key.values() if v["kind"] == k) for k in ("real", "flip", "holder", "far")}}
