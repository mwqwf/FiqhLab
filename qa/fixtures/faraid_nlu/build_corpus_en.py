"""يبني مدوّنةَ المحلِّل الإنجليزيّ (MW.6 · P-015 §هـ(٢) · D-261): `corpus_en.jsonl`.

⚠️ **حدُّ القياس:** لا مصدرَ إنجليزيّاً في المخزن (`factory/store` كتبٌ عربيّة كلُّها)، ولا ترجمةَ مرخّصةً
مُدخلة لكتاب فرائض؛ فهذه المدوّنةُ **من كاتب المحلِّل نفسِه** كمدوّنة العربية الأولى، واسترجاعُها متفائل.
والمستقلّةُ تنتظر إدخالَ ترجمةٍ في الملك العامّ (كالسراجية بترجمة رمزي 1869/1890) إلى المخزن (انظر D-261).

قسمان:
  ١. صيغٌ مكتوبةٌ باليد (`hand`): صيغُ كتب الفرائض المترجمة («husband, mother and full sister») وصيغُ
     الناس في المنتديات، وفخاخُ الدقّة: النفي، والموتُ قبله، والضميرُ العائد على غيره، والموصى له،
     والمصاهرةُ والرِّبابةُ والتبنّي («son-in-law»، «stepson»، «ex-wife»)، و«uncle/aunt/cousin» المجهولةُ الجانب.
  ٢. صيغٌ مولّدة (`gen`) من قوالب بالبذرة: افتتاحٌ بجنس المتوفّى × ورثةٌ بصيغٍ متعدّدة × ذيلُ مال.

⛔ المتوقَّعُ يُكتب هنا من **قراءة النصّ** (اليدويّة) أو من **البنية التي ولّدته** (المولّدة)، لا من
المحلِّل؛ ولا يُصحَّح ليوافقه. والبذرةُ ثابتة فالملفُّ حتميّ.

تشغيل: python qa/fixtures/faraid_nlu/build_corpus_en.py
"""
from __future__ import annotations

import json
import random
from pathlib import Path

OUT = Path(__file__).with_name("corpus_en.jsonl")
M, F = "MALE", "FEMALE"


def case(text, deceased=None, heirs=None, asks=(), estate=None, debt=None, bequest=None, share=None, funeral=None, currency=None):
    return {
        "text": text, "deceased": deceased, "heirs": heirs or {}, "asks": list(asks),
        "estate": estate, "debt": debt, "bequest": bequest, "bequest_share": share, "funeral": funeral, "currency": currency,
    }


