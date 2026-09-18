"""يولّد موارد نصوص الواجهة L5 (العربية أصل في values، والإنجليزية في values-en) من جدول واحد.

كل مفتاح له لغتان في السطر نفسه، فلا تنسى لغةٌ مفتاحاً (M6.9). تشغيل: python scripts/gen_strings.py
"""
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
S = [
    ("app_name", "FiqhLab", "FiqhLab"),
    ("tagline", "مرجع فقهي مقارن ومختبر تدريب — كل قول بموضعه", "A comparative fiqh reference and training lab — every opinion with its source"),
    ("dev_banner", "حزمة تطوير: محتوى تجريبي غير متحقَّق، لا يُعتمد عليه", "Development pack: unverified sample content, do not rely on it"),
    ("pick_language", "اللغة", "Language"), ("pick_lens", "مستوى العرض", "Depth"),
    ("pick_madhhab", "مذهبك (اختياري)", "Your school (optional)"),
    ("no_madhhab", "بلا تحديد", "None"), ("start", "ابدأ", "Start"),
    ("not_fatwa", "حكاية أقوال للتعلّم، وليست فتوى في واقعة شخصية.", "A report of scholarly opinions for learning — not a fatwa for a personal case."),
    ("lang_ar", "العربية", "العربية"), ("lang_en", "English", "English"),
    ("lens_simple", "ميسَّر", "Simple"), ("lens_student", "طالب", "Student"),
    ("lens_advanced", "متقدم", "Advanced"), ("lens_expert", "متخصص", "Expert"),
    ("lens_desc_simple", "الحكم بلغة واضحة، والخلاف مختصراً", "The ruling in plain words, disagreement in brief"),
    ("lens_desc_student", "الأقوال وسبب الخلاف والعلّة", "Opinions, cause of disagreement, rationale"),
    ("lens_desc_advanced", "مع رتب الأقوال والمقارنة الجدولية", "Plus opinion ranks and a comparison table"),
    ("lens_desc_expert", "مع كل المواضع والمقتطفات", "Plus every source location and excerpt"),
    ("tab_reference", "المرجع", "Reference"), ("tab_lab", "المختبر", "Lab"),
    ("tab_level", "مستواي", "My level"), ("tab_settings", "الإعدادات", "Settings"),
    ("search_hint", "ابحث: مسألة، مصطلح، باب…", "Search: case, term, chapter…"), ("no_results", "لا نتائج", "No results"),
    ("back", "رجوع", "Back"), ("summary", "الخلاصة", "Summary"),
    ("your_madhhab", "بحسب مذهبك (%1$s): %2$s", "According to your school (%1$s): %2$s"),
    ("all_entered", "الأقوال المدخلة كلها: %1$s", "All entered opinions: %1$s"),
    ("khilaf", "في المسألة خلاف:", "The question is disputed:"),
    ("opinions", "الأقوال", "Opinions"), ("rationale", "العلّة: %1$s", "Rationale: %1$s"),
    ("sabab", "سبب الخلاف: %1$s", "Cause of disagreement: %1$s"),
    ("compare", "المقارنة", "Comparison"), ("loci", "المواضع والمقتطفات", "Sources and excerpts"),
    ("show_deeper", "أرني أعمق", "Show me deeper"), ("pro_only", "متاح في Pro", "Available in Pro"),
    ("practice_this", "تمرّن على هذه المسألة", "Practise this case"),
    ("report_error", "أبلغ عن خطأ في النسبة", "Report an attribution error"), ("report_hint", "ما الخطأ؟", "What is wrong?"),
    ("save", "حفظ", "Save"), ("cancel", "إلغاء", "Cancel"),
    ("detailed_map", "الخريطة التفصيلية", "Detailed map"),
    ("backup", "النسخ الاحتياطي", "Backup"), ("export_backup", "صدّر تقدّمك", "Export your progress"),
    ("paste_backup", "الصق نسخة احتياطية", "Paste a backup"), ("restore_backup", "استرجع", "Restore"),
    ("restored_ok", "استُرجع التقدّم", "Progress restored"), ("restored_bad", "نسخة غير صالحة", "Invalid backup"),
    ("about", "عن التطبيق", "About"), ("plan_label", "الخطة: %1$s", "Plan: %1$s"),
    ("plan_free", "مجانية", "Free"), ("plan_pro", "Pro", "Pro"),
    ("pack_label", "الحزمة: %1$s (إصدار %2$d)", "Pack: %1$s (version %2$d)"),
    ("reports_label", "بلاغات محفوظة: %1$d", "Saved reports: %1$d"),
    ("daily_quota", "تمارين اليوم: %1$d من %2$d", "Today’s exercises: %1$d of %2$d"),
    ("start_session", "ابدأ جلسة", "Start a session"), ("practice_mistakes", "تمرّن على خطئك", "Practise your mistakes"),
    ("no_exercises", "لا تمارين متاحة هنا بعد", "No exercises available here yet"),
    ("session_done", "أحسنت، انتهت الجلسة", "Well done, session complete"),
    ("quota_reached", "بلغت حدّ تمارين اليوم المجانية", "You reached today’s free exercise limit"),
    ("check", "تحقّق", "Check"), ("correct", "صحيح", "Correct"), ("incorrect", "غير صحيح", "Not correct"),
    ("right_answer", "الجواب: %1$s", "Answer: %1$s"),
    ("open_masala", "افتح المسألة في المرجع", "Open the case in the reference"), ("next", "التالي", "Next"),
    ("yes", "نعم", "yes"), ("no", "لا", "no"),
    ("w_and", "و", "and"), ("w_or", "أو", "or"), ("w_not", "ليس", "not"),
    ("when_cond", "بشرط: %1$s", "provided: %1$s"),
    ("khilaf_note", "ولكلّ قول شروطه؛ افتح عدسة «طالب» لتراها.", "Each opinion has its own conditions; open the Student lens to see them."),
    ("q_facts", "أيّ هذه الوقائع مؤثرة في الحكم عند %1$s؟", "Which of these facts affect the ruling for the %1$s?"),
    ("q_role", "ما دور «%1$s» في الحكم؟", "What role does “%1$s” play in the ruling?"),
    ("q_hukm", "ما الحكم عند %1$s في هذه الواقعة؟", "What is the ruling for the %1$s in this case?"),
    ("q_illa", "ما علّة قول %1$s؟", "What is the rationale of the %1$s?"),
    ("q_what_if", "لو صار «%1$s»: %2$s، فما الحكم عند %3$s؟", "If “%1$s” became %2$s, what would the %3$s rule?"),
    ("q_order", "رتّب سلسلة الاستدلال من الدليل إلى القول", "Order the reasoning chain from evidence to opinion"),
    ("q_sabab", "ما نوع سبب الخلاف في هذه المسألة؟", "What type of cause underlies this disagreement?"),
    ("q_attribution", "من قال: %1$s؟", "Who held: %1$s?"),
    ("q_qaida", "أيّ هذه المسائل مستثناة من القاعدة: %1$s؟", "Which of these cases are exceptions to the maxim: %1$s?"),
    ("q_usul", "ما وصف هذا الدليل أصولياً؟", "How is this evidence classified in usul?"),
    ("q_steps", "حلّ المسألة خطوة خطوة", "Solve the case step by step"),
    ("kind_facts", "الوقائع المؤثرة", "Relevant facts"), ("kind_shart_mani_sabab", "شرط أم مانع أم سبب", "Condition, impediment or cause"),
    ("kind_hukm_on_matn", "الحكم", "Ruling"), ("kind_illa", "العلّة", "Rationale"), ("kind_what_if", "ماذا لو؟", "What if?"),
    ("kind_istidlal_order", "سلسلة الاستدلال", "Reasoning chain"), ("kind_sabab_type", "سبب الخلاف", "Cause of disagreement"),
    ("kind_attribution", "النسبة", "Attribution"), ("kind_qaida_apply", "القاعدة واستثناؤها", "Maxim and exceptions"),
    ("kind_usul_tagging", "الوسم الأصولي", "Usul tagging"), ("kind_stepwise", "الحل بالخطوات", "Step-by-step"),
    ("role_shart", "شرط", "condition"), ("role_mani", "مانع", "impediment"), ("role_sabab", "سبب", "cause"),
    ("trust_R0", "غير متحقَّق", "Unverified"), ("trust_R1", "محكيّ عن مصدر واحد", "Reported by one source"),
    ("trust_R2", "متعاضد من مصدرين", "Corroborated by two sources"), ("trust_R3", "منصوص في المذهب", "Stated in the school"),
    ("trust_R3_plus", "مُرجَّح في المذهب", "Preferred in the school"), ("trust_R4", "مراجَع", "Reviewed"),
    ("rank_unknown", "رتبة غير منصوصة", "rank not stated"), ("rank_riwaya", "رواية", "narration"), ("rank_wajh", "وجه", "aspect"),
    ("rank_qawl", "قول", "opinion"), ("rank_mashhur", "المشهور", "well-known"), ("rank_mutamad", "المعتمد", "relied-upon"),
    ("sabab_thubut_khabar", "ثبوت الخبر", "authenticity of a report"), ("sabab_umum_khusus", "العموم والخصوص", "general vs. specific"),
    ("sabab_itlaq_taqyid", "الإطلاق والتقييد", "absolute vs. qualified"),
    ("sabab_taarud_qiyas_khabar", "تعارض القياس والخبر", "analogy vs. report"),
    ("sabab_ishtirak_lafzi", "الاشتراك اللفظي", "polysemy"), ("sabab_mafhum", "المفهوم", "implied meaning"),
    ("sabab_haqiqa_majaz", "الحقيقة والمجاز", "literal vs. figurative"), ("sabab_naskh", "النسخ", "abrogation"),
    ("sabab_taarud_adilla", "تعارض الأدلة", "conflicting evidence"), ("sabab_other", "غير ذلك", "other"),
    ("usul_amm", "عام", "general"), ("usul_khass", "خاص", "specific"), ("usul_mutlaq", "مطلق", "absolute"),
    ("usul_muqayyad", "مقيّد", "qualified"), ("usul_mujmal", "مجمل", "ambiguous"), ("usul_mubayyan", "مبيَّن", "clarified"),
    ("usul_nass", "نص", "explicit text"), ("usul_zahir", "ظاهر", "apparent"), ("usul_mafhum", "مفهوم", "implied"),
    ("err_missed_fact", "أغفلتَ واقعة مؤثرة", "You missed a relevant fact"),
    ("err_extra_fact", "أدخلتَ واقعة غير مؤثرة", "You included an irrelevant fact"),
    ("err_shart_mani_confusion", "خلطتَ بين فوات الشرط ووجود المانع", "You confused a missing condition with an impediment"),
    ("err_wrong_role", "أخطأتَ دور الواقعة", "Wrong role for the fact"), ("err_wrong_hukm", "أخطأتَ الحكم", "Wrong ruling"),
    ("err_mixed_scopes", "جوابك حكمُ مذهب آخر: خلطتَ بين المذهبين", "Your answer is another school’s ruling: you mixed schools"),
    ("err_right_hukm_wrong_illa", "أخطأتَ العلّة", "Wrong rationale"),
    ("err_ignored_change", "تجاهلتَ أثر التغيير", "You ignored the effect of the change"),
    ("err_wrong_sabab", "أخطأتَ نوع سبب الخلاف", "Wrong cause of disagreement"),
    ("err_wrong_madhhab", "نسبتَ القول إلى غير مذهبه", "Opinion attributed to the wrong school"),
    ("err_qaida_overgeneralized", "عمّمتَ القاعدة في موضع استثنائها", "You applied the maxim where it has an exception"),
    ("err_qaida_false_exception", "استثنيتَ ما ليس مستثنى", "You excluded a case that is not an exception"),
    ("err_wrong_usul_tag", "أخطأتَ الوسم الأصولي", "Wrong usul tag"), ("err_wrong_order", "ترتيب غير صحيح", "Wrong order"),
]


def write(folder: str, col: int) -> None:
    rows = "\n".join(f'    <string name="{k}">{escape(v[col]).replace(chr(39), chr(92) + chr(39))}</string>'
                     for k, *v in S)
    out = ROOT / "app/src/main/res" / folder / "strings.xml"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text('<?xml version="1.0" encoding="utf-8"?>\n'
                   "<!-- مولَّد من scripts/gen_strings.py — لا يُعدَّل يدوياً. L5: العربية أصل (D-008). -->\n"
                   f"<resources>\n{rows}\n</resources>\n", encoding="utf-8")


if __name__ == "__main__":
    assert len({k for k, *_ in S}) == len(S), "مفتاح مكرر"
    write("values", 0)
    write("values-en", 1)
    print(f"✓ {len(S)} نصاً × لغتين")
