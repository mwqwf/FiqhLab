# تحضيرُ مصادر M11 — الصيام والحجّ (D-237)
> كُتب 2026-10-30، وهو الخطوة 8 من §٤ في `docs/PLAN_FIQH_MUSHAFAK.md`. **هذا مرشّحٌ للتنفيذ وليس حقيقةً فقهية:** لا دعوى فيه، ولا مدى أوراقٍ مخمَّن. ما قيس يذكر كيف قيس، وما لم يُقس يذكر لماذا.
> سبقته الزكاةُ بالطريقة نفسها (D-194/D-196، ومرشّحاها في محور `m9` بحزمة `zakat`). وأصلُ القياس الأوّل في `docs/M9_SOURCES_PREP.md` §٧.

## ١) الحزمتان والبابان (مسجَّلان)
| الحزمة | الباب في `claims/common/sources.jsonl` | الاسم ar / en | الكتب داخلها (النطاق) |
|---|---|---|---|
| `sawm` | `bab:sawm` | الصيام والاعتكاف / Fasting and Spiritual Retreat | «كتاب الصيام» (`siyam`) · «كتاب الاعتكاف» (`itikaf`) |
| `hajj` | `bab:hajj` | الحجّ / Hajj | «كتاب الحج» (`hajj`) |

- الاستخراجُ يكتب `bab_id = bab:<الحزمة>` حرفاً (`extract.run`)، وقطعُه في `claims/<الحزمة>/`. ولذلك سُجّل البابان واسماهما قبل أيّ استخراج، وأُقفلت معرّفاتُهما الستّة في `claims/ids.lock`.
- صار `books check` يرفض أيَّ حزمةٍ لكتابٍ معلّق أو لمرشّحٍ لا يقابلها `bab:<الحزمة>` في السجلّ (`books.bab_ids`). فلا يظهر الخطأ بعد استخراجٍ مدفوع.
- ⛔ ليس هنا ملحقٌ في `plugins/`، ولا حزمةٌ في `packs/`. هذان يأتيان بعد الاستخراج والتحكيم، كما جرى في الزكاة.

## ٢) مدى الأوراق — مقيسٌ من المخزن بالفهرس
**بداية المجتهد** (`src:bidayat-al-mujtahid` · `factory/store/bidayat-al-mujtahid.jsonl` · العنصر `AAlexandrina-194192`). طريقةُ القياس حتميّةٌ وبلا نموذج: أدنى ورقةٍ وأقصاها لمقاطع `path[0]` = الكتاب **دون الورقة 394**، لأنّ الأوراق 394–420 فهرسُ الجزء الأول ودخلت المخزنَ بعناوين الكتب نفسها. والورقةُ التي على الحدّ تدخل في الكتابين عمداً (D-047).

| الكتاب | الأوراق | الصفحات المطبوعة | المقاطع (متن) | القطع بصفحتين · بأربع | الصدى المُقصى بـ`--leaves` |
|---|---|---|---|---|---|
| كتاب الصيام | **200–225** | 195–220 | 26 (26) | 13 · 7 | — |
| كتاب الاعتكاف | **225–230** | 220–225 | 6 (6) | 3 · 2 | الأوراق 409–411 من الفهرس، ومعها فصولُ نصاب الحبوب والعروض موسومةً به خطأً |
| كتاب الحج | **262–312** | 257–307 | 72 (70 متناً + 2 إضافة حديثة) | 26 · 13 | «كتاب الحجي )» (411–414) عنوانٌ آخر لا يطابق |

النتيجة تطابق قياسَ 2026-09-29 في `M9_SOURCES_PREP.md` §٧ ورقةً بورقة. وأُدرجت في `factory/books.json` تحت `candidates.m11` لسطر بداية المجتهد، ولكلّ مدى حقلُ `measured` يبدأ بـ`D-237`. ويحرسها `M11CandidatesTest`: المدى يساوي أدنى ورقةٍ وأقصاها بالضبط، ولا يدخله شيءٌ من الفهرس، ولا تتصادم أسماءُ القطع داخل الحزمة الواحدة.

