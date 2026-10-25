#!/usr/bin/env python3
"""جردٌ حتميٌّ لعيوب حزمة الصلاة المنهجيّة (2026-10-25) — سكربتٌ يقرأ الملفّات ولا نموذجَ لغويّاً فيه.

تشغيل (من جذر المستودع):
    python3 qa/adjudication/salah_data_audit_2026_10_25.py [--json out.json] [--md out.md]

يقرأ `claims/salah/*.jsonl` و`qa/review_queue.jsonl` و`qa/curation_salah.jsonl`، ويستعمل حرّاسَ المصنع القائمة
(‏`trust.GENERIC_HOLDER` · `lint_claims.question_class/allowed_hukms/split_holder/attest` · `claims.expr_vars`)
كي يكون الجردُ بمسطرة الحرّاس نفسها لا بمسطرةٍ موازية. المخرج: عدٌّ وأمثلةٌ بمعرّفاتها لكلّ عيب.
"""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "factory"))

from fiqhlab_factory.arabic import normalize  # noqa: E402
from fiqhlab_factory.claims import expr_vars, load  # noqa: E402
from fiqhlab_factory.lint_claims import (  # noqa: E402
    allowed_hukms, attest, question_class, question_kind, split_holder)
from fiqhlab_factory.trust import GENERIC_HOLDER  # noqa: E402

PACK = "salah"
CLAIMS = ROOT / "claims" / PACK
QUEUE = ROOT / "qa" / "review_queue.jsonl"
CURATION = ROOT / "qa" / "curation_salah.jsonl"

# ── إمامُ كلّ مذهبٍ وما يُقبل حاملاً له (مطبَّع): اسمُ الإمام، أو «أصحابه/مذهبه»، أو اسمُ المذهب ──
IMAM = {
    "hanafi": ("ابو حنيفه", "ابي حنيفه", "الحنفيه", "الحنفية"),
    "maliki": ("مالك", "المالكيه"),
    "shafii": ("الشافعي", "الشافعيه"),
    "hanbali": ("احمد", "الحنابله", "ابن حنبل"),
    "zahiri": ("داود", "داوود", "اهل الظاهر", "الظاهريه", "الظاهري"),
}
IMAM_AR = {"hanafi": "أبو حنيفة", "maliki": "مالك", "shafii": "الشافعي", "hanbali": "أحمد", "zahiri": "داود/أهل الظاهر"}
# ألفاظُ الحكم في المقتطف لكلّ رمز (مطبَّعة) — للعيب ٥ («لا يذكر الحكم»)
# جذوعُ ألفاظ الحكم في المقتطف لكلّ رمز (مطبَّعة، مطابقةُ جذعٍ لا كلمة — كاشفٌ إشاريّ للعيب ٥ «لا يذكر الحكم»)
HUKM_STEMS = {
    "WAJIB": r"وجب|واجب|يجب|تجب|وجوب|فرض|فريض|لازم|يلزم|تلزم|لزوم|فرائض",
    "MANDUB": r"ستحب|سنه|سنن|مسنون|ندب|مندوب|ستحسن|احب|افضل|فضيل|حسن",
    "MUBAH": r"مباح|يباح|اباح|رخص|لا باس|حل |حلال|يحل",
    "MAKRUH": r"كره|كراه|مكروه",
    "HARAM": r"حرام|حرم|تحريم|لا يجوز|لا تجوز|لا يحل|نهي",
    "SAHIH": r"صح|صحيح|جزئ|جزي|جزا|جاز|جائز|جواز|يجوز|تجوز|جيز|مجز|يعتد|يحتسب",
    "BATIL": r"بطل|باطل|فسد|فاسد|لا تصح|لا يصح|لا تجز|لا يجز|اعاد|يعيد|تعيد|عيد|ستانف|لا تعتد|لا يعتد|لا يحتسب|لا تحتسب",
    "FASID": r"بطل|باطل|فسد|فاسد|لا تصح|لا يصح|لا تجز|لا يجز|اعاد|يعيد|تعيد|عيد|ستانف",
    "JAIZ": r"جوز|جيز|جواز|جائز|جاز|يصح|تصح|صحيح|جزئ|جزي|جزا|مباح|يباح|اباح|رخص|لا باس|يحل|حلال|ليس بواجب|لا يجب|غير واجب|لا يلزم|ليس عليه|لا شيء|لا اعاد|سعه|يسع|لا يضر|ليس عليه",
    "LA_YAJUZ": r"لا يجوز|لا تجوز|لا يجيز|لا تجيز|لا يجز|لا تجز|لم يجز|لم تجز|لا يصح|لا تصح|لا يحل|منع|يمنع|ممنوع|حرام|حرم|تحريم|بطل|باطل|فسد|فاسد|اعاد|يعيد|تعيد|ليس له|لا يحتسب|لا يعتد|نهي|لا يجوز|لا يصلي|لا يسجد|لا يقصر|لا يجمع|لا يمسح|لا تصلي|رد|يرد|ترد|لا يقضي|لا يرفع|لا يقنت|لا يجهر|لا يقرا|لا يقرء",
    "THABIT": r"ثبت|ثابت|نقض|ناقض|وجب|واجب|يجب|لزم|سقط|قضاء|يقضي|قضي|يصح|تصح|صح|جزئ|جزي|جزا|يجوز|تجوز|جائز|جاز|فرض|سنه|ستحب|يدرك|ادرك|درك|قصر|جمع|ينوب|تنوب|سجود|يسجد|اعاد|يعيد|وضوء|توضا|نيه|ينوي|يكفي|كفي|كفاه|رفع|يرفع|جهر|قنت|قنوت|نجس|طاهر|طهر|تيمم|يصلي|صلي|يحنث|قرا|قراء|يقرء|غسل|يغسل|مسح|يمسح|بطل|يبطل|فسد|مرات|ثلاث|اربع|يسلم|تسليم|يكبر|تكبير|يجلس|جلوس|يقوم|قيام|حكمه|مثل|كذلك|عليه|له",
    "MUNTAFI": r"(?:^|\s)(?:لا|لم|لن|ليس|ليست|غير|لا)\s|سقط|يسقط|تسقط|ساقط|مرفوع|رفع عنه|ليس|غير|معفو|لا شيء|لم |بغير|دون|بلا",
    "SHART": r"شرط|شروط|شترط|لا بد|لا تصح الا|لا يصح الا|لا تجز|لا يجز|واجب|يجب|وجوب|فرض|لازم|يلزم|حتي|الا|لا تجوز الا|لا يجوز الا|لا تجزي|من شرط",
    "SABAB": r"سبب|وجب|يوجب|توجب|موجب|نقض|ناقض|ينتقض|تنتقض|اوجب",
    "MANI": r"منع|مانع|يمنع|حرم|بطل|يبطل|فسد|يفسد|لا تصح|لا يصح|لا تجوز|لا يجوز|لا يجزي|يفطر|ينقض|نقض",
}
SPEAKER_CUE = re.compile(r"(?:^|\s)(?:[وف]?قال|[وف]?قالت|[وف]?ذهب|[وف]?مذهب|[وف]?راي|[وف]?اختار|[وف]?روي عن|[وف]?عن|[وف]?يري|[وف]?يقول|به قال|[وف]?قول)\s+(\S+(?:\s+\S+)?)")
KNOWN_NAMES = ("مالك", "الشافعي", "ابو حنيفه", "ابي حنيفه", "احمد", "داود", "الثوري", "ابو ثور", "ابي ثور", "الطبري", "الاوزاعي",
               "ابن القاسم", "ابو يوسف", "ابي يوسف", "محمد بن الحسن", "زفر", "اسحاق", "عطاء", "ابن عباس", "ابن عمر", "ابن مسعود",
               "عمر بن الخطاب", "علي بن ابي طالب", "عثمان", "ابن حزم", "الليث", "ابو عبيد", "ابي عبيد", "ابن ابي ليلي", "الحسن", "ابن سيرين", "سعيد بن المسيب",
               "الزهري", "ابن شهاب", "ربيعه", "ابن المسيب", "عكرمه", "طاوس", "مجاهد", "النخعي", "الشعبي", "قتاده", "الكوفيون", "الكوفيين",
               "اهل الظاهر", "اهل المدينه", "اهل العراق", "اهل الحجاز", "المدنيون", "البصريون", "ابن الماجشون", "اشهب", "ابن وهب",
               "ابن حبيب", "سحنون", "ابن المواز", "المغيره", "ابن نافع", "مطرف", "ابن عبد الحكم", "الابهري", "ابن بكير", "ابن الجهم")
