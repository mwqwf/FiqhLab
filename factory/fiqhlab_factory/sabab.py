"""حصدُ «سبب الخلاف» الذي ينصّ عليه ابن رشد — حتميّاً بلا أيّ نموذج (M5.9 · M3.12 · D-051).

**ما يفعله:** يمرّ على متن المؤلف من الباب في المخزن، فيلتقط كلَّ جملةٍ يقول فيها الكتابُ نفسُه
«وسبب اختلافهم…» أو «والسبب في اختلافهم…» أو «وسبب الخلاف…»، ويصنع منها:
  - `Locus` بمقتطفٍ **حرفيّ** من نصّ المخزن (يُفحص بـ`trust.verify_locus` قبل الكتابة، INV-01)،
  - `Claim` من نوع `sabab` أداتُه `deterministic:sabab` لا نموذج،
  - `Sabab` مربوطاً بمسألته، ونوعُه من تعداد المخطط بكلماتٍ مفتاحيّةٍ حرفيّةٍ من الجملة نفسها.

**الربطُ بالمسألة محافظ (لا تخمين):** صفحةُ الجملة وحدها لا تكفي — كلُّ صفحةٍ في فرائض
«بداية المجتهد» فيها مسألتان فأكثر. فالقاعدةُ الحتميّة هي **موضعُ الجملة من مقطعها**: ابن رشد يسرد
أقوالَ المسألة ثم يقول «وسبب اختلافهم»، فيُربط السببُ بمسألة **أقرب مقتطفِ قولٍ يسبقه في المقطع نفسه**
(الصفحة نفسها والعنوان نفسه)، بشرط:
  ١. أن يكون لذلك المقتطف مسألةٌ واحدة لا أكثر،
  ٢. ألّا يقع بين آخر ذلك المقتطف والجملة **فاتحُ مسألةٍ جديدة** («واختلفوا»، «وأجمعوا»، «مسألة»…)
     — فقد تكون بينهما مسألةٌ لم تُستخرج أقوالها فيُنسب إليها سببُ غيرها،
  ٣. ألّا تكون الجملةُ حكماً عامّاً على الباب («في أكثر مسائل الفرائض»).
وما خالف شيئاً من ذلك **يُتخطّى ويُعدّ بسببه** ولا يُخمَّن.

**النوع:** قواعدُ كلماتٍ مفتاحيّة على صدر الجملة (قبل «وذلك/فإن/لأن…»). ولا يُحكم بنوعٍ خاصّ إلا إذا
انفرد: «تعارض» عامٌّ يسقط أمام نوعٍ أخصّ، فإن بقي نوعان خاصّان فـ`other` — لا يُخترع ترجيحٌ لم يقله الكتاب.

**الرتبة R0 بصدق:** وجودُ النص متحقَّقٌ حتميّاً، لكنّ **دلالتَه** (أيُّ مسألةٍ، وأيُّ نوع) لم يتّفق عليها
نموذجان (docs/TRUST_MODEL.md: R1 يشترط ذلك)، فلا تُعلَن فوق R0. والحالةُ `active` لأنّ أحداً لم ينازع فيها.

**ثابتٌ عند التكرار:** الناتجُ `claims/<pack>/<source>.sabab.jsonl` مرتّبٌ حتميّاً، والمعرّفاتُ بصماتٌ
للمضمون؛ فالتشغيلُ الثاني لا يضيف شيئاً. ولا يُمحى معرّفٌ كُتب مرّةً (INV-08) ولو لم يعد يُنتَج.

تشغيل: python -m fiqhlab_factory.sabab faraid [--dry-run]
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

from .arabic import normalize
from .claims import ROOT, Corpus, load
from .trust import excerpt_hash, load_store, verify_locus

# الباب ← (المصدر، عنوان الكتاب في المخزن)
PACKS = {"faraid": ("src:bidayat-al-mujtahid", "كتاب الفرائض")}
EXTRACTOR = {"model": "deterministic:sabab", "version": "m5.9.v1"}

# «وسبب اختلافهم» · «والسبب في اختلافهم» · «فسبب الخلاف» · «وسبب هذا الخلاف» … (بعد التطبيع)
# ⛔ لا «والسبب في ذلك» ولا «وسبب الاتفاق»: الأولى قد لا تكون عن خلاف، والثانية ضدّه.
PHRASE = re.compile(r"(?<!\S)[وف]?(?:ال)?سبب (?:في )?(?:هذا )?(?:اختلافهم|الاختلاف|الخلاف|اختلاف)(?!\S)")
GENERAL = re.compile(r"(?:اكثر|جميع|عامه|ساير|سائر) (?:ال)?مسايل")
# فاتحُ مسألةٍ جديدة عند ابن رشد («واختلفوا في…»، «وأجمعوا على…»، «ومن مسائلهم…»): وقوعُه بين
# الأقوال والسبب يجعل النسبةَ ملتبسة. كلمةٌ تامّةٌ بواوها — لا «إلا أنهم اختلفوا» ولا «وقد أجمعوا»
# في أثناء الحِجاج، فتلك من المسألة نفسها لا فاتحٌ لغيرها.
OPENER = re.compile(r"(?<!\S)(?:واختلفوا|واجمعوا|واتفقوا|واختلف|واجمع|واتفق|مسيله|ومن مسايلهم|ومن مسايل)(?!\S)")
END = re.compile(r"[.*؛!؟]")
MAX_WORDS = 30
# صدرُ الجملة: ما قبل التعليل والاستطراد هو السبب نفسه
HEAD_CUT = re.compile(r"\s(?:وذلك|فان|لان|اعني|وهو|وهي|فمن|فاما|اما)\s")

# قواعد النوع: كلماتٌ حرفيّة من الجملة، لا دلالةٌ مستنبطة
_QIYAS = re.compile(r"قياس|القياس|المقاييس|القياسين")
_KHABAR = re.compile(r"(?:ال|لل)(?:اثر|اثار|حديث|احاديث|خبر|اخبار)")  # «للأثر» = لِـ + الأثر
RULES: list[tuple[str, re.Pattern]] = [
    ("taarud_adilla", re.compile(r"تعارض|معارضه")),
    ("umum_khusus", re.compile(r"العموم|الخصوص|عموم|خصوص|تخصيص")),
    ("ishtirak_lafzi", re.compile(r"الاشتراك|اشتراك (?:ال)?(?:اسم|لفظ|الفاظ)|(?:الاسم|اللفظ|اسم|لفظ) (?:ال)?مشترك")),
    ("mafhum", re.compile(r"المفهوم|مفهوم|دليل الخطاب")),
    ("naskh", re.compile(r"النسخ|منسوخ|ناسخ")),
    ("thubut_khabar", re.compile(r"(?:صحه|ثبوت|تصحيح) (?:ال)?(?:حديث|خبر|اثر|احاديث|اثار)")),
    # ⛔ لا «الماء المطلق» ولا «في الحقيقة» (بمعنى «في الواقع»): الصفةُ ليست مسألةَ الإطلاق والتقييد
    ("itlaq_taqyid", re.compile(r"الاطلاق|التقييد|(?:ال)?مطلق (?:علي |و)(?:ال)?مقيد|(?:ال)?مقيد (?:علي |و)(?:ال)?مطلق")),
    ("haqiqa_majaz", re.compile(r"مجاز")),
]


def classify(reason: str) -> str:
    """نوعُ السبب من صدر جملته. ⛔ ما لم تنصّ عليه كلماتُها ⇐ `other`."""
    head = HEAD_CUT.split(normalize(reason), 1)[0]
    found = {t for t, rx in RULES if rx.search(head)}
    if _QIYAS.search(head) and _KHABAR.search(head):
        found.add("taarud_qiyas_khabar")
    if len(found) > 1:
        found.discard("taarud_adilla")  # «التعارض» عامٌّ يسقط أمام الأخصّ منه
    return found.pop() if len(found) == 1 else "other"


def excerpt_at(text: str, start: int) -> str:
    """الجملةُ من عبارة السبب إلى أوّل فاصل (أو MAX_WORDS كلمة) — جزءٌ حرفيٌّ من النصّ نفسه."""
    tail = text[start:]
    m = END.search(tail)
    sent = tail[:m.start()] if m else tail
    return " ".join(sent.split()[:MAX_WORDS]).strip()


def attribute(text: str, pos: int, anchors: list[tuple[str, str]]) -> tuple[str | None, str]:
    """
    مسألةُ جملة السبب الواقعة في `pos` من نصّ المقطع المطبَّع `text`.
    `anchors`: (مقتطف قولٍ في هذا المقطع، معرّف مسألته). يُرجع (المسألة، "") أو (None، سبب التخطّي).
    """
    owners: dict[tuple[int, int], set[str]] = {}
    for excerpt, mid in anchors:
        i = text.find(excerpt)
        while i >= 0:
            owners.setdefault((i, i + len(excerpt)), set()).add(mid)
            i = text.find(excerpt, i + 1)
    before = [(span, ms) for span, ms in owners.items() if span[1] <= pos]
    if not before:
        return None, "لا قولَ مستخرجاً يسبقه في مقطعه"
    end = max(span[1] for span, _ in before)
    near = set().union(*(ms for span, ms in before if span[1] == end))
    if len(near) != 1:
        return None, "أقربُ مقتطفٍ يسبقه مشتركٌ بين مسألتين"
    if OPENER.search(text[end:pos]):
        return None, "بين آخر أقوال المسألة والسبب فاتحُ مسألةٍ أخرى"
    return next(iter(near)), ""


def anchors_of(c: Corpus, pack: str, source_id: str) -> dict[tuple[int, tuple], list[tuple[str, str]]]:
    """مقتطفاتُ أقوال الباب من هذا المصدر، مفهرسةً بمقطعها (الصفحة، المسار)."""
    out: dict[tuple[int, tuple], list[tuple[str, str]]] = {}
    for q in sorted(c.of("Qawl"), key=lambda q: q["id"]):
        m = c.entities.get(q.get("masala_id", ""), {})
        if m.get("bab_id") != f"bab:{pack}" or m.get("status") == "retired":
            continue
        for cid in q.get("claims", []):
            for lid in c.entities.get(cid, {}).get("locus_ids", []):
                loc = c.entities.get(lid)
                if loc and loc["source_id"] == source_id and loc.get("page") is not None:
                    out.setdefault((loc["page"], tuple(loc["path"])), []).append((loc["excerpt"], q["masala_id"]))
    return out


def locus_rows(source_id: str, seg: dict, excerpt: str, segments: list[dict]) -> dict | None:
    """موضعٌ مفحوصٌ بمتحقّق INV-01 نفسه؛ وإلا None (لا يُكتب موضعٌ لا يجتاز الحارس)."""
    lid = "loc:" + hashlib.sha1(f"{source_id}|{seg['page']}|{excerpt}".encode()).hexdigest()[:16]
    loc = {"id": lid, "source_id": source_id, "path": seg["path"], "page": seg["page"],
           "excerpt": excerpt, "excerpt_hash": excerpt_hash(excerpt)}
    return None if verify_locus(loc, segments) else loc


def harvest(pack: str, c: Corpus, segments: list[dict]) -> tuple[list[dict], dict]:
    """الصفوفُ المحصودة (مرتّبةً حتميّاً) وإحصاؤها. لا يكتب شيئاً."""
    source_id, kitab = PACKS[pack]
    anchors = anchors_of(c, pack, source_id)
    stats: dict = {"found": 0, "linked": 0, "skipped": Counter(), "types": Counter()}
    rows: list[dict] = []
    per_masala: Counter = Counter()
    slug = source_id.split(":", 1)[1].replace("-", "_")
    for seg in segments:
        if not seg.get("path") or seg["path"][0] != kitab or seg.get("origin", "author") != "author":
            continue
        text = normalize(seg["text"])
        for m in PHRASE.finditer(text):
            stats["found"] += 1
            excerpt = excerpt_at(text, m.start())
            if GENERAL.search(excerpt):
                stats["skipped"]["حكمٌ عامٌّ على الباب لا على مسألة"] += 1
                continue
            mid, why = attribute(text, m.start(), anchors.get((seg.get("page"), tuple(seg["path"])), []))
            if not mid:
                stats["skipped"][why] += 1
                continue
            loc = locus_rows(source_id, seg, excerpt, segments)
            if loc is None:
                stats["skipped"]["المقتطف لا يجتاز متحقّق INV-01"] += 1
                continue
            per_masala[mid] += 1
            n = per_masala[mid]
            sid = f"sabab:{mid[len('masala:'):]}" + (f".{n}" if n > 1 else "")
            cid = "claim:" + hashlib.sha1(f"{loc['id']}|{sid}".encode()).hexdigest()[:16]
            type_ = classify(excerpt[m.end() - m.start():])
            stats["linked"] += 1
            stats["types"][type_] += 1
            rows += [
                {"entity": "Locus", **loc},
                {"entity": "Claim", "id": cid, "kind": "sabab", "subject_ref": sid,
                 "statement": f"سبب الخلاف: {type_}", "locus_ids": [loc["id"]],
                 "extractor": {**EXTRACTOR, "run": f"{slug}.{pack}"},
                 "trust": "R0", "status": "active"},
                {"entity": "Sabab", "id": sid, "masala_id": mid, "type": type_, "claims": [cid]},
            ]
    return rows, stats


_ORDER = {"Locus": 0, "Claim": 1, "Sabab": 2}


def merge(old: list[dict], new: list[dict]) -> tuple[list[dict], int, int]:
    """يضمّ الجديد إلى القديم بلا محو (INV-08). يُرجع (الصفوف، المضاف، الباقي من القديم بلا تجديد)."""
    by_id = {(r["entity"], r["id"]): r for r in old}
    fresh = {(r["entity"], r["id"]) for r in new}
    added = sum(1 for k in fresh if k not in by_id)
    stale = sum(1 for k in by_id if k not in fresh)
    by_id.update({(r["entity"], r["id"]): r for r in new})
    out = sorted(by_id.values(), key=lambda r: (_ORDER.get(r["entity"], 9), r["id"]))
    return out, added, stale


def run(pack: str, dry_run: bool = False, root: Path | None = None) -> dict:
    base = root or ROOT / "claims"
    source_id, _ = PACKS[pack]
    c = load(base)
    if c.errors:
        raise SystemExit("✗ مدوّنة معطوبة، لا يُحصد قبل إصلاحها:\n" + "\n".join(c.errors[:10]))
    segments = load_store(source_id)
    rows, stats = harvest(pack, c, segments)
    out = base / pack / f"{source_id.split(':', 1)[1].replace('-', '_')}.sabab.jsonl"
    old = [json.loads(ln) for ln in out.read_text(encoding="utf-8").splitlines() if ln.strip()] if out.exists() else []
    merged, added, stale = merge(old, rows)
    body = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in merged)
    changed = not out.exists() or out.read_text(encoding="utf-8") != body
    if changed and not dry_run:
        out.write_text(body, encoding="utf-8")
    stats.update(added=added, stale=stale, changed=changed, file=str(out.relative_to(base.parent)))
    print(f"— سبب الخلاف في «{pack}» ({source_id}){' [تجربة بلا كتابة]' if dry_run else ''} —")
    print(f"  عبارات السبب في متن الباب: {stats['found']} · رُبطت: {stats['linked']} · "
          f"تُخطّيت: {sum(stats['skipped'].values())}")
    for why, n in sorted(stats["skipped"].items()):
        print(f"    ✗ {n} — {why}")
    print("  الأنواع: " + " · ".join(f"{t}={n}" for t, n in sorted(stats["types"].items())))
    print(f"  صفوفٌ جديدة: {added} · باقيةٌ من قبل بلا تجديد: {stale} · "
          f"{'تغيّر الملف' if changed else 'لا جديد'}{' (لم يُكتب)' if dry_run and changed else ''}: {stats['file']}")
    return stats


def main(argv: list[str]) -> int:
    args = [a for a in argv if not a.startswith("--")]
    pack = args[0] if args else "faraid"
    if pack not in PACKS:
        print(f"✗ لا مصدرَ مسجَّلاً لحصد السبب في «{pack}» (المتاح: {', '.join(PACKS)})")
        return 1
    run(pack, dry_run="--dry-run" in argv)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
