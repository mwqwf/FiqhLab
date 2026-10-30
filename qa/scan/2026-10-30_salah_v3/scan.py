"""مسحُ أشباه أخطاء `salah.v3` الستّة (D-230) — حتميٌّ بلا نموذج، على دعاوى أقوال ما يُشحن وحده (‏`pack.shippable_corpus`).

المعيارُ مكتوبٌ هنا قبل التشغيل الأوّل؛ وكلُّ ما يُضاف بعده يُذكر في D-230 بصدق. الأصنافُ من أخطاء الورقة:
  (A) **قولٌ للإمام منسوبٌ مطلقاً وهو أحدُ قوليه** (‏`claim:bdbff6ed` «القديم جوازه» للشافعي بلا قيد):
      (A1) المقتطفُ فيه «القديم/الجديد» لفظاً، والقائلُ لا يذكر «القديم/الجديد»؛
      (A2) المقتطفُ فيه «أحد قوليه/قولي/قولان/القولين/قولين/على قولين» و`rank_in_madhhab` ‏unknown والقائلُ بلا قيد «قول».
  (B) **«وجهان لأصحاب فلان» نُسب إلى الأصحاب ترجيحاً** (‏`claim:93d495ea`): المقتطفُ فيه «وجه/وجهان/وجهين/الوجهين»
      والقائلُ فيه «أصحاب/الأصحاب» ولا يذكر «وجه» (الرتبةُ `wajh` لا تكفي: لا تظهر في نصّ الدعوى).
  (C) **إجماعٌ تستثني منه الصفحة** (‏`claim:b53f2df3` «أجمع العلماء … إلا ماء البحر»): القائلُ أو المقتطفُ فيه لفظُ
      إجماعٍ/اتّفاق («إجماع/أجمع/أجمعوا/اتفق/اتفقوا/اتفاق/لا خلاف/بلا خلاف»)، وبعد لفظ الإجماع في نافذةٍ هي المقتطفُ
      وثلاثون كلمةً بعده من نصّ صفحته في المخزن لفظُ استثناءٍ أو خلاف («إلا/الا/سوى/عدا/خلا/غير أن/خلافا/خلافاً/خلاف»).
  (D) **قيدُ الدعوى غيرُ قيد السؤال** (‏`claim:48593848` «بقي خمس ركعات» لسؤال «بقي ركعة إلى أربع»): قولٌ قيدُه
      `{var, op: eq, value: X}` (أو جزءٌ من `all`)، ونصُّ سؤال مسألته يحوي كلَّ ألفاظ نصّ قيمةٍ أخرى Y≠X للمتغيّر نفسِه
      (ألفاظٌ من ثلاثة أحرفٍ فأكثر بعد التطبيع، لفظان على الأقلّ) ولا يحوي كلَّ ألفاظ X.
  (E) **قائلٌ مركّبٌ لا يسمّي المقتطفُ بعضَه** (‏`claim:aa1f6c04` «أبو ثور ورجل» ومقتطفُه قولُ الرجل وحده): القائلُ
      اسمان فأكثر بـ«و» عطفاً، وفي أحدهما لفظٌ علَمٌ (من ثلاثة أحرف فأكثر، غيرُ «أبو/ابن/بن/أبي/عبد/الله») لا يرد في المقتطف.
  (F) **«محدث/بدعة» رُمّز تحريماً** (‏`claim:71e4e037`): المقتطفُ فيه «محدث/بدعة/مبتدع» والرمزُ HARAM أو LA_YAJUZ،
      ولا لفظَ تحريمٍ في المقتطف («حرام/يحرم/تحرم/محرم/حرم/لا يجوز/لا تجوز»).
المخرج: `candidates.json` بجانبه. الحكمُ على كلّ مرشّحٍ بنصّ صفحته في الخطّة لا هنا.
تشغيل (من factory/): python ../qa/scan/2026-10-30_salah_v3/scan.py [--base <claims-dir>]
  و`candidates.json` المودَع مولَّدٌ على المدوّنة قبل خطّة D-230؛ فالمسحُ بعدها لا يُخرج المحجوب.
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
from fiqhlab_factory.lint_claims import claim_excerpt, load_store  # noqa: E402
from fiqhlab_factory.pack import shippable_claims, shippable_corpus  # noqa: E402

PACK = "salah"


def _w(words: str) -> re.Pattern:
    """لفظٌ كاملٌ بعد التطبيع، تسبقه واوٌ أو فاءٌ أو باءٌ أو لامٌ اختياراً."""
    alts = "|".join(re.escape(normalize(x)) for x in words.split())
    return re.compile(rf"(?<!\S)[وفبل]?(?:{alts})(?!\S)")


QADIM = _w("القديم الجديد")
QAWLAYN = re.compile(r"(?<!\S)(?:احد\s+قولي|احد\s+قوليه|[وف]?قولان|[وف]?القولين|[وف]?قولين|[وف]?القولان)(?!\S)")
WAJH = _w("وجه وجهان وجهين الوجهين الوجهان الوجه")
ASHAB = re.compile(r"(?<!\S)[وفل]?(?:ال)?اصحاب")
IJMA = re.compile(r"(?<!\S)[وف]?(?:اجماع|الاجماع|اجمع|اجمعوا|اتفق|اتفقوا|اتفاق|الاتفاق)(?!\S)|لا\s+خلاف|بلا\s+خلاف")
EXCEPT = re.compile(r"(?<!\S)(?:الا|سوي|عدا|خلا|خلافا|خلاف)(?!\S)|(?<!\S)غير\s+ان(?!\S)")
BIDA = re.compile(r"(?<!\S)[وف]?(?:محدث|بدعه|مبتدع|البدعه)(?!\S)")
TAHRIM = re.compile(r"(?<!\S)[وف]?(?:حرام|يحرم|تحرم|محرم|حرم)(?!\S)|لا\s+[يت]جوز")
NAME_STOP = {normalize(x) for x in ("أبو", "ابو", "ابن", "بن", "أبي", "ابي", "عبد", "الله", "رضي", "عنه")}


def _tokens(s: str) -> list[str]:
    return [t for t in normalize(s).split() if len(t) >= 3]


def _window(store: dict, locus: dict, exc: str, after: int = 30) -> str:
    """المقتطفُ وثلاثون كلمةً بعده من نصّ صفحته (المقاطعُ موصولة)، وإلا المقتطفُ وحده."""
    sid = locus.get("source_id", "").split(":", 1)[-1]
    body = " ".join(store.get((sid, locus.get("page")), []))
    body = " ".join(body.split())
    ne = " ".join(normalize(exc).split())
    i = body.find(ne)
    if i < 0:
        return ne
    tail = body[i + len(ne):].split()[:after]
    return ne + " " + " ".join(tail)


def _eq_conds(e) -> list[tuple[str, object]]:
    if isinstance(e, dict):
        if e.get("op") == "eq" and "var" in e:
            return [(e["var"], e.get("value"))]
        if "all" in e:
            return [x for y in e["all"] for x in _eq_conds(y)]
    return []


def main() -> int:
    base = Path(sys.argv[sys.argv.index("--base") + 1]) if "--base" in sys.argv else None
    c = shippable_corpus(PACK, base)
    store = load_store()
    ar = {t["key"]: t["body"] for t in c.of("Text") if t.get("lang") == "ar"}
    out = {"_note": __doc__.strip().splitlines()[0], "A1_qadim": [], "A2_qawlayn": [], "B_wujuh": [],
           "C_ijma_except": [], "D_cond_vs_question": [], "E_compound_holder": [], "F_bida_haram": []}
    for k in shippable_claims(PACK, c):
        q = c.entities.get(k.get("subject_ref", ""), {})
        if c.types.get(q.get("id")) != "Qawl":
            continue
        mid = q.get("masala_id", "")
        m = c.entities.get(mid, {})
        qt = ar.get(m.get("question_key", ""), "")
        exc = claim_excerpt(c, k)
        ne = normalize(exc)
        L0 = c.entities.get((k.get("locus_ids") or [""])[0], {})
        holder = q.get("holder") or ""
        nh = normalize(holder)
        ruling = q.get("ruling") or {}
        row = {"claim": k["id"], "qawl": q["id"], "masala": mid, "question": qt, "holder": holder,
               "madhhab": q.get("madhhab"), "hukm": ruling.get("hukm"), "rank": q.get("rank_in_madhhab"),
               "conditions": ruling.get("conditions"), "trust": q.get("trust"),
               "page": L0.get("page"), "source": L0.get("source_id"), "excerpt": exc}
        # (A)
        if QADIM.search(ne) and not QADIM.search(nh):
            out["A1_qadim"].append(row)
        elif QAWLAYN.search(ne) and (q.get("rank_in_madhhab") or "unknown") == "unknown" \
                and not re.search(r"قول", nh):
            out["A2_qawlayn"].append(row)
        # (B)
        if WAJH.search(ne) and ASHAB.search(nh) and not WAJH.search(nh):
            out["B_wujuh"].append(row)
        # (C)
        if IJMA.search(nh) or IJMA.search(ne):
            win = _window(store, L0, exc)
            hit = IJMA.search(win)
            if hit and EXCEPT.search(win[hit.end():]):
                out["C_ijma_except"].append(dict(row, window=win))
        # (D)
        for var, val in _eq_conds(ruling.get("conditions")):
            v = c.entities.get(var, {})
            key = v.get("name_key", "")
            mine = _tokens(ar.get(f"{key}.value.{val}", ""))
            nq = set(normalize(qt).split())
            for other in v.get("values") or []:
                if other == val:
                    continue
                toks = _tokens(ar.get(f"{key}.value.{other}", ""))
                if len(toks) >= 2 and all(t in nq for t in toks) and not (mine and all(t in nq for t in mine)):
                    out["D_cond_vs_question"].append(dict(row, var=var, value=val, question_value=other))
                    break
        # (E)
        parts = [p for p in re.split(r"\s+و(?=\S)", nh) if p.strip()]
        if len(parts) >= 2:
            missing = [p for p in parts
                       if not any(t in ne for t in p.split() if len(t) >= 3 and t not in NAME_STOP)]
            if missing:
                out["E_compound_holder"].append(dict(row, missing=missing))
        # (F)
        if BIDA.search(ne) and ruling.get("hukm") in ("HARAM", "LA_YAJUZ") and not TAHRIM.search(ne):
            out["F_bida_haram"].append(row)
    (HERE / "candidates.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print({k: len(v) for k, v in out.items() if isinstance(v, list)})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
