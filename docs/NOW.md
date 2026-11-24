# الآن — مختبر الفقه (القراءة الإلزامية الوحيدة · ≤ 4 ك.ب)
> آخر تحديث: 2026-11-24 · يُحدَّث في الطلب نفسه مع كل تغيير يمسّ ما هنا. التفصيل التاريخي أرشيفٌ يُبحث فيه بـ`rg` ولا يُقرأ كاملاً: `docs/STATE.md` · `docs/DECISIONS.md` · `docs/CHANGELOG.md` · `docs/archive/`.

## المرحلة
**M5 🟦.** المسار الحرج (ROADMAP): M5.3 ⇐ M5.9 ⇐ M5.7 ⇐ MC.8 ⇐ MC.10/O-04. ما ليس عليه يجري موازياً.

## البند الحالي ومعيار إتمامه
- **M5.3 — أقوال الرسم ≥R2.** القياس الحيّ (فرع `openai-batch-verify`، 2026-11-23): **171/429** مسألة كل أقوالها ≥R2 · الخلافية 66/254 · أقوال R1 ‏441 (الأربعة 104). على `main`: 163/429.
  - **التالي:** شاهد R1 ثانٍ مستقلّ للحنفية والمالكية ومسائل الجسر (`cd factory && python -m fiqhlab_factory.graph_r2 faraid --top 50`)، ثم حكمٌ من **محكِّم مستقلّ** (المقترح لا يحكم على ما اقترح — D-335/D-336/D-337).
  - **أُنجز =** تعريف M5.3 في ROADMAP حرفياً (أو قرار P-020) + `bash scripts/check.sh --no-android` أخضر + القياس من `phase_report` لا من الوثيقة.
- **موازٍ (فرع `track2-unblock`):** M5.7 v7 متحقّق 155/155 (D-357، حزمة faraid ‏9510 كياناً `11b751702099`)؛ تدقيق v6 ينتظر حَكَماً غير كاتبه. M5.9: أوراق D-354 وD-356 تنتظر ثلاثة حكّام.

## آخر القرارات السارية (التفصيل `rg -n '^## D-3NN' docs/DECISIONS.md` على الفرع المعنيّ)
- **D-337** (openai-batch-verify): لا يُعدَّل `claims/` إلا بإدخالٍ بعد حكم محكِّم مستقلّ؛ أُسقط مقترحا hm.v2؛ مفتاح الورقة خارج المستودع.
- **D-335/D-336:** Grok Bot «مقترِح» لا حَكَم لشهود R1؛ عائلة المقترح `grokbot`.
- **D-331:** امتداد التعداد يقبل صفّاً بصورتين، وانتقال v13/3 ⇐ v14/4 مأذون.
- **D-400/D-357** (track2): حكم M5.7 v7 الأعمى وتطبيقه بعتبة 85٪ كما هي.
- **نطاقات الترقيم:** D-330..D-349 لـ`openai-batch-verify`، D-322..D-324 لـ`track2-unblock`، D-35x/D-400 لـtrack2؛ أعِد ترقيم أي فرع آخر قبل دمجه.

## ⛔ ثوابت لا تُنسى (تفصيلها في `docs/archive/START_HERE_full_2026-11-24.md`)
- لا `rebase`؛ `git fetch origin && git merge --no-edit origin/<الفرع>`.
- بعد أي `claims --lock` أودِع `claims/ids.lock` مع الدعاوى في الإيداع نفسه (D-057).
- المستودع خاصّ والدقائق مدفوعة: لا Actions بلا ضرورة مسمّاة وبوّابة `FIQHLAB_ACTIONS_BUDGET` وموافقة مالية (D-056/D-058/D-093). لا إصدار من الاستئنافات.
- لا تُعَد مهمّة Windows `FiqhLab-resume-extract` (D-054). الذكاء الاصطناعي مساعد لا مرجع للفقه (INV-02)؛ لا نسبة مختلقة.

## يحتاج المالك
- قرار **P-020** (معنى شرط M5.3: الرسم كلّه أم مسائل الحلّال).
- رصيد OpenAI نفد (`credit_balance_exhausted`) — الحكم الآليّ الخارجيّ متوقّف؛ البديل محكِّم مستقلّ بلا إنفاق.
- قرار دمج الفروع `openai-batch-verify` و`track2-unblock`/`track2-m6` في `main`.
- صلاحية `add_repo` لـ`mwqwf/fiqhlab-packs`، وخطوات Play للمختبرين، ورخص المعاصرين (D-135).

## أوامر الاستئناف
```
git fetch origin && git switch <الفرع> && git merge --no-edit origin/<الفرع>
bash scripts/check.sh --no-android
cd factory && python -m fiqhlab_factory.phase_report faraid
cd factory && python -m fiqhlab_factory.graph_r2 faraid --top 50
```
