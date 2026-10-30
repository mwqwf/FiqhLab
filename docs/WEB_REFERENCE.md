# ☁️ المرجع الساكن على الويب وصفحتا MC.8 — أمر التشغيل

> **الحالة (2026-09-29):** المولّد مبنيٌّ ومختبَر، **ولم يُنشر شيء.** نشرُ المرجع قرارُ M8 (P-010)،
> ونشرُ صفحتي MC.8 لا يقع قبل حزمةٍ اجتازت MC.7 (D-046). وكلاهما يعمل في حاوية الجلسة بلا شبكةٍ ولا نموذج.

## ١. المرجع الساكن من حزمةٍ مبنيّة (P-010)
```bash
cd factory
python -m fiqhlab_factory.pack faraid                                   # حزمةٌ حقيقية (تمرّ ببوّابة التدقيق)
python -m fiqhlab_factory.web_reference build ../packs/faraid /tmp/fiqhlab-web

# معاينةٌ داخلية من مسائل R2+ (حزمة dev) — لافتة «معاينة داخلية» + noindex على كل صفحة:
python -m fiqhlab_factory.pack preview faraid
python -m fiqhlab_factory.web_reference build ../packs/faraid_preview /tmp/fiqhlab-web --allow-dev
```
- **المُدخَل:** مخرجُ `pack.py` وحده (`manifest.json` + `graph.jsonl`)، ويُرفض إن لم تطابق بصمةُ الرسم البيان.
- **المُخرَج:** `index.html` (فهرس المسائل بأبوابها) و`masala/<معرّف>.html` بالعربية RTL، ونظيرُهما تحت `en/` بالإنجليزية LTR.
  كل صفحة مسألة: السؤال · الأقوال بمذهبها وصاحبها وحكمها وشرطها · شارة الرتبة · صيغة الحكاية (INV-03) ·
  المقتطف الحرفيّ بموضعه وطبعته · الدليل كما ساقه المؤلف (آيةً أو حديثاً) بموضعه · سبب الخلاف إن كانت دعاواه متحقَّقة · المسائل المشابهة.
  وكلُّ صفحةٍ بلا JavaScript وبلا موردٍ خارجيّ (الأنماط مضمّنة)، والمخرجُ حتميٌّ بايتاً.
- **المجلد:** يُكتب فيه شاهدٌ `.fiqhlab-web-reference`؛ ولا يمسح المولّدُ إلا مجلداً فيه شاهدُه أو فارغاً.

### قواعد الثقة — حرّاسٌ في المولّد لا وعودٌ في الوثيقة
| القاعدة | ما يفعله المولّد | اختبارُها |
|---|---|---|
| R0 لا يُعرض | يُسقط كلَّ قولٍ رتبتُه خارج R1…R4 | `test_r0_opinion_is_never_rendered` |
| لا دعوى بلا موضع (INV-01) | قولٌ بلا موضعٍ من دعوى نشطة لا يُعرض | `test_opinion_without_locus_is_not_rendered` |
| INV-09 | لا مقتطفَ من مصدرٍ ليس `shippable_text`، ولو بقي في الحزمة | `test_excerpt_of_non_shippable_source_is_withheld` |
| الشارات بمسمّيات TRUST_MODEL | من جدول الواجهة `scripts/gen_strings.py` نفسه | `test_badges_use_trust_model_names_and_inv03_wording` |
| «لسنا جهة إفتاء» + الوسم الصادق | على كل صفحة، و`audit: machine` ⇒ «دُقّق آلياً ولم يراجعه بشر» | `test_not_fatwa_and_honest_audit_tag_on_every_page` |
| حزمة dev | تُرفض إلا بـ`--allow-dev`، ثم لافتةٌ على كل صفحة | `test_dev_pack_refused_without_explicit_flag` · `test_preview_banner_and_noindex_on_every_page` |
| حزمةٌ غير مدقَّقة | حزمةٌ غير dev بلا `audit: machine` أو `human` تُرفض | `test_non_dev_pack_without_passed_audit_refused` |
| الروابط | يفحص المولّد مخرجه ويفشل عند أي رابطٍ مكسور أو `<script>` أو موردٍ خارجيّ | `test_internal_links_resolve_and_no_js_or_external_resources` |
| INV-14 (D-265) | كلُّ حقلٍ يُعرض من الحزمة (المقتطف وعناوينُ مساره وأجسامُ النصوص) يُفحص بـ`quran_guard.check_value` على المرجع المثبَّت البصمة: ﴿…﴾ يساوي آيتَه حرفاً وإحالةً، ولا لفظَ قرآنيٌّ خارج العلامات — وإلا رُفض التوليدُ كلُّه **قبل كتابة ملفّ**؛ والآيةُ ملفوفةٌ في `span.ayah` | `test_ayah_is_rendered_from_pinned_reference_and_marked` · `test_tampered_ayah_refuses_the_whole_build_before_writing` · `test_unmarked_quranic_wording_is_refused` |
| INV-02 (D-265) | لا يُعرض من نصوص الحزمة إلا العنوانُ والسؤالُ والاسمُ ومتنُ الدليل (`TEXT_KINDS`)؛ والشروحُ المولَّدة `explain_*` لا تُعرض ولو وُسم بها نصٌّ آخر | `test_generated_explanation_text_is_never_rendered` |
| الأدلّة (D-265) | مرآةُ `citedAdilla` في التطبيق: «الدليل كما ساقه المؤلف» لكلّ استدلالٍ له دعوى نشطةٌ وافق عليها محقّقٌ صراحةً بموضعٍ قائم، ومعه موضعُه ومقتطفُه | `test_faraid_pack_cites_verified_adilla_like_the_app` |
| الحزم الحقيقية (D-265) | الفرائض والزكاة المودعتان تُولَّدان كاملتين، والصلاة (لم تجتز التدقيق) معاينةً داخليةً وحدها | `RealPacksTest` |

