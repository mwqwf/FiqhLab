"""محرك المصادر والثقة (M2.4–M2.6، docs/TRUST_MODEL.md).

- المخزن الداخلي (غير مشحون، D-006): `factory/store/<source-id-name>.jsonl`، كل سطر مقطع
  {path[], vol?, page?, origin: author|modern_addition, text}.
- متحقِّق المقتطف: المقتطف (بعد التطبيع) موجود حرفياً في مقطع يطابق موضعه، ومن متن المؤلف (D-014).
- حاسب الرتبة R0…R3+ للقول من دعاواه، والحراس: الرتبة المعلنة لا تتجاوز المحسوبة،
  و«المعتمد/المشهور» لا تُقال إلا لقول R3+، ولا يُشحن نص مصدر غير مسموح (INV-09).
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from .arabic import literal, normalize
from .claims import Corpus, ruling_key

STORE = Path(__file__).resolve().parents[1] / "store"
RANKS = ["R0", "R1", "R2", "R3", "R3+", "R4"]
TARJIH_WORDS = [normalize(w) for w in ("المعتمد", "المشهور", "الراجح", "المذهب عندهم", "وعليه الفتوى")]


def excerpt_hash(excerpt: str) -> str:
    return "sha256:" + hashlib.sha256(normalize(excerpt).encode("utf-8")).hexdigest()


def load_store(source_id: str, store: Path = STORE) -> list[dict]:
    f = store / f"{source_id.split(':', 1)[1]}.jsonl"
    if not f.exists():
        return []
    return [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]


def verify_locus(locus: dict, segments: list[dict]) -> str | None:
    """None إن صحّ، وإلا سبب الرفض."""
    if excerpt_hash(locus["excerpt"]) != locus["excerpt_hash"]:
        return "بصمة المقتطف لا تطابق نصه"
    needle = normalize(locus["excerpt"])
    if len(needle) < 8:
        return "مقتطف أقصر من أن يُتحقَّق منه"
    # ⛔ موضعٌ بلا كتابٍ أو بلا صفحةٍ ليس موضعاً (INV-01): `path: []` كانت تطابق الكتاب كلّه،
    # وغيابُ `page` يطابق كل صفحة — فيمرّ «متحقَّقاً» مقتطفٌ لا يُعرف أين هو.
    if not locus.get("path"):
        return "موضع بلا مسار: أين هو من الكتاب؟ (INV-01)"
    placed = [s for s in segments
              if s["path"][:len(locus["path"])] == locus["path"]
              and locus.get("vol") in (None, s.get("vol")) and locus.get("page") in (None, s.get("page"))]
    if locus.get("page") is None and any(s.get("page") is not None for s in placed):
        return "موضع بلا صفحة والمخزن يعرف صفحاته (INV-01)"
    if not placed:
        return "لا مقطع في المخزن بهذا الموضع"
    hits = [s for s in placed if needle in normalize(s["text"])]
    if not hits:
        return "المقتطف غير موجود في موضعه"
    if all(s.get("origin", "author") != "author" for s in hits):
        # ⛔ والكتابُ الآخرُ المطبوعُ مع المصدر (‏`other_work`: الشرح الكبير تحت المغني) ليس متنَ المؤلف
        #    كما أنّ حاشيةَ المحقّق ليست — والرسالةُ تسمّي أيَّهما، فالعلاجُ مختلف (retag / حذفُ الحاشية).
        if any(s.get("origin") == "other_work" for s in hits):
            return "المقتطف من كتابٍ آخر مطبوعٍ مع المصدر (other_work) لا من متن المؤلف (D-014)"
        return "المقتطف من إضافة حديثة لا من متن المؤلف (D-014)"
    return None


def literal_excerpt(locus: dict, segments: list[dict]) -> str | None:
    """نصُّ المقتطف **كما هو في الطبعة** (بتشكيله وهمزاته) من مقاطع موضعه — ومتنُ المؤلف أوّلاً.

    ⛔ لا يُحسب إلا لموضعٍ يمرّ على `verify_locus`: المقتطفُ الذي لا يثبت لا يُجمَّل.
    """
    if verify_locus(locus, segments) is not None:
        return None
    placed = [s for s in segments
              if s["path"][:len(locus["path"])] == locus["path"]
              and locus.get("vol") in (None, s.get("vol")) and locus.get("page") in (None, s.get("page"))]
    placed.sort(key=lambda s: s.get("origin", "author") != "author")
    return next((x for x in (literal(locus["excerpt"], s["text"]) for s in placed) if x), None)


def literalize(base: Path | None = None, store: Path = STORE) -> dict:
    """يردّ مقتطفاتِ المواضع المكتوبة بصيغتها المطبَّعة إلى نصّها الحرفيّ (D-021 · INV-01).

    ⛔ **حتميٌّ آمن:** البصمةُ تُحسب على التطبيع فلا تتغيّر، والمعرّفاتُ لا تُمسّ، ولا يُكتب إلا
    ما يطابق تطبيعُه المقتطفَ القائم حرفاً — فما لم يُسترَدّ يبقى كما هو ويُعدّ.
    """
    from .claims import ROOT
    root = base or ROOT / "claims"
    cache: dict[str, list[dict]] = {}
    stats = {"changed": 0, "kept": 0, "unrecovered": 0}
    for f in sorted(root.rglob("*.jsonl")):
        rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
        touched = False
        for r in rows:
            if r.get("entity") != "Locus":
                continue
            source_id = r["source_id"]
            if source_id not in cache:
                cache[source_id] = load_store(source_id, store)
            segs = cache[source_id]
            lit = literal_excerpt(r, segs)
            if lit is None:
                stats["unrecovered"] += 1
            elif lit == r["excerpt"]:
                stats["kept"] += 1
            elif excerpt_hash(lit) == r["excerpt_hash"]:
                r["excerpt"] = lit
                stats["changed"] += 1
                touched = True
            else:
                stats["unrecovered"] += 1
        if touched:
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"✓ المقتطفات الحرفية: {stats}")
    return stats


def verified_loci(c: Corpus, store: Path = STORE) -> dict[str, str | None]:
    cache: dict[str, list[dict]] = {}
    out = {}
    for loc in c.of("Locus"):
        source_id = loc["source_id"]
        if source_id not in cache:
            cache[source_id] = load_store(source_id, store)
        out[loc["id"]] = verify_locus(loc, cache[source_id])
    return out


def good_claims(c: Corpus, qawl: dict, ok: dict[str, str | None]) -> list[dict]:
    """دعاوى القول التي تُحتسب في رتبته: نشطةٌ، وافق عليها المدقّق، وكلُّ مواضعها متحقَّقة.

    (فُصلت من `compute_rank` لتقرأها أداةُ التعاضد بالشرط نفسه لا بنسخةٍ منه تفترق عنه.)
    """
    all_claims = [c.entities[i] for i in qawl["claims"] if i in c.entities]
    return [k for k in all_claims if k["status"] == "active" and k.get("verifier", {}).get("agree")
            and k["locus_ids"] and all(ok.get(li) is None and li in ok for li in k["locus_ids"])]


# ⛔ **قاعدةُ الأسرة** (D-147 · P-012 §٥): مصدرٌ عيالٌ على مصدرٍ آخر يُعدّ معه **مؤلّفاً واحداً** في عدّ R2.
#    «الشرح الكبير» (ابن أخي ابن قدامة) يسوق «المغني» في جُلّه بلفظه، ويُطبع معه في الصفحة نفسها؛ فاتّفاقُهما
#    على قولٍ نقلٌ واحدٌ لا تعاضدُ مؤلّفَين — ولو عُدّا اثنين تضخّمت الرتبُ كذباً (R1 ⇐ R2 بلا شاهدٍ ثانٍ).
#    المفتاحُ المصدرُ التابع، والقيمةُ المصدرُ الذي يُعدّ مؤلّفُه بدلَه. (‏جدولٌ ثابتٌ لا حقلٌ في المخطط: لا
#    يُشحن ولا يحتاجه المحرّك، والرتبةُ تُحسب هنا وحدها.)
AUTHOR_FAMILY = {"src:al-sharh-al-kabir": "src:al-mughni",
                 # ‏الصفحتان المكمِّلتان (D-157) هما المغني نفسُه من تصويرٍ آخر للطبعة: لا مؤلّفَ ثانيَ فيهما
                 "src:al-mughni-supp": "src:al-mughni",
                 # ‏حاشيةُ العدوي (D-271) تشرح الخرشيَّ لفظاً لفظاً وتُطبع بهامشه في الصفحة نفسها: فاتّفاقُهما شرحٌ
                 #   لا شاهدٌ ثانٍ — احتياطاً كقاعدة الشرح الكبير
                 "src:hashiyat-al-adawi": "src:al-kharshi"}

# ⛔ **مصدرُ الموضع المكمِّل** (D-157): تصويرُ دار الكتاب العربي عن طبعة المنار مقبولٌ للصفحتين الغائبتين من المسح
#    المسجَّل **وحدهما** — فلا مقطعَ في مخزنه ولا موضعَ عليه إلا فيهما، وكلُّ مقطعٍ منسوخٌ بكاتبه وصورتُه ببصمتها
#    في سجلّ الأوراق المكمِّلة (D-155). يحرسه `supp_check` في `main`.
SUPP_SOURCE = "src:al-mughni-supp"
SUPP_PAGES = {7: {122, 123}}


def supp_check(c: Corpus, store: Path = STORE, registry: Path | None = None) -> list[str]:
    """حارسُ D-157: مخزنُ المصدر المكمِّل ومواضعُه في الصفحتين المأذونتين وحدهما، وكلُّ مقطعٍ موسومٌ بكاتبه وصورته."""
    reg = registry or Path(__file__).resolve().parents[1] / "data" / "supplementary_leaves.json"
    leaves = {e["id"]: e for e in json.loads(reg.read_text(encoding="utf-8")).get("leaves", [])} if reg.exists() else {}
    errors: list[str] = []
    allowed = {p for ps in SUPP_PAGES.values() for p in ps}
    for i, s in enumerate(load_store(SUPP_SOURCE, store), 1):
        where = f"مخزن {SUPP_SOURCE} المقطع {i}"
        e = leaves.get(s.get("supp") or "")
        if s.get("page") not in SUPP_PAGES.get(s.get("volume"), set()):
            errors.append(f"{where}: ج{s.get('volume')} ص{s.get('page')} خارج الصفحتين المأذونتين (D-157)")
        if not s.get("transcribed_by"):
            errors.append(f"{where}: بلا `transcribed_by` (من نسخه؟)")
        if not e or (e.get("volume"), e.get("page"), e.get("image"), e.get("image_sha256")) != \
                (s.get("volume"), s.get("page"), s.get("image"), s.get("image_sha256")):
            errors.append(f"{where}: لا يطابق صفَّه في سجلّ الأوراق المكمِّلة (الجزء/الصفحة/الصورة/البصمة)")
    for loc in c.of("Locus"):
        if loc.get("source_id") == SUPP_SOURCE and loc.get("page") not in allowed:
            errors.append(f"{loc['id']}: موضعٌ على {SUPP_SOURCE} في ص{loc.get('page')} — لا يجوز لغير ص122 وص123 (D-157)")
    return errors


def author_of(c: Corpus, source_id: str) -> str:
    """المؤلّفُ الذي يُعدّ في R2 لمصدرٍ — مؤلّفُ رأس أسرته إن كان تابعاً (‏`AUTHOR_FAMILY`)."""
    head = AUTHOR_FAMILY.get(source_id, source_id)
    return (c.entities.get(head) or c.entities[source_id])["author"]


def compute_rank(c: Corpus, qawl: dict, ok: dict[str, str | None]) -> str:
    """الرتبة المستحقة للقول من دعاواه النشطة (TRUST_MODEL)."""
    rank, good = _rank_before_cap(c, qawl, ok)
    # ⛔ D-266: قولٌ كلُّ دعاواه المحتسبة استخرجتها عائلةُ الجلسة ولم يوافق عليها إلا العائلةُ نفسُها (محقّقاً أو حَكَماً)
    #    لا يرتفع فوق R1 — الشاهدُ الثاني من بيت الأوّل ليس مستقلاً. وبلا الوسم (كلُّ حزم Gemini) لا يتغيّر شيء.
    if rank not in ("R0", "R1") and same_family_only(good):
        return "R1"
    return rank


def family_capped(c: Corpus, qawl: dict, ok: dict[str, str | None]) -> list[dict]:
    """دعاوى القول المحتسبة إن كان سقفُ العائلة (D-266) هو ما يحبسه عند R1 — وإلا []. تقرؤه خطوةُ `verify-family` (D-289)."""
    rank, good = _rank_before_cap(c, qawl, ok)
    return good if rank not in ("R0", "R1") and same_family_only(good) else []


def _rank_before_cap(c: Corpus, qawl: dict, ok: dict[str, str | None]) -> tuple[str, list[dict]]:
    """الرتبةُ من المصادر قبل سقف العائلة، ودعاواها المحتسبة."""
    all_claims = [c.entities[i] for i in qawl["claims"] if i in c.entities]
    if any(k["status"] == "disputed" for k in all_claims):
        return "R0", []
    good = good_claims(c, qawl, ok)
    if not good:
        return "R0", []
    sources = {c.entities[li]["source_id"] for k in good for li in k["locus_ids"]}
    authors = {author_of(c, s) for s in sources}
    in_madhhab = [s for s in sources if "madhhab_text" in c.entities[s]["role"]
                  and c.entities[s].get("madhhab") == qawl["madhhab"]]
    # ⛔ «كتابُ تصحيحٍ **في المذهب**» (TRUST_MODEL): كتابُ ترجيحٍ من مذهبٍ آخر لا يجعل قولاً
    #    «المعتمدَ» في غير مذهبه — وكان يكفي أيُّ مصدرٍ دورُه `tarjih` فيُعلن R3+ لغير أهله.
    tarjih = [k for k in good if k["kind"] == "tarjih" and any(
        "tarjih" in c.entities[c.entities[li]["source_id"]]["role"]
        and c.entities[c.entities[li]["source_id"]].get("madhhab") == qawl["madhhab"] for li in k["locus_ids"])]
    # ⛔ قولٌ مذهبُه `other` (اختيارٌ خارج الأقوال المُدخلة) لا يتجاوز R2 أبداً (D-135 · MT.1): لا «مذهبَ»
    #    له يُنسب إليه R3 ولا «معتمد» R3+، ولو سُجّل مصدرٌ بالخطأ `madhhab = other`.
    if in_madhhab and qawl["madhhab"] != "other":
        rank = "R3+" if tarjih else "R3"
    else:
        rank = "R2" if len(authors) >= 2 else "R1"
    return rank, good


def _family_or_none(name: str) -> str | None:
    from .llm import model_family
    try:
        return model_family(name[len("arbiter:"):] if name.startswith("arbiter:") else name)
    except ValueError:
        return None   # مراجعٌ غيرُ نموذجٍ معروف (إنسانٌ مسمّى) شاهدٌ مستقلّ


def same_family_only(claims: list[dict]) -> bool:
    """أكلُّ الدعاوى موسومةٌ `extractor_family` وكلُّ من وافق عليها من عائلتها نفسِها؟ (D-266)"""
    if not claims:
        return False
    for k in claims:
        fam = k.get("extractor_family")
        if not fam:
            return False
        if any(_family_or_none(str(m)) != fam for m in (k.get("verifier") or {}).get("models", [])):
            return False
    return True


# «أصحاب فلان» جماعةٌ يختلف أفرادُها («اختلف أصحاب مالك هل هو سنة أو واجب» — بداية المجتهد، الاعتدال في الركوع)
# و«قيل» حكايةٌ بالمبنيّ للمجهول: «قيل يكره وقيل يحرم» طرفان مجهولان لا قائلٌ واحد (الباجوري ص22، 2026-10-27)
# ⚠️ يُطابَق بعد `normalize` (التاءُ المربوطة هاءً والهمزةُ على الياء ياءً)، فـ«طائفة» و«جماعة» تُكتبان
# بصيغتهما المطبَّعة أيضاً؛ وإلا لم يطابقا قطّ (احمرّ القفلُ بـ«طائفة من الفقهاء» في الشوط 2026-10-28 17:44Z).
GENERIC_HOLDER = re.compile(r"^(?:ال)?(?:قوم|فريق|طائفة|طايفه|جماعة|جماعه|بعض|بعضهم|منهم|اخرون|آخرون|غيرهم|ناس|اصحاب|أصحاب"
                            r"|قيل|وقيل|يقال|ويقال)(?:\s|$|،|\()")


def consistency(c: Corpus) -> list[str]:
    """
    حارس الاتساق (TRUST_MODEL): حكمان متناقضان **لمذهبٍ واحد من المصدر نفسه** لا يمرّان صامتَين —
    إمّا أن يُوسَما روايتين/وجهين (`rank_in_madhhab`) أو أن يُصحَّح أحدهما.
    """
    errors = []
    by_masala: dict[str, list[dict]] = {}
    for q in c.of("Qawl"):
        by_masala.setdefault(q.get("masala_id", ""), []).append(q)
    for masala, qawls in sorted(by_masala.items()):
        groups: dict[tuple, list[dict]] = {}
        reported: set[tuple] = set()
        for q in qawls:
            if q.get("status") == "retired":
                continue
            sources = sorted({
                c.entities[loc]["source_id"]
                for cid in q.get("claims", []) if cid in c.entities
                for loc in c.entities[cid].get("locus_ids", []) if loc in c.entities
            })
            # ⚠️ التناقض يكون عند **اتحاد الشرط**: «لا يرث القاتل عمداً» و«يرث الخاطئ» قولان
            # في حالتين لا قولان متعارضان — والخلط بينهما يُنذر بالباطل.
            cond = json.dumps(q.get("ruling", {}).get("conditions"), ensure_ascii=False, sort_keys=True)
            # ⛔⛔ (قِيس 2026-09-29) **صاحبُ القول يفرّق في `other` وحده**: قولا «أحمد (في رواية صالح)»
            #    و«أحمد (في ظاهر المذهب)» حكمان متناقضان للحنابلة من المغني نفسه، وكان اختلافُ نصّ
            #    الصاحب يجعلهما مجموعتين فيمرّان صامتَين (ص162 وص206). أما `other` فأصحابُه أعيانٌ شتّى.
            holder = q.get("holder", "") if q.get("madhhab") == "other" else ""
            # ⛔ حاملٌ عامٌّ غيرُ معيَّن («قوم من العلماء» · «فريق» · «طائفة» · «بعضهم»): «قومٌ أوجبوا» و«قومٌ
            #    نفوا» فريقان مختلفان بلفظٍ واحد لا قائلٌ واحدٌ تناقض (وقع 2026-10-25 في نقض الوضوء بالنوم،
            #    بداية المجتهد) — فيُفرَّق بينهما بمعرّف القول لا بلفظ الحامل
            #    وكذا `other` **بلا حامل** («من استثنى… ومن استثنى…» في ردّ السلام وقت الخطبة): طرفان مجهولان لا قائلٌ واحد
            if q.get("madhhab") == "other" and (not holder or GENERIC_HOLDER.match(normalize(holder))):
                holder = q["id"]
            # ⛔ والمصدرُ يُجمع **بكلّ مصدرٍ على حدة** لا بمجموعة المصادر حرفياً: قولٌ من {المغني} وآخرُ
            #    من {المغني، بداية المجتهد} كانا في مجموعتين وهما من «المصدر نفسه».
            for src in sources or [""]:
                groups.setdefault((q.get("madhhab"), holder, src, cond), []).append(q)
        for (madhhab, holder, _src, _cond), same in groups.items():
            # ولا يُنذَر بقولٍ لم يُحسم بعد (R0/مختلفٌ فيه): المسوّدة ليست دعوى
            same = [q for q in same if q.get("trust") != "R0"]
            # الرمزُ والقيمةُ معاً (P-012): «واجب: نصيب أربعة» و«واجب: نصيب ذكر» لقائلٍ واحد تناقض
            hukms = {ruling_key(q["ruling"]) for q in same}
            if len(hukms) > 1 and all(q.get("rank_in_madhhab", "unknown") == "unknown" for q in same):
                who = holder or madhhab
                ids = tuple(q["id"] for q in same)
                if ids in reported:   # القولان نفسُهما يشتركان في مصدرين: يُنذر بهما مرّة
                    continue
                reported.add(ids)
                errors.append(f"{masala}: حكمان متناقضان لـ«{who}» من المصدر نفسه بلا وسم رواية/وجه: "
                              f"{' ≠ '.join(sorted(hukms))} ({', '.join(q['id'] for q in same)})")
    return errors


def live_loci(c: Corpus) -> set[str]:
    """المواضعُ التي تحملها دعوى غيرُ متقاعدة — أو لا تحملها دعوى أصلاً (فتُفحص احتياطاً).

    ⛔ **لماذا:** الموضعُ لا حالةَ له (INV-08 يمنع حذفه)، فحين يُكشف أنّ مقتطفه من غير متن المؤلف
    (D-014: الشرحُ الكبير الموسوم متناً) تُقاعَد دعواه — ولو بقي الحارسُ يفحص موضعَها لبقي أحمرَ أبداً
    بعد العلاج، ولَما كان للتقاعد مخرج. فالحارسُ يفحص ما تستند إليه دعوى حيّة، وهو الذي يُعرض ويُرتَّب.
    """
    by: dict[str, list[str]] = {}
    for k in c.of("Claim"):
        for li in k.get("locus_ids", []):
            by.setdefault(li, []).append(k.get("status", "active"))
    return {li for li in (loc["id"] for loc in c.of("Locus"))
            if li not in by or any(st != "retired" for st in by[li])}


# ══ زوجُ الحدّ (P-012 المرحلة 2) ═════════════════════════════════════════════════════════════
# جملةٌ واحدةٌ تعبر حدَّ الصفحة («… وبالتشريك قال» ص289 ‖ «من فقهاء الأمصار مالك والشافعي» ص290) لا يحملها
# موضعٌ واحد (‏`verify_locus` يشترط مقطعاً واحداً)، فتُحمل **دعوى واحدة بموضعين متتاليين**. ⛔ وهذا بابُ انتقاءٍ
# إن لم يُحرس: موضعان بعيدان يُجمعان فيُركَّب منهما قولٌ لا يقوله الكتاب. فالحارسُ حتميّ: الموضعان من مصدرٍ
# واحدٍ وكتابٍ واحدٍ ومجلّدٍ واحد، في صفحتين متتاليتين، والأوّلُ في **آخر** آخرِ مقطعٍ من متن صفحته، والثاني في
# **أوّل** أوّلِ مقطعٍ من متن التالية — كلٌّ في حدود `PAIR_EDGE` حرفاً مطبَّعاً من الحدّ.
# ودعاوى التعاضد (‏`deterministic:corroborate*`) خارجه: مواضعُها شواهدُ مستقلّة لا شطرا جملة.
PAIR_EDGE = 300


def _is_corroboration(k: dict) -> bool:
    return str((k.get("extractor") or {}).get("model", "")).startswith("deterministic:corroborate")


def pair_problem(c: Corpus, k: dict, store: Path = STORE, cache: dict | None = None) -> str | None:
    """None إن كانت مواضعُ الدعوى موضعاً واحداً أو زوجَ حدٍّ صحيحاً، وإلا سببُ الرفض.

    الكاشُ لقطةُ مقاطعٍ موثوقة لمخزنٍ واحد؛ يُنشأ من جديد عند تغيّر المخزن أو بدء فحصٍ مستقل.
    """
    ids = k.get("locus_ids") or []
    if len(ids) < 2 or _is_corroboration(k):
        return None
    if len(ids) != 2:
        return f"دعوى بـ{len(ids)} مواضع ليست زوجَ حدّ (موضعان متتاليان وحدهما)"
    a, b = (c.entities.get(i) for i in ids)
    if not a or not b:
        return None   # الإحالةُ المعلّقة يكشفها `check_references`
    if a["source_id"] != b["source_id"] or a.get("vol") != b.get("vol") or a["path"][:1] != b["path"][:1]:
        return "موضعا الزوج من مصدرين أو مجلّدين أو كتابين — ليسا شطري جملةٍ واحدة"
    if a.get("page") is None or b.get("page") != a["page"] + 1:
        return f"موضعا الزوج في الصفحتين {a.get('page')} و{b.get('page')} — والزوجُ صفحتان متتاليتان بالترتيب"
    cache = {} if cache is None else cache
    source_id = a["source_id"]
    if source_id not in cache:
        cache[source_id] = load_store(source_id, store)
    segs = cache[source_id]
    body = [s for s in segs if s.get("origin", "author") == "author" and s.get("path", [])[:1] == a["path"][:1]
            and s.get("vol") == a.get("vol")]
    first = [s for s in body if s.get("page") == a["page"]]
    second = [s for s in body if s.get("page") == b["page"]]
    if not first or not second:
        return "لا متنَ للمؤلف في إحدى صفحتي الزوج"
    tail, head = normalize(first[-1]["text"]), normalize(second[0]["text"])
    na, nb = normalize(a["excerpt"]), normalize(b["excerpt"])
    at = tail.rfind(na)
    if at < 0 or len(tail) - (at + len(na)) > PAIR_EDGE:
        return f"الموضعُ الأوّل ليس في آخر متن ص{a['page']} (‏{PAIR_EDGE} حرفاً من الحدّ) — ليس شطرَ جملةٍ تعبر الحدّ"
    bt = head.find(nb)
    if bt < 0 or bt > PAIR_EDGE:
        return f"الموضعُ الثاني ليس في أوّل متن ص{b['page']} (‏{PAIR_EDGE} حرفاً من الحدّ) — ليس تمامَ الجملة"
    return None


def pair_guard(c: Corpus, store: Path = STORE) -> list[str]:
    """كلُّ دعوى حيّةٍ بأكثر من موضع (غيرُ التعاضد) زوجُ حدٍّ صحيح — وإلا فهي انتقاءٌ من موضعين."""
    cache: dict = {}
    return [f"{k['id']}: {why}" for k in c.of("Claim") if k.get("status") != "retired"
            and (why := pair_problem(c, k, store, cache))]


def guard(c: Corpus, store: Path = STORE) -> list[str]:
    errors: list[str] = []
    ok = verified_loci(c, store)
    errors += pair_guard(c, store)
    live = live_loci(c)
    # ⛔ دعوى حيّة مقتطفُها من غير متن المؤلف (حاشيةٌ أو كتابٌ آخر في الصفحة) خطأٌ هنا — لا يُعفى منه إلا
    #    موضعٌ كلُّ دعاواه متقاعدة (D-014؛ انظر `live_loci` و`retag`)
    errors += [f"{lid}: {why}" for lid, why in ok.items() if why and lid in live]
    ranks = {}
    for q in c.of("Qawl"):
        r = compute_rank(c, q, ok)
        ranks[q["id"]] = r
        # ⛔ ولا استثناء لـR4: كان إعلانُها يُعفي القولَ من المقارنة كلّها، فيُشحن قولٌ بلا موضعٍ
        # متحقَّق بأعلى رتبةٍ في النظام. و«مراجعة جهة علمية» لم يأتِ مُصدِرُها بعد (TRUST_MODEL).
        if RANKS.index(q["trust"]) > RANKS.index(r):
            errors.append(f"{q['id']}: الرتبة المعلنة {q['trust']} أعلى من المستحقة {r}")
    # حارس سلامة النص: لا حروف لاتينية داخل نص عربي (فساد توليد كشفه تدقيق 2026-09-19)
    for t in c.of("Text"):
        if t["lang"] == "ar" and re.search(r"[A-Za-z]", t["body"]):
            errors.append(f"{t['id']}: حروف لاتينية داخل نص عربي")
    # حارس الرتبة: ألفاظ الترجيح في نصوص العرض لا تكون إلا لقول R3+
    for t in c.of("Text"):
        if any(w in normalize(t["body"]) for w in TARJIH_WORDS):
            owner = t["owner_ref"]
            if not (owner.startswith("qawl:") and ranks.get(owner) == "R3+"):
                errors.append(f"{t['id']}: لفظ ترجيح في نص لا يملكه قول R3+ (INV-03)")
    errors += consistency(c)
    # حرّاسُ طبقة ترجيحات العلماء (MT.1 · D-135): `other` ≤ R2، ولا دعوى اختيارٍ في claims القول، والمعاصرون بالقائمة
    from .ulama import guard as ulama_guard
    errors += ulama_guard(c)
    return errors


def reindex(base: Path | None = None, store: Path = STORE) -> dict:
    """
    يكتب **الرتبة المحسوبة** لكل قول في ملفّه (لا يعلنها أحد بيده: `compute_rank` وحده يحكم، D-025).
    يُشغَّل بعد كل تغيّرٍ في المواضع أو الأدوار أو الحسم البشريّ.
    """
    from .claims import ROOT, load
    root = base or ROOT / "claims"
    c = load(root)
    if c.errors:
        raise SystemExit("✗ مدوّنة معطوبة، لا تُعاد الرتب قبل إصلاحها:\n" + "\n".join(c.errors[:10]))
    ok = verified_loci(c, store)
    wanted = {q["id"]: compute_rank(c, q, ok) for q in c.of("Qawl")}
    changed: dict[str, int] = {}
    for f in sorted(root.rglob("*.jsonl")):
        rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
        touched = 0
        for r in rows:
            if r.get("entity") == "Qawl" and r.get("id") in wanted and r.get("trust") != wanted[r["id"]]:
                r["trust"] = wanted[r["id"]]
                touched += 1
        if touched:
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
            changed[f.name] = touched
    counts: dict[str, int] = {}
    for r in wanted.values():
        counts[r] = counts.get(r, 0) + 1
    print(f"✓ أُعيد احتساب الرتب: {counts} — وتغيّر {sum(changed.values())} قولاً في {len(changed)} ملفاً")
    return counts


def main() -> int:
    """
    `python -m fiqhlab_factory.trust` — حرّاس الثقة على المدوّنة كلها (INV-01/INV-03/INV-09).
    (‏كانت لا تجري إلا داخل بناء حزمةٍ حقيقية، وهو مسارٌ محجوبٌ اليوم بأقوال R0، فبقيت مواضعُ
    الباب بلا فحصٍ يوميّ — والحارس الذي لا يجري ليس حارساً.)
    """
    from .claims import ROOT, load
    from .retag import shape_errors
    from .repaginate import check as repaginate_check
    from .repath import check as repath_check
    from .sharh_store import check as sharh_check
    from .hashiya import check as hashiya_check
    from .readings import check as readings_check
    c = load(ROOT / "claims")
    # وحارسُ شكل المخزن: صفحةُ كتابين لم يُفصل أسفلُها، أو صفحةٌ في مواصفة `retag` عاد شرحُها متناً (D-014)
    # ومخزنُ «الشرح الكبير» المشتقّ يساوي اشتقاقَه من مخزن المغني وقرارات الوسم (D-148)
    # وترقيمُ الأوراق التي كرّرها المسحُ (D-154): لا ترجع صفحةٌ مصحَّحةٌ إلى رقم الإزاحة في المخزن ولا في المواضع
    # ومصدرُ الموضع المكمِّل في صفحتيه المأذونتين وحدهما (D-157)
    # ومساراتُ المخزن ومواضعه بلا تتمّةِ قوسٍ مقروءةٍ عنواناً (`ingest.continues_quote`، 2026-10-23)
    # ومخزنُ «حاشية العدوي» المشتقّ، ولا دعوى حيّة على حاشيته منسوبةً إلى الخرشي (D-271)
    # وتصحيحاتُ القراءة المؤكَّدة لا ترجع إلى المخزن، ولا دعوى حيّة على لفظها الخاطئ (D-271)
    errors = (c.errors + guard(c) + shape_errors() + sharh_check() + repaginate_check() + supp_check(c)
              + repath_check() + hashiya_check() + readings_check())
    for e in errors[:40]:
        print(f"✗ {e}")
    if not errors:
        print(f"✓ حراس الثقة: {len(c.of('Locus'))} موضعاً متحقَّقاً، والرتب لا تتجاوز المستحقّ، والأحكام متّسقة")
    return 1 if errors else 0


def shippable_excerpt(c: Corpus, locus: dict) -> bool:
    """INV-09: لا يُشحن مقتطف مصدر رخصته لا تسمح."""
    src = c.entities.get(locus["source_id"])
    return bool(src and src["shippable_text"])


if __name__ == "__main__":
    import sys

    if "--reindex" in sys.argv:
        reindex()
        sys.exit(0)
    if "--literal" in sys.argv:   # ردُّ المقتطفات المطبَّعة إلى نصّها الحرفيّ (حتميّ)
        literalize()
        sys.exit(0)
    sys.exit(main())
