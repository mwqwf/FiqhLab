"""إصلاح آليّ لصنفٍ واحدٍ من أعطاب الاستخراج: «شرطٌ يقرأ متغيّراً ليس من المسألة».

**العلّة:** النموذج المستخرِج يكتب أحياناً شرطاً على مفتاحٍ لم يُعرّفه في `variables`،
فيُحتجز القول في الطابور صوناً لسلامة الرسم (شرطٌ على متغيّرٍ غير معرَّف لا يُقيَّم).
وهذه **علّةُ إعلانٍ ناقص لا علّةُ حقيقة**: المقتطف موجود، والنسبة لم تُدقَّق بعد.

**العلاج:** نسأل النموذج عن **تعريف المتغيّرات الغائبة وحدها** (نوعها وقيمها واسمها
بالعربية والإنجليزية) في سياق سؤال المسألة ونصّ صفحتها، ثم نُعلنها في المسألة
ونمرّر القول على **المسار العاديّ نفسه**: تدقيقٌ دلاليّ بنموذجٍ من عائلةٍ أخرى،
ورتبةُ R1 عند الموافقة وR0 عند النزاع، وبندُ طابورٍ عند عدم الموافقة.

⛔ ولا يُخترع هنا شيء: لا مقتطف، ولا حكم، ولا نسبة — المخترَع تعريفُ متغيّرٍ
كان النموذج نفسه قد بنى شرطه عليه، ولولا نسيانُه إعلانَه لَمَا وقع العطب.
⛔ ولا يُسقط الشرط ويُكتب القول مطلقاً: ذاك تحريفٌ للنصّ لا إصلاحٌ له.

تشغيل: python -m fiqhlab_factory.repair <pack> ["<كتاب>"] — ويعمل على مصادر الباب كلّها
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .arabic import normalize
from .claims import ROOT, expr_vars
from .arabic import literal
from .extract import (HUKMS, MADHHABS, TAQRIR_HOLDER, append, arabic_condition, batch_verdicts, bind, bind_to_masala, claim_rows, page_of_id,
                      ikhtiyar_voices, slug, snap, taqrir_madhhab, texts, value_texts, voice_of)
from .llm import EXTRACTOR, VERIFIER, Client, Exhausted, Pending, affirmed, VERIFIER_FALLBACK
from .reextract import pages_of
from .trust import load_store

VARS_PROMPT = """أنت مساعد في مصنع بيانات فقهية. عندنا مسألة من كتاب «{title}»، وشرطٌ على قولٍ فيها
يذكر مفاتيح متغيّرات **لم تُعرَّف**. عرّفها لنا من سياق النص، ولا تضف مسائل ولا أقوالاً ولا أحكاماً.

سؤال المسألة: {question}
المفاتيح الناقصة: {keys}
الشرط كما كُتب: {cond}

لكل مفتاح أعد: key (كما هو حرفاً بحرف)، type من bool|enum|int، values (قائمة نصوص، لـenum وحده)،
ومع `values`: `values_ar` و`values_en` كائنان مفتاحُهما القيمةُ ونصُّهما اسمُها بالعربية والإنجليزية
(‏القيمةُ تُعرض للمستخدم نصّاً لا رمزاً لاتينياً — INV-11)،
ar: اسم الواقعة بالعربية في كلمتين أو ثلاث (سؤالاً عن حال، مثل «استهلّ الجنين»)، en: مقابله الإنجليزي،
role اختياري من shart|mani|sabab.
أعد JSON فقط: {{"variables":[...]}}