RANK_WORDS = {"riwaya": ("روايه", "الروايه", "روايتان", "روايتين", "الروايتين", "الروايات", "روايات", "روايتا"),
              "wajh": ("وجه", "الوجه", "وجهان", "وجهين", "الوجهين", "الوجهان", "اوجه", "الاوجه"),
              "qawl": ("قول", "القول", "قولان", "قولين", "القولين", "القولان", "قوليه", "قولي", "قوله", "اقوال", "الاقوال", "اقاويل", "الاقاويل")}
RANK_AR = {"riwaya": "رواية", "wajh": "وجه", "qawl": "قول"}
PIECE_RE = re.compile(r"^masala:salah\.(?P<piece>[a-z]+\d+[a-z]*)\.(?P<key>.+)$")
PIECE_NUM = re.compile(r"^b(\d+)([a-z]+)$")


def rows_of(folder: Path) -> list[dict]:
    out = []
    for f in sorted(folder.glob("*.jsonl")):
        for n, ln in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if ln.strip():
                r = json.loads(ln)
                r["_file"] = f.name
                out.append(r)
    return out


def jl(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()] if path.exists() else []


def words(s: str) -> int:
    return len(normalize(s).split())


def clip(s: str, n: int = 160) -> str:
    s = re.sub(r"\s+", " ", s or "").strip()
    return s if len(s) <= n else s[:n] + "…"


