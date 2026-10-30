"""مسحُ أشباه خطأي `salah.v5` (D-238) — حتميٌّ بلا نموذج، على دعاوى أقوال ما يُشحن وحده (‏`pack.shippable_corpus`).

المعيارُ مكتوبٌ هنا قبل التشغيل الأوّل؛ وكلُّ ما يُضاف بعده يُذكر في D-238 بصدق. الصنفان من خطأي الورقة:
  (J) **حكمٌ تكليفيٌّ أشدُّ من لفظ النصّ** (‏`claim:561cae7f` «فالجمهور على أنه لا يتنفل لا قبلها ولا بعدها … وبه قال أحمد»
      ⇐ MAKRUH، والصفحةُ تعلّله «لم يستحب»):
      (J1) الرمزُ MAKRUH أو HARAM، والمقتطفُ فيه نفيُ فعلٍ أو استحباب: «لا/لم/ليس» (بواوٍ أو فاءٍ اختياراً) يليها مضارعٌ
           (يبدأ بياءٍ أو تاءٍ أو نون) أو «بسنة/بمستحب/بمسنون/سنة/مستحبا»، **ولا لفظَ من أسرة الرمز المرمَّز** في المقتطف:
             MAKRUH ⇐ مكروه/مكروهة/يكره/تكره/كراهة/كراهية/الكراهة/كره/كرهوا/كرهه
             HARAM  ⇐ حرام/يحرم/تحرم/محرم/محرمة/تحريم/التحريم/حرم/لا يجوز/لا تجوز
      (J2) الرمزُ WAJIB، **ولا لفظَ من أسرة الوجوب** في المقتطف (فالمقتطفُ إثباتُ فعلٍ «يفعل» لا إيجابُه):
             WAJIB  ⇐ يجب/تجب/واجب/واجبة/وجوب/الوجوب/وجب/فرض/فريضة/الفرض/فرضا/لازم/لازمة/يلزم/تلزم/لزوم/حتم/أوجب/أوجبه/أوجبوا
  (K) **قيدٌ منسوبٌ في المقتطف إلى قائلٍ آخر** (‏`claim:5f511d18` مالك «قليل النجاسات وكثيرها سواء إلا الدم» بقيد
      «قليل بقدر الدرهم»، و«الدرهم» في مقتطف أبي حنيفة «وحدوه بقدر الدرهم البغلي»):
      ذرّةُ قيدٍ في القول (‏`var eq value`، قيمةٌ معدودة لا منطقيّة)، ونصُّ قيمتها العربيّ فيه لفظٌ (≥ 3 أحرف بعد نزع
      «و/ف/ب/ل/ك» و«ال»، وليس من الحروف والأدوات) **غائبٌ عن مقتطف القول** و**حاضرٌ في مقتطف قولٍ آخرَ يُشحن** في المسألة
      نفسها بقائلٍ آخر **يقرأ الذرّةَ نفسَها** — فالقيدُ منقولٌ من قول غيره.
المخرج: `candidates.json` بجانبه. الحكمُ على كلّ مرشّحٍ بنصّ صفحته في الخطّة لا هنا.
تشغيل (من factory/): python ../qa/scan/2026-10-30_salah_v5/scan.py [--base <claims-dir>] [--pack <pack>] [--out FILE]
  و`candidates.json` المودَع مولَّدٌ على المدوّنة قبل خطّة D-238؛ فالمسحُ بعدها لا يُخرج المحجوب ولا المعاد ترميزه.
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


NEG_ACT = re.compile(r"(?<!\S)[وف]?(?:لا|لم|ليس)\s+(?:[وف]?[يتن]\S{2,}|بسنه|بمستحب|بمسنون|سنه|مستحبا)(?![^\s)،.؛:])")
FAMILY = {
    "WAJIB": _w("يجب تجب واجب واجبه وجوب الوجوب وجب فرض فريضه الفرض فرضا لازم لازمه يلزم تلزم لزوم حتم اوجب اوجبه اوجبوا"),
    "MAKRUH": _w("مكروه مكروهه يكره تكره كراهه كراهيه الكراهه كره كرهوا كرهه"),
    "HARAM": _w("حرام يحرم تحرم محرم محرمه تحريم التحريم حرم لا_يجوز لا_تجوز"),
}
STOP = {"في", "من", "علي", "الي", "عن", "او", "ذلك", "غير", "مع", "بعد", "قبل", "كان", "كانت", "له", "لها", "هو", "هي",
        "ما", "لا", "لم", "نعم", "حال", "حاله", "اذا", "ان", "التي", "الذي", "عند", "كل", "بعض", "دون", "فيه", "فيها"}
_PFX = re.compile(r"^(?:[وفبلك](?=\S{3,}))?(?:ال(?=\S{2,}))?")


def _toks(text: str) -> set[str]:
    """ألفاظٌ مطبَّعةٌ منزوعةُ السوابق، بلا الأدوات."""
    out = set()
    for t in re.findall(r"[^\s()«»،.؛:!؟,]+", normalize(text or "")):
        s = _PFX.sub("", t)
        if len(s) >= 3 and t not in STOP and s not in STOP:
            out.add(s)
    return out


def _atoms(e) -> list[tuple[str, object]]:
    """ذرّاتُ `var eq value` في القيد، ولو داخل `all`/`any`/`not`."""
    if not isinstance(e, dict):
        return []
    if "var" in e and e.get("op") == "eq":
        return [(e["var"], e.get("value"))]
    return [a for k in ("all", "any") for x in e.get(k) or [] for a in _atoms(x)] + _atoms(e.get("not"))


def scan(pack: str, base: Path | None = None) -> dict:
    c = shippable_corpus(pack, base)
    ar = {t["key"]: t["body"] for t in c.of("Text") if t.get("lang") == "ar"}
    out = {"_note": __doc__.strip().splitlines()[0], "pack": pack,
           "J1_nafy_coded_makruh_haram": [], "J2_fil_coded_wajib": [], "K_qayd_of_other_holder": []}
    rows = []
    for k in shippable_claims(pack, c):
        q = c.entities.get(k.get("subject_ref", ""), {})
        if c.types.get(q.get("id")) != "Qawl":
            continue
        mid = q.get("masala_id", "")
        m = c.entities.get(mid, {})
        exc = claim_excerpt(c, k)
        L0 = c.entities.get((k.get("locus_ids") or [""])[0], {})
        ruling = q.get("ruling") or {}
        rows.append(({"claim": k["id"], "qawl": q["id"], "masala": mid, "question": ar.get(m.get("question_key", ""), ""),
                      "holder": q.get("holder") or "", "madhhab": q.get("madhhab"), "hukm": ruling.get("hukm"),
                      "conditions": ruling.get("conditions"), "trust": q.get("trust"), "page": L0.get("page"),
                      "source": L0.get("source_id"), "excerpt": exc}, q))
    for row, q in rows:
        h, ne = row["hukm"], normalize(row["excerpt"])
        # (J)
        if h in ("MAKRUH", "HARAM"):
            hit = NEG_ACT.search(ne)
            if hit and not FAMILY[h].search(ne):
                out["J1_nafy_coded_makruh_haram"].append(dict(row, nafy=hit.group(0)))
        if h == "WAJIB" and not FAMILY["WAJIB"].search(ne):
            out["J2_fil_coded_wajib"].append(row)
        # (K)
        own = _toks(row["excerpt"])
        for var, val in _atoms(row["conditions"]):
            if isinstance(val, bool) or val is None:
                continue
            v = c.entities.get(var, {})
            vt = ar.get(f"{v.get('name_key', '')}.value.{val}", "")
            words = _toks(vt) - own
            if not words:
                continue
            for orow, oq in rows:
                if (orow["masala"] != row["masala"] or oq["id"] == q["id"] or orow["holder"] == row["holder"]
                        or (var, val) not in _atoms(orow["conditions"])):
                    continue
                shared = sorted(words & _toks(orow["excerpt"]))
                if shared:
                    out["K_qayd_of_other_holder"].append(dict(
                        row, atom={"var": var, "value": val, "text": vt}, words=shared,
                        other={"claim": orow["claim"], "holder": orow["holder"], "excerpt": orow["excerpt"]}))
                    break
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
