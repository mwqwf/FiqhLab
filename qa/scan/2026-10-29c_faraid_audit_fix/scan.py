"""مسحُ أشباه أخطاء faraid.v7 الستّة (D-223) — حتميٌّ بلا نموذج، على دعاوى ما يُشحن وحده (‏`pack.shippable_corpus`).

الأصنافُ الثلاثة التي كشفها المدقّقُ البصريّ، كلٌّ بمعيارٍ مكتوبٍ قبل تشغيله:
  (أ) **قيمةٌ ليست جواباً عن السؤال:** (أ١) كلُّ دعوى `sabab` تُشحن (المدقّقُ يراها «جواباً» عن السؤال فيُحكم عليها
      بأنها جوابٌ عنه)؛ (أ٢) قولٌ قيمتُه (‏`ruling.value`) نصُّها مصطلحٌ أصوليٌّ لا حكم (قياس/مفهوم/اشتراك/عموم/نسخ…).
  (ب) **رمزٌ من غير صنف السؤال لا يلتقطه `hukm_class`:** سؤالُ «هل» فعلُه غيرُ مصنَّف ورمزُه تكليفيٌّ أو وضعيّ
      (WAJIB/MANDUB/…/SAHIH/BATIL)، والسؤالُ لا لفظَ حكمٍ تكليفيٍّ فيه (يجب/يجوز/يستحب/يكره/يحرم/يصح/حكم…)؛
      ومنه سؤالُ المفاضلة («أفضل/أولى/أحب/أكثر») برمزٍ غير ثابت/منتفٍ.
  (ج) **قائلٌ لا يطابق المقتطف:** قولٌ لمذهبٍ من الأربعة (‏`madhhab`) ومقتطفُه يسمّي جماعةَ مذهبٍ آخر أو إمامَه ولا يسمّي
      مذهبَه (لا جماعتَه ولا إمامَه) — كمقتطف «ولا ترث عند الحنابلة) أى ولا ترث عند المالكية» لقولٍ حنبليّ؛
      (ج٢) وكلُّ مقتطفٍ فيه شرحٌ بعد قوس («…) أي …») وفيه اسمُ مذهبٍ أو إمام (‏`C2_gloss`).
المخرج: `candidates.json` بجانبه. الحكمُ على كلّ مرشّحٍ بنصّ صفحته في الخطّة لا هنا.
تشغيل (من factory/): python ../qa/scan/2026-10-29c_faraid_audit_fix/scan.py [--base <claims-dir>]
  و`candidates.json` المودَع مولَّدٌ على مدوّنة القاعدة 1d4dbce قبل الخطّة (نسخةُ `claims/` منها بـ`--base`)؛
  فالمسحُ على المدوّنة بعد الخطّة لا يُخرج المحجوب.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "factory"))

from fiqhlab_factory.arabic import normalize  # noqa: E402
from fiqhlab_factory.lint_claims import claim_excerpt, question_class  # noqa: E402
from fiqhlab_factory.pack import shippable_claims, shippable_corpus  # noqa: E402

PACK = "faraid"
USULI = [normalize(w) for w in ("القياس", "قياس", "المفهوم", "مفهوم", "الاشتراك", "المشترك", "العموم", "الخصوص",
                                "الاطلاق", "التقييد", "النسخ", "المجاز", "الحقيقة", "دليل الخطاب", "الاستحسان")]
TAKLIFI = {"WAJIB", "MANDUB", "MUBAH", "MAKRUH", "HARAM", "JAIZ", "LA_YAJUZ", "SAHIH", "BATIL", "FASID"}
HUKM_WORDS = [normalize(w) for w in ("يجب", "تجب", "واجب", "يجوز", "تجوز", "جائز", "يستحب", "تستحب", "مستحب", "يندب",
                                     "يسن", "يكره", "تكره", "مكروه", "يحرم", "تحرم", "حرام", "يباح", "مباح", "يصح", "تصح",
                                     "صحيح", "يبطل", "تبطل", "باطل", "يفسد", "حكم", "يشرع", "مشروع", "يلزم", "تلزم",
                                     "فرض", "يحل", "تحل")]
COMPARE = [normalize(w) for w in ("افضل", "أفضل", "اولى", "أولى", "احب", "أحب", "اكثر", "أكثر", "اقرب", "أقرب")]
MADHHAB_NAMES = {
    "hanafi": ["الحنفية", "الحنفيه", "ابو حنيفة", "ابي حنيفة", "أبو حنيفة", "أبي حنيفة", "الاحناف"],
    "maliki": ["المالكية", "المالكيه", "مالك"],
    "shafii": ["الشافعية", "الشافعيه", "الشافعي", "الشافعى"],
    "hanbali": ["الحنابلة", "الحنابله", "احمد", "أحمد"],
}
GLOSS_NAMES = [normalize(n) for n in ("الحنفية", "المالكية", "الشافعية", "الحنابلة", "ابي حنيفة", "مالك", "الشافعي", "احمد")]
MADHHAB_RE = {m: re.compile(r"(?<!\S)[وفلب]?(?:عند\s+)?(?:" + "|".join(re.escape(normalize(n)) for n in names) + r")(?!\S)")
              for m, names in MADHHAB_NAMES.items()}


def main() -> int:
    base = Path(sys.argv[sys.argv.index("--base") + 1]) if "--base" in sys.argv else None
    c = shippable_corpus(PACK, base)
    ar = {t["key"]: t["body"] for t in c.of("Text") if t.get("lang") == "ar"}
    out = {"_note": __doc__.strip().splitlines()[0], "A1_sabab": [], "A2_value_usuli": [], "B_class": [],
           "C_holder": [], "C2_gloss": []}
    for k in shippable_claims(PACK, c):
        subj = c.entities.get(k.get("subject_ref", ""), {})
        mid = subj.get("masala_id", "")
        m = c.entities.get(mid, {})
        qt = ar.get(m.get("question_key", ""), "")
        exc = claim_excerpt(c, k)
        L0 = c.entities.get((k.get("locus_ids") or [""])[0], {})
        row = {"claim": k["id"], "subject": subj.get("id"), "masala": mid, "question": qt,
               "statement": k.get("statement"), "page": L0.get("page"), "source": L0.get("source_id"), "excerpt": exc}
        if c.types.get(subj.get("id")) == "Sabab":
            out["A1_sabab"].append(row)
            continue
        if c.types.get(subj.get("id")) != "Qawl":
            continue
        row["holder"], row["madhhab"], row["trust"] = subj.get("holder"), subj.get("madhhab"), subj.get("trust")
        ruling = subj.get("ruling") or {}
        h = ruling.get("hukm")
        row["hukm"] = h
        val = ruling.get("value")
        if val:
            vt = ar.get(f"{c.entities.get(val['var'], {}).get('name_key', '')}.value.{val['value']}", "") or str(val["value"])
            row["value_text"] = vt
            if any(re.search(rf"(?<!\S)[وب]?{re.escape(w)}(?!\S)", normalize(vt)) for w in USULI):
                out["A2_value_usuli"].append(row)
        nq = normalize(qt)
        cls, verb = question_class(qt)
        if not cls and "هل" in nq.split() + [nq[:2]]:
            cmp_ = any(re.search(rf"(?<!\S){re.escape(w)}(?!\S)", nq) for w in COMPARE)
            if cmp_ and h not in ("THABIT", "MUNTAFI"):
                out["B_class"].append(dict(row, why="مفاضلة", verb=verb))
            elif h in TAKLIFI and not any(re.search(rf"(?<!\S)[وف]?{re.escape(w)}", nq) for w in HUKM_WORDS):
                out["B_class"].append(dict(row, why="رمزٌ تكليفيّ لسؤالٍ بلا لفظ حكم", verb=verb))
        own = subj.get("madhhab")
        if own in MADHHAB_RE:
            ne = normalize(exc)
            others = [o for o, rx in MADHHAB_RE.items() if o != own and rx.search(ne)]
            if others and not MADHHAB_RE[own].search(ne):
                out["C_holder"].append(dict(row, others=others))
        ne = normalize(exc)
        if re.search(r"\)\s*[اأ][يى]\s", ne) and any(n in ne for n in GLOSS_NAMES):
            out["C2_gloss"].append(row)
    (HERE / "candidates.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print({k: len(v) for k, v in out.items() if isinstance(v, list)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