**زاد المعاد** (`src:zad-al-maad` · العنصر `AAlexandrina-051321`، ج1 المطبعة المصرية 1347هـ، الورقة فيه = الصفحة المطبوعة):
- **لا يحوي المخزنُ إلا الأوراق 48–133** (الطهارة والصلاة، D-210)، وكذلك نصُّه الخامّ `store/raw/zad-al-maad_ocr.jsonl` (86 ورقة، 48–133). فلا نصَّ للصيام ولا للحجّ يُقاس منه.
- المعروفُ بالصورة فقط (فهرسُ الجزء في `docs/SOURCES_REGISTRY.md`، SRC-014): «الصيام ص153». أمّا نهايتُه، والاعتكافُ، وموضعُ الحجّ (أفي الجزء الأول أم الثاني من الورقة 259؟)، فلم تُقس.
- ⛔ لذلك **لم يُكتب لزاد المعاد مرشّحٌ في `books.json`**، لأنّ المدى المخمَّن ممنوع. والقياسُ متاحٌ حين يُفتح الأرشيف: كان `archive.org` يردّ 403 من الحاوية في 2026-10-30. والطريقة: `https://archive.org/metadata/AAlexandrina-051321/files` ⇐ `_hocr_searchtext.txt.gz` ⇐ البحثُ عن «الصيام» و«الاعتكاف» و«الحج» بعد الورقة 151 ⇐ صورةُ الورقتين على الحدّ. ثم سطرٌ في `books.json` على نسق D-210: `pack` · `kitab` اسمٌ للمدى · `scope: ikhtiyar`، لأنّه كتابُ اختيار (D-215). وما دام سطرُه الحاليّ للصلاة معلّقاً، فالمدخلُ الثاني للمصدر نفسه بحزمةٍ أخرى مقبولٌ في `check`، لأنّ المفتاح هو المصدر والحزمة.

## ٣) الأوامر المقيسة الجاهزة
```bash
git pull --rebase origin main
bash scripts/check.sh --no-android
cd factory
python -m fiqhlab_factory.books check                    # ✓ 9 كتب بلا خطأ شكل
python -m fiqhlab_factory.books plan m11                 # يطبع الأوامر الثلاثة أدناه حرفاً
```

### (أ) الاستخراجُ المحلّيّ (يحتاج مفتاحَ نموذج: `FIQHLAB_KEYS` أو `FIQHLAB_GEMINI_KEYS`)
```bash
cd factory
python -m fiqhlab_factory.extract sawm src:bidayat-al-mujtahid 'كتاب الصيام' 2 --scope=siyam --leaves=200-225
python -m fiqhlab_factory.extract sawm src:bidayat-al-mujtahid 'كتاب الاعتكاف' 2 --scope=itikaf --leaves=225-230
python -m fiqhlab_factory.extract hajj src:bidayat-al-mujtahid 'كتاب الحج' 2 --scope=hajj --leaves=262-312
#   والتوازي: EXTRACT_SHARD=i/3 قبل كلّ أمر (كما في الخطوة (1) من factory_daily.sh)، والمهلة --deadline=ث
#   ما بقي: python -m fiqhlab_factory.books next sawm siyam 2   (و: books next hajj hajj 2)
# بعده، حتميّاً:
python -m fiqhlab_factory.repair values sawm && python -m fiqhlab_factory.curate autorank sawm && python -m fiqhlab_factory.review reconcile sawm
python -m fiqhlab_factory.repair values hajj && python -m fiqhlab_factory.curate autorank hajj && python -m fiqhlab_factory.review reconcile hajj
python -m fiqhlab_factory.claims --lock                  # ⛔ وأودِع claims/ids.lock مع القطع في الإيداع نفسه (D-057)
cd .. && bash scripts/check.sh --no-android
```
الحصّة: **42 قطعةً** بصفحتين (13 + 3 + 26)، وكلُّ قطعةٍ تحتاج نداءين على الأقلّ (مستخرجٌ ومحقّق). ⛔ ولا Gemini 3.8 ولا نماذجَ مصنع الأفلام (D-096).

