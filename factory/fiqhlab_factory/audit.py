"""التدقيق العشوائي وسجلّه (M3.7) وتقرير تكلفة الاستخراج لكل باب (M3.8).

المنطق: الاستخراج بالنموذج مسودة لا حقيقة (INV-02)، فلا يُقبل باب حتى تُدقَّق منه **عيّنة عشوائية
حتمية** بيد الإنسان، وتبلغ دقّة الدلالة فيها العتبة. والعتبة ثابتة في ROADMAP (98٪) ولا تُخفَّض:
العيّنة الحدّية تُحسم بتكبير العيّنة لا بتصغير العتبة.

الاستعمال:
  python -m fiqhlab_factory.audit sample <pack> [--n 30] [--seed 1] [--include-disputed]
      ⇦ يكتب ورقة تدقيق في qa/audits/<pack>.s<seed>.jsonl، حكم كل بند `verdict: null`.
  python -m fiqhlab_factory.audit report <ورقة>
      ⇦ يحسب الدقّة ويقارنها بالعتبة، ويُلحِق النتيجة بـqa/audits/log.jsonl.
  python -m fiqhlab_factory.audit cost [<وسم>]
      ⇦ حصيلة الرموز والتكلفة من store/llm_usage.jsonl مجموعةً بالوسم.

أحكام التدقيق: correct (دلّ المقتطف على الدعوى) · wrong · unclear. وما ليس `correct` لا يُحتسب
صواباً — فالشك على الدعوى لا لها.
"""
from __future__ import annotations

import hashlib
import json
import random
import sys
import time
from pathlib import Path

from .claims import ROOT, load
from .lint_claims import corroboration_holder, attribution_basis

THRESHOLD = 0.98   # ⛔ عتبة دقة الدلالة (ROADMAP M3): لا تُخفَّض أبداً
MIN_SAMPLE = 30    # ⛔ أصغر عيّنة يُحتجّ بها
VERDICTS = ("correct", "wrong", "unclear")
AUDITS = ROOT / "qa" / "audits"


def _text(corpus, key: str) -> str:
    """نص عربي من مفتاح `text:...` إن وُجد."""
    for lang in ("ar", "en"):
        e = corpus.entities.get(f"{key}.{lang}")
        if e:
            return e.get("body", "")
    return ""


def items(pack: str, include_disputed: bool = False, base: Path | None = None) -> list[dict]:
    """كل دعوى **تُشحن** في الباب مع ما يحتاجه المدقّق: المقتطف وموضعه والدعوى المبنيّة عليه.

    ⛔⛔ المجتمعُ مدوّنةُ الحزمة لا المدوّنةُ كلُّها (D-139): بوّابةُ D-050 تشهد على ما يُشحن، فلا تُسحب
    دعوى مسألةٍ محجوبة (‏`value_question:held` · `camp_lost:held`) ولا قولٍ مردود. والدالّةُ نفسُها
    (‏`pack.shippable_claims`) يعدّ بها حارسُ الشحن مجتمعَه، فلا يفترق المقامان.
    """
    from .pack import shippable_claims, shippable_corpus   # كسولٌ: pack يستورد ما يستورد audit
    d = base or ROOT / "claims"
    if not (d / pack).exists():
        raise SystemExit(f"لا دعاوى في claims/{pack}")
    c = shippable_corpus(pack, d)  # الباب ومعه claims/common، ثم ما يُسقطه البناء
    if c.errors:
        raise SystemExit("✗ مدوّنة معطوبة، لا تُدقَّق قبل إصلاحها:\n" + "\n".join(c.errors[:10]))
    return items_from_corpus(pack, c, include_disputed)


