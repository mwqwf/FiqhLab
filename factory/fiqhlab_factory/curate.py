"""تصحيحُ المدوّنة الحتميّ بلا نموذج (D-105 ← D-107): نقلُ قولٍ وتقاعدُ مكرَّرٍ ودمجُ مسألتين وفكُّ متغيّرٍ مشترك.

**لماذا أداة:** كلُّ تصحيحٍ هنا يلمس معرّفاتٍ دخلت `claims/ids.lock`، وINV-08 يمنع محوَها أو تغييرها.
فالتصحيحُ لا يكون إلا بآليّات المخطط نفسه، وهذه هي، في موضعٍ واحدٍ مختبَر:

- **نقلُ قول** (‏`rehome`): إلى مذهبٍ آخر (D-021: «الخرقي» من الأصحاب ⇐ `other`) أو إلى مسألةٍ أخرى
  (دمج). القولُ لا حالةَ له في المخطط (D-101)، فيُكتب **قولٌ جديدٌ بمعرّفٍ جديد** ودعوى جديدة على
  الموضع نفسه، وتُقاعَد دعوى القديم (‏`retired`) بسطرٍ في `history` — فيصير القديمُ R0 كلُّ دعاواه
  متقاعدة، ويُخرجه `pack.drop_rejected` من الحزمة، ويبقى في `claims/` للتاريخ.
- **تقاعدُ مكرَّر** (‏`duplicate`): قولٌ هو نفسُه قولٌ آخرُ بموضعٍ مكرَّرٍ في الطبعة ⇐ تُقاعَد دعاواه.
- **تقاعدُ مسألة** (‏`retire_masala`): `status: retired` ووسمُ `merged_into:<الباقية>`، ولا يُقبل
  ما دام لها قولٌ حيّ. و`pack.drop_unshippable_masail` يُخرجها من الحزمة.
- **رتبةٌ في المذهب** (‏`rank`): `riwaya`/`wajh` وحدهما، حين يقولهما نصُّ المقتطف (لا `mashhur` ولا
  `mutamad`: تلك لا تُقال إلا لقول R3+).
- **فكُّ متغيّرٍ مشترك** (‏`split_var`): مسألةٌ قرأت تعريفَ متغيّرِ مسألةٍ أخرى لتصادم المفتاح في القطعة
  (انظر `extract.run`) ⇐ متغيّرٌ خاصٌّ بها بالمعرّف الذي يكتبه الاستخراجُ اليوم، وتُعاد شروطُها إليه.

- **إعادةُ صياغة سؤال قيمةٍ ثنائياً** (‏`reframe`، D-128): سؤالٌ بـ«أم» («الثلثان أم النصف؟») رُمِّز بحكمٍ
  ثنائيّ فجاء المعسكران المتضادّان كلاهما THABIT ⇒ «اتفاقٌ» في الواجهة وتمرينٌ جوابه خاطئ. يُعاد نصُّ
  السؤال بلغتيه ثنائياً («هل فرضُ البنتين الثلثان؟») في مفتاحه نفسه (‏`review` يشتقّ المفتاح `.q` بالعُرف،
  فلا مفتاحَ جديد)، و`provenance: machine` بصدق؛ ثم **كلُّ قولٍ يتغيّر رمزُه قولٌ جديدٌ بمعرّفٍ جديد R0**
  (INV-08): دعواه الأصليّة على الموضع نفسه `disputed` بلا مدقّق، وبندُ طابورٍ «النموذج الثاني لم يوافق»
  فيلتقطه `adjudicate export` في ورقةٍ عمياء؛ ودعاوى التعاضد (‏`deterministic:corroborate*`) لا تُنقل —
  شهدت على الرمز القديم، وحملُها `disputed` كان سيُفعّلها بحكمٍ لم يرَ موضعها. والقديمُ تُقاعَد دعاواه بسببه.
  والقولُ المركّب الذي لا يُقال برمزٍ واحد يُسقَط (‏`drop`) ويُوسم `unformulated:` كما في `recast`.
  وإن كانت المسألةُ مشروحةً فُكّ ربطُ شرحها (بُني على الحقائق القديمة).
- **حجبُ سؤال قيمةٍ لم يُصَغ بعد** (‏`hold`): وسمُ `value_question:held` في `tags` ⇐ `pack` يُخرجها من
  الحزمة ويعدّها في البيان (‏`value_question_held`)، وحارسٌ يمنع تسرّبها. طريقُها P-012.

- **قيمةُ الجواب** (‏`valuate`، P-012 · D-147): سؤالُ قيمةٍ («ما مقدار ما يوقف للحمل؟») رمّز المستخرجُ جوابَه
  قيداً على متغيّرٍ معدود (‏`reserved_shares = four_children`) والرمزُ واحدٌ للجميع. يُنقل الجوابُ من القيد إلى
  `ruling.value = {var, value}` ويصير دورُ المتغيّر `jawab`، ويُحذف من قيد كلّ قولٍ حيٍّ ومن صفّ جدوله.
  ⛔ **قاعدةُ المعرّف (INV-08):** القيمةُ هنا **مشهودةٌ في القيد المحكوم نفسِه** فالقولُ هو هو: المعرّفُ نفسُه وسطرٌ في
  `history` كلّ دعوى حيّة، ولا R0 ولا طابور. أمّا قيمةٌ تُضاف الآن لقولٍ لم يقرأ المتغيّر فقولٌ جديد R0 بورقةٍ
  عمياء (المرحلة 2) — فترفضه هذه الأداة. ونصوصُ القيم تُصحَّح بلفظ المقتطف (‏`value_texts`) بـ`machine` بصدق.
  وقيمةٌ كتبها المستخرجُ في القيد المحكوم وأسقطها من `values` (فلا يصدق القيدُ أبداً) تُضاف بـ`add_values` بنصّيها —
  مشهودةٌ بحرفها في القيد، فلا قولَ جديد (D-1xx-held-g3).
- **تقاعدُ دعوى سبب الخلاف** (‏`retire_sabab`، D-231): سببٌ لا تصرّح به الصفحة (حجّةُ أحد الطرفين أو حكايةُ الخلاف)
  تُقاعَد دعاواه بسطرٍ في `history` على نسق الأقوال، ويبقى الكيانُ بمعرّفه في `claims/` (INV-08)، ويُخرجه
  `pack.drop_retired_sabab` من الحزمة بدعاواه ومواضعه المنفردة — فلا يمنع `unverified_sabab` شحنَ المسألة بعده،
  ولا تُحجب مسألةٌ كاملةٌ لعيبٍ في سطر سببها (D-223). ويُفكّ ربطُ شرح المسألة.
- **رفعُ الحجب** (‏`release`): يُنزع `value_question:held` و`camp_lost:held` (لا غيرُهما) **إن سكتت الحرّاسُ** عن
  المسألة بعد نزعه: متغيّرُ الرأي وبنيةُ القيمة والمعسكرُ الساقط والسؤالُ المركّب وصنفُ الرمز والتفصيلُ والقائل.
  وإلا رُدّت الملفّات كما كانت بأسماء ما نطق. ⛔ ولا يُغني عن التعداد البصريّ: الدعاوى المرفوعةُ عنها الحجبُ
  خارج الورقة الشاملة فتمنع `audit_gate` البناءَ حتى تُحكَم.

- **إضافةُ متغيّرٍ شرطيّ** (‏`add_var`، بعد D-147): قولٌ مركّبٌ يفصّل حكمَه بواقعةٍ ليست من متغيّرات مسألته
  («إن فرّق بينهما بعد أن تلاعنا ثلاثاً وقعت الفرقة… وإن فرّق قبل ذلك لم تقع») فرُدّت دعواه برمزٍ واحد. يُضاف
  متغيّرٌ منطقيٌّ جديد (معرّفُه من باب المسألة وقطعتها، ونصّا اسمه بلغتيه `machine` بصدق، ودورُه واقعةٌ
  `shart`/`mani`/`sabab` — لا `jawab`) ⇐ ثم **كلُّ قولٍ يقرؤه قولٌ جديدٌ R0** (‏`recast.fresh_id`، INV-08) على
  **موضعٍ قائمٍ** لدعوى في المسألة نفسها بمقتطفه الحرفيّ (لا موضعَ جديد هنا، INV-01)، ودعواه `disputed` بلا مدقّق
  وبندُ طابورٍ «النموذج الثاني لم يوافق» ⇐ ورقةٌ عمياء. والسلفُ المسمّى (‏`succeeds`) لا يُمسّ ولا يُقبل إن بقيت له
  دعوى حيّة (ذاك `reframe`). ⛔ **والأقوالُ الحيّة الأخرى لا تُمسّ:** قيدٌ لا يقرأ المتغيّر يصدق على قيمتيه معاً
  كما كان، فلا يتغيّر معناها؛ ويُمتحن الجديدُ **كأنه قُبل** والمسألةُ كأنّ حجبها رُفع: الاتّساقُ، ومتغيّرُ الرأي
  (لا يصير الجديدُ مفرِّقاً للقائلين بحكمٍ واحد فيوهم اتفاقاً)، والتفصيلُ والقائلُ وصنفُ الرمز — وإلا رُدّت الملفّات.
  ولا يرفع الحجبَ: ذاك `release` بعد التحكيم.
  **وفي مسألةٍ جوابُها قيمة** (D-170): كلُّ قولٍ جديدٍ يحمل `value` من متغيّر جوابها (وإلا رُفض: حارسُ
  `value`)، وقيمٌ تُضاف الآن لأقوالٍ جديدة بـ`jawab_values` بنصّيها بلغتين (‏`machine`). و**`replace`**: قولٌ حيٌّ
  يفصّل نصُّه حكمَه بالواقعة الجديدة («إن كان دفع بقضاء … وإن كان بغير قضاء …») يخلفه قولان جديدان يسمّيانه
  `succeeds` ⇐ تُقاعَد دعاواه «أُعيد ترميزه: قسمه المتغيّر إلى …» كما في `reframe`، ولا يُستبدَل قولٌ بلا خَلَف.

- **تصحيحُ رسم القائل** (‏`holder`، D-306 · P-019 ج1): قولٌ جديدٌ بمعرّفٍ جديد والقائلِ المصحَّح على المواضع نفسها،
  ودعاوى القديم تتقاعد بسطرٍ في `history` (INV-08)، بشرط `was` (القائلُ القائم حرفاً) و`why` و`witness`، ويمرّ الجديدُ
  بحارس القائل D-134 بالإعفاء المعلَن في الخطّة وحده (‏`exempt` ⇐ `qa/lint/holder_exempt.jsonl`).
- **قولٌ جديدٌ من موضعٍ جديد** (‏`add_qawl`، D-306 · P-019 ج2): روايةٌ عن قائلٍ في كتابٍ مسجَّل (كتابُ آثار) لا قولَ لها ⇐
  موضعٌ يُطلب مقتطفُه حرفاً في المخزن (INV-01، ولا لفظَ قرآنيّ INV-14) وقولٌ R0 ودعوى `disputed` إلى ورقةٍ عمياء،
  ولا يُمسّ قولٌ قائم.

- **قسمةُ سؤال وصفٍ محجوب** (D-151 §٤ ← D-160): «ما حالاتُ…؟» لا يُجاب برمز ⇐ `new_masala` يكتب مسألةَ «هل»
  جديدةً محجوبةً (‏`value_question:held` · `split_from:`) بنصّيها بلغتين بلا قول، وأقوالُها بـ`recast ingest` (`add`)؛
  ثم `split_masala` يُقاعد الأصلَ بوسم `split_into:` لكلّ مسألةٍ قامت مقامه، ودعاوى أقواله R0 بسببها.

⛔ **والرتبةُ لا تُكتب باليد:** بعد كل تطبيقٍ تُحسب للأقوال الملموسة بـ`trust.compute_rank` وحده
(لا تُرفع رتبةُ غيرها)، ويُكتب صفُّ جدول القرار للقول الجديد الذي فوق R0.
⛔ **وإن فسدت المدوّنة رُدّت الملفّات كما كانت.** والتطبيقُ معادٌ بلا أثر (idempotent).

تشغيل: python -m fiqhlab_factory.curate apply [<pack>] [--plan FILE] [--dry-run]   # افتراضاً qa/curation.jsonl
        ثم: python -m fiqhlab_factory.claims --lock
        `--dry-run` يطبّق على نسخةٍ مؤقّتةٍ من `claims/` والطابور ويطبع ما كان سيحدث، ولا يكتب في الحقيقية شيئاً.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

from .claims import ROOT, expr_vars, load

PLAN = ROOT / "qa" / "curation.jsonl"
QUEUE = ROOT / "qa" / "review_queue.jsonl"
RETIRED_ITEM = "بند متقاعد: قولُه مكرَّرٌ دُمج في غيره (D-107)"
RANKS_FROM_TEXT = ("riwaya", "wajh", "qawl")  # «qawl»: قولا الإمام نصّاً («أحد قولي الشافعي») — لا رواية ولا وجه
HELD = "value_question:held"        # سؤالُ قيمةٍ لم يُصَغ ثنائياً بعد: لا يُشحن (D-128 ← P-012)
UNFORMULATED = "unformulated:"      # كما في `recast`: أُسقط من المسألة قولٌ لا يُقال برمزٍ واحد (INV-12)
REFRAME_WRITER = "anthropic:claude-agent"   # كاتبُ خطّة الترميز الجديد — يُسجَّل في `extractor` بصدق
REFRAME_VERSION = "curate.reframe.v1"
REFRAME_MARK = "أُعيد ترميزه"       # علامةُ التقاعد في `history`
EXPLAIN_FIELDS = ("explain_simple_key", "explain_expert_key")
DROPPED_VAR = "dropped_var:"        # متغيّرُ رأيٍ حُذف من قيود الأقوال الحيّة بـ`reframe`؛ لا يُشحن مع المسألة
ADD_VAR_VERSION = "curate.add_var.v1"   # نسخةُ كاتب القول الجديد في `extractor.version`: بها يعدّه `recast.born` مولوداً
ADD_VAR_MARK = "وُلد بإضافة المتغيّر"     # علامةُ ميلاده في `history`


class Store:
    """ملفّاتُ باب بصفوفها وترتيبها، وفهرسٌ بالمعرّف."""

    def __init__(self, base: Path, pack: str):
        self.base, self.pack = base, pack
        self.files: dict[Path, list[dict]] = {
            f: [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
            for f in sorted((base / pack).glob("*.jsonl"))}
        lock = base / "ids.lock"
        self.taken = set(lock.read_text(encoding="utf-8").split()) if lock.exists() else set()
        self.taken |= {r["id"] for rows in self.files.values() for r in rows if r.get("id")}

    def find(self, id_: str, entity: str | None = None) -> tuple[Path, dict]:
        for f, rows in self.files.items():
            for r in rows:
                if r.get("id") == id_ and (entity is None or r.get("entity") == entity):
                    return f, r
        raise SystemExit(f"لا كيان {id_} في claims/{self.pack}")

    def all(self, entity: str):
        return [r for rows in self.files.values() for r in rows if r.get("entity") == entity]

    def fresh_qawl_id(self, masala_id: str, madhhab: str) -> str:
        """معرّفٌ جديدٌ لم يُستعمل قطّ (ولا في ids.lock): INV-08 يمنع إعادة معرّفٍ متقاعد."""
        base = f"qawl:{masala_id[len('masala:'):]}.{madhhab}"
        n, qid = 1, base
        while qid in self.taken:
            n += 1
            qid = f"{base}.{n}"
        self.taken.add(qid)
        return qid

    def drop_table_rows(self, qid: str) -> None:
        for f, rows in self.files.items():
            out = []
            for r in rows:
                if r.get("entity") == "DecisionTable" and any(x.get("qawl_id") == qid for x in r.get("rows", [])):
                    r = dict(r, rows=[x for x in r["rows"] if x.get("qawl_id") != qid])
                    if not r["rows"]:
                        continue
                out.append(r)
            self.files[f] = out


def _live(store: Store, q: dict) -> list[dict]:
    """دعاوى القول غيرُ المتقاعدة (نشطةً كانت أو مختلفاً فيها)."""
    claims = [store.find(cid, "Claim")[1] for cid in q.get("claims", [])]
    return [k for k in claims if k.get("status") != "retired"]


def rehome(store: Store, op: dict, stamp: str, queue: list[dict]) -> str | None:
    """قولٌ جديدٌ بمذهبه أو مسألته الصحيحة، ودعوى جديدةٌ على المواضع نفسها؛ والقديمُ تُقاعَد دعاواه."""
    _, q = store.find(op["qawl"], "Qawl")
    live = _live(store, q)
    if not live:
        return None  # طُبّق من قبل
    if q.get("rationale_key"):
        raise SystemExit(f"{q['id']}: للقول نصُّ تعليلٍ — نقلُه يحتاج مفتاحاً جديداً، ولا تفعله هذه الأداة")
    target = op.get("masala", q["masala_id"])
    tf, tm = store.find(target, "Masala")
    if tm.get("status") == "retired":
        raise SystemExit(f"{target}: لا يُنقل قولٌ إلى مسألةٍ متقاعدة")
    madhhab = op.get("madhhab", q["madhhab"])
    new_qid = store.fresh_qawl_id(target, madhhab)
    why = op.get("why", "")
    new_claims = []
    for k in live:
        lid = k["locus_ids"][0]
        ncid = "claim:" + hashlib.sha1(f"{lid}|{new_qid}".encode()).hexdigest()[:16]   # كما في `claim_rows`
        new_claims.append(dict(k, id=ncid, subject_ref=new_qid,
                               history=k.get("history", []) + [f"{stamp} نُقل من {q['id']}: {why}"]))
        k["status"] = "retired"
        k["history"] = k.get("history", []) + [f"{stamp} تقاعد: نُقل إلى {new_qid} — {why}"]
        store.taken.add(ncid)
    nq = dict(q, id=new_qid, masala_id=target, madhhab=madhhab, claims=[k["id"] for k in new_claims], trust="R0")
    need = expr_vars(q["ruling"]["conditions"]) - set(tm.get("variables", []))
    if need:  # شرطُ القول يقرأ متغيّرَ مسألته الأولى: يصير من متغيّرات الباقية
        tm["variables"] = sorted(set(tm.get("variables", [])) | need)
    store.files[tf] += new_claims + [nq]
    store.drop_table_rows(q["id"])
    for r in queue:  # بندُ النزاع يتبع القولَ بسبب اعتراضه، فلا يصير يتيماً ولا يُعاد بلا سبب
        if r.get("qawl") == q["id"] and r.get("why") == "النموذج الثاني لم يوافق":
            r["qawl"], r["moved_from"] = new_qid, q["id"]
    return new_qid


HOLDER_MARK = "صُحّح رسمُ القائل"   # علامةُ `holder` في `history` (D-306 · P-019 ج1)


def holder_line(statement: str, old: str, new: str) -> str:
    """عبارةُ الدعوى «القائل: الرمز» بالقائل المصحَّح — ولا تُمسّ عبارةٌ لا تبدأ بالقائل القديم (عبارةُ P-013 المشتركة)."""
    head, sep, tail = (statement or "").rpartition(":")
    return f"{new}{sep}{tail}" if sep and head.strip() == old.strip() else statement


def reholder(store: Store, op: dict, stamp: str, queue: list[dict]) -> dict | None:
    """تصحيحُ رسم القائل (D-306 · P-019 ج1): قولٌ جديدٌ بالقائل المصحَّح على المواضع نفسها، ودعاوى القديم تتقاعد.

    القائلُ جزءٌ من القول، والمعرّفُ مقفل (INV-08)، فلا يُكتب فوقه: يُكتب قولٌ بمعرّفٍ جديد (`fresh_qawl_id`) ودعاوى
    جديدة على المواضع نفسها بعبارةٍ بالقائل المصحَّح، وتُقاعَد دعاوى القديم بسطرٍ في `history` — على نسق `rehome`.
    ⛔ لا يُقبل بلا `was` يطابق القائلَ القائم حرفاً (فلا يُطبَّق على قولٍ تغيّر)، ولا بلا `why` ولا `witness`
    (الشاهدُ من نصّ المصدر نفسه أو صورة ورقته)، ولا لمذهبٍ أو مسألةٍ غيرِ ما للقول (ذاك `rehome`).
    و`exempt`: علَمٌ مصحَّحٌ لا يرد بلفظه في المخزن لعطب القراءة نفسه ⇐ سطرُ إعفاءٍ بدعواه الجديدة في
    `qa/lint/holder_exempt.jsonl` (يكتبه `main` بعد التطبيق) بالسبب والشاهد."""
    _, q = store.find(op["qawl"], "Qawl")
    live = _live(store, q)
    if not live:
        return None  # طُبّق من قبل
    old, new = (q.get("holder") or "").strip(), str(op.get("holder") or "").strip()
    for need in ("why", "witness"):
        if not str(op.get(need) or "").strip():
            raise SystemExit(f"{q['id']}: تصحيحُ القائل بلا «{need}» — لا تصحيحَ بلا سببٍ وشاهد")
    if str(op.get("was") or "").strip() != old:
        raise SystemExit(f"{q['id']}: القائلُ القائم «{old}» غيرُ «{op.get('was')}» في الخطّة — لا يُطبَّق على قولٍ تغيّر")
    if not new or new == old:
        raise SystemExit(f"{q['id']}: القائلُ المصحَّح فارغٌ أو هو القائم نفسه")
    if q.get("rationale_key"):
        raise SystemExit(f"{q['id']}: للقول نصُّ تعليلٍ — تصحيحُه يحتاج مفتاحاً جديداً، ولا تفعله هذه الأداة")
    new_qid = store.fresh_qawl_id(q["masala_id"], q["madhhab"])
    why = f"{HOLDER_MARK} «{old}» ⇐ «{new}»: {op['why']} — الشاهد: {op['witness']}"
    new_claims = []
    for k in live:
        lids = k["locus_ids"]
        # المعرّفُ بطريقة المشروع: sha1 للمواضع والقول (‏`claim_rows` للدعوى ذات الموضع، و`pair_claim` للتعاضد)
        ncid = "claim:" + hashlib.sha1(f"{'|'.join(lids)}|{new_qid}".encode()).hexdigest()[:16]
        new_claims.append(dict(k, id=ncid, subject_ref=new_qid, statement=holder_line(k.get("statement", ""), old, new),
                               history=k.get("history", []) + [f"{stamp} وُلد من {q['id']}: {why}"]))
        k["status"] = "retired"
        k["history"] = k.get("history", []) + [f"{stamp} تقاعد: {why} — خلفُه {new_qid}"]
        store.taken.add(ncid)
    f, _ = store.find(q["id"], "Qawl")
    nq = dict(q, id=new_qid, holder=new, claims=[k["id"] for k in new_claims], trust="R0")
    store.files[f] += new_claims + [nq]
    store.drop_table_rows(q["id"])
    for r in queue:
        if r.get("qawl") == q["id"] and r.get("why") == "النموذج الثاني لم يوافق":
            r["qawl"], r["moved_from"] = new_qid, q["id"]
    exempt = [{"claim": k["id"], "name": x["name"], "leaf": x["leaf"], "why": why, "verified": x["verified"]}
              for k in new_claims for x in op.get("exempt", [])]
    return {"old": q["id"], "new": new_qid, "claims": [k["id"] for k in new_claims], "exempt": exempt}


ADD_QAWL_VERSION = "curate.add_qawl.v1"
ADD_QAWL_MARK = "وُلد من موضعٍ جديد"   # علامةُ `add_qawl` في `history`
SEGMENTS = None   # (المصدر) ⇐ مقاطعُ المخزن؛ يُبدَّل في الاختبار وإلا `trust.load_store`


def add_qawl(store: Store, op: dict, stamp: str, queue: list[dict]) -> dict | None:
    """قولٌ جديدٌ R0 من **موضعٍ جديد** في مصدرٍ مسجَّل (D-306 · P-019 ج2) — كروايةٍ ثانيةٍ عن قائلٍ في كتاب آثار.

    `add_var` يكتب قولاً جديداً على موضعٍ قائمٍ في مسألته وحده؛ وهذا يكتب الموضعَ نفسَه أيضاً: المقتطفُ يُطلب في متن
    المؤلّف بصفحته (وجزئه إن كان) في المخزن ويُكتب برسمه هناك حرفاً (INV-01 · `trust.verify_locus`)، والدعوى `disputed`
    بلا مدقّق وبندُ طابورٍ «النموذج الثاني لم يوافق» ⇐ ورقةٌ عمياء (‏`adjudicate export`)، ولا رتبةَ قبلها.
    ⛔ لا يُمسّ قولٌ قائم (الروايةُ الأولى تبقى كما هي)، ولا يُقبل بلا `why` و`witness`، ولا مقتطفٌ فيه لفظٌ قرآنيّ
    (INV-14)، ولا مسألةٌ متقاعدة، ولا قيدٌ على ما ليس من متغيّراتها. ومعادٌ بلا أثر: القولُ نفسُه بموضعه لا يُكتب مرّتين."""
    from .arabic import literal, normalize
    from .extract import HUKMS, MADHHABS, extractor_family, locus_id
    from .quran_guard import find as quran_find
    from .recast import fresh_id
    from .review import DISPUTE
    from .trust import excerpt_hash, load_store, verify_locus
    mf, m = store.find(op["masala"], "Masala")
    if m.get("status") == "retired":
        raise SystemExit(f"{m['id']}: لا يُكتب قولٌ في مسألةٍ متقاعدة")
    madhhab, hukm, holder = op.get("madhhab"), op.get("hukm"), str(op.get("holder") or "").strip()
    cond = op.get("conditions") or {"const": True}
    if madhhab not in MADHHABS or hukm not in HUKMS or not holder:
        raise SystemExit(f"{m['id']}: مذهبٌ أو حكمٌ غيرُ مسموح أو قائلٌ مفقود ({madhhab!r}, {hukm!r}, {holder!r})")
    for need in ("why", "witness"):
        if not str(op.get(need) or "").strip():
            raise SystemExit(f"{m['id']}: قولٌ جديدٌ بلا «{need}» — لا قولَ بلا سببٍ وشاهد")
    if expr_vars(cond) - set(m.get("variables", [])):
        raise SystemExit(f"{m['id']}: القيدُ يقرأ ما ليس من متغيّرات المسألة")
    loc = op.get("locus") or {}
    sid, page, vol, ex = loc.get("source"), loc.get("page"), loc.get("vol"), str(loc.get("excerpt") or "").strip()
    sources = {r["id"] for f in sorted((store.base / "common").glob("*.jsonl"))
               for r in (json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip())
               if r.get("entity") == "Source"}
    if sid not in sources:
        raise SystemExit(f"{sid!r}: مصدرٌ غيرُ مسجَّل في claims/common (INV-01)")
    if not isinstance(page, int) or len(ex) < 15:
        raise SystemExit(f"{m['id']}: الموضعُ يحتاج صفحةً عدديّة ومقتطفاً حرفيّاً")
    if quran_find(ex):
        raise SystemExit(f"{m['id']}: في المقتطف لفظٌ قرآنيّ — اختر مقتطفاً يتجنّبه (INV-14)")
    segs = (SEGMENTS or load_store)(sid)
    needle = normalize(ex)
    hits = [s for s in segs if s.get("page") == page and (vol is None or s.get("vol") == vol)
            and s.get("origin", "author") == "author" and needle in normalize(s["text"])]
    if len(hits) != 1:
        raise SystemExit(f"{m['id']}: المقتطفُ في متن المؤلّف ص{page}{f' ج{vol}' if vol else ''}: "
                         f"{'غائب' if not hits else 'ملتبسٌ في أكثرَ من مقطع'}")
    seg = hits[0]
    shown = literal(needle, seg["text"]) or ex
    lid = locus_id(sid, page, shown)
    locus = {"entity": "Locus", "id": lid, "source_id": sid, "path": seg["path"][:1],
             **({"vol": seg["vol"]} if seg.get("vol") is not None else {}), "page": page,
             "excerpt": shown, "excerpt_hash": excerpt_hash(shown)}
    if why := verify_locus(locus, segs):
        raise SystemExit(f"{m['id']}: {why}")
    ruling = {"hukm": hukm, "conditions": cond}
    for q in store.all("Qawl"):
        if q["masala_id"] == m["id"] and q.get("holder") == holder and q["ruling"] == ruling and any(
                lid in store.find(k, "Claim")[1].get("locus_ids", []) for k in q.get("claims", [])):
            return None   # طُبّق من قبل
    nq = fresh_id(f"qawl:{m['id'][len('masala:'):]}.{madhhab}", store.taken)
    ncid = "claim:" + hashlib.sha1(f"{lid}|{nq}".encode()).hexdigest()[:16]   # كما في `claim_rows`
    if ncid in store.taken:
        raise SystemExit(f"{ncid}: معرّفُ دعوى مستعملٌ من قبل (INV-08)")
    store.taken.add(ncid)
    note = f"{op['why']} — الشاهد: {op['witness']}"
    claim = {"entity": "Claim", "id": ncid, "kind": "attribution", "subject_ref": nq,
             "statement": f"{holder}: {hukm}", "locus_ids": [lid],
             "extractor": {"model": REFRAME_WRITER, "version": ADD_QAWL_VERSION, "run": f"curate:{stamp}"},
             **({"extractor_family": fam} if (fam := extractor_family(REFRAME_WRITER)) else {}),
             "verifier": {"models": [], "agree": False}, "trust": "R0", "status": "disputed",
             "history": [f"{stamp} {ADD_QAWL_MARK} ({sid} ص{page}): {note} — ينتظر تحكيماً أعمى"]}
    nqr = {"entity": "Qawl", "id": nq, "masala_id": m["id"], "madhhab": madhhab, "holder": holder,
           "rank_in_madhhab": "unknown", "ruling": ruling, "trust": "R0", "claims": [ncid]}
    have_locus = any(r.get("id") == lid for rows in store.files.values() for r in rows)
    store.files[mf] += ([] if have_locus else [locus]) + [claim, nqr]
    queue.append({"why": DISPUTE, "qawl": nq, "excerpt": shown, "added_qawl": sid, "model": REFRAME_WRITER,
                  "verifier": {"agree": False, "why": f"قولٌ جديدٌ من موضعٍ جديد ({sid} ص{page}) — يُحكَّم بورقةٍ عمياء"}})
    for f in EXPLAIN_FIELDS:   # الشرحُ بُني على أقوالها قبله
        m.pop(f, None)
    return {"qawl": nq, "claim": ncid, "locus": lid}


def duplicate(store: Store, op: dict, stamp: str, queue: list[dict]) -> bool:
    _, q = store.find(op["qawl"], "Qawl")
    store.find(op["of"], "Qawl")
    live = _live(store, q)
    for k in live:
        k["status"] = "retired"
        k["history"] = k.get("history", []) + [f"{stamp} تقاعد: مكرَّرٌ لـ{op['of']} — {op.get('why', '')}"]
    store.drop_table_rows(q["id"])
    for r in queue:
        if r.get("qawl") == q["id"] and r.get("why") == "النموذج الثاني لم يوافق":
            r.update(why=RETIRED_ITEM, was="النموذج الثاني لم يوافق", of=op["of"])
    return bool(live)


def retire_masala(store: Store, op: dict, stamp: str) -> bool:
    _, m = store.find(op["masala"], "Masala")
    _, into = store.find(op["into"], "Masala")
    if m.get("status") == "retired":
        return False
    if into.get("status") == "retired":
        raise SystemExit(f"{op['into']}: لا دمجَ في مسألةٍ متقاعدة")
    alive = [q["id"] for q in store.all("Qawl") if q["masala_id"] == m["id"] and _live(store, q)]
    if alive:
        raise SystemExit(f"{m['id']}: لا تُقاعَد مسألةٌ لها قولٌ حيّ — انقله أو قاعده أولاً: {alive}")
    m["status"] = "retired"
    m["tags"] = sorted(set(m.get("tags", [])) | {f"merged_into:{op['into']}"})
    return True


SPLIT_FROM = "split_from:"   # وسمُ المسألة الجديدة المولودة من قسمة مسألة وصفٍ محجوبة (D-160)
SPLIT_INTO = "split_into:"   # وسمُ مسألة الوصف المتقاعدة: كلُّ مسألة «هل» قامت مقامها
NEW_VALUE_ANSWER = "new_value_answer:"  # إنشاء صريح لجواب معدود؛ يميز التكرار الجديد من مسارات D160 القديمة
KHILAF_GAP = "khilaf_gap:"   # وسمُ مسألةٍ كُتبت لوجه خلافٍ بلا مسألة في جسر الحزمة (D-295)
SPLIT_RETIRED_ITEM = "بند متقاعد: مسألتُه قُسمت مسائلَ «هل» (D-160)"


def _masala_file(store: Store, mid: str, name: str | None) -> Path:
    """ملفُّ المسألة الجديدة: المسمّى (‏`file`) من ملفّات الحزمة، وإلا الملفُّ الوحيدُ الذي فيه مسائلُ قطعتها."""
    if name:
        hit = [f for f in store.files if f.name == name]
        if not hit:
            raise SystemExit(f"{mid}: لا ملفَّ {name} في claims/{store.pack}")
        return hit[0]
    prefix = mid.rsplit(".", 1)[0] + "."
    hit = sorted({f for f, rows in store.files.items() for r in rows
                  if r.get("entity") == "Masala" and r["id"].startswith(prefix)})
    if len(hit) != 1:
        raise SystemExit(f"{mid}: لا يُعرف ملفُّ قطعته ({len(hit)} ملفّاً بمسائل {prefix}…) — اذكر `file`")
    return hit[0]


def _new_answer_rows(mid: str, spec: dict) -> list[dict]:
    """جوابٌ معدود صريح لمسألة جديدة؛ تعريف بلا قول أو حكم أو تغيير معرّف قائم."""
    if not isinstance(spec, dict) or set(spec) != {"key", "name", "values"}:
        raise SystemExit(f"{mid}: answer_variable يحتاج key/name/values وحدها")
    key, name, values = spec["key"], spec["name"], spec["values"]
    if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9_]*", key):
        raise SystemExit(f"{mid}: مفتاح جواب لاتيني صغير إلزامي")
    if not isinstance(values, dict) or len(values) < 2 or not all(
            isinstance(v, str) and re.fullmatch(r"[a-z][a-z0-9_]*", v) for v in values):
        raise SystemExit(f"{mid}: جواب enum يحتاج قيمتين مختلفتين فأكثر بمفاتيح لاتينية صغيرة")
    for label in [name, *values.values()]:
        if not isinstance(label, dict) or set(label) != {"ar", "en"} or not all(
                isinstance(label[lang], str) and label[lang].strip() for lang in ("ar", "en")):
            raise SystemExit(f"{mid}: اسم الجواب وكل قيمة بالعربية والإنجليزية (INV-11)")
    vid = f"var:{mid[len('masala:'):]}.{key}"
    nk = f"text:{vid[len('var:'):]}.name"
    out = [{"entity": "Variable", "id": vid, "name_key": nk, "type": "enum",
            "role": "jawab", "values": list(values)}]
    for lang in ("ar", "en"):
        out.append(_text(vid, nk, lang, name[lang].strip()))
        out.extend(_text(vid, f"{nk}.value.{v}", lang, label[lang].strip()) for v, label in values.items())
    return out


def new_masala(store: Store, op: dict) -> bool:
    """**مسألة «هل» جديدةٌ من قسمة مسألة وصفٍ محجوبة** (D-151 §٤ ← D-160): سؤالُ «ما حالاتُ…؟» لا يُجاب برمز،
    وصياغتُه ثنائياً تجمع أحوالاً في سؤالٍ واحدٍ مركّب ⇐ تُقسم مسائلَ «هل» كلٌّ منها سؤالٌ واحد. تُكتب المسألةُ
    بنصّي عنوانها وسؤالها بلغتين (‏`machine` بصدق) **محجوبةً** (‏`value_question:held`) ووسمِ `split_from:<الأصل>`،
    بلا قولٍ ولا متغيّر؛ وأقوالُها بعدُ `recast ingest` بجوابٍ `add` (مقتطفٌ حرفيٌّ من المخزن، INV-01) ثم ورقةٌ عمياء،
    ورفعُ الحجب لـ`release` بعد التحكيم. ⛔ الأصلُ محجوبٌ، والمعرّفُ لم يُستعمل قطّ (INV-08)، والسؤالُ يمرّ بقواعد
    المركّب (‏`lint_claims.compound_rules`، D-141) — وإلا رُفض. والتكرارُ بلا أثر.

    **ومسألةٌ لوجهِ خلافٍ بلا مسألة** (D-295، ‏`for_khilaf` بدل `split_from`): رمزُ خلافٍ يُخرجه الحلّالُ وصفُّه في
    جسر الخلاف بلا مسألةٍ واحدة (‏`masail` فارغة، كـ`khilaf:al_wasiyya_li_warith` قبل MW.3)، أو وجهٌ لا تسعه مسائلُ صفّه
    (فرعٌ تنفيه أسئلتُها). تُكتب المسألةُ بالشروط نفسها (محجوبةٌ، بلغتين، «هل» بسيط، معرّفٌ لم يُستعمل) ووسمِ
    `khilaf_gap:<الرمز>`، و`bab_id` من الخطّة أو باب الحزمة، و`file` إلزاميّ؛ وتُلحق بـ`masail` صفّ الرمز في الكتابة نفسها.
    ⛔ لا رمزَ بلا صفٍّ من نوع `khilaf` في جسر الحزمة، ولا يُجمع الأصلان في عمليةٍ واحدة.

    مسار اختياري صريح لوجه الجسر: `answer_variable: {key, name:{ar,en}, values:{value:{ar,en}}}`
    ينشئ جواب enum بدور jawab لسؤال قيمة واحد (ما/كيف/أي). يظل محجوبًا بلا قول أو حكم؛
    لا يُغيّر حارس الأسئلة العام أو مسار القسمة القديم. المعرّفات والنصوص تُفحص قبل أي تعديل.

    D-313: `source_question` أصل مصدري ثالث مهيكل لسؤال قيمة محجوب بلا جسر. خطة المنشأ
    والشاهد وبحث التكرار تُفحص قبل التعديل؛ `apply` يعزل كتابة هذا الفرع ويحفظ صفوف القديم حرفيًا."""
    from .lint_claims import compound_rules
    source_tag = None
    if "source_question" in op:
        from .source_question import prepare
        source_tag = prepare(store, op)
    mid, old, gap = op["masala"], op.get("split_from"), op.get("for_khilaf")
    if not str(op.get("why") or "").strip():
        raise SystemExit(f"{mid}: `new_masala` بلا سببٍ صريح")
    if not source_tag and bool(old) == bool(gap):
        raise SystemExit(f"{mid}: `split_from` أو `for_khilaf` — واحدٌ منهما بالضبط")
    answer_spec = op.get("answer_variable")
    if "answer_variable" in op and (answer_spec is None or not (gap or source_tag)):
        raise SystemExit(f"{mid}: answer_variable صريح لوجه جسر فقط؛ قسمة المسائل القديمة تبقى كما كانت")
    answer_rows = _new_answer_rows(mid, answer_spec) if answer_spec is not None else []
    tag = source_tag or (f"{SPLIT_FROM}{old}" if old else f"{KHILAF_GAP}{gap}")
    have = [r for r in store.all("Masala") if r["id"] == mid]
    if have:
        if tag in have[0].get("tags", []):
            if answer_rows or any(t.startswith(NEW_VALUE_ANSWER) for t in have[0].get("tags", [])):
                if not answer_rows or have[0].get("variables") != [answer_rows[0]["id"]]:
                    raise SystemExit(f"{mid}: تكرار تعريف الجواب لا يطابق المسألة القائمة")
                for row in answer_rows:
                    _, current = store.find(row["id"], row["entity"])
                    if current != row:
                        raise SystemExit(f"{mid}: تعريف جواب قائم مختلف؛ لا يُستبدل")
                for kind, field in (("title", "title_key"), ("question", "question_key")):
                    for lang in ("ar", "en"):
                        _, current = store.find(f"{have[0][field]}.{lang}", "Text")
                        if current["body"] != str((op.get(kind) or {}).get(lang) or "").strip():
                            raise SystemExit(f"{mid}: نص قائم مختلف في تكرار إنشاء مسألة القيمة")
            return False      # طُبّق من قبل
        raise SystemExit(f"{mid}: مسألةٌ قائمةٌ ليست من {'قسمة ' + old if old else 'وجه ' + gap}")
    if source_tag:
        bab = op["bab_id"]
    elif old:
        _, om = store.find(old, "Masala")
        if HELD not in om.get("tags", []) or om.get("status") == "retired":
            raise SystemExit(f"{old}: لا يُقسم إلا سؤالُ وصفٍ محجوبٌ حيّ ({HELD})")
        bab = om["bab_id"]
    else:
        rows = [r for r in store.all("KhilafLink") if r.get("code") == gap and r.get("kind") == "khilaf"]
        if len(rows) != 1:
            raise SystemExit(f"{gap}: لا صفَّ خلافٍ واحدٌ بهذا الرمز في جسر {store.pack}")
        if not op.get("file"):
            raise SystemExit(f"{mid}: `file` إلزاميٌّ لمسألة وجه الخلاف")
        bab = op.get("bab_id") or f"bab:{store.pack}"
        om = {"bab_id": bab}
    if not mid.startswith(f"masala:{store.pack}."):
        raise SystemExit(f"{mid}: ليست من حزمة {store.pack}")
    stem = mid[len("masala:"):]
    tk, qk = f"text:{stem}.title", f"text:{stem}.q"
    ids = [mid] + [f"{k}.{lang}" for k in (tk, qk) for lang in ("ar", "en")]
    ids += [r["id"] for r in answer_rows]
    if taken := [i for i in ids if i in store.taken]:
        raise SystemExit(f"{mid}: معرّفٌ استُعمل من قبل {taken} (INV-08)")
    title, question = op.get("title") or {}, op.get("question") or {}
    if answer_rows and (not all(isinstance(d, dict) for d in (title, question)) or not all(
            isinstance(d.get(lang), str) and d[lang].strip() for d in (title, question) for lang in ("ar", "en"))):
        raise SystemExit(f"{mid}: عنوان سؤال القيمة ونصه سلاسل غير فارغة بلغتين")
    if not all(str(d.get(lang) or "").strip() for d in (title, question) for lang in ("ar", "en")):
        raise SystemExit(f"{mid}: العنوانُ والسؤالُ بلغتين (ar · en) إلزاميّان")
    bad = compound_rules(question["ar"])
    if answer_rows:
        # الاستثناء محلي وصريح: جواب enum لمسألة محجوبة، لا تعطيل حارس الأسئلة العامة.
        from .arabic import normalize
        qn = normalize(question["ar"]).strip()
        interrogatives = re.findall(r"(?:^|[\s،,؛;:.!?؟()\[\]])[وف]?(هل|ما|ماذا|كيف|اي|كم|متي|اين|من|لمن|لماذا|لم|علام|فيم)(?=$|[\s،,؛;:.!?؟()\[\]])", qn)
        if not re.match(r"^(?:ما|كيف|اي)\s", qn) or len(interrogatives) != 1 \
                or sum(question["ar"].count(c) for c in "؟?") != 1 \
                or not question["ar"].strip().endswith(("؟", "?")) \
                or any(x["rule"] != "no_hal" for x in bad):
            raise SystemExit(f"{mid}: سؤال جواب معدود واحد (ما/كيف/أي) غير مركب إلزامي")
    elif bad:
        raise SystemExit(f"{mid}: السؤالُ ليس «هل» بسيطاً: {bad} (D-141)")
    f = _masala_file(store, mid, op.get("file"))

    def text(key: str, kind: str, lang: str, body: str) -> dict:
        return {"entity": "Text", "id": f"{key}.{lang}", "key": key, "owner_ref": mid, "kind": kind, "lang": lang,
                "level": "student", "body": body.strip(), "provenance": "machine", "source_lang": "ar"}
    m = {"entity": "Masala", "id": mid, "bab_id": bab, "title_key": tk, "question_key": qk,
         "status": "active", "variables": [answer_rows[0]["id"]] if answer_rows else [],
         "tags": sorted({HELD, tag} | ({NEW_VALUE_ANSWER + answer_rows[0]["id"]} if answer_rows else set()))}
    if gap:   # تُلحق بمسائل صفّ الرمز فيجيزها `recast ingest` بـ`bridge` (‏`_bridge_gap`)
        rows[0]["masail"] = list(rows[0].get("masail") or []) + [mid]
    store.files[f] += [m] + [text(k, kind, lang, d[lang]) for k, kind, d in ((tk, "title", title),
                                                                        (qk, "question", question))
                             for lang in ("ar", "en")] + answer_rows
    store.taken |= set(ids)
    if source_tag:
        import copy
        if not hasattr(store, "source_plans"):
            store.source_plans = {}
        store.source_plans[source_tag] = copy.deepcopy(op)
    return True


def split_masala(store: Store, op: dict, stamp: str, queue: list[dict]) -> dict:
    """**تقاعدُ مسألة الوصف المقسومة** (D-160): تصير `retired` بوسم `split_into:<م>` لكلّ مسألة «هل» قامت مقامها
    (جديدةٍ من `new_masala` أو قائمةٍ تسأل الحالَ نفسَه)، وتُقاعَد دعاوى أقوالها الحيّة بسببٍ صريح ويُرفع صفُّ
    جدولها، وبندُ نزاعها في الطابور يصير بنداً متقاعداً. ⛔ لا تُقسم إلا مسألةٌ محجوبة (لا يُشحن منها شيء)، ولا يُقاعَد
    بالقسمة قولٌ مقبول (فوق R0): ذاك يُنقل بـ`rehome` أو يُقاعَد مكرَّراً بـ`duplicate` أولاً."""
    _, m = store.find(op["masala"], "Masala")
    why = str(op.get("why") or "").strip()
    into = op.get("into") or []
    out = {"retired": False, "claims": [], "qawls": []}
    if not why:
        raise SystemExit(f"{m['id']}: `split_masala` بلا سببٍ صريح")
    if not isinstance(into, list) or not into or len(set(into)) != len(into) or m["id"] in into:
        raise SystemExit(f"{m['id']}: `into` قائمةُ مسائلَ مختلفةٍ غيرِها")
    if m.get("status") == "retired":
        if {f"{SPLIT_INTO}{i}" for i in into} <= set(m.get("tags", [])):
            return out        # طُبّق من قبل
        raise SystemExit(f"{m['id']}: متقاعدةٌ من قبل بغير هذه القسمة")
    if HELD not in m.get("tags", []):
        raise SystemExit(f"{m['id']}: لا تُقسم إلا مسألةٌ محجوبة ({HELD})")
    for i in into:
        _, im = store.find(i, "Masala")
        if im.get("status") == "retired":
            raise SystemExit(f"{i}: لا تُقسم مسألةٌ إلى مسألةٍ متقاعدة")
    alive = [q for q in store.all("Qawl") if q["masala_id"] == m["id"] and _live(store, q)]
    if hi := [q["id"] for q in alive if q.get("trust", "R0") != "R0"]:
        raise SystemExit(f"{m['id']}: قولٌ مقبولٌ لا يُقاعَد بالقسمة {hi} — انقله (`rehome`) أو قاعده مكرَّراً أولاً")
    reason = f"قُسمت مسألتُه {m['id']} مسائلَ «هل»: {'، '.join(into)} — {why}"
    for q in alive:
        for k in _live(store, q):
            _retire(k, stamp, reason)
            out["claims"].append(k["id"])
        store.drop_table_rows(q["id"])
        out["qawls"].append(q["id"])
        for r in queue:
            if r.get("qawl") == q["id"] and r.get("why") == "النموذج الثاني لم يوافق":
                r.update(why=SPLIT_RETIRED_ITEM, was="النموذج الثاني لم يوافق", split_into=into)
    m["status"] = "retired"
    m["tags"] = sorted(set(m.get("tags", [])) | {f"{SPLIT_INTO}{i}" for i in into})
    for f in EXPLAIN_FIELDS:
        m.pop(f, None)
    out["retired"] = True
    return out


def set_rank(store: Store, op: dict) -> bool:
    if op["rank"] not in RANKS_FROM_TEXT:
        raise SystemExit(f"الرتبةُ في المذهب من نصّ المقتطف: {RANKS_FROM_TEXT} وحدها (لا {op['rank']})")
    _, q = store.find(op["qawl"], "Qawl")
    changed = q.get("rank_in_madhhab") != op["rank"]
    q["rank_in_madhhab"] = op["rank"]
    return changed


def _text(owner: str, key: str, lang: str, body: str) -> dict:
    # ⛔ `machine` لا `machine+verified`: هذا نصٌّ مشتقٌّ من نصّ المسألة نفسها ولم يشهد عليه محقّق
    return {"entity": "Text", "id": f"{key}.{lang}", "key": key, "owner_ref": owner, "kind": "name",
            "lang": lang, "level": "student", "body": body, "provenance": "machine", "source_lang": "ar"}


def split_var(store: Store, op: dict) -> bool:
    new = op["new_var"]
    if new in store.taken:
        return False
    mf, m = store.find(op["masala"], "Masala")
    _, old = store.find(op["var"], "Variable")
    if op["var"] not in m.get("variables", []):
        raise SystemExit(f"{m['id']}: لا تقرأ {op['var']}")
    key = f"text:{new[len('var:'):]}.name"
    v = {"entity": "Variable", "id": new, "name_key": key, "type": op["type"],
         **({"values": op["values"]} if op.get("values") else {}), **({"role": old["role"]} if old.get("role") else {})}
    rows = [v, _text(new, key, "ar", op["name_ar"]), _text(new, key, "en", op["name_en"])]
    for val in op.get("values", []):
        rows += [_text(new, f"{key}.value.{val}", "ar", op["values_ar"][val]),
                 _text(new, f"{key}.value.{val}", "en", op["values_en"][val])]
    store.taken |= {r["id"] for r in rows}

    def swap(e):
        if isinstance(e, dict) and e.get("var") == op["var"]:
            return dict(e, var=new)
        if isinstance(e, dict):
            return {k: ([swap(x) for x in x_] if isinstance(x_, list) else swap(x_) if isinstance(x_, dict) else x_)
                    for k, x_ in e.items()}
        return e

    m["variables"] = sorted((set(m["variables"]) - {op["var"]}) | {new})
    for q in store.all("Qawl"):
        if q["masala_id"] == m["id"]:
            q["ruling"] = dict(q["ruling"], conditions=swap(q["ruling"]["conditions"]))
    for t in store.all("DecisionTable"):
        if t["masala_id"] == m["id"]:
            t["rows"] = [dict(r, when=swap(r["when"])) for r in t["rows"]]
    i = store.files[mf].index(m)
    store.files[mf][i + 1:i + 1] = rows
    return True


def _is_corroboration(k: dict) -> bool:
    return str((k.get("extractor") or {}).get("model", "")).startswith("deterministic:corroborate")


def _retire(k: dict, stamp: str, reason: str) -> None:
    k["status"] = "retired"
    k["history"] = k.get("history", []) + [f"{stamp} تقاعد: {reason}"]


SABAB_MARK = "سببُ خلافٍ لا تصرّح به الصفحة"   # علامةُ تقاعد دعوى السبب في `history` (D-231)


def retire_sabab(store: Store, op: dict, stamp: str) -> list[str]:
    """تقاعدُ دعوى سبب الخلاف (D-231): كلُّ دعوى حيّةٍ للسبب تُقاعَد بسطرٍ في `history` على نسق الأقوال، والكيانُ
    ومعرّفُه ومواضعُه باقيةٌ في `claims/` تاريخاً (INV-08)، و`pack.drop_retired_sabab` يُخرجه من الحزمة.
    ⛔ يُرفض بلا سببٍ صريح. والشرحُ المربوطُ بالمسألة يُفكّ (بُني على حقائقها ومنها السبب)."""
    _, s = store.find(op["sabab"], "Sabab")
    if not str(op.get("why") or "").strip():
        raise SystemExit(f"{s['id']}: `retire_sabab` بلا سببٍ صريح")
    live = [k for k in (store.find(cid, "Claim")[1] for cid in s.get("claims", [])) if k.get("status") != "retired"]
    if not live:
        return []   # طُبّق من قبل
    for k in live:
        _retire(k, stamp, f"{SABAB_MARK} — {op['why']}")
    _, m = store.find(s["masala_id"], "Masala")
    for f in EXPLAIN_FIELDS:
        m.pop(f, None)
    return [k["id"] for k in live]


def reframe(store: Store, op: dict, stamp: str, queue: list[dict]) -> dict:
    """سؤالُ قيمةٍ ⇐ سؤالٌ ثنائيّ، وكلُّ قولٍ يتغيّر رمزُه ⇐ قولٌ جديدٌ R0 إلى الطابور (انظر رأس الوحدة)."""
    from .extract import HUKMS, extractor_family
    from .recast import fresh_id
    from .review import DISPUTE
    out = {"question": 0, "recoded": [], "dropped": [], "unlinked": [], "vars": []}
    mf, m = store.find(op["masala"], "Masala")
    if m.get("status") == "retired":
        # إعادةُ الخطّة كاملةً: عمليةٌ طُبّقت قبل أن تتقاعد مسألتُها (b46 دُمجت بعد إعادة صياغتها) — نصُّ السؤال
        # بلغتيه هو نصُّها بعينه، فلا شيء يُعاد؛ وما سواه رفضٌ كما كان
        done = all(store.find(f"{m['question_key']}.{lang}", "Text")[1]["body"]
                   == str(op.get(f"question_{lang}") or "").strip() for lang in ("ar", "en"))
        if done:
            return out
        raise SystemExit(f"{m['id']}: مسألةٌ متقاعدة — لا يُعاد ترميزها")
    why = str(op.get("why") or "").strip()
    if not why:
        raise SystemExit(f"{m['id']}: `reframe` بلا سببٍ صريح")
    # ١) نصُّ السؤال بلغتيه في مفتاحه نفسه
    for lang in ("ar", "en"):
        body = str(op.get(f"question_{lang}") or "").strip()
        if not body:
            raise SystemExit(f"{m['id']}: نصُّ السؤال الجديد بـ{lang} مفقود (INV-11: مفتاح × لغة)")
        if lang == "ar" and ("؟" not in body or re.search(r"(?:^|\s)أم\s+\S", body)):
            raise SystemExit(f"{m['id']}: السؤالُ الجديد ليس ثنائياً (فيه «أم» أو بلا علامة استفهام): {body}")
        _, t = store.find(f"{m['question_key']}.{lang}", "Text")
        if t["body"] != body:
            t["body"], t["provenance"] = body, "machine"   # ⛔ لا `machine+verified`: لم يشهد عليه محقّق
            out["question"] += 1
    recode, drops = op.get("recode") or {}, op.get("drop") or {}
    for qid in list(recode) + list(drops):
        _, q = store.find(qid, "Qawl")
        if q["masala_id"] != m["id"]:
            raise SystemExit(f"{qid}: ليس من أقوال {m['id']}")
    if set(recode) & set(drops):
        raise SystemExit(f"{m['id']}: قولٌ في `recode` و`drop` معاً")
    # متغيّرُ الرأي (‏`value_questions`): يُحذف من قيود الأقوال ومن متغيّرات المسألة، وكلُّ قولٍ يقرؤه يُذكر
    # في `recode` بحكمه للسؤال الثنائيّ (ولو بقي الحكمُ نفسَه: تغيّر القيدُ فهو قولٌ جديد)
    var, new_cond = op.get("drop_var"), {}
    if var:
        from .value_questions import admits
        readers = [q for q in store.all("Qawl") if q["masala_id"] == m["id"] and _live(store, q)
                   and var in expr_vars(q["ruling"]["conditions"])]
        if readers and var not in m.get("variables", []):
            raise SystemExit(f"{m['id']}: لا تقرأ {var}")
        missing = sorted(q["id"] for q in readers if q["id"] not in recode and q["id"] not in drops)
        if missing:
            raise SystemExit(f"{m['id']}: أقوالٌ تقرأ {var} ولم تُذكر في `recode`: {missing}")
        c = load(store.base)
        for q in readers:
            if q["id"] not in recode:
                continue
            vals = admits(c, m, q["ruling"]["conditions"], var)
            if len(vals) != 1:
                raise SystemExit(f"{q['id']}: يقبل من {var} {vals!r} — لا معسكرَ واحداً له، فلا يُحذف المتغيّر")
            nc = _without_var(q["ruling"]["conditions"], var, vals[0])
            if nc == {"const": False}:
                raise SystemExit(f"{q['id']}: قيدُه بعد حذف {var} لا يصدق أبداً")
            new_cond[q["id"]] = nc
    # ٢) الترميزُ الجديد: قولٌ جديدٌ بمعرّفٍ جديد، ودعواه الأصليّة `disputed` بلا مدقّق
    for qid, spec in recode.items():
        _, q = store.find(qid, "Qawl")
        live = _live(store, q)
        if not live:
            continue  # طُبّق من قبل
        hukm, rank = spec.get("hukm"), spec.get("rank")
        if hukm not in HUKMS:
            raise SystemExit(f"{qid}: حكمٌ غيرُ مسموح {hukm!r}")
        cond = new_cond.get(qid, q["ruling"]["conditions"])
        if hukm == q["ruling"]["hukm"] and cond == q["ruling"]["conditions"]:
            raise SystemExit(f"{qid}: الرمزُ والقيدُ لم يتغيّرا ({hukm}) — القولُ يبقى بمعرّفه ولا يُذكر في `recode`")
        if rank is not None and rank not in RANKS_FROM_TEXT:
            raise SystemExit(f"{qid}: الرتبةُ في المذهب من نصّ المقتطف: {RANKS_FROM_TEXT} وحدها (لا {rank})")
        if q.get("rationale_key"):
            raise SystemExit(f"{qid}: للقول نصُّ تعليلٍ بُني على الرمز القديم — لا تفعله هذه الأداة")
        own = [k for k in live if not _is_corroboration(k)]
        if not own:
            raise SystemExit(f"{qid}: لا دعوى أصليّةً حيّة (كلُّها تعاضد) — لا يُرمَّز قولٌ بلا موضعه")
        nq = fresh_id(f"qawl:{m['id'][len('masala:'):]}.{q['madhhab']}", store.taken)
        old = q["ruling"]["hukm"]
        new_claims = []
        for k in own:
            ncid = "claim:" + hashlib.sha1(f"{k['locus_ids'][0]}|{nq}".encode()).hexdigest()[:16]
            if ncid in store.taken:
                raise SystemExit(f"{ncid}: معرّفُ دعوى مستعملٌ من قبل (INV-08)")
            store.taken.add(ncid)
            who = q.get("holder") or q["madhhab"]
            new_claims.append(dict(
                {key: value for key, value in k.items() if key != "extractor_family"}, id=ncid, subject_ref=nq, statement=f"{who}: {hukm}", trust="R0", status="disputed",
                verifier={"models": [], "agree": False},
                **({"extractor_family": fam} if (fam := extractor_family(REFRAME_WRITER)) else {}),
                extractor={"model": REFRAME_WRITER, "version": REFRAME_VERSION, "run": f"curate:{stamp}"},
                history=[f"{stamp} {REFRAME_MARK} من {qid} ({old}←{hukm}"
                         + (f"، وحُذف {var} من قيده" if cond != q["ruling"]["conditions"] else "")
                         + f") بعد صياغة السؤال ثنائياً: {why}"
                         f" — ينتظر تحكيماً أعمى"]))
        for k in live:
            _retire(k, stamp, f"{REFRAME_MARK}: {nq} ({old}←{hukm}) — "
                              + ("دعوى تعاضدٍ على الرمز القديم، تُعاد في جولة تعاضد" if _is_corroboration(k) else why))
        nqr = dict(q, id=nq, ruling=dict(q["ruling"], hukm=hukm, conditions=cond), claims=[k["id"] for k in new_claims],
                   trust="R0")
        if rank is not None:
            nqr["rank_in_madhhab"] = rank
        store.files[mf] += new_claims + [nqr]
        store.drop_table_rows(qid)
        _, locus = store.find(new_claims[0]["locus_ids"][0], "Locus")
        queue[:] = [r for r in queue if not (r.get("why") == DISPUTE and r.get("qawl") == qid)]
        queue.append({"why": DISPUTE, "qawl": nq, "excerpt": locus.get("excerpt", ""),
                      "recoded_from": qid, "model": REFRAME_WRITER,
                      "verifier": {"agree": False, "why": "أُعيد ترميزُ حكمه بعد صياغة سؤال مسألته ثنائياً — "
                                                          "يُحكَّم بورقةٍ عمياء"}})
        out["recoded"].append((qid, nq))
    # ٣) القولُ المركّب: يُسقط ويُوسم (INV-12: لا يُوهم الاتفاق)
    for qid, dwhy in drops.items():
        _, q = store.find(qid, "Qawl")
        live = _live(store, q)
        if not live:
            continue
        if not str(dwhy or "").strip():
            raise SystemExit(f"{qid}: `drop` بلا سبب")
        for k in live:
            _retire(k, stamp, f"{REFRAME_MARK}: لا يُقال برمزٍ واحدٍ للسؤال الثنائيّ — {dwhy}")
        store.drop_table_rows(qid)
        queue[:] = [r for r in queue if not (r.get("why") == DISPUTE and r.get("qawl") == qid)]
        m["tags"] = sorted(set(m.get("tags", [])) | {f"{UNFORMULATED}{qid}"})
        out["dropped"].append(qid)
    if var and var in m.get("variables", []) and not any(
            var in expr_vars(q["ruling"]["conditions"]) for q in store.all("Qawl")
            if q["masala_id"] == m["id"] and _live(store, q)):
        # ⛔ لا يُحذف من `variables` في المدوّنة: الأقوالُ المتقاعدة تقرؤه وتبقى للتاريخ (INV-08)، والمحمّلُ
        #    يرفض قيداً على متغيّرٍ ليس من مسألته. فيُوسم، و`pack.drop_opinion_vars` يُخرجه من الحزمة.
        tag = f"{DROPPED_VAR}{var}"
        if tag not in m.get("tags", []):
            m["tags"] = sorted(set(m.get("tags", [])) | {tag})
            out["vars"] = [var]
    # ٤) الشرحُ بُني على الحقائق القديمة: يُفكّ ربطُه (ويبقى نصُّه للتاريخ)
    if out["recoded"] or out["dropped"]:
        for f in EXPLAIN_FIELDS:
            if m.pop(f, None):
                out["unlinked"].append(f)
    return out


def _without_var(e: dict, var: str, value) -> dict:
    """القيدُ بعد حذف متغيّر الرأي: كلُّ ذرّةٍ عليه تُقيَّم بقيمة معسكر القائل، ثم يُبسَّط."""
    from .value_questions import holds
    if "var" in e:
        return {"const": holds(e, {var: value})} if e["var"] == var else e
    if "not" in e:
        x = _without_var(e["not"], var, value)
        return {"const": not x["const"]} if "const" in x else {"not": x}
    for k, unit, zero in (("all", True, False), ("any", False, True)):
        if k in e:
            xs = [_without_var(x, var, value) for x in e[k]]
            if any(x.get("const") is zero and len(x) == 1 for x in xs):
                return {"const": zero}
            xs = [x for x in xs if not (x.get("const") is unit and len(x) == 1)]
            return {"const": unit} if not xs else xs[0] if len(xs) == 1 else {k: xs}
    return e


def hold(store: Store, op: dict) -> tuple[bool, list[str]]:
    _, m = store.find(op["masala"], "Masala")
    if not str(op.get("why") or "").strip():
        raise SystemExit(f"{m['id']}: `hold` بلا سببٍ صريح")
    if HELD in m.get("tags", []):
        return False, []
    m["tags"] = sorted(set(m.get("tags", [])) | {HELD})
    # ⛔ والشرحُ بُني على أنّ أقوالها تامّةٌ مصوغة: يُفكّ ربطُه، و`pack` يُسقط نصوصَه مع المسألة
    return True, [f for f in EXPLAIN_FIELDS if m.pop(f, None)]


def valuate(store: Store, op: dict, stamp: str) -> dict:
    """جوابُ سؤال القيمة من القيد إلى `ruling.value` بالمعرّف نفسه (انظر رأس الوحدة)."""
    from .claims import VALUE_HUKMS, JAWAB, ruling_key
    from .value_questions import admits
    out = {"valued": [], "texts": 0}
    mf, m = store.find(op["masala"], "Masala")
    var = op.get("var")
    why = str(op.get("why") or "").strip()
    if m.get("status") == "retired":
        raise SystemExit(f"{m['id']}: مسألةٌ متقاعدة — لا تُقيَّم")
    if not why:
        raise SystemExit(f"{m['id']}: `valuate` بلا سببٍ صريح")
    if var not in m.get("variables", []):
        raise SystemExit(f"{m['id']}: لا تقرأ {var}")
    _, v = store.find(var, "Variable")
    if v.get("type") != "enum" or not v.get("values"):
        raise SystemExit(f"{var}: متغيّرُ الجواب معدودٌ بقيمٍ مسمّاة وحده (النوع {v.get('type')})")
    live = [q for q in store.all("Qawl") if q["masala_id"] == m["id"] and _live(store, q)]
    if not live:
        raise SystemExit(f"{m['id']}: لا قولَ حيّاً — لا جوابَ يُقيَّم")
    added = _add_values(store, m, v, live, op.get("add_values") or {})
    out["added_values"] = added
    c = load(store.base)
    if var in c.entities:   # المحمّلُ يقرأ القرص؛ والقيمُ المضافةُ الآن في الذاكرة وحدها حتى الكتابة
        c.entities[var] = dict(c.entities[var], values=list(v["values"]))
    plan = {}
    for q in live:
        r = q["ruling"]
        if isinstance(r.get("value"), dict):
            if r["value"].get("var") != var:
                raise SystemExit(f"{q['id']}: له قيمةٌ على متغيّرٍ آخر {r['value'].get('var')}")
            continue   # طُبّق من قبل
        if var not in expr_vars(r["conditions"]):
            raise SystemExit(f"{q['id']}: قيدُه لا يقرأ {var} — قيمتُه غيرُ مشهودة في قيده، فهي قولٌ جديدٌ R0 "
                             f"بورقةٍ عمياء (المرحلة 2 من P-012) لا `valuate`")
        if r["hukm"] not in VALUE_HUKMS:
            raise SystemExit(f"{q['id']}: الرمز {r['hukm']} لا يُقرن بقيمة جواب (المسموح: {'/'.join(sorted(VALUE_HUKMS))})")
        vals = admits(c, m, r["conditions"], var)
        if len(vals) != 1:
            raise SystemExit(f"{q['id']}: يقبل من {var} {vals!r} — لا قيمةَ واحدةً هي جوابه")
        nc = _without_var(r["conditions"], var, vals[0])
        if nc == {"const": False}:
            raise SystemExit(f"{q['id']}: قيدُه بعد نقل {var} لا يصدق أبداً")
        plan[q["id"]] = (q, vals[0], nc)
    other = [x for x in store.all("Qawl") if x["masala_id"] != m["id"] and _live(store, x)
             and var in expr_vars(x["ruling"]["conditions"])]
    if other:
        raise SystemExit(f"{var}: تقرؤه مسألةٌ أخرى ({other[0]['id']}) واقعةً — لا يصير جواباً هنا")
    for qid, (q, val, nc) in plan.items():
        old = ruling_key(q["ruling"])
        q["ruling"] = dict(q["ruling"], conditions=nc, value={"var": var, "value": val})
        for k in _live(store, q):
            k["history"] = k.get("history", []) + [
                f"{stamp} قيمةُ الجواب: {var}={val} نُقلت من القيد إلى ruling.value ({old}) — المعرّفُ نفسُه: "
                f"القيمةُ مشهودةٌ في قيده المحكوم (P-012 · D-147): {why}"]
        for t in store.all("DecisionTable"):
            if t["masala_id"] == m["id"] and any(x.get("qawl_id") == qid for x in t["rows"]):
                t["rows"] = [dict(x, when=_without_var(x["when"], var, val)) if x.get("qawl_id") == qid else x
                             for x in t["rows"]]
        out["valued"].append((qid, val))
    if v.get("role") != JAWAB:
        v["role"] = JAWAB
    for val, langs in (op.get("value_texts") or {}).items():
        if val not in v["values"]:
            raise SystemExit(f"{var}: نصٌّ لقيمةٍ ليست من قيمه «{val}»")
        for lang, body in langs.items():
            body = str(body or "").strip()
            _, t = store.find(f"{v['name_key']}.value.{val}.{lang}", "Text")
            if body and t["body"] != body:
                t["body"], t["provenance"] = body, "machine"   # ⛔ لا `machine+verified`: لم يشهد عليه محقّق
                out["texts"] += 1
    if out["valued"]:
        for f in EXPLAIN_FIELDS:   # الشرحُ بُني على أنّ الجوابَ قيد
            m.pop(f, None)
    return out


def _add_values(store: Store, m: dict, v: dict, live: list[dict], add: dict) -> list[str]:
    """**قيمٌ مشهودةٌ في القيد غائبةٌ عن `values`** (‏`add_values` في `valuate`، D-1xx-held-g3): المستخرجُ كتب في قيد
    قولٍ محكومٍ قيمةً لمتغيّرٍ معدودٍ (‏`pregnancy_duration_years = one_year`) ولم يكتبها في قيمه، فلا يصدق القيدُ أبداً
    و`admits` يردّه فارغاً. القيمةُ **مشهودةٌ في القيد المحكوم نفسِه** (حرفُها فيه) فتُضاف إلى `values` بنصّيها بلغتين
    (‏`machine` بصدق، INV-11) ولا قولَ جديد. ⛔ لا تُضاف قيمةٌ لا يقرؤها قيدُ قولٍ حيٍّ من المسألة، ولا بمفتاحٍ غير
    لاتينيٍّ صغير، ولا بلا نصّين. والمضافةُ من قبل تُتخطّى (التكرارُ بلا أثر)."""
    from .value_questions import _literals
    if not add:
        return []
    seen = {x for q in live for x in _literals(q["ruling"]["conditions"], v["id"])}
    mf, _ = store.find(m["id"], "Masala")
    done = []
    for val, langs in add.items():
        if val in (v.get("values") or []):
            continue
        if not re.fullmatch(r"[a-z][a-z0-9_]*", str(val)):
            raise SystemExit(f"{v['id']}: مفتاحُ القيمة لاتينيٌّ صغير ({val!r})")
        if val not in seen:
            raise SystemExit(f"{v['id']}: القيمة «{val}» لا يقرؤها قيدُ قولٍ حيٍّ في {m['id']} — ليست مشهودةً فلا تُضاف هنا")
        if not all(str((langs or {}).get(lang) or "").strip() for lang in ("ar", "en")):
            raise SystemExit(f"{v['id']}: نصُّ القيمة «{val}» بالعربية والإنجليزية (INV-11: مفتاح × لغة)")
        key = f"{v['name_key']}.value.{val}"
        ids = [f"{key}.{lang}" for lang in ("ar", "en")]
        if taken := [i for i in ids if i in store.taken]:
            raise SystemExit(f"{v['id']}: معرّفُ نصٍّ مستعملٌ من قبل {taken} (INV-08)")
        store.taken |= set(ids)
        store.files[mf] += [_text(v["id"], key, lang, str(langs[lang]).strip()) for lang in ("ar", "en")]
        v["values"] = list(v.get("values") or []) + [val]
        done.append(val)
    return done


REVALUE_VERSION = "curate.revalue.v1"   # كاتبُ قيمة الجواب المضافة الآن (‏`revalue`) — يُسجَّل في `extractor` بصدق


def revalue(store: Store, op: dict, stamp: str, queue: list[dict]) -> dict:
    """**قيمةُ جوابٍ تُضاف الآن** (P-012 المرحلة 2 · D-147 §٣): سؤالُ قيمةٍ («كيف يورث الجدّ مع الإخوة؟») رُمِّزت
    أقوالُه كلُّها `THABIT` بلا قيد، والجوابُ — مذهبُ زيدٍ أو عليٍّ أو ابن مسعود — **لم يقرأه قيدٌ قطّ**. فلا يصحّ
    `valuate` (القيمةُ غيرُ مشهودةٍ في قيدٍ محكوم)، بل:
    ١) متغيّرٌ معدودٌ جديدٌ دورُه `jawab` بقيمه، واسمُه ونصوصُ قيمه بلغتين (‏`provenance: machine` بصدق، INV-11)؛
    ٢) **كلُّ قولٍ حيٍّ قولٌ جديدٌ R0** (INV-08) بالرمز نفسِه (أو بما في `recode`) والقيدِ نفسِه و`ruling.value`:
       دعاواه الأصليّة على مواضعها نفسِها `disputed` بلا مدقّق، وبندُ طابورٍ «النموذج الثاني لم يوافق» فتلتقطه
       الورقةُ العمياء؛ ودعاوى التعاضد لا تُنقل (شهدت على غير القيمة)، والقديمُ تُقاعَد دعاواه «أُعيد ترميزه: <الجديد>»؛
    ٣) `drop_vars`: متغيّرٌ لا يقرؤه بعدها قولٌ حيّ يُوسم `dropped_var:` فلا يُشحن (‏`pack.drop_opinion_vars`)؛
    ٤) ⛔ لا قولَ حيّاً يبقى بلا قيمة (حارسُ `value`): كلُّ قولٍ حيٍّ مذكورٌ في `recode` أو `drop` بسببه.
    والمسألةُ تبقى محجوبةً حتى تُحكَّم الورقة ثم `release`."""
    from .claims import JAWAB, VALUE_HUKMS
    from .extract import HUKMS, extractor_family
    from .recast import fresh_id
    from .review import DISPUTE
    out = {"recoded": [], "dropped": [], "vars": [], "texts": 0, "unlinked": []}
    mf, m = store.find(op["masala"], "Masala")
    why = str(op.get("why") or "").strip()
    if m.get("status") == "retired":
        raise SystemExit(f"{m['id']}: مسألةٌ متقاعدة")
    if not why:
        raise SystemExit(f"{m['id']}: `revalue` بلا سببٍ صريح")
    spec = op.get("var") or {}
    key = str(spec.get("key") or "")
    if not re.fullmatch(r"[a-z][a-z0-9_]*", key):
        raise SystemExit(f"{m['id']}: مفتاحُ المتغيّر لاتينيٌّ صغير ({key!r})")
    prefix = m["id"][len("masala:"):].split(".")
    vid = f"var:{prefix[0]}.{prefix[1]}.{key}"
    values = spec.get("values") or {}
    if len(values) < 2 or not all(re.fullmatch(r"[a-z][a-z0-9_]*", v) for v in values):
        raise SystemExit(f"{vid}: قيمتان فأكثر بمفاتيح لاتينية صغيرة")
    name = spec.get("name") or {}
    for lang in ("ar", "en"):
        if not str(name.get(lang) or "").strip() or not all(str((t or {}).get(lang) or "").strip()
                                                              for t in values.values()):
            raise SystemExit(f"{vid}: اسمُ المتغيّر ونصُّ كلّ قيمةٍ بالعربية والإنجليزية (INV-11: مفتاح × لغة)")
    recode, drops = op.get("recode") or {}, op.get("drop") or {}
    live = [q for q in store.all("Qawl") if q["masala_id"] == m["id"] and _live(store, q)]
    done = [q for q in live if isinstance(q["ruling"].get("value"), dict)]
    if done and len(done) == len(live) and all(q["ruling"]["value"]["var"] == vid for q in done):
        return out   # طُبّق من قبل
    if done:
        raise SystemExit(f"{m['id']}: أقوالٌ حيّةٌ لها قيمةٌ من قبل ({done[0]['id']}) — مسارُها `valuate`")
    missing = sorted(q["id"] for q in live if q["id"] not in recode and q["id"] not in drops)
    if missing:
        raise SystemExit(f"{m['id']}: أقوالٌ حيّةٌ لم تُذكر في `recode` ولا `drop` — يبقى قولٌ بلا قيمة: {missing}")
    for qid in list(recode) + list(drops):
        if qid not in {q["id"] for q in live}:
            raise SystemExit(f"{qid}: ليس قولاً حيّاً من أقوال {m['id']}")
    # ١) المتغيّرُ ونصوصُه (أو هو موجودٌ بالقيم نفسِها من شوطٍ سابقٍ لم يكتمل)
    try:
        _, v = store.find(vid, "Variable")
        if v.get("values") != list(values) or v.get("role") != JAWAB:
            raise SystemExit(f"{vid}: موجودٌ بقيمٍ أو دورٍ آخر — لا يُعاد تعريفُه")
    except SystemExit as e:
        if "لا كيان" not in str(e):
            raise
        nk = f"text:{prefix[0]}.{prefix[1]}.{key}.name"
        if vid in store.taken:
            raise SystemExit(f"{vid}: معرّفٌ مستعملٌ من قبل (INV-08)")
        store.taken.add(vid)
        rows = [{"entity": "Variable", "id": vid, "name_key": nk, "type": "enum", "values": list(values), "role": JAWAB}]
        for lang in ("ar", "en"):
            rows.append(dict(_text(vid, nk, lang, name[lang].strip()), provenance="machine"))
            for val, t in values.items():
                rows.append(dict(_text(vid, f"{nk}.value.{val}", lang, t[lang].strip()), provenance="machine"))
                out["texts"] += 1
        store.files[mf] += rows
        out["vars"].append(vid)
    m["variables"] = sorted(set(m.get("variables", [])) | {vid})
    # ٢) الأقوالُ الجديدة R0 بقيمتها
    for qid, rs in recode.items():
        _, q = store.find(qid, "Qawl")
        val, hukm = rs.get("value"), rs.get("hukm", q["ruling"]["hukm"])
        if val not in values:
            raise SystemExit(f"{qid}: قيمةٌ ليست من قيم {vid}: {val!r}")
        if hukm not in HUKMS or hukm not in VALUE_HUKMS:
            raise SystemExit(f"{qid}: الرمز {hukm} لا يُقرن بقيمة جواب (المسموح: {'/'.join(sorted(VALUE_HUKMS))})")
        if q.get("rationale_key"):
            raise SystemExit(f"{qid}: للقول نصُّ تعليلٍ بُني على الترميز القديم — لا تفعله هذه الأداة")
        lv = _live(store, q)
        own = [k for k in lv if not _is_corroboration(k)]
        if not own:
            raise SystemExit(f"{qid}: لا دعوى أصليّةً حيّة (كلُّها تعاضد) — لا يُرمَّز قولٌ بلا موضعه")
        nq = fresh_id(f"qawl:{m['id'][len('masala:'):]}.{q['madhhab']}", store.taken)
        old = q["ruling"]["hukm"]
        new_claims = []
        for k in own:
            ncid = "claim:" + hashlib.sha1(f"{k['locus_ids'][0]}|{nq}".encode()).hexdigest()[:16]
            if ncid in store.taken:
                raise SystemExit(f"{ncid}: معرّفُ دعوى مستعملٌ من قبل (INV-08)")
            store.taken.add(ncid)
            who = q.get("holder") or q["madhhab"]
            new_claims.append(dict(
                {key: value for key, value in k.items() if key != "extractor_family"}, id=ncid, subject_ref=nq, statement=f"{who}: {hukm}", trust="R0", status="disputed",
                verifier={"models": [], "agree": False},
                **({"extractor_family": fam} if (fam := extractor_family(REFRAME_WRITER)) else {}),
                extractor={"model": REFRAME_WRITER, "version": REVALUE_VERSION, "run": f"curate:{stamp}"},
                history=[f"{stamp} {REFRAME_MARK} من {qid} ({old}←{hukm}، وقيمةُ الجواب {vid}={val} تُضاف الآن ولم "
                         f"يقرأها قيدُه): {why} — ينتظر تحكيماً أعمى"]))
        for k in lv:
            _retire(k, stamp, f"{REFRAME_MARK}: {nq} ({old}←{hukm}={val}) — "
                              + ("دعوى تعاضدٍ على الترميز القديم، تُعاد في جولة تعاضد" if _is_corroboration(k) else why))
        nqr = dict(q, id=nq, ruling={"hukm": hukm, "conditions": q["ruling"]["conditions"],
                                     "value": {"var": vid, "value": val}},
                   claims=[k["id"] for k in new_claims], trust="R0")
        store.files[mf] += new_claims + [nqr]
        store.drop_table_rows(qid)
        _, locus = store.find(new_claims[0]["locus_ids"][0], "Locus")
        queue[:] = [r for r in queue if not (r.get("why") == DISPUTE and r.get("qawl") == qid)]
        queue.append({"why": DISPUTE, "qawl": nq, "excerpt": locus.get("excerpt", ""), "recoded_from": qid,
                      "model": REFRAME_WRITER,
                      "verifier": {"agree": False, "why": "أُعيد ترميزُه بقيمة جوابٍ تُضاف الآن — يُحكَّم بورقةٍ عمياء"}})
        out["recoded"].append((qid, nq))
    # ٣) القولُ الذي لا قيمةَ له في المتغيّر: يُسقط ويُوسم (INV-12)
    for qid, dwhy in drops.items():
        _, q = store.find(qid, "Qawl")
        if not str(dwhy or "").strip():
            raise SystemExit(f"{qid}: `drop` بلا سبب")
        for k in _live(store, q):
            _retire(k, stamp, f"{REFRAME_MARK}: لا قيمةَ له في {vid} — {dwhy}")
        store.drop_table_rows(qid)
        queue[:] = [r for r in queue if not (r.get("why") == DISPUTE and r.get("qawl") == qid)]
        m["tags"] = sorted(set(m.get("tags", [])) | {f"{UNFORMULATED}{qid}"})
        out["dropped"].append(qid)
    # ٤) متغيّرٌ لا يقرؤه قولٌ حيّ: يُوسم ولا يُحذف (الأقوالُ المتقاعدة تقرؤه، INV-08)
    for dv in op.get("drop_vars") or []:
        if dv not in m.get("variables", []):
            raise SystemExit(f"{m['id']}: لا تقرأ {dv}")
        if any(dv in expr_vars(q["ruling"]["conditions"]) for q in store.all("Qawl")
               if q["masala_id"] == m["id"] and _live(store, q)):
            raise SystemExit(f"{dv}: يقرؤه قولٌ حيٌّ في {m['id']} — لا يُوسم ساقطاً")
        tag = f"{DROPPED_VAR}{dv}"
        if tag not in m.get("tags", []):
            m["tags"] = sorted(set(m.get("tags", [])) | {tag})
    if out["recoded"] or out["dropped"]:
        for f in EXPLAIN_FIELDS:
            if m.pop(f, None):
                out["unlinked"].append(f)
    return out


ADD_VAR_ROLES = ("shart", "mani", "sabab")   # دورُ الواقعة في المخطط («condition» = `shart`)؛ و`jawab` لـ`valuate` وحده


def add_var(store: Store, op: dict, stamp: str, queue: list[dict]) -> dict:
    """متغيّرٌ شرطيٌّ منطقيٌّ جديدٌ في مسألة، وأقوالٌ جديدةٌ R0 تقرؤه على مواضعَ قائمة (انظر رأس الوحدة)."""
    from .extract import HUKMS, MADHHABS, extractor_family
    from .recast import fresh_id
    from .review import DISPUTE
    out = {"var": None, "added": []}
    mf, m = store.find(op["masala"], "Masala")
    if m.get("status") == "retired":
        raise SystemExit(f"{m['id']}: مسألةٌ متقاعدة — لا يُضاف إليها متغيّر")
    why = str(op.get("why") or "").strip()
    if not why:
        raise SystemExit(f"{m['id']}: `add_var` بلا سببٍ صريح")
    var = str(op.get("var") or "")
    stem = m["id"][len("masala:"):].split(".")
    if not var.startswith("var:" + ".".join(stem[:2]) + ".") or not re.fullmatch(r"var:[a-z0-9_.]+", var):
        raise SystemExit(f"{var!r}: معرّفُ المتغيّر من باب مسألته وقطعتها (var:{'.'.join(stem[:2])}.<اسم>)")
    if op.get("type", "bool") != "bool":
        raise SystemExit(f"{var}: `add_var` يضيف متغيّراً منطقياً (bool) وحده — المعدودُ يحتاج نصوصَ قيمٍ بلفظ المقتطف")
    role = op.get("role", "shart")
    if role not in ADD_VAR_ROLES:
        raise SystemExit(f"{var}: الدورُ {role!r} ليس دورَ واقعة ({'/'.join(ADD_VAR_ROLES)}) — والجوابُ بـ`valuate`")
    names = {lang: str(op.get(f"name_{lang}") or "").strip() for lang in ("ar", "en")}
    if not all(names.values()):
        raise SystemExit(f"{var}: اسمُ المتغيّر بلغتيه شرط (INV-11: مفتاح × لغة)")
    specs = op.get("qawls") or []
    if not specs:
        raise SystemExit(f"{var}: متغيّرٌ لا يقرؤه قولٌ جديد لا معنى له — اذكر `qawls`")
    key = f"text:{var[len('var:'):]}.name"
    # ١) المتغيّر: جديدٌ لم يُستعمل قطّ (INV-08)، أو هو نفسُه من تطبيقٍ سابق (الإعادةُ بلا أثر)
    if var in store.taken:
        f_, old = store.find(var, "Variable")
        if var not in m.get("variables", []) or old.get("type") != "bool" or old.get("role") != role:
            raise SystemExit(f"{var}: معرّفٌ مستعملٌ من قبل (INV-08) — اختر غيره")
        _, t = store.find(f"{key}.ar", "Text")
        if t["body"] != names["ar"]:
            raise SystemExit(f"{var}: موجودٌ باسمٍ آخر «{t['body']}» — لا يُعاد تعريفُه")
    else:
        rows = [{"entity": "Variable", "id": var, "name_key": key, "type": "bool", "role": role},
                _text(var, key, "ar", names["ar"]), _text(var, key, "en", names["en"])]
        store.taken |= {r["id"] for r in rows}
        m["variables"] = sorted(set(m.get("variables", [])) | {var})
        i = store.files[mf].index(m)
        store.files[mf][i + 1:i + 1] = rows
        out["var"] = var
    mvars = set(m["variables"])
    # ١ب) مسألةٌ جوابُها قيمة (P-012): كلُّ قولٍ جديدٍ يحمل `value` من متغيّر جوابها، وقيمٌ تُضاف الآن (‏`jawab_values`)
    #     تُكتب بنصّيها — جديدةٌ لأقوالٍ جديدةٍ R0 بورقةٍ عمياء، فلا تُشترط مشهودةً في قيدٍ محكوم (ذاك `valuate`)
    from .claims import JAWAB, VALUE_HUKMS
    jawab = sorted(x for x in mvars if (store.find(x, "Variable")[1].get("role") == JAWAB))
    replace = list(op.get("replace") or [])
    _add_jawab_values(store, m, mf, jawab, specs, op.get("jawab_values") or {})
    # ٢) الأقوال: كلُّ قولٍ جديدٌ R0 بمعرّفٍ جديد ودعوى `disputed` على موضعٍ قائمٍ في مسألته
    cited = {li for q in store.all("Qawl") if q["masala_id"] == m["id"]
             for cid in q.get("claims", []) for li in store.find(cid, "Claim")[1].get("locus_ids", [])}
    heirs: dict[str, list[str]] = {}   # السلفُ المستبدَل ⇐ أخلافُه (‏`replace`)
    for spec in specs:
        madhhab, hukm, cond = spec.get("madhhab"), spec.get("hukm"), spec.get("conditions")
        holder, lid = str(spec.get("holder") or "").strip(), spec.get("locus")
        if madhhab not in MADHHABS or hukm not in HUKMS:
            raise SystemExit(f"{var}: مذهبٌ أو حكمٌ غيرُ مسموح ({madhhab!r}, {hukm!r})")
        if not holder:
            raise SystemExit(f"{var}: قائلُ القول الجديد مفقود — يُكتب كما في المقتطف")
        if not isinstance(cond, dict) or var not in expr_vars(cond):
            raise SystemExit(f"{var}: قيدُ القول الجديد لا يقرأ المتغيّر الجديد — ليس هذا عملَ `add_var`")
        if expr_vars(cond) - mvars:
            raise SystemExit(f"{var}: القيدُ يقرأ ما ليس من متغيّرات {m['id']}: {sorted(expr_vars(cond) - mvars)}")
        if lid not in cited:
            raise SystemExit(f"{lid}: ليس موضعاً قائماً لدعوى في {m['id']} — لا يُكتب قولٌ على موضعٍ لم تُسند إليه مسألتُه")
        _, locus = store.find(lid, "Locus")
        if spec.get("rank") is not None and spec["rank"] not in RANKS_FROM_TEXT:
            raise SystemExit(f"{var}: الرتبةُ في المذهب من نصّ المقتطف: {RANKS_FROM_TEXT} وحدها")
        ruling = {"hukm": hukm, "conditions": cond}
        val = spec.get("value")
        if jawab and val is None:
            raise SystemExit(f"{var}: {m['id']} جوابُها قيمة ({', '.join(jawab)}) — القولُ الجديد بلا `value` "
                             f"يُعرض حكماً بلا جواب (حارسُ `value`، D-147)")
        if val is not None:
            if not isinstance(val, dict) or val.get("var") not in jawab:
                raise SystemExit(f"{var}: قيمةُ الجواب من متغيّر جواب المسألة وحده ({', '.join(jawab) or 'لا متغيّرَ جواب'})")
            if val.get("value") not in (store.find(val["var"], "Variable")[1].get("values") or []):
                raise SystemExit(f"{var}: «{val.get('value')}» ليست من قيم {val['var']} (أضفها بـ`jawab_values`)")
            if hukm not in VALUE_HUKMS:
                raise SystemExit(f"{var}: الرمز {hukm} لا يُقرن بقيمة جواب (المسموح: {'/'.join(sorted(VALUE_HUKMS))})")
            ruling["value"] = {"var": val["var"], "value": val["value"]}
        same = [q for q in store.all("Qawl") if q["masala_id"] == m["id"] and q["madhhab"] == madhhab
                and q.get("holder") == holder and q["ruling"] == ruling
                and any(lid in store.find(c, "Claim")[1].get("locus_ids", []) for c in q.get("claims", []))]
        if same:
            if not any(_live(store, q) for q in same):
                raise SystemExit(f"{same[0]['id']}: القولُ نفسُه كُتب من قبل ثم سقط — لا يُعاد بمعرّفٍ جديد")
            if spec.get("succeeds") in replace:
                heirs.setdefault(spec["succeeds"], []).append(same[0]["id"])
            continue   # طُبّق من قبل
        succ = spec.get("succeeds")
        if succ:
            _, oq = store.find(succ, "Qawl")
            if oq["masala_id"] != m["id"] or oq["madhhab"] != madhhab:
                raise SystemExit(f"{succ}: ليس سلفاً لهذا القول (مسألةٌ أو مذهبٌ آخر)")
            if _live(store, oq) and succ not in replace:
                raise SystemExit(f"{succ}: للسلف دعوى حيّة — تغييرُ رمزه بـ`reframe` لا `add_var` "
                                 f"(أو `replace` إن قسمه المتغيّرُ الجديد أقوالاً)")
        nq = fresh_id(f"qawl:{m['id'][len('masala:'):]}.{madhhab}", store.taken)
        ncid = "claim:" + hashlib.sha1(f"{lid}|{nq}".encode()).hexdigest()[:16]   # كما في `claim_rows`
        if ncid in store.taken:
            raise SystemExit(f"{ncid}: معرّفُ دعوى مستعملٌ من قبل (INV-08)")
        store.taken.add(ncid)
        claim = {"entity": "Claim", "id": ncid, "kind": "attribution", "subject_ref": nq,
                 "statement": f"{holder}: {hukm}", "locus_ids": [lid],
                 "extractor": {"model": REFRAME_WRITER, "version": ADD_VAR_VERSION, "run": f"curate:{stamp}"},
                 # D-295: كاتبُه وكيلُ Claude ولجنتُه من عائلته ⇐ وسمُ العائلة (D-266) كما يكتبه `claim_rows`،
                 #   وإلا أفلت من السقف فبلغ R3 بلا عائلةٍ أخرى (كذا shafii.3 في b194 قبل هذا الإصلاح)
                 **({"extractor_family": fam} if (fam := extractor_family(REFRAME_WRITER)) else {}),
                 "verifier": {"models": [], "agree": False}, "trust": "R0", "status": "disputed",
                 "history": [f"{stamp} {ADD_VAR_MARK} {var}" + (f" خلفاً لـ{succ}" if succ else "")
                             + f": {why} — ينتظر تحكيماً أعمى"]}
        nqr = {"entity": "Qawl", "id": nq, "masala_id": m["id"], "madhhab": madhhab, "holder": holder,
               "rank_in_madhhab": spec.get("rank") or "unknown", "ruling": ruling, "trust": "R0", "claims": [ncid]}
        store.files[mf] += [claim, nqr]
        queue.append({"why": DISPUTE, "qawl": nq, "excerpt": locus.get("excerpt", ""), "added_var": var,
                      **({"succeeds": succ} if succ else {}), "model": REFRAME_WRITER,
                      "verifier": {"agree": False, "why": f"قولٌ جديدٌ بقيدٍ على متغيّرٍ أُضيف إلى مسألته ({var}) — "
                                                          "يُحكَّم بورقةٍ عمياء"}})
        out["added"].append(nq)
        if succ in replace:
            heirs.setdefault(succ, []).append(nq)
    # ٣) السلفُ المستبدَل (‏`replace`): قولٌ حيٌّ يفصّل نصُّه حكمَه بالواقعة الجديدة فقسمه المتغيّرُ أقوالاً — تُقاعَد
    #    دعاواه بسببه وأسماءِ أخلافه (كما في `reframe`/`revalue`)، ويُحذف صفُّ جدوله وبندُ طابوره. ⛔ ولا يُستبدَل
    #    قولٌ لم يخلفه قولٌ جديدٌ واحدٌ على الأقلّ، ولا قولٌ من مسألةٍ أخرى.
    out["replaced"] = []
    for qid in replace:
        _, oq = store.find(qid, "Qawl")
        if oq["masala_id"] != m["id"]:
            raise SystemExit(f"{qid}: `replace` لقولٍ من مسألةٍ أخرى")
        if not heirs.get(qid):
            raise SystemExit(f"{qid}: `replace` بلا خَلَفٍ يسمّيه `succeeds` — لا يُقاعَد قولٌ بلا قولٍ يحمل حالَه")
        lv = _live(store, oq)
        if not lv:
            continue   # طُبّق من قبل
        for k in lv:
            _retire(k, stamp, f"{REFRAME_MARK}: قسمه المتغيّرُ {var} إلى {' · '.join(heirs[qid])} — {why}")
        store.drop_table_rows(qid)
        queue[:] = [r for r in queue if not (r.get("why") == DISPUTE and r.get("qawl") == qid)]
        out["replaced"].append(qid)
    if out["added"]:
        for f in EXPLAIN_FIELDS:   # الشرحُ بُني على أقوالها قبل التفصيل
            m.pop(f, None)
    return out


def _add_jawab_values(store: Store, m: dict, mf: Path, jawab: list[str], specs: list[dict], add: dict) -> list[str]:
    """قيمُ جوابٍ **تُضاف الآن** لأقوال `add_var` الجديدة (P-012 · D-147 §٣): مفتاحٌ لاتينيٌّ صغير بنصّيه بلغتين
    (‏`machine` بصدق، INV-11) في متغيّر جواب المسألة. ⛔ لا تُضاف قيمةٌ لا يحملها قولٌ جديدٌ في الخطّة نفسِها، ولا بمعرّف
    نصٍّ مستعمل؛ والمضافةُ من قبل تُتخطّى (الإعادةُ بلا أثر)."""
    if not add:
        return []
    if len(jawab) != 1:
        raise SystemExit(f"{m['id']}: `jawab_values` لمسألةٍ لها متغيّرُ جوابٍ واحد (لها {jawab or 'لا شيء'})")
    _, v = store.find(jawab[0], "Variable")
    used = {(s.get("value") or {}).get("value") for s in specs if (s.get("value") or {}).get("var") == v["id"]}
    done = []
    for val, langs in add.items():
        if val in (v.get("values") or []):
            continue
        if not re.fullmatch(r"[a-z][a-z0-9_]*", str(val)):
            raise SystemExit(f"{v['id']}: مفتاحُ القيمة لاتينيٌّ صغير ({val!r})")
        if val not in used:
            raise SystemExit(f"{v['id']}: القيمة «{val}» لا يحملها قولٌ جديدٌ في الخطّة — لا تُضاف قيمةٌ بلا قائل")
        if not all(str((langs or {}).get(lang) or "").strip() for lang in ("ar", "en")):
            raise SystemExit(f"{v['id']}: نصُّ القيمة «{val}» بالعربية والإنجليزية (INV-11: مفتاح × لغة)")
        key = f"{v['name_key']}.value.{val}"
        ids = [f"{key}.{lang}" for lang in ("ar", "en")]
        if taken := [i for i in ids if i in store.taken]:
            raise SystemExit(f"{v['id']}: معرّفُ نصٍّ مستعملٌ من قبل {taken} (INV-08)")
        store.taken |= set(ids)
        store.files[mf] += [_text(v["id"], key, lang, str(langs[lang]).strip()) for lang in ("ar", "en")]
        v["values"] = list(v.get("values") or []) + [val]
        done.append(val)
    return done


def _add_var_lines(c, store_: dict, masail: set[str], fresh: set[str]) -> list[str]:
    """حرّاسُ الصياغة على الأقوال الجديدة **كأنها قُبلت** — والمسألةُ كأنّ حجبها رُفع (الحرّاسُ تتخطّى المحجوبة):
    متغيّرُ الرأي (لا يصير المتغيّرُ الجديدُ مفرِّقاً للقائلين بحكمٍ واحد)، والتفصيلُ والقائلُ وصنفُ الرمز للجديد.
    ⛔ والأقوالُ التي لا تقرأ المتغيّر لا تُمسّ: تصدق على قيمتيه معاً كما كانت تصدق قبله."""
    from . import lint_claims, value_questions
    for q in fresh:
        c.entities[q] = dict(c.entities[q], trust="R1")
        for k in c.entities[q].get("claims", []):
            c.entities[k] = dict(c.entities[k], status="active", trust="R1")
    for mid in masail:
        tags = [t for t in c.entities[mid].get("tags", []) if not str(t).endswith(":held")]
        c.entities[mid] = dict(c.entities[mid], tags=tags)
    out = [x for x in value_questions.guard(c) if any(x.startswith(f"{mid}:") for mid in masail)]
    # وبنيةُ القيمة (حارسُ `value`): مسألةٌ جوابُها قيمة لا يبقى فيها قولٌ حيٌّ بلا قيمة، ولا متغيّرا جواب
    stems = tuple(f"qawl:{mid[len('masala:'):]}." for mid in masail) + tuple(f"{mid}:" for mid in masail)
    out += [x for x in value_questions.value_guard(c) if x.startswith(stems)]
    # حرّاسُ البناء أنفسُهم بإعفاءاتهم (لا نسخةٌ منها)، مقصورةً على أسطر الأقوال الجديدة
    lines = (lint_claims.split_rulings_guard(c, store_) + lint_claims.guard(c, store_)
             + lint_claims.hukm_class_guard(c))
    return out + [x for x in lines if any(x.startswith(f"{q}:") for q in fresh)]


RELEASABLE = (HELD, "camp_lost:held")   # وحدهما يُنزعان بـ`release`؛ وما سواهما من الوسوم يبقى


def release(store: Store, op: dict) -> list[str]:
    """ينزع وسمَي الحجب عن المسألة؛ وسكوتُ الحرّاس يُمتحن بعد الكتابة في `apply` (‏`_release_guards`)."""
    _, m = store.find(op["masala"], "Masala")
    if not str(op.get("why") or "").strip():
        raise SystemExit(f"{m['id']}: `release` بلا سببٍ صريح")
    gone = [t for t in m.get("tags", []) if t in RELEASABLE]
    if gone:
        m["tags"] = [t for t in m["tags"] if t not in RELEASABLE]
        if not m["tags"]:
            m.pop("tags")
    return gone


def _release_guards(base: Path, pack: str, masail: list[str], queue: list[dict]) -> list[str]:
    """ما ينطق به حرّاسُ الصياغة عن المسائل المرفوع حجبُها — على مدوّنة الحزمة كما يبنيها `pack` (بلا التدقيق:
    الدعاوى المرفوعةُ خارج ورقته حتماً، وذلك شرطٌ تالٍ يمنع البناء لا الرفع)."""
    from . import lint_claims, value_questions
    from .camps import guard as camp_guard
    from .pack import pack_corpus
    c = pack_corpus(pack, base)
    raw = load(base)
    ids = set(masail) | {q["id"] for q in raw.of("Qawl") if q["masala_id"] in masail}
    ids |= {k for q in raw.of("Qawl") if q["masala_id"] in masail for k in q.get("claims", [])}
    store_ = lint_claims.load_store()
    lines = (value_questions.guard(raw) + value_questions.value_guard(raw) + camp_guard(c, queue)
             + lint_claims.compound_questions_guard(c) + lint_claims.hukm_class_guard(c) + lint_claims.hal_polarity_guard(c)
             + lint_claims.scope_overreach_guard(c) + lint_claims.condition_values_guard(c)
             + lint_claims.split_rulings_guard(c, store_) + lint_claims.guard(c, store_))
    return [x for x in lines if any(re.search(rf"{re.escape(i)}(?![\w-]|\.\w)", x) for i in ids)]


def _as_accepted(c, fresh: set[str]) -> list[str]:
    """حارسُ الاتّساق يتخطّى R0: فيُمتحن الجديدُ **كأنه قُبل** (كما في `recast`)، وإلا مرّ الآن واحمرّ بعد التحكيم."""
    from .trust import consistency
    now = set(consistency(c))
    for q in fresh:
        if q in c.entities:
            c.entities[q] = dict(c.entities[q], trust="R1")
    return [x for x in consistency(c) if x not in now]


def _guards(c) -> list[str]:
    """حرّاسُ المعجم والترجمة (‏`i18n.guard`) والثقة والاتّساق (‏`trust.guard`) — يُقارن ما بعدُ بما قبلُ."""
    from . import i18n, trust
    return i18n.guard(c) + trust.guard(c)


def apply(ops: list[dict], pack: str = "faraid", base: Path | None = None, queue_path: Path | None = None,
          stamp: str | None = None) -> dict:
    from .review import _rows, _with_table
    from .trust import compute_rank, verified_loci
    base, qpath = base or ROOT / "claims", queue_path or QUEUE
    stamp = stamp or time.strftime("%Y-%m-%d")
    if any("source_question" in op for op in ops):
        from .source_question import apply as source_apply
        return source_apply(ops, pack, base, stamp)
    store = Store(base, pack)
    queue = _rows(qpath)
    before = {f: f.read_text(encoding="utf-8") for f in store.files}
    q_before = qpath.read_text(encoding="utf-8") if qpath.exists() else None
    stats = {"rehomed": [], "duplicates": 0, "retired_masail": 0, "ranks": 0, "split_vars": 0,
             "questions": 0, "recoded": [], "dropped": [], "unlinked": [], "held": 0, "vars": [],
             "valued": [], "value_texts": 0, "released": [], "added_vars": [], "added": []}
    touched: set[str] = set()
    added_in: set[str] = set()   # مسائلُ `add_var`: حرّاسُ صياغتها على الجديد كأنه قُبل
    guarded = False   # إعادةُ الترميز والحجبُ يمرّان بحرّاس الترجمة والثقة والاتّساق قبل أن يُقبلا
    for op in ops:
        kind = op["op"]
        if kind == "rehome":
            new = rehome(store, op, stamp, queue)
            if new:
                stats["rehomed"].append((op["qawl"], new))
                touched |= {op["qawl"], new}
        elif kind == "add_qawl":
            if not guarded:
                guard_before, guarded = _guards(load(base)), True
            r = add_qawl(store, op, stamp, queue)
            if r:
                stats.setdefault("added_qawls", []).append(r)
                touched.add(r["qawl"])
        elif kind == "holder":
            r = reholder(store, op, stamp, queue)
            if r:
                stats.setdefault("reheld", []).append(r)
                touched |= {r["old"], r["new"]}
        elif kind == "duplicate":
            if duplicate(store, op, stamp, queue):
                stats["duplicates"] += 1
                touched.add(op["qawl"])
        elif kind == "retire_masala":
            stats["retired_masail"] += retire_masala(store, op, stamp)
        elif kind == "new_masala":
            if not guarded:
                guard_before, guarded = _guards(load(base)), True
            if new_masala(store, op):
                stats.setdefault("new_masail", []).append((op.get("split_from") or op.get("for_khilaf"), op["masala"]))
        elif kind == "split_masala":
            r = split_masala(store, op, stamp, queue)
            if r["retired"]:
                stats.setdefault("split_masail", []).append((op["masala"], op["into"], r["claims"]))
                stats["retired_masail"] += 1
                touched |= set(r["qawls"])
        elif kind == "rank":
            stats["ranks"] += set_rank(store, op)
        elif kind == "split_var":
            stats["split_vars"] += split_var(store, op)
        elif kind == "reframe":
            if not guarded:
                guard_before, guarded = _guards(load(base)), True
            r = reframe(store, op, stamp, queue)
            stats["questions"] += r["question"]
            stats["recoded"] += r["recoded"]
            stats["dropped"] += r["dropped"]
            stats["unlinked"] += [(op["masala"], f) for f in r["unlinked"]]
            stats["vars"] += r["vars"]
            touched |= {x for pair in r["recoded"] for x in pair} | set(r["dropped"])
        elif kind == "valuate":
            if not guarded:
                guard_before, guarded = _guards(load(base)), True
            r = valuate(store, op, stamp)
            stats["valued"] += r["valued"]
            stats["value_texts"] += r["texts"]
            stats["added_values"] = stats.get("added_values", []) + [(op["var"], x) for x in r.get("added_values", [])]
        elif kind == "revalue":
            if not guarded:
                guard_before, guarded = _guards(load(base)), True
            r = revalue(store, op, stamp, queue)
            stats["recoded"] += r["recoded"]
            stats["dropped"] += r["dropped"]
            stats["jawab_vars"] = stats.get("jawab_vars", []) + r["vars"]
            stats["jawab_texts"] = stats.get("jawab_texts", 0) + r["texts"]
            stats["unlinked"] += [(op["masala"], f) for f in r["unlinked"]]
            touched |= {x for pair in r["recoded"] for x in pair} | set(r["dropped"])
        elif kind == "add_var":
            if not guarded:
                guard_before, guarded = _guards(load(base)), True
            r = add_var(store, op, stamp, queue)
            stats["added_vars"] += [r["var"]] if r["var"] else []
            stats["added"] += r["added"]
            added_in.add(op["masala"])
            touched |= set(r["added"]) | set(r.get("replaced", []))
            stats["replaced"] = stats.get("replaced", []) + r.get("replaced", [])
        elif kind == "release":
            gone = release(store, op)
            if gone:
                stats["released"].append((op["masala"], gone))
        elif kind == "retire_sabab":
            if retired := retire_sabab(store, op, stamp):
                stats.setdefault("retired_sabab", []).append((op["sabab"], retired))
        elif kind == "hold":
            if not guarded:
                guard_before, guarded = _guards(load(base)), True
            changed, unlinked = hold(store, op)
            stats["held"] += changed
            stats["unlinked"] += [(op["masala"], f) for f in unlinked]
        else:
            raise SystemExit(f"عمليةٌ مجهولة: {kind}")

    def write():
        for f, rows in store.files.items():
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")

    def restore(why: list[str]):
        for f, text in before.items():
            f.write_text(text, encoding="utf-8")
        if q_before is not None:
            qpath.write_text(q_before, encoding="utf-8")
        raise SystemExit("✗ فسدت المدوّنة فرُدّت الملفّات:\n" + "\n".join(why[:10]))

    write()
    c = load(base)
    if c.errors:
        restore(c.errors)
    # الرتبةُ المحسوبة للأقوال الملموسة وحدها، ثم صفُّ جدول القرار للجديد فوق R0
    ok = verified_loci(c)
    for f, rows in store.files.items():
        for r in rows:
            if r.get("entity") == "Qawl" and r["id"] in touched:
                r["trust"] = compute_rank(c, c.entities[r["id"]], ok)
    for f in store.files:
        for new in [n for _, n in stats["rehomed"]] + [r["new"] for r in stats.get("reheld", [])]:
            q = next((r for r in store.files[f] if r.get("id") == new), None)
            if q is not None and q["trust"] != "R0":
                store.files[f] = _with_table(store.files[f], new)
    write()
    c = load(base)
    if c.errors:
        restore(c.errors)
    if guarded:
        fresh = [e for e in _guards(c) if e not in guard_before]
        fresh += _as_accepted(load(base), {n for _, n in stats["recoded"]} | set(stats["added"])
                              | {r["qawl"] for r in stats.get("added_qawls", [])})
        if stats["added"]:
            from .lint_claims import load_store as lint_store
            fresh += _add_var_lines(load(base), lint_store(), added_in, set(stats["added"]))
        if fresh:
            restore(fresh)
    if stats.get("reheld"):
        # ⛔ القائلُ المصحَّح يمرّ بحارس القائل (D-134) على صفحة موضعه وجارتيها، بالإعفاء المعلَن في الخطّة وحده
        from .lint_claims import exemptions, guard as holder_guard
        from .arabic import normalize
        news = {r["new"] for r in stats["reheld"]}
        ex = exemptions() | {(x["claim"], normalize(x["name"])) for r in stats["reheld"] for x in r["exempt"]}
        if loud := [ln for ln in holder_guard(c, exempt=ex) if any(ln.startswith(f"{q}:") for q in news)]:
            restore(["القائلُ المصحَّح لا تُثبته صفحتُه:"] + loud)
    if stats["released"]:
        if loud := _release_guards(base, pack, [m for m, _ in stats["released"]], queue):
            restore(["لا يُرفع الحجبُ والحرّاسُ تنطق:"] + loud)
    qpath.parent.mkdir(parents=True, exist_ok=True)
    qpath.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in queue), encoding="utf-8")
    stats["ranks_now"] = {q: c.entities[q]["trust"] for q in sorted(touched) if q in c.entities}
    return stats


# D-193: وسمُ الخلاف داخل المذهب آليّاً من نصّ الكتاب. كتبُ المذاهب (المهذّب، حاشية الباجوري…) تحكي «وجهين» و«قولين»
#   و«روايتين» في كلّ باب، فيحمرّ حارسُ الاتّساق بحكمين «متناقضين» للمذهب من المصدر نفسه ما لم يُوسما. فلكلّ مجموعةٍ
#   يُنذر بها الحارس يُقرأ **نصُّ الصفحة** حول مقتطف كلّ قول (AUTORANK_BEFORE حرفاً قبله والمقتطفُ نفسُه)، وأقربُ لفظٍ
#   من الثلاثة يحسم الرتبة؛ وما لا لفظَ قريباً له يبقى للحَكَم (يبقى الحارسُ أحمرَ) — لا تخمين.
AUTORANK_BEFORE = 600
# التصريحُ بالخلاف «(ف)فيه وجهان/قولان/روايتان» يُقدَّم على أقرب لفظ: «ففيه وجهان بناءً على القولين في …» وجهان لا قولان
_DECLARE = re.compile(r"(?:ف?في(?:ه|ها)|وفي(?:ه|ها))\s+(وجهان|قولان|روايتان)")
_DECLARED = {"وجهان": "wajh", "قولان": "qawl", "روايتان": "riwaya"}
# D-205: الأنماطُ تُطابَق على نصٍّ **مطبَّع** (ة⇐ه · أ⇐ا · ى⇐ي)، فتُكتب بصيغته المطبَّعة؛ وكان «رواية أخرى» و«عنه رواية»
#   بالتاء المربوطة لا يطابقان شيئاً قطّ. وأُضيف ما يحكي به ابنُ رشد قولَي الإمام: «واختلف قول مالك… فمرّةً… ومرّةً…»
#   (الحليّ المتّخذ للكراء، البداية ص231 — أحمرَ به القفلُ في الشوط 172)، و«قوليه» و«قوله الآخر» و«اختلفت الرواية».
# وصيغُ الجمع بالعدد أو بالإضافة (2026-10-28، زاد المعاد): «ثلاثة أقوال وهي روايات منصوصات عن أحمد: أحدها…» (ص102)
#   و«وأحمد في إحدى الروايات عنه» (ص133) — أحمرا القفلَ في الشوط 197. ⛔ لا «أقوال/روايات» مطلقةً: «أقوال الصحابة» و«في
#   بعض الروايات» (روايات الحديث) ليستا خلافاً داخل المذهب.
_RANK_WORDS = (("wajh", re.compile(r"وجه(?:ان|ين)|الوجه(?:ين|ان)|احد الوجهين|وجهيه|الوجه الاخر|قول بعض اصحابنا"
                                   r"|ثلاثه اوجه|اربعه اوجه|احد الاوجه")),
               ("qawl", re.compile(r"قول(?:ان|ين)|القول(?:ين|ان)|احد قولي|قولي الشافعي|قوليه|قوله الاخر|اختلف قول"
                                   r"|ثلاثه اقوال|اربعه اقوال|احد الاقوال")),
               ("riwaya", re.compile(r"رواي(?:تان|تين)|الرواي(?:تين|تان)|روايه (?:اخري|ثانيه|ثالثه)|عنه روايه"
                                     r"|روايتيه|الروايه الاخري|اختلفت الروايه"
                                     r"|ثلاث روايات|اربع روايات|احدي الروايات|الروايات عنه|روايات عنه|روايات عن"
                                     r"|روايات منصوصات")))


def _rank_word(window: str) -> tuple[str, str] | None:
    """آخرُ تصريحٍ «فيه وجهان/قولان/روايتان» في النافذة، وإلا أقربُ لفظِ خلافٍ إلى المقتطف: (الرتبة، اللفظ)."""
    from .arabic import normalize
    window = normalize(window)     # D-205: الأنماطُ بالصيغة المطبَّعة، فالنافذةُ تُطبَّع أيّاً كان مصدرُها
    declared = list(_DECLARE.finditer(window))
    if declared:
        m = declared[-1]
        return _DECLARED[m.group(1)], m.group(0)
    best = None
    for rank, rx in _RANK_WORDS:
        for m in rx.finditer(window):
            if best is None or m.end() > best[2]:
                best = (rank, m.group(0), m.end())
    return (best[0], best[1]) if best else None


def autorank_ops(pack: str, base: Path | None = None) -> list[dict]:
    """عملياتُ `rank` لكلّ مجموعةٍ ينذر بها حارسُ الاتّساق ويسمّي نصُّ الصفحة خلافَها (وجهين/قولين/روايتين)."""
    from .arabic import normalize
    from .trust import consistency, load_store
    c = load(base or ROOT / "claims")
    stores: dict[str, str] = {}
    ops: list[dict] = []
    for err in consistency(c):
        ids = re.findall(rf"qawl:{re.escape(pack)}\.[\w.]+", err)
        if len(ids) < 2:
            continue
        found = []
        for qid in ids:
            q = c.entities.get(qid) or {}
            loc = next((c.entities[li] for cid in q.get("claims", []) if cid in c.entities
                        for li in c.entities[cid].get("locus_ids", []) if li in c.entities), None)
            if not loc:
                break
            sid = loc["source_id"]
            if sid not in stores:
                stores[sid] = normalize("\n".join(r["text"] for r in load_store(sid)))
            page_text, ex = stores[sid], normalize(loc["excerpt"])
            i = page_text.find(ex[:40])
            window = (page_text[max(0, i - AUTORANK_BEFORE):i] if i >= 0 else "") + ex
            found.append((qid, _rank_word(window)))
        if len(found) != len(ids) or any(w is None for _, w in found):
            continue
        ranks = {w[0] for _, w in found}
        if len(ranks) != 1:     # ألفاظٌ مختلفة (وجهٌ وقول) في مجموعةٍ واحدة: للحَكَم لا للآلة
            continue
        for qid, (rank, word) in found:
            ops.append({"op": "rank", "qawl": qid, "rank": rank,
                        "why": f"آليّاً من نصّ الصفحة «{word}» قبل المقتطف: خلافٌ داخل المذهب لا تناقض (D-193)"})
    return ops


def main(argv: list[str]) -> int:
    if argv and argv[0] == "autorank":   # D-193: python -m fiqhlab_factory.curate autorank <pack> [--dry-run]
        pack = next((a for a in argv[1:] if not a.startswith("--")), "faraid")
        ops = autorank_ops(pack)
        print(f"وسمٌ آليٌّ للخلاف داخل المذهب ({pack}): {len(ops)} قولاً")
        for o in ops:
            print(f"  {o['qawl']} ⇐ {o['rank']} · {o['why']}")
        if ops and "--dry-run" not in argv:
            plan = ROOT / "qa" / f"curation_{pack}_autorank.jsonl"
            with plan.open("a", encoding="utf-8") as f:
                f.writelines(json.dumps(o, ensure_ascii=False) + "\n" for o in ops)
            _say(apply(ops, pack))
        return 0
    if not argv or argv[0] != "apply":
        print(__doc__)
        return 2
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    rest = [a for i, a in enumerate(argv[1:], 1) if not a.startswith("--") and not argv[i - 1] == "--plan"]
    pack = rest[0] if rest else "faraid"
    plan = Path(opts["--plan"]) if "--plan" in opts else PLAN
    ops = [json.loads(ln) for ln in plan.read_text(encoding="utf-8").splitlines() if ln.strip()]
    if "--dry-run" in argv:
        # ⛔ لا كتابةَ ولا ردَّ في الحقيقية: تُنسخ `claims/` كلُّها (ومعها `common/` والقفل) والطابور إلى
        #    مجلّدٍ مؤقّت، ويُطبَّق هناك، ويُطبع ما كان سيحدث — ثم يُمحى المؤقّت.
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "claims"
            shutil.copytree(ROOT / "claims", base)
            if any("source_question" in op for op in ops):
                from .source_question import plan_path
                source_plan = plan_path(ROOT / "claims")
                if source_plan.exists():
                    plan_path(base).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(source_plan, plan_path(base))
            queue = Path(tmp) / "review_queue.jsonl"
            if QUEUE.exists():
                shutil.copy(QUEUE, queue)
            stats = apply(ops, pack, base=base, queue_path=queue)
            print("(تجربة على نسخةٍ مؤقّتة — لم يُكتب في claims/ ولا qa/ شيء)")
            _say(stats)
            # وما يبقى بعد الخطّة من «متغيّر الرأي» غيرَ محجوب: يجب أن يكون صفراً قبل التطبيق
            from .value_questions import scan
            left = [f for f in scan(load(base), pack) if HELD not in f["tags"]]
            print(f"  متغيّرُ الرأي بعد الخطّة (غيرُ محجوب): {len(left)}"
                  + "".join(f"\n    {f['masala']} ({f['var']})" for f in left))
        return 0
    stats = apply(ops, pack)
    _say(stats)
    if lines := [x for r in stats.get("reheld", []) for x in r["exempt"]]:
        print(f"  سطورُ إعفاءٍ جديدة في qa/lint/holder_exempt.jsonl: {write_exempt(lines)}")
    return 0


def write_exempt(lines: list[dict], path: Path | None = None) -> int:
    """يلحق سطورَ إعفاء القائل المصحَّح (D-306) بسجلّ الإعفاء — ولا يكرّر سطراً قائماً (الدعوى والعلَم)."""
    from .arabic import normalize
    from .lint_claims import EXEMPT
    path = path or EXEMPT
    have = {(r["claim"], normalize(r["name"])) for r in
            (json.loads(ln) for ln in (path.read_text(encoding="utf-8").splitlines() if path.exists() else []) if ln.strip())}
    fresh = [x for x in lines if (x["claim"], normalize(x["name"])) not in have]
    if fresh:
        with path.open("a", encoding="utf-8") as fh:
            fh.writelines(json.dumps(x, ensure_ascii=False) + "\n" for x in fresh)
    return len(fresh)


def _say(stats: dict) -> None:
    if "source_questions" in stats:
        for _, mid in stats["new_masail"]:
            print(f"  سؤال قيمة مصدري جديد محجوب: {mid} (بلا قول أو جسر)")
        print(f"✓ أسئلة مصدرية جديدة: {stats['source_questions']}؛ الإعادة المطابقة بلا أثر")
        return
    for old, new in stats["rehomed"]:
        print(f"  نُقل {old} ⇐ {new}")
    for r in stats.get("added_qawls", []):
        print(f"  قولٌ جديد {r['qawl']} من موضعٍ جديد {r['locus']} (R0 إلى الطابور)")
    for r in stats.get("reheld", []):
        print(f"  صُحّح قائلُ {r['old']} ⇐ {r['new']} ({len(r['claims'])} دعوى جديدة على المواضع نفسها)")
    print(f"✓ التصحيح: نُقل {len(stats['rehomed'])} قولاً · تقاعد {stats['duplicates']} مكرَّراً · "
          f"{stats['retired_masail']} مسألةً مدموجة · {stats['ranks']} رتبةً في المذهب · {stats['split_vars']} متغيّراً مفكوكاً")
    for old, new in stats["recoded"]:
        print(f"  أُعيد ترميزه {old} ⇐ {new} (R0 إلى الطابور)")
    for q in stats["dropped"]:
        print(f"  أُسقط {q} ووُسمت مسألتُه {UNFORMULATED}")
    for m, f in stats["unlinked"]:
        print(f"  فُكّ ربطُ {f} عن {m}")
    for v in stats["vars"]:
        print(f"  حُذف متغيّرُ الرأي {v} من قيود الأقوال الحيّة (ووُسمت مسألتُه {DROPPED_VAR})")
    print(f"✓ سؤالُ القيمة: {stats['questions']} نصَّ سؤالٍ أُعيد · {len(stats['recoded'])} قولاً أُعيد ترميزه · "
          f"{len(stats['dropped'])} أُسقط · {stats['held']} مسألةً حُجبت ({HELD})")
    for v in stats.get("jawab_vars", []):
        print(f"  متغيّرُ جوابٍ جديد {v} (‏`revalue`) — وأقوالُه الجديدة R0 إلى الطابور")
    if stats.get("jawab_texts"):
        print(f"  {stats['jawab_texts']} نصَّ قيمةٍ جديداً بلغتين لمتغيّرات الجواب الجديدة (‏machine)")
    for q, val in stats.get("valued", []):
        print(f"  قيمةُ الجواب {q} = {val} (المعرّفُ نفسُه)")
    for m, tags in stats.get("released", []):
        print(f"  رُفع الحجبُ عن {m}: {' · '.join(tags)}")
    for s, claims in stats.get("retired_sabab", []):
        print(f"  تقاعدت دعوى السبب {s}: {'، '.join(claims)} (يبقى في claims/ ويخرج من الحزمة)")
    for v in stats.get("added_vars", []):
        print(f"  أُضيف المتغيّر {v}")
    for q in stats.get("added", []):
        print(f"  قولٌ جديد {q} (R0 إلى الطابور)")
    for q in stats.get("replaced", []):
        print(f"  تقاعدت دعاوى {q}: قسمه المتغيّرُ الجديد أقوالاً")
    for old, new in stats.get("new_masail", []):
        print(f"  مسألةٌ جديدةٌ محجوبة {new} (من قسمة {old})")
    for old, into, claims in stats.get("split_masail", []):
        print(f"  قُسمت {old} ⇐ {'، '.join(into)} (تقاعدت {len(claims)} دعوى)")
    print(f"✓ قيمةُ الجواب: {len(stats.get('valued', []))} قولاً · {stats.get('value_texts', 0)} نصَّ قيمةٍ صُحّح · "
          f"{len(stats.get('released', []))} مسألةً رُفع حجبُها")
    for q, r in stats["ranks_now"].items():
        print(f"  {r}  {q}")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
