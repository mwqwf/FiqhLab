"""تحقّقُ عائلةٍ أخرى من دعاوى سقف العائلة (D-266 · D-289) — خطوةُ `verify-family` في `factory-daily`.

**العلّة:** قولٌ كلُّ دعاواه المحتسبة استخرجها وكلاءُ Claude (`extractor_family: claude`) ولم يوافق عليها إلا عائلتُهم
(لجنةٌ عمياء من `claude -p`) يبقى R1 ولو استحقّ R3 بمصدره (`trust.compute_rank` · `same_family_only`). وD-266 نصّ على
ما يرفع السقف: «موافقةُ عائلةٍ أخرى (Gemma أو حَكَمٍ مستقلّ أو إنسانٍ مسمّى)». ولم يكن في Actions طريقٌ يعرض **دعوى
قائمة** على عائلةٍ أخرى (D-288 (١)): `extract` لا يُخرج إلا الجديد، و`adjudicate` لا يأخذ إلا طابورَ R0.

**الطريق (هذا الملفّ):**
1. **الأهداف حتميّة:** كلُّ قولٍ حيٍّ في الحزمة رتبتُه بلا السقف فوق R1 ويحبسه السقفُ (`trust.family_capped`)،
   ودعاواه المحتسبةُ بنودٌ حقيقيّةٌ في الورقة.
2. **ورقةٌ عمياء بمزوّراتها:** البنودُ الحقيقيّةُ مخلوطةٌ بمزوّراتٍ من أقوالٍ موثوقةٍ أخرى (`adjudicate._forgeries`:
   قائلٌ مدسوس · حكمٌ مقلوب في سؤالٍ ثنائيّ · مقتطفٌ مستعار؛ تزوير القيمة معطّل بلا عقد تنافٍ)، بحصص عنوان المصدر وشكل القيمة، والاعتراضُ
   المعروض محايدٌ واحدٌ في الكلّ (`NEUTRAL`)، وأقلُّ المزوّرات `MIN_FORGED`.
3. **الحَكَمُ من غير عائلة Claude:** Gemini 3.6 ثم 3.1 (‏`llm.EXTRACTOR`) واحتياطُه Gemma (‏`llm.VERIFIER`) — ⛔ لا نموذجَ من
   نماذج D-096 (`Client` يرفضها قبل أيّ نداء)، ولا `claude` (يُرفض هنا قبل أيّ نداء).
4. **المعايرةُ قبل التطبيق:** `adjudicate.score_sheet` — بندٌ بلا حكم أو ردٌّ للمزوّرات دون 85٪ ⇒ لا يُطبَّق حكمٌ واحد.
5. **التطبيق:** دعوى قبلها الحَكَمُ تُضاف إلى محقّقيها `arbiter:<النموذج>` وسطرُ تاريخ «تحقّقُ عائلةٍ أخرى»؛ فيرتفع
   السقفُ عند `trust --reindex` بقاعدة D-266 نفسها (لا قاعدةَ جديدة). والردُّ والتوقّفُ يُسجَّلان ولا يمسّان دعوى:
   ⛔ عائلةٌ أخرى ترفع السقفَ ولا تُسقط ما قبلته لجنة؛ والردُّ يبقيه R1 ويُكتب للمراجعة.

كلُّ تشغيلٍ سطرٌ في `qa/family_verify_log.jsonl` (إلحاقيّ): الحَكَم والبذرة وبصمةُ المفتاح والمعايرةُ وكلُّ بندٍ بحكمه.
والتكرارُ بلا أثر: دعوى رُفع سقفُها لم تعد هدفاً.

تشغيل: python -m fiqhlab_factory.family_verify <pack> [--only QAWL,…] [--limit N] [--seed S] [--deadline ثوانٍ] [--dry-run]
       python -m fiqhlab_factory.family_verify targets <pack>      # الأهدافُ وحدها، بلا نموذج
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import sys
import os
import time
from pathlib import Path

from .claims import ROOT
from .llm import EXTRACTOR, VERIFIER, Client, Exhausted, model_family

JUDGE = list(EXTRACTOR)          # gemini-3.6-flash ← gemini-3.1-flash ← gemini-3.1-flash-lite (D-096)
JUDGE_FALLBACK = list(VERIFIER)  # Gemma
# v2: اختيارُ المعايرة المشتركة صار مقيدًا بالمصدر وشكل القيمة؛ سجلات v1 لا تُعاد كتابتها.
# v3: المعايرة الجديدة لا تولّد value بلا عقد تنافٍ؛ السجلات السابقة لا تتغير.
# v4: مولّد القائل المشترك يمنع الاسم الكامل وعلامته في المعروض؛ القديم لا يعاد تفسيره.
TOOL = "family_verify.v4"
LOG = ROOT / "qa" / "family_verify_log.jsonl"
MIN_FORGED = 20
THRESHOLD = 0.85
MARK = "تحقّقُ عائلةٍ أخرى"

PROMPT = """أنت مدقّقٌ مستقلّ. أمامك دعوى نسبةٍ فقهية، وعليك أن تحكم: هل يدلّ النصُّ المقتبس **بسياق صفحته** عليها؟

