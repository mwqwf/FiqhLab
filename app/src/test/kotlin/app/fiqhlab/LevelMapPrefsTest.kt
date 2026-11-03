package app.fiqhlab

import android.content.Context
import android.os.Looper
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.*
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class LevelMapPrefsTest {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()

    @Test fun observingLearnerReadsImmediatelyTracksOtherInstancesAndStopsOnClose() {
        val first = Prefs(ctx); val other = Prefs(ctx)
        val states = mutableListOf<Map<String, LearnerState>>()
        val observer = first.observeLearner { states += it }
        assertEquals(1, states.size); assertTrue(states.last().isEmpty())
        val learned = LearnerState("skill:hukm_on_matn@masala:test", 0.3, attempts = 1)
        other.saveLearner(mapOf(learned.skill to learned)); shadowOf(Looper.getMainLooper()).idle()
        assertEquals(learned, states.last()[learned.skill])
        val count = states.size
        observer.close(); other.saveLearner(emptyMap()); shadowOf(Looper.getMainLooper()).idle()
        assertEquals(count, states.size)
    }

    @Test fun unrelatedPreferencesCannotTriggerMapRecalculationOrAlterProgress() {
        val p = Prefs(ctx)
        var reads = 0
        val observer = p.observeLearner { reads++ }
        val before = p.backup()
        p.countExercise(today()); shadowOf(Looper.getMainLooper()).idle()
        assertEquals(1, reads); assertEquals(before, p.backup())
        observer.close()
    }
}
