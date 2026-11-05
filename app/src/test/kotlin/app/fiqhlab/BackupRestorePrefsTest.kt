package app.fiqhlab

import android.content.Context
import android.content.SharedPreferences
import android.os.Looper
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.Card
import app.fiqhlab.engine.LearnerState
import app.fiqhlab.engine.Plan
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config

/** يمر بمسار الاسترجاع الفعلي ومخزني التفضيلات، بلا بدائل لـPrefs أو المحلل. */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class BackupRestorePrefsTest {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val stored get() = ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE)
    private val entitlements get() = ctx.getSharedPreferences(Prefs.ENTITLEMENTS, Context.MODE_PRIVATE)
    private val original = LearnerState("s", 0.8, Card(4.0, 6.0, 200, 190, 4, 1), mapOf("err:kept" to 9), 7)
    private val wrongShapes = listOf("\"bad\"", "[]", "[1]", "7", "0.5", "true", "false")

    private fun seed(): Prefs = Prefs(ctx).apply {
        saveLearner(mapOf(original.skill to original))
        lang = "ar"; lens = "student"; madhhab = "shafii"
        onboarded = true; pack = "faraid"
        countExercise(123); addReport("masala:test", "بلاغ محفوظ")
        plan = Plan.PRO; lifetime = true; pendingAck = setOf("test-pending-ack")
        shadowOf(Looper.getMainLooper()).idle()
    }

    private fun skill(errors: String?) =
        """{"m":0.5,"a":2,${errors?.let { "\"e\":$it," } ?: ""}"c":[1.0,5.0,100,null,1,0]}"""
    private fun learner(errors: String?) = """{"s":${skill(errors)}}"""
    private fun backup(learner: String) =
        """{"v":1,"learner":$learner,"lang":"en","lens":"advanced","madhhab":"maliki"}"""

    private fun assertRejectedWithoutChanges(p: Prefs, text: String) {
        val before = stored.all.toMap()
        val beforeEntitlements = entitlements.all.toMap()
        val beforeBackup = p.backup()
        val changed = mutableListOf<String?>()
        val listener = SharedPreferences.OnSharedPreferenceChangeListener { _, key -> changed += key }
        stored.registerOnSharedPreferenceChangeListener(listener)
        entitlements.registerOnSharedPreferenceChangeListener(listener)
        try {
            assertFalse(text, p.restore(text))
            shadowOf(Looper.getMainLooper()).idle()
            assertEquals(text, before, stored.all)
            assertEquals(text, beforeEntitlements, entitlements.all)
            assertEquals(text, beforeBackup, p.backup())
            assertEquals(text, mapOf(original.skill to original), Prefs(ctx).learner())
            assertTrue("رفض النسخة لا يطلق إشعارات تغيير: $text", changed.isEmpty())
        } finally {
            stored.unregisterOnSharedPreferenceChangeListener(listener)
            entitlements.unregisterOnSharedPreferenceChangeListener(listener)
        }
    }

    @Test fun `نوع أخطاء فاسد لا يمحو التقدم ولا يغير أيا من التفضيلات`() {
        val p = seed()
        for (errors in wrongShapes) assertRejectedWithoutChanges(p, backup(learner(errors)))
    }

    @Test fun `مهارة سليمة لا تسمح باسترجاع نسخة مختلطة جزئيا`() {
        val p = seed()
        for (errors in wrongShapes) {
            val valid = """"valid":${skill("{\"err:valid\":3}")}"""
            val invalid = """"s":${skill(errors)}"""
            for (mixed in listOf("{$valid,$invalid}", "{$invalid,$valid}")) {
                assertRejectedWithoutChanges(p, backup(mixed))
            }
        }
    }

    @Test fun `العداد الفاسد داخل خريطة يبقى مرفوضا دون تغيير التخزين`() {
        val p = seed()
        for (count in listOf("null", "\"3\"", "-1", "0.5", "2147483648")) {
            assertRejectedWithoutChanges(p, backup(learner("""{"err:a":$count}""")))
        }
    }

    @Test fun `تكرار حقول النسخة لا يمحو التقدم ولا يغير التفضيلات`() {
        val p = seed()
        for (extra in listOf("\"learner\":{}", "\"v\":1", "\"lang\":\"ar\"",
            "\"lens\":\"student\"", "\"madhhab\":null", "\"\\u006cearner\":{}")) {
            assertRejectedWithoutChanges(p, backup(learner("{}")).dropLast(1) + ",$extra}")
        }
    }

    @Test fun `تكرار المهارات والحقول وأنماط الأخطاء يرفض دون أي كتابة`() {
        val p = seed()
        val valid = skill("{\"err:a\":3}")
        for (state in listOf(
            """{"s":$valid,"s":$valid}""",
            """{"s":$valid,"\u0073":$valid}""",
            """{"s":${valid.dropLast(1)},"e":{}}}""",
            learner(""""bad","e":{}"""),
            learner("""{"err:a":3,"err:a":0}"""),
            learner("""{"err:a":3,"err:\u0061":0}"""),
        )) assertRejectedWithoutChanges(p, backup(state))
    }

    @Test fun `نسخة فارغة سليمة تبقى مقبولة ولا تمس الاستحقاق`() {
        val p = seed()
        val entitlementsBefore = entitlements.all.toMap()
        assertTrue(p.restore(backup("{}")))
        assertTrue(Prefs(ctx).learner().isEmpty())
        assertEquals("en", p.lang); assertEquals("advanced", p.lens); assertEquals("maliki", p.madhhab)
        assertEquals(entitlementsBefore, entitlements.all)
    }

    private fun assertAccepted(p: Prefs, text: String, expected: LearnerState) {
        val restoredKeys = setOf("learner", "lang", "lens", "madhhab")
        val unrelatedBefore = stored.all.filterKeys { it !in restoredKeys }
        val entitlementsBefore = entitlements.all.toMap()
        assertTrue(text, p.restore(text))
        shadowOf(Looper.getMainLooper()).idle()
        assertEquals(mapOf(expected.skill to expected), Prefs(ctx).learner())
        assertEquals("en", p.lang); assertEquals("advanced", p.lens); assertEquals("maliki", p.madhhab)
        assertEquals(unrelatedBefore, stored.all.filterKeys { it !in restoredKeys })
        assertEquals(entitlementsBefore, entitlements.all)
    }

    @Test fun `غياب الأخطاء وnull والخريطة الفارغة ما زالت تسترجع بنجاح`() {
        for (errors in listOf(null, "null", "{}")) {
            assertAccepted(seed(), backup(learner(errors)),
                LearnerState("s", 0.5, Card(1.0, 5.0, 100, null, 1, 0), attempts = 2))
        }
    }

    @Test fun `نسخة v1 صحيحة تحفظ عدادات الخطأ ولا تغير الاستحقاق`() {
        assertAccepted(seed(), backup(learner("""{"err:a":1,"err:max":2147483647}""")),
            LearnerState("s", 0.5, Card(1.0, 5.0, 100, null, 1, 0),
                mapOf("err:a" to 1, "err:max" to Int.MAX_VALUE), 2))
    }
}