def main(argv: list[str]) -> int:
    rows = rows_of(CLAIMS)
    by_type: dict[str, list[dict]] = collections.defaultdict(list)
    for r in rows:
        by_type[r["entity"]].append(r)
    ent = {r["id"]: r for r in rows if r.get("id")}
    masail = by_type["Masala"]
    qawls = by_type["Qawl"]
    claims = by_type["Claim"]
    loci = by_type["Locus"]
    variables = by_type["Variable"]
    texts = by_type["Text"]
    tables = by_type["DecisionTable"]
    ababs = by_type["Sabab"]
    ar = {t["key"]: t["body"] for t in texts if t.get("lang") == "ar"}
    text_keys_ar = set(ar)
    texts_by_key_lang = {(t["key"], t["lang"]) for t in texts}
    masala_of_qawl = {q["id"]: q["masala_id"] for q in qawls}
    claims_of_qawl = {q["id"]: [ent[k] for k in q.get("claims", []) if k in ent] for q in qawls}

    def live(q: dict) -> bool:
        ks = claims_of_qawl[q["id"]]
        return not ks or any(k.get("status") != "retired" for k in ks)

    def first_excerpt(q: dict) -> tuple[str, dict | None, dict | None]:
        for k in claims_of_qawl[q["id"]]:
            if k.get("status") == "retired":
                continue
            for li in k.get("locus_ids", []):
                if li in ent:
                    return ent[li]["excerpt"], ent[li], k
        return "", None, None

    def piece(mid: str) -> str:
        m = PIECE_RE.match(mid)
        return m.group("piece") if m else ""

    live_qawls = [q for q in qawls if live(q)]
    active_masail = [m for m in masail if m.get("status") != "retired"]
    report: dict = {"pack": PACK, "counts": {k: len(v) for k, v in by_type.items()},
                    "live_qawls": len(live_qawls), "active_masail": len(active_masail)}

    # ═══════════════ ١. نسبُ المذاهب: الحامل ليس الإمامَ ولا أصحابَه ═══════════════
    d1_hard, d1_compound, d1_empty = [], [], []
    for q in live_qawls:
        md = q["madhhab"]
        if md not in IMAM:
            continue
        h = q.get("holder", "")
        nh = normalize(h)
        ex, loc, _ = first_excerpt(q)
        item = {"qawl": q["id"], "madhhab": md, "holder": h, "hukm": q["ruling"]["hukm"], "trust": q["trust"],
                "page": (loc or {}).get("page"), "excerpt": clip(ex)}
        if not h:
            d1_empty.append(item)
            continue
        names_ok = any(n in nh for n in IMAM[md])
        if not names_ok:
            d1_hard.append(item)
            continue
        # الإمامُ مذكورٌ لكنّ الحاملَ جماعةٌ تضمّ غيرَه («أبو حنيفة والثوري» · «أكثر الفقهاء ومالك» · «أحمد وعطاء وجماعة»)
        parts = split_holder(re.sub(r"\([^)]*\)", " ", h))
        own = ("اصحاب", "اصحابه", "مذهب", "روايه", "قول", "الروايتين", "قوليه", "المشهور", "الموطا", "ثانيه", "ثالثه", "الاولي", "الثاني", "اشهر", "بحد")
        others = [p for p in parts if not any(n in normalize(p) for n in IMAM[md]) and not any(o in normalize(p) for o in own)]
        if others:
            d1_compound.append(dict(item, others=others))
    report["d1"] = {"hard": d1_hard, "compound": d1_compound, "empty_holder": d1_empty}

    # ═══════════════ ٢. الحاملُ العامّ أو الفارغ في other ═══════════════
    other = [q for q in live_qawls if q["madhhab"] == "other"]
    dist = collections.Counter()
    generic, empty_named, empty_all = [], [], []
    for q in other:
        h = q.get("holder", "")
        nh = normalize(h)
        ex, loc, _ = first_excerpt(q)
        if not h:
            kind = "empty"
        elif GENERIC_HOLDER.match(nh):
            kind = "generic"
        elif re.search(r"(?:^|\s)(?:الجمهور|جمهور|العلماء|الفقهاء|اكثر|كثير|اجماع|اتفاق|اتفق|اجمع|المسلمون|قيل|فقهاء الامصار|اهل العلم|السلف)(?:\s|$)", nh):
            kind = "collective"
        else:
            kind = "named"
        dist[kind] += 1
        item = {"qawl": q["id"], "holder": h, "hukm": q["ruling"]["hukm"], "trust": q["trust"],
                "page": (loc or {}).get("page"), "excerpt": clip(ex)}
        if kind == "generic":
            generic.append(item)
        if kind == "empty":
            nex = normalize(ex)
            named = [n for n in KNOWN_NAMES if re.search(rf"(?<![\w]){re.escape(n)}(?![\w])", nex)]
            cue = SPEAKER_CUE.search(nex)
            if named or cue:
                empty_named.append(dict(item, names=named, cue=cue.group(0) if cue else None))
            empty_all.append(item)
    # ومن الحاملين العامّين: مقتطفٌ يسمّي قائلاً بعينه (فالحاملُ العامّ إخفاءٌ لاسمٍ في النصّ)
    generic_named = []
    for it in generic:
        nex = normalize(it["excerpt"])
        named = [n for n in KNOWN_NAMES if re.search(rf"(?<![\w]){re.escape(n)}(?![\w])", nex)]
        if named:
            generic_named.append(dict(it, names=named))
    report["d2"] = {"dist": dict(dist), "holders": collections.Counter(q.get("holder", "") for q in other).most_common(25),
                    "generic": generic, "generic_named": generic_named, "empty": empty_all, "empty_named": empty_named}

    # ═══════════════ ٣. المتغيّرات: بلا قيم · قيمٌ بلا نصوص · معلَنةٌ لا تُقرأ · شرطٌ يقرأ متغيّرَ غيرِها ═══════════════
    var_ids = {v["id"] for v in variables}
    declared: dict[str, set[str]] = collections.defaultdict(set)   # var ← المسائل المعلِنة
    for m in masail:
        for v in m.get("variables", []):
            declared[v].add(m["id"])
    read_by: dict[str, set[str]] = collections.defaultdict(set)    # var ← الأقوال/الجداول القارئة
    stray = []
    for q in qawls:
        vs = expr_vars(q["ruling"].get("conditions") or {"const": True})
        m = ent.get(q["masala_id"]) or {}
        for v in vs:
            read_by[v].add(q["id"])
        s = vs - set(m.get("variables", []))
        if s and live(q):
            stray.append({"qawl": q["id"], "stray": sorted(s)})
    for tb in tables:
        m = ent.get(tb["masala_id"]) or {}
        for row in tb["rows"]:
            vs = expr_vars(row["when"])
            for v in vs:
                read_by[v].add(f"table:{tb['masala_id']}@{tb['source_scope']}")
            s = vs - set(m.get("variables", []))
            if s:
                stray.append({"table": f"table:{tb['masala_id']}@{tb['source_scope']}", "stray": sorted(s)})
    enum_no_values = [{"var": v["id"], "type": v["type"], "masail": sorted(declared.get(v["id"], []))}
                      for v in variables if v["type"] in ("enum", "set") and not v.get("values")]
    no_name_ar = [{"var": v["id"], "name_key": v["name_key"]} for v in variables if v["name_key"] not in text_keys_ar]
    no_name_en = [{"var": v["id"], "name_key": v["name_key"]} for v in variables if (v["name_key"], "en") not in texts_by_key_lang]
    values_no_text = []
    for v in variables:
        for val in v.get("values") or []:
            key = f"{v['name_key']}.value.{val}"
            missing = [lg for lg in ("ar", "en") if (key, lg) not in texts_by_key_lang]
            if missing:
                values_no_text.append({"var": v["id"], "value": val, "missing": missing})
    unread = []
    for v in variables:
        if v["id"] not in read_by:
            unread.append({"var": v["id"], "name": ar.get(v["name_key"], ""), "type": v["type"], "role": v.get("role"),
                           "masail": sorted(declared.get(v["id"], []))})
    undeclared = [{"var": v["id"]} for v in variables if v["id"] not in declared]
    # متغيّرٌ تُعلنه مسألتان (مفتاحٌ مشترك في القطعة — `split_var`)
    shared = [{"var": v, "masail": sorted(ms)} for v, ms in declared.items() if len(ms) > 1]
    # متغيّرٌ مُعلَن في مسألةٍ وتقرؤه شروطُ مسألةٍ أخرى (مع إعلانٍ أو بدونه)
    cross = []
    for v, readers in read_by.items():
        for r in readers:
            mid = masala_of_qawl.get(r) if r.startswith("qawl:") else r[len("table:"):].split("@")[0]
            if v in declared and mid not in declared[v]:
                cross.append({"var": v, "reader": r, "declared_in": sorted(declared[v])})
    # وأقوالٌ حيّة كلُّ شروطها `const: true` في مسألةٍ لها متغيّرات (المتغيّرُ معلَنٌ ولا يفرّق قولاً)
    masala_vars_unused = []
    for m in active_masail:
        if not m.get("variables"):
            continue
        qs = [q for q in live_qawls if q["masala_id"] == m["id"]]
        used = set().union(*(expr_vars(q["ruling"]["conditions"]) for q in qs)) if qs else set()
        dead = [v for v in m["variables"] if v not in used]
        if dead:
            masala_vars_unused.append({"masala": m["id"], "title": ar.get(m["title_key"], ""), "unused": dead,
                                       "n_qawls": len(qs)})
    queue = jl(QUEUE)
    q_salah = [r for r in queue if "salah" in json.dumps(r, ensure_ascii=False)]
    q_stray = [r for r in q_salah if r.get("why") == "شرط يقرأ متغيّراً ليس من المسألة"]
    stray_var_ids = {v for r in q_stray for v in (r.get("stray_vars") or [])}
    report["stray_vars_exist"] = {"n": len(stray_var_ids), "exist_as_entity": sum(1 for v in stray_var_ids if v in var_ids),
                                  "declared_somewhere": sum(1 for v in stray_var_ids if v in declared)}
    q_stray_masail = collections.Counter(r["qawl"].rsplit(".", 1)[0].replace("qawl:", "masala:", 1) for r in q_stray)
    report["q_stray_masail"] = len(q_stray_masail)
    q_noname = [r for r in q_salah if r.get("why") == "متغيّر بلا اسم (INV-11)"]
    report["d3"] = {"enum_no_values": enum_no_values, "no_name_ar": no_name_ar, "no_name_en": no_name_en,
                    "values_no_text": values_no_text, "unread": unread, "undeclared": undeclared, "shared": shared,
                    "cross": cross, "stray_in_claims": stray, "masala_vars_unused": masala_vars_unused,
                    "queue_stray": len(q_stray), "queue_noname": len(q_noname),
                    "queue_stray_examples": [{"qawl": r["qawl"], "stray": r.get("stray_vars"), "masala_vars": r.get("masala_vars"),
                                              "holder": (r.get("draft") or {}).get("holder"), "hukm": (r.get("draft") or {}).get("hukm"),
                                              "excerpt": clip((r.get("draft") or {}).get("excerpt", ""))} for r in q_stray[:6]],
                    "queue_stray_empty_masala_vars": sum(1 for r in q_stray if not r.get("masala_vars")),
                    "queue_stray_by_madhhab": dict(collections.Counter((r.get("draft") or {}).get("madhhab") for r in q_stray))}

    # ═══════════════ ٤. مسائلُ بلا أقوالٍ حيّة · بقولٍ واحد · عنوانُها = سؤالُها ═══════════════
    no_live, single, title_eq_q, no_question = [], [], [], []
    for m in active_masail:
        qs = [q for q in live_qawls if q["masala_id"] == m["id"]]
        title, qtext = ar.get(m["title_key"], ""), ar.get(m.get("question_key", ""), "")
        item = {"masala": m["id"], "title": title, "question": qtext, "tags": m.get("tags", [])}
        if not qs:
            no_live.append(dict(item, all_qawls=[q["id"] for q in qawls if q["masala_id"] == m["id"]],
                                queued_drafts=q_stray_masail.get(m["id"], 0),
                                queued_other=sum(1 for r in q_salah if r.get("why") != "شرط يقرأ متغيّراً ليس من المسألة"
                                                 and (r.get("qawl", "") or "").startswith(m["id"].replace("masala:", "qawl:", 1) + "."))))
        elif len(qs) == 1:
            q = qs[0]
            ex, loc, _ = first_excerpt(q)
            single.append(dict(item, qawl=q["id"], madhhab=q["madhhab"], holder=q.get("holder", ""), hukm=q["ruling"]["hukm"],
                               trust=q["trust"], page=(loc or {}).get("page"), excerpt=clip(ex),
                               r0_siblings=[x["id"] for x in qawls if x["masala_id"] == m["id"] and not live(x)]))
        if not m.get("question_key"):
            no_question.append(item)
        elif normalize(title).rstrip("؟?") == normalize(qtext).rstrip("؟?"):
            title_eq_q.append(item)
    # وعنوانٌ مطابقٌ بعد حذف «هل» وعلامة الاستفهام (تطابقٌ شبهُ حرفيّ)
    title_like_q = []
    for m in active_masail:
        t, qt = normalize(ar.get(m["title_key"], "")), normalize(ar.get(m.get("question_key", ""), ""))
        if t and qt and t != qt.rstrip("؟?") and re.sub(r"^هل\s+", "", qt).rstrip("؟? ").strip() == t.rstrip("؟? ").strip():
            title_like_q.append({"masala": m["id"], "title": ar.get(m["title_key"]), "question": qt})
    report["d4"] = {"no_live_with_drafts": sum(1 for x in no_live if x["queued_drafts"]),
                    "no_live_zero_qawls": sum(1 for x in no_live if not x["all_qawls"]),
                    "no_live": no_live, "single": single, "title_eq_question": title_eq_q, "title_like_question": title_like_q,
                    "no_question": no_question,
                    "single_by_madhhab": dict(collections.Counter(s["madhhab"] for s in single)),
                    "single_collective": [s for s in single if s["madhhab"] == "other" and re.search(
                        r"اجماع|اتفق|اتفاق|اجمع|الجمهور|جمهور|العلماء|الفقهاء|المسلمون|لا خلاف|لا اعلم", normalize(s["holder"]))]}

    # ═══════════════ ٥. المقتطفات: الطول · لا يذكر الحامل ولا الحكم ═══════════════
    short, long_, no_holder, no_hukm, neither = [], [], [], [], []
    live_loci_ids = {li for q in live_qawls for k in claims_of_qawl[q["id"]] if k.get("status") != "retired" for li in k.get("locus_ids", [])}
    for loc in loci:
        if loc["id"] not in live_loci_ids:
            continue
        n = words(loc["excerpt"])
        if n < 6:
            short.append({"locus": loc["id"], "page": loc.get("page"), "words": n, "excerpt": loc["excerpt"]})
        if n > 40:
            long_.append({"locus": loc["id"], "page": loc.get("page"), "words": n, "excerpt": clip(loc["excerpt"], 120)})
    for q in live_qawls:
        ex, loc, k = first_excerpt(q)
        if not ex:
            continue
        nex = normalize(ex)
        h = q.get("holder", "")
        hukm = q["ruling"]["hukm"]
        if q["madhhab"] in IMAM:
            names = list(IMAM[q["madhhab"]]) + [normalize(p) for p in split_holder(h)] if h else list(IMAM[q["madhhab"]])
        else:
            names = [normalize(p) for p in split_holder(h)] if h else []
        has_holder = (not names) or any(attest(n, ex, fuzzy=True) for n in names if n) or any(
            n in nex for n in names if n)
        if not h and q["madhhab"] == "other":
            has_holder = False   # لا حاملَ أصلاً: لا يُحسب «مذكوراً»
        has_hukm = bool(re.search(HUKM_STEMS.get(hukm, r"(?!x)x"), nex))
        item = {"qawl": q["id"], "madhhab": q["madhhab"], "holder": h, "hukm": hukm, "trust": q["trust"],
                "page": (loc or {}).get("page"), "claim": (k or {}).get("id"), "excerpt": clip(ex)}
        if not has_holder:
            no_holder.append(item)
        if not has_hukm:
            no_hukm.append(item)
        if not has_holder and not has_hukm:
            neither.append(item)
    report["d5"] = {"short": short, "long": long_, "no_holder": no_holder, "no_hukm": no_hukm, "neither": neither,
                    "no_hukm_by_hukm": dict(collections.Counter(x["hukm"] for x in no_hukm)),
                    "no_holder_by_madhhab": dict(collections.Counter(x["madhhab"] for x in no_holder)),
                    "len_hist": dict(collections.Counter(min(words(l["excerpt"]) // 10 * 10, 60) for l in loci if l["id"] in live_loci_ids))}

    # ═══════════════ ٦. رمزٌ خارج صنف السؤال (D-137/D-140) بمسطرة lint_claims نفسها ═══════════════
    c = load(ROOT / "claims")
    from fiqhlab_factory.lint_claims import hukm_class, nonbinary
    hc = hukm_class(c, PACK)
    nb = nonbinary(c, PACK)
    # وصنفٌ إضافيّ لا يحرسه D-137 بعدُ: سؤالُ «هل يجب…» بجوابٍ من غير صنف الوجوب، و«هل يُستحبّ» بجوابٍ غير الندب…
    WUJUB = frozenset({"يجب", "تجب", "يلزم", "تلزم", "يفترض"})
    NADB = frozenset({"يستحب", "تستحب", "يسن", "تسن", "يندب"})
    KARAHA = frozenset({"يكره", "تكره"})
    NAQD = frozenset({"ينقض", "ينتقض", "تنقض", "تنتقض", "ينجس", "تنجس", "يطهر", "تطهر", "يدرك", "تدرك", "يقضي", "تقضي", "يعيد", "تعيد"})
    extra = []
    for mid, rows_ in sorted({q["masala_id"]: None for q in live_qawls}.items()):
        m = ent.get(mid) or {}
        qt = ar.get(m.get("question_key", ""), "")
        cls, verb = question_class(qt)
        if cls:
            continue   # يحرسه D-137
        v = verb
        if v in WUJUB:
            allowed = {"WAJIB", "MANDUB", "MUBAH", "JAIZ", "LA_YAJUZ", "THABIT", "MUNTAFI", "SHART", "HARAM", "MAKRUH"}
            kind = "wujub"
        elif v in NADB:
            allowed = {"MANDUB", "WAJIB", "MUBAH", "JAIZ", "LA_YAJUZ", "MAKRUH", "THABIT", "MUNTAFI", "HARAM"}
            kind = "nadb"
        elif v in KARAHA:
            allowed = {"MAKRUH", "HARAM", "LA_YAJUZ", "JAIZ", "MUBAH", "MANDUB", "THABIT", "MUNTAFI"}
            kind = "karaha"
        elif v in NAQD:
            allowed = {"THABIT", "MUNTAFI", "SABAB", "WAJIB", "LA_YAJUZ", "JAIZ"}
            kind = "thubut"
        else:
            continue
        for q in live_qawls:
            if q["masala_id"] != mid:
                continue
            h = q["ruling"]["hukm"]
            if h not in allowed:
                ex, loc, k = first_excerpt(q)
                extra.append({"qawl": q["id"], "question": qt, "verb": v, "kind": kind, "hukm": h, "holder": q.get("holder", ""),
                              "page": (loc or {}).get("page"), "excerpt": clip(ex)})
    report["d6"] = {"hits": hc["hits"], "census": hc["census"], "nonbinary": nb,
                    "by_rule": dict(collections.Counter(h["rule"] for h in hc["hits"])),
                    "by_verb": [[*k, v] for k, v in collections.Counter((h["verb"], h["hukm"]) for h in hc["hits"]).most_common()],
                    "extra": extra, "extra_by": [[*k, v] for k, v in collections.Counter((e["verb"], e["hukm"]) for e in extra).most_common()],
                    "hukm_dist": dict(collections.Counter(q["ruling"]["hukm"] for q in live_qawls)),
                    "question_verbs": collections.Counter(question_class(ar.get((ent.get(m["id"]) or {}).get("question_key", ""), ""))[1]
                                                          for m in active_masail).most_common(40)}

    # ═══════════════ ٧. أسبابُ الخلاف ═══════════════
    sab_types = collections.Counter(s["type"] for s in ababs)
    sab_masail = {s["masala_id"] for s in ababs}
    sab_status = collections.Counter()
    for s in ababs:
        for k in s["claims"]:
            sab_status[(ent.get(k) or {}).get("status", "?")] += 1
    q_sabab = [r for r in q_salah if "سبب" in r.get("why", "")]
    rej_types = collections.Counter(r.get("type") for r in q_sabab)
    rej_why = collections.Counter()
    rej_examples = []
    for r in q_sabab:
        vw = (r.get("verifier") or {}).get("why") or ""
        for part in re.split(r"\s*;\s*|\s*\|\s*|\n", str(vw)):
            part = part.strip()
            if part:
                rej_why[part[:70]] += 1
        if len(rej_examples) < 6:
            rej_examples.append({"masala": r.get("masala"), "type": r.get("type"), "why": clip(str(vw), 220), "excerpt": clip(r.get("excerpt", ""))})
    # ونصُّ المقتطف ونوعُه: هل يسمّي المقتطفُ السببَ بلفظٍ يناسب نوعه؟ (مسطرة `sabab.suggest_type` الكلميّة)
    from fiqhlab_factory.sabab import suggest_type
    type_mismatch = []
    for s in ababs:
        for k in s["claims"]:
            kk = ent.get(k)
            if not kk or kk.get("status") == "retired":
                continue
            for li in kk.get("locus_ids", []):
                ex = (ent.get(li) or {}).get("excerpt", "")
                sug, cues = suggest_type(ex)
                if sug and sug != s["type"]:
                    type_mismatch.append({"sabab": s["id"], "type": s["type"], "suggested": sug, "cues": cues, "excerpt": clip(ex)})
    report["d7"] = {"types": dict(sab_types), "n": len(ababs), "masail_with_sabab": len(sab_masail), "active_masail": len(active_masail),
                    "claim_status": dict(sab_status), "queue_rejected": len(q_sabab), "rejected_types": dict(rej_types),
                    "rejected_why": rej_why.most_common(12), "rejected_examples": rej_examples, "type_mismatch": type_mismatch,
                    "mismatch_by": [[*k, v] for k, v in collections.Counter((t["type"], t["suggested"]) for t in type_mismatch).most_common()]}

    # ═══════════════ ٨. تكرارُ المسألة في قطعتين متجاورتين ═══════════════
    def tokens(s: str) -> set[str]:
        stop = {"هل", "في", "من", "علي", "عن", "او", "ام", "و", "ما", "حكم", "الصلاه", "صلاه", "ال", "به", "له", "لها", "بها", "ان", "اذا", "لا", "مع", "الي", "بين", "ب", "هو", "هي"}
        return {w for w in normalize(s).replace("؟", " ").split() if w not in stop and len(w) > 1}

    def pnum(p: str) -> tuple[str, int]:
        m = PIECE_NUM.match(p)
        return (m.group(2), int(m.group(1))) if m else ("", -1)

    dup = []
    act = [(m, piece(m["id"]), tokens(ar.get(m["title_key"], "")) | tokens(ar.get(m.get("question_key", ""), "")),
            normalize(ar.get(m["title_key"], ""))) for m in active_masail]
    for i, (m1, p1, t1, n1) in enumerate(act):
        for m2, p2, t2, n2 in act[i + 1:]:
            if not t1 or not t2:
                continue
            k1, k2 = pnum(p1), pnum(p2)
            adjacent = k1[0] == k2[0] and abs(k1[1] - k2[1]) <= 4
            jac = len(t1 & t2) / len(t1 | t2)
            same_title = n1 == n2
            if same_title or (jac >= 0.6 and adjacent) or (jac >= 0.75):
                q1 = [q for q in live_qawls if q["masala_id"] == m1["id"]]
                q2 = [q for q in live_qawls if q["masala_id"] == m2["id"]]
                dup.append({"a": m1["id"], "b": m2["id"], "title_a": ar.get(m1["title_key"]), "title_b": ar.get(m2["title_key"]),
                            "question_a": ar.get(m1.get("question_key", "")), "question_b": ar.get(m2.get("question_key", "")),
                            "jaccard": round(jac, 2), "same_title": same_title, "adjacent": adjacent,
                            "same_piece": p1 == p2, "qawls_a": len(q1), "qawls_b": len(q2),
                            "holders_a": [f"{q['madhhab']}:{q.get('holder', '')}:{q['ruling']['hukm']}" for q in q1],
                            "holders_b": [f"{q['madhhab']}:{q.get('holder', '')}:{q['ruling']['hukm']}" for q in q2]})
    dup.sort(key=lambda d: (-d["jaccard"], d["a"]))
    report["d8"] = {"pairs": dup, "n": len(dup), "same_piece": sum(1 for d in dup if d["same_piece"]),
                    "cross_piece": sum(1 for d in dup if not d["same_piece"])}

    # ═══════════════ ٩. الرتبةُ في المذهب: حاملٌ موصوفٌ «رواية/وجه/قول» ورتبتُه unknown ═══════════════
    rank_cands = []
    for q in live_qawls:
        if q["madhhab"] not in IMAM or q.get("rank_in_madhhab", "unknown") != "unknown":
            continue
        nh = normalize(q.get("holder", ""))
        ex, loc, k = first_excerpt(q)
        nex = normalize(ex)
        for rank, ws in RANK_WORDS.items():
            in_holder = [w for w in ws if re.search(rf"(?<![\w])[وف]?{re.escape(w)}(?![\w])", nh)]
            if not in_holder:
                continue
            in_ex = [w for w in ws if re.search(rf"(?<![\w])[وف]?{re.escape(w)}(?![\w])", nex)]
            rank_cands.append({"qawl": q["id"], "rank": rank, "holder": q.get("holder", ""), "hukm": q["ruling"]["hukm"],
                               "in_holder": in_holder, "in_excerpt": in_ex, "page": (loc or {}).get("page"), "claim": (k or {}).get("id"),
                               "excerpt": ex, "trust": q["trust"]})
    # وتناقضاتٌ كامنة: مذهبٌ واحد في مسألةٍ بحكمين مختلفين (بلا اتّحاد شرطٍ ومصدر — أوسع من `consistency`)
    multi = []
    by_m = collections.defaultdict(list)
    for q in live_qawls:
        if q["madhhab"] in IMAM:
            by_m[(q["masala_id"], q["madhhab"])].append(q)
    for (mid, md), qs in sorted(by_m.items()):
        hs = {q["ruling"]["hukm"] for q in qs}
        if len(hs) > 1:
            multi.append({"masala": mid, "madhhab": md, "qawls": [(q["id"], q.get("holder", ""), q["ruling"]["hukm"], q.get("rank_in_madhhab"),
                                                                     json.dumps(q["ruling"]["conditions"], ensure_ascii=False)) for q in qs]})
    report["d9"] = {"rank_candidates": rank_cands, "applied": jl(CURATION), "multi_hukm": multi,
                    "rank_dist": dict(collections.Counter(q.get("rank_in_madhhab") for q in live_qawls))}

    # ═══════════════ ١٠. ملاحظاتٌ عامّة: statement لاتينيّ · R0 · التوزيع ═══════════════
    latin_statement = [k["id"] for k in claims if k.get("status") != "retired" and re.search(r"^[a-z]+: ", k.get("statement", ""))]
    report["d10"] = {"latin_statement": latin_statement[:10], "latin_statement_n": len(latin_statement),
                     "r0": sum(1 for q in live_qawls if q["trust"] == "R0"),
                     "trust": dict(collections.Counter(q["trust"] for q in live_qawls)),
                     "madhhab": dict(collections.Counter(q["madhhab"] for q in live_qawls)),
                     "queue_by_why": dict(collections.Counter(r.get("why") for r in q_salah)),
                     "pieces": len({r["_file"] for r in rows})}

    out_json = None
    if "--json" in argv:
        out_json = Path(argv[argv.index("--json") + 1])
        out_json.write_text(json.dumps(report, ensure_ascii=False, indent=1, default=list), encoding="utf-8")
    # خلاصةٌ على الشاشة
    print(f"الصلاة: {report['counts']} · أقوالٌ حيّة {len(live_qawls)} · مسائلُ نشطة {len(active_masail)}")
    print(f"١ نسبُ المذاهب: بلا اسم الإمام {len(d1_hard)} · مركّبٌ مع غيره {len(d1_compound)} · حاملٌ فارغ {len(d1_empty)}")
    print(f"٢ other: {dict(dist)} · عامٌّ يسمّي النصُّ قائلَه {len(generic_named)} · فارغٌ يسمّي النصُّ قائلَه {len(empty_named)}")
    print(f"٣ متغيّرات: enum بلا قيم {len(enum_no_values)} · بلا اسم عربي {len(no_name_ar)} · بلا اسم إنجليزي {len(no_name_en)} · قيمٌ بلا نصّ {len(values_no_text)} · "
          f"لا يقرؤها شرط {len(unread)} · غيرُ معلَنة {len(undeclared)} · مشتركة {len(shared)} · عابرة {len(cross)} · شاردة في claims {len(stray)} · "
          f"مسائلُ بمتغيّرٍ لا يفرّق {len(masala_vars_unused)} · طابور شارد {len(q_stray)} (بلا متغيّرات مسألة {report['d3']['queue_stray_empty_masala_vars']}) · طابور بلا اسم {len(q_noname)}")
    print(f"٤ مسائل: بلا قولٍ حيّ {len(no_live)} · بقولٍ واحد {len(single)} (منها إجماع/جمهور {len(report['d4']['single_collective'])}) · "
          f"العنوان=السؤال {len(title_eq_q)} · العنوان≈السؤال {len(title_like_q)} · بلا سؤال {len(no_question)}")
    print(f"٥ مقتطفات: <6 كلمات {len(short)} · >40 كلمة {len(long_)} · لا يذكر الحامل {len(no_holder)} · لا يذكر الحكم {len(no_hukm)} · لا هذا ولا ذاك {len(neither)}")
    print(f"٦ صنف الرمز: D-137/D-140 {len(hc['hits'])} {report['d6']['by_rule']} · غيرُ ثنائيّ {len(nb)} · خارج الصنف الإضافيّ {len(extra)} {report['d6']['extra_by']}")
    print(f"٧ أسباب: {len(ababs)} في {len(sab_masail)} مسألة من {len(active_masail)} · الأنواع {dict(sab_types)} · مرفوض في الطابور {len(q_sabab)} {dict(rej_types)} · نوعٌ يخالف لفظَه {len(type_mismatch)}")
    print(f"٨ مكرّرات: {len(dup)} زوجاً (في القطعة نفسها {report['d8']['same_piece']} · بين قطعتين {report['d8']['cross_piece']})")
    print(f"٩ رتبة: مرشّحون {len(rank_cands)} (في المقتطف {sum(1 for r in rank_cands if r['in_excerpt'])}) · مذهبٌ بحكمين {len(multi)} · مطبَّق {len(report['d9']['applied'])}")
    print(f"١٠ statement لاتينيّ {len(latin_statement)} · R0 {report['d10']['r0']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
