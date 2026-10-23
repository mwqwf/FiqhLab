# قواعد R8 للإصدار (D-174) — ما لا تحمله المكتباتُ في قواعدها الاستهلاكية.
# أرقامُ الأسطر وأسماءُ الملفّات تبقى كي يُقرأ تتبّعُ أعطال Play (بلا أسماء الأصناف الأصلية).
-keepattributes SourceFile,LineNumberTable
-renamesourcefileattribute SourceFile
# مكتبةُ فوترة Play تُحمِّل أصنافَ العميل بالانعكاس (قواعدُها الاستهلاكية تغطّي أكثرها؛ هذه احتياط).
-keep class com.android.vending.billing.** { *; }
