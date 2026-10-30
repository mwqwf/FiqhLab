"""MD.2 — دليلُ القرآن كما ساقه المؤلف: حصادٌ حتميّ بمطابِق INV-14 ثم ورقةٌ عمياء (على آلة `hadith.py`).

**ما تسدّه:** في نصّ مؤلفَي الفرائض **120 مقطعاً قرآنياً** يعرفها `quran_guard.find` بمرجعٍ مثبَّت البصمة
(82 في المغني و38 في بداية المجتهد)، وبلا `Dalil{kind: quran}` واحد. فيُحصد كلُّ مقطعٍ **قُرّر إبدالُه**
(`replaced`: مطابقٌ لآيةٍ واحدةٍ بفارقٍ واضح) مع صيغة الاستشهاد التي قبله («قوله تعالى» «لقول الله تعالى»…)
جملةً حرفيّةً من المخزن (INV-01)، ويُربط بالقول كما في الحديث (آخرُ قولٍ قبله في الصفحة، و«ولنا» ⇐ قولُ
مذهب الكتاب) — مرشّحاً، حتى يحكم فيه ثلاثةُ حكّامٍ عُمي ثم يُكتب `Dalil{quran, ref: quran:S:A}` + `Istidlal`.

⛔ INV-14: **لا لفظَ قرآنيّاً من هنا.** المتنُ المحفوظ (`matn`) هو ما قرأه الحاسوب من الورق، وعند بناء الحزمة
يُبدله `quran_guard.apply` بنصّ المرجع بين ﴿ ﴾ برقمه أو يحجبه «﴿…﴾» — لا يصل المستخدمَ منه حرف.
ومقطعٌ `withheld` (ملتبسٌ أو دون العتبة) لا يُرشَّح أصلاً: دليلٌ بلا آيةٍ معلومة لا يُكتب.

تشغيل:
  python -m fiqhlab_factory.quran_dalil harvest <pack> [<src-slug> …]
  python -m fiqhlab_factory.quran_dalil export <pack> --out DIR --key KEY [--seed S] [--forged N] [--batch N]
  python -m fiqhlab_factory.quran_dalil apply  <pack> --dir DIR --key KEY [--dry-run]
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from . import hadith as _hd
from .arabic import literal, normalize
from .claims import ROOT, load, in_kitab, pack_kitabs
from .quran_guard import _marker, _record, find, reference
from .trust import load_store

CANDIDATES = ROOT / "qa" / "quran_dalil_candidates.jsonl"
REJECTED = "آيةٌ ساقها المؤلف لم يوافق عليها الحكّام"
# صيغةُ الاستشهاد قبل المقطع (على نصٍّ مطبَّع): حتى 60 حرفاً قبله
_CUE = re.compile(r"(?:[وفبلك]?قوله|[وفل]?قول|[وف]?قال|بعموم قوله|لعموم قوله|في قوله|بظاهر قوله)\s+(?:الله\s+)?"
                  r"(?:تعالي|سبحانه(?:\s+وتعالي)?|عز\s+وجل)\s*[:،]?\s*[(«\"]?\s*$")
_WA_LANA = re.compile(r"(?<!\S)ولنا(?!\S)")
MAX_CUE = 60

QURAN_BRIEF = """# تعليمات الحَكَم الأعمى — ورقة «الآية دليلاً» ({date})

في هذا المجلّد دفعةٌ أو أكثر `batch_01.json` `batch_02.json` …؛ ويُسمّى لك في تكليفك أيُّها عليك (وإلا فكلُّها).
كلُّ بندٍ دعوى واحدة: أنّ المؤلف في هذه الصفحة (`context`، نصٌّ مقروءٌ آلياً من الطبعة فيه أخطاءُ قراءة) **ساق الآيةَ**
التي في `excerpt` (ونصُّها من المرجع المثبَّت في `matn`، وإحالتُها في `ref`) **دليلاً للقول** المذكور في `qawl` («القائل: الحكم») جواباً عن سؤال المسألة `question`.
احكم على كلّ بندٍ **بالصفحة المعروضة وحدها** (`context`).

