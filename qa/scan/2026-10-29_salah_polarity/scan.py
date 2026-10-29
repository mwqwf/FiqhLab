"""مسحُ قطبيّة «هل» في حزمة الصلاة (بعد `salah.v1`، D-222) — حتميّ، بلا نموذج، ولا يكتب في `claims/`.

العيب: سؤالُ «هل» بفعلٍ والرمزُ يُجيب فعلاً آخر، فتعرض الواجهةُ جوابَه نعم/لا مقلوباً أو بلا معنى
(«هل يقطع الصلاةَ مرورُ شيء؟» والجمهور SAHIH ⇐ «نعم»؛ «هل يُشترط ألا يقلّ عن ثلاثة؟» ومالك JAIZ ⇐ «نعم»).
جهةُ الرمز من جدول العرض `audit_visual.ANSWER` (THABIT/JAIZ/SAHIH = نعم · MUNTAFI/LA_YAJUZ/BATIL/FASID = لا).

المجتمع: كلُّ قولٍ حيٍّ (دعوى `active`) في مسألة صلاةٍ نشطةٍ غيرِ محجوبة (لا وسمَ ينتهي بـ`:held`) سؤالُها «هل»
وفعلُه **غيرُ مصنَّف** في `lint_claims.VERB_CLASSES` — فالمصنَّفُ يحرسه `hukm_class_guard` (D-137) وهو صفرٌ في `ready`.

المعيار (مكتوبٌ قبل التشغيل):
  A — فعلُ أثرٍ معلومٌ صنفُه بالنحو، والرمزُ من غير رموزه الطبيعيّة ⇐ مقلوبٌ أو بلا معنى يقيناً:
      قطعٌ/نقضٌ/إفساد (يقطع ينقض ينتقض يفسد يفسخ…) ⇐ THABIT/MUNTAFI وحدهما (FASID/BATIL عند العرض «لا» فيُقلب)؛
      كراهةٌ/تحريم (يكره يحرم) ⇐ THABIT/MUNTAFI ولفظُ الحكم؛ وجوبٌ/لزوم (يجب يلزم يوجب) ⇐ THABIT/MUNTAFI ولفظُ
      الحكم؛ اشتراط (يشترط) ⇐ THABIT/MUNTAFI/WAJIB.
  B — فعلٌ آخرُ غيرُ مصنَّف (فعلُ عملٍ «يركع/يسجد/تصلّي…» أو اسمٌ بعد «هل») ورمزٌ ثنائيٌّ من صنف الجواز/الصحّة
      (JAIZ/LA_YAJUZ/SAHIH/BATIL/FASID) ⇐ يُحكم عليه بقراءة السؤال والمقتطف وصفحته.
  ملحقٌ بعد التشغيل الأوّل (يُذكر بصدق): «يُجزئ/تُجزئ/ينعقد/يُعتدّ» مرادفاتُ «يصحّ» فجوابُها بالجواز/الصحّة طبيعيّ —
      أُخرجت من B (كانت 9 أقوالٍ في 3 مسائل كلُّها «هل يجزئ…؟» على وجهها: 118 ⇐ 109 قولاً، 51 ⇐ 48 مسألة).
الخرج: `candidates.jsonl` (سطرٌ لكلّ قول) و`summary.json`.
تشغيل (من factory): PYTHONPATH=. python ../qa/scan/2026-10-29_salah_polarity/scan.py
"""
from __future__ import annotations

import collections
import json
from pathlib import Path

from fiqhlab_factory.arabic import normalize
from fiqhlab_factory.audit_visual import ANSWER
from fiqhlab_factory.claims import ROOT, load
from fiqhlab_factory.lint_claims import _live_by_masala, _questions, claim_excerpt, question_class

OUT = Path(__file__).resolve().parent
PACK = "salah"

BINARY_JAWAZ = frozenset({"JAIZ", "LA_YAJUZ", "SAHIH", "BATIL", "FASID"})
RULING_WORDS = frozenset({"WAJIB", "MANDUB", "MUBAH", "MAKRUH", "HARAM"})
THUBUT = frozenset({"THABIT", "MUNTAFI"})
# صنفُ فعل الأثر ⇐ (أفعالُه مطبَّعةً، رموزُه الطبيعيّة)
EFFECT: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    "qat": (frozenset(normalize(v) for v in ("يقطع", "تقطع", "ينقض", "تنقض", "ينتقض", "تنتقض", "يفسد", "تفسد",
                                             "يفسخ", "تفسخ", "يخرج", "تخرج")), THUBUT),
    "karaha": (frozenset(normalize(v) for v in ("يكره", "تكره", "يحرم", "تحرم")), THUBUT | RULING_WORDS),
    "wujub": (frozenset(normalize(v) for v in ("يجب", "تجب", "يلزم", "تلزم", "يوجب", "توجب", "يتعين", "تتعين")),
              THUBUT | RULING_WORDS),
    "ishtirat": (frozenset(normalize(v) for v in ("يشترط", "تشترط", "يعتبر", "تعتبر")), THUBUT | {"WAJIB"}),
}

# مرادفاتُ «يصحّ» (ملحق): جوابُها بالجواز/الصحّة على وجهه، فلا تدخل B
JAWAZ_SYNONYMS = frozenset(normalize(v) for v in ("يجزئ", "تجزئ", "يجزي", "تجزي", "ينعقد", "تنعقد", "يعتد", "تعتد"))


def effect_class(verb: str) -> str | None:
    for name, (verbs, _n) in EFFECT.items():
        if verb in verbs:
            return name
    return None


def main() -> int:
    c = load(ROOT / "claims")
    ar = _questions(c)
    rows_out, by_tier = [], collections.Counter()
    for mid, rows in sorted(_live_by_masala(c, PACK).items()):
        m = c.entities[mid]
        if m.get("status") != "active" or any(str(t).endswith(":held") for t in m.get("tags") or []):
            continue
        qt = ar.get(m.get("question_key", ""), "")
        cls, verb = question_class(qt)
        if cls or verb == "<بلا هل>":
            continue
        eff = effect_class(verb)
        for k, q in rows:
            h = q["ruling"]["hukm"]
            if eff:
                if h in EFFECT[eff][1]:
                    continue
                tier = "A"
            elif h in BINARY_JAWAZ and verb not in JAWAZ_SYNONYMS:
                tier = "B"
            else:
                continue
            L0 = c.entities.get(k["locus_ids"][0]) if k.get("locus_ids") else {}
            by_tier[tier] += 1
            rows_out.append({"tier": tier, "effect": eff, "verb": verb, "masala": mid, "question": qt,
                             "qawl": q["id"], "claim": k["id"], "holder": q.get("holder"), "hukm": h,
                             "shown": {True: "نعم", False: "لا"}.get(ANSWER.get(h), h),
                             "conditions": q["ruling"]["conditions"], "trust": q.get("trust"),
                             "source": (L0 or {}).get("source_id"), "page": (L0 or {}).get("page"),
                             "excerpt": claim_excerpt(c, k)})
    with (OUT / "candidates.jsonl").open("w", encoding="utf-8") as f:
        for r in rows_out:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    summary = {"claims": len(rows_out), "masail": len({r["masala"] for r in rows_out}), "by_tier": dict(by_tier),
               "masail_by_tier": {t: len({r["masala"] for r in rows_out if r["tier"] == t}) for t in by_tier}}
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
