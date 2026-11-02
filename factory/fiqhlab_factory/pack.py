"""بناء الحزمة (.flpack، ARCHITECTURE): manifest.json + graph.jsonl (+ graph.sqlite لأدوات المكتب).

- التطبيق يقرأ graph.jsonl بالمحرك ويتحقق من بصمته في البيان قبل التحميل (M6.1).
- حزمة `dev` تُبنى من المثبّتات (R0) للتطوير وحده؛ وحارس الإصدار يرفض شحن أي حزمة dev (M7).
- الحزمة الحقيقية تُبنى من claims/ وتمرّ على حراس الثقة، ولا تحمل قولاً دون R1 ولا مقتطفاً غير مسموح.
تشغيل: python -m fiqhlab_factory.pack dev
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from .claims import ROOT, Corpus, _refs, check_references, expr_vars, key_of, load
from .camps import CAMP_HELD
from .curate import DROPPED_VAR, HELD
from .compile import compile_corpus
from .edges import guard as edges_guard
from .edges import similar_edges
from .explain import drift_guard, drop_unverified_explanations, explain_ship_guard, is_unformulated, unformulated_guard
from .edges_harvest import unverified_edges
from .sabab import unverified_sabab
from .trust import guard, shippable_excerpt

ENGINE_MIN = 1
PACKS = ROOT / "packs"


def _lines(c: Corpus) -> str:
    out = []
    for k, t in sorted(c.types.items()):
        e = c.entities[k]
        if t == "Locus" and not shippable_excerpt(c, e):
            e = {x: y for x, y in e.items() if x != "excerpt"}  # INV-09
        out.append(json.dumps({"entity": t, **e}, ensure_ascii=False, sort_keys=True))
    return "\n".join(out) + "\n"


CHUNK_LINES = 500   # قطعةٌ لكل خمسمئة سطر: صغيرةٌ تكفي لتحديثٍ رخيص، وكبيرةٌ تكفي فلا تكثر النداءات


def write_chunks(out_dir: Path, body: str) -> list[dict]:
    """يقسّم الرسم إلى قطعٍ ببصماتها. القطع تُركَّب بترتيبها فتعطي graph.jsonl نفسه بايتاً ببايت."""
    chunk_dir = out_dir / "chunks"
    chunk_dir.mkdir(parents=True, exist_ok=True)
    for old in chunk_dir.glob("g.*"):
        old.unlink()
    lines = body.splitlines(keepends=True)
    out = []
    for i in range(0, len(lines), CHUNK_LINES):
        data = "".join(lines[i:i + CHUNK_LINES]).encode("utf-8")
        name = f"g.{i // CHUNK_LINES:03d}"
        (chunk_dir / name).write_bytes(data)
        out.append({"path": f"chunks/{name}", "sha256": hashlib.sha256(data).hexdigest()})
    return out


def add_computed_edges(c: Corpus) -> int:
    """حوافُّ «مسائل مشابهة» تُحسب عند البناء لا تُكتب في المدوّنة (M5.9 · D-051 §٢).

    ولماذا هنا لا في `claims/`؟ لأنها **دالّةٌ في المدوّنة**: تتغيّر بتغيّرها، فكتابتُها مرّةً
    تجعلها تتقادم صامتةً. والحسابُ حتميّ (ترتيبٌ بالمعرّفات وعتباتٌ ثابتة) فلا تتبدّل الحزمةُ
    بلا سبب. ⛔ وما كان موجوداً في المدوّنة بدعواه لا يُمسّ: المحسوبُ يُضاف ولا يُزاحم المحكيّ.
    """
    added = 0
    for e in similar_edges(c):
        raw = {x: y for x, y in e.items() if x != "entity"}
        k = key_of("Edge", raw)
        if k in c.entities:
            continue
        c.entities[k], c.types[k] = raw, "Edge"
        added += 1
    return added


def drop_refuted(c: Corpus) -> int:
    """قولٌ رُدّت دعاواه كلُّها لا بيّنةَ له فلا يُشحن — ويبقى في المدوّنة موسوماً (INV-08).

    ⛔ كان يبقى في R0 أبداً (فالردُّ لا يرفعه، والتحكيمُ لا يعود إليه) فيقفل الحزمةَ قفلاً دائماً
    بقولٍ حُكم ببطلان نسبته. ويُحذف معه صفُّه في جدول القرار، والجدولُ الذي خلا يُحذف.
    """
    refuted = set()
    for q in c.of("Qawl"):
        sts = [c.entities[i].get("status") for i in q.get("claims", []) if i in c.entities]
        if sts and all(st == "retired" for st in sts):
            refuted.add(q["id"])
    if not refuted:
        return 0
    for k in [k for k, t in c.types.items() if t in ("Qawl", "Claim", "DecisionTable")]:
        e = c.entities[k]
        if c.types[k] == "Qawl" and e["id"] in refuted or \
                c.types[k] == "Claim" and e.get("subject_ref") in refuted:
            del c.entities[k], c.types[k]
        elif c.types[k] == "DecisionTable":
            e["rows"] = [r for r in e.get("rows", []) if r.get("qawl_id") not in refuted]
            if not e["rows"]:
                del c.entities[k], c.types[k]
    # ومقتطفاتُ الدعاوى المردودة لا تُشحن: الموضعُ الذي لم تبقَ له دعوى يُحذف معها
    used = {li for cl in c.of("Claim") for li in cl.get("locus_ids", [])}
    for k in [k for k, t in c.types.items() if t == "Locus" and k not in used]:
        del c.entities[k], c.types[k]
    return len(refuted)


def table_guard(c: Corpus) -> list[str]:
    """كلُّ قولٍ يُشحن له صفٌّ في جدول القرار، وإلا ظهر في المرجع وغاب عن المختبر صامتاً.

    (كشفته مراجعةُ 2026-09-29: التحكيمُ لم يكتب الصفوف، والقولُ الثاني في المذهب `.2` لم يُكتب له قطّ.)
    """
    have = {r.get("qawl_id") for t in c.of("DecisionTable") for r in t.get("rows", [])}
    return [f"{q['id']}: قولٌ بلا صفٍّ في جدول القرار" for q in c.of("Qawl")
            if q.get("trust") != "R0" and q["id"] not in have]


def build(pack_id: str, c: Corpus, out_dir: Path, dev: bool, version: int = 1) -> dict:
    if c.errors:
        raise ValueError("\n".join(c.errors))
    add_computed_edges(c)
    drop_refuted(c)
    # MH.4 (D-279): حكمُ كتاب التخريج المقبولُ تحت دليله — بلفظه وجزئه وصفحته، من `qa/takhrij/verdicts.jsonl`
    from .takhrij import attach as takhrij_attach
    takhrij_attach(c)
    if not dev:
        if errs := [e for group in release_checks(pack_id, c).values() for e in group]:
            raise ValueError("\n".join(errs))
    # ⛔ INV-14 (MD.0): لا لفظَ قرآنيٍّ إلا من المرجع المثبَّت البصمة — آخرُ تحويلٍ على نسخة الحزمة، ويسري على dev أيضاً
    from .quran_guard import apply as quran_apply, guard as quran_guard
    quran_apply(c)
    if qerrs := quran_guard(c):
        raise ValueError("\n".join(qerrs))
    out_dir.mkdir(parents=True, exist_ok=True)
    body = _lines(c)
    (out_dir / "graph.jsonl").write_text(body, encoding="utf-8", newline="\n")
    chunks = write_chunks(out_dir, body)
    stats = compile_corpus(c, out_dir / "graph.sqlite")
    khilaf_sha = ship_khilaf_map(pack_id, out_dir) if not dev else None
    # MH.5 (D-284): الفهرسُ العكسيّ «من الحديث إلى مسائله» عبر الحزم — جدولٌ صغيرٌ بجانب الرسم وبصمتُه في البيان
    from .hadith import ship_index as hadith_ship_index
    hadith_sha = hadith_ship_index(pack_id, c, out_dir) if not dev else None
    manifest = {
        "id": pack_id, "version": version, "engine_min": ENGINE_MIN, "dev": dev,
        "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
        "counts": stats["counts"], "trust_histogram": stats["trust_histogram"],
        "sources": sorted(e["id"] for e in c.of("Source")),
        "license_ok": True,  # مقتطفات المصادر غير المسموحة حُذفت أعلاه (INV-09)
        "chunks": chunks,    # التحديث التفاضلي: لا يُنزَّل إلا ما تغيّرت بصمته (M6.1)
        # مسائلُ أُسقط منها قولٌ لم يُصَغ بحكمٍ واحد (وسمُ `unformulated:` يُشحن فيها كما هو): تعرض
        # الواجهةُ فيها «ليس ما هنا حصراً» بدل «الأقوال المدخلة كلها» (INV-12)
        "unformulated": sum(is_unformulated(m) for m in c.of("Masala")),
        # مسائلُ سؤالِ قيمةٍ حُجبت من هذه الحزمة (‏`value_question:held`) — عددُها يُعلَن ولا يُخفى (INV-12)
        "value_question_held": len(c.held),
        # ومسائلُ حُجبت لأنها فقدت معسكراً فيوهم باقيها الاتفاق (‏`camp_lost:held`، D-130 §٤) — يُعلَن ولا يُخفى
        "camp_lost_held": len(c.camp_held),
        # ⛔ الوسمُ الصادق (D-050): من دقّق هذه الحزمة؟ آلةٌ أم إنسانٌ مسمّى؟ يُقرأ من سجلّ
        # التدقيق نفسِه لا يُكتب باليد، ويُعرض للمستخدم في «عن التطبيق» بلا تجميل.
        "audit": audit_tag(pack_id) if not dev else "none",
        **({"khilaf_map": khilaf_sha} if khilaf_sha else {}),
        **({"hadith_index": hadith_sha} if hadith_sha else {}),
        # D-266: إفصاحُ عائلة المستخرج — لا يُكتب حرفٌ منه لحزمةٍ بلا الوسم، فبيانُ حزم Gemini كما كان
        **family_disclosure(pack_id, c),
        # D-274: عددُ أحكام التعداد على نصّ دلائل (الطبعة المطابقة) لا على الصورة — لا يُكتب لحزمةٍ بلاها
        **census_text_disclosure(pack_id, c),
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                                           encoding="utf-8", newline="\n")
    return manifest



# أسماءُ حرّاس الإصدار كما يعرضها `ready` — ومفتاحٌ بلا اسمٍ يُعرض بمفتاحه ولا يُسكت عنه
RELEASE_CHECK_NAMES = {
    "hukm_terms": "رموزُ أحكامٍ بلا مصطلح", "explain_ship": "شروحٌ لا تُشحن",
    "sabab": "أسبابُ خلافٍ بلا محقّق (D-094)", "edges_unverified": "حوافُّ بلا دعوى متحقَّقة (M3.12)",
    "unformulated": "مسائلُ أُسقط منها قولٌ لم يُصَغ وتحمل شرحاً", "drift": "شروحٌ انحرفت عن حقائق مسألتها",
    "value_held": "مسائلُ سؤالِ قيمةٍ محجوبة (D-128)",
    "opinion_var": "مسائلُ متغيّرُها الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ) — تُحجب أو تُعاد صياغتُها",
    "value": "أقوالٌ بلا قيمةٍ في مسألةٍ جوابُها قيمة (P-012 · D-147)",
    "quran": "لفظٌ قرآنيٌّ لا يطابق المرجع (INV-14)",
    "faraid_khilaf_coverage": "جسرُ الخلاف: ربطٌ إلى معرّفٍ غائب أو قولٍ دون R2 (MW.0 · A8)",
    "zakat_khilaf_coverage": "جسرُ أوجه الزكاة: ربطٌ إلى معرّفٍ غائب أو قولٍ دون R2 أو قيمةٍ يخالفها المحرّك (D-226)",
}


def release_checks(pack_id: str, c: Corpus) -> dict[str, list[str]]:
    """
    حرّاسُ الإصدار كلُّها بأسمائها — **مصدرٌ واحدٌ** يستدعيه `build` فيمنع، و`ready` فيعرض.
    كان `ready` ينسخ قائمته بيده فنقص منه حارسُ سؤال القيمة: قال «لا مانع» ثم ردّ البناءُ b62.
    يُسقط الشروحَ غيرَ المحكَّمة أوّلاً (يُعدّل `c`) كما يفعل البناء.
    """
    # ⛔ الشرحُ الذي لم يجتز التحكيمَ الأعمى (`machine`) أو سُحب لا يُشحن (D-120 · INV-12)،
    #    ثم حارسٌ يمنع البناءَ إن بقي منه شيءٌ — فالإسقاطُ والمنعُ طبقتان لا واحدة.
    drop_unverified_explanations(c)
    from .camps import guard as camp_guard
    from .lint_claims import compound_questions_guard, hal_polarity_guard, hukm_class_guard, scope_overreach_guard
    from .lint_claims import condition_values_guard
    from .lint_claims import split_rulings_guard
    from .lint_claims import guard as holder_guard
    from .recast import held
    from .review import QUEUE, _rows
    from .value_questions import guard as opinion_var_guard
    from .value_questions import value_guard
    return {
        "trust": guard(c), "enum_values": enum_value_texts(c), "hukm_terms": hukm_terms(c),
        "edges": edges_guard(c), "tables": table_guard(c), "explain_ship": explain_ship_guard(c),
        "r0": [f"{q['id']}: R0 لا يُشحن" for q in c.of("Qawl") if q["trust"] == "R0"],
        "sabab": unverified_sabab(c),    # ولا سببُ خلافٍ بلا محقّقٍ وافق (D-094)
        "edges_unverified": unverified_edges(c),  # ولا حافّةٌ محكيّةٌ ولا قاعدةٌ بلا دعوى متحقَّقة (M3.12)
        "audit_gate": audit_gate(pack_id, c),
        # ⛔ مسألةٌ أُسقط منها قولٌ لم يُصَغ لا تحمل شرحاً، وكلُّ شرحٍ مشحونٍ يُعاد فحصُه على حقائق مسألته (INV-12)
        "unformulated": unformulated_guard(c), "drift": drift_guard(c),
        # ⛔ ولا قولٌ مقبولٌ كشف مسحٌ خطأه ولم يُحسم بديلُه (‏`recast requeue` ← `finalize`)
        "recast_held": [f"{r['qawl']}: {r['why']} — ينتظر بديلاً محكَّماً (‏recast)" for r in held(pack_id)],
        "value_held": held_guard(c),     # ⛔ ولا مسألةُ سؤالِ قيمةٍ محجوبة (‏`value_question:held`، D-128)
        "opinion_var": opinion_var_guard(c),  # ⛔ ولا متغيّرٌ هو الرأيُ نفسُه (سؤالُ قيمةٍ لم يُصَغ ولم يُحجب)
        "value": value_guard(c),         # ⛔ ولا قولٌ حيٌّ بلا قيمةٍ في مسألةٍ جوابُها قيمة (P-012 · D-147)
        # ⛔ ولا مسألةٌ فقدت معسكراً فبقي فيها حكمٌ واحدٌ مع شذوذٍ أو إجماعٍ ساقطٍ أو مذهبٍ غائب (D-130 §٤)
        "camps": camp_guard(c, _rows(QUEUE)),
        "holder": holder_guard(c),       # D-134 · الإعفاءُ في qa/lint/holder_exempt.jsonl
        "hukm_class": hukm_class_guard(c),   # D-137
        "hal_polarity": hal_polarity_guard(c),  # D-224 · الإعفاءُ في qa/lint/hal_polarity_exempt.jsonl
        "scope_overreach": scope_overreach_guard(c),  # D-230 · الإعفاءُ في qa/lint/scope_overreach_exempt.jsonl
        "condition_values": condition_values_guard(c),  # D-238 · قيمةُ القيد ليست من قيم متغيّره (بلا إعفاء)
        "split": split_rulings_guard(c),     # D-139
        "compound": compound_questions_guard(c),  # D-141
        # ⛔ جسرُ الخلاف (MW.0 · A8): يمنع **الربطَ الكاذب** (معرّفٌ غائب، قولٌ دون R2، مذهبٌ أو مسألةٌ لا تطابق)؛
        #    أمّا الرمزُ غيرُ المربوط فتقريرٌ في `ready` لا مانع ما دامت شاشةُ الحلّال في `dev` (D-041)،
        #    ويصير مانعاً مع MW.7 حين تخرج — «100٪ قبل أيّ عرضٍ خارج dev» (P-015 §ب).
        "faraid_khilaf_coverage": _khilaf_guard(c) if pack_id == "faraid" else [],
        # ⛔ وجسرُ أوجه الزكاة (D-226) كذلك: الربطُ الكاذبُ يمنع، وغيرُ المربوط يحجبه المحرّكُ نفسُه (D-199)
        "zakat_khilaf_coverage": _zakat_khilaf_guard(c) if pack_id == "zakat" else [],
    }


def _khilaf_guard(c: Corpus) -> list[str]:
    from .faraid_khilaf import guard as khilaf_guard
    return khilaf_guard(c)


def _zakat_khilaf_guard(c: Corpus) -> list[str]:
    from .zakat_khilaf import guard as zakat_guard
    return zakat_guard(c)


# جسرُ الخلاف يُشحن في الحزمة نفسها (D-226): الإضافةُ لا تقرأ ملفات، فيقرؤه التطبيقُ أصلاً `<pack>/khilaf_map.jsonl`
#   ويمرّره نصّاً إلى المحرّك (‏`ZakatRabt.parse`)، وبصمتُه في البيان. فما رُبط بعد الحزمة لا يصل إلا ببنائها.
KHILAF_MAP = "khilaf_map.jsonl"


def ship_khilaf_map(pack_id: str, out_dir: Path, claims_dir: Path | None = None) -> str | None:
    """ينسخ `claims/<pack>/khilaf_map.jsonl` إلى الحزمة ويُرجع بصمته؛ وبلا جسرٍ يُزال أيُّ نسخةٍ قديمة."""
    src = (claims_dir or ROOT / "claims") / pack_id / KHILAF_MAP
    dst = out_dir / KHILAF_MAP
    if not src.exists():
        dst.unlink(missing_ok=True)
        return None
    body = src.read_text(encoding="utf-8")
    dst.write_text(body, encoding="utf-8", newline="\n")
    return hashlib.sha256(body.encode("utf-8")).hexdigest()

def enum_value_texts(c: Corpus) -> list[str]:
    """حارسُ INV-11: لا تُشحن قيمةُ متغيّرٍ معدودٍ بلا نصٍّ عربيّ.

    العلّة التي كشفتها المعاينة على المحاكي: شرطُ القول كان يُعرض «قاعدة القسمة: tafdil»،
    لأن المستخرِج كتب مفاتيح القيم اللاتينية بلا نصوصها، والمحرك يتراجع إلى المفتاح نفسه.
    والتراجعُ الصامت لا يُكشف إلا بحارس، فهذا هو: القيمةُ المعروضةُ بلا نصٍّ تمنع الشحن.
    """
    texts = {t["key"] for t in c.of("Text") if t.get("lang") == "ar"}
    errs = []
    for v in c.of("Variable"):
        if v.get("type") != "enum":
            continue
        for val in (v.get("values") or []):
            key = f"{v['name_key']}.value.{val}"
            if key not in texts:
                errs.append(f"{v['id']}: قيمة «{val}» بلا نصٍّ معروض {key} (INV-11)")
    return errs


def hukm_terms(c: Corpus) -> list[str]:
    """حارسُ INV-11 لألفاظ الأحكام: لا يُشحن قولٌ حكمُه بلا مصطلحٍ عربيٍّ وإنجليزيّ في المعجم.

    العلّةُ التي كشفها كاتبُ شروحٍ 2026-09-30: `term:hukm.mani` (ومعه `shart` و`sabab`) لم يكن في
    المدوّنة، فكان «MANI» يُعرض لاتينياً في الواجهة وفي أوراق الحكّام، والحرّاسُ كلُّها خضراء.
    """
    terms = {t["id"]: t for t in c.of("Term")}
    errs = []
    for q in c.of("Qawl"):
        code = str((q.get("ruling") or {}).get("hukm", "")).lower()
        t = terms.get(f"term:hukm.{code}")
        if not t or not t.get("ar") or not t.get("gloss", {}).get("en"):
            errs.append(f"{q['id']}: الحكم «{code}» بلا مصطلحٍ معروضٍ term:hukm.{code} (INV-11)")
    return errs


def _audit_rows(pack_id: str, log: Path | None = None) -> list[dict]:
    path = log or ROOT / "qa" / "audits" / "log.jsonl"
    if not path.exists():
        return []
    rows = [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    # ⛔ الصفُّ المُبطَل (`void`) **يبقى في السجلّ للتاريخ ولا يُعدّ تدقيقاً**: قياسٌ بآلةٍ
    # معطوبةٍ ليس «آخرَ تدقيقٍ لم يجتز» — وإلا قرأه الحارسُ حكماً على المدوّنة وهو حكمٌ على
    # الآلة. ولا يُضعف هذا البوّابةَ: غيابُ تدقيقٍ صالحٍ يحجب الشحنَ كما يحجبه تدقيقٌ فاشل.
    return [r for r in rows if pack_id in (r.get("pack"), r.get("audit")) and not r.get("void")]


def audit_tag(pack_id: str, log: Path | None = None) -> str:
    """`human` · `machine` · `none` — من **آخر** تدقيقٍ مجتاز، لا من أفضله ولا من دعوى.

    ⛔ ولا يُكتب `human` إلا إن دقّق إنسانٌ مسمّى: التدقيقُ الآليّ (MC.7) يسم نفسه `machine`،
    وشاشةُ «عن التطبيق» تقول للمستخدم صراحةً «دُقّق آلياً ولم يراجعه بشر» (D-050).
    """
    passed = [r for r in _audit_rows(pack_id, log) if r.get("pass")]
    if not passed:
        return "none"
    return "machine" if passed[-1].get("audit_tag") == "machine" or passed[-1].get("machine") else "human"


def audit_gate(pack_id: str, c: Corpus, log: Path | None = None) -> list[str]:
    """
    بوّابة التدقيق العشوائي (M3.7/D-022): لا تُبنى حزمةُ بابٍ لم يجتز **آخرُ** تدقيقٍ له.
    (‏كانت العتبة تُحسب وتُكتب في `qa/audits/log.jsonl` ولا يقرؤها أحد، فيُشحن بابٌ لم يُدقَّق.)
    وشرطُ «آخر» يمنع انتقاء البذرة: سحبٌ جديدٌ فاشلٌ يمنع الشحن ولو سبقه ناجح.
    ⛔⛔ **الاحتواءُ لا التساوي (D-140):** الورقةُ تشهد لمجموعة دعاوى بعينها (‏`pool_ids` في رأسها أو
    ملفُّها المجاور `<الورقة>.pool.json` ببصمته). فإن كانت دعاوى الحزمة اليوم مجموعةً جزئيةً منها
    فالشهادةُ قائمة — **الحذفُ لا يُبطل**، فيُصلَح الخطأُ المؤكَّد بعد ورقةٍ مجتازة بلا سحبٍ جديد —
    وأيُّ دعوى ليست فيها تُبطلها، ولو عادل إسقاطٌ إضافةً في العدد. وورقةٌ بلا مجموعةٍ تُقرأ لا تشهد لشيء.
    """
    from .audit import AUDITS, census_path, census_status   # كسولٌ كما يستورد audit هذا الملفَّ
    # ⛔ D-266: حزمةٌ فيها دعوى استخرجتها عائلةُ الجلسة لا تكفيها العيّنة: التعدادُ الشامل المكتمل (D-141) وحده.
    #    وكلُّ حزمةٍ بلا هذا الوسم تمرّ بالبوّابة كما كانت حرفاً.
    from .census_extension import manifest_path
    audits = log.parent if log else AUDITS
    if (manifest_path(pack_id, audits).exists() or manifest_path(pack_id, audits).is_symlink()):
        status = census_status(pack_id, [q["id"] for q in shippable_claims(pack_id, c)], audits, corpus=c)
        if status.get("extension_errors"):
            return [f"{pack_id}: امتداد التعداد مرفوض: " + "؛ ".join(status["extension_errors"])]
    family = family_claims(pack_id, c)
    if family:
        audits = log.parent if log else AUDITS
        if not census_path(pack_id, audits).exists():
            return [f"{pack_id}: {len(family)} دعوى استخرجتها عائلةُ {family[0]['extractor_family']} — لا تُشحن إلا بتعدادٍ "
                    f"شاملٍ مكتمل بمزوّرات (D-266 · D-141)، ولم يُبدأ: python -m fiqhlab_factory.audit_visual census {pack_id}"]
        cs = census_status(pack_id, [q["id"] for q in shippable_claims(pack_id, c)], audits, corpus=c)
        if cs["complete"]:
            return []
        return [f"{pack_id}: التعدادُ الشامل ({cs['sheet']}) لم يكتمل وفي الحزمة دعاوى عائلة الجلسة — موثوقٌ صحيح "
                f"{cs['correct']} من {cs['population']} · خطأ {cs['wrong']} · مشتبه {cs['unclear']} · "
                f"بلا حكمٍ موثوق {cs['unjudged']} (D-266 · D-141)"]
    out = _sample_gate(pack_id, c, log)
    if not out:
        return out
    # ⛔⛔ **أو التعدادُ الشامل (D-141)** — أشدُّ من العيّنة لا أرخص: كلُّ دعوى تُشحن اليوم محكومةٌ `correct`
    #    من دفعةٍ موثوقة (كُشفت كلُّ مزوّراتها)، ولا `wrong`. والتحقّقُ يُعاد من صفوف الورقة لا من سجلّ.
    #    ولا يُذكر سببُه إلا إن وُجدت ورقتُه، فلا يتغيّر ما تقوله البوّابةُ لحزمةٍ لم يُبدأ تعدادُها.
    audits = log.parent if log else AUDITS
    if census_path(pack_id, audits).exists():
        cs = census_status(pack_id, [q["id"] for q in shippable_claims(pack_id, c)], audits, corpus=c)
        if cs["complete"]:
            return []
        out.append(f"{pack_id}: التعدادُ الشامل ({cs['sheet']}) لم يكتمل — موثوقٌ صحيح {cs['correct']} من "
                   f"{cs['population']} · خطأ {cs['wrong']} · مشتبه {cs['unclear']} · بلا حكمٍ موثوق {cs['unjudged']} (D-141)")
    return out


def family_claims(pack_id: str, c: Corpus) -> list[dict]:
    """دعاوى الحزمة القابلة للشحن الموسومةُ `extractor_family` (D-266) — فارغةٌ لكلّ حزمةٍ استخرجها Gemini."""
    if c is None or not any(k.get("extractor_family") for k in c.of("Claim")):
        return []   # بلا وسمٍ لا يُحسب شيء — فالبوّابةُ لحزم Gemini كما كانت حرفاً
    return [k for k in shippable_claims(pack_id, c) if k.get("extractor_family")]


def census_text_disclosure(pack_id: str, c: Corpus) -> dict:
    """الإفصاحُ عن أحكام التعداد النصّيّة (ملحق P-018 (ب) · D-274): فارغٌ — فالبيانُ كما كان — حين لا حكمَ نصّيّاً."""
    from .audit import census_path, census_status
    if c is None or not census_path(pack_id).exists():
        return {}
    n = census_status(pack_id, [q["id"] for q in shippable_claims(pack_id, c)], corpus=c).get("text_evidence", 0)
    if not n:
        return {}
    from .dalail_store import books, numbering_gap
    gaps = [f"{b['key']}: {g}" for b in books() if b.get("pack") == pack_id and (g := numbering_gap(b))]
    return {"census_text_evidence": n} | ({"census_text_numbering_gap": gaps} if gaps else {})


def family_disclosure(pack_id: str, c: Corpus) -> dict:
    """إفصاحُ البيان (D-266): عائلةُ المستخرج، وأنّ الحَكَمَ والمدقّقَ من بيتها. فارغٌ — فالبيانُ كما كان — بلا الوسم."""
    fams = sorted({k["extractor_family"] for k in family_claims(pack_id, c)})
    if not fams:
        return {}
    return {"extractor_families": fams, "same_family_as_arbiter": "claude" in fams,
            "same_family_claims": len(family_claims(pack_id, c))}


def _sample_gate(pack_id: str, c: Corpus, log: Path | None = None) -> list[str]:
    """طريقُ العيّنة (D-140) كما كانت — ⛔ وصفُّ التعداد في السجلّ ليس «آخرَ تدقيقٍ» لها."""
    from .audit import AUDITS, read_pool
    mine = [r for r in _audit_rows(pack_id, log) if r.get("kind") != "census"]
    if not mine:
        return [f"{pack_id}: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)"]
    last = mine[-1]
    out = []
    if not last.get("pass"):
        out.append(f"{pack_id}: آخر تدقيق لم يجتز ({' · '.join(last.get('reasons', []))})")
    if not last.get("sheet"):
        out.append(f"{pack_id}: آخرُ تدقيقٍ لا يسمّي ورقته فلا تُعرف دعاواه — أعد السحب (D-140)")
        return out
    pool, why = read_pool((log.parent if log else AUDITS) / last["sheet"])
    if pool is None:
        out.append(f"{pack_id}: {why} — أعد السحب (D-140)")
        return out
    new = [q["id"] for q in shippable_claims(pack_id, c) if q["id"] not in pool]
    if new:
        out.append(f"{pack_id}: {len(new)} دعوى في الحزمة اليوم ليست في مجتمع الورقة {last['sheet']} "
                   f"(أوّلها {new[0]}) — أعد السحب (D-140)")
    return out


def shippable_claims(pack_id: str, c: Corpus, statuses: tuple[str, ...] = ("active",)) -> list[dict]:
    """**مجتمعُ التدقيق الواحد** (D-050 · D-139): دعاوى الأقوال في الباب بالحالات المطلوبة، مرتّبةً بمعرّفها.

    يُعطى مدوّنةَ الحزمة (‏`shippable_corpus` أو مدوّنةَ `build` نفسِها) فيعدّ ما يُشحن وحده؛ ومنه يسحب
    `audit.items` العيّنةَ، وبه يقيس `audit_gate` احتواءَ الحزمة في مجموعة الورقة — فالمقامان دالّةٌ واحدة.
    ⛔ والمسألةُ المحجوبة (‏`value_question:held` · `camp_lost:held`) والمتقاعدةُ تُستثنى هنا أيضاً احتياطاً:
    مدوّنةُ الحزمة أخرجتها، ومدوّنةٌ خامٌ مُرِّرت سهواً لا تُدخلها المجتمعَ.
    """
    out = []
    for q in sorted(c.of("Claim"), key=lambda e: e["id"]):
        if q.get("status") not in statuses:
            continue
        qawl = c.entities.get(q.get("subject_ref", ""), {})
        masala = c.entities.get(qawl.get("masala_id", ""), {})
        tags = masala.get("tags") or []
        if masala.get("bab_id") != f"bab:{pack_id}" or masala.get("status") == "retired" \
                or HELD in tags or CAMP_HELD in tags:
            continue
        out.append(q)
    return out


def shippable_corpus(pack_id: str, base: Path | None = None) -> Corpus:
    """مدوّنةُ الحزمة **كما يبنيها `build`**: `pack_corpus` (بلا المحجوب ولا المردود ولا ما لا يُشحن) ثم
    الحوافُّ المحسوبة ثم إسقاطُ القول المردودة دعاواه كلُّها (‏`drop_refuted`) — بالترتيب نفسِه."""
    c = pack_corpus(pack_id, base)
    add_computed_edges(c)
    drop_refuted(c)
    return c


def audit_population(pack_id: str, c: Corpus) -> int:
    """مجتمعُ التدقيق **كما يسحبه `audit.items` نفسُه** — بالدالّة نفسها `shippable_claims`.

    ⛔ كان الحارسُ يعدّ كلَّ دعوى نشطة، والعيّنةُ لا تسحب إلا دعاوى الأقوال؛ فأوّلُ دعوى سببِ خلافٍ
    (D-094) أو حافّةٍ محكيّة (M3.12) كانت تجعل «الباب اليوم» أكبرَ من كلّ عيّنةٍ ممكنة أبداً.
    ⛔⛔ ثم كانت العيّنةُ تُسحب من المدوّنة كلِّها والحارسُ يعدّ مدوّنةَ الحزمة، فدخلت faraid.v4 مسائلُ
    محجوبةٌ لا تُشحن (أحدُ خطأيها فيها). والآن الطرفان دعاوى ما يُشحن وحده (D-139).
    والعددُ وحده لم يعد حكمَ البوّابة (D-140): هي تحكم باحتواء المعرّفات، وهذا العدُّ للعرض والاختبار.
    """
    return len(shippable_claims(pack_id, c))


def pack_corpus(pack_id: str, base: Path | None = None) -> Corpus:
    """
    حزمة بابٍ حقيقيّ = ملفات البابِ **ومعها** `claims/common` (المصادر والأبواب والمصطلحات).
    (‏كان البناء يحمّل مجلّد الباب وحده فتنقطع إحالاته إلى `bab:` و`src:` فيُعلَن العطب إحالةً معلّقة.)
    و`base` جذرُ مدوّنةٍ غير الافتراضيّ (أداةُ الشروح تُختبر على مدوّنةٍ مؤقّتة).
    """
    root = base or ROOT / "claims"
    merged = Corpus()
    for d in (root / "common", root / pack_id):
        if not d.exists():
            continue
        c = load(d)
        for k, t in c.types.items():
            merged.entities.setdefault(k, c.entities[k])
            merged.types.setdefault(k, t)
        # ولا تُنقل أخطاء كل مجلّد على حدة: الإحالة إلى `bab:` تُحلّ بعد الضمّ لا قبله
        merged.errors += [e for e in c.errors if "إحالة معلّقة" not in e and "مفتاح نص بلا" not in e]
    # لقطةٌ قبل الإسقاط: منها يعرف `camps.guard` ما سقط من كلّ مسألةٍ مشحونة (INV-12)
    merged.origin = Corpus(entities=dict(merged.entities), types=dict(merged.types))
    drop_rejected(merged)
    drop_retired_sabab(merged)   # D-231: السببُ المتقاعد يبقى في `claims/` ويخرج من الحزمة
    drop_opinion_vars(merged)
    merged.held = held_masail(merged)
    merged.camp_held = held_masail(merged, CAMP_HELD)
    drop_unshippable_masail(merged)
    merged.errors += check_references(merged)
    return merged


def drop_opinion_vars(c: Corpus) -> list[str]:
    """متغيّرُ الرأي الذي حذفه `curate reframe` من قيود الأقوال الحيّة (وسمُ `dropped_var:` على المسألة) يخرج من
    متغيّرات المسألة في الحزمة — وإلا عرضه المختبرُ «واقعةً» وهو اختيارُ المذهب — ثم كيانُه ونصوصُه إن لم
    يقرأه غيرُها. ⛔ يبقى في `claims/`: الأقوالُ المتقاعدةُ تقرؤه للتاريخ (INV-08)."""
    gone: list[str] = []
    for k, t in list(c.types.items()):
        if t != "Masala":
            continue
        m = c.entities[k]
        drop = {x[len(DROPPED_VAR):] for x in (m.get("tags") or []) if str(x).startswith(DROPPED_VAR)}
        drop &= set(m.get("variables", []))
        if not drop:
            continue
        read = {v for q in c.of("Qawl") if q.get("masala_id") == k for v in expr_vars(q["ruling"]["conditions"])}
        read |= {v for tb in c.of("DecisionTable") if tb.get("masala_id") == k
                 for r in tb.get("rows", []) for v in expr_vars(r["when"])}
        drop -= read   # ⛔ ولا يُخرج متغيّرٌ ما زال قولٌ مشحونٌ يقرؤه (فيفسد المرجع)
        if drop:
            c.entities[k] = dict(m, variables=[v for v in m["variables"] if v not in drop])
            gone += sorted(drop)
    still = {v for m in c.of("Masala") for v in m.get("variables", [])}
    dead = {v for v in gone if v not in still}
    names = {c.entities[v].get("name_key") for v in dead if v in c.entities}
    for k in [k for k, t in c.types.items() if k in dead or (t == "Text" and (
            c.entities[k].get("owner_ref") in dead or c.entities[k].get("key") in names
            or any(str(c.entities[k].get("key", "")).startswith(f"{n}.value.") for n in names if n)))]:
        c.entities.pop(k, None)
        c.types.pop(k, None)
    return gone


def held_masail(c: Corpus, tag: str = HELD) -> list[str]:
    """مسائلُ سؤالِ قيمةٍ حُجبت (وسمُ `value_question:held` بـ`curate hold`، D-128 ← P-012): سؤالٌ بـ«أم»
    مرمَّزٌ ثنائياً لم يُصَغ بعد، فمعسكراه المتضادّان برمزٍ واحد ⇒ «اتفاقٌ» في الواجهة وتمرينٌ خاطئ الجواب.
    و`tag=CAMP_HELD`: مسائلُ حُجبت لأنها فقدت معسكراً فبقي فيها حكمٌ واحدٌ يوهم الاتفاق (‏`camps`، D-130 §٤)."""
    return sorted(m["id"] for m in c.of("Masala") if tag in (m.get("tags") or []) and m.get("status") != "retired")


def held_guard(c: Corpus) -> list[str]:
    """حارسُ الشحن: لا تبقى في الحزمة مسألةٌ محجوبة (ولا قولٌ لها) — فالإخراجُ والمنعُ طبقتان لا واحدة."""
    out = []
    for tag, what in ((HELD, "مسألةُ سؤالِ قيمةٍ محجوبة"), (CAMP_HELD, "مسألةٌ محجوبةٌ لمعسكرٍ ساقط")):
        held = set(held_masail(c, tag))
        out += [f"{m}: {what} ({tag}) تسرّبت إلى الحزمة" for m in sorted(held)] + \
               [f"{q['id']}: قولٌ لمسألةٍ محجوبة ({tag}) في الحزمة" for q in c.of("Qawl") if q.get("masala_id") in held]
    return out


def unshippable_masail(c: Corpus) -> set[str]:
    """المسائلُ التي لا تُشحن: المتقاعدةُ (دُمجت في غيرها، INV-08) والتي **لا قولَ لها** في مدوّنة الحزمة.

    ⛔⛔ **لماذا:** مسألةٌ بلا قولٍ كانت تُشحن فارغةً — سؤالٌ في صفحته بلا جواب ولا موضع (سبعٌ في
    المغني قِيست 2026-09-29، وتلحقها كلُّ مسألةٍ رُدّت أقوالُها كلُّها فأخرجها `drop_rejected`)؛
    والمتقاعدةُ كانت تُشحن كأنها حيّة، فتظهر المسألةُ المدموجةُ مرّتين. ⛔ ولا تُمحى من `claims/`.
    """
    has_qawl = {q.get("masala_id") for q in c.of("Qawl")}
    # ⛔ ومسألةُ سؤالِ قيمةٍ محجوبة (‏`value_question:held`، D-128): معسكراها برمزٍ واحد ⇒ «اتفاقٌ» كاذب
    # ⛔ ومسألةٌ فقدت معسكراً فبقي فيها حكمٌ واحدٌ يوهم الاتفاق (‏`camp_lost:held`، D-130 §٤)
    return {m["id"] for m in c.of("Masala") if m.get("status") == "retired" or m["id"] not in has_qawl
            or HELD in (m.get("tags") or []) or CAMP_HELD in (m.get("tags") or [])}


def _drop_istidlal_of(c: Corpus, gone_qawls: set[str], drop: set[str], claims: set[str]) -> None:
    """MH (D-175): استدلالُ قولٍ خارج يخرج معه بدعواه، ودليلُه ووجهُه إن لم يحِل إليهما استدلالٌ باقٍ.
    وMT (D-177): اختيارُ عالِمٍ خرج قولُه المختار (أو مسألتُه) يخرج معه بدعواه — ولا يبقى اختيارٌ يشير إلى عدم."""
    gone_masail = {c.entities[q].get("masala_id") for q in gone_qawls if q in c.entities} | {k for k in drop if c.types.get(k) == "Masala"}
    picks = {k for k, t in c.types.items() if t == "Ikhtiyar" and (
        c.entities[k].get("masala_id") in gone_masail or any(q in gone_qawls for q in c.entities[k].get("target_qawl_ids", [])))}
    for k in picks:
        drop.add(k)
        if cid := c.entities[k].get("claim_id"):
            claims.add(cid)
    out = {k for k, t in c.types.items() if t == "Istidlal" and c.entities[k].get("qawl_id") in gone_qawls}
    if not out:
        return
    drop |= out
    claims |= {cid for k in out for cid in c.entities[k].get("claims", [])}
    kept_dalil = {c.entities[k].get("dalil_id") for k, t in c.types.items() if t == "Istidlal" and k not in drop}
    drop |= {c.entities[k]["dalil_id"] for k in out if c.entities[k].get("dalil_id") not in kept_dalil}
    drop |= {k for k, t in c.types.items() if t == "Text" and c.entities[k].get("owner_ref") in drop}


def drop_unshippable_masail(c: Corpus) -> list[str]:
    """يُخرج من مدوّنة الحزمة المسائلَ التي لا تُشحن وما لا يعيش إلا بها: نصوصُها وجداولُها وأسبابُها
    (بدعاواها ومواضعها المنفردة) وحوافُّها، ومتغيّراتُها التي لا تقرؤها مسألةٌ باقية، وأقوالُ المتقاعدة."""
    gone = unshippable_masail(c)
    if not gone:
        return []
    drop = set(gone)
    for k, t in c.types.items():
        e = c.entities[k]
        if t in ("Qawl", "Sabab", "DecisionTable") and e.get("masala_id") in gone:
            drop.add(k)
        elif t == "Edge" and (e.get("from") in gone or e.get("to") in gone):
            drop.add(k)
    claims = {cid for k in drop if c.types.get(k) in ("Qawl", "Sabab") for cid in c.entities[k].get("claims", [])}
    _drop_istidlal_of(c, {k for k in drop if c.types.get(k) == "Qawl"}, drop, claims)
    drop |= claims
    kept_vars = {v for k, t in c.types.items() if t == "Masala" and k not in drop
                 for v in c.entities[k].get("variables", [])}
    drop |= {v for m in gone for v in c.entities[m].get("variables", []) if v not in kept_vars}
    kept_loci = {li for k, t in c.types.items() if t == "Claim" and k not in drop
                 for li in c.entities[k].get("locus_ids", [])}
    drop |= {li for k in claims for li in c.entities.get(k, {}).get("locus_ids", []) if li not in kept_loci}
    drop |= {k for k, t in c.types.items() if t == "Text" and c.entities[k].get("owner_ref") in drop}
    for k in drop:
        c.entities.pop(k, None)
        c.types.pop(k, None)
    for k, t in c.types.items():   # ولا تبقى إحالةُ أبٍ أو ابنٍ إلى مسألةٍ خرجت
        e = c.entities[k]
        if t == "Masala" and any(x in gone for x in e.get("parents", []) + e.get("children", [])):
            c.entities[k] = dict(e, **{f: [x for x in e.get(f, []) if x not in gone]
                                       for f in ("parents", "children") if f in e})
    return sorted(gone)


def rejected_qawls(c: Corpus) -> set[str]:
    """الأقوالُ التي **حُسم ردُّها**: رتبتُها R0 وكلُّ دعاواها متقاعدةٌ (ردّها الحَكَم أو إنسانٌ مسمّى).

    ⛔⛔ **لماذا:** الردُّ (‏`review.resolve … reject` و`adjudicate`) يُقاعد الدعوى ولا يملك أن يُقاعد
    القول (لا `status` له في المخطط)، فيبقى القولُ R0 في المدوّنة — وحارسُ البناء يرفض **كلَّ** R0
    ⇒ **كلُّ ردٍّ واحدٍ يُقفل الحزمةَ قفلاً دائماً**، ولا أداةَ في المصنع ترفعه. والمقصودُ بـ«R0 لا
    يُشحن» (TRUST_MODEL) ألّا يُشحن هو، لا أن يُحبس البابُ كلُّه به.
    ⛔ **ولا يُضعف هذا حارساً:** لا يخرج إلا ما انتهى حسمُه بالردّ؛ والقولُ المختلفُ فيه الذي لم
    يُحسم (دعوى `disputed`) أو الذي لا دعوى له يبقى R0 ويحجز البناء كما كان.
    """
    out = set()
    for q in c.of("Qawl"):
        if q.get("trust") != "R0":
            continue
        claims = [c.entities.get(k) for k in q.get("claims", [])]
        if claims and all(k is not None and k.get("status") == "retired" for k in claims):
            out.add(q["id"])
    return out


def drop_rejected(c: Corpus) -> list[str]:
    """يُخرج من مدوّنة الحزمة الأقوالَ المردودة وما لا يعيش إلا بها (دعاواها ونصوصها وصفوفها ومواضعُها
    التي لا يحيل إليها غيرها). لا يُمسّ ملفٌّ في `claims/`: المحذوفُ من **الحزمة** لا من التاريخ (INV-08)."""
    gone = rejected_qawls(c)
    if not gone:
        return []
    claims = {k for q in gone for k in c.entities[q].get("claims", [])}
    drop = set(gone) | claims
    _drop_istidlal_of(c, set(gone), drop, claims)
    drop |= claims
    drop |= {k for k, t in c.types.items() if t == "Text" and c.entities[k].get("owner_ref") in gone}
    drop |= {k for k, t in c.types.items() if t == "Edge"
             and (c.entities[k].get("from") in gone or c.entities[k].get("to") in gone)}
    kept_loci = {li for k, t in c.types.items() if t == "Claim" and k not in drop
                 for li in c.entities[k].get("locus_ids", [])}
    drop |= {li for k in claims for li in c.entities.get(k, {}).get("locus_ids", []) if li not in kept_loci}
    for k, t in list(c.types.items()):
        if t == "DecisionTable":
            rows = [r for r in c.entities[k]["rows"] if r.get("qawl_id") not in gone]
            if not rows:
                drop.add(k)
            elif len(rows) != len(c.entities[k]["rows"]):
                c.entities[k] = dict(c.entities[k], rows=rows)
    for k in drop:
        c.entities.pop(k, None)
        c.types.pop(k, None)
    return sorted(gone)


def retired_sabab(c: Corpus) -> set[str]:
    """أسبابُ الخلاف التي **حُسم تقاعدُها** (‏`curate retire_sabab`، D-231): لها دعاوى وكلُّها متقاعدة.
    ⛔ سببٌ بلا دعوى أو بدعوى مختلفٍ فيها لم يُحسم ليس منها: يبقى ويمنعه `unverified_sabab` كما كان."""
    out = set()
    for s in c.of("Sabab"):
        claims = [c.entities.get(k) for k in s.get("claims", [])]
        if claims and all(k is not None and k.get("status") == "retired" for k in claims):
            out.add(s["id"])
    return out


def drop_retired_sabab(c: Corpus) -> list[str]:
    """يُخرج من مدوّنة الحزمة الأسبابَ المتقاعدة بدعاواها ونصوصها وحوافّها ومواضعها التي لا يحيل إليها غيرها.
    لا يُمسّ ملفٌّ في `claims/`: المحذوفُ من **الحزمة** لا من التاريخ (INV-08)."""
    gone = retired_sabab(c)
    if not gone:
        return []
    claims = {k for s in gone for k in c.entities[s].get("claims", [])}
    drop = set(gone) | claims
    drop |= {k for k, t in c.types.items() if t == "Text" and c.entities[k].get("owner_ref") in gone}
    drop |= {k for k, t in c.types.items() if t == "Edge"
             and (c.entities[k].get("from") in gone or c.entities[k].get("to") in gone)}
    kept_loci = {li for k, t in c.types.items() if t == "Claim" and k not in drop
                 for li in c.entities[k].get("locus_ids", [])}
    drop |= {li for k in claims for li in c.entities.get(k, {}).get("locus_ids", []) if li not in kept_loci}
    for k in drop:
        c.entities.pop(k, None)
        c.types.pop(k, None)
    return sorted(gone)


def preview_corpus(pack_id: str, limit: int = 3) -> Corpus:
    """حزمةُ معاينةٍ داخلية: المسائلُ التي **كلُّ أقوالها R2 فما فوق** وحدها.

    غرضُها شاهدُ صحّةٍ لخطّ المصنع كلّه (سؤالٌ ← قولٌ بصاحبه ← رتبةٌ ← مقتطفٌ بصفحته)
    قبل أن يجتاز البابُ بوّابةَ التدقيق. وهي **dev فلا تُشحن** (حارسُ الإصدار يرفضها).
    والاختيارُ حتميٌّ بترتيب المعرّفات، فإعادةُ البناء تُعطي الحزمةَ نفسها.
    """
    src = pack_corpus(pack_id)
    ok = {"R2", "R2+", "R3", "R3+"}
    by_masala: dict[str, list[dict]] = {}
    for q in src.of("Qawl"):
        by_masala.setdefault(q["masala_id"], []).append(q)
    chosen = sorted(m for m, qs in by_masala.items() if qs and all(q["trust"] in ok for q in qs))[:limit]

    out = Corpus()

    def take(key: str) -> None:
        if key in src.entities and key not in out.entities:
            out.entities[key], out.types[key] = src.entities[key], src.types[key]
            for r in _refs(src.types[key], src.entities[key]):
                take(r)

    for m in chosen:
        take(m)
        for q in by_masala[m]:
            take(q["id"])
            for c in q.get("claims", []):
                take(c)
    for t in src.of("DecisionTable"):
        if t.get("masala_id") in chosen:
            out.entities[key_of("DecisionTable", t)] = t
            out.types[key_of("DecisionTable", t)] = "DecisionTable"
    # النصوص تتبع أصحابها: لا تُحمَّل نصوصُ البابِ كلِّه في حزمةِ ثلاثِ مسائل — واسمُ الباب يتبع بابَه
    # (كان `text:bab.*` يُنسخ كلُّه فعلّق اسمُ بابٍ آخر بلا كيانه حين صار في المدوّنة بابان، D-177)
    keys = {k for k in out.entities}
    for t in src.of("Text"):
        if t.get("owner_ref") in keys:
            out.entities[t["id"]], out.types[t["id"]] = t, "Text"
    for t in src.of("Term"):
        out.entities[t["id"]], out.types[t["id"]] = t, "Term"
        for r in _refs("Term", t):
            take(r)
    out.errors += check_references(out)
    return out


def dev_corpus() -> Corpus:
    """حزمة التطوير: مثبّتات M1 والحزمة الشاهدة معاً."""
    merged = Corpus()
    for d in ("m1_generality", "witness_sahw"):
        c = load(ROOT / "qa" / "fixtures" / d)
        for k, t in c.types.items():
            if k not in merged.entities:  # المصطلحات المشتركة تُؤخذ مرة
                merged.entities[k], merged.types[k] = c.entities[k], t
        merged.errors += c.errors
    return merged


def main(argv: list[str]) -> int:
    if argv[:1] == ["dev"]:
        m = build("dev", dev_corpus(), ROOT / "packs_dev" / "dev", dev=True)   # أصلٌ لبناء debug وحده
    elif argv[:1] == ["preview"]:                 # معاينةٌ داخلية: مسائلُ R2+ وحدها، dev فلا تُشحن
        name = f"{argv[1]}_preview"
        m = build(name, preview_corpus(argv[1]), ROOT / "packs_dev" / name, dev=True)
    else:
        m = build(argv[0], pack_corpus(argv[0]), PACKS / argv[0], dev=False)
    print(f"✓ حزمة {m['id']}: {sum(m['counts'].values())} كياناً · sha256 {m['sha256'][:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