def items_from_corpus(pack: str, c, include_disputed: bool = False) -> list[dict]:
    """بنود العرض من المدوّنة الحالية نفسها؛ لا لقطة دليل بديلة."""
    from .pack import shippable_claims
    out = []
    # ‏`--include-disputed` يضمّ المختلف فيه لا **المتقاعد**: دعوى رُفضت لا تدخل مقام الدقّة
    allowed = ("active", "disputed") if include_disputed else ("active",)
    for claim in shippable_claims(pack, c, allowed):
        qawl = c.entities.get(claim.get("subject_ref", ""), {})
        masala = c.entities.get(qawl.get("masala_id", ""), {})
        loci = [c.entities[i] for i in claim.get("locus_ids", []) if i in c.entities]
        loc = loci[0] if loci else {}
        value = (qawl.get("ruling") or {}).get("value")
        # ⛔ قيمةُ الجواب وشطرُ زوج الحدّ الثاني (P-012 المرحلة 2) يُحملان حين يوجدان وحدهما: بندٌ بلا قيمةٍ ولا
        #    زوجٍ يبقى حرفاً كما كان، فلا تتغيّر حالتُه في التعداد ولا يُطرح حكمُه.
        extra = {"value": value} if isinstance(value, dict) else {}
        # v14: وصف مصدر موثق، لا تزكية للنسبة ولا استبدال لحكم المدقق.
        if basis := attribution_basis(c, claim["id"]):
            extra["attribution_basis"] = basis
        # D-274: والجزءُ حين يحمله الموضع (مجلّدٌ ثانٍ للمصدر) — ليُعرف أيُّ نصٍّ يُعرض؛ وبلاه البندُ كما كان حرفاً
        if loc.get("vol") is not None:
            extra |= {"vol": loc["vol"]}
        if len(loci) == 2 and not str((claim.get("extractor") or {}).get("model", "")).startswith("deterministic:corroborate"):
            extra |= {"excerpt2": loci[1].get("excerpt", ""), "page2": loci[1].get("page")}
        out.append({
            "claim": claim["id"], "qawl": claim.get("subject_ref", ""),
            "masala": qawl.get("masala_id", ""),
            "question": _text(c, masala.get("question_key", "")),
            "statement": claim.get("statement", ""),
            # P-013 (D-306): دعوى التعاضد بالقائل المشترك تُعرض بقائلها هي؛ وما سواها قائلُ القول حرفاً كما كان
            "madhhab": qawl.get("madhhab", ""), "holder": corroboration_holder(claim, qawl),
            "conditions": (qawl.get("ruling") or {}).get("conditions"),
            "source": loc.get("source_id", ""), "page": loc.get("page"),
            "excerpt": loc.get("excerpt", ""),
            "verifier_agree": (claim.get("verifier") or {}).get("agree"),
            "trust": claim.get("trust", ""),
            "verdict": None, "note": "", **extra,
        })
    return out


def sample(pack: str, n: int = MIN_SAMPLE, seed: int = 1, include_disputed: bool = False,
           base: Path | None = None, out_dir: Path | None = None) -> Path:
    pool = items(pack, include_disputed, base)
    if not pool:
        raise SystemExit(f"لا دعاوى صالحة في claims/{pack}")
    take = min(n, len(pool))
    picked = random.Random(seed).sample(pool, take)          # حتميّ: البذرة نفسها ⇒ العيّنة نفسها
    picked.sort(key=lambda r: r["claim"])
    out = out_dir or AUDITS
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{pack}.s{seed}.jsonl"
    head = {"_audit": pack, "seed": seed, "n": take, "population": len(pool),
            "threshold": THRESHOLD, "created": time.strftime("%Y-%m-%d"),
            "howto": "املأ verdict بأحد: correct | wrong | unclear، وnote عند الخطأ، ثم شغّل report"}
    write_pool(path, head, (r["claim"] for r in pool))   # ما تشهد له الورقة (D-140)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in [head] + picked), encoding="utf-8")
    print(f"✓ ورقة تدقيق: {path} — {take} من {len(pool)} دعوى (بذرة {seed})")
    return path