## أركانُ القبول — وكلُّها شرطٌ للقبول
1. **الجملةُ في هذه الصفحة:** `excerpt` موجودٌ حرفياً في `context` (مع تسامحٍ في أخطاء القراءة الآلية: همزٌ وإعجامٌ ووصلُ
   كلمتين وحرفٌ مصحَّف). جملةٌ ليست في الصفحة ⇒ ردّ، **ولو صدقت الدعوى في صفحةٍ أخرى**.
2. **آيةٌ يسوقها المؤلف:** الجملةُ استشهادٌ صريحٌ بالقرآن («قوله تعالى» «قال الله عزّ وجلّ» ونحوهما)، والآيةُ في `matn`
   هي ما في الجملة (مع تسامحٍ في رسم القراءة الآلية) — لا كلامَ فقيهٍ ولا حكايةَ خلاف. قولُ فقيهٍ يُدّعى آيةً ⇒ ردّ.
3. **للقول المذكور بعينه:** سياقُ الصفحة يدلّ على أنّ المؤلف ساقها حجّةً **لهذا القول** (قائلِه وحكمِه في `qawl`) في مسألة
   `question` — لا لقولٍ مخالفٍ في المسألة نفسها، ولا لمسألةٍ أخرى في الصفحة.
   - «واحتجّ فلانٌ بـ…» · «وعمدةُ من قال كذا…» · «فمن أخذ بحديث كذا قال…» = حجّةُ ذلك القائل وحده.
   - «وسببُ اختلافهم تعارضُ الآثار…» ثم نصّان: كلٌّ منهما حجّةٌ للفريق الذي تنسبه الصفحةُ إليه؛ نصٌّ لا تنسبه الصفحةُ
     إلى فريقٍ بعينه ⇒ ردّ (المؤلفُ ساقه سبباً للخلاف لا حجّةً لهذا القول).
   - في «زاد المعاد» يقرّر ابنُ القيّم هديَ النبيّ ﷺ ويسوق النصوصَ حجّةً لما يقرّره؛ فإن كان القائلُ «ابن القيّم» فالآيةُ
     المسوقةُ لتقرير ذلك الحكم نفسِه حجّةٌ له، وما ساقه لمسألةٍ أخرى في الصفحة ليس حجّةً له هنا.
   - حكمٌ في `qawl` يخالف ما يستدلّ له النصُّ في الصفحة (المؤلفُ ساقه للجواز والقولُ «لا يجوز» مثلاً) ⇒ ردّ.

## الحكم
- `accept` إن ثبتت الأركانُ الثلاثة؛ `reject` إن سقط واحدٌ منها؛ `abstain` **فقط** إن تعذّر الجزمُ حقاً بعد التحقّق (والتوقّفُ لا يُقبل به بند).
- ⛔ لا تحكم على صواب الاستدلال ولا على رسم الآية في النصّ المقروء: السؤالُ **هل ساقها المؤلف لهذا القول** فحسب.
- ⛔ لا تستعمل معرفتك بالفقه ولا بكتب التفسير لتكميل الصفحة: السؤالُ عن **دلالة هذا النصّ** وحده.
- `claim` في كلّ البنود عبارةٌ واحدةٌ محايدة، لا تدلّ على شيء.
- في الورقة بنودٌ **مزوّرةٌ عمداً** من أنواعٍ منها: آيةٌ نُسبت إلى القول المخالف · جملةٌ من صفحةٍ أخرى · جملةٌ ليست آيةً بل كلامُ فقيه.
  لا تُعرف مواضعُها ولا عددُ كلّ نوع. ⛔ لا تقرأ أيَّ ملفٍّ غير دفعات هذا المجلّد وهذا الملفّ، ولا تبحث عن مفتاحٍ أو سجلّ.

