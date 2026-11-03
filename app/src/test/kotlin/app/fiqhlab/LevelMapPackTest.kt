package app.fiqhlab

import android.content.Context
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.*
import org.junit.Assert.*
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class LevelMapPackTest {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val ids = listOf("dev", "faraid", "hajj", "salah", "sawm", "zakat")

    @Test fun theFiveShippedPacksUseOnlyTheVerifiedR2Denominator() {
        val data = Packs.loadBundled(ctx, ids, "faraid")
        val states = linkedMapOf<String, LearnerState>()
        val p = Prefs(ctx)
        val prior = p.backup(); val quota = p.doneToday(today())
        val content = LabContent("five-packs", data.graph, data.ev)
        val ready = prepareLevelMap(content, LevelMapInput(Plan.PRO, "student", today(), states))
        assertFalse(data.manifest.dev)
        assertEquals(1086, data.graph.of("Masala").size)
        assertEquals(data.babs.map { it.str("id") }.toSet(), ready.view.babs.map { it.id }.toSet())
        val masail = ready.view.babs.flatMap { it.masail }
        assertTrue(masail.any { it.total > 0 }); assertTrue(masail.any { it.total == 0 })
        val planner = LabPlanner(data.graph, data.ev)
        val verifier = ExerciseVerifier(data.graph, data.ev, Trust.TRAINING)
        val gen = ExerciseGen(data.graph, data.ev, 0)
        for (m in masail) for (s in m.skills) {
            assertTrue(TrainingEligibility.masala(data.graph, m.id))
            val exercise = planner.verified(gen, verifier, s.kind!!, m.id, null)
            assertNotNull("مهارة معروضة بلا تمرين مؤهل: ${s.skill}", exercise)
            assertEquals(s.skill, exercise!!.skill)
            assertTrue(verifier.verify(exercise).ok)
        }
        assertEquals(0.0, ready.view.overall, 0.0)
        assertEquals(prior, p.backup()); assertEquals(quota, p.doneToday(today()))
    }

    @Test fun developmentSamplesStayUnqualifiedWithoutLoweringTrust() {
        val data = Packs.loadBundled(ctx, ids, "dev")
        val ready = prepareLevelMap(LabContent("dev", data.graph, data.ev), LevelMapInput(Plan.PRO, "expert", today(), emptyMap()))
        assertTrue(data.manifest.dev)
        assertTrue(ready.view.babs.flatMap { it.masail }.all { it.total == 0 })
    }
}
