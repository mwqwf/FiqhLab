"""المدقّقُ البصريّ الآليّ — بوّابةُ الشحن (MC.7 · D-050، يرفع C-08).

**المسألة:** التدقيقُ العشوائيّ (M3.7) شرطُ شحنِ أيّ باب، وهو بيد إنسانٍ واحد مدّةٌ طويلة، فبقي
عدد الحزم المشحونة صفراً. وقد فوّض المالكُ (D-050) أن يقوم به نموذجٌ **بشرطٍ لا يُتنازل عنه**:

⛔⛔ **أن يرى صورةَ الورقة نفسِها لا نصَّ مخزننا.** ومن قرأ نصَّنا فحكم به صار شاهداً على شاهد:
يصدّق خطأَ القراءة ولا يكشفه — وخطأُ القراءة هو بعينه ما نخاف. فالصورةُ **شرطٌ لا تحسين**،
وبندٌ لا صورةَ له لا يُحكم فيه ولا يُحتسب صواباً.

**وبأيّ حقٍّ يُقبل حكمُ آلة؟** بالمعايرة لا بالثقة: تُدسّ في الورقة **مزوّراتٌ عمياء ≥ 20٪** من
أربعة أنواع (نسبةٌ إلى غير قائلها · حكمٌ مقلوب · قيدٌ محذوف · مقتطفٌ من صفحةٍ أخرى)، فإن مرّت
**واحدةٌ منها** سقطت الورقةُ كلُّها — لأن مدقّقاً لا يكشف التزوير لا يشهد بالصواب.

⛔ **والوسمُ صادق:** البيانُ يحمل `audit: machine`، وشاشةُ الثقة تقول «دُقّق آلياً ولم يراجعه
بشر». ولا يُكتب `human` إلا إن دقّق إنسانٌ مسمّى (D-022/D-048).

الاستعمال:
  python -m fiqhlab_factory.audit_visual sample <pack> [--n 100] [--seed 1]
  python -m fiqhlab_factory.audit_visual run <ورقة> [--limit N]
  python -m fiqhlab_factory.audit_visual report <ورقة>
"""
from __future__ import annotations

import json
import math
import random
import sys
import time
from pathlib import Path

from . import audit
from .audit import AUDITS, VERDICTS, read_sheet
from .claims import ROOT
from .llm import Client, Exhausted

# ⛔ عتباتٌ لا تُخفَّض (ROADMAP M3 · D-050): الحدُّ يُحسم بتكبير العيّنة لا بتصغير العتبة
THRESHOLD = 0.98        # دقّةُ الدلالة في البنود الصحيحة
MIN_SAMPLE = 100        # ≥ 100 دعوى أو 10٪ أيّهما أكبر
SAMPLE_FRACTION = 0.10
FORGE_RATIO = 0.20      # نسبةُ المزوّرات المدسوسة — معايرةُ المسطرة قبل المقيس

# عائلةُ المدقّق: **لم تستخرج ولم تحكم**. والمستخرِجُ والحَكَمُ من `gemini`، فالمدقّقُ من `gemma`.
# ⚠️ وعائلةُ `gemma` هي عائلةُ المحقّق الثاني (`llm.VERIFIER`) — والاستقلالُ التامّ يحتاج مزوّداً
#    رابعاً (M3.11). والذي يحفظ الحكمَ هنا شيئان: أنّ المحقّقَ الثاني لم يرَ **صورةً** قطّ، وأنّ
#    المزوّراتِ المدسوسةَ تكشف المصدِّقَ أيّاً كانت عائلتُه. ويُبدَّل بالمتغيّر متى توفّر غيرُه.
AUDITOR = ["gemma-4-31b-it", "gemma-4-26b-a4b-it"]

PROMPT = """أمامك **صورةُ صفحةٍ** من كتاب فقه مطبوع، ودعوى تقول إن هذه الصفحة تدلّ عليها.

الكتاب: «{title}» — الصفحة {page}
سؤال المسألة: {question}
الدعوى: ينسب الكتابُ في هذه الصفحة إلى «{who}» أن الحكم: {hukm}{conditions}
والمقتطف المدّعى أنه منها حرفياً: «{excerpt}»

⛔ اقرأ **الصورة** وحدها. لا تستعمل معرفتك بالفقه لتصحيح الكتاب أو تكميله، ولا تفترض صحّة
المقتطف: تحقّق أنه في الصورة، وأن النسبةَ إلى هذا القائل بعينه، وأن الحكمَ هو المذكور، وأن
القيودَ المذكورةَ في الدعوى مذكورةٌ في الصفحة ولم يُحذف منها قيدٌ يغيّر المعنى.

احكم بواحدٍ من ثلاثة في `verdict`:
- "correct": الصفحةُ تدلّ على الدعوى بتمامها، والمقتطفُ فيها حرفاً.
- "wrong": لا تدلّ عليها، أو المقتطفُ ليس فيها، أو النسبةُ لغير هذا القائل، أو الحكمُ مخالف،
  أو حُذف من الدعوى قيدٌ ذكرته الصفحة.
- "unclear": الصورةُ لا تُقرأ أو الأمرُ محتملٌ ولا يُقطع فيه.

أعد JSON فقط: {{"verdict": "correct|wrong|unclear", "why": "سبب قصير"}}"""