def read_sheet(path: Path) -> tuple[dict, list[dict]]:
    rows = [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if not rows or "_audit" not in rows[0]:
        raise SystemExit(f"{path}: ليست ورقة تدقيق (لا ترويسة _audit)")
    return rows[0], rows[1:]


# ── مجموعةُ المجتمع التي تشهد لها الورقة (D-140: الاحتواءُ لا التساوي) ──
# الورقةُ تشهد لمجموعة دعاوى **بعينها**، لا لعدد: فحذفُ دعوى بعد ورقةٍ مجتازة لا يُبطلها، وأيُّ دعوى
# ليست في مجموعتها تُبطلها — ولو عادل الإسقاطُ الإضافةَ في العدد. فتُكتب المجموعةُ مع الورقة ساعةَ السحب.
# ما لم يزد على `POOL_INLINE_MAX` يُكتب في الرأس (`pool_ids`)، وما زاد يُكتب ملفّاً مجاوراً
# `<الورقة>.pool.json`، وفي الرأس بصمتُه `pool_sha256` في الحالين.
POOL_INLINE_MAX = 200


def pool_digest(ids) -> str:
    """بصمةُ المجموعة: sha256 على المعرّفات مرتّبةً سطراً سطراً — دالّةٌ واحدة للكاتب والقارئ."""
    return hashlib.sha256("\n".join(sorted(ids)).encode("utf-8")).hexdigest()


def pool_path(sheet: Path) -> Path:
    return sheet.with_name(sheet.name.removesuffix(".jsonl") + ".pool.json")


def write_pool(sheet: Path, head: dict, ids) -> None:
    """يضع المجموعةَ في الرأس أو في الملفّ المجاور (ويُعدّل `head` في مكانه) — يُنادى قبل كتابة الورقة."""
    ids = sorted(ids)
    head["pool_sha256"] = pool_digest(ids)
    if len(ids) <= POOL_INLINE_MAX:
        head["pool_ids"] = ids
        return
    head["pool_file"] = pool_path(sheet).name
    pool_path(sheet).write_text(json.dumps(
        {"pack": head.get("_audit"), "sheet": sheet.name, "population": len(ids),
         "sha256": head["pool_sha256"], "ids": ids}, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")


def read_pool(sheet: Path, head: dict | None = None) -> tuple[set[str] | None, str]:
    """مجموعةُ الورقة أو (`None`، والسبب). ⛔ لا مجموعةَ ⇐ لا شهادة: لا يُرجع إلى العدد احتياطاً."""
    if head is None:
        if not sheet.exists():
            return None, f"الورقة {sheet.name} غير موجودة"
        head, _ = read_sheet(sheet)
    want = head.get("pool_sha256")
    if "pool_ids" in head:
        ids = list(head["pool_ids"])
        if want and pool_digest(ids) != want:
            return None, f"بصمة مجموعة {sheet.name} في رأسها لا تطابق معرّفاتها"
    else:
        side = pool_path(sheet)
        if not side.exists():
            return None, f"الورقة {sheet.name} بلا مجموعة دعاوى (لا pool_ids في رأسها ولا {side.name})"
        try:
            doc = json.loads(side.read_text(encoding="utf-8"))
            ids = list(doc["ids"])
        except (ValueError, KeyError, TypeError):
            return None, f"{side.name} معطوب"
        got = pool_digest(ids)
        if got != doc.get("sha256") or (want and got != want):
            return None, f"بصمة {side.name} لا تطابق معرّفاته"
    if len(set(ids)) != len(ids) or len(ids) != head.get("population"):
        return None, f"مجموعة {sheet.name} فيها {len(set(ids))} معرّفاً والرأس يقول {head.get('population')}"
    return set(ids), ""


VERDICTS = ("correct", "wrong", "unclear")


# ── التعدادُ الشامل (D-141): ورقةٌ تغطّي كلَّ دعوى تُشحن، وحكمٌ لا يُقبل إلا من دفعةٍ موثوقة ──
# تبنيها وتسوّيها `audit_visual.census`، ويقرؤها هنا حارسُ الشحن والجردُ بلا استيرادٍ ثقيل. ⛔ والتحقّقُ
# يُعاد من صفوف الورقة نفسها (لا من وسمٍ فيها): الدفعةُ موثوقةٌ إن حكم فيها ملفُّ أجوبةٍ واحد في كلّ حالاتها،
# وفيها مزوّرةٌ واحدةٌ على الأقلّ، وكلُّ مزوّراتها `wrong`.

def census_path(pack: str, out: Path | None = None) -> Path:
    return (out or AUDITS) / f"{pack}.census.jsonl"


def _batch_ok(members: list[dict]) -> bool:
    forged = [m for m in members if m.get("_forge")]
    shas = {m.get("file_sha256") for m in members}
    return (bool(forged) and all(m.get("verdict") in VERDICTS for m in members)
            and len(shas) == 1 and None not in shas and "" not in shas
            and all(m.get("verdict") == "wrong" for m in forged))


def _legacy_ok(row: dict) -> bool:
    lg = row.get("legacy") or {}
    return bool(lg.get("file_sha256")) and lg.get("file_sha256") == row.get("file_sha256") \
        and int(lg.get("forged") or 0) >= 1 and lg.get("forged_caught") == lg.get("forged")


RECHECK_ROUNDS = 2   # D-152: حكمان مستقلّان متّفقان من دفعتين موثوقتين مختلفتين لنقض حكمٍ سابق


def recheck_open(row: dict) -> bool:
    """أحكمُ هذا الصفّ «مطروحٌ للمراجعة» الآن (D-152)؟ — فلا يُحتسب موثوقاً حتى تُحسم المراجعة."""
    rq = (row.get("rechecks") or [None])[-1]
    return bool(rq) and rq.get("state") == "open"


def _recheck_ok(row: dict) -> bool:
    """حكمُ المراجعة المقبول يُعاد التحقّقُ منه من صفّه لا من وسمه (كـ`_legacy_ok`): أوّلُ دورتين موثوقتين
    من دفعتين مختلفتين بملفّي أجوبةٍ مختلفين، كلٌّ منهما كشفت مزوّراتِها، وحكمتا بحكم الصفّ على حالته نفسها."""
    rq = (row.get("rechecks") or [None])[-1]
    v = row.get("verdict")
    if not rq or rq.get("state") != "accepted" or v not in VERDICTS or rq.get("verdict") != v:
        return False
    rounds = [x for x in rq.get("rounds") or [] if x.get("state") == "trusted"][:RECHECK_ROUNDS]
    shas = {x.get("file_sha256") for x in rounds}
    return (len(rounds) == RECHECK_ROUNDS and len({x.get("batch") for x in rounds}) == RECHECK_ROUNDS
            and len(shas) == RECHECK_ROUNDS and None not in shas and "" not in shas
            and all(x.get("verdict") == v and x.get("_cid") == row.get("_cid")
                    and int(x.get("forged") or 0) >= 1 and x.get("forged_caught") == x.get("forged")
                    for x in rounds))


def census_status(pack: str, ids, out: Path | None = None, corpus=None, store: Path | None = None) -> dict:
    """تقدّمُ التعداد على دعاوى اليوم `ids` — ومنه حكمُ البوّابة (`complete`).

    `trusted`: حكمٌ من دفعةٍ موثوقة (تعدادٍ أو ورقةٍ سابقة) · `wrong`/`unclear`: منها · `judged`: له حكمٌ
    أيّاً كان مصدرُه · `unjudged`: بلا حكمٍ موثوق. ⛔ `complete` إن كانت دعاوى اليوم كلُّها `correct` موثوقاً.
    """
    ids = set(ids)
    path = census_path(pack, out)
    res = {"sheet": path.name, "exists": path.exists(), "population": len(ids), "judged": 0, "trusted": 0,
           "correct": 0, "wrong": 0, "unclear": 0, "unjudged": len(ids), "open_batches": 0,
           "missed_batches": 0, "withdrawn": 0, "withdrawn_wrong": 0, "complete": False,
           "wrong_claims": [], "first_unjudged": "", "text_evidence": 0}
    from .census_extension import load_extensions, manifest_path
    has_extensions = (manifest_path(pack, path.parent).exists() or manifest_path(pack, path.parent).is_symlink())
    if not path.exists():
        if has_extensions:
            res["extension_errors"] = ["امتداد بلا دفتر تعداد أصلي"]
        return res
    head, rows = read_sheet(path)
    if head.get("kind") != "census":
        res["exists"] = False
        if has_extensions:
            res["extension_errors"] = ["دفتر الامتداد الأصلي ليس تعدادًا"]
        return res
    if (manifest_path(pack, path.parent).exists() or manifest_path(pack, path.parent).is_symlink()):
        try:
            extra, evidence = load_extensions(pack, ids, path.parent, path, head, rows, corpus, store)
            rows = rows + extra
            res["extensions"] = evidence
        except (ValueError, OSError, KeyError, TypeError, IndexError) as exc:
            res["extension_errors"] = [str(exc)]
            return res
    groups: dict[str, list[dict]] = {}
    for r in rows:
        if r.get("batch") and r.get("batch_state") in ("trusted", "untrusted", "open"):
            groups.setdefault(r["batch"], []).append(r)
    good = {b for b, ms in groups.items() if all(m.get("batch_state") == "trusted" for m in ms) and _batch_ok(ms)}
    res["open_batches"] = sum(1 for ms in groups.values() if any(m.get("batch_state") == "open" for m in ms))
    res["missed_batches"] = sum(1 for ms in groups.values()
                                if any(m.get("_forge") and m.get("verdict") in ("correct", "unclear") for m in ms))
    real = {r["claim"]: r for r in rows if not r.get("_forge") and not r.get("_support")}
    unjudged = []
    for cid in sorted(ids):
        r = real.get(cid)
        if r is None:
            unjudged.append(cid)
            continue
        res["withdrawn"] += len(r.get("withdrawn") or [])
        res["withdrawn_wrong"] += sum(1 for w in r.get("withdrawn") or [] if w.get("verdict") == "wrong")
        if r.get("verdict") in VERDICTS:
            res["judged"] += 1
        # ⛔ حكمٌ «مطروحٌ للمراجعة» (D-152) لا يُحتسب موثوقاً ما دامت مراجعتُه مفتوحة، أيّاً كان
        ok = r.get("verdict") in VERDICTS and not recheck_open(r) and (
            (r.get("batch_state") == "trusted" and r.get("batch") in good)
            or (r.get("batch_state") == "legacy" and _legacy_ok(r))
            or (r.get("batch_state") == "recheck" and _recheck_ok(r)))
        if not ok:
            unjudged.append(cid)
            continue
        res["trusted"] += 1
        res[r["verdict"]] += 1
        # D-274: حكمٌ على نصّ دلائل للطبعة المطابقة لا على صورة الورقة (ملحق P-018 (ب)) — يُعدّ ويُفصح عنه
        if r["verdict"] == "correct" and str(r.get("evidence") or "").startswith("dalail:"):
            res["text_evidence"] += 1
        if r["verdict"] == "wrong":
            res["wrong_claims"].append(cid)
    res["unjudged"] = len(unjudged)
    res["first_unjudged"] = unjudged[0] if unjudged else ""
    res["complete"] = bool(ids) and res["correct"] == len(ids)
    return res


def verdict(sheet: Path, claim: str, value: str, by: str, note: str = "") -> dict:
    """
    يسجّل حكم المدقّق على بندٍ في الورقة **بأمرٍ لا بتحرير JSON** (فتحريرُ الورقة يدوياً يكسرها).
    ولا حكم بلا اسم: التدقيق شهادةٌ لا رأيٌ مجهول (D-022/D-023).
    """
    if value not in VERDICTS:
        raise SystemExit(f"الحكم من {VERDICTS}")
    if not by.strip():
        raise SystemExit("لا حكم بلا اسم مدقّق (--by)")
    head, rows = read_sheet(sheet)
    hit = next((r for r in rows if r["claim"] == claim or r["claim"].endswith(claim)), None)
    if hit is None:
        raise SystemExit(f"ليس في الورقة: {claim}")
    hit["verdict"] = value
    hit["by"] = by
    if note:
        hit["note"] = note
    sheet.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in [head] + rows), encoding="utf-8")
    left = sum(1 for r in rows if r.get("verdict") not in VERDICTS)
    print(f"✓ {hit['claim']}: {value} بيد {by} — بقي بلا حكم {left}")
    return {"claim": hit["claim"], "verdict": value, "left": left}


def _image_links() -> dict[str, dict[int, str]]:
    """{معرّف المصدر: {الصفحة المطبوعة: رابط صورة الورقة}}.

    التدقيقُ البشريّ عملُه **مقابلةُ المقتطف بصورة الصفحة**، فإن لزمه بحثٌ عن الصورة
    تركه. فتُبنى الروابطُ هنا من ورقة المقطع في المخزن ومن نسخة الأرشيف في `books.json`.
    """
    from .ocr_gemini import page_image_url
    from .trust import load_store

    cfg = json.loads((Path(__file__).resolve().parents[1] / "books.json").read_text(encoding="utf-8"))
    out: dict[str, dict[int, str]] = {}
    for b in cfg.get("books", []):
        leaf_of: dict[int, int] = {}
        for seg in load_store(b["source_id"]):
            leaf_of.setdefault(seg["page"], seg.get("leaf"))
        links: dict[int, str] = {}
        for pg, lf in leaf_of.items():
            if lf is None:
                continue
            try:
                # العنوانُ طويلٌ جداً لبعض النسخ، فيُعرض رابطاً مختصراً باسم الورقة لا نصّاً خاماً
                links[pg] = f"[افتح صورة الورقة {lf}]({page_image_url(b['archive'], lf)})"
            except OSError as e:
                # ⛔ بعضُ النسخ يحتاج بناءُ رابطها نداءَ `archive.org`، وهو **محجوبٌ في الحاويات
                # السحابية**. وسقوطُ الملخّص كلِّه لأجل رابطٍ زينةٍ خطأ: الورقةُ تُقرأ بلا روابط،
                # ويُقال ذلك صراحةً. (كان يُفشل 137 اختباراً بـ«Tunnel connection failed: 403».)
                print(f"⚠️ تعذّر بناءُ روابط صور {b['source_id']} ({e}) — الملخّص بلا روابط",
                      file=sys.stderr)
                break
        out[b["source_id"]] = links
    return out


def digest(sheet: Path, out: Path | None = None) -> Path:
    """ورقة التدقيق في ملفٍّ واحد يقرؤه الإنسان: المقتطف وصفحته والدعوى، ثم أمرُ الحكم جاهزاً."""
    head, rows = read_sheet(sheet)
    links = _image_links()
    lines = [f"# تدقيق عشوائي — {head['_audit']} (بذرة {head.get('seed')})", "",
             f"العيّنة {len(rows)} من {head.get('population')} · العتبة {head.get('threshold')}", "",
             "لكل بند: افتح **صورة الصفحة** بالرابط، وقابِل بها المقتطف، ثم انسخ أحد الأمرين.", ""]
    for i, r in enumerate(rows, 1):
        state = r.get("verdict") or "—"
        lines += [
            f"## {i}. `{r['claim']}` · الحكم الحالي: {state}",
            f"- **المسألة:** {r.get('question', '—')}",
            f"- **الدعوى:** {r.get('statement', '—')}",
            f"- **المقتطف:** «{r.get('excerpt', '—')}» — {r.get('source', '')} ص{r.get('page', '؟')}",
            *( [f"- **صورة الصفحة:** {links[r['source']][r['page']]}"]
               if links.get(r.get("source"), {}).get(r.get("page")) else [] ),
            "",
            "```bash",
            f"python -m fiqhlab_factory.audit verdict {sheet.name} {r['claim']} correct --by <اسمك>",
            f"python -m fiqhlab_factory.audit verdict {sheet.name} {r['claim']} wrong --by <اسمك> --note \"ما الخطأ\"",
            "```",
            "",
        ]
    p = out or sheet.with_suffix(".md")
    p.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"✓ ملخّص التدقيق: {p}")
    return p


