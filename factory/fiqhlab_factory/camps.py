"""كاشفُ **المعسكر الساقط** (INV-12 · D-130 §٤) ووسمُه — حتميٌّ بلا نموذج.

**العلّة:** مسألةٌ خلافيّةٌ يسقط منها قولٌ أو أكثر (ردَّه حَكَمٌ، أو أسقطه `recast`، أو رُفض مقتطفُه عند
الاستخراج فلم يُكتب قطّ) **وحكمُه يخالف كلَّ ما بقي**، فتُشحن بالباقي وحده. فإن كان الباقي حكماً واحداً
عرضته الواجهةُ «الأقوالُ المدخلةُ كلُّها: …» — **اتفاقٌ لا يحمله النصّ**. كشفه الفحصُ في المسألتين
`b289.al_masalah_al_mushtarakah` (سقط التشريكُ عند مالكٍ والشافعيّ وبقي «منتفٍ» وحده) و
`b46.radd_ala_ahl_al_furood` (سقط منعُ الردّ وبقي «ثابت» وحده)، فعُولج **نوعاً لا حالتين**.

**`scan`:** لكلّ مسألةٍ تُشحن (بعد إسقاطات البناء نفسِها) يُقابَل حكمُ كلّ قولٍ ساقطٍ بأحكام الباقي؛
فالساقطُ الذي لا يوافق حكمُه حكماً باقياً **معسكرٌ ساقط**، ويُسمّى سببُ سقوطه من تاريخ دعاواه (ردُّ حَكَم
بسببه · ردُّ إنسان · إسقاطُ `recast` · استبدالُه · تكرارٌ أو نقلٌ في `curate`) أو من بند الطابور الذي
رُفض به مسودّةً، ومعه مقتطفُه وأحكامُ الحكّام عليه في `qa/adjudication/*`. والمسألةُ «توهم الاتفاق» إن
بقي فيها حكمٌ واحد. ⛔ ولا يحكم الكاشفُ أيَّ الساقط صادق: ذاك تصنيفٌ يُكتب في الخطّة بسببه.
⛔ **والقولُ الذي له خَلَفٌ حيٌّ في مسألته ليس ساقطاً** (سطرُ تقاعده «أُعيد ترميزه: <بديل>» أو «أُعيدت
صياغته: <بديل>» أو «مكرَّرٌ لـ<أصل>» أو «نُقل إلى <أصل>»، والخَلَفُ باقٍ في الحزمة): ترميزُه القديمُ هو
الذي أُصلح، فعدُّه معسكراً ساقطاً كان يَسِم مسائلَ أسئلة القيمة (D-128) وسماً كاذباً. أمّا ما سقط بالشرح
الكبير (D-131)، أو بردّ حَكَم، أو بإسقاطٍ مسبَّبٍ بلا بديل، أو سقط خَلَفُه أيضاً، فساقطٌ حقاً.

**`tag`:** يَسِم ما صُنّف «النصُّ لا يحمله» `unformulated:<القول الساقط>` في `tags` (كما يسم `recast drop`)،
فتعرض الواجهةُ «ليس ما هنا حصراً». ⛔ لا يُوسم إلا ما يراه الكاشفُ الآن معسكراً ساقطاً، وبسببٍ مكتوب.
⛔ والمسألةُ الموسومةُ لا تحمل شرحاً (‏`explain.unformulated_guard`): فالتي يربطها شرحٌ تُرفض إلا بـ
`--unlink-explanations` فيُفكّ مفتاحُه من المسألة (والنصُّ باقٍ في المدوّنة، INV-08) ويُسجَّل الفكّ.
⛔ السجلُّ `qa/unformulated_log.jsonl` إلحاقيّ، والإعادةُ بلا أثر (وسمٌ قائمٌ مسجَّلٌ يُتخطّى، وقائمٌ بلا
سطرٍ يُكتب سطرُه وحده)، والمدوّنةُ تُحمَّل قبل الكتابة وبعدها فإن ظهر خطأٌ جديدٌ رُدّت الملفّات.

**المعيارُ الحتميّ للحجب أو الدمج (D-130 §٤):** مسألةٌ بقي فيها **حكمٌ واحد** بعد السقوط وتحقّق فيها واحدٌ من:
(أ) نصُّ قولٍ باقٍ يصفه بالشذوذ (شذّت/شاذّة/شذوذ)؛ (ب) مقتطفُ المعسكر الساقط يحكي إجماعاً أو جمهوراً
(أجمع/الإجماع/الجمهور/أكثر أهل العلم/عامّة أهل العلم)؛ (ج) المعسكرُ الساقط يضمّ مذهباً من الأربعة (بحقله أو
باسم إمامه في `holder`) غائباً عمّا بقي ⇒ **تُدمج في شقيقةٍ تحمل المعسكرين، وإلّا تُحجب** (‏`camp_lost:held`)؛
وإلّا فالوسمُ `unformulated:` يكفي. ⛔ ومعه **حارسُ بناءٍ دائم** (‏`guard`، في `pack.build` لغير dev): مسألةٌ
تحقّق المعيار وهي في الحزمة تمنعها — والوسمُ لا يُعفيها: ملاحظةٌ لا تكفي حين يبقى الشاذّ وحده، أو يسقط
الإجماع، أو يغيب مذهبٌ من الأربعة.

تشغيل: python -m fiqhlab_factory.camps scan <pack> [--json OUT]
        python -m fiqhlab_factory.camps tag <pack> --plan FILE [--unlink-explanations] [--dry-run]
الخطّة: [{"action": "tag", "masala": …, "qawl": "<القول الساقط>", "why": …},
         {"action": "hold", "masala": …, "why": …},
         {"action": "merge", "masala": …, "into": "<الشقيقة>", "duplicates": {"<قولٌ حيّ فيها>": "<مكرَّرُه في الشقيقة>"},
          "why": …}]   — الدمجُ بأداة `curate` (‏`duplicate` ثم `retire_masala`، سابقة D-107)، ثم الحجب، ثم الوسم.
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

from .claims import ROOT, Corpus, load, ruling_key

UNFORMULATED = "unformulated:"   # الوسمُ نفسُه في `recast` و`explain` والواجهة
CAMP_HELD = "camp_lost:held"     # حجبُ مسألةٍ فقدت معسكراً (المعيار أ/ب/ج) — على نسق `value_question:held`
FOUR = ("hanafi", "maliki", "shafii", "hanbali")
SHADH = re.compile("شا?ذ")      # شذّت · شذوذ · شاذّة (بعد التطبيع: «شذ» و«شاذ»)
CONSENSUS = ("اجمع", "الاجماع", "الجمهور", "اكثر اهل العلم", "عامه اهل العلم")   # مطبَّعةً
CLAUSES = {"a": "(أ) الباقي موصوفٌ بالشذوذ", "b": "(ب) الساقطُ يحكي إجماعاً أو جمهوراً",
           "c": "(ج) غاب مذهبٌ من الأربعة"}
EXPLAIN_FIELDS = ("explain_simple_key", "explain_expert_key")   # = `explain.FIELD`
DRAFT_WHYS = ("مقتطف غير موجود في النص (INV-01)", "مقتطف يعبر عنواناً",
              "الصفحة لا تدلّ على الدعوى (يحسمه الإنسان)", "شرط يقرأ متغيّراً ليس من المسألة")
MADHHABS = ("hanafi", "maliki", "shafii", "hanbali", "zahiri", "other")

# سببُ التقاعد من سطر `history` الذي قاعد الدعوى — بترتيبٍ يُقدَّم فيه الأخصّ
CAUSES = (
    ("recast_drop", re.compile(r"أُعيدت صياغته(?: ثم أُسقط نهائياً|: لا قولَ ثابتاً)")),
    ("recast_replaced", re.compile(r"أُعيدت صياغته: qawl:")),
    ("reframe", re.compile(r"أُعيد ترميزه")),
    ("curate_duplicate", re.compile(r"تقاعد: مكرَّرٌ لـ")),
    ("curate_moved", re.compile(r"تقاعد: نُقل إلى")),
    ("sharh_kabir", re.compile(r"تقاعد: .*الشرح الكبير")),      # D-131: المقتطفُ من الشرح لا من متن المغني
    ("hashiya_adawi", re.compile(r"تقاعد: .*حاشية العدوي")),     # D-271: المقتطفُ من حاشية العدوي لا من شرح الخرشي
    ("misreading", re.compile(r"تقاعد: خطأُ قراءةٍ في المقتطف")),  # D-271: خَلَفُها بقراءةٍ مصحَّحة (`readings`)
    ("arbiter_reject", re.compile(r"تحكيمٌ آليّ \([^)]*\): reject")),
    ("human_reject", re.compile(r"مراجعة بشرية \([^)]*\): reject")),
)
# الأصنافُ التي يُسمّي سطرُها **خَلَفاً** للقول (بديلٌ أُعيد ترميزه أو صياغته، أو أصلٌ دُمج فيه أو نُقل إليه)
SUCCEEDED = ("recast_replaced", "reframe", "curate_duplicate", "curate_moved")
_QID = re.compile(r"qawl:[A-Za-z0-9_.]+")


def successors(kind: str, line: str) -> list[str]:
    """الخَلَفُ المسمّى في سطر التقاعد — قبل أوّل « — » (فما بعدها سببٌ قد يذكر أقوالاً أخرى)."""
    if kind not in SUCCEEDED:
        return []
    return [q.rstrip(".") for q in _QID.findall(line.split(" — ", 1)[0])]


class Paths:
    def __init__(self, base: Path | None = None, queue: Path | None = None, adjudication: Path | None = None,
                 log: Path | None = None):
        self.base = base or ROOT / "claims"
        self.queue = queue or ROOT / "qa" / "review_queue.jsonl"
        self.adjudication = adjudication or ROOT / "qa" / "adjudication"
        self.log = log or ROOT / "qa" / "unformulated_log.jsonl"


def _rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def _dump(rows: list[dict]) -> str:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def cause_of(claims: list[dict]) -> tuple[str, str]:
    """(صنفُ السقوط، سطرُ التاريخ الذي قاعده) — من آخر سطرٍ يطابق صنفاً في دعاوى القول."""
    for k in claims:
        for h in reversed(k.get("history", [])):
            for kind, pat in CAUSES:
                if pat.search(h):
                    return kind, h
    return "other", next((h for k in claims for h in reversed(k.get("history", []))), "")


def sheet_verdicts(d: Path) -> tuple[dict, list[dict]] | None:
    """(بنودُ المفتاح، الأحكام) لورقةٍ عمياء في المجلّد `d`، أو None إن لم يكتمل لها مفتاحٌ وأحكام.

    صيغتان: القديمةُ (‏`d/key.json` و`d/verdicts.json`)، والتي يكتبها `adjudicate export` منذ D-111 —
    **المفتاحُ خارج المجلّد** (‏`<d>.key.json` بجواره، فلا يراه الحَكَم) والأحكامُ دفعاتٌ (‏`verdicts_*.json`).
    ⛔ وكانت القراءةُ بالقديمة وحدها، فأحكامُ الأوراق منذ v7 لا يراها `recast` ولا كاشفُ المعسكرات: المتوقَّفُ
    فيه بعد إعادة الصياغة لا يُسقطه `finalize`، ويُسمّى ساقطٌ «بلا حكمٍ عليه» وقد حُكم عليه."""
    key = d / "key.json" if (d / "key.json").exists() else d.parent / f"{d.name}.key.json"
    got = [d / "verdicts.json"] if (d / "verdicts.json").exists() else sorted(d.glob("verdicts_*.json"))
    if not key.exists() or not got:
        return None
    items = json.loads(key.read_text(encoding="utf-8")).get("items", {})
    return items, [v for f in got for v in json.loads(f.read_text(encoding="utf-8"))]


def verdicts_by_qawl(adjudication: Path) -> dict[str, list[dict]]:
    """أحكامُ الأوراق العمياء على كلّ قولٍ حقيقيّ (لا المزوّرات): الورقةُ والحكمُ وسببُه."""
    out: dict[str, list[dict]] = {}
    for d in sorted(p for p in adjudication.glob("*") if p.is_dir()):
        sheet = sheet_verdicts(d)
        if sheet is None:
            continue
        items, got = sheet
        for v in got:
            it = items.get(v.get("id"), {})
            if it.get("kind") == "real":
                out.setdefault(it["qawl"], []).append({"sheet": d.name, "verdict": v.get("verdict"),
                                                       "why": v.get("why", "")})
    return out


def _masala_of(qid: str, masail: set[str]) -> str:
    """مسألةُ مسودّةٍ لم تُكتب: معرّفُ القول = المسألة + المذهب (+ رقم)."""
    parts = qid[len("qawl:"):].split(".")
    while parts and (parts[-1].isdigit() or parts[-1] in MADHHABS):
        parts.pop()
        if f"masala:{'.'.join(parts)}" in masail:
            return f"masala:{'.'.join(parts)}"
    return ""


def _excerpts(ents: dict, claims: list[dict]) -> list[str]:
    return [ents[li].get("excerpt", "") for c in claims for li in c.get("locus_ids", []) if li in ents]


def madhhabs_of(madhhab: str | None, holder: str | None) -> set[str]:
    """المذاهبُ الأربعة في القول: بحقل `madhhab`، أو باسم الإمام أو أصحابه في `holder` (‏`review.IMAMS`)."""
    from .arabic import normalize
    from .review import IMAMS
    h = normalize(holder or "")
    return ({madhhab} & set(FOUR)) | {m for m in FOUR if any(normalize(n) in h for n in IMAMS[m])}


def hold_clauses(remaining: list[dict], lost: list[dict]) -> list[str]:
    """المعيارُ الحتميّ للحجب أو الدمج (D-130 §٤) في مسألةٍ **بقي فيها حكمٌ واحد** بعد السقوط:
    (أ) نصُّ قولٍ باقٍ يصفه بالشذوذ · (ب) مقتطفُ المعسكر الساقط يحكي إجماعاً أو جمهوراً ·
    (ج) المعسكرُ الساقط يضمّ مذهباً من الأربعة غائباً عمّا بقي. وإلّا فالوسمُ يكفي."""
    from .arabic import normalize
    out = []
    if any(SHADH.search(normalize(ex)) for r in remaining for ex in r.get("excerpts", [])):
        out.append("a")
    if any(w in normalize(ex) for f in lost for ex in f.get("excerpts", [f.get("excerpt") or ""]) for w in CONSENSUS):
        out.append("b")
    left = set().union(*(madhhabs_of(r.get("madhhab"), r.get("holder")) for r in remaining))
    gone = set().union(*(madhhabs_of(f.get("madhhab"), f.get("holder")) for f in lost))
    if gone - left:
        out.append("c")
    return out


def findings(c: Corpus, drafts: list[dict] = (), verdicts: dict | None = None, pack: str = "") -> list[dict]:
    """المسائلُ المشحونة في `c` (مدوّنةُ حزمةٍ بعد إسقاطاتها) التي سقط منها معسكرٌ كامل — ممّا في
    `c.origin` (المدوّنة قبل الإسقاط) ومسودّاتِ الطابور المرفوضة. مرتّبةً: ما يوهم الاتفاقَ أوّلاً."""
    origin = c.origin or c
    ents, verdicts = origin.entities, verdicts or {}
    masail = {k for k, t in origin.types.items() if t == "Masala"}
    live = {k for k, t in c.types.items() if t == "Masala"}
    remaining: dict[str, list[dict]] = {}
    for q in c.of("Qawl"):
        remaining.setdefault(q["masala_id"], []).append(q)
    texts = {t.get("key"): t.get("body", "") for t in origin.of("Text") if t.get("lang") == "ar"}

    fallen: dict[str, list[dict]] = {}
    kept = {q["id"] for qs in remaining.values() for q in qs}
    for k, t in origin.types.items():
        if t != "Qawl" or k in kept:
            continue
        q = ents[k]
        claims = [ents[i] for i in q.get("claims", []) if i in ents]
        kind, line = cause_of(claims)
        # ⛔ قولٌ تقاعد وخَلَفُه حيٌّ في مسألته (أُعيد ترميزه أو صياغته، أو دُمج في مكرَّره) لم يسقط معسكرُه:
        #    ترميزُه القديمُ هو الخطأ، والخَلَفُ هو القولُ نفسُه مصحَّحاً. أمّا ما سقط بالشرح الكبير (D-131)
        #    أو بردّ حَكَم أو بإسقاطٍ مسبَّب — أو خَلَفُه ساقطٌ هو أيضاً — فساقطٌ حقاً.
        # ⛔ والخَلَفُ يُطلب في دعاوى القول كلِّها لا في أولاها: القولُ المستعادُ من الشرح (D-148) ثم المعادُ
        #    ترميزُه دعواه الأولى «تقاعد: … الشرح الكبير» والثانيةُ «أُعيد ترميزه: <الخَلَف>»، فكان يُعدّ ساقطاً كذباً
        after = list(dict.fromkeys(s for cl in claims for s in successors(*cause_of([cl])))) or successors(kind, line)
        if any(s in kept and ents.get(s, {}).get("masala_id") == q["masala_id"] for s in after):
            continue
        loci = [ents[li] for cl in claims for li in cl.get("locus_ids", []) if li in ents]
        fallen.setdefault(q["masala_id"], []).append({
            "qawl": k, "source": "corpus", "madhhab": q.get("madhhab"), "holder": q.get("holder", ""),
            "hukm": (q.get("ruling") or {}).get("hukm"), "conditions": (q.get("ruling") or {}).get("conditions"),
            "key": ruling_key(q.get("ruling")), "cause": kind, "detail": line, "successors": after,
            "excerpt": loci[0].get("excerpt", "") if loci else "", "excerpts": _excerpts(ents, claims),
            "page": loci[0].get("page") if loci else None, "verdicts": verdicts.get(k, [])})
    for r in drafts:
        qid = r.get("qawl", "")
        if r.get("why") not in DRAFT_WHYS or (pack and not qid.startswith(f"qawl:{pack}.")) or qid in ents:
            continue
        d = r.get("draft") or {}
        mid = _masala_of(qid, masail)
        if mid:
            ex = d.get("excerpt") or r.get("excerpt", "")
            fallen.setdefault(mid, []).append({
                "qawl": qid, "source": "queue", "madhhab": d.get("madhhab"), "holder": d.get("holder", ""),
                "hukm": d.get("hukm"), "conditions": d.get("conditions"), "cause": "extract_rejected",
                "detail": r.get("why"), "excerpt": ex, "excerpts": [ex], "page": d.get("page"),
                "tries": r.get("reextract_tries", 0), "verdicts": []})

    out = []
    for mid in sorted(live & set(fallen)):
        left = remaining.get(mid, [])
        if not left:
            continue
        # المعسكرُ بالرمز والقيمة معاً (P-012): ساقطٌ بقيمةٍ أخرى معسكرٌ ساقطٌ ولو اتّحد الرمز
        hukms = sorted({ruling_key(q.get("ruling")) for q in left})
        lost = [f for f in fallen[mid] if f["hukm"] and f.get("key", f["hukm"]) not in hukms]
        if not lost:
            continue
        m = c.entities.get(mid, {})
        tags = [t for t in m.get("tags", []) if str(t).startswith(UNFORMULATED)]
        rem = [{"qawl": q["id"], "holder": q.get("holder", ""), "madhhab": q.get("madhhab"),
                "hukm": (q.get("ruling") or {}).get("hukm"), "trust": q.get("trust"),
                "excerpts": _excerpts(c.entities, [c.entities[i] for i in q.get("claims", []) if i in c.entities])}
               for q in sorted(left, key=lambda q: q["id"])]
        out.append({
            "masala": mid, "question": texts.get(m.get("question_key", ""), ""),
            "consensus": len(hukms) == 1, "remaining_hukms": hukms, "remaining": rem,
            "lost": sorted(lost, key=lambda f: f["qawl"]), "tagged": tags,
            "hold": hold_clauses(rem, lost) if len(hukms) == 1 else [],
            "explained": [f for f in EXPLAIN_FIELDS if m.get(f)]})
    out.sort(key=lambda x: (not x["consensus"], bool(x["tagged"]), x["masala"]))
    return out


def scan(pack: str, p: Paths | None = None) -> list[dict]:
    """الكشفُ على مدوّنة الباب كما يبنيها `pack` (بإسقاطاتها)، ومعه الطابورُ وأحكامُ الأوراق العمياء."""
    from .pack import drop_refuted, pack_corpus

    p = p or Paths()
    shipped = pack_corpus(pack, base=p.base)
    drop_refuted(shipped)
    return findings(shipped, _rows(p.queue), verdicts_by_qawl(p.adjudication), pack)


def guard(c: Corpus, drafts: list[dict] = ()) -> list[str]:
    """⛔ حارسُ البناء (غير dev): مسألةٌ تحقّق المعيار (أ/ب/ج) ولم تُحجب (‏`camp_lost:held`) ولم تُدمج
    (‏`merged_into:`) تمنع الحزمة — والوسمُ `unformulated:` لا يُعفيها: ملاحظةٌ لا تكفي حين يبقى الشاذّ وحده،
    أو يسقط الإجماع، أو يغيب مذهبٌ من الأربعة. (المحجوبةُ والمدموجةُ أخرجهما `pack_corpus` قبل هذا.)"""
    return [f"{x['masala']}: بقي فيها حكمٌ واحد ({x['remaining_hukms'][0]}) وسقط معسكرٌ "
            f"({'، '.join(CLAUSES[k] for k in x['hold'])}: {'، '.join(f['qawl'] for f in x['lost'])}) — "
            f"احجبها ({CAMP_HELD}) أو ادمجها في شقيقتها (INV-12)"
            for x in findings(c, drafts) if x["hold"]]


def report(found: list[dict]) -> None:
    n = sum(1 for x in found if x["consensus"] and not x["tagged"])
    h = sum(1 for x in found if x["hold"])
    print(f"— المعسكرُ الساقط: {len(found)} مسألةً مشحونة، منها {n} توهم الاتفاق بلا وسم، و{h} يُحجب أو يُدمج —")
    for x in found:
        mark = "⚠ توهم الاتفاق" if x["consensus"] else "خلافٌ ظاهرٌ ناقص"
        mark += f" · موسومة {len(x['tagged'])}" if x["tagged"] else ""
        mark += f" · يربطها شرح ({len(x['explained'])})" if x["explained"] else ""
        mark += f" · ⛔ يُحجب أو يُدمج {' '.join(CLAUSES[k] for k in x['hold'])}" if x["hold"] else ""
        print(f"\n{x['masala']} [{mark}]\n  السؤال: {x['question'][:140]}")
        print("  الباقي: " + " · ".join(f"{q['holder'] or q['qawl'].rsplit('.', 1)[-1]} {q['hukm']}" for q in x["remaining"]))
        for f in x["lost"]:
            print(f"  ✗ {f['qawl']} ({f['holder'] or f['madhhab']}) {f['hukm']} — {f['cause']}")
            print(f"      {str(f['detail'])[:220]}")
            if f["excerpt"]:
                print(f"      «{f['excerpt'][:200]}»")
            for v in f["verdicts"]:
                print(f"      [{v['sheet']}] {v['verdict']}: {v['why'][:200]}")


def _validate(plan: list[dict], found: dict[str, dict], shipped: Corpus, origin: dict, unlink: bool) -> list[str]:
    """كلُّ بندٍ يُمتحن قبل أيّ كتابة (الكلُّ أو لا شيء). والمطبَّقُ من قبلُ يُقبل كما هو (الإعادةُ بلا أثر)."""
    errs = []
    live_q = {q["id"]: q for q in shipped.of("Qawl")}
    for it in plan:
        act, m, why = it.get("action", "tag"), it.get("masala", ""), str(it.get("why") or "").strip()
        x, tags = found.get(m), (origin.get(m) or {}).get("tags", [])
        where = f"{m} ({act})"
        if not why:
            errs.append(f"{where}: لا بندَ بلا سببٍ مكتوب")
        elif act == "tag":
            q = it.get("qawl", "")
            if f"{UNFORMULATED}{q}" in tags:
                continue
            if x is None or q not in {f["qawl"] for f in x["lost"]}:
                errs.append(f"{where} ⇐ {q}: ليس معسكراً ساقطاً في كشف اليوم — لا يُوسم")
            elif x["explained"] and not unlink:
                errs.append(f"{m}: يربطها شرحٌ ({'، '.join(x['explained'])}) والموسومةُ لا تحمل شرحاً — "
                            "أعد بـ--unlink-explanations بعد مراجعته")
        elif act == "hold":
            if CAMP_HELD in tags:
                continue
            if x is None or not x["hold"]:
                errs.append(f"{where}: لا يحقّق المعيار (أ/ب/ج) في كشف اليوم — الوسمُ يكفيها، فلا تُحجب")
        elif act == "merge":
            into = it.get("into", "")
            if f"merged_into:{into}" in tags:
                continue
            if x is None or not x["hold"]:
                errs.append(f"{where}: لا يحقّق المعيار (أ/ب/ج) في كشف اليوم — لا دمج")
                continue
            if shipped.types.get(into) != "Masala":
                errs.append(f"{where}: الشقيقة {into} ليست مسألةً مشحونة")
                continue
            dup = it.get("duplicates") or {}
            here = {r["qawl"] for r in x["remaining"]}
            if set(dup) != here:
                errs.append(f"{where}: كلُّ قولٍ حيٍّ فيها يُسمّى مكرَّرُه في الشقيقة ({sorted(here)})")
            for a, b in dup.items():
                if (live_q.get(b) or {}).get("masala_id") != into or \
                        live_q[b]["ruling"]["hukm"] != (live_q.get(a) or {}).get("ruling", {}).get("hukm"):
                    errs.append(f"{where}: {b} ليس قولاً حيّاً في الشقيقة بحكم {a}")
            there = {q["ruling"]["hukm"] for q in live_q.values() if q.get("masala_id") == into}
            need = set(x["remaining_hukms"]) | {f["hukm"] for f in x["lost"]}
            if not need <= there:
                errs.append(f"{where}: الشقيقة لا تحمل المعسكرين ({sorted(need - there)} غائب) — احجب بدل الدمج")
        else:
            errs.append(f"{where}: عمليةٌ مجهولة (tag | hold | merge)")
    return errs


def tag(pack: str, plan: list[dict], p: Paths | None = None, dry_run: bool = False,
        unlink_explanations: bool = False, stamp: str | None = None) -> dict:
    """يطبّق خطّة المعسكر الساقط: `merge` (عبر `curate`: تقاعدُ المكرَّر ثم `retire_masala` بـ`merged_into:`)،
    ثم `hold` (وسمُ `camp_lost:held` يُخرجها من الحزمة ويُعدّ في البيان)، ثم `tag` (‏`unformulated:`).
    الكلُّ أو لا شيء، والسجلُّ إلحاقيّ، والإعادةُ بلا أثر. و`dry_run` يطبّق على نسخةٍ مؤقّتة ويقول ما بعدها."""
    p = p or Paths()
    if dry_run:
        return _dry(pack, plan, p, unlink_explanations, stamp)
    from .pack import drop_refuted, pack_corpus

    stamp = stamp or time.strftime("%Y-%m-%d")
    shipped = pack_corpus(pack, base=p.base)
    drop_refuted(shipped)
    found = {x["masala"]: x for x in findings(shipped, _rows(p.queue), verdicts_by_qawl(p.adjudication), pack)}
    origin = (shipped.origin or shipped).entities
    errs = _validate(plan, found, shipped, origin, unlink_explanations)
    if errs:
        raise SystemExit("✗ الخطّةُ مرفوضة ولم يُكتب شيء:\n  " + "\n  ".join(errs))

    files0 = sorted((p.base / pack).glob("*.jsonl"))
    snap = {f: f.read_text(encoding="utf-8") for f in files0}
    q_snap = p.queue.read_text(encoding="utf-8") if p.queue.exists() else None
    before = load(p.base / pack).errors
    logged = {(r.get("masala"), r.get("tag")) for r in _rows(p.log)}
    stats = {"merged": 0, "held": 0, "tagged": 0, "already": 0, "unlinked": 0, "logged": 0}
    lines: list[dict] = []

    def restore(why: list[str]):
        for f, text in snap.items():
            f.write_text(text, encoding="utf-8")
        if q_snap is not None:
            p.queue.write_text(q_snap, encoding="utf-8")
        raise SystemExit("✗ فسدت المدوّنة فرُدّت الملفّات:\n  " + "\n  ".join(why[:10]))

    def line(it: dict, t: str, **extra):
        if (it["masala"], t) in logged and not extra.get("unlinked"):
            return
        logged.add((it["masala"], t))
        x = found.get(it["masala"]) or {}
        lines.append({"date": stamp, "pack": pack, "action": it.get("action", "tag"), "masala": it["masala"], "tag": t,
                      "why": it["why"].strip(), "remaining_hukms": x.get("remaining_hukms"),
                      "clauses": x.get("hold"), **extra, "by": "camps", "machine": True})

    # ١. الدمجُ أوّلاً (الدمجُ قبل الحجب): أدواتُ `curate` نفسُها وبسابقة D-107
    ops = []
    for it in plan:
        if it.get("action") != "merge":
            continue
        if f"merged_into:{it['into']}" in (origin.get(it["masala"]) or {}).get("tags", []):
            stats["already"] += 1
        else:
            ops += [{"op": "duplicate", "qawl": a, "of": b, "why": f"دمجُ {it['masala']} في {it['into']} — {it['why']}"}
                    for a, b in sorted(it["duplicates"].items())]
            ops.append({"op": "retire_masala", "masala": it["masala"], "into": it["into"], "why": it["why"]})
            stats["merged"] += 1
        line(it, f"merged_into:{it['into']}", into=it["into"], duplicates=it["duplicates"])
    try:
        if ops:
            from .curate import apply as curate_apply
            curate_apply(ops, pack, base=p.base, queue_path=p.queue, stamp=stamp)
    except SystemExit as e:
        restore([str(e)])

    # ٢. الحجبُ ثم الوسم — على الملفّات بعد الدمج
    files = {f: _rows(f) for f in sorted((p.base / pack).glob("*.jsonl"))}
    where = {r["id"]: (f, r) for f, rows in files.items() for r in rows if r.get("id")}
    touched = set()
    for it in plan:
        act = it.get("action", "tag")
        if act == "merge":
            continue
        f, m = where[it["masala"]]
        t = CAMP_HELD if act == "hold" else f"{UNFORMULATED}{it['qawl']}"
        # المفتاحُ المفكوك يُحفظ في السجلّ بقيمته: فكٌّ يُعرف ما فُكّ به، ويُعاد ربطُه إن رُفع الوسم أو الحجب
        unlinked = {k: m[k] for k in EXPLAIN_FIELDS if m.get(k)} if (act == "hold" or unlink_explanations) else {}
        if t in m.get("tags", []):
            stats["already"] += 1
        else:
            m["tags"] = sorted(set(m.get("tags", [])) | {t})
            stats["held" if act == "hold" else "tagged"] += 1
            touched.add(f)
        for k in unlinked:
            m.pop(k)
            touched.add(f)
        stats["unlinked"] += len(unlinked)
        extra = {"unlinked": unlinked} if unlinked else {}
        if act == "tag":
            lost = next((y for y in (found.get(it["masala"]) or {}).get("lost", []) if y["qawl"] == it["qawl"]), {})
            extra.update(qawl=it["qawl"], hukm=lost.get("hukm"), cause=lost.get("cause"))
        line(it, t, **extra)
    for f in touched:
        f.write_text(_dump(files[f]), encoding="utf-8")
    fresh = [e for e in load(p.base / pack).errors if e not in before]
    if fresh:
        restore(fresh)
    stats["logged"] = len(lines)
    if lines:
        p.log.parent.mkdir(parents=True, exist_ok=True)
        with p.log.open("a", encoding="utf-8") as fh:
            fh.write(_dump(lines))
    print(f"✓ خطّةُ المعسكر الساقط: {stats}")
    return stats


def _dry(pack: str, plan: list[dict], p: Paths, unlink: bool, stamp: str | None) -> dict:
    """التجربة: نسخةٌ مؤقّتة من `claims/` والطابور والسجلّ، يُطبَّق عليها، ويُقال ما يبقى بعدها — ولا يُمسّ الأصل."""
    import shutil
    import tempfile
    from .pack import drop_refuted, pack_corpus

    with tempfile.TemporaryDirectory() as tmp:
        t = Paths(base=Path(tmp) / "claims", queue=Path(tmp) / "queue.jsonl", adjudication=p.adjudication,
                  log=Path(tmp) / "log.jsonl")
        shutil.copytree(p.base, t.base)
        for a, b in ((p.queue, t.queue), (p.log, t.log)):
            if a.exists():
                shutil.copy(a, b)
        stats = tag(pack, plan, t, unlink_explanations=unlink, stamp=stamp)
        shipped = pack_corpus(pack, base=t.base)
        drop_refuted(shipped)
        after = findings(shipped, _rows(t.queue), {}, pack)
        stats["after_untagged"] = [x["masala"] for x in after if x["consensus"] and not x["tagged"]]
        stats["after_guard"] = guard(shipped, _rows(t.queue))
        stats["after_held"] = len(shipped.camp_held)
    print(f"✓ (تجربة على نسخةٍ مؤقّتة — لم يُكتب في claims/ ولا qa/ شيء) بعد الخطّة: "
          f"وهمٌ بلا وسم {len(stats['after_untagged'])} {stats['after_untagged']} · "
          f"حارسُ البناء {len(stats['after_guard'])} · محجوبةٌ {stats['after_held']}")
    return stats


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] not in ("scan", "tag"):
        print(__doc__)
        return 2
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    if argv[0] == "scan":
        found = scan(argv[1])
        report(found)
        if "--json" in opts:
            Path(opts["--json"]).write_text(json.dumps(found, ensure_ascii=False, indent=1), encoding="utf-8")
        return 0
    plan = json.loads(Path(opts["--plan"]).read_text(encoding="utf-8"))
    tag(argv[1], plan, dry_run="--dry-run" in argv, unlink_explanations="--unlink-explanations" in argv)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