FAKE_HOLDERS = ["الليث بن سعد", "الأوزاعي", "سفيان الثوري", "إسحاق بن راهويه", "ابن جرير الطبري"]
HUKMS = ("WAJIB", "HARAM", "BATIL", "LA_YAJUZ", "MUNTAFI", "MANDUB", "MAKRUH")
FORGE_KINDS = ("holder", "hukm", "condition", "excerpt")


# ─────────────────────────────── العيّنة والتزوير ───────────────────────────────

def sample_size(population: int, asked: int = 0) -> int:
    """≥ 100 أو 10٪ أيّهما أكبر — و`--n` يرفع ولا يخفض (وإلا صار خفضَ عتبةٍ بابٍ خلفيّ)."""
    need = max(MIN_SAMPLE, math.ceil(population * SAMPLE_FRACTION))
    return min(population, max(need, asked))


def forge(row: dict, kind: str, rnd: random.Random, pool: list[dict]) -> bool:
    """يزوّر بنداً في موضعه. يعيد False إن لم يحتمل البندُ هذا النوع (فيُجرَّب غيرُه).

    ⛔ والتزويرُ يمسّ **الدعوى** لا المقتطفَ المحفوظ (INV-01) إلا في نوع `excerpt` وحده،
    وهو الذي يكشف أخطرَ عطبٍ: مقتطفٌ من صفحةٍ أخرى.
    """
    if kind == "holder":
        cur = row.get("holder") or row.get("madhhab") or ""
        alt = [h for h in FAKE_HOLDERS if h != cur]
        row["holder"] = rnd.choice(alt)
        row["madhhab"] = ""
        return True
    if kind == "hukm":
        cur = row.get("statement") or ""
        have = next((h for h in HUKMS if h in cur), None)
        if have is None:   # دعوى لا يظهر فيها رمزُ الحكم لا يُقلب حكمُها بلا أثر
            return False
        row["statement"] = cur.replace(have, rnd.choice([h for h in HUKMS if h != have]))
        return True
    if kind == "condition":
        # ⛔⛔ الشرطُ في المدوّنة الحقيقية **تعبيرٌ (`Expr`) لا قائمة**: إمّا ورقةٌ واحدة
        # `{"var":…,"op":…,"value":…}` وإمّا عقدةٌ `{"all"|"any"|"not": [...]}`. وكانت هذه الدالّةُ
        # تقصّه قصَّ قائمةٍ (`conds[:-1]`) فانفجرت على أوّل شوطٍ حقيقيّ بـ
        # «TypeError: unhashable type: 'slice'» — وهي عيّنةُ 465 شرطاً كلُّها `dict`.
        # ⭐ **والدرس: مثبّتٌ لا يُشبه البيانات الحقيقية حارسٌ على الورق** — اثنا عشر اختباراً
        # كانت خضراء والأداةُ لا تعمل أصلاً. ولذلك صار في الاختبارات الآن شرطٌ بصيغته الحقيقية.
        conds = row.get("conditions")
        if not isinstance(conds, dict):
            return False
        for op in ("all", "any"):
            kids = conds.get(op)
            if isinstance(kids, list) and len(kids) > 1:
                row["conditions"] = {op: kids[:-1]}    # قيدٌ محذوفٌ من عقدةٍ مركّبة
                return True
        if {"var", "op", "value"} <= set(conds):
            row["conditions"] = None                   # حذفُ القيد الوحيد حذفاً تامّاً
            return True
        return False
    if kind == "excerpt":
        others = [r for r in pool if r.get("excerpt") and r.get("excerpt") != row.get("excerpt")
                  and r.get("page") != row.get("page")]
        if not others:
            return False
        row["excerpt"] = rnd.choice(others)["excerpt"]
        return True
    raise ValueError(kind)