HAND = [
    # ── صيغُ كتب الفرائض المترجمة ──
    case("Husband, mother and full sister", F, {"HUSBAND": 1, "MOTHER": 1, "FULL_SISTER": 1}),
    case("Wife, mother and father", M, {"WIFE": 1, "MOTHER": 1, "FATHER": 1}),
    case("Husband and both parents", F, {"HUSBAND": 1, "FATHER": 1, "MOTHER": 1}),
    case("A daughter, a son's daughter and a full sister", None, {"DAUGHTER": 1, "SON_DAUGHTER": 1, "FULL_SISTER": 1}),
    case("Husband, mother, two maternal brothers and a full brother", F, {"HUSBAND": 1, "MOTHER": 1, "MAT_SIBLING": 2, "FULL_BROTHER": 1}),
    case("Wife, two daughters, mother and father", M, {"WIFE": 1, "DAUGHTER": 2, "MOTHER": 1, "FATHER": 1}),
    case("Husband and two full sisters", F, {"HUSBAND": 1, "FULL_SISTER": 2}),
    case("Husband, mother and two uterine brothers", F, {"HUSBAND": 1, "MOTHER": 1, "MAT_SIBLING": 2}),
    case("A full sister and a consanguine sister", None, {"FULL_SISTER": 1, "PAT_SISTER": 1}),
    case("Two daughters and a son's son", None, {"DAUGHTER": 2, "SON_SON": 1}),
    case("Mother, paternal grandfather and a full brother", None, {"MOTHER": 1, "GRANDFATHER": 1, "FULL_BROTHER": 1}),
    case("Three wives, two grandmothers, four maternal sisters and eight paternal sisters", M,
         {"WIFE": 3, "MAT_SIBLING": 4, "PAT_SISTER": 8}, asks=["GRANDMOTHER_SIDE"]),
    case("Wife, paternal grandmother, maternal grandmother and a full paternal uncle", M,
         {"WIFE": 1, "GRANDMOTHER_PAT": 1, "GRANDMOTHER_MAT": 1, "FULL_UNCLE": 1}),
    case("Daughter, full brother's son and paternal uncle", None, {"DAUGHTER": 1, "FULL_NEPHEW": 1}, asks=["UNCLE_KIND"]),
    case("A son of a son and a daughter of a son", None, {"SON_SON": 1, "SON_DAUGHTER": 1}),
    case("A daughter's son and a daughter's daughter", None, {"DAUGHTER_SON": 1, "DAUGHTER_DAUGHTER": 1}),
    case("Mother's mother and father's mother", None, {"GRANDMOTHER_MAT": 1, "GRANDMOTHER_PAT": 1}),
    case("Father's father and two full brothers", None, {"GRANDFATHER": 1, "FULL_BROTHER": 2}),
    case("Wife and a full paternal uncle's son", M, {"WIFE": 1, "FULL_COUSIN": 1}),
    case("Husband, a paternal sister and a maternal sister", F, {"HUSBAND": 1, "PAT_SISTER": 1, "MAT_SIBLING": 1}),
    # ── صيغُ الناس ──
    case("My father died leaving my mother, my two brothers and me", M, {"WIFE": 1}, asks=["PERSPECTIVE", "PERSPECTIVE"]),
    case("A man died and left a wife, three sons and two daughters", M, {"WIFE": 1, "SON": 3, "DAUGHTER": 2}),
    case("My mother passed away. She is survived by my father, me and my sister", F, {"HUSBAND": 1}, asks=["PERSPECTIVE", "PERSPECTIVE"]),
    case("He died leaving his wife, his mother and 4 children", M, {"WIFE": 1, "MOTHER": 1}, asks=["CHILD_SEX"]),
    case("She passed away, leaving her husband and one son", F, {"HUSBAND": 1, "SON": 1}),
    case("A woman died leaving a husband, a daughter and her father", F, {"HUSBAND": 1, "DAUGHTER": 1, "FATHER": 1}),
    case("A man died and left 120,000 dollars, a wife and two sons", M, {"WIFE": 1, "SON": 2}, estate=120000, currency="DOLLAR"),
    case("He left $50,000 and a debt of $10,000. His heirs are his wife and his daughter", M, {"WIFE": 1, "DAUGHTER": 1},
         estate=50000, debt=10000, currency="DOLLAR"),
    case("The deceased left an estate of 1.5 million riyals, a widow and three daughters", M, {"WIFE": 1, "DAUGHTER": 3},
         estate=1500000, currency="RIYAL"),
    case("Estate worth 300k AED. Survived by husband, mother and two sisters", F, {"HUSBAND": 1, "MOTHER": 1},
         asks=["SISTER_KIND"], estate=300000, currency="DIRHAM"),
    case("He bequeathed one third of his estate to charity and left a wife and a son", M, {"WIFE": 1, "SON": 1}, share="1/3"),
    case("She left a will of 10,000 euros for the mosque; her heirs are her husband and two daughters", F, {"HUSBAND": 1, "DAUGHTER": 2},
         bequest=10000, currency="EURO"),
    case("Funeral costs were 4,000 pounds. He left 80,000 pounds, a wife and a son", M, {"WIFE": 1, "SON": 1},
         estate=80000, funeral=4000, currency="POUND"),
    case("A man died leaving a wife, a brother and a sister", M, {"WIFE": 1}, asks=["BROTHER_KIND", "SISTER_KIND"]),
    case("Survived by a mother, a grandfather and a grandmother", None, {"MOTHER": 1}, asks=["GRANDFATHER_SIDE", "GRANDMOTHER_SIDE"]),
    case("He left a daughter and an uncle", M, {"DAUGHTER": 1}, asks=["UNCLE_KIND"]),
    case("She left two daughters and a cousin", F, {"DAUGHTER": 2}, asks=["COUSIN_KIND"]),
    case("A man died leaving a wife, sons and daughters", M, {"WIFE": 1}, asks=["COUNT", "COUNT"]),
    case("He left behind a wife and some children", M, {"WIFE": 1}, asks=["CHILD_SEX"]),
    case("Died leaving a nephew and a niece", None, {}, asks=["NEPHEW_KIND", "NIECE_KIND"]),
    case("He is survived by a grandson and a granddaughter", M, {}, asks=["GRANDCHILD_LINE", "GRANDCHILD_LINE"]),
    case("She left her husband and an aunt", F, {"HUSBAND": 1}, asks=["AUNT_KIND"]),
    case("He left a wife, a half-brother and a half-sister", M, {"WIFE": 1}, asks=["BROTHER_KIND", "SISTER_KIND"]),
    case("He left a wife and a half-brother on his father's side", M, {"WIFE": 1, "PAT_BROTHER": 1}),
    case("She left a husband and a sister from the same mother", F, {"HUSBAND": 1, "MAT_SIBLING": 1}),
    case("He left a mother and a brother from the same father", M, {"MOTHER": 1, "PAT_BROTHER": 1}),
    case("He left a wife and a brother from both parents", M, {"WIFE": 1, "FULL_BROTHER": 1}),
    case("A woman died leaving her husband, her mother and a paternal half-sister", F, {"HUSBAND": 1, "MOTHER": 1, "PAT_SISTER": 1}),
    # ── فخاخ الدقّة ──
    case("He had no children and left a wife and his father", M, {"WIFE": 1, "FATHER": 1}),
    case("She left no sons, only three daughters and her husband", F, {"DAUGHTER": 3, "HUSBAND": 1}),
    case("He left a wife but no children or parents", M, {"WIFE": 1}),
    case("He left a wife, a son and his late father", M, {"WIFE": 1, "SON": 1}, asks=["PREDECEASED"]),
    case("A man died leaving a wife and a son. His mother died before him", M, {"WIFE": 1, "SON": 1}, asks=["PREDECEASED"]),
    case("He left a wife, a daughter and a son-in-law", M, {"WIFE": 1, "DAUGHTER": 1}, asks=["UNKNOWN_RELATIVE"]),
    case("He left a wife, a son and a stepson", M, {"WIFE": 1, "SON": 1}, asks=["UNKNOWN_RELATIVE"]),
    case("She left her husband, an adopted son and her mother", F, {"HUSBAND": 1, "MOTHER": 1}, asks=["UNKNOWN_RELATIVE"]),
    case("He left a son, a daughter and an ex-wife", M, {"SON": 1, "DAUGHTER": 1}, asks=["UNKNOWN_RELATIVE"]),
    case("He left a wife and a daughter and bequeathed $5,000 to his nephew", M, {"WIFE": 1, "DAUGHTER": 1}, bequest=5000, currency="DOLLAR"),
    case("He died leaving his wife and her mother", M, {"WIFE": 1}, asks=["PRONOUN_REFERENT"]),
    case("She died leaving a wife", F, {}, asks=["SPOUSE_KIND"]),
    case("Died leaving a spouse and two sons", None, {"SON": 2}, asks=["SPOUSE_KIND"]),
    case("A man died leaving a husband and a wife", M, {"WIFE": 1}, asks=["SPOUSE_KIND"]),
    case("He left five wives and a son", M, {"SON": 1}, asks=["IMPOSSIBLE"]),
    case("He left a wife, a son and a missing brother", M, {"WIFE": 1, "SON": 1}, asks=["BROTHER_KIND"]),
    case("He left a son who is missing and a daughter", M, {"DAUGHTER": 1}, asks=["MAFQUD"]),
    case("He left a pregnant wife and a daughter", M, {"WIFE": 1, "DAUGHTER": 1}, asks=["HAML"]),
    case("She left a husband and a great-grandson", F, {"HUSBAND": 1}, asks=["UNKNOWN_RELATIVE"]),
    case("He left a wife and two step-daughters", M, {"WIFE": 1}, asks=["UNKNOWN_RELATIVE"]),
    case("He left a wife, mother-in-law and two sons", M, {"WIFE": 1, "SON": 2}, asks=["UNKNOWN_RELATIVE"]),
    case("He left a wife and $5,000 and two sons", M, {"WIFE": 1, "SON": 2}, estate=5000, currency="DOLLAR"),
    case("He left 120.000 dinars and a son", M, {"SON": 1}),
    # ── مبالغُ وحقوق ──
    case("He left 250,000 riyals, debts of 50,000 riyals, a wife and a mother", M, {"WIFE": 1, "MOTHER": 1},
         estate=250000, debt=50000, currency="RIYAL"),
    case("She owed 2,000 dinars and left 30,000 dinars to her husband and son", F, {"HUSBAND": 1, "SON": 1},
         estate=30000, debt=2000, currency="DINAR"),
    case("Total estate is 1 million dollars. He left a wife, two sons and a daughter", M, {"WIFE": 1, "SON": 2, "DAUGHTER": 1},
         estate=1000000, currency="DOLLAR"),
    case("He left one hundred and twenty thousand pounds to a wife and a son", M, {"WIFE": 1, "SON": 1}, estate=120000, currency="POUND"),
    case("He left a wife and a son, and his funeral cost $3,000", M, {"WIFE": 1, "SON": 1}, funeral=3000, currency="DOLLAR"),
    case("He made a bequest of a quarter and left a son and a daughter", M, {"SON": 1, "DAUGHTER": 1}, share="1/4"),
    case("He willed one-third of his wealth to the poor; his heirs are a wife and a father", M, {"WIFE": 1, "FATHER": 1}, share="1/3"),
    case("A man left 90,000 euros. His heirs: his mother, his wife and three full brothers", M,
         {"MOTHER": 1, "WIFE": 1, "FULL_BROTHER": 3}, estate=90000, currency="EURO"),
    case("Leaving 2 million rupees, a widow, 2 sons and 3 daughters", M, {"WIFE": 1, "SON": 2, "DAUGHTER": 3}, estate=2000000, currency="RUPEE"),
    case("He left 75k dollars and owed 5k; heirs are his father and mother", M, {"FATHER": 1, "MOTHER": 1}, estate=75000, debt=5000, currency="DOLLAR"),
    # ── تراكيبُ أخرى ──
    case("He left a wife, an eldest son and two younger daughters", M, {"WIFE": 1, "SON": 1, "DAUGHTER": 2}),
    case("She left her husband, her twin sons and her mother", F, {"HUSBAND": 1, "MOTHER": 1}, asks=["COUNT"]),
    case("She left her husband, two sons from her first marriage and a daughter", F, {"HUSBAND": 1, "SON": 2, "DAUGHTER": 1}),
    case("He left two wives and five children", M, {"WIFE": 2}, asks=["CHILD_SEX"]),
    case("He left four wives and twelve daughters", M, {"WIFE": 4, "DAUGHTER": 12}),
    case("He left twenty-five grandsons", M, {}, asks=["GRANDCHILD_LINE"]),
    case("A man died leaving a male child and a female child", M, {"SON": 1, "DAUGHTER": 1}),
    case("He left his father's brother and his mother's brother", M, {}, asks=["UNCLE_KIND", "MAT_UNCLE_KIND"]),
    case("He left a wife and his father's full brother", M, {"WIFE": 1, "FULL_UNCLE": 1}),
    case("She left her husband and the son of her full brother", F, {"HUSBAND": 1, "FULL_NEPHEW": 1}),
    case("He left a wife and the son of his paternal brother", M, {"WIFE": 1, "PAT_NEPHEW": 1}),
    case("He left a wife and a maternal uncle", M, {"WIFE": 1}, asks=["MAT_UNCLE_KIND"]),
    case("He left a wife and a paternal aunt", M, {"WIFE": 1}, asks=["AUNT_KIND"]),
    case("He left a wife and a maternal sibling", M, {"WIFE": 1, "MAT_SIBLING": 1}),
    case("He left a wife and two siblings", M, {"WIFE": 1}, asks=["UNKNOWN_RELATIVE"]),
    case("He left a wife and grandparents", M, {"WIFE": 1}, asks=["UNKNOWN_RELATIVE"]),
    case("He left a wife and his son's son's son", M, {"WIFE": 1, "SON_SON_LOWER": 1}),
    case("He left his mother's father and a daughter", M, {"MAT_GRANDFATHER": 1, "DAUGHTER": 1}),
    case("Survived by a husband and a son. No other relatives", F, {"HUSBAND": 1, "SON": 1}),
    case("Heirs: wife, 3 sons, 2 daughters, mother", M, {"WIFE": 1, "SON": 3, "DAUGHTER": 2, "MOTHER": 1}),
    case("Heirs: husband, father, mother, daughter", F, {"HUSBAND": 1, "FATHER": 1, "MOTHER": 1, "DAUGHTER": 1}),
    case("My brother died leaving his wife and three daughters", M, {"WIFE": 1, "DAUGHTER": 3}),
    case("My sister passed away leaving her husband and our mother", F, {"HUSBAND": 1}, asks=["PERSPECTIVE"]),
    case("The husband died, leaving a wife and a son", M, {"WIFE": 1, "SON": 1}),
    case("A man died; his wife died before him. He left two sons", M, {"SON": 2}, asks=["PREDECEASED"]),
]