الكتاب: «{title}»
سؤال المسألة: {question}
الدعوى: ينسب الكتاب إلى «{who}» أن الحكم: {hukm}
جوابُ السؤال في الدعوى: {value}
قيدُ الدعوى: {conditions}
المقتطف (محفوظٌ حرفياً من الكتاب): «{excerpt}»
ملاحظة: {objection}

نصّ الصفحة كاملاً:
{context}

احكم بواحدٍ من ثلاثة في `verdict`:
- "accept": المقتطف بسياقه يدلّ على هذه النسبة وهذا الحكم وهذا الجواب دلالةً كافية.
- "reject": لا يدلّ عليها، أو ينسبها إلى غير هذا القائل، أو يخالف الحكمَ أو الجواب، أو ليس المقتطفُ من هذه الصفحة.
- "abstain": محتملٌ لا يُقطع فيه.

⛔ لا تستعمل معرفتك بالفقه لتصحيح الكتاب أو تكميله: السؤال عن **دلالة هذا النصّ** لا عن صواب الحكم.
أعد JSON فقط: {{"verdict": "accept|reject|abstain", "why": "سبب قصير"}}"""


def judge_client() -> Client:
    """الحَكَمُ من غير عائلة Claude (D-266)، ونماذجُ D-096 يرفضها `Client` نفسُه قبل أيّ نداء."""
    bad = [m for m in JUDGE + JUDGE_FALLBACK if model_family(m) == "claude"]
    if bad:
        raise RuntimeError("حَكَمُ سقف العائلة من عائلة Claude نفسها: " + "، ".join(bad))
    return Client(JUDGE, fallback=JUDGE_FALLBACK)


def targets(pack: str, c=None, ok=None, only: set[str] | None = None) -> list[tuple[dict, list[dict]]]:
    """(القول، دعاواه المحتسبة) لكلّ قولٍ حيٍّ في الحزمة يحبسه سقفُ العائلة — حتميٌّ بلا نموذج."""
    from . import trust
    from .claims import load
    c = c if c is not None else load(ROOT / "claims")
    ok = ok if ok is not None else trust.verified_loci(c)
    out = []
    for q in sorted(c.of("Qawl"), key=lambda q: q["id"]):
        if not q["id"].startswith(f"qawl:{pack}.") or q.get("status", "active") != "active":
            continue
        if only is not None and q["id"] not in only:
            continue
        good = trust.family_capped(c, q, ok)
        if good:
            out.append((q, good))
    return out


def build_sheet(pack: str, tg: list[tuple[dict, list[dict]]], seed: int = 289, min_forged: int = MIN_FORGED,
                ctxt: dict | None = None) -> tuple[list[dict], dict, list[str]]:
    """الورقةُ العمياء: (بنودٌ تُعرض، المفتاح {cid: {kind, qawl, claim?}}، دعاوى تعذّر عرضُها بلا نصّ صفحة)."""
    from . import adjudicate as adj
    from .audit_visual import _arabic, say_expr
    if min_forged < 4:
        raise SystemExit("✗ أقلُّ من 4 مزوّراتٍ ليس مسطرة")
    ctxt = adj._load(pack) if ctxt is None else ctxt
    rnd = random.Random(seed)
    real, skipped = [], []
    for q, claims in tg:
        for k in claims:
            case = adj._view(ctxt, ctxt["entities"].get(q["id"], q), k)
            if case is None:
                skipped.append(k["id"])
                continue
            real.append(dict(case, claim=k["id"]))
    if not real:
        return [], {}, skipped
    # المزوّراتُ من أقوالٍ موثوقةٍ ليست هدفاً ولا تشارك هدفاً موضعَه (فلا يُرى أصلُها بجوارها)
    tq = {q["id"] for q, _ in tg}
    loci = {li for _, ks in tg for k in ks for li in k.get("locus_ids", [])}
    twins = {e.get("subject_ref") for e in ctxt["entities"].values()
             if e.get("entity") == "Claim" and set(e.get("locus_ids") or []) & loci}
    pool = []
    for qid in sorted(k for k in ctxt["entities"] if k.startswith(f"qawl:{pack}.") and k not in tq | twins):
        e = ctxt["entities"][qid]
        if (e.get("entity") == "Qawl" and e.get("status", "active") == "active" and e.get("trust", "R1") != "R0"
                and (cs := adj._any_case(ctxt, qid))):
            pool.append(cs)
    rnd.shuffle(pool)
    values: dict[str, list[tuple[str, str]]] = {}
    for e in ctxt["entities"].values():
        if e.get("entity") == "Variable" and e.get("role") == "jawab":
            values[e["id"]] = [(v, ctxt["texts"].get(f"{e['name_key']}.value.{v}", v)) for v in e.get("values", [])]
    need = max(min_forged, math.ceil(0.25 * len(real)))
    forged = adj._forgeries(real, pool, need, rnd, values, ctxt)
    if len(forged) < need:
        raise SystemExit(f"✗ تعذّر بناءُ {need} مزوّرة (بُني {len(forged)}) — لا ورقةَ بلا مسطرة")
    items = [("real", c) for c in real] + forged
    rnd.shuffle(items)
    words = _arabic()["hukm"]
    sheet, key = [], {}
    for i, (kind, cs) in enumerate(items, 1):
        cid = f"c{i:03d}"
        key[cid] = {"qawl": cs["qawl"], "kind": kind, **({"claim": cs["claim"]} if kind == "real" else {})}
        conds = say_expr((ctxt["entities"].get(cs["qawl"], {}).get("ruling") or {}).get("conditions"), _arabic())
        sheet.append({"id": cid, "title": cs["title"], "question": cs["question"], "who": cs["who"],
                      "hukm": adj._say(cs["hukm"], words), "value": cs.get("value") or adj.NO_VALUE,
                      "conditions": conds or "بلا قيد", "excerpt": cs["excerpt"], "objection": adj.NEUTRAL,
                      "context": cs["context"]})
    return sheet, key, skipped


# D-291: استراحةُ 429 في ورقة التحقّق: ستّون ثانيةً تكفي لتجدّد الحدّ الدقيقيّ، وعشرُ محاولاتٍ للبند الواحد.
PAUSE = float(os.environ.get("FIQHLAB_FAMILY_429_PAUSE", "60"))
PAUSE_TRIES = int(os.environ.get("FIQHLAB_FAMILY_429_TRIES", "10"))


def ask_sheet(client, sheet: list[dict], deadline: float = 0) -> dict[str, dict]:
    """يسأل الحَكَمَ بنداً بنداً. نفادُ الحصّة أو المهلة يُبقي الباقي بلا حكم — فتسقط المعايرةُ (لم يُعرض ≠ رُدّ)."""
    started, out = time.monotonic(), {}
    for item in sheet:
        if deadline and time.monotonic() - started > deadline:
            print(f"⏱️ انقضت المهلة ({deadline:.0f}ث) بعد {len(out)} بنداً", flush=True)
            break
        prompt = PROMPT.format(**{k: item[k] for k in ("title", "question", "who", "hukm", "value",
                                                        "conditions", "excerpt", "objection", "context")})
        got = model = None
        for attempt in range(PAUSE_TRIES + 1):
            try:
                got, model = client.ask(prompt, tag=f"family-verify:{item['id']}")
                break
            except Exhausted as e:
                # D-291: 429 الدقيقيّ استراحةٌ لا نفاد (الشوط 41275073661 وقف بعد 4 بنودٍ وحصّةُ اليوم باقية):
                #   يُستراح PAUSE ثانيةً ويُعاد البندُ نفسه ما بقيت مهلة؛ ولا يقف الشوطُ إلا إن لم يبقَ 429 (موتٌ يوميّ أو عطب).
                late = deadline and time.monotonic() - started + PAUSE > deadline
                if "HTTP 429" not in str(e) or attempt == PAUSE_TRIES or late:
                    print(f"✗ نفدت الحصّة بعد {len(out)} بنداً — {e}", flush=True)
                    return out
                print(f"⏸ استراحةُ 429 ({PAUSE:.0f}ث) عند البند {item['id']}، المحاولة {attempt + 1}", flush=True)
                time.sleep(PAUSE)
        v = (got or {}).get("verdict") if isinstance(got, dict) else None
        out[item["id"]] = {"verdict": v if v in ("accept", "reject", "abstain") else "abstain",
                           "why": str((got or {}).get("why", "") if isinstance(got, dict) else "")[:300],
                           "model": model}
    return out


def decide(key: dict, verdicts: dict[str, dict], threshold: float = THRESHOLD) -> tuple[dict, dict[str, dict]]:
    """المعايرةُ أوّلاً (‏`adjudicate.score_sheet`)، ثم أحكامُ الدعاوى الحقيقيّة: {دعوى: {verdict, why, model}} — أو {} إن سقطت."""
    from .adjudicate import score_sheet
    score = score_sheet(key, {cid: v.get("verdict") for cid, v in verdicts.items()}, threshold)
    if not score["pass"]:
        return score, {}
    out = {}
    for cid, v in key.items():
        if v["kind"] == "real" and cid in verdicts:
            out[v["claim"]] = dict(verdicts[cid], qawl=v["qawl"])
    return score, out


def apply(pack: str, decisions: dict[str, dict], stamp: str | None = None, base: Path | None = None) -> dict:
    """يكتب ما قبله الحَكَمُ في دعاواه: `arbiter:<النموذج>` في المحقّقين وسطرُ تاريخ؛ والردُّ والتوقّفُ سطرُ تاريخٍ وحده.

    ⛔ لا يُمسّ إلا دعوى حيّةٌ موافَقٌ عليها موسومةٌ `extractor_family` (أي ما زالت هدفاً)، ولا تُغيَّر حالتُها ولا رتبةُ قولها
    هنا: الرتبةُ يحسبها `trust --reindex` وحده (D-025)."""
    stamp = stamp or time.strftime("%Y-%m-%d")
    root = (base or ROOT / "claims") / pack
    stats = {"accept": 0, "reject": 0, "abstain": 0, "skipped": 0}
    seen: set[str] = set()
    for f in sorted(root.glob("*.jsonl")):
        rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
        touched = False
        for e in rows:
            d = decisions.get(e.get("id", "")) if e.get("entity") == "Claim" else None
            if d is None:
                continue
            seen.add(e["id"])
            ver = e.get("verifier") or {}
            if (e.get("status") != "active" or not ver.get("agree") or not e.get("extractor_family")
                    or model_family(d["model"]) == e["extractor_family"]):
                stats["skipped"] += 1
                continue
            v = d["verdict"]
            stats[v] += 1
            line = f"{stamp} {MARK} ({d['model']}، {TOOL}): {v} — {d.get('why', '')}"
            if v == "accept":
                e["verifier"] = dict(ver, models=sorted(set(ver.get("models", [])) | {f"arbiter:{d['model']}"}))
                line += " ⇐ يرتفع سقفُ العائلة (D-266)"
            elif v == "reject":
                line += " ⇐ يبقى السقف، والدعوى للمراجعة (لا تُسقطها عائلةٌ أخرى وحدها)"
            else:
                continue   # التوقّفُ في السجلّ وحده
            e["history"] = e.get("history", []) + [line]
            touched = True
        if touched:
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    stats["skipped"] += len(set(decisions) - seen)
    return stats


def run(pack: str, only: set[str] | None = None, limit: int = 0, seed: int = 289, deadline: float = 0,
        dry_run: bool = False, client=None, log: Path | None = LOG, threshold: float = THRESHOLD) -> dict:
    tg = targets(pack, only=only)
    if limit:
        tg = tg[:limit]
    if not tg:
        print(f"✓ لا قولَ في {pack} يحبسه سقفُ العائلة — لا شيءَ يُسأل")
        return {"real": 0, "applied": False}
    print(f"→ سقفُ العائلة في {pack}: {len(tg)} قولاً — {', '.join(q['id'] for q, _ in tg)}", flush=True)
    sheet, key, skipped = build_sheet(pack, tg, seed=seed)
    if not sheet:
        print(f"✗ لا بندَ يُعرض (بلا نصّ صفحة: {skipped})")
        return {"real": 0, "applied": False, "skipped": skipped}
    real = sum(1 for v in key.values() if v["kind"] == "real")
    print(f"→ ورقةٌ عمياء: {real} حقيقيّاً + {len(key) - real} مزوّرة (البذرة {seed})", flush=True)
    if dry_run:
        return {"real": real, "forged": len(key) - real, "applied": False}
    client = client or judge_client()
    verdicts = ask_sheet(client, sheet, deadline)
    score, decisions = decide(key, verdicts, threshold)
    print(f"✓ معايرةُ الحَكَم: رُدّت {score['forged_rejected']} من {score['forged']} مزوّرة ({score['rate']:.0%})"
          f" — العتبة {threshold:.0%} · بلا حكم {len(score['missing'])}", flush=True)
    stats = apply(pack, decisions) if score["pass"] else {}
    if not score["pass"]:
        print("✗ الحَكَمُ لم يجتز المعايرة أو الورقةُ ناقصة — لا يُطبَّق حكمٌ واحد", flush=True)
    report = {"date": time.strftime("%Y-%m-%d"), "pack": pack, "tool": TOOL, "judges": JUDGE + JUDGE_FALLBACK,
              "models_used": sorted({v["model"] for v in verdicts.values()}), "seed": seed,
              "key_sha": hashlib.sha256(json.dumps(key, sort_keys=True).encode()).hexdigest()[:16],
              "real": real, "forged": len(key) - real, "calibration": score, "applied": bool(score["pass"]),
              "stats": stats, "skipped_no_context": skipped,
              "items": [dict(key[cid], id=cid, **verdicts.get(cid, {"verdict": None})) for cid in sorted(key)]}
    if log is not None:
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(report, ensure_ascii=False) + "\n")
    print(f"✓ تحقّقُ عائلةٍ أخرى: {stats} · طُبّق: {report['applied']}")
    return report


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "targets":
        for q, ks in targets(argv[1] if len(argv) > 1 else "faraid"):
            print(q["id"], q.get("trust"), [k["id"] for k in ks])
        return 0
    pack = argv[0]
    opt = {a.split("=", 1)[0]: (a.split("=", 1)[1] if "=" in a else None) for a in argv[1:] if a.startswith("--")}
    args = argv[1:]

    def val(name, default=None):
        if name in opt and opt[name] is not None:
            return opt[name]
        if name in args:
            i = args.index(name)
            return args[i + 1] if i + 1 < len(args) else default
        return default
    only = set(filter(None, val("--only", "").split(","))) or None
    try:
        run(pack, only=only, limit=int(val("--limit", 0)), seed=int(val("--seed", 289)),
            deadline=float(val("--deadline", 0)), dry_run="--dry-run" in args)
    except Exhausted as e:
        print(f"✗ لا حَكَمَ اليوم: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
