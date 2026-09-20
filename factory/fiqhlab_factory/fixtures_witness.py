"""الحزمة الشاهدة الداخلية M4.8: عشر مسائل في سجود السهو، يشغّلها المقيِّم العام وحده.

⛔ **غير مشحونة ولا حقائق**: مثبّتات R0 بلا مواضع لاختبار عموم المحرك (INV-05)، لا للعرض ولا للتعليم.
مضمونها الفقهي تقريبي ولم يُتحقَّق منه بمصدر؛ يُستبدل بدعاوى M9 عند بناء حزمة الصلاة.
تشغيل: python -m fiqhlab_factory.fixtures_witness
"""
from __future__ import annotations

import json
from pathlib import Path

from .fixtures_m1 import texts, v

OUT = Path(__file__).resolve().parents[2] / "qa" / "fixtures" / "witness_sahw" / "corpus.jsonl"
M4 = ("hanafi", "maliki", "shafii", "hanbali")


def build() -> list[dict]:
    out: list[dict] = []
    add = out.append
    add({"entity": "Bab", "id": "bab:ibadat.prayer.sahw", "name_key": "text:bab.sahw"})
    out += texts("bab:ibadat.prayer.sahw", "bab.sahw", "name", "سجود السهو", "Prostration of forgetfulness")

    def var(name, type_, ar, en, role=None, values=None):
        add({"entity": "Variable", "id": f"var:{name}", "name_key": f"text:var.{name}", "type": type_,
             **({"values": values} if values else {}), **({"role": role} if role else {})})
        out.extend(texts(f"var:{name}", f"var.{name}", "name", ar, en))

    var("in_prayer", "bool", "في صلاة", "inside the prayer", role="shart")
    var("forgot", "bool", "عن سهو لا عمد", "by forgetfulness, not intent", role="sabab")
    var("left_wajib", "bool", "ترك واجباً", "omitted an obligatory part", role="sabab")
    var("added_act", "bool", "زاد فعلاً من جنس الصلاة", "added an act of the prayer's kind", role="sabab")
    var("doubt", "bool", "شكّ في العدد", "doubted the count", role="sabab")
    var("dominant", "bool", "له ظنّ غالب", "has a dominant opinion")
    var("remembered_before_rising", "bool", "تذكّر قبل أن يستتم قائماً", "remembered before standing fully")
    var("follower", "bool", "مأموم", "follower of an imam", role="mani")
    var("long_gap", "bool", "طال الفصل بعد السلام", "long gap after the salam", role="mani")
    var("talked", "bool", "تكلّم عامداً لمصلحتها", "spoke deliberately for its benefit", role="mani")

    rats = {}
    for key, ar, en in [("ratio.jabr", "السجود جبرٌ للنقص", "The prostration repairs a deficiency"),
                        ("ratio.targhim", "السجود ترغيمٌ للشيطان في الزيادة", "It spites Satan for an addition"),
                        ("ratio.yaqin", "اليقين لا يزول بالشك", "Certainty is not removed by doubt"),
                        ("ratio.tahammul", "الإمام يتحمّل سهو المأموم", "The imam bears the follower's lapse"),
                        ("ratio.fawat", "فات محلّ التدارك", "The place of rectification has passed")]:
        rats[key] = f"text:{key}"
        out.extend(texts("bab:ibadat.prayer.sahw", key, "rationale", ar, en))

    def masala(mid, variables, title, rows, rationale, otherwise=None):
        full = f"sahw.{mid}"
        add({"entity": "Masala", "id": f"masala:{full}", "bab_id": "bab:ibadat.prayer.sahw",
             "title_key": f"text:{full}.title", "status": "draft", "variables": [f"var:{x}" for x in variables]})
        out.extend(texts(f"masala:{full}", f"{full}.title", "title", *title))
        for madhhab, hukm, cond in rows:
            qid = f"qawl:{full}.{madhhab}"
            add({"entity": "Qawl", "id": qid, "masala_id": f"masala:{full}", "madhhab": madhhab,
                 "rank_in_madhhab": "unknown", "ruling": {"hukm": hukm, "conditions": cond},
                 "rationale_key": rats[rationale], "trust": "R0", "claims": []})
            table_rows = [{"when": cond, "then": hukm, "qawl_id": qid}]
            if otherwise:
                # نقيضٌ مغطّى: بلا وجود السبب لا يثبت السجود — وبلا هذا الصفّ يبقى الجدول صامتاً
                # عن نصف عالمه فلا تصلح «ماذا لو؟» (D-036)
                x, value, then = otherwise
                table_rows.append({"when": {"var": f"var:{x}", "op": "eq", "value": value}, "then": then, "qawl_id": qid})
            add({"entity": "DecisionTable", "masala_id": f"masala:{full}", "source_scope": madhhab,
                 "rows": table_rows, "default": "UNKNOWN"})

    base = [v("in_prayer", "eq", True), v("forgot", "eq", True)]
    left = {"all": base + [v("left_wajib", "eq", True)]}
    masala("left_wajib", ["in_prayer", "forgot", "left_wajib"], ("السجود لترك واجب سهواً", "Prostrating for an omitted obligation"),
           [("hanafi", "WAJIB", left), ("maliki", "MANDUB", left), ("shafii", "MANDUB", left), ("hanbali", "WAJIB", left)],
           "ratio.jabr", otherwise=("left_wajib", False, "MUNTAFI"))
    add_ = {"all": base + [v("added_act", "eq", True)]}
    masala("added_act", ["in_prayer", "forgot", "added_act"], ("السجود لزيادة فعل سهواً", "Prostrating for an added act"),
           [("hanafi", "WAJIB", add_), ("maliki", "MANDUB", add_), ("shafii", "MANDUB", add_), ("hanbali", "WAJIB", add_)],
           "ratio.targhim")
    masala("intentional_addition", ["in_prayer", "forgot", "added_act"], ("الزيادة عمداً", "Deliberate addition"),
           [(m, "BATIL", {"all": [v("in_prayer", "eq", True), v("forgot", "eq", False), v("added_act", "eq", True)]})
            for m in M4], "ratio.fawat")
    d = [v("in_prayer", "eq", True), v("doubt", "eq", True)]
    masala("doubt_count", ["in_prayer", "doubt", "dominant"], ("الشكّ في عدد الركعات: البناء على الأقل", "Doubt in count: build on the lesser"),
           [("hanafi", "MUNTAFI", {"all": d + [v("dominant", "eq", True)]}),
            ("maliki", "THABIT", {"all": d}), ("shafii", "THABIT", {"all": d}),
            ("hanbali", "THABIT", {"all": d + [v("dominant", "eq", False)]})], "ratio.yaqin")
    masala("follower", ["in_prayer", "forgot", "follower"], ("سهو المأموم خلف الإمام", "The follower's own lapse"),
           [(m, "MUNTAFI", {"all": base + [v("follower", "eq", True)]}) for m in M4], "ratio.tahammul")
    r = [v("in_prayer", "eq", True), v("forgot", "eq", True), v("left_wajib", "eq", True)]
    masala("return_tashahhud", ["in_prayer", "forgot", "left_wajib", "remembered_before_rising"],
           ("الرجوع للتشهد الأول قبل الاستتمام", "Returning to the first tashahhud before standing fully"),
           [(m, "WAJIB", {"all": r + [v("remembered_before_rising", "eq", True)]}) for m in M4], "ratio.jabr")
    masala("no_return_after", ["in_prayer", "forgot", "left_wajib", "remembered_before_rising"],
           ("الرجوع بعد الاستتمام قائماً", "Returning after standing fully"),
           [("hanafi", "MAKRUH", {"all": r + [v("remembered_before_rising", "eq", False)]}),
            ("maliki", "MAKRUH", {"all": r + [v("remembered_before_rising", "eq", False)]}),
            ("shafii", "HARAM", {"all": r + [v("remembered_before_rising", "eq", False)]}),
            ("hanbali", "MAKRUH", {"all": r + [v("remembered_before_rising", "eq", False)]})], "ratio.fawat")
    masala("long_gap", ["forgot", "left_wajib", "long_gap"], ("نسيان السجود حتى طال الفصل", "Forgetting it until a long gap"),
           [(m, "MUNTAFI", {"all": [v("forgot", "eq", True), v("left_wajib", "eq", True), v("long_gap", "eq", True)]})
            for m in M4], "ratio.fawat")
    masala("talk_for_prayer", ["in_prayer", "talked"], ("الكلام عمداً لمصلحة الصلاة", "Deliberate speech for the prayer's benefit"),
           [("hanafi", "BATIL", {"all": [v("in_prayer", "eq", True), v("talked", "eq", True)]}),
            ("maliki", "SAHIH", {"all": [v("in_prayer", "eq", True), v("talked", "eq", True)]}),
            ("shafii", "BATIL", {"all": [v("in_prayer", "eq", True), v("talked", "eq", True)]}),
            ("hanbali", "BATIL", {"all": [v("in_prayer", "eq", True), v("talked", "eq", True)]})], "ratio.fawat")
    masala("outside_prayer", ["in_prayer", "forgot"], ("السهو خارج الصلاة", "Forgetfulness outside the prayer"),
           [(m, "MUNTAFI", {"all": [v("in_prayer", "eq", False)]}) for m in M4], "ratio.fawat")

    # سبب خلاف، ودليل واستدلال، وقاعدة بتطبيق واستثناء، ووسم أصولي — لتعمل القوالب كلها
    add({"entity": "Sabab", "id": "sabab:sahw.doubt", "masala_id": "masala:sahw.doubt_count", "type": "taarud_adilla", "claims": []})
    add({"entity": "Dalil", "id": "dalil:hadith.doubt", "kind": "hadith", "ref": "fixture:doubt"})
    out.extend(texts("dalil:hadith.doubt", "wajh.doubt", "wajh", "الأمر بطرح الشك والبناء على ما استيقن",
                     "The command to discard doubt and build on certainty"))
    add({"entity": "Istidlal", "id": "istidlal:sahw.doubt.shafii", "qawl_id": "qawl:sahw.doubt_count.shafii",
         "dalil_id": "dalil:hadith.doubt", "wajh_key": "text:wajh.doubt", "claims": []})
    add({"entity": "Qaida", "id": "qaida:yaqin", "kind": "fiqhiyya", "text_key": "text:ratio.yaqin",
         "exceptions": ["masala:sahw.long_gap"], "claims": []})
    for m in ("masala:sahw.doubt_count", "masala:sahw.outside_prayer"):
        add({"entity": "Edge", "from": m, "to": "qaida:yaqin", "type": "applies_qaida", "claims": []})
    add({"entity": "Claim", "id": "claim:usul.doubt", "kind": "asl_link", "subject_ref": "dalil:hadith.doubt",
         "statement": "amm", "locus_ids": [], "trust": "R0", "status": "active"})
    return out


def main() -> None:
    entities = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entities), encoding="utf-8")
    print(f"✓ {OUT.name}: {len(entities)} كياناً")


if __name__ == "__main__":
    main()
