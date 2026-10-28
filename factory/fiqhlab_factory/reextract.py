"""إعادةُ استخراجٍ لصنفين من أعطاب المقتطف: «مقتطف غير موجود في النص» و«مقتطف يعبر عنواناً».

**العلّة:** النموذج المستخرِج يكتب أحياناً المقتطفَ **بالمعنى أو بتصحيحٍ إملائيّ** لا حرفاً
بحرف كما في المخزن (ونصُّ المخزن قراءةٌ بصريّة فيها رسمٌ قديم وسقطُ همزات)، فيرفضه
اللصقُ (INV-01) ويُحتجز القول. أو يكتبه ممتدّاً عبر عنوانٍ بين مقطعين فلا يكون له موضعٌ واحد.
وهذه **علّةُ نقلٍ لا علّةُ حقيقة**: الدعوى قد تكون في الصفحة، والمقتطفُ وحده هو الذي أُسيء نسخه.

**العلاج:** تُعاد قراءةُ **تلك الصفحة وحدها** (لا الكتاب ولا القطعة)، وتُعرض مقاطعُها مرقّمةً
على النموذج، ويُطلب منه **مقطعٌ واحدٌ ونصٌّ منقولٌ منه حرفاً بحرف** يدلّ على الدعوى نفسها.
ثم يمرّ القول على **المسار العاديّ نفسه**: لصقٌ بنصّ المخزن، ثم تدقيقٌ دلاليّ بنموذجٍ من
عائلةٍ أخرى، ورتبةٌ R1 عند الموافقة وR0 عند النزاع.

⛔ ولا يُخترع مقتطف، ولا تُبدَّل نسبةٌ ولا حكم: المسموح أن يُصحَّح **نقلُ** المقتطف وحده،
   فإن لم يجد النموذجُ في الصفحة ما يدلّ على الدعوى بقي البندُ في الطابور كما هو.
⛔ ولا يُقبل مقتطفٌ لا يُلصق بنصّ المخزن بعد التطبيع: الرفضُ أسلمُ من دعوى بلا موضع.

تشغيل: python -m fiqhlab_factory.reextract <pack> ["<كتاب>"]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .arabic import literal, normalize
from .claims import ROOT, expr_vars
from .extract import (HUKMS, MADHHABS, TAQRIR_HOLDER, arabic_condition, bind, bind_to_masala, claim_rows,
                      ikhtiyar_voices, page_of_id, slug, snap, taqrir_madhhab, verify_prompt, voice_of)
from .llm import EXTRACTOR, VERIFIER, Client, Exhausted, affirmed, VERIFIER_FALLBACK
from .trust import load_store

WHYS = ("مقتطف غير موجود في النص (INV-01)", "مقتطف يعبر عنواناً")

RESNAP_PROMPT = """أنت ناسخٌ في مصنع بيانات فقهية. عندنا دعوى نسبةٍ استُخرجت من صفحةٍ من كتاب «{title}»،
ومقتطفُها **لم يُطابق نصَّ الصفحة حرفاً بحرف** (النصّ قراءةٌ بصريّة فيه رسمٌ قديمٌ وسقطُ همزات).

الدعوى: ينسب الكتاب إلى «{who}» في مسألة «{question}» أن الحكم: {hukm}.
المقتطف كما كُتب (قد يكون منقولاً بالمعنى): «{excerpt}»

مقاطعُ الصفحة مرقّمةً:
{segments}