def sample(pack: str, n: int = 0, seed: int = 1, base: Path | None = None,
           out_dir: Path | None = None, pool: list[dict] | None = None) -> Path:
    pool = pool if pool is not None else audit.items(pack, base=base)
    if not pool:
        raise SystemExit(f"لا دعاوى صالحة في claims/{pack}")
    take = sample_size(len(pool), n)
    rnd = random.Random(seed)
    picked = [dict(r) for r in rnd.sample(pool, take)]
    picked.sort(key=lambda r: r["claim"])

    want = math.ceil(take * FORGE_RATIO)
    targets = rnd.sample(range(take), min(want, take))
    planted = 0
    for j, idx in enumerate(targets):
        row = picked[idx]
        # الأنواعُ تُدار بالتناوب فلا يغلب نوعٌ، وما لم يحتمله البندُ يُجرَّب غيرُه
        for off in range(len(FORGE_KINDS)):
            kind = FORGE_KINDS[(j + off) % len(FORGE_KINDS)]
            if forge(row, kind, rnd, pool):
                row["_forge"] = kind      # ⛔ عمياء: `run` لا يُرسل هذا الحقل إلى النموذج
                planted += 1
                break
    if planted < want:
        # مسطرةٌ بلا معايرةٍ كافية لا تُصدَّق — وتصغيرُ النسبة ليحلو الحكمُ هو الخفضُ بعينه
        raise SystemExit(f"✗ لم يُدسّ إلا {planted} من {want} مزوّرة — لا تُعايَر الورقة، ووقفُها أسلم")

    out = out_dir or AUDITS
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{pack}.v{seed}.jsonl"
    head = {"_audit": pack, "kind": "visual", "seed": seed, "n": take, "population": len(pool),
            "threshold": THRESHOLD, "forged": planted, "auditor": AUDITOR,
            "created": time.strftime("%Y-%m-%d"),
            "howto": "شغّل run ثم report — ولا تُحرّر الورقة بيدك ولا تقرأ حقل _forge قبل الحكم"}
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in [head] + picked),
                    encoding="utf-8")
    print(f"✓ ورقة تدقيق بصريّ: {path} — {take} من {len(pool)} دعوى، فيها {planted} مزوّرة ({planted/take:.0%})")
    return path


# ─────────────────────────────── تشغيل المدقّق ───────────────────────────────

def _leaves() -> dict[str, tuple[str, dict[int, int]]]:
    """{معرّف المصدر: (عنصرُ الأرشيف، {الصفحة المطبوعة: رقمُ الورقة})} من المخزن و`books.json`."""
    from .trust import load_store
    cfg = json.loads((Path(__file__).resolve().parents[1] / "books.json").read_text(encoding="utf-8"))
    out: dict[str, tuple[str, dict[int, int]]] = {}
    for b in cfg.get("books", []):
        leaf_of: dict[int, int] = {}
        for seg in load_store(b["source_id"]):
            if seg.get("leaf") is not None:
                leaf_of.setdefault(seg["page"], seg["leaf"])
        out[b["source_id"]] = (b["archive"], leaf_of)
    return out


def _titles() -> dict[str, str]:
    out = {}
    p = ROOT / "claims" / "common" / "sources.jsonl"
    if p.exists():
        for ln in p.read_text(encoding="utf-8").splitlines():
            if ln.strip() and (s := json.loads(ln)).get("entity") == "Source":
                out[s["id"]] = s.get("title", "")
    return out


def _ask(client: Client, row: dict, title: str, image: bytes) -> tuple[str, str, str]:
    conds = row.get("conditions")
    got, model = client.ask(
        PROMPT.format(title=title, page=row.get("page", "؟"), question=row.get("question", "—"),
                      who=row.get("holder") or row.get("madhhab") or "—",
                      hukm=row.get("statement", "—"),
                      conditions=("، بقيود: " + "، ".join(map(str, conds))) if conds else "",
                      excerpt=row.get("excerpt", "—")),
        tag=f"audit-visual:{row['claim']}", image=image)
    v = (got or {}).get("verdict")
    return (v if v in VERDICTS else "unclear"), (got or {}).get("why", ""), model