نصّ الصفحة:
{text}
"""


def _queue_rows(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


STRAY = "شرط يقرأ متغيّراً ليس من المسألة"
FAILED = "تعذّر الإصلاح الآليّ"


def _flush_queue(qpath: Path, fixed: set[str], failed: dict[str, str] | None = None) -> None:
    """ما صار له قولٌ مكتوب يخرج من الطابور فوراً؛ وما أخفق فيه الإصلاحُ يُوسم بسببه (D-184) فلا يُعاد كلَّ شوط
    ولا يُعدّ معلّقاً — ويبقى في الطابور للحَكَم/الجلسة بمسوّدته و`was` الأصليّ."""
    rows = _queue_rows(qpath)
    kept, changed = [], False
    for r in rows:
        if r.get("why") == STRAY and r.get("qawl") in fixed:
            changed = True
            continue
        if failed and r.get("why") == STRAY and r.get("qawl") in failed:
            r = {**r, "why": f"{FAILED}: {failed[r['qawl']]}", "was": STRAY}
            changed = True
        kept.append(r)
    if changed:
        qpath.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept), encoding="utf-8")



def pending_targets(pack: str) -> list[dict]:
    """بنودُ «الشرط الشارد» للحزمة في الطابور — تقرؤها السلسلةُ لتقرّر شوطَ `repair` التالي (D-182)."""
    return [r for r in _queue_rows(ROOT / "qa" / "review_queue.jsonl")
            if r.get("why") == STRAY and r.get("qawl", "").startswith(f"qawl:{pack}.")]


def kitab_of_chunk(chunk_rows: list[dict], default: str | None) -> str | None:
    """كتابُ القطعة من `path[0]` لمواضعها (الفرائض كانت كتاباً واحداً مثبّتاً؛ حزمةُ الصلاة كتبٌ عدّة — D-177)."""
    for r in chunk_rows:
        if r.get("entity") == "Locus" and r.get("path"):
            return r["path"][0]
    return default


def repair(pack: str, kitab: str | None = None, deadline: float = 0) -> dict:
    """`kitab=None` ⇐ كتابُ كلّ قطعةٍ من مواضعها. `deadline` بالثواني ⇐ توقّفٌ نظيفٌ بين المسائل (يُستأنف بالشوط التالي)."""
    import time
    t0 = time.monotonic()
    root = ROOT / "claims" / pack
    qpath = ROOT / "qa" / "review_queue.jsonl"
    rows = _queue_rows(qpath)
    targets = [r for r in rows if r.get("why") == STRAY and r.get("qawl", "").startswith(f"qawl:{pack}.")]
    if not targets:
        print("✓ لا بند من هذا الصنف")
        return {}
    # ⛔ بنودُ الطابور تأتي من **مصادر الباب كلّها** لا من مصدرٍ واحد: كلُّ قطعةٍ اسمُها
    # `<سبيكة معرّف المصدر>.p<صفحة>`، فمنها يُعرف مصدرُها. وتشغيلُ الإصلاح على مصدرٍ واحد
    # كان يُفشل كلَّ قولٍ من الآخر صامتاً («لا موضع») لأن صفحاته ليست في المخزن المحمَّل.
    sources = {}
    for ln in (ROOT / "claims" / "common" / "sources.jsonl").read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        s = json.loads(ln)
        if s.get("entity") == "Source":
            sources[slug(s["id"].split(":", 1)[1])] = s

    _loaded: dict[str, dict] = {}

    _segs: dict[str, list[dict]] = {}

    def store_of(stem: str, book: str | None = None) -> dict:
        """(pages, page_text, title, source_id) لمصدر القطعة وكتابها، يُحمَّل مرّةً."""
        book = book or kitab or "كتاب الفرائض"
        key = f"{stem}|{book}"
        if key not in _loaded:
            s = sources[stem]
            # ⛔ متنُ المؤلف في هذا الكتاب وحدَه (‏`path[0]`)، لا المخزنُ كلُّه: كانت التصفيةُ بحقلٍ
            #    `kitab` لا وجود له، فيُلصق المقتطف بالشرح الكبير أو بكتابٍ آخر في الصفحة نفسها.
            if stem not in _segs:
                _segs[stem] = load_store(s["id"])
            pg = pages_of(_segs[stem], book)
            _loaded[key] = {"pages": pg, "title": s["title"], "source_id": s["id"], "taqrir": taqrir_madhhab(s),
                            "ikhtiyar": ikhtiyar_voices(s),   # D-215: صوتا كتاب الاختيار، وNone لغيره
                            "page_text": {p: "\n".join(x["text"] for x in v) for p, v in pg.items()}}
        return _loaded[key]
    ext, ver = Client(EXTRACTOR), Client(VERIFIER, fallback=VERIFIER_FALLBACK)

    # القول يُعرف مسألته من معرّفه: qawl:<pack>.b<page>.<masala>.<madhhab>[.n]
    by_masala: dict[str, list[dict]] = {}
    for r in targets:
        mid = "masala:" + r["qawl"][len("qawl:"):].rsplit(".", 1)[0]
        if mid.rsplit(".", 1)[-1].isdigit():
            mid = mid.rsplit(".", 1)[0]
        mid = mid.rsplit(".", 1)[0] if mid.rsplit(".", 1)[-1] in MADHHABS else mid
        by_masala.setdefault(mid, []).append(r)

    stats = {"masail": 0, "declared": 0, "fixed": 0, "agreed": 0, "disputed": 0, "failed": 0}
    fixed_qawls: set[str] = set()
    failed_qawls: dict[str, str] = {}
    done_masail = 0
    for mid, items in sorted(by_masala.items()):
        if deadline and time.monotonic() - t0 > deadline:
            left = len(by_masala) - done_masail
            print(f"⏱ المهلة {int(deadline)}ث: توقّفٌ نظيفٌ — بقيت {left} مسألة للشوط التالي", flush=True)
            stats["remaining_masail"] = left
            break
        done_masail += 1
        disputes: list[dict] = []
        page = page_of_id(mid)
        f = next((p for p in sorted(root.glob("*.jsonl")) if f'"{mid}"' in p.read_text(encoding="utf-8")), None)
        if f is None:
            stats["failed"] += len(items)
            failed_qawls.update({r["qawl"]: "لا ملفَّ للمسألة في الحزمة" for r in items})
            continue
        chunk_rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
        chunk_kitab = kitab_of_chunk(chunk_rows, kitab)
        masala = next((r for r in chunk_rows if r.get("entity") == "Masala" and r.get("id") == mid), None)
        if masala is None:
            stats["failed"] += len(items)
            failed_qawls.update({r["qawl"]: "لا صفَّ للمسألة في ملفّها" for r in items})
            continue
        scope = mid[len("masala:"):].split(".")[0] + "." + mid[len("masala:"):].split(".")[1]  # <pack>.b<page>
        stray = sorted({v for r in items for v in (r.get("stray_vars") or [])} |
                       {v for r in items if not r.get("stray_vars")
                        for v in expr_vars(bind(r["draft"].get("conditions") or {}, scope) or {})})
        # ما أُعلن في جولةٍ سابقة لا يُعاد سؤاله؛ ولا يُتخطّى القولُ لأجل ذلك:
        # الإعلانُ شرطٌ للإصلاح لا بديلٌ عنه، وتخطّيه كان يُبقي القولَ محتجزاً أبداً.
        stray = [v for v in stray if v not in masala.get("variables", [])]
        keys = [v.rsplit(".", 1)[-1] for v in stray]
        question = next((r.get("body", "") for r in chunk_rows
                         if r.get("entity") == "Text" and r.get("key") == masala.get("question_key", "")
                         and r.get("lang") == "ar"), "")
        st = store_of(f.stem.rsplit(".p", 1)[0], chunk_kitab)      # مصدرُ القطعة من اسم ملفّها، وكتابُها من مواضعها
        pages, page_text, title, source_id = st["pages"], st["page_text"], st["title"], st["source_id"]
        text = "\n".join(s["text"] for s in pages.get(page, []))[:6000]
        got = None
        if stray:
            got, _ = ext.ask(VARS_PROMPT.format(title=title, question=question, keys="، ".join(keys),
                                                cond=json.dumps(items[0]["draft"].get("conditions"), ensure_ascii=False),
                                                text=text), tag=f"repair-vars:{mid}")
        defs = {slug(str(v.get("key", ""))): v for v in ((got or {}).get("variables") or []) if isinstance(v, dict)}
        new_rows: list[dict] = []
        declared = []
        for vid, key in zip(stray, keys):
            v = defs.get(key)
            if not v or not (v.get("ar") or "").strip():
                continue
            new_rows.append({"entity": "Variable", "id": vid, "name_key": f"text:{vid[4:]}.name",
                             "type": v.get("type") if v.get("type") in ("bool", "enum", "int") else "bool",
                             **({"values": [str(x) for x in v["values"]]} if v.get("values") else {}),
                             **({"role": v["role"]} if v.get("role") in ("shart", "mani", "sabab") else {})})
            new_rows += texts(vid, f"{vid[4:]}.name", "name", v.get("ar", ""), v.get("en", ""))
            new_rows += value_texts(vid, v)
            declared.append(vid)
        if stray and not declared:
            stats["failed"] += len(items)
            failed_qawls.update({r["qawl"]: "المستخرِج لم يُعلن المتغيّرَ الشارد باسمٍ عربيّ" for r in items})
            continue
        stats["masail"] += 1
        stats["declared"] += len(declared)
        masala["variables"] = sorted(set(masala.get("variables", [])) | set(declared))
        var_ids = set(masala["variables"])
        names = {r["key"]: r["body"] for r in chunk_rows + new_rows
                 if r.get("entity") == "Text" and r.get("lang") == "ar" and r.get("kind") == "name"}
        vardefs = [{"key": v.rsplit(".", 1)[-1], "ar": names.get(f"text:{v[4:]}.name", "")} for v in var_ids]

        # D-183: التحقّقُ مجمَّعاً كما في الاستخراج (`batch_verdicts`): نداءٌ واحدٌ لأقوال المسألة بدل نداءٍ لكلّ قول —
        #   كان الإصلاحُ يُنجز 4 مسائل في الشوط (حصّةُ Gemma نداءٌ في الدقيقة) و89 مسألةً تنتظر.
        pending: list[dict] = []
        for r in items:
            qid, q = r["qawl"], r["draft"]
            cond = bind_to_masala(bind(q.get("conditions") or {"const": True}, scope), masala)
            if cond is None or not expr_vars(cond) <= var_ids:
                stats["failed"] += 1
                failed_qawls[qid] = "الشرطُ ما زال يقرأ متغيّراً خارج المسألة بعد الإعلان"
                continue
            # المقتطف يُلصق بنصّ المخزن بالمسار نفسه (INV-01): لا تُقبل دعوى بلا موضع
            snapped = snap(q.get("excerpt", ""), page_text, q.get("page"))
            if not snapped:
                stats["failed"] += 1
                failed_qawls[qid] = "المقتطف غير موجود في صفحات الكتاب (INV-01)"
                continue
            pg, excerpt = snapped
            seg = next((sg for sg in pages[pg] if excerpt in normalize(sg["text"])), None)
            if seg is None:
                stats["failed"] += 1
                failed_qawls[qid] = "المقتطف يعبر عنواناً"
                continue
            madhhab = q.get("madhhab") if q.get("madhhab") in MADHHABS else "other"
            hukm = q.get("hukm") if q.get("hukm") in HUKMS else None
            if not hukm:
                stats["failed"] += 1
                failed_qawls[qid] = "حكمٌ خارج القائمة"
                continue
            cond_ar = arabic_condition(cond, q.get("conditions"), vardefs)
            # D-215: قائلُ البند صوتٌ ثابتٌ لكتاب الاختيار (طبّعه الاستخراجُ قبل أن يقيّده) ⇐ سؤالُه ومعرّفُ عالِمه كما في الاستخراج
            voice = voice_of(q.get("holder"), st.get("ikhtiyar")) if madhhab == "other" else None
            pending.append({"qid": qid, "q": q, "cond": cond, "pg": pg, "excerpt": excerpt, "seg": seg,
                            "madhhab": madhhab, "hukm": hukm, "who": q.get("holder") or madhhab,
                            "shown": literal(excerpt, seg["text"]) or excerpt,
                            # D-202: قولُ تقرير كتاب المذهب يُسأل عنه سؤالَه كما في الاستخراج
                            "taqrir": st.get("taqrir") if st.get("taqrir") == madhhab and q.get("holder") == TAQRIR_HOLDER else "",
                            "ikhtiyar": voice.holder if voice else "", "alim_id": voice.alim if voice else None,
                            "cond_line": (f"القيد المذكور مع القول: {cond_ar}" if cond_ar else "ولا قيد مع هذا القول.")})
        verdicts = batch_verdicts(ver, title=title, question=question, items=pending, tag=f"repair-verify:{mid}")
        for it in pending:
            qid, q, excerpt, seg, pg = it["qid"], it["q"], it["excerpt"], it["seg"], it["pg"]
            verdict, vmodel = verdicts.get(qid, (None, ""))
            agree = affirmed((verdict or {}).get("agree"))
            stats["agreed" if agree else "disputed"] += 1
            # الصفوفُ من `claim_rows` (موضعُ الرتبة الواحد): وبها صار نطاقُ جدول القول الثاني
            # `madhhab.n` لا `madhhab` — وكان يصطدم بجدول الأوّل فيُسقَط صامتاً.
            new_rows += claim_rows(qid=qid, mid=mid, madhhab=it["madhhab"], holder=q.get("holder") or "", hukm=it["hukm"],
                                   cond=it["cond"], excerpt=excerpt, page=pg, seg=seg, source_id=source_id,
                                   model="repair", version="m3.v1.repair", run=f.stem, vmodel=vmodel,
                                   verdict=verdict, alim_id=it["alim_id"])
            if not agree:
                # ⛔⛔ كان هذا البندُ يُلحق بقائمةٍ في الذاكرة **لا تُكتب أبداً**، ثم يُمحى بندُ
                #    «الشرط» من الملفّ ⇒ قولٌ R0 مختلَفٌ فيه **خارجَ الطابور**: لا يراه الحَكَم،
                #    ولا يرتفع، فيحجز الحزمةَ إلى الأبد (قِيس 2026-09-29: أربعة عشر قولاً).
                disputes.append({"why": "النموذج الثاني لم يوافق", "qawl": qid,
                                 "excerpt": it["shown"], "verifier": verdict, "model": vmodel})
            fixed_qawls.add(qid)
            stats["fixed"] += 1

        have = {(r.get("entity"), r.get("id") or r.get("key"), r.get("lang")) for r in chunk_rows}
        # جدولُ القرار بلا معرّف: يُميَّز بمسألته ونطاقه حتى لا يتكرّر
        have |= {("DecisionTable", r.get("masala_id"), r.get("source_scope")) for r in chunk_rows if r.get("entity") == "DecisionTable"}
        for r in new_rows:
            k = (("DecisionTable", r.get("masala_id"), r.get("source_scope")) if r.get("entity") == "DecisionTable"
                 else (r.get("entity"), r.get("id") or r.get("key"), r.get("lang")))
            if k not in have:
                have.add(k)
                chunk_rows.append(r)
        f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in chunk_rows), encoding="utf-8")
        for d in disputes:   # النزاعُ بندُ طابورٍ يحسمه الحَكَم (D-048) — يُكتب قبل محو بند «الشرط»
            append(qpath, d)
        # ⛔ الطابورُ يُكتب **بعد كل مسألة** لا في آخر الشوط: توقّفٌ قبل النهاية كان يترك
        # أقوالاً مكتوبةً في الدعاوى وباقيةً في الطابور معاً، فيكذب الملخّص على قارئه.
        _flush_queue(qpath, fixed_qawls, failed_qawls)
        print(f"✓ {mid}: أُعلن {len(declared)} متغيّراً، وأُصلح {len([r for r in items if r['qawl'] in fixed_qawls])} قولاً", flush=True)

    _flush_queue(qpath, fixed_qawls, failed_qawls)
    print(f"✓ الإصلاح: {stats}")
    return stats


VALUES_PROMPT = """أنت مترجم مصطلحات في مصنع بيانات فقهية. أمامك متغيّرٌ معدودٌ من مسألةٍ فقهية،
وقيمُه مكتوبةٌ بمفاتيح لاتينية. أعطنا اسمَ كل قيمةٍ بالعربية والإنجليزية كما تُعرض للقارئ.

