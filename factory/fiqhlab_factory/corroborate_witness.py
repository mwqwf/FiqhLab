"""شاهدٌ ثانٍ من نصّ كتاب المذهب في المخزن لقولٍ R1 وحيدِ المصدر (D-300، يكمل D-299).

**لماذا:** `corroborate_sheet export-all` يقابل قولاً بقولٍ مستخرَجٍ من كتابٍ آخر. فإن كان نصُّ كتاب المذهب في
المخزن ولم يُستخرج منه قولٌ لتلك المسألة، بقي القولُ R1 وشاهدُه أمامه. وقد قيس بعد D-299: 622 قولاً R1 في
الحزمة لا قولَ يقابلها، وأكثرُها في مسائل يتناولها فصلُ الفرائض في كتاب المذهب نفسه.

**الطريق (بلا نموذجٍ داخل الأداة):**
1. باحثون مستقلّون (`claude -p`) يقرؤون نصَّ كتاب المذهب في المخزن ويقترحون لكلّ قولٍ مقتطفاً حرفيّاً وصفحتَه أو
   «لا شاهد». فالاقتراحُ مرشَّحٌ لا حكم.
2. `export`: يتحقّق حتمياً من كلّ مقترح. المقتطفُ حرفيٌّ في متن المؤلّف في الصفحة المسمّاة (`trust.verify_locus`،
   INV-01)، والقولُ R1 في الحزمة بلا نزاع، والشاهدُ يرفع رتبتَه (`_rank_with`)، ودعواه بمعرّفها الحتميّ لم تُكتب
   قبلُ ولو متقاعدة. ثم يكتب ورقةً عمياء بصيغة `corroborate_sheet` نفسها: قولُ أ كما يُعرض هناك، ومقتطفُ الشاهد
   وسياقُه من صفحته. وتُدسّ مزوّراتٌ ≥ 20٪ جوابُها `different` قطعاً، والمفتاحُ خارج مجلّد الدفعات:
   - `swap`: شاهدُ قولٍ معروضاً مع قولٍ آخر من مسألةٍ بعيدة (تشابهُ السؤالين < FAR_SCORE).
   - `holder`: قولُ أ معروضاً بقائلٍ من مذهبٍ معيَّنٍ آخر (عبارةُ قائلٍ حقيقيّةٌ من الحزمة).
3. `ingest`: تُصحَّح المزوّراتُ أوّلاً بمسطرة `score_verdicts` نفسها. فإن اجتازت اللجنةُ أُضيف لكلّ بندٍ حُكم
   `same` موضعٌ جديد ودعوى تعاضدٍ لقول أ، ثم تُحسب رتبتُه بـ`compute_rank` ولا تُخفض.
   ⛔ إلحاقٌ فقط: لا يُحذف كيانٌ ولا يُغيَّر معرّف (INV-08). وإن فسدت المدوّنة أو سقط حارسٌ رُدّت كما كانت.

**الوسم (سقف D-266):** دعوى الشاهد تحمل `extractor_family: claude`، لأنّ مقترحَها باحثٌ من عائلة الجلسة. فإن كانت
دعاوى القول الأخرى كلُّها من العائلة نفسها حبسه السقفُ عند R1 وصار هدفاً لـ`family_verify`.

⛔ لا نداءَ نموذجٍ في هذا الملفّ، ولا حكم: الحكمُ للجنةٍ عمياء خارجيّة (D-111).

تشغيل: python -m fiqhlab_factory.corroborate_witness export <pack> --witness FILE --out DIR --key KEY [--seed S] [--batch N]
       python -m fiqhlab_factory.corroborate_witness ingest <pack> --dir DIR --key KEY [--dry-run]
           [--proposal-model anthropic:claude-agent] [--arbiter anthropic:claude-agent]

هوية المقترح غير هوية الحكم؛ للعمل الجديد في جلسة OpenAI يُستخدم openai:gpt-session لكل دور نفذته فعلًا.
الاسم يصف عائلة الجلسة لا إصدار نموذج؛ لا يغير هوية أي عملية سابقة ولا يعفي من سقف العائلة.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import sys
import time
from pathlib import Path

from .adjudicate import SHEET_ARBITER
from .arabic import literal, normalize
from .claims import ROOT, check_id_lock, load, write_lock
from .corroborate_sheet import (FAR_SCORE, VERDICTS, _context, _rank_with, _side, _text, _window, key_sha,
                                read_verdicts, score_verdicts)
from .extract import locus_id
from .llm import EXTRACTOR, VERIFIER, model_family
from .match import _idf, score, words
from .trust import RANKS, STORE, compute_rank, excerpt_hash, good_claims, guard, verified_loci, verify_locus

TOOL = "cw-v1"
MODEL = "deterministic:corroborate_witness"   # يبدأ بـ`deterministic:corroborate` فتعرفه `trust._is_corroboration`
ASK = ("هل ينصّ مقتطفُ الكتاب (b) وسياقُه على حكم القول (a) نفسه، للقائل نفسه، في المسألة نفسها، "
       "وبقيوده؟ أجب same أو different أو abstain.")
KINDS = ("swap", "holder")
MIN_LEN, MAX_LEN = 25, 400


def read_witnesses(path: Path) -> list[dict]:
    """ملفّ المقترحات: JSON (مصفوفة) أو JSONL؛ ويُقرأ منه ما `found` فيه صريحٌ أو غائب."""
    text = path.read_text(encoding="utf-8").strip()
    rows = json.loads(text) if text.startswith("[") else [json.loads(ln) for ln in text.splitlines() if ln.strip()]
    return [r for r in rows if r.get("found", True) is True]


def _segments(stores: dict, sid: str, store: Path) -> list[dict]:
    from .trust import load_store
    if sid not in stores:
        stores[sid] = load_store(sid, store)
    return stores[sid]


def check(c, ok: dict, w: dict, pack: str, stores: dict, store: Path = STORE) -> tuple[dict | None, str]:
    """(الشاهد بعد التحقّق، "") أو (None، سببُ الردّ). الشاهد: القولُ والمصدرُ وصفُّ الموضع ومعرّفُ الدعوى والرتبةُ المرجوّة."""
    qid, sid, page, ex = w.get("qawl", ""), w.get("source", ""), w.get("page"), str(w.get("excerpt") or "").strip()
    q = c.entities.get(qid)
    if c.types.get(qid) != "Qawl" or not qid.startswith(f"qawl:{pack}."):
        return None, "لا قولَ بهذا المعرّف في الحزمة"
    if q.get("trust") != "R1":
        return None, f"رتبتُه {q.get('trust')} لا R1"
    if any(c.entities[k]["status"] == "disputed" for k in q["claims"] if k in c.entities) or not good_claims(c, q, ok):
        return None, "قولٌ فيه نزاعٌ أو بلا دعوى متحقَّقة"
    if c.types.get(sid) != "Source":
        return None, f"مصدرٌ غيرُ مسجَّل {sid!r}"
    if not isinstance(page, int):
        return None, "`page` عددٌ إلزاميّ"
    if not MIN_LEN <= len(ex) <= MAX_LEN:
        return None, f"طولُ المقتطف {len(ex)} خارج [{MIN_LEN}، {MAX_LEN}]"
    segs = _segments(stores, sid, store)
    needle = normalize(ex)
    hits = [s for s in segs if s.get("page") == page and s.get("origin", "author") == "author"
            and needle in normalize(s["text"])]
    if not hits:
        return None, f"المقتطفُ ليس في متن المؤلّف في ص{page}"
    seg = hits[0]
    shown = literal(needle, seg["text"]) or ex
    lid = locus_id(sid, page, shown)
    loc = {"entity": "Locus", "id": lid, "source_id": sid, "path": seg["path"][:1],
           **({"vol": seg["vol"]} if seg.get("vol") is not None else {}), "page": page,
           "excerpt": shown, "excerpt_hash": excerpt_hash(shown)}
    why = verify_locus(loc, segs)
    if why:
        return None, why
    have = {li for k in q["claims"] if k in c.entities for li in c.entities[k]["locus_ids"]}
    if lid in have:
        return None, "الموضعُ من مواضع القول أصلاً"
    gain = _rank_with(c, q, sid, ok)
    if RANKS.index(gain) <= RANKS.index("R1"):
        return None, "الشاهدُ لا يرفع رتبتَه (المؤلّفُ نفسُه أو ليس كتابَ مذهبه)"
    cid = "claim:" + hashlib.sha1(f"{lid}|{qid}".encode()).hexdigest()[:16]
    if cid in c.entities:
        return None, "دعواه بمعرّفها مكتوبةٌ من قبل (ولو متقاعدة): حُكم فيها"
    return {"qawl": qid, "source": sid, "locus": loc, "claim": cid, "gain": gain}, ""


def _witness_side(ctx: dict, wit: dict) -> dict:
    loc = wit["locus"]
    src = ctx["c"].entities.get(loc["source_id"], {})
    segs = ctx["pages"].get(loc["source_id"], {}).get(loc["page"])
    if segs is None:
        from .trust import load_store
        segs = [s["text"] for s in load_store(loc["source_id"]) if s.get("page") == loc["page"]]
    return {"title": src.get("title", ""), "excerpt": loc["excerpt"], "context": _window(segs, loc["excerpt"])}


def _qtext(c, qid: str) -> str:
    m = c.entities.get(c.entities[qid]["masala_id"], {})
    return _text(c, m.get("question_key", "")) + " " + _text(c, m.get("title_key", ""))


def _named_in(who: str, wit: dict) -> bool:
    """أيُسمّي مقتطفُ الشاهد علَماً من أعلام القائل `who`؟ (D-308: فلا يكون القائلُ البديلُ مزوّرةً حقّاً)"""
    from .lint_claims import attest, split_holder
    text = wit["locus"]["excerpt"]
    return any(attest(n, text, fuzzy=False) == "ok" for n in split_holder(who))


# D-308: أعلامُ المذاهب الأربعة وأسماؤها كما تُحكى في كتب المقارنة — مطبَّعةً بـ`normalize`
IMAMS = {"hanafi": ("ابو حنيفه", "ابي حنيفه", "اصحاب الراي", "الحنفيه"),
         "maliki": ("مالك", "المالكيه"),
         "shafii": ("الشافعي", "الشافعيه"),
         "hanbali": ("احمد", "الحنابله")}


def voiced(text: str) -> set[str]:
    """المذاهبُ الأربعة التي يسمّي النصُّ إمامَها أو أصحابَه (بحدود الكلمة، بعد التطبيع)."""
    import re
    t = " " + re.sub(r"[^\w]+", " ", normalize(text)) + " "
    return {m for m, names in IMAMS.items() if any(re.search(rf"(?<!\S)[وف]?{re.escape(n)}(?!\S)", t) for n in names)}


def _page_text(ctx: dict, loc: dict) -> str:
    segs = ctx.get("pages", {}).get(loc["source_id"], {}).get(loc["page"])
    if segs is None:
        from .trust import load_store
        segs = [s["text"] for s in load_store(loc["source_id"]) if s.get("page") == loc["page"]
                and s.get("origin", "author") == "author"]
    return "\n".join(segs) + "\n" + loc.get("excerpt", "")


def forgeries(c, ctx: dict, wits: list[dict], pack: str, need: int, rnd: random.Random) -> list[tuple]:
    """مزوّراتٌ جوابُها `different` قطعاً، بالتناوب: `swap` مرّتين ثم `holder` مرّة (وما نفد أكمله الآخر)."""
    qids = sorted({w["qawl"] for w in wits})
    pool_q = sorted(q["id"] for q in c.of("Qawl") if q["id"].startswith(f"qawl:{pack}.") and q.get("trust") != "R0"
                    and good_claims(c, q, ctx["ok"]))
    texts = {q: _qtext(c, q) for q in set(pool_q) | set(qids)}
    idf = _idf([{"text": t} for t in texts.values()])
    bw = {q: words(t) for q, t in texts.items()}
    swap = []
    for w in wits:
        far = [q for q in pool_q if c.entities[q]["masala_id"] != c.entities[w["qawl"]]["masala_id"]
               and score(bw[w["qawl"]], bw[q], idf) < FAR_SCORE]
        if far:
            swap.append((w, rnd.choice(far)))
    named = ("hanafi", "maliki", "shafii", "hanbali")
    whos: dict[str, list[str]] = {}
    for q in pool_q:
        e = c.entities[q]
        if e["madhhab"] in named:
            s = _side(ctx, e)
            if s:
                whos.setdefault(e["madhhab"], []).append(s["who"])
    holder = []
    for w in wits:
        m = c.entities[w["qawl"]]["madhhab"]
        # D-308: صفحةُ الشاهد قد تسمّي أئمّةً كثيرين («والشافعي وأصحاب الرأي»، «نصّ عليه أحمد»)، فالقائلُ البديلُ من
        # مذهبٍ تسمّيه الصفحةُ ليس مزوّرةً بل قد يكون حقيقة (قُبل كذلك بالإجماع في ورقتي d308 وd308b) — فلا يُسحب
        # البديلُ إلا من مذهبٍ لا تسمّيه صفحةُ الشاهد ولا مقتطفُه
        said = voiced(_page_text(ctx, w["locus"]))
        # قد يحكي كتابُ المذهب قولَه بـ«المذهب/نصّ عليه/وعنه» بلا اسم الإمام (وقع في D-312).
        # نستبعد مذهبَ المصدر المذهبي احترازاً من تزويرٍ صادق، ولا نفسّر الضمير ولا نثبت به نسبة.
        source = c.entities.get(w["locus"]["source_id"], {})
        if "madhhab_text" in source.get("role", []) and source.get("madhhab") in named:
            said.add(source["madhhab"])
        others = [x for x in named if x != m and whos.get(x) and x not in said]
        if m in named and others:
            pick = rnd.choice(whos[rnd.choice(others)])
            if _named_in(pick, w):
                pool = [h for x in others for h in whos[x] if not _named_in(h, w)]
                if not pool:
                    continue
                pick = rnd.choice(pool)
            holder.append((w, pick))
    rnd.shuffle(swap)
    rnd.shuffle(holder)
    out, turn = [], 0
    while len(out) < need and (swap or holder):
        kind = "holder" if (turn % 3 == 2 and holder) or not swap else "swap"
        turn += 1
        w, x = (holder if kind == "holder" else swap).pop()
        out.append((kind, w, x))
    if len(out) < need:
        # D-304: ورقةٌ صغيرةٌ أقوالُها كلُّها «other» (آثار الصحابة) لا مزوّرةَ «holder» لها، ومبادلةٌ واحدةٌ لكلّ شاهد لا تبلغ
        # المسطرة — فتُزاد مبادلاتٌ أخرى بعيدةٌ للشاهد نفسه بالتناوب، بلا تكرار. وما بلغ المسطرةَ قبلها لا يتغيّر
        used = {(w["claim"], x) for kind, w, x in out if kind == "swap"}
        extra = {w["claim"]: [q for q in pool_q if c.entities[q]["masala_id"] != c.entities[w["qawl"]]["masala_id"]
                              and score(bw[w["qawl"]], bw[q], idf) < FAR_SCORE and (w["claim"], q) not in used]
                 for w in wits}
        for v in extra.values():
            rnd.shuffle(v)
        while len(out) < need and any(extra.values()):
            for w in wits:
                if len(out) < need and extra[w["claim"]]:
                    out.append(("swap", w, extra[w["claim"]].pop()))
    return out


def export(pack: str, witness: Path, out: Path, key_path: Path, batch: int = 20, seed: int = 300,
           forged_share: float = 0.2, base: Path = ROOT, store: Path = STORE) -> dict:
    if key_path.resolve().is_relative_to(out.resolve()):
        raise SystemExit("✗ المفتاحُ داخل مجلّد الدفعات فيراه الحَكَم — ضعه خارجه")
    rnd = random.Random(seed)
    c = load(base / "claims")
    if c.errors:
        raise SystemExit("✗ مدوّنة معطوبة:\n" + "\n".join(c.errors[:5]))
    ctx = _context(c, store)
    stores: dict = {}
    wits, refused, seen = [], [], set()
    for w in read_witnesses(witness):
        got, why = check(c, ctx["ok"], w, pack, stores, store)
        if got is None:
            refused.append({"qawl": w.get("qawl"), "source": w.get("source"), "page": w.get("page"), "why": why})
        elif got["claim"] not in seen:
            seen.add(got["claim"])
            wits.append(got)
    if not wits:
        raise SystemExit("✗ لا شاهدَ صحيحاً")
    need = max(20, math.ceil(forged_share / (1 - forged_share) * len(wits)))
    forged = forgeries(c, ctx, wits, pack, need, rnd)
    if len(forged) < need:
        raise SystemExit(f"✗ تعذّر بناءُ {need} مزوّرة (بُني {len(forged)}) — لا ورقةَ بلا مسطرة")
    items = [("real", w, None) for w in wits] + forged
    rnd.shuffle(items)
    out.mkdir(parents=True, exist_ok=True)
    key, sheet = {}, []
    for kind, w, x in items:
        if kind == "swap":
            sa = _side(ctx, c.entities[x])
            qawl = x
        else:
            sa = _side(ctx, c.entities[w["qawl"]])
            qawl = w["qawl"]
            if kind == "holder":
                sa = {**sa, "who": x}
        cid = f"w{len(sheet) + 1:03d}"
        key[cid] = {"kind": kind, "qawl": qawl, "a": qawl, "b": w["locus"]["id"],
                    **({"witness": w} if kind == "real" else {})}
        # ⛔ صيغةٌ واحدةٌ لكلّ البنود: لا حقلَ ولا لفظَ يختصّ به المزوَّر
        sheet.append({"id": cid, "ask": ASK, "a": sa, "b": _witness_side(ctx, w)})
    files = []
    for i in range(0, len(sheet), batch):
        f = out / f"batch_{i // batch + 1:02d}.json"
        f.write_text(json.dumps(sheet[i:i + batch], ensure_ascii=False, indent=1), encoding="utf-8")
        files.append(f.name)
    (out / "README.txt").write_text(
        "لكلّ بند: قولٌ حكاه كتابٌ (a) بسؤال مسألته وقائله وحكمه وقيوده ومقتطفه وسياقه، ومقتطفٌ من كتابٍ آخر (b) بسياقه.\n"
        + ASK + "\n"
        "same: نصُّ b يقرّر حكمَ a نفسه، للقائل نفسه، في المسألة نفسها، وبقيوده (ولو اختلف اللفظ).\n"
        "different: مسألةٌ أخرى، أو قائلٌ آخر، أو حكمٌ آخر، أو قيدٌ مختلف، أو نصُّ b لا يتناول ما في a.\n"
        "abstain: لا يُقطع فيه.\n"
        "اكتب الأحكام في verdicts_<رقم>.json: [{\"id\": \"w001\", \"verdict\": \"same\", \"why\": \"…\"}]\n",
        encoding="utf-8")
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key_path.write_text(json.dumps({"pack": pack, "seed": seed, "tool": TOOL, "witness_file": witness.name,
                                    "items": key, "refused": refused}, ensure_ascii=False, indent=1), encoding="utf-8")
    n_forged = sum(1 for v in key.values() if v["kind"] != "real")
    gains: dict[str, int] = {}
    for w in wits:
        gains[w["gain"]] = gains.get(w["gain"], 0) + 1
    print(f"✓ ورقةُ شاهدٍ عمياء: {len(wits)} شاهداً + {n_forged} مزوّرة ({n_forged / len(key):.0%}) في "
          f"{len(files)} دفعة · مردودٌ قبل الورقة {len(refused)} · الرتبةُ المرجوّة {gains}")
    return {"real": len(wits), "forged": n_forged, "refused": refused, "batches": files, "gain": gains,
            "by_kind": {k: sum(1 for v in key.values() if v["kind"] == k) for k in ("real",) + KINDS}}


def _files_of(base: Path, pack: str) -> list[Path]:
    return sorted((base / "claims" / pack).glob("*.jsonl"))


def apply_witnesses(pack: str, wits: list[tuple[dict, str]], sig: str, base: Path = ROOT, store: Path = STORE,
                    model: str = SHEET_ARBITER, proposal_model: str = "anthropic:claude-agent") -> list[dict]:
    """لكلّ شاهدٍ حُكم `same`: موضعٌ جديد ودعوى تعاضدٍ لقول أ، ثم رتبتُه (لا تُخفض). إلحاقٌ فقط، والردُّ عند الفساد."""
    proposal_family = model_family(proposal_model)
    model_family(model)
    if proposal_family not in {"claude", "gpt"}:
        raise ValueError("عائلة مقترح الشاهد غير مدعومة: " + proposal_model)
    claims_dir = base / "claims"
    c = load(claims_dir)
    if c.errors:
        raise SystemExit("✗ مدوّنة معطوبة قبل الشاهد:\n" + "\n".join(c.errors[:5]))
    ok = verified_loci(c, store)
    stamp = time.strftime("%Y-%m-%d")
    new: dict[str, list[dict]] = {}
    done, stores, placed = [], {}, set()
    for w, why in wits:
        # ⛔ يُعاد التحقّق كلُّه على المدوّنة اليوم: المفتاحُ لا يُصدَّق على ما كان
        got, bad = check(c, ok, {"qawl": w["qawl"], "source": w["source"], "page": w["locus"]["page"],
                                 "excerpt": w["locus"]["excerpt"]}, pack, stores, store)
        if got is None or got["claim"] != w["claim"] or any(x["id"] == w["claim"] for x in new.get(w["qawl"], [])):
            continue
        qa = c.entities[w["qawl"]]
        loc = got["locus"]
        rows = [] if loc["id"] in c.entities or loc["id"] in placed else [loc]
        placed.add(loc["id"])
        rows.append({
            "entity": "Claim", "id": got["claim"], "kind": "attribution", "subject_ref": qa["id"],
            "extractor_family": proposal_family,
            "statement": f"{qa.get('holder') or qa['madhhab']}: {qa['ruling']['hukm']}", "locus_ids": [loc["id"]],
            "extractor": {"model": MODEL, "version": TOOL, "run": f"witness:{sig}"},
            "verifier": {"models": [f"arbiter:{model}"], "agree": True}, "trust": "R1", "status": "active",
            "history": [f"{stamp} شاهدٌ من كتاب المذهب ({model}، لجنةٌ عمياء؛ مقترح: {proposal_model}): same — {why or 'بلا سبب مكتوب'} — "
                        f"{loc['source_id']} ص{loc['page']} (ورقة {sig})"]})
        new.setdefault(qa["id"], []).extend(rows)
        done.append({"a": qa["id"], "source": loc["source_id"], "page": loc["page"], "claim": got["claim"],
                     "before": qa.get("trust")})
    if not new:
        return []
    # حارسا البناء D-139 (التفصيل) وD-134 (القائل) يقرآن صفحةَ كلّ دعوى حيّة: شاهدٌ جديد قد يوقظهما على قولٍ
    # كان يُشحن — فيُقاس ما يمسكانه قبلُ وبعدُ، وأيُّ إمساكٍ جديد يردّ الدفعةَ كلَّها (درسُ D-300: 4 شواهد)
    from .lint_claims import guard as holder_guard, load_store as lint_store, split_rulings_guard
    lstore = lint_store(store)

    def build_guards(cc) -> set[str]:
        return set(split_rulings_guard(cc, lstore)) | set(holder_guard(cc, lstore))
    guards_before = build_guards(c)
    files = _files_of(base, pack)
    lock = claims_dir / "ids.lock"
    backup = {f: f.read_text(encoding="utf-8") for f in files}
    lock_before = lock.read_text(encoding="utf-8") if lock.exists() else None

    def restore(why: list[str]):
        for f, text in backup.items():
            f.write_text(text, encoding="utf-8")
        if lock_before is None:
            lock.unlink(missing_ok=True)
        else:
            lock.write_text(lock_before, encoding="utf-8")
        raise SystemExit("✗ الشاهدُ أفسد المدوّنة فرُدّت كما كانت:\n" + "\n".join(why[:10]))

    for f in files:
        rows = [json.loads(ln) for ln in backup[f].splitlines() if ln.strip()]
        out, changed = [], False
        for r in rows:
            out.append(r)
            if r.get("entity") == "Qawl" and r.get("id") in new:
                r["claims"] = r["claims"] + [x["id"] for x in new[r["id"]] if x["entity"] == "Claim"]
                out += new[r["id"]]
                changed = True
        if changed:
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out), encoding="utf-8")
    c2 = load(claims_dir)
    if c2.errors:
        restore(c2.errors)
    write_lock(c2, lock)
    ok2 = verified_loci(c2, store)
    want = {}
    for d in done:
        got = compute_rank(c2, c2.entities[d["a"]], ok2)
        old = c2.entities[d["a"]].get("trust", "R0")
        want[d["a"]] = got if RANKS.index(got) > RANKS.index(old) else old
        d["after"] = want[d["a"]]
    for f in files:
        rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
        hit = False
        for r in rows:
            if r.get("entity") == "Qawl" and r.get("id") in want and r.get("trust") != want[r["id"]]:
                r["trust"] = want[r["id"]]
                hit = True
        if hit:
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    c3 = load(claims_dir)
    errors = c3.errors + check_id_lock(c3, lock) + (guard(c3, store) if not c3.errors else [])
    if not errors:
        errors = sorted(build_guards(c3) - guards_before)
    if errors:
        restore(errors)
    return done


def ingest(pack: str, verdict_dir: Path, key_path: Path, base: Path = ROOT, store: Path = STORE,
           model: str = SHEET_ARBITER, threshold: float = 0.85, dry_run: bool = False,
           proposal_model: str = "anthropic:claude-agent") -> dict:
    """يصحّح المزوّراتِ أوّلاً، ثم — إن اجتاز الحَكَمُ وكانت الورقةُ تامّة — يطبّق شواهدَ `same`."""
    proposal_family = model_family(proposal_model)
    if proposal_family not in {"claude", "gpt"}:
        raise ValueError("عائلة مقترح الشاهد غير مدعومة: " + proposal_model)
    used = {model_family(m) for m in EXTRACTOR + VERIFIER}
    if model_family(model) in used:
        raise RuntimeError("الحَكَم ليس من عائلةٍ مستقلة عن المستخرج والمدقّق: " + model)
    if key_path.resolve().is_relative_to(verdict_dir.resolve()):
        raise SystemExit("✗ المفتاحُ داخل مجلّد الأحكام فرآه الحَكَم — ورقةٌ مكشوفة لا تُطبَّق")
    whole = json.loads(key_path.read_text(encoding="utf-8"))
    if whole.get("tool") != TOOL:
        raise SystemExit(f"✗ ليست ورقةَ شاهد ({whole.get('tool')})")
    key = whole["items"]
    sig = key_sha(key)
    log = base / "qa" / "corroboration_log.jsonl"
    if log.exists() and any(json.loads(ln).get("key_sha") == sig and json.loads(ln).get("applied")
                            for ln in log.read_text(encoding="utf-8").splitlines() if ln.strip()):
        raise SystemExit("✗ هذه الورقةُ طُبّقت من قبل — لا يُعاد تطبيقُها")
    verdicts, why = read_verdicts(verdict_dir)
    s = score_verdicts(key, verdicts, threshold)
    real = {cid: v for cid, v in key.items() if v["kind"] == "real"}
    stats = {k: sum(1 for cid in real if verdicts.get(cid) == k) for k in VERDICTS}
    report = {"date": time.strftime("%Y-%m-%d"), "pack": pack, "arbiter": model, "blind": True, "tool": TOOL,
              "proposal_model": proposal_model, "proposal_family": proposal_family,
              "key_sha": sig, "calibration": s, "real": len(real), "stats": stats, "applied": False, "added": []}
    print(f"✓ معايرةٌ عمياء: رُدّت {s['forged_rejected']} من {s['forged']} مزوّرة ({s['rate']:.0%}) — "
          f"العتبة {threshold:.0%}", flush=True)
    if s["missing"]:
        print(f"✗ {len(s['missing'])} بنداً بلا حكم — الورقةُ ناقصة فلا يُطبَّق شيء", flush=True)
    if s["pass"] and not dry_run:
        wits = [(v["witness"], why.get(cid, "")) for cid, v in sorted(real.items()) if verdicts.get(cid) == "same"]
        report["added"] = apply_witnesses(pack, wits, sig, base, store, model, proposal_model)
        report["applied"] = True
    elif not s["pass"]:
        print("✗ الحَكَمُ لم يجتز المعايرة العمياء — لا يُطبَّق شيء", flush=True)
    if not dry_run:
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(report, ensure_ascii=False) + "\n")
    ranks: dict[str, int] = {}
    for d in report["added"]:
        ranks[d["after"]] = ranks.get(d["after"], 0) + 1
    print(f"✓ {stats} · طُبّق: {report['applied']} · دعاوى مضافة: {len(report['added'])} · الرتب بعدها: {ranks}")
    return report


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("export", "ingest"):
        print(__doc__)
        return 2
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    if argv[0] == "export":
        export(argv[1], Path(opts["--witness"]), Path(opts["--out"]), Path(opts["--key"]),
               int(opts.get("--batch", 20)), int(opts.get("--seed", 300)))
        return 0
    r = ingest(argv[1], Path(opts["--dir"]), Path(opts["--key"]), dry_run="--dry-run" in argv,
               model=opts.get("--arbiter", SHEET_ARBITER),
               proposal_model=opts.get("--proposal-model", "anthropic:claude-agent"))
    return 0 if r["calibration"]["pass"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
