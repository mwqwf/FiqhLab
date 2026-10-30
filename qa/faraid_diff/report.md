# تقرير المقارنة التفاضلية للمواريث (MW.4)

> مولَّدٌ آلياً بـ`python -m fiqhlab_factory.faraid_diff compare` (يُشغَّل في `scripts/check.sh`). لا يُحرَّر باليد.

- المسائل: **10214** (10000 مولَّدة بالبذرة 20261001 + المجموعة الذهبية غيرُ مجهولة الحال)
- الأزواج المقارنة (مسألة × مذهب، والمذاهب: بلا مذهب + الأربعة): **49874**
- المستثناة (خارج نطاق المرجع: توريث ذوي الأرحام): 1196
- الاتفاق التامّ: **49858**
- فروقٌ معلَّلة: **16** · فروقٌ غيرُ معلَّلة: **0**

## MALIKIYYA_MAA_AKHAWAT — 16 زوجاً · الخطأ في: Kotlin (مرجَّحٌ بالعلّة؛ ⏳ يُحسم بموضعٍ من الخرشي/الدردير SRC-007 قبل الإصلاح)

زوجٌ وأمٌّ (أو جدّة) وجدٌّ وولدا أمٍّ فأكثر وإخوةٌ عصبةٌ **فيهم أخت**: أختٌ مع أخيها (شقيقين أو لأب)، أو أختٌ لأبٍ مع الشقيق. الحلّال (`Faraid.kt`، شرط `malikiyya`) يشترط `n(FULL_SISTER) + n(PAT_SISTER) == 0` فيرجع إلى قول زيد (للجدّ السدس، وللإخوة السدس)؛ والمرجعُ يطبّق المالكيّة (للجدّ الثلث، ويسقط الإخوة). **علّةُ مالكٍ** كما في شرح الحلّال نفسه: «لولا الجدُّ لأخذ ولدُ الأم الثلث ولم يبقَ للإخوة شيء، فالجدُّ حجبهم فأخذ ما كان لهم» — وهي قائمةٌ بعينها هنا: الأختُ مع أخيها عصبةٌ بالغير لا فرضَ لها، والأختُ لأبٍ محجوبةٌ بالشقيق، فلولا الجدُّ لم يرثوا شيئاً (1/2 + 1/6 + 1/3 = 1). أمّا الشقيقةُ مع الأخ لأب فلها النصفُ فرضاً لولا الجدّ (تعول)، فليست مالكيّةً — وفيها يتّفق التنفيذان. فالمرجَّح أنّ شرط الحلّال أضيقُ من العلّة، لكنّ نصَّ «الإخوة لأب» في المختصر يُذكر بالذكور، فلا يُصلَح الحلّال قبل موضعٍ صريحٍ من شروح خليل (الخرشي SRC-007 أو الدردير والدسوقي) في المالكيّة مع الأخوات.