def report(path: Path, log: bool = True, out_dir: Path | None = None) -> dict:
    head, rows = read_sheet(path)
    bad = [r["claim"] for r in rows if r.get("verdict") not in VERDICTS]
    counts = {v: sum(1 for r in rows if r.get("verdict") == v) for v in VERDICTS}
    judged = sum(counts.values())
    accuracy = counts["correct"] / judged if judged else 0.0
    # `pack` و`population` يقرؤهما حارسُ الشحن (`pack.audit_gate`): تقريرٌ لا يُقرأ ليس بوّابة
    res = {"audit": head["_audit"], "pack": head["_audit"], "population": head.get("population"),
           "seed": head.get("seed"), "sheet": path.name, "n": len(rows),
           "judged": judged, **counts, "accuracy": round(accuracy, 4), "threshold": THRESHOLD,
           "date": time.strftime("%Y-%m-%d")}
    reasons = []
    if bad:
        reasons.append(f"{len(bad)} بنداً بلا حكم: {', '.join(bad[:5])}{' …' if len(bad) > 5 else ''}")
    if len(rows) < MIN_SAMPLE:
        reasons.append(f"العيّنة {len(rows)} دون الحدّ الأدنى {MIN_SAMPLE}")
    if judged and accuracy < THRESHOLD:
        reasons.append(f"الدقّة {accuracy:.2%} دون العتبة {THRESHOLD:.0%}")
    res["pass"] = not reasons
    res["reasons"] = reasons
    wrong = [r for r in rows if r.get("verdict") in ("wrong", "unclear")]
    res["failed_claims"] = [{"claim": r["claim"], "verdict": r["verdict"], "note": r.get("note", "")} for r in wrong]
    print(f"عيّنة {head['_audit']} (بذرة {head.get('seed')}): {judged}/{len(rows)} محكوماً — "
          f"صواب {counts['correct']} · خطأ {counts['wrong']} · مشتبه {counts['unclear']}")
    if judged:
        print(f"دقّة الدلالة: {accuracy:.2%} (العتبة {THRESHOLD:.0%})")
    for r in wrong:
        print(f"  ✗ {r['claim']}: {r['verdict']}{' — ' + r['note'] if r.get('note') else ''}")
    print("✓ العيّنة تجاوزت العتبة" if res["pass"] else "✗ لا يُقبل الباب: " + " · ".join(reasons))
    if log:
        out = out_dir or AUDITS
        out.mkdir(parents=True, exist_ok=True)
        with (out / "log.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
    return res


def cost(prefix: str = "", usage: Path | None = None) -> dict:
    """M3.8: الرموز والتكلفة لكل وسم من سجل الاستعمال (الطبقة المجانية ⇒ 0، والرموز تُقاس)."""
    usage = usage or ROOT / "factory" / "store" / "llm_usage.jsonl"
    if not usage.exists():
        print("لا سجل استعمال بعد (store/llm_usage.jsonl)")
        return {}
    groups: dict[str, dict] = {}
    for ln in usage.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        r = json.loads(ln)
        tag = str(r.get("tag", ""))
        if prefix and not tag.startswith(prefix):
            continue
        kind = tag.split(":")[0] or "—"
        g = groups.setdefault(kind, {"calls": 0, "in": 0, "out": 0, "usd": 0.0})
        g["calls"] += 1
        g["in"] += int(r.get("in") or 0)
        g["out"] += int(r.get("out") or 0)
        g["usd"] += float(r.get("cost_usd") or 0.0)
    for kind, g in sorted(groups.items()):
        print(f"{kind}: {g['calls']} نداءً · دخل {g['in']} رمزاً · خرج {g['out']} · تكلفة ${g['usd']:.4f}")
    return groups


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    cmd, args = argv[0], argv[1:]
    if cmd == "sample":
        pack = args[0]
        opts = {a: b for a, b in zip(args, args[1:]) if a.startswith("--")}
        sample(pack, int(opts.get("--n", MIN_SAMPLE)), int(opts.get("--seed", 1)), "--include-disputed" in args)
    elif cmd == "verdict":
        opts = {a: b for a, b in zip(args, args[1:]) if a.startswith("--")}
        p = Path(args[0])
        verdict(p if p.exists() else AUDITS / args[0], args[1], args[2], opts.get("--by", ""), opts.get("--note", ""))
    elif cmd == "digest":
        p = Path(args[0])
        digest(p if p.exists() else AUDITS / args[0])
    elif cmd == "report":
        p = Path(args[0])
        res = report(p if p.exists() else AUDITS / args[0])
        return 0 if res["pass"] else 1
    elif cmd == "cost":
        cost(args[0] if args else "")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
