"""مسحُ أشباه أخطاء `salah.v4` الثلاثة (D-232) — حتميٌّ بلا نموذج، على دعاوى أقوال ما يُشحن وحده (‏`pack.shippable_corpus`).

المعيارُ مكتوبٌ هنا قبل التشغيل الأوّل؛ وكلُّ ما يُضاف بعده يُذكر في D-232 بصدق. الأصنافُ من أخطاء الورقة:
  (G) **نفيٌ في النصّ رُمّز إثباتاً** (‏`claim:41cab6d4` «وأما أبو حنيفة فلم يقف فيها شيئاً» ⇐ MUBAH بقيد «تعيين سورة: نعم»):
      المقتطفُ فيه لفظُ نفيِ تعيينٍ أو تحديد («لم يقف/لم يحد/لم يحدد/لا يحد/لا يحدد/لم يعين/لا يعين/لا يتعين/لم يوقت/
      لا يوقت/لا توقيت/لم يقدر/لا يقدر/لا حد/ليس فيه حد/ليس له حد»)، و**إمّا** الرمزُ إثباتٌ (ليس من MUNTAFI/LA_YAJUZ/HARAM/
      MAKRUH/BATIL/FASID) **أو** القيدُ يقرأ متغيّراً منطقيّاً بقيمة «نعم» (‏`eq true`).
  (H) **«تنقّل/غير ثابت» رُمّز ثابتاً** (‏`claim:5372f5e7` «من قال بنقلها» THABIT لسؤال «… أم هي ثابتة؟»):
      (H1) سؤالُ المسألة فيه «أم» وفيه لفظُ ثبوت («ثابت/ثابتة/ثبوت/تثبت/يثبت») والرمزُ THABIT أو MUNTAFI: الرمزُ يُقرأ
           بالشقّ الخطأ من السؤال (‏«ثابت» اسمُ الرمز ولفظُ الشقّ الثاني معاً)؛
      (H2) المقتطفُ أو القائلُ فيه لفظُ تنقّل («نقل/نقلها/بنقلها/تنقل/تتنقل/يتنقل/تنقلها/انتقال/انتقالها/تنتقل/ينتقل/غير ثابت/
           غير ثابتة/لا تثبت/لا يثبت») والرمزُ THABIT وسؤالُ المسألة لا يذكر التنقّل (فـTHABIT جوابُ سؤال الثبات: عكسُ القول).
  (I) **إجماعٌ أو اتفاقٌ وُصف بحكمٍ تكليفيّ لا يذكره النصّ** (‏`claim:f5d66c4b` «اتفق العلماء على أن السجود يكون على سبعة
      أعضاء» ⇐ WAJIB): القائلُ أو المقتطفُ فيه لفظُ إجماعٍ/اتّفاق («إجماع/الإجماع/أجمع/أجمعوا/اتفق/اتفقوا/اتفاق/الاتفاق/
      متفقون/لا خلاف/بلا خلاف»)، والرمزُ تكليفيّ (WAJIB/MANDUB/MUBAH/MAKRUH/HARAM)، ولا لفظَ من أسرة ذلك الحكم في المقتطف:
        WAJIB  ⇐ يجب/تجب/واجب/واجبة/وجوب/الوجوب/وجب/فرض/فريضة/الفرض/فرضاً/لازم/لازمة/يلزم/تلزم/لزوم/حتم/أوجب
        MANDUB ⇐ سنة/السنة/سنن/يسن/تسن/مسنون/مسنونة/مستحب/مستحبة/يستحب/تستحب/استحب/استحباب/مندوب/ندب/يندب/فضيلة/أفضل
        MUBAH  ⇐ مباح/يباح/تباح/إباحة/أباح/جائز/جائزة/يجوز/تجوز/جواز/الجواز/أجاز/أجازوا/رخصة/يرخص
        MAKRUH ⇐ مكروه/مكروهة/يكره/تكره/كراهة/كراهية/الكراهة/كره/كرهوا/كرهه
        HARAM  ⇐ حرام/يحرم/تحرم/محرم/محرمة/تحريم/التحريم/حرم/لا يجوز/لا تجوز
المخرج: `candidates.json` بجانبه. الحكمُ على كلّ مرشّحٍ بنصّ صفحته في الخطّة لا هنا.
تشغيل (من factory/): python ../qa/scan/2026-10-30_salah_v4/scan.py [--base <claims-dir>] [--pack <pack>] [--out FILE]
  و`candidates.json` المودَع مولَّدٌ على المدوّنة قبل خطّة D-232؛ فالمسحُ بعدها لا يُخرج المحجوب ولا المعاد ترميزه.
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
from fiqhlab_factory.lint_claims import claim_excerpt  # noqa: E402
from fiqhlab_factory.pack import shippable_claims, shippable_corpus  # noqa: E402


def _w(words: str, pre: str = "[وفبل]?") -> re.Pattern:
    """لفظٌ كاملٌ (أو عبارةٌ بشرطة سفليّة بدل المسافة) بعد التطبيع، تسبقه واوٌ أو فاءٌ أو باءٌ أو لامٌ اختياراً."""
    alts = "|".join(re.escape(normalize(x.replace("_", " "))).replace(r"\ ", r"\s+") for x in words.split())
    return re.compile(rf"(?<!\S){pre}(?:{alts})(?![^\s)،.؛:])")


NAFY = _w("لم_يقف لم_يحد لم_يحدد لا_يحد لا_يحدد لم_يعين لا_يعين لا_يتعين لم_يوقت لا_يوقت لا_توقيت لم_يقدر لا_يقدر "
          "لا_حد ليس_فيه_حد ليس_له_حد", pre="[وف]?")
NEG_HUKM = {"MUNTAFI", "LA_YAJUZ", "HARAM", "MAKRUH", "BATIL", "FASID"}
UMM = re.compile(r"(?<!\S)ام(?!\S)")
THUBUT = _w("ثابت ثابته ثبوت تثبت يثبت")
TANAQQUL = re.compile(  # بعد التطبيع (‏ة ⇐ ه)
    r"(?<!\S)[وفب]?(?:نقل|نقلها|تنقل|تتنقل|يتنقل|تنقلها|انتقال|انتقالها|الانتقال|تنتقل|ينتقل)(?![^\s)،.؛:])"
    r"|(?<!\S)غير\s+ثابته?(?!\S)|(?<!\S)لا\s+[تي]ثبت(?!\S)")
IJMA = _w("اجماع الاجماع اجمع اجمعوا اتفق اتفقوا اتفاق الاتفاق متفقون لا_خلاف بلا_خلاف", pre="[وفب]?")
TAKLIF = {
    "WAJIB": _w("يجب تجب واجب واجبه وجوب الوجوب وجب فرض فريضه الفرض فرضا لازم لازمه يلزم تلزم لزوم حتم اوجب"),
    "MANDUB": _w("سنه السنه سنن يسن تسن مسنون مسنونه مستحب مستحبه يستحب تستحب استحب استحباب مندوب ندب يندب "
                 "فضيله افضل"),
    "MUBAH": _w("مباح يباح تباح اباحه اباح جائز جائزه يجوز تجوز جواز الجواز اجاز اجازوا رخصه يرخص"),
    "MAKRUH": _w("مكروه مكروهه يكره تكره كراهه كراهيه الكراهه كره كرهوا كرهه"),
    "HARAM": _w("حرام يحرم تحرم محرم محرمه تحريم التحريم حرم لا_يجوز لا_تجوز"),
}


def _true_conds(e) -> list[str]:
    """متغيّراتٌ يقرؤها القيدُ بقيمة «نعم» (‏`eq true`)، ولو داخل `all`/`any`."""
    if isinstance(e, dict):
        if e.get("op") == "eq" and e.get("value") is True and "var" in e:
            return [e["var"]]
        return [v for k in ("all", "any") for x in e.get(k) or [] for v in _true_conds(x)]
    return []


def scan(pack: str, base: Path | None = None) -> dict:
    c = shippable_corpus(pack, base)
    ar = {t["key"]: t["body"] for t in c.of("Text") if t.get("lang") == "ar"}
    out = {"_note": __doc__.strip().splitlines()[0], "pack": pack,
           "G_nafy_coded_positive": [], "H1_umm_thubut": [], "H2_tanaqqul_thabit": [], "I_ijma_taklif": []}
    for k in shippable_claims(pack, c):
        q = c.entities.get(k.get("subject_ref", ""), {})
        if c.types.get(q.get("id")) != "Qawl":
            continue
        mid = q.get("masala_id", "")
        m = c.entities.get(mid, {})
        qt = ar.get(m.get("question_key", ""), "")
        nq = normalize(qt)
        exc = claim_excerpt(c, k)
        ne = normalize(exc)
        L0 = c.entities.get((k.get("locus_ids") or [""])[0], {})
        holder = q.get("holder") or ""
        nh = normalize(holder)
        ruling = q.get("ruling") or {}
        h = ruling.get("hukm")
        row = {"claim": k["id"], "qawl": q["id"], "masala": mid, "question": qt, "holder": holder,
               "madhhab": q.get("madhhab"), "hukm": h, "conditions": ruling.get("conditions"),
               "trust": q.get("trust"), "page": L0.get("page"), "source": L0.get("source_id"), "excerpt": exc}
        # (G)
        hit = NAFY.search(ne)
        if hit:
            tv = _true_conds(ruling.get("conditions"))
            if h not in NEG_HUKM or tv:
                out["G_nafy_coded_positive"].append(dict(row, nafy=hit.group(0), true_vars=tv))
        # (H)
        if UMM.search(nq) and THUBUT.search(nq) and h in ("THABIT", "MUNTAFI"):
            out["H1_umm_thubut"].append(row)
        if h == "THABIT" and (TANAQQUL.search(ne) or TANAQQUL.search(nh)) and not TANAQQUL.search(nq):
            out["H2_tanaqqul_thabit"].append(row)
        # (I)
        if h in TAKLIF and (IJMA.search(nh) or IJMA.search(ne)) and not TAKLIF[h].search(ne):
            out["I_ijma_taklif"].append(row)
    return out


def main() -> int:
    arg = lambda f, d=None: sys.argv[sys.argv.index(f) + 1] if f in sys.argv else d  # noqa: E731
    base = Path(arg("--base")) if arg("--base") else None
    out = scan(arg("--pack", "salah"), base)
    dest = Path(arg("--out", str(HERE / "candidates.json")))
    dest.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print({k: len(v) for k, v in out.items() if isinstance(v, list)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