المسألة: {question}
المتغيّر: {name} (‏مفتاحه {key})
القيم: {values}

⛔ لا تُضف قيمةً ولا تحذف، ولا تُفسّر ولا تُطوّل: اسمٌ في كلمةٍ أو كلمتين لكل قيمة.
أعد JSON فقط: {{"values_ar":{{"<القيمة>":"..."}},"values_en":{{"<القيمة>":"..."}}}}
"""


NAME_PROMPT = """أنت مترجم مصطلحات في مصنع بيانات فقهية. أمامك متغيّرٌ من مسألةٍ فقهية كُتب مفتاحُه اللاتينيُّ بلا اسم.
أعطنا اسمَه بالعربية والإنجليزية كما يُعرض للقارئ (كلمةٌ إلى أربع)، مشتقّاً من المفتاح والمسألة وقيمه.

المسألة: {question}
المفتاح: {key}
القيم: {values}

⛔ لا تُفسّر ولا تُطوّل ولا تُغيّر المعنى. أعد JSON فقط: {{"ar":"...","en":"..."}}
"""


def repair_values(pack: str) -> dict:
    """يملأ نصوصَ قيم المتغيّرات المعدودة الناقصة (INV-11) في دعاوى بابٍ مستخرَجٍ سلفاً.

    العطبُ في البيانات القديمة: المستخرِج كتب `values` مفاتيحَ لاتينية بلا نصوصها،
    فكان الشرط يُعرض «قاعدة القسمة: tafdil». والمستخرِجُ الجديد يكتبها مع كل متغيّر،
    وهذا الشوط يلحق ما استُخرج قبله. ⛔ ولا يخترع قيمةً ولا يحذف: يترجم المفتاحَ وحده.
    """
    root = ROOT / "claims" / pack

    class _Lazy:
        """D-266: العميلُ يُنشأ عند أوّل نداءٍ لا قبله — فحزمةٌ لا نقصَ فيها (مستخرجُ الجلسة يكتب نصوصَ القيم) لا تطلب مفتاحاً."""
        client = None

        def ask(self, *a, **kw):
            if self.client is None:
                from .session_extract import CLAUDE_PACKS, SessionAsker, chosen, session_dir
                # وللحزمة التي يستخرجها وكلاءُ الجلسة: يُسأل وكيلٌ عبر الملفّات كالمستخرج (D-266)، وإلا فكما كان
                self.client = (SessionAsker(session_dir(pack), "repair") if chosen() and pack in CLAUDE_PACKS
                               else Client(EXTRACTOR))
            return self.client.ask(*a, **kw)
    ext = _Lazy()
    stats = {"vars": 0, "values": 0, "failed": 0}
    for f in sorted(root.glob("*.jsonl")):
        rows = [json.loads(ln) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
        # نصٌّ مكرَّرٌ بمعرّفه (أثرُ الفلتر القديم الذي كرّر الاسمَ الإنجليزيّ كلَّ شوط): الأوّلُ يبقى ويُكتب الملفُّ نظيفاً
        seen_text: set[str] = set()
        clean = [r for r in rows if not (r.get("entity") == "Text" and (r["id"] in seen_text or seen_text.add(r["id"])))]
        if len(clean) != len(rows):
            stats["deduped"] = stats.get("deduped", 0) + len(rows) - len(clean)
            rows = clean
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        have = {r["key"] for r in rows if r.get("entity") == "Text" and r.get("lang") == "ar"}
        names = {r["key"]: r["body"] for r in rows if r.get("entity") == "Text" and r.get("lang") == "ar"}
        new_rows: list[dict] = []
        # (٠) متغيّرٌ بلا اسمٍ أصلاً (المستخرِجُ أسقط ar/en — وقع في الوضوء p15/p17 2026-10-25): يُسمّى من مفتاحه
        #     ومسألته وقيمه؛ وإلا بقي «مفتاحُ نصٍّ بلا أيّ نص» يُحمّر الفحصَ ويمنع القفل
        for v in [r for r in rows if r.get("entity") == "Variable" and r["name_key"] not in have]:
            mid = next((r.get("id") for r in rows if r.get("entity") == "Masala"
                        and v["id"] in (r.get("variables") or [])), "")
            question = names.get(next((r.get("question_key") for r in rows
                                       if r.get("entity") == "Masala" and r.get("id") == mid), ""), "")
            try:
                got, _ = ext.ask(NAME_PROMPT.format(question=question, key=v["id"],
                                                    values="، ".join(v.get("values") or []) or "—"),
                                 tag=f"repair-name:{v['id']}")
            except Exhausted:
                stats["exhausted"] = True
                break
            except Pending:   # D-266: ينتظر وكيلاً — يُكمَل بعد الاستيراد
                stats["pending"] = stats.get("pending", 0) + 1
                continue
            ar = str((got or {}).get("ar") or "") if isinstance(got, dict) else ""
            en = str((got or {}).get("en") or "") if isinstance(got, dict) else ""
            if ar or en:
                new_rows += texts(v["id"], v["name_key"][5:], "name", ar, en)
                names[v["name_key"]] = ar
                stats["named"] = stats.get("named", 0) + 1
            else:
                stats["failed"] += 1
        for v in [r for r in rows if r.get("entity") == "Variable" and r.get("type") == "enum"]:
            missing = [x for x in (v.get("values") or []) if f"{v['name_key']}.value.{x}" not in have]
            if not missing:
                continue
            mid = next((r.get("id") for r in rows if r.get("entity") == "Masala"
                        and v["id"] in (r.get("variables") or [])), "")
            question = names.get(next((r.get("question_key") for r in rows
                                       if r.get("entity") == "Masala" and r.get("id") == mid), ""), "")
            try:
                got, _ = ext.ask(VALUES_PROMPT.format(question=question, name=names.get(v["name_key"], ""),
                                                      key=v["id"], values="، ".join(missing)),
                                 tag=f"repair-values:{v['id']}")
            except Exhausted:  # الحصّةُ تنفد يومياً: ما تمّ يُكتب، والبقيّةُ لشوط الغد
                stats["exhausted"] = True
                got = None
                break
            except Pending:   # D-266: ينتظر وكيلاً — يُكمَل بعد الاستيراد
                stats["pending"] = stats.get("pending", 0) + 1
                continue
            ar = (got or {}).get("values_ar") if isinstance((got or {}).get("values_ar"), dict) else {}
            en = (got or {}).get("values_en") if isinstance((got or {}).get("values_en"), dict) else {}
            rendered = value_texts(v["id"], {"values": missing, "values_ar": ar, "values_en": en})
            done = {r["key"] for r in rendered if r.get("lang") == "ar"}
            stats["vars"] += 1
            stats["values"] += len(done)
            stats["failed"] += len(missing) - len(done)
            new_rows += rendered
        if new_rows:
            # ⛔ بالمعرّف الكامل (المفتاح + اللغة) لا بالمفتاح وحده: كان الفلترُ يُسقط الاسمَ العربيّ الجديد
            #    ويُكرّر الإنجليزيَّ في كلّ شوط (وقع 2026-10-25 في p15/p17 — «معرّف مكرّر بمضمون مختلف»)
            present_ids = {r["id"] for r in rows if r.get("entity") == "Text"}
            rows += [r for r in new_rows if r["id"] not in present_ids]
            f.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
            print(f"✓ {f.name}: +{len(new_rows)} نصّ قيمة", flush=True)
        if stats.get("exhausted"):
            break
    print(f"✓ نصوص القيم: {stats}")
    return stats


def main(argv: list[str] | None = None) -> int:
    a = argv if argv is not None else sys.argv[1:]
    if not a:
        print(__doc__)
        return 2
    if a[0] == "values":                      # ملءُ نصوص قيم المتغيّرات المعدودة (INV-11)
        repair_values(a[1])
        return 0
    if a[0] == "pending":                     # عددُ بنود الشرط الشارد للحزمة — تقرؤه السلسلة (D-182)
        print(len(pending_targets(a[1])))
        return 0
    opts = {x.split("=", 1)[0]: x.split("=", 1)[1] for x in a if x.startswith("--")}
    pos = [x for x in a if not x.startswith("--")]
    repair(pos[0], pos[1] if len(pos) > 1 else None, deadline=float(opts.get("--deadline", 0) or 0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
