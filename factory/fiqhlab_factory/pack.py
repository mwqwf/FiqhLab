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

from .claims import ROOT, Corpus, _refs, check_references, key_of, load
from .compile import compile_corpus
from .edges import guard as edges_guard
from .edges import similar_edges
from .explain import drop_unverified_explanations, explain_ship_guard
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
    if not dev:
        # ⛔ الشرحُ الذي لم يجتز التحكيمَ الأعمى (`machine`) أو سُحب لا يُشحن (D-103 · INV-12)،
        #    ثم حارسٌ يمنع البناءَ إن بقي منه شيءٌ — فالإسقاطُ والمنعُ طبقتان لا واحدة.
        drop_unverified_explanations(c)
        errs = guard(c) + enum_value_texts(c) + edges_guard(c) + table_guard(c) + explain_ship_guard(c)
        errs += [f"{q['id']}: R0 لا يُشحن" for q in c.of("Qawl") if q["trust"] == "R0"]
        errs += audit_gate(pack_id, c)
        if errs:
            raise ValueError("\n".join(errs))
    out_dir.mkdir(parents=True, exist_ok=True)
    body = _lines(c)
    (out_dir / "graph.jsonl").write_text(body, encoding="utf-8", newline="\n")
    chunks = write_chunks(out_dir, body)
    stats = compile_corpus(c, out_dir / "graph.sqlite")
    manifest = {
        "id": pack_id, "version": version, "engine_min": ENGINE_MIN, "dev": dev,
        "sha256": hashlib.sha256(body.encode("utf-8")).hexdigest(),
        "counts": stats["counts"], "trust_histogram": stats["trust_histogram"],
        "sources": sorted(e["id"] for e in c.of("Source")),
        "license_ok": True,  # مقتطفات المصادر غير المسموحة حُذفت أعلاه (INV-09)
        "chunks": chunks,    # التحديث التفاضلي: لا يُنزَّل إلا ما تغيّرت بصمته (M6.1)
        # ⛔ الوسمُ الصادق (D-050): من دقّق هذه الحزمة؟ آلةٌ أم إنسانٌ مسمّى؟ يُقرأ من سجلّ
        # التدقيق نفسِه لا يُكتب باليد، ويُعرض للمستخدم في «عن التطبيق» بلا تجميل.
        "audit": audit_tag(pack_id) if not dev else "none",
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                                           encoding="utf-8", newline="\n")
    return manifest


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
    والعيّنة القديمة على مدوّنةٍ كبرت لا تُحتجّ بها: يُشترط أن يكون مجتمعها = عدد دعاوى الباب اليوم.
    """
    mine = _audit_rows(pack_id, log)
    if not mine:
        return [f"{pack_id}: لا تدقيق عشوائي مسجَّل — شغّل audit sample ثم audit report (D-022)"]
    last = mine[-1]
    out = []
    if not last.get("pass"):
        out.append(f"{pack_id}: آخر تدقيق لم يجتز ({' · '.join(last.get('reasons', []))})")
    # المجتمعُ هو ما تسحب منه العيّنةُ نفسُها (`audit.items`): دعاوى الأقوال وحدها. ودعاوى
    # `sabab:` (M5.9) لا تدخل الورقة، فعدُّها هنا كان سيحجب الشحنَ أبداً بـ«أعد السحب».
    population = len([q for q in c.of("Claim") if q.get("status") == "active"
                      and str(q.get("subject_ref", "qawl:")).startswith("qawl:")])
    if last.get("population") and population > last["population"]:
        out.append(f"{pack_id}: التدقيق على {last['population']} دعوى والباب اليوم {population} — أعد السحب")
    return out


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
    merged.errors += check_references(merged)
    return merged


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
    # النصوص تتبع أصحابها: لا تُحمَّل نصوصُ البابِ كلِّه في حزمةِ ثلاثِ مسائل
    keys = {k for k in out.entities}
    for t in src.of("Text"):
        if t.get("owner_ref") in keys or t["key"].startswith("text:bab."):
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
        m = build("dev", dev_corpus(), PACKS / "dev", dev=True)
    elif argv[:1] == ["preview"]:                 # معاينةٌ داخلية: مسائلُ R2+ وحدها، dev فلا تُشحن
        name = f"{argv[1]}_preview"
        m = build(name, preview_corpus(argv[1]), PACKS / name, dev=True)
    else:
        m = build(argv[0], pack_corpus(argv[0]), PACKS / argv[0], dev=False)
    print(f"✓ حزمة {m['id']}: {sum(m['counts'].values())} كياناً · sha256 {m['sha256'][:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