المطلوب: اختر **مقطعاً واحداً** فيه ما يدلّ على هذه الدعوى، وانسخ منه نصّاً **حرفاً بحرف كما هو
في المقطع** (من 6 إلى 40 كلمة) — بلا تصحيحٍ إملائيّ، وبلا حذفٍ في وسطه، وبلا جمعٍ بين مقطعين.
⛔ وإن لم يكن في الصفحة ما يدلّ على هذه الدعوى فأعد: {{"found": false}}
أعد JSON فقط: {{"found": true, "segment": <رقم المقطع>, "excerpt": "..."}}
"""


def _rows(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def pages_of(segs: list[dict], kitab: str) -> dict[int, list[dict]]:
    """مقاطعُ **متن المؤلف** في الكتاب المطلوب، مجموعةً بصفحاتها — كما يقرؤها `extract.run`.

    ⛔⛔ كانت التصفيةُ بحقلٍ اسمُه `kitab` **لا وجودَ له في المخزن** (الكتابُ هو `path[0]`)، فتعود
    دائماً إلى المخزن كلّه: كتبٌ أخرى تشاركنا أرقامَ الصفحات (‏«بداية المجتهد» ص283–302)،
    و**الشرحُ الكبير المطبوعُ مع المغني** (‏147 مقطعاً `other_work`) وحواشي المحقّق. فيُعرض على
    النموذج ما ليس من الكتاب، ويُلصق به المقتطف، فيُنسب إلى المغني كلامُ غيره.
    """
    pg: dict[int, list[dict]] = {}
    for seg in segs:
        if seg.get("path") and seg["path"][0] == kitab and seg.get("origin", "author") == "author":
            pg.setdefault(seg["page"], []).append(seg)
    return pg


def _tried(r: dict) -> None:
    """محاولةٌ دُفع ثمنُها ولم تُثمر: تُعدّ، وبعد الثانية يُحوَّل البندُ إلى الإنسان بعلّته."""
    r["reextract_tries"] = int(r.get("reextract_tries", 0)) + 1
    if r["reextract_tries"] >= 2:
        r["why"] = "الصفحة لا تدلّ على الدعوى (يحسمه الإنسان)"


def reextract(pack: str, kitab: str = "كتاب الفرائض") -> dict:
    root, qpath = ROOT / "claims" / pack, ROOT / "qa" / "review_queue.jsonl"
    queue = _rows(qpath)
    # ⛔ ولا يُعاد سؤالُ بندٍ قال النموذجُ مرّتين إنّ صفحته لا تدلّ عليه: حصّةٌ تُنفق بلا رجاء،
    # والبندُ يُحوَّل إلى الإنسان بعلّته الحقيقية («الصفحة لا تدلّ») لا يبقى في صنف النسخ.
    targets = [r for r in queue if r.get("why") in WHYS and r.get("qawl", "").startswith(f"qawl:{pack}.")
               and int(r.get("reextract_tries", 0)) < 2]
    if not targets:
        print("✓ لا بند من هذين الصنفين")
        return {}

    sources = {slug(s["id"].split(":", 1)[1]): s
               for s in _rows(ROOT / "claims" / "common" / "sources.jsonl") if s.get("entity") == "Source"}
    loaded: dict[str, dict] = {}

    def store_of(stem: str) -> dict:
        if stem not in loaded:
            s = sources[stem]
            pg = pages_of(load_store(s["id"]), kitab)
            loaded[stem] = {"pages": pg, "title": s["title"], "source_id": s["id"], "taqrir": taqrir_madhhab(s),
                            "ikhtiyar": ikhtiyar_voices(s),   # D-215: صوتا كتاب الاختيار، وNone لغيره
                            "page_text": {p: "\n".join(x["text"] for x in v) for p, v in pg.items()}}
        return loaded[stem]

    ext, ver = Client(EXTRACTOR), Client(VERIFIER, fallback=VERIFIER_FALLBACK)
    stats = {"tried": 0, "resnapped": 0, "not_found": 0, "failed": 0, "agreed": 0, "disputed": 0}
    fixed: set[str] = set()

    for r in targets:
        qid, q = r["qawl"], r.get("draft") or {}
        mid = "masala:" + qid[len("qawl:"):].rsplit(".", 1)[0]
        if mid.rsplit(".", 1)[-1].isdigit():
            mid = mid.rsplit(".", 1)[0]
        if mid.rsplit(".", 1)[-1] in MADHHABS:
            mid = mid.rsplit(".", 1)[0]
        f = next((p for p in sorted(root.glob("*.jsonl")) if f'"{mid}"' in p.read_text(encoding="utf-8")), None)
        if f is None:  # ⛔ بندٌ بلا قطعةٍ في الدعاوى: لا يُحزر مصدرُه، ويبقى في الطابور
            stats["failed"] += 1
            continue
        chunk = _rows(f)
        masala = next((x for x in chunk if x.get("entity") == "Masala" and x.get("id") == mid), None)
        if masala is None or not q.get("excerpt"):
            stats["failed"] += 1
            continue
        st = store_of(f.stem.rsplit(".p", 1)[0])
        page = int(q.get("page") or page_of_id(mid))
        segs = st["pages"].get(page) or []
        if not segs:
            stats["failed"] += 1
            continue
        names = {x["key"]: x["body"] for x in chunk if x.get("entity") == "Text" and x.get("lang") == "ar"}
        question = names.get(masala.get("question_key", ""), "")
        who = q.get("holder") or q.get("madhhab") or ""
        hukm = q.get("hukm") if q.get("hukm") in HUKMS else None
        if not hukm:
            stats["failed"] += 1
            continue
        listing = "\n".join(f"[{i}] {s['text'][:1200]}" for i, s in enumerate(segs))
        stats["tried"] += 1
        try:
            got, model = ext.ask(RESNAP_PROMPT.format(title=st["title"], who=who, question=question, hukm=hukm,
                                                      excerpt=q["excerpt"], segments=listing),
                                 tag=f"reextract:{qid}")
        except Exhausted:  # الحصّةُ تنفد يومياً: ما تمّ مكتوب، والبقيّةُ لشوط الغد
            stats["exhausted"] = True
            break
        if not affirmed((got or {}).get("found")):
            stats["not_found"] += 1
            _tried(r)
            qpath.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in queue), encoding="utf-8")
            continue
        snapped = snap(str(got.get("excerpt", "")), {page: st["page_text"][page]}, page)
        # ⛔ نقلٌ ثانٍ غير مطابق أو عابرٌ حدَّ مقطعين: يُرفض ويبقى البند — **لكنّ المحاولةَ تُعدّ**.
        #    كانت لا تُعدّ إلا حين يقول النموذج «لم أجد»، فبندٌ يُجيب عنه بنقلٍ معطوبٍ يُسأل عنه
        #    في كلّ شوطٍ إلى الأبد، بنداءٍ مدفوعٍ على الحال نفسها.
        if not snapped:
            stats["failed"] += 1
            _tried(r)
            qpath.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in queue), encoding="utf-8")
            continue
        pg, excerpt = snapped
        seg = next((s for s in st["pages"][pg] if excerpt in normalize(s["text"])), None)
        if seg is None:
            stats["failed"] += 1
            _tried(r)
            qpath.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in queue), encoding="utf-8")
            continue
        scope = mid[len("masala:"):].split(".")[0] + "." + mid[len("masala:"):].split(".")[1]
        cond = bind_to_masala(bind(q.get("conditions") or {"const": True}, scope), masala)
        if cond is None or not expr_vars(cond) <= set(masala.get("variables", [])):
            # شرطٌ على متغيّرٍ غير معلَن: علّةٌ أخرى لها أداتُها (repair)، فيُحوَّل إليها بصنفه
            r["why"] = "شرط يقرأ متغيّراً ليس من المسألة"
            r["draft"] = dict(q, excerpt=excerpt, page=pg)
            stats["failed"] += 1
            continue
        stats["resnapped"] += 1
        vardefs = [{"key": v.rsplit(".", 1)[-1], "ar": names.get(f"text:{v[4:]}.name", "")}
                   for v in masala.get("variables", [])]
        cond_ar = arabic_condition(cond, q.get("conditions"), vardefs)
        try:
            # D-202: قولُ تقرير كتاب المذهب يُسأل عنه سؤالَه (الجزم بلا نسبةٍ إلى غير المذهب)؛ وغيرُه `VERIFY_PROMPT` حرفاً
            taq = st["taqrir"] if st["taqrir"] and q.get("madhhab") == st["taqrir"] and q.get("holder") == TAQRIR_HOLDER else ""
            # D-215: وصوتُ كتاب الاختيار (القائلُ الثابت في البند) يُسأل عنه سؤالَه كما في الاستخراج
            voice = voice_of(q.get("holder"), st["ikhtiyar"]) if q.get("madhhab") == "other" else None
            verdict, vmodel = ver.ask(verify_prompt(
                title=st["title"], excerpt=literal(excerpt, seg["text"]) or excerpt, who=who, question=question,
                hukm=hukm, cond=(f"القيد المذكور مع القول: {cond_ar}" if cond_ar else "ولا قيد مع هذا القول."),
                taqrir=taq, ikhtiyar=voice.holder if voice else ""), tag=f"reextract-verify:{qid}")
        except Exhausted:  # حصّةُ المحقّق نفدت: ما تمّ مكتوب، والبندُ باقٍ لشوط الغد
            stats["exhausted"] = True
            break
        agree = affirmed((verdict or {}).get("agree"))
        stats["agreed" if agree else "disputed"] += 1
        madhhab = q.get("madhhab") if q.get("madhhab") in MADHHABS else "other"
        new = claim_rows(qid=qid, mid=mid, madhhab=madhhab, holder=q.get("holder") or "", hukm=hukm, cond=cond,
                         excerpt=excerpt, page=pg, seg=seg, source_id=st["source_id"],
                         model="reextract", run=f.stem, vmodel=vmodel, verdict=verdict,
                         alim_id=voice.alim if voice else None)
        have = {(x.get("entity"), x.get("id")) for x in chunk}
        have |= {("DecisionTable", x.get("masala_id"), x.get("source_scope")) for x in chunk
                 if x.get("entity") == "DecisionTable"}
        for x in new:
            k = (("DecisionTable", x.get("masala_id"), x.get("source_scope")) if x.get("entity") == "DecisionTable"
                 else (x.get("entity"), x.get("id")))
            if k not in have:
                have.add(k)
                chunk.append(x)
        f.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in chunk), encoding="utf-8")
        if agree:
            fixed.add(qid)
        else:  # النزاعُ بندُ طابورٍ من صنفٍ آخر يحسمه الحَكَم (D-048)، لا بندُ مقتطف
            r["why"] = "النموذج الثاني لم يوافق"
            r["excerpt"] = literal(excerpt, seg["text"]) or excerpt
            r["verifier"] = verdict
        # الطابورُ يُكتب بعد كل بند: توقّفٌ في الوسط لا يترك قولاً مكتوباً وبنداً باقياً معاً
        kept = [x for x in queue if not (x.get("why") in WHYS and x.get("qawl") in fixed)]
        qpath.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in kept), encoding="utf-8")
        print(f"✓ {qid}: {'وافق' if agree else 'نازع'} المدقّق", flush=True)

    kept = [x for x in queue if not (x.get("why") in WHYS and x.get("qawl") in fixed)]
    qpath.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in kept), encoding="utf-8")
    print(f"✓ إعادة الاستخراج: {stats}")
    return stats


def main(argv: list[str] | None = None) -> int:
    a = argv if argv is not None else sys.argv[1:]
    if not a:
        print(__doc__)
        return 2
    reextract(a[0], *a[1:2])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
