"""ما يمنع **أوّلَ حزمةٍ مشحونة** — جرداً مقيساً من البناء نفسِه لا من مستند.

**لماذا:** كان الجوابُ عن «ما الذي ينقصنا؟» يُجمَع من قراءة وثائقَ تتقادم. وهذه الأداةُ تسأل
البناءَ نفسَه: تُحمّل مدوّنةَ الباب، وتُشغّل حرّاسَه كلَّها، وتقول **بالأرقام** ما يمنع — فإن
لم يمنع شيءٌ قالت ذلك، وكان بناءُ الحزمة هو الخطوةَ التالية بلا تردّد.

⛔ **ولا تُصلح شيئاً ولا تتجاوز حارساً:** تُخبر فقط. والإصلاحُ بخطواته المعروفة.

تشغيل: python -m fiqhlab_factory.ready [<pack>]
"""
from __future__ import annotations

import sys

from .claims import ROOT


def blockers(pack: str = "faraid") -> dict:
    from .edges import guard as edges_guard
    from .pack import add_computed_edges, audit_gate, drop_refuted, enum_value_texts, pack_corpus, table_guard
    from .review import DISPUTE, QUEUE, _rows
    from .trust import guard as trust_guard

    c = pack_corpus(pack)
    out: dict[str, object] = {"pack": pack, "corpus_errors": len(c.errors)}
    # كما يفعل البناء: القولُ المردودةُ دعاواه كلُّها لا يُشحن فلا يُعدّ مانعاً
    out["refuted"] = drop_refuted(c)
    qawls = c.of("Qawl")
    r0 = [q["id"] for q in qawls if q.get("trust") == "R0"]
    add_computed_edges(c)
    out["qawls"] = len(qawls)
    out["r0"] = len(r0)
    out["trust_guard"] = len(trust_guard(c))
    out["enum_values"] = len(enum_value_texts(c))
    out["edges_guard"] = len(edges_guard(c))
    out["tables"] = len(table_guard(c))
    out["audit_gate"] = audit_gate(pack, c)
    # تقدّمُ التعداد الشامل (D-141) على ما يُشحن اليوم — للعرض؛ وحكمُه داخلٌ في `audit_gate` نفسِه
    from .audit import census_status
    from .pack import shippable_claims
    out["census"] = census_status(pack, [q["id"] for q in shippable_claims(pack, c)], corpus=c)
    # D-266: إفصاحُ عائلة المستخرج (فارغٌ لكلّ حزمةٍ بلا الوسم، فلا يتغيّر تقريرُها)
    from .pack import family_disclosure
    if fam := family_disclosure(pack, c):
        out["family"] = fam
    out["queue_disputed"] = sum(1 for r in _rows(QUEUE)
                                if r.get("why") == DISPUTE and r.get("qawl", "").startswith(f"qawl:{pack}."))
    reasons = []
    if c.errors:
        reasons.append(f"المدوّنة معطوبة ({len(c.errors)} خطأً)")
    if r0:
        reasons.append(f"{len(r0)} قولاً في رتبة R0 لا تُشحن — يرفعها التحكيم "
                       f"(في الطابور {out['queue_disputed']} بنداً)")
    for name, key in (("حرّاس الثقة", "trust_guard"), ("نصوص القيم (INV-11)", "enum_values"),
                      ("حرّاس الحوافّ", "edges_guard"), ("جداول القرار", "tables")):
        if out[key]:
            reasons.append(f"{name}: {out[key]} خطأً")
    # ⛔ قولٌ مقبولٌ كشف مسحٌ خطأه وأُعيد إلى recast (‏`recast requeue`) ولم يُحسم: باقٍ برتبته حتى يُحكَّم
    #    بديلُه، فلا تُشحن حزمةٌ فيها ما ثبت خطؤه
    from .recast import held
    out["held"] = len(held(pack))
    if out["held"]:
        reasons.append(f"{out['held']} قولاً مقبولاً كشف المسحُ خطأه ينتظر بديلاً محكَّماً أو إسقاطاً (‏`recast`)")
    # ⛔ ومسألةٌ فقدت معسكراً فبقي فيها حكمٌ واحد مع شذوذٍ أو إجماعٍ ساقطٍ أو مذهبٍ غائب (D-130 §٤) — كما في البناء
    from .camps import guard as camp_guard
    out["camp_guard"] = len(camp_guard(c, _rows(QUEUE)))
    if out["camp_guard"]:
        reasons.append(f"{out['camp_guard']} مسألةً فقدت معسكراً فيوهم باقيها الاتفاق — تُحجب أو تُدمج (‏`camps`)")
    from .lint_claims import guard as holder_guard
    from .lint_claims import hukm_class_guard
    out["hukm_class_guard"] = len(hukm_class_guard(c))
    if out["hukm_class_guard"]:
        reasons.append(f"{out['hukm_class_guard']} قولاً رمزُه من غير صنف سؤاله — يُعاد ترميزه أو تُعاد صياغة السؤال (‏`curate` · D-137)")
    from .lint_claims import hal_polarity_guard
    out["hal_polarity_guard"] = len(hal_polarity_guard(c))
    if out["hal_polarity_guard"]:
        reasons.append(f"{out['hal_polarity_guard']} قولاً يُعرض جوابُه عن سؤال «هل» مقلوباً أو بلا معنى — تُعاد صياغةُ السؤال أو تُحجب المسألة (‏`curate` · D-224)")
    from .lint_claims import scope_overreach_guard
    out["scope_overreach_guard"] = len(scope_overreach_guard(c))
    if out["scope_overreach_guard"]:
        reasons.append(f"{out['scope_overreach_guard']} قولاً نسبتُه أو حكمُه أوسعُ من لفظ مقتطفه — يُعاد إلى recast أو تُحجب المسألة (‏`recast requeue` · `curate` · D-230)")
    from .lint_claims import condition_values_guard
    out["condition_values_guard"] = len(condition_values_guard(c))
    if out["condition_values_guard"]:
        reasons.append(f"{out['condition_values_guard']} قولاً قيدُه يقرأ قيمةً ليست من قيم متغيّره فلا يصدق أبداً — تُحجب المسألة حتى يُعاد ترميزُها (‏`curate hold` · D-238)")
    from .lint_claims import compound_questions_guard
    out["compound_guard"] = len(compound_questions_guard(c))
    if out["compound_guard"]:
        reasons.append(f"{out['compound_guard']} مسألةً سؤالُها مركّبٌ أو سؤالُ قيمةٍ برمزٍ ثنائيّ — تُعاد صياغتُه أو تُحجب (‏`curate` · D-141)")
    from .lint_claims import split_rulings_guard
    out["split_guard"] = len(split_rulings_guard(c))
    if out["split_guard"]:
        reasons.append(f"{out['split_guard']} قولاً حكمُه مفصَّلٌ في النصّ ومرمَّزٌ بلا قيد — يُعاد صوغه أو يُسقط (‏`recast` · D-139)")
    out["holder_guard"] = len(holder_guard(c))
    if out["holder_guard"]:
        reasons.append(f"{out['holder_guard']} قولاً قائلُه أو مقتطفُه لا تُثبته صفحتُه — يُعاد إلى الطابور (‏`lint_claims` · D-134)")
    reasons += list(out["audit_gate"])
    # ⛔ وكلُّ حارسٍ آخرَ يمنع البناءَ يُعدّ هنا — من مصدره الواحد (‏`pack.release_checks`) لا من نسخةٍ باليد:
    #    كانت هذه القائمةُ تنقص حارسَ سؤال القيمة فقال الجردُ «لا مانع» وردّ البناءُ b62 (D-142).
    #    ما عُرض فوقُ باسمه لا يُكرَّر، وما لا اسمَ له يُعرض بمفتاحه — فلا يُسكت عن جديدٍ أبداً.
    from .pack import RELEASE_CHECK_NAMES, release_checks
    shown = {"trust", "enum_values", "edges", "tables", "r0", "audit_gate", "recast_held", "camps",
             "holder", "hukm_class", "hal_polarity", "scope_overreach", "condition_values", "split", "compound"}
    from .quran_guard import apply as quran_apply, guard as quran_guard
    checks = release_checks(pack, c)
    quran_apply(c)
    checks["quran"] = quran_guard(c)   # INV-14: آخرُ ما يفحصه البناء
    out["release_checks"] = {k: len(v) for k, v in checks.items()}
    for k, errs in checks.items():
        if errs and k not in shown:
            reasons.append(f"{RELEASE_CHECK_NAMES.get(k, k)}: {len(errs)} — أوّلُها: {errs[0]}")
    # جسرُ الخلاف (MW.0 · A8): **تقريرٌ لا مانع** ما دامت شاشةُ الحلّال في `dev` (D-041)؛ وسلامةُ الربط
    # نفسِه تمنع من `release_checks` أعلاه (‏`faraid_khilaf_coverage`)
    if pack == "faraid":
        from .faraid_khilaf import check as khilaf_check, load_map, solver_codes
        rows, _ = load_map()
        k = khilaf_check(rows, c, solver_codes())
        out["khilaf_coverage"] = k["stats"] | {"missing_rows": len(k["missing_rows"]), "dropped": len(k["dropped"]),
                                               "tool": "faraid_khilaf"}
    elif pack == "zakat":
        # جسرُ أوجه الزكاة (D-226): تقريرٌ هنا كذلك — والمحرّكُ يحجب بنفسه ما لم يُربط (D-199)
        from .faraid_khilaf import load_map
        from .zakat_khilaf import MAP as ZAKAT_MAP, check as zakat_check
        rows, _ = load_map(ZAKAT_MAP)
        k = zakat_check(rows, c)
        out["khilaf_coverage"] = k["stats"] | {"missing_rows": len(k["missing_rows"]), "dropped": len(k["dropped"]),
                                               "tool": "zakat_khilaf"}
    out["reasons"] = reasons
    out["ready"] = not reasons
    return out