# ── المولَّد ──
OPEN = [
    ("A man died, leaving", M), ("He passed away leaving", M), ("The deceased, a man, left", M), ("A man died and is survived by", M),
    ("A woman died, leaving", F), ("She passed away and left", F), ("A woman died and is survived by", F),
    ("Died leaving", None), ("The heirs are", None),
]
NUMW = {2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight"}


def phrase(heir, n, sex, rnd):
    pr = {"MALE": "his", "FEMALE": "her"}.get(sex)
    det = (lambda: rnd.choice(["a", pr]) if pr else "a")
    num = (lambda: rnd.choice([str(n), NUMW.get(n, str(n))]))
    forms = {
        "SON": (["son", "boy"], ["sons", "boys"]),
        "DAUGHTER": (["daughter"], ["daughters"]),
        "FATHER": (["father"], None), "MOTHER": (["mother"], None),
        "WIFE": (["wife"], ["wives"]), "HUSBAND": (["husband"], None),
        "FULL_BROTHER": (["full brother"], ["full brothers"]), "FULL_SISTER": (["full sister"], ["full sisters"]),
        "PAT_BROTHER": (["paternal brother", "paternal half-brother", "consanguine brother"], ["paternal brothers", "paternal half-brothers"]),
        "PAT_SISTER": (["paternal sister", "paternal half-sister", "consanguine sister"], ["paternal sisters", "paternal half-sisters"]),
        "MAT_SIBLING": (["maternal brother", "maternal half-sister", "uterine brother", "maternal sibling"], ["maternal brothers", "maternal sisters", "maternal siblings"]),
        "SON_SON": (["son's son", "grandson through a son"], None),
        "SON_DAUGHTER": (["son's daughter"], ["son's daughters"]),
        "GRANDFATHER": (["paternal grandfather", "father's father"], None),
        "GRANDMOTHER_MAT": (["maternal grandmother", "mother's mother"], None),
        "GRANDMOTHER_PAT": (["paternal grandmother", "father's mother"], None),
        "FULL_UNCLE": (["full paternal uncle"], ["full paternal uncles"]),
        "FULL_NEPHEW": (["full brother's son"], ["full brother's sons"]),
    }
    sg, pl = forms[heir]
    if n == 1 or pl is None:
        w = rnd.choice([x for x in sg if x != "grandson through a son"])
        d = det()
        if heir in ("FATHER", "MOTHER", "HUSBAND", "WIFE", "GRANDFATHER", "GRANDMOTHER_MAT", "GRANDMOTHER_PAT") and pr:
            d = rnd.choice([pr, "the", "a"]) if heir not in ("FATHER", "MOTHER") else rnd.choice([pr, "the"])
        if w[0] in "aeiou" and d == "a":
            d = "an"
        return f"{d} {w}"
    return f"{num()} {rnd.choice(pl)}"


def gen(count=170, seed=7):
    rnd = random.Random(seed)
    out, seen = [], set()
    pool = ["SON", "DAUGHTER", "FATHER", "MOTHER", "FULL_BROTHER", "FULL_SISTER", "PAT_BROTHER", "PAT_SISTER", "MAT_SIBLING",
            "SON_SON", "SON_DAUGHTER", "GRANDFATHER", "GRANDMOTHER_MAT", "GRANDMOTHER_PAT", "FULL_UNCLE", "FULL_NEPHEW"]
    single = {"FATHER", "MOTHER", "GRANDFATHER", "GRANDMOTHER_MAT", "GRANDMOTHER_PAT", "SON_SON"}
    while len(out) < count:
        opening, sex = rnd.choice(OPEN)
        heirs = {}
        spouse_sex = sex or rnd.choice([M, F, None])
        if spouse_sex == M and rnd.random() < 0.7:
            heirs["WIFE"] = rnd.choice([1, 1, 1, 2])
        elif spouse_sex == F and rnd.random() < 0.7:
            heirs["HUSBAND"] = 1
        for h in rnd.sample(pool, rnd.randint(1, 3)):
            heirs[h] = 1 if h in single else rnd.choice([1, 1, 2, 3])
        names = [phrase(h, n, sex, rnd) for h, n in heirs.items()]
        body = names[0] if len(names) == 1 else ", ".join(names[:-1]) + rnd.choice([" and ", ", and "]) + names[-1]
        text = f"{opening} {body}"
        deceased = sex or ("MALE" if "WIFE" in heirs else "FEMALE" if "HUSBAND" in heirs else None)
        money = {}
        r = rnd.random()
        cur, word = rnd.choice([("DOLLAR", "dollars"), ("RIYAL", "riyals"), ("POUND", "pounds"), ("DIRHAM", "dirhams"), ("EURO", "euros")])
        amt = rnd.choice([12000, 50000, 90000, 150000, 240000, 1000000])
        if r < 0.25:
            text += f". The estate is worth {amt:,} {word}"
            money = {"estate": amt, "currency": cur}
        elif r < 0.4:
            debt = amt // 10
            text += f". The estate is {amt:,} {word} with debts of {debt:,} {word}"
            money = {"estate": amt, "debt": debt, "currency": cur}
        elif r < 0.5:
            text += ". There is a bequest of one third"
            money = {"share": "1/3"}
        key = text.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(case(text, deceased, heirs, **money))
    return out


def build():
    rows = []
    for i, c in enumerate(HAND, 1):
        rows.append({"id": f"e{i:03d}", "src": "hand", **c})
    for i, c in enumerate(gen(), 1):
        rows.append({"id": f"g{i:03d}", "src": "gen", **c})
    return rows


if __name__ == "__main__":
    rows = build()
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"{len(rows)} صيغة ⇐ {OUT.name}")