### (ب) السلسلة في Actions (⛔ مدفوعة، فلا تُطلق إلا بموافقة المالك المالية)
```bash
# الصيام: تمضي السلسلةُ وحدها من «الصيام» إلى «الاعتكاف» (`books next` يختار ضمن الحزمة الواحدة، ومحورُها m11 بـ`axis_of`)
gh workflow run factory-daily.yml --ref main -f step=extract -f pack=sawm -f source=src:bidayat-al-mujtahid \
  -f kitab='كتاب الصيام' -f scope=siyam -f leaves=200-225 -f chain=8
# الحجّ: سلسلةٌ مستقلّة، لأنّ السلسلة لا تعبر من حزمةٍ إلى أخرى
gh workflow run factory-daily.yml --ref main -f step=extract -f pack=hajj -f source=src:bidayat-al-mujtahid \
  -f kitab='كتاب الحج' -f scope=hajj -f leaves=262-312 -f chain=12
```
عدّادُ `chain` تقديرٌ لعدد الأشواط اللازمة، وهو سقفٌ لا وعد: يُكتب في الشوط الواحد نحو قطعتين إلى ثلاث (D-206)، والسلسلةُ تقف وحدها حين يقول `books next` إنّه لم يبقَ شيء. ⛔ ولا تُطلَق سلسلتان معاً في مجموعة التزامن `main` نفسها.

### (ج) الاستخراجُ بوكلاء الجلسة بلا مفتاح (D-266 · بقرار المالك)
```bash
cd factory
export FIQHLAB_EXTRACTOR=file:claude-session          # للحزمتين sawm وhajj وحدهما
X="python -m fiqhlab_factory.extract sawm src:bidayat-al-mujtahid 'كتاب الصيام' 2 --scope=siyam --leaves=200-225"
eval $X                                                   # الجولة 1: حالاتُ الاستخراج تنتظر
python -m fiqhlab_factory.session_extract export sawm    # دفعاتٌ في ops/claude_extract/sawm/batches/
python -m fiqhlab_factory.session_extract agents sawm --jobs 4 --work "$TMPDIR/agents"   # وكيلٌ claude -p لكلّ دفعة، خارج المستودع
python -m fiqhlab_factory.session_extract import sawm    # يتحقّق ويحفظ الأجوبةَ الخامّ ببصماتها
eval $X                                                   # الجولة 2: حالاتُ التحقّق تنتظر (وكلاءُ آخرون)
# … export ثم agents ثم import ثم eval $X، حتى «تبقّى … 0 قطعة» (status يقول ما بقي)
```
ثم الخطواتُ الحتميّة أعلاه (`repair values` لا يطلب مفتاحاً إن لم ينقص شيء). وما يولد R0 يُحسم بورقةٍ عمياء (`adjudicate export`) ولجنةٍ ثلاثيّة (`judge_A/B/C`)، و`ingest` يرفض غيرَها لحزمةٍ موسومة. والشحنُ بالتعداد الشامل المكتمل وحده.

**الحالة (2026-10-30):** استُخرج الصيام والاعتكاف والحجّ، ونُقّحت، وحُكّمت بلجنتين. `ready sawm` و`ready hajj` لا يمنعهما إلا التعداد. والتالي، متى فُتح `archive.org` في Network access: `python -m fiqhlab_factory.audit_visual census sawm` ثمّ `hajj`، بمدقّقين `claude -p` مستقلّين، ثمّ علاجُ D-239، ثمّ `pack`.

## ٤) ما جُرّب في هذه الجلسة (والمزوّدُ الملفّيّ لا يصلح للاستخراج: D-237 وP-017)
- `python -m fiqhlab_factory.extract sawm src:bidayat-al-mujtahid 'كتاب الصيام' 2 --scope=siyam --leaves=200-201` (قطعةٌ واحدة) ⇐ `llm.Exhausted: لا مفاتيحَ لأيّ مزوّدٍ من: gemini`. توقّف قبل أيّ نداءٍ وقبل كتابة أيّ ملفّ، فالاستخراجُ يحتاج مفتاح نموذج. سُجّل ذلك في `.claude/blocked.md`.
- `books check` و`books plan m11` و`books next` للنطاقات الثلاثة كلُّها خضراء، وأعدادُ القطع الباقية: 13 و3 و26.

## ٥) بعد الاستخراج (خارج هذا التحضير)
التعاضدُ، ثمّ التحكيمُ بالورقة العمياء ولجنةٍ ثلاثية، ثمّ `ready <الحزمة>`، ثمّ ملحقٌ في `plugins/` وحزمةٌ في `packs/` على نسق الزكاة. وبعدها كتبُ المذاهب: تُقاس أبوابُ الصيام والحجّ في مجلّداتها (`M9_SOURCES_PREP.md` §٢ و§٣) قبل إدراجها، ولكلّ مجلّدٍ يُدخَل مصدرٌ مستقلّ (§٤ هناك).