def report(pack: str = "faraid") -> dict:
    r = blockers(pack)
    print(f"— ما يمنع حزمةَ «{pack}» (مقيساً من البناء) —")
    # الحيّةُ وحدها (بعد إسقاط المقاعَدة كما يفعل البناء)؛ و`phase_report` يعدّ المدوّنةَ كلَّها بالمقاعَدة منها
    print(f"  أقوالٌ حيّة: {r['qawls']} (سوى {r['refuted']} مقاعَدة) · منها R0: {r['r0']}"
          f" · طابورٌ يحسمه التحكيم: {r['queue_disputed']}")
    print(f"  حرّاس: ثقةٌ {r['trust_guard']} · قيمٌ {r['enum_values']} · حوافُّ {r['edges_guard']}"
          f" · مدوّنةٌ {r['corpus_errors']}")
    if fam := r.get("family"):
        print(f"  ⚠️ عائلةُ المستخرج {'·'.join(fam['extractor_families'])} في {fam['same_family_claims']} دعوى — "
              f"same_family_as_arbiter: {str(fam['same_family_as_arbiter']).lower()} · لا فوق R1 · لجنةٌ ثلاثيّة · "
              "والشحنُ بتعدادٍ شاملٍ مكتمل وحده (D-266)")
    cs = r["census"]
    if cs["exists"]:
        print(f"  التعدادُ الشامل (D-141): محكوم {cs['judged']} · موثوق {cs['trusted']} (صحيح {cs['correct']}) · "
              f"خطأ {cs['wrong']} · مشتبه {cs['unclear']} · بلا حكمٍ موثوق {cs['unjudged']} من {cs['population']}"
              f" · دفعاتٌ مفتوحة {cs['open_batches']} · دفعاتٌ مرّت مزوّرتُها {cs['missed_batches']}"
              + (f" · أحكامٌ مطروحة {cs['withdrawn']} (منها wrong {cs['withdrawn_wrong']})" if cs["withdrawn"] else "")
              + (" — ✅ مكتمل" if cs["complete"] else ""))
        if cs.get("text_evidence"):
            # D-274: أحكامٌ على نصّ دلائل للطبعة المطابقة لا على صورة الورقة (ملحق P-018 (ب)) — تُعلَن على حدة
            print(f"  ⚠️ منها {cs['text_evidence']} حكماً «صحيح» على نصّ دلائل للطبعة المطابقة لا على الصورة "
                  "(evidence: dalail:…، ملحق P-018 (ب) · D-274)")
            from .dalail_store import books, numbering_gap
            for b in books():
                if b.get("pack") == pack and (gap := numbering_gap(b)):
                    print(f"  ⚠️ ترقيمُ {b['key']}: {gap}")
    else:
        print(f"  التعدادُ الشامل (D-141): لم يُبدأ — python -m fiqhlab_factory.audit_visual census {pack}")
    if k := r.get("khilaf_coverage"):
        print(f"  جسرُ الخلاف (MW.0 · تقريرٌ لا مانع حتى MW.7): (رمز × مذهب) مربوط {k['pairs_linked']} من {k['pairs']}"
              f" في الحزمة ({k['pairs_linked_corpus']} في المدوّنة) · رموزٌ بلا صفّ {k['missing_rows']}"
              f" — التفصيل: python -m fiqhlab_factory.{k.get('tool', 'faraid_khilaf')}")
    if r["ready"]:
        print("  ✅ **لا مانع** — ابنِ الحزمة: python -m fiqhlab_factory.pack " + pack)
    else:
        for x in r["reasons"]:
            print(f"  ⛔ {x}")
    return r


def main(argv: list[str]) -> int:
    report(argv[0] if argv else "faraid")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