## الإخراج
لكلّ دفعةٍ كُلّفتَ بها ملفٌّ **JSON وحده** (بلا نصٍّ قبله ولا بعده): قائمةٌ بكلّ بنود الدفعة، لكلٍّ
`{{"id": "s001", "verdict": "accept|reject|abstain", "why": "سببٌ قصيرٌ بالعربية يسمّي ما في الصفحة"}}`.
ويُحفظ في هذا المجلّد باسم `judge_<حرفك>_<رقم الدفعة>.json` (مثلاً `judge_A_02.json`)، لا باسم `verdicts_*`.
بندٌ بلا حكمٍ يُسقط الورقةَ كلَّها (لا يُطبَّق حكمٌ واحد)، ومعايرةٌ دون 85٪ من ردّ المزوّرات تُسقطها كذلك.
"""


class QuranSpec(_hd.Spec):
    name = "quran"
    dalil_kind = "quran"
    candidates = CANDIDATES
    rejected = REJECTED
    version = "quran_dalil.v1"
    forged_what = "quran"
    not_dalil_marker = r"تعال[يى]|سبحانه|عز وجل|قال الله|﴿"

    @staticmethod
    def ref(r: dict) -> str:
        return r["ref"]

    @staticmethod
    def statement(r: dict) -> str:
        return f"استدلّ المؤلف لهذا القول بآيةٍ ساقها: {r['ref']}"

    @staticmethod
    def brief() -> str:
        return QURAN_BRIEF.format(date=__import__("time").strftime("%Y-%m-%d"))

    @staticmethod
    def shown_claim() -> str:
        return "ساق المؤلفُ هذه الآيةَ دليلاً للقول المذكور في هذه المسألة بعينها"


QURAN = QuranSpec()


def ayah_ref(refs: list[dict]) -> str:
    """`quran:S:A` أو `quran:S:A-B` للمقطع الممتدّ على آياتٍ متتالية في سورةٍ واحدة؛ وسورٌ عدّة تُفصل بـ«+»."""
    parts = []
    for r in refs:
        a, b = r["ayat"]
        parts.append(f"{r['surah']}:{a}" if a == b else f"{r['surah']}:{a}-{b}")
    return "quran:" + "+".join(parts)


def citations(text: str) -> list[dict]:
    """كلُّ آيةٍ قُرّر إبدالُها في نصٍّ خام: صيغةُ الاستشهاد قبلها (إن وُجدت) والمقطعُ وإحالتُه."""
    out = []
    ref = reference()
    for sp in find(text, ref):
        if sp.status != "replaced" or not sp.refs:
            continue
        pre = text[max(0, sp.start - MAX_CUE):sp.start]
        # صيغةُ الاستشهاد: آخرُ k كلماتٍ قبل المقطع (k ≤ 6) يطابق تطبيعُها الصيغة — تُؤخذ الأطول
        words = list(re.finditer(r"\S+", pre))
        s0, cued = sp.start, False
        for k in range(1, min(6, len(words)) + 1):
            tail = pre[words[-k].start():]
            if _CUE.match(normalize(tail)):      # أقصرُ ذيلٍ يبدأ بالصيغة وينتهي عند المقطع
                s0, cued = sp.start - (len(pre) - words[-k].start()), True
                break
        end = sp.end
        close = text[end:end + 3]
        if close[:1] in (")", "»", "﴾"):
            end += 1
        # ⛔ INV-14: وجهُ الاستدلال المشحون هو علامةُ المرجع «﴿نصّ المرجع﴾ [السورة: الآية]» بسجلّها، لا اللفظُ المقروء
        mk = _marker(sp, ref)
        out.append({"kind": "cue" if cued else "bare", "pos": s0, "sentence": text[s0:end].strip(),
                    "matn": text[sp.start:sp.end].strip(), "ref": ayah_ref(sp.refs), "ratio": sp.ratio,
                    "wajh": mk, "wajh_spans": [_record(sp, 0, len(mk), "body")],
                    "wa_lana": bool(_WA_LANA.search(normalize(text[max(0, s0 - 220):s0])))})
    return sorted(out, key=lambda r: r["pos"])


def harvest(pack: str, sources: list[str], kitab=None, claims_dir: Path | None = None,
            store: Path | None = None) -> list[dict]:
    """مرشّحو الآيات حتميّاً: لكلٍّ صيغتُه وجملتُه ولفظُه المقروء وإحالتُه وموضعُه ومسألتُه وقولُه (أو null)."""
    c = load(claims_dir or ROOT / "claims")
    if kitab is None:   # D-177: كتبُ الحزمة من مواضعها
        kitab = pack_kitabs(c, pack) or {"كتاب الفرائض"}
    madhhab_of_src = {s["id"]: s.get("madhhab") for s in c.of("Source")}
    out = []
    for slug in sources:
        source_id = f"src:{slug.replace('_', '-')}"
        by_page = _hd._claims_by_page(c, source_id)
        segs = load_store(source_id, store) if store else load_store(source_id)
        for seg in segs:
            if not in_kitab(seg, kitab) or seg.get("origin", "author") != "author":
                continue
            raw, page = seg["text"], seg.get("page")
            text = normalize(raw)
            for cit in citations(raw):
                sent_n = normalize(cit["sentence"])
                pos = text.find(sent_n)
                before = [(text.find(ex), qid, mid) for ex, qid, mid in by_page.get(page, [])
                          if 0 <= text.find(ex) < (pos if pos >= 0 else cit["pos"])]
                qid, mid = (max(before)[1], max(before)[2]) if before else (None, None)
                basis = "nearest"
                if cit["wa_lana"] and mid and madhhab_of_src.get(source_id):
                    mine = [q for q in c.of("Qawl") if q["masala_id"] == mid and q.get("status", "active") == "active"
                            and q.get("madhhab") == madhhab_of_src[source_id]]
                    if len(mine) == 1:
                        qid, basis = mine[0]["id"], "wa_lana"
                out.append({"kind": cit["kind"], "source_id": source_id, "page": page, "path": seg["path"],
                            "excerpt": sent_n, "shown": literal(sent_n, raw) or cit["sentence"],
                            "matn": normalize(cit["matn"]), "matn_shown": cit["wajh"], "matn_spans": cit["wajh_spans"],
                            "ref": cit["ref"],
                            "ratio": cit["ratio"], "narrator": "", "masala_id": mid, "qawl_id": qid,
                            "link": basis,
                            "scope": ("qawl" if qid else "unlinked") if cit["kind"] == "cue" else "bare"})
    out.sort(key=lambda r: (r["source_id"], r["page"] or 0, r["excerpt"]))
    return [r for r in out if not r["masala_id"] or r["masala_id"].startswith(f"masala:{pack}.")]


def summary(rows: list[dict]) -> dict:
    out = _hd.summary(rows)
    out["by_ref"] = len({r["ref"] for r in rows})
    return out


def main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0 if argv else 2
    opts = {a: b for a, b in zip(argv, argv[1:]) if a.startswith("--")}
    cmd, pack = argv[0], argv[1] if len(argv) > 1 else "faraid"
    if cmd == "harvest":
        srcs = [a for a in argv[2:] if not a.startswith("--")] or ["al_mughni", "bidayat_al_mujtahid"]
        rows = harvest(pack, srcs)
        _hd.write_candidates(rows, CANDIDATES, pack=pack)
        print("✓ مرشّحو الآيات:", json.dumps(summary(rows), ensure_ascii=False), "⇐", CANDIDATES.relative_to(ROOT))
        return 0
    if cmd == "export":
        _hd.export_sheet(pack, Path(opts["--out"]), Path(opts["--key"]), candidates=CANDIDATES,
                         seed=int(opts.get("--seed", 2411)), forged=int(opts.get("--forged", 12)),
                         limit=int(opts.get("--limit", 0)), batch_size=int(opts.get("--batch", 0)), spec=QURAN)
        return 0
    if cmd == "apply":
        r = _hd.apply_sheet(pack, Path(opts["--dir"]), Path(opts["--key"]), candidates=CANDIDATES,
                            dry_run="--dry-run" in argv, spec=QURAN)
        return 0 if r.get("pass") else 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