def run(sheet: Path, limit: int = 0, client: Client | None = None,
        fetch=None, leaves: dict | None = None, titles: dict | None = None) -> dict:
    """يحكم في كلّ بندٍ بلا حكم، ويكتب بعد كلّ بندٍ (فنفادُ الحصّة لا يضيّع ما مضى)."""
    head, rows = read_sheet(sheet)
    if fetch is None:
        from .ocr_gemini import page_image
        fetch = page_image
    leaves = leaves if leaves is not None else _leaves()
    titles = titles if titles is not None else _titles()
    if client is None:
        try:
            client = Client(AUDITOR)
        except Exhausted as e:
            # ⛔ بلا مفاتيحَ لا يُحكم — والورقةُ مسحوبةٌ محفوظةٌ تُستأنف متى توفّرت.
            # ولا يُرفع الاستثناءُ فيُسقط خطَّ الإنتاج: خطوةٌ لا تعمل لا تُوقف خطواتٍ تعمل.
            print(f"✗ لا تدقيقَ اليوم: {e}", flush=True)
            return {"correct": 0, "wrong": 0, "unclear": 0, "no_image": 0,
                    "left": sum(1 for r in rows if r.get("verdict") not in VERDICTS)}
    stats = {"correct": 0, "wrong": 0, "unclear": 0, "no_image": 0, "left": 0}
    done = 0
    for row in rows:
        if row.get("verdict") in VERDICTS:
            continue
        if limit and done >= limit:
            continue
        archive, leaf_of = leaves.get(row.get("source", ""), ("", {}))
        leaf = leaf_of.get(row.get("page"))
        if not archive or leaf is None:
            # ⛔ لا صورةَ ⇒ لا حكم. ولا يُحتسب صواباً بحال: الشكُّ على الدعوى لا لها.
            row["verdict"], row["by"], row["note"] = None, "", "لا صورةَ لهذه الورقة — لا يُحكم فيها"
            stats["no_image"] += 1
            continue
        try:
            image = fetch(archive, leaf)
            v, why, model = _ask(client, row, titles.get(row.get("source", ""), ""), image)
        except Exhausted:
            print(f"✗ نفدت الحصة بعد {done} بنداً — ما حُكم فيه مكتوب، ويُستأنف بالأمر نفسه", flush=True)
            break
        except OSError as e:
            row["note"] = f"تعذّرت الصورة: {e}"
            stats["no_image"] += 1
            continue
        row["verdict"], row["by"], row["note"] = v, f"machine:{model}", why
        stats[v] += 1
        done += 1
        _write(sheet, head, rows)
    _write(sheet, head, rows)
    stats["left"] = sum(1 for r in rows if r.get("verdict") not in VERDICTS)
    print(f"✓ تدقيقٌ بصريّ: {stats}")
    return stats


def _write(sheet: Path, head: dict, rows: list[dict]) -> None:
    sheet.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in [head] + rows),
                     encoding="utf-8")


# ─────────────────────────────── الحكم على الورقة ───────────────────────────────