**القياس (2026-10-30، D-265):** الفرائض 202 مسألة · 546 قولاً · 406 صفحة · 29 دليلاً · 50 مقطعاً قرآنياً من المرجع ·
الزكاة 48 · 131 · 98 صفحة · الصلاة (dev) 264 · 727 · 530 صفحة · 21 دليلاً · 30 مقطعاً؛ وتوليدُ الفرائض نحو ثانيتين (منها ≈0.7 ث لتحميل المرجع القرآنيّ)
بلا مكتبةٍ خارج Python القياسية. معاينةُ الصلاة الداخلية:
```bash
python -c "from fiqhlab_factory.pack import build, pack_corpus; from pathlib import Path; build('salah', pack_corpus('salah'), Path('/tmp/salah-dev'), dev=True)"
python -m fiqhlab_factory.web_reference build /tmp/salah-dev /tmp/fiqhlab-web-salah --allow-dev
```

النصوصُ الخاصة بالويب في `site/strings.json` (عربيّ وإنجليزيّ لكل مفتاح)، وما يشترك مع التطبيق يُقرأ من `gen_strings.py` (INV-11).

## ٢. صفحتا MC.8: الهبوط والخصوصية
```bash
cd factory
python -m fiqhlab_factory.web_reference pages              # يكتب site/index.html وsite/privacy.html
python -m fiqhlab_factory.web_reference pages --release    # يرفض ما دام في site/site.json حقلٌ فارغ
```
- `site/index.html` من `docs/LANDING_COPY.md`، و`site/privacy.html` من `docs/PRIVACY_POLICY.md` — **ما بين علامتي
  `<!-- publish:ar|en -->` و`<!-- /publish -->` وحده**، فلا تتسرّب الملاحظاتُ الداخلية. ⛔ لا يُعدَّل ملفّا `site/*.html` باليد:
  `test_committed_site_pages_are_fresh` يُسقط الفحص إن تقادما عن مصدرهما.
- **الرابط الواحد:** `site/site.json` → `base_url` + `privacy.html` = `https://mwqwf.github.io/fiqhlab-packs/privacy.html`،
  وهو نفسه `PRIVACY_URL` في `ProScreen.kt` وفي `docs/STORE_LISTING.md` (`test_privacy_url_is_one_convention_everywhere`).
- **ما يلزم قبل النشر:** `developer_name` (الاسم كما في حساب مطوّر Play) و`contact_email` في `site/site.json`؛ وحتى يُملآ
  تبقى الصفحتان **مسوّدةً بلافتةٍ ظاهرة و`noindex`**، و`--release` يرفض.
- **النشر (MC.8، لاحقاً):** يُنسخ `site/index.html` و`site/privacy.html` وحدهما إلى جذر فرع Pages في `mwqwf/fiqhlab-packs`. ⛔ لا
  يُنشأ المستودع ولا يُرفع شيءٌ قبل حزمةٍ مدقَّقة، وإنشاءُ مستودعٍ عامّ فعلٌ ظاهرٌ للناس يُسمّى في التقرير.
