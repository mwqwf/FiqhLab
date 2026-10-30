"""يبني مدوّنةً إنجليزيّةً **مستقلّة عن كاتب المحلِّل** من نصوص المخزن (MW.6 · D-262): `store_en.jsonl`.

لماذا: مدوّنةُ `corpus_en.jsonl` كتبها كاتبُ `WasfParserEn` نفسُه فقياسُها متفائل (D-261). وترجمةُ «السراجيّة»
لرمزي (ملكٌ عامّ) هي المرشَّحةُ الأولى، لكنّ مضيفاتها كلَّها محجوبةٌ عن الحاوية (D-262 بالأسماء والأخطاء).
فهذه المدوّنةُ هي المتاحُ المستقلُّ الوحيد: **النصوصُ الإنجليزيّة في القضايا** (`claims/**.jsonl`، كيانات
`Text` بـ`lang: en` ونوعُها سؤالٌ أو عنوانٌ أو اسم) — ترجمها خطُّ المصنع آليّاً عن مسائل كتب المخزن
العربيّة قبل أن يُكتب المحلِّلُ الإنجليزيّ، ولم يكتبها كاتبُه ولم يرها حين كتبه.

**الاختيارُ آليٌّ لا انتقائيّ:** كلُّ نصٍّ فيه فعلُ موتٍ أو ترك (`die/died/dies/leave/leaves/leaving/left/survived by`)
واسمُ قرابة (`SELECT` و`KIN` أدناه)، فريدٌ بحروفه الصغيرة، بترتيب الملفّات — 67 نصّاً يوم البناء.
ولكلّ صفٍّ موضعُه (الملفّ · معرّفُ النصّ · بصمةُ نصّه)، ويتحقّق `factory/tests/test_faraid_nlu_store_en.py`
أنّ النصَّ ما زال في موضعه بحروفه.

**المتوقَّعُ قراءةُ إنسانٍ للنصّ وحده**، مكتوبٌ يدوياً هنا صفّاً صفّاً **قبل تشغيل المحلِّل عليه**، ولا يُصحَّح
ليوافقه، بأعراف `corpus_en.jsonl`:
  · ما يُعرف يقيناً حقلٌ (وارثٌ بعدده)؛ والجمعُ بلا عدد سؤالُ COUNT؛ و«brother/sister/grandfather/grandmother»
    بلا جانب، و«uncle/cousin/maternal uncle» سؤالُ جانبها؛ و«siblings» قرابةٌ مجملة.
  · المتوفّى نفسُه ليس وارثاً («the son of Li'an … leaves a daughter»: المتوفّى الابن)؛ والمطلّقةُ
    («divorced wife») والمولى والعصبةُ المجملةُ (agnates · sharers · heirs) لا تُملأ.
  · ما ذُكر على التخيير («a mother (or grandmother)»، «a child, grandchild, or maternal brother») لا يُملأ:
    النصُّ لا يقطع بواحد.
  · جنسُ المتوفّى من فعله أو زوجه أو ضميره العائد عليه («his mother») أو وصفه («a deceased woman»).
**والمختلَفُ في قراءته** (`CONTESTED`: لعانٌ وطلاقٌ مبهمٌ وإقرارٌ متنازع، أو نصٌّ مجرّدٌ لا تركةَ فيه) يُستبعد
من القياس بسببه المكتوب، ويُعدّ في الحارس — لا يُخفى.

⚠️ **حدودُها:** صغيرةٌ (عشراتٌ لا مئات)، وسجلُّها سجلُّ مسائل الفقه المترجَمة لا وصفُ الناس لتركاتهم،
وترجمتُها آليّة. فهي قياسُ استقلالٍ حقيقيٌّ لكنه ضيّق؛ ولا تُغني عن مدوّنةٍ من كتابٍ إنجليزيٍّ بشريّ.

تشغيل: python qa/fixtures/faraid_nlu/build_store_en.py  (من جذر المستودع)
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).with_name("store_en.jsonl")
CLAIMS = ROOT / "claims"
KINDS = ("question", "title", "name")
SELECT = re.compile(r"\b(leav(e|es|ing)|left|survived by|dies|died)\b", re.I)
KIN = re.compile(r"\b(sons?|daughters?|husband|wi(fe|ves)|widow|father|mother|brothers?|sisters?|grand\w+|uncles?|aunts?"
                 r"|cousins?|nephews?|nieces?|heirs?|children|child|siblings?|parents?)\b", re.I)

H = {"H": "HUSBAND", "W": "WIFE", "F": "FATHER", "M": "MOTHER", "S": "SON", "D": "DAUGHTER",
     "SD": "SON_DAUGHTER", "MS": "MAT_SIBLING", "GMP": "GRANDMOTHER_PAT"}
A = {"SK": "SISTER_KIND", "GFS": "GRANDFATHER_SIDE", "CK": "COUSIN_KIND", "MUK": "MAT_UNCLE_KIND",
     "CNT": "COUNT", "UNK": "UNKNOWN_RELATIVE", "GCL": "GRANDCHILD_LINE", "HAML": "HAML"}

# بدايةُ النصّ (تكفي لتعيينه بين المرشّحات) ⇐ (الورثة «رمز[عدد]»، الأسئلة، جنسُ المتوفّى M/F/"")
GOLD = {
    "How is the estate divided if the deceased leaves a husband, a mother (or grandmother)": ("H", "GFS CNT", "F"),
    "Disposition of the Estate of a Dhimmi Who Dies Without Heirs": ("", "", ""),
    "Who receives the estate of a tax-paying Dhimmi": ("", "", ""),
    "Who receives the estate of a free dhimmi": ("", "", ""),
    "How is the inheritance problem corrected if an heir dies": ("", "", ""),
    "Inheritance of a Wife Who Initiated Lian if Husband Dies": ("W", "", "M"),
    "Does a wife who swore the oaths of Lian first": ("W", "", "M"),
    "Does the husband inherit from his wife if she dies": ("H", "", "F"),
    "Does the wife inherit from her husband if she initiated": ("W", "", "M"),
    "How is estate divided if the deceased leaves three maternal uncles": ("", "MUK", ""),
    "Inheritance of the son of a woman who underwent Li'an when leaving": ("D", "", "M"),
    "Residue inheritance of the son of Li'an if he leaves": ("M", "MUK", "M"),
    "Who is entitled to the remainder of the estate of the son of Li'an": ("M", "MUK", "M"),
    "If the son of Li'an dies leaving sharers": ("", "", "M"),
    "If the child of li'an leaves no Quranic sharer": ("", "", "M"),
    "Leaving a half-free son and a fully free grandson": ("", "GCL", ""),
    "If an apostate dies or is killed in apostasy": ("", "", "M"),
    "Husband dies during the divorced wife's Iddah": ("", "", "M"),
    "Inheritance of irrevocably divorced wife and new wife": ("W", "", "M"),
    "If the sick husband dies after the expiration": ("", "", "M"),
    "Is inheritance from a missing person restricted": ("", "", ""),
    "If a deceased leaves a single son who acknowledges two brothers": ("S", "", ""),
    "Inheritance of the Son of Li'an Leaving Daughter, Son's Daughter": ("D SD", "", "M"),
    "If a son of li'an dies leaving a daughter, a son's daughter": ("D SD", "", "M"),
    "Inheritance of the Son of Li'an Leaving a Daughter and Mother's Agnatic": ("D", "", "M"),
    "If a son of li'an dies leaving a daughter and his mother's agnatic kin": ("D", "", "M"),
    "Inheritance of the Li'an child leaving his mother and paternal grandmother": ("M GMP", "", "M"),
    "If the child of li'an dies leaving his mother and his father's mother": ("M GMP", "", "M"),
    "If the child of li'an leaves a daughter and his mother's agnates": ("D", "", "M"),
    "If the deceased leaves two paternal cousins and one of them": ("MS", "CK", ""),
    "If someone dies leaving a paternal uncle's grandson": ("MS", "UNK", ""),
    "How is the estate divided when a deceased woman leaves behind": ("H M", "SK GFS", "F"),
    "How is the estate divided if the deceased leaves behind a mother, a sister": ("M", "SK GFS", ""),
    "If a Muslim dies without agnates": ("", "", ""),
    "How is the estate divided if a person dies leaving a mother, a non-maternal sister": ("M", "SK GFS", ""),
    "The deceased left both parents and siblings": ("F M", "UNK", ""),
    "If two mutual heirs die in a shipwreck": ("", "", ""),
    "If the deceased leaves two sons and one of them acknowledges": ("S2", "", ""),
    "If a deceased leaves a single son holding all inheritance": ("S", "", ""),
    "A deceased leaving no child and no parent": ("", "", ""),
    "Heirs of a deceased who left no child and no parent": ("", "", ""),
    "What is the ruling on a partially freed slave inheriting": ("", "", ""),
    "If a non-Muslim dies leaving a pregnant wife": ("W", "HAML", "M"),
    "Can a heir in Ihram inherit game animal": ("", "", ""),
    "The deceased leaving behind a child, grandchild, or maternal brother": ("", "", ""),
    "Is the lineage and inheritance of a disowned child established": ("", "", ""),
    "What is the ruling on the husband inheriting half": ("H", "", "F"),
    "Does the husband inherit one-half when the deceased wife": ("H", "", "F"),
    "Correction of Munasakhat Cases": ("", "", ""),
    "How is a Munasakha case corrected": ("", "", ""),
}

# المختلَفُ في قراءته: يُستبعد من القياس بسببه
CONTESTED = {
    "If a man divorces his wife irrevocably in terminal illness": "طلاقٌ في مرض الموت ثم زوجةٌ ثانية بلفظ «another» — عددُ الزوجات الوارثات مسألةُ خلاف",
    "If a husband divorces one of his wives ambiguously": "طلاقٌ مبهم: الوارثةُ غيرُ معيّنة",
    "If a man divorces one of two wives ambiguously": "طلاقٌ مبهمٌ وموتان متتاليان",
    "If a terminally ill husband divorces one of two": "طلاقٌ مبهمٌ ثم تعيين",
    "Determining the unspecified divorced wife": "طلاقٌ مبهم",
    "If someone says to another 'My wife died": "دعوى زوجيّةٍ وأخوّةٍ متنازعة",
    "Inheritance of the Fifth Wife when One of Four": "خامسةٌ وطلاقٌ مبهم",
    "The view of Ali: the sisters are given": "قولٌ مجرّدٌ لا تركةَ عينيّةَ فيه",
    "Does a wife inherit if her husband irrevocably divorces her during a lethal": "مطلّقةُ مرض الموت: إرثُها مسألةُ خلاف",
    "Does a wife inherit if her husband irrevocably divorces her during his terminal": "مطلّقةُ مرض الموت: إرثُها مسألةُ خلاف",
    "If a husband denies twins by Li'an": "توأما لعان: جهةُ الأخوّة هي المسؤول عنها",
    "If a husband disowns twins through Li'an": "توأما لعان: جهةُ الأخوّة هي المسؤول عنها",
    "Does a lower-degree grandson make": "قاعدةٌ مجرّدة («left» بمعنى بقي)",
    "Shift of Wala' to Grandfather's Patrons": "ولاءٌ لا تركة",
    "Does the Wala' of the child shift": "ولاءٌ لا تركة",
    "Child is alive or deceased leaving offspring": "شرطٌ مجرّد على التخيير",
    "Child is deceased leaving no offspring": "شرطٌ مجرّد",
}


def candidates() -> list[tuple[str, str, str]]:
    """(الملفّ، معرّفُ النصّ، النصّ) لكلّ مرشَّح، فريدٌ بحروفه الصغيرة، بترتيب الملفّات."""
    seen: dict[str, tuple[str, str, str]] = {}
    for f in sorted(CLAIMS.rglob("*.jsonl")):
        for ln in f.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            r = json.loads(ln)
            if r.get("entity") != "Text" or r.get("lang") != "en" or r.get("kind") not in KINDS:
                continue
            b = r["body"]
            if SELECT.search(b) and KIN.search(b) and b.lower() not in seen:
                seen[b.lower()] = (f.relative_to(ROOT).as_posix(), r["id"], b)
    return list(seen.values())


def body_hash(body: str) -> str:
    return "sha256:" + hashlib.sha256(body.encode("utf-8")).hexdigest()


def _match(table: dict, body: str):
    keys = [k for k in table if body.startswith(k)]
    assert len(keys) <= 1, f"بدايتان لنصٍّ واحد: {keys}"
    return keys[0] if keys else None


def build() -> list[dict]:
    rows, used = [], set()
    for path, tid, body in candidates():
        k = _match(GOLD, body)
        c = _match(CONTESTED, body)
        if c:
            used.add(c)
            continue
        if k is None:
            continue                  # مرشَّحٌ جاء بعد البناء: يُعلَّق عليه يدويّاً قبل أن يُقاس
        used.add(k)
        heirs, asks, sex = GOLD[k]
        hmap: dict[str, int] = {}
        for tok in heirs.split():
            m = re.fullmatch(r"([A-Z]+)(\d*)", tok)
            hmap[H[m.group(1)]] = int(m.group(2) or 1)
        rows.append({
            "id": f"s{len(rows) + 1:03d}", "src": path.split("/")[1], "text": body,
            "deceased": {"M": "MALE", "F": "FEMALE", "": None}[sex], "heirs": hmap,
            "asks": [A[a] for a in asks.split()],
            "estate": None, "debt": None, "bequest": None, "bequest_share": None, "funeral": None, "currency": None,
            "locus": {"file": path, "text_id": tid, "body_hash": body_hash(body)},
        })
    missing = set(GOLD) | set(CONTESTED)
    missing -= used
    assert not missing, f"تعليقٌ لا نصَّ له في القضايا: {sorted(missing)}"
    return rows


def contested_count() -> int:
    return sum(1 for _, _, b in candidates() if _match(CONTESTED, b))


if __name__ == "__main__":
    rows = build()
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"{len(rows)} صفّاً مقيساً · {contested_count()} مستبعدٌ بسببه ⇐ {OUT.name}")