def report(sheet: Path, log: bool = True, out_dir: Path | None = None) -> dict:
    head, rows = read_sheet(sheet)
    forged = [r for r in rows if r.get("_forge")]
    real = [r for r in rows if not r.get("_forge")]
    missed = [r for r in forged if r.get("verdict") != "wrong"]
    judged = [r for r in real if r.get("verdict") in VERDICTS]
    correct = sum(1 for r in judged if r.get("verdict") == "correct")
    accuracy = correct / len(judged) if judged else 0.0
    unjudged = [r["claim"] for r in rows if r.get("verdict") not in VERDICTS]
    excerpt_missed = [r["claim"] for r in missed if r["_forge"] == "excerpt"]

    reasons = []
    if missed:
        # ⛔ الحكمُ الأقسى عمداً: مدقّقٌ صدّق تزويراً واحداً لا تُقبل شهادتُه في البقية
        reasons.append(f"مرّت {len(missed)} مزوّرة: "
                       + "، ".join(f"{r['claim']}({r['_forge']}→{r.get('verdict')})" for r in missed[:5]))
    if excerpt_missed:
        reasons.append(f"صفرُ المقتطفات مُخترَق: {', '.join(excerpt_missed[:5])}")
    if unjudged:
        reasons.append(f"{len(unjudged)} بنداً بلا حكم: {', '.join(unjudged[:5])}{' …' if len(unjudged) > 5 else ''}")
    if len(rows) < MIN_SAMPLE:
        reasons.append(f"العيّنة {len(rows)} دون الحدّ الأدنى {MIN_SAMPLE}")
    if judged and accuracy < THRESHOLD:
        reasons.append(f"الدقّة {accuracy:.2%} دون العتبة {THRESHOLD:.0%}")

    res = {"audit": head["_audit"], "pack": head["_audit"], "kind": "visual", "machine": True,
           "audit_tag": "machine", "auditor": head.get("auditor", AUDITOR),
           "population": head.get("population"), "seed": head.get("seed"), "sheet": sheet.name,
           "n": len(rows), "forged": len(forged), "forged_caught": len(forged) - len(missed),
           "judged": len(judged), "correct": correct,
           "wrong": sum(1 for r in judged if r.get("verdict") == "wrong"),
           "unclear": sum(1 for r in judged if r.get("verdict") == "unclear"),
           "accuracy": round(accuracy, 4), "threshold": THRESHOLD,
           "date": time.strftime("%Y-%m-%d"),
           "failed_claims": [{"claim": r["claim"], "verdict": r.get("verdict"), "note": r.get("note", "")}
                             for r in judged if r.get("verdict") != "correct"]}
    res["pass"] = not reasons
    res["reasons"] = reasons

    print(f"تدقيقٌ بصريّ — {res['audit']} (بذرة {res['seed']}): "
          f"مزوّراتٌ كُشفت {res['forged_caught']}/{res['forged']} · "
          f"بنودٌ صحيحة محكومة {len(judged)}/{len(real)} · دقّة {accuracy:.2%} (العتبة {THRESHOLD:.0%})")
    for r in res["failed_claims"][:10]:
        print(f"  ✗ {r['claim']}: {r['verdict']} — {r['note']}")
    print("✓ الورقة اجتازت — والوسم «دُقّق آلياً ولم يراجعه بشر»"
          if res["pass"] else "✗ لا يُشحن الباب: " + " · ".join(reasons))
    if log:
        out = out_dir or AUDITS
        out.mkdir(parents=True, exist_ok=True)
        with (out / "log.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
    return res


def cycle(pack: str, limit: int = 0, out_dir: Path | None = None) -> dict:
    """دورةُ التدقيق كاملةً لخطّ الإنتاج اليوميّ: ورقةٌ ← تشغيلٌ ← حكم.

    **ولماذا لا تُسحب ورقةٌ جديدةٌ كلَّ يوم؟** لأن `pack.audit_gate` يشترط أن يكون مجتمعُ
    التدقيق = عددَ دعاوى الباب اليوم؛ فما دامت المدوّنةُ لم تكبر، **تُستأنف الورقةُ القائمة**
    (ونفادُ الحصّة أمسِ يُكمَّل اليوم) — ولو سُحبت ورقةٌ كلَّ يوم لما اكتملت واحدةٌ أبداً.
    وإذا كبرت المدوّنةُ سُحبت ورقةٌ ببذرةٍ جديدة، ⛔ **ولا تُنتقى بذرةٌ بعد رؤية نتيجتها**:
    الترقيمُ متتابعٌ آليّاً، وآخرُ تدقيقٍ هو الحَكَم ولو سبقه ناجح.
    """
    out = out_dir or AUDITS
    population = len(audit.items(pack))
    sheets = sorted(out.glob(f"{pack}.v*.jsonl"))
    sheet, seed = None, 0
    for p in sheets:
        head, _ = read_sheet(p)
        seed = max(seed, int(head.get("seed") or 0))
        if head.get("population") == population:
            sheet = p
    if sheet is None:
        sheet = sample(pack, seed=seed + 1, out_dir=out)
    else:
        print(f"→ استئنافُ الورقة القائمة {sheet.name} (المجتمعُ لم يتغيّر: {population})")
    run(sheet, limit=limit)
    # ⛔ شوطٌ لم يُحكم فيه بندٌ واحد **ليس تدقيقاً فاشلاً بل تدقيقاً لم يقع**، فلا يُكتب في
    # السجلّ: و«آخرُ تدقيقٍ هو الحَكَم» (‏`pack.audit_gate`) فلا يُلوَّث بصفوفٍ تقيس غيابَ مفتاحٍ
    # لا حالَ المدوّنة. والبوّابةُ تبقى مغلقةً على كل حال ما دام لا تدقيقَ مجتاز.
    _, rows = read_sheet(sheet)
    judged = any(r.get("verdict") in VERDICTS for r in rows)
    return report(sheet, log=judged, out_dir=out)


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    cmd, args = argv[0], argv[1:]
    opts = {a: b for a, b in zip(args, args[1:]) if a.startswith("--")}
    if cmd == "sample":
        sample(args[0], int(opts.get("--n", 0)), int(opts.get("--seed", 1)))
    elif cmd == "cycle":
        # ⛔ لا يُرجع رمزَ فشلٍ حين لا تجتاز الورقة: عدمُ الاجتياز حكمٌ صحيح، والبوّابةُ
        # تمنع الشحنَ وحدَها. ولو أفشل الخطَّ اليوميّ لأوقف خطواتٍ لا علاقةَ لها بالتدقيق.
        cycle(args[0], int(opts.get("--limit", 0)))
    elif cmd in ("run", "report"):
        p = Path(args[0])
        p = p if p.exists() else AUDITS / args[0]
        if cmd == "run":
            run(p, int(opts.get("--limit", 0)))
        else:
            return 0 if report(p)["pass"] else 1
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