- `d00048` {"GRANDFATHER": 1, "HUSBAND": 1, "MAT_SIBLING": 2, "MOTHER": 1, "PAT_BROTHER": 1, "PAT_SISTER": 2} · MALIKI: share:GRANDFATHER Kotlin=1/6 المرجع=1/3؛ share:PAT_BROTHER Kotlin=1/12 المرجع=0؛ share:PAT_SISTER Kotlin=1/24 المرجع=0؛ khilaf Kotlin=['khilaf:jadd_muqasama'] المرجع=['khilaf:jadd_muqasama', 'khilaf:malikiyya']
- `d00214` {"FULL_BROTHER": 1, "FULL_SISTER": 3, "GRANDFATHER": 1, "HUSBAND": 1, "MAT_SIBLING": 2, "MOTHER": 1} · MALIKI: share:FULL_BROTHER Kotlin=1/15 المرجع=0؛ share:FULL_SISTER Kotlin=1/30 المرجع=0؛ share:GRANDFATHER Kotlin=1/6 المرجع=1/3؛ khilaf Kotlin=['khilaf:jadd_muqasama'] المرجع=['khilaf:jadd_muqasama', 'khilaf:malikiyya']
- `d00229` {"FULL_BROTHER": 1, "GRANDFATHER": 1, "HUSBAND": 1, "MAT_SIBLING": 2, "MOTHER": 1, "PAT_SISTER": 4} · MALIKI: share:FULL_BROTHER Kotlin=1/6 المرجع=0؛ share:GRANDFATHER Kotlin=1/6 المرجع=1/3؛ khilaf Kotlin=['khilaf:jadd_muqasama', 'khilaf:muadda'] المرجع=['khilaf:jadd_muqasama', 'khilaf:malikiyya']
- `d01139` {"FULL_BROTHER": 3, "FULL_SISTER": 1, "GRANDFATHER": 1, "HUSBAND": 1, "MAT_SIBLING": 2, "MOTHER": 1} · MALIKI: share:FULL_BROTHER Kotlin=1/21 المرجع=0؛ share:FULL_SISTER Kotlin=1/42 المرجع=0؛ share:GRANDFATHER Kotlin=1/6 المرجع=1/3؛ khilaf Kotlin=['khilaf:jadd_muqasama'] المرجع=['khilaf:jadd_muqasama', 'khilaf:malikiyya']
- `d01238` {"FULL_BROTHER": 4, "GRANDFATHER": 1, "HUSBAND": 1, "MAT_SIBLING": 2, "MOTHER": 1, "PAT_SISTER": 2} · MALIKI: share:FULL_BROTHER Kotlin=1/24 المرجع=0؛ share:GRANDFATHER Kotlin=1/6 المرجع=1/3؛ khilaf Kotlin=['khilaf:jadd_muqasama', 'khilaf:muadda'] المرجع=['khilaf:jadd_muqasama', 'khilaf:malikiyya']


## المناسخات (2026-10-27)

- المسائل: **2000** (مولَّدة بالبذرة 20261027 في `qa/fixtures/faraid_diff/munasakhat.jsonl`)
- الأزواج المقارنة (مسألة × مذهب): **9956** — حُلّتا 6817 · لم تُحلّ الأولى 856 · لا سهمَ للميّت الثاني 2059 · لم تُحلّ الثانية 224
- المستثناة (خارج نطاق المرجع: توريثُ ذوي الأرحام): 44
- الاتفاق التامّ (الحال · سهامُ الميّت · النسبة · الوفق · المضروبان · الجامعة · سهمُ كلّ رأس · بيتُ المال · قسمةُ المال): **9955**
- فروقٌ معلَّلةٌ بفرقٍ في إحدى المسألتين: **1** · فروقٌ غيرُ معلَّلة: **0**

### MALIKIYYA_MAA_AKHAWAT — 1 زوجاً

- `n01617` {"FULL_BROTHER": 1, "GRANDFATHER": 1, "HUSBAND": 1, "MAT_SIBLING": 2, "MOTHER": 1, "PAT_SISTER": 4} ← مات HUSBAND عن {"FULL_NEPHEW": 2} · MALIKI: first:FULL_BROTHER Kotlin=2 المرجع=0؛ first:GRANDFATHER Kotlin=2 المرجع=4؛ mal:per_head:first:FULL_BROTHER Kotlin=356002624/21 المرجع=0؛ mal:per_head:first:GRANDFATHER Kotlin=356002624/21 المرجع=712005248/21؛ mal:refused:first:FULL_BROTHER Kotlin=94973 المرجع=0؛ mal:refused:first:GRANDFATHER Kotlin=94973 المرجع=189946


## ترتيبُ الحقوق قبل الإرث (D-227)

- التركات: **2000** (مولَّدة بالبذرة 20261030 في `qa/fixtures/faraid_diff/tarika.jsonl`)
- الأزواج المقارنة (تركة × مذهب): **10000** — أُعلن فيها `DAYN_BI_AYN` 1890 · رُتّبت 8110 (منها برمز خلافٍ بالمذهب 2835)
- الاتفاق التامّ (الامتناع · المقضيّ وغيرُ المقضيّ من التجهيز والدين · الباقي · الاستغراق · رموزُ الترتيب): **10000** · فروقٌ غيرُ معلَّلة: **0**

