"""مولّد مدوّنة اختبار العموم M1.5: ست مسائل من ثلاث طبائع، بالعربية والإنجليزية.

⛔ هذه **مثبّتات اختبار للمخطط لا حقائق مشحونة**: رتبتها R0 وبلا مواضع، فلا تدخل claims/ ولا حزمة.
تُستبدل بدعاوى ذات مواضع عبر المصنع (M3). تشغيل: python -m fiqhlab_factory.fixtures_m1
"""
from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "qa" / "fixtures" / "m1_generality" / "corpus.jsonl"


def v(var, op, value):
    return {"var": f"var:{var}", "op": op, "value": value}


def texts(owner, key, kind, ar, en, level="student"):
    return [{"entity": "Text", "id": f"text:{key}.{lang}", "key": f"text:{key}", "owner_ref": owner, "kind": kind,
             "lang": lang, "level": level, "body": body, "provenance": "human", "source_lang": "ar"}
            for lang, body in (("ar", ar), ("en", en))]


def build() -> list[dict]:
    out: list[dict] = []
    add = out.append
    # المصطلحات L2: أسماء المذاهب والأحكام تُعرض منها لا من الشيفرة (INV-11)
    for code, ar, tr, en in [("hanafi", "الحنفية", "hanafi", "Hanafis"), ("maliki", "المالكية", "maliki", "Malikis"),
                             ("shafii", "الشافعية", "shafii", "Shafiis"), ("hanbali", "الحنابلة", "hanbali", "Hanbalis"),
                             ("zahiri", "الظاهرية", "zahiri", "Zahiris")]:
        add({"entity": "Term", "id": f"term:madhhab.{code}", "ar": ar, "translit": [tr], "gloss": {"en": en}})
    for code, ar, tr, en in [("wajib", "واجب", "wajib", "obligatory"), ("mandub", "مندوب", "mandub", "recommended"),
                             ("mubah", "مباح", "mubah", "neutral"), ("makruh", "مكروه", "makruh", "disliked"),
                             ("haram", "حرام", "haram", "prohibited"), ("sahih", "صحيح", "sahih", "valid"),
                             ("batil", "باطل", "batil", "void"), ("fasid", "فاسد", "fasid", "defective"),
                             ("jaiz", "جائز", "jaiz", "permissible"), ("la_yajuz", "لا يجوز", "la yajuz", "not permitted"),
                             ("thabit", "ثابت", "thabit", "affirmed"), ("muntafi", "منتفٍ", "muntafi", "not affirmed"),
                             ("unknown", "لم يُنصّ عليه في المصادر المدخلة", "", "not stated in the entered sources")]:
        add({"entity": "Term", "id": f"term:hukm.{code}", "ar": ar, "translit": [tr] if tr else [], "gloss": {"en": en}})
    add({"entity": "Term", "id": "term:prayer", "ar": "الصلاة", "translit": ["salat", "ṣalāt"],
         "gloss": {"en": "prayer"}})
    # القوالب L3: جملة واحدة لكل لغة تولّد عرض كل قول
    add({"entity": "Template", "id": "tpl:qawl.ar", "lang": "ar", "pattern": "{madhhab}: {hukm} — {question}"})
    add({"entity": "Template", "id": "tpl:qawl.en", "lang": "en", "pattern": "{madhhab}: {hukm} — {question}"})

    for bab, ar, en in [("faraid", "الفرائض", "Inheritance"), ("ibadat.prayer", "الصلاة", "Prayer"),
                        ("buyu", "البيوع", "Sales")]:
        add({"entity": "Bab", "id": f"bab:{bab}", "name_key": f"text:bab.{bab}"})
        out += texts(f"bab:{bab}", f"bab.{bab}", "name", ar, en)

    def var(name, type_, ar, en, values=None, value_texts=None):
        """`value_texts`: {القيمة: (عربي، إنجليزي)} — قيمةُ المعدود تُعرض بنصّها لا برمزها (INV-11)."""
        add({"entity": "Variable", "id": f"var:{name}", "name_key": f"text:var.{name}", "type": type_,
             **({"values": values} if values else {})})
        out.extend(texts(f"var:{name}", f"var.{name}", "name", ar, en))
        for value, (v_ar, v_en) in (value_texts or {}).items():
            out.extend(texts(f"var:{name}", f"var.{name}.value.{value}", "name", v_ar, v_en))

    def masala(mid, bab, variables, title, question, rows, otherwise=None):
        """`otherwise`: (متغيّر، قيمة، حكم) صفٌّ يغطّي نقيض الشرط — بلا نقيضٍ مغطّى لا يصلح
        قالبُ «ماذا لو؟» (D-036)، ويبقى الجدولُ صامتاً عن نصف عالمه."""
        add({"entity": "Masala", "id": f"masala:{mid}", "bab_id": f"bab:{bab}", "title_key": f"text:{mid}.title",
             "question_key": f"text:{mid}.q", "status": "draft", "variables": [f"var:{x}" for x in variables]})
        out.extend(texts(f"masala:{mid}", f"{mid}.title", "title", *title))
        out.extend(texts(f"masala:{mid}", f"{mid}.q", "question", *question))
        for madhhab, hukm, cond in rows:
            qid = f"qawl:{mid}.{madhhab}"
            add({"entity": "Qawl", "id": qid, "masala_id": f"masala:{mid}", "madhhab": madhhab,
                 "rank_in_madhhab": "unknown", "ruling": {"hukm": hukm, "conditions": cond},
                 "trust": "R0", "claims": []})
            # جدول قرار لكل مذهب (M1 بلا متون مسمّاة بعد؛ D-003 يطلبها في المختبر)
            table_rows = [{"when": cond, "then": hukm, "qawl_id": qid}]
            if otherwise:
                v, value, then = otherwise
                table_rows.append({"when": {"var": f"var:{v}", "op": "eq", "value": value}, "then": then, "qawl_id": qid})
            add({"entity": "DecisionTable", "masala_id": f"masala:{mid}", "source_scope": madhhab,
                 "rows": table_rows, "default": "UNKNOWN"})

    # ── المواريث (حسابية) ──
    var("husband", "bool", "زوج", "husband")
    var("wife", "bool", "زوجة", "wife")
    var("mother", "bool", "أم", "mother")
    var("father", "bool", "أب", "father")
    var("grandfather", "bool", "جد", "paternal grandfather")
    var("full_sister", "bool", "أخت شقيقة", "full sister")
    var("other_heirs", "bool", "وارث غير المذكورين", "any other heir")
    akdar = {"all": [v("husband", "eq", True), v("mother", "eq", True), v("grandfather", "eq", True),
                     v("full_sister", "eq", True), v("other_heirs", "eq", False)]}
    masala("akdariyya", "faraid", ["husband", "mother", "grandfather", "full_sister", "other_heirs"],
           ("المسألة الأكدرية", "The Akdariyya case"),
           ("هل يُفرض للأخت مع الجد ثم يُقاسمان؟", "Is the sister given a share with the grandfather, then both share?"),
           [("maliki", "THABIT", akdar), ("shafii", "THABIT", akdar), ("hanbali", "THABIT", akdar),
            ("hanafi", "MUNTAFI", akdar)])
    umar = {"all": [{"any": [v("husband", "eq", True), v("wife", "eq", True)]}, v("mother", "eq", True),
                    v("father", "eq", True), v("other_heirs", "eq", False)]}
    masala("umariyyatan", "faraid", ["husband", "wife", "mother", "father", "other_heirs"],
           ("العمريّتان", "The two Umariyya cases"),
           ("هل للأم ثلث الباقي بعد فرض الزوج؟", "Does the mother take a third of the remainder after the spouse?"),
           [(m, "THABIT", umar) for m in ("hanafi", "maliki", "shafii", "hanbali")] + [("zahiri", "MUNTAFI", umar)])

    # ── الصلاة (غير حسابية) ──
    var("sahw_kind", "enum", "نوع السهو", "kind of forgetfulness", ["ziyada", "naqs"],
        value_texts={"ziyada": ("زيادة", "an addition"), "naqs": ("نقص", "an omission")})
    zi, nq = v("sahw_kind", "eq", "ziyada"), v("sahw_kind", "eq", "naqs")
    masala("sahw.ziyada", "ibadat.prayer", ["sahw_kind"],
           ("سجود السهو للزيادة", "Prostration of forgetfulness for an addition"),
           ("هل يكون السجود قبل السلام؟", "Is the prostration before the closing salam?"),
           [("hanafi", "MUNTAFI", zi), ("maliki", "MUNTAFI", zi), ("shafii", "THABIT", zi), ("hanbali", "THABIT", zi)])
    masala("sahw.naqs", "ibadat.prayer", ["sahw_kind"],
           ("سجود السهو للنقص", "Prostration of forgetfulness for an omission"),
           ("هل يكون السجود قبل السلام؟", "Is the prostration before the closing salam?"),
           [("hanafi", "MUNTAFI", nq), ("maliki", "THABIT", nq), ("shafii", "THABIT", nq), ("hanbali", "THABIT", nq)])

    # ── المعاملات (غير حسابية، بعلل مختلفة) ──
    var("same_genus", "bool", "من جنس واحد", "same genus")
    var("unequal", "bool", "مع التفاضل", "unequal quantities")
    var("in_six", "bool", "من الأصناف الستة", "one of the six named items")
    var("measured", "bool", "مكيل أو موزون", "sold by volume or weight")
    var("food", "bool", "مطعوم", "foodstuff")
    var("staple", "bool", "مقتات مدّخر", "storable staple")
    base = [v("same_genus", "eq", True), v("unequal", "eq", True)]
    masala("usury.six", "buyu", ["same_genus", "unequal", "in_six"],
           ("ربا الفضل في الأصناف الستة", "Riba al-fadl in the six items"),
           ("ما حكم بيع الصنف بجنسه متفاضلاً؟", "What is the ruling on exchanging an item for its own kind unequally?"),
           [(m, "HARAM", {"all": base + [v("in_six", "eq", True)]})
            for m in ("hanafi", "maliki", "shafii", "hanbali", "zahiri")])
    beyond = base + [v("in_six", "eq", False)]
    masala("usury.beyond", "buyu", ["same_genus", "unequal", "in_six", "measured", "food", "staple"],
           ("ربا الفضل في غير الستة", "Riba al-fadl beyond the six items"),
           ("ما حكم بيع غير الستة بجنسه متفاضلاً؟", "What is the ruling on unequal exchange of a non-listed item for its kind?"),
           [("hanafi", "HARAM", {"all": beyond + [v("measured", "eq", True)]}),
            ("maliki", "HARAM", {"all": beyond + [v("staple", "eq", True)]}),
            ("shafii", "HARAM", {"all": beyond + [v("food", "eq", True)]}),
            ("hanbali", "HARAM", {"all": beyond + [v("measured", "eq", True)]}),
            ("zahiri", "JAIZ", {"all": beyond})],
           # اختلاف الجنس يُجيز التفاضل بالاتفاق: نقيضٌ مغطّى يجعل «ماذا لو؟» ممكنة (D-036)
           otherwise=("same_genus", False, "JAIZ"))
    return out


def main() -> None:
    entities = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entities), encoding="utf-8")
    print(f"✓ {OUT.name}: {len(entities)} كياناً")


if __name__ == "__main__":
    main()
