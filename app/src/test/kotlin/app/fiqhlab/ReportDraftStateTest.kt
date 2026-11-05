package app.fiqhlab

import android.content.Context
import androidx.test.core.app.ApplicationProvider
import app.fiqhlab.engine.Graph
import app.fiqhlab.engine.PackManifest
import org.junit.Assert.*
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

@RunWith(RobolectricTestRunner::class)
@Config(sdk = [34])
class ReportDraftStateTest {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val ref = "masala:test"
    private lateinit var prefs: Prefs
    private fun data(sha: String = "original", includeCase: Boolean = true) = Loaded(
        PackManifest("test", 1, 1, false, sha), Graph.fromJsonl(
            if (includeCase) """{"entity":"Masala","id":"masala:test","bab_id":"bab:test"}""" else ""))
    @Before fun reset() {
        ctx.getSharedPreferences("fiqhlab", Context.MODE_PRIVATE).edit().clear().commit()
        prefs = Prefs(ctx)
    }
    private fun opened(d: Loaded = data()) = ReportDraftState().also {
        it.bind(d, prefs); it.open(ref); it.edit(it.current()!!.token, "نص البلاغ")
    }

    @Test fun restoredDraftRetainsReferenceAndExactText() {
        val original = opened(); val restored = ReportDraftState(original.save())
        restored.bind(data(), Prefs(ctx))
        assertEquals(ref, restored.current()!!.ref)
        assertEquals("نص البلاغ", restored.current()!!.note)
        assertEquals(original.current()!!.token, restored.current()!!.token)
    }
    @Test fun saveConsumesTokenBeforeRepeatedCallback() {
        val draft = opened(); val token = draft.current()!!.token
        draft.submit(token); draft.submit(token)
        assertEquals(1, prefs.reports().size); assertNull(draft.current())
        assertEquals(listOf("0"), draft.save())
    }
    @Test fun cancelledAndReopenedDraftRejectsOldCallbacks() {
        val draft = opened(); val old = draft.current()!!.token
        draft.dismiss(old); draft.open(ref)
        draft.edit(old, "لا يكتب"); draft.submit(old); draft.dismiss(old)
        assertNotNull(draft.current()); assertEquals("", draft.current()!!.note)
        assertTrue(prefs.reports().isEmpty())
    }
    @Test fun packSwitchRejectsBeforeRecompositionAndNeverRevives() {
        val d = data(); val draft = opened(d); val token = draft.current()!!.token
        val previous = prefs.pack; prefs.pack = "other"
        draft.submit(token); prefs.pack = previous
        draft.bind(d, prefs)
        assertNull(draft.current()); assertTrue(prefs.reports().isEmpty())
        assertEquals(listOf("0"), draft.save())
    }
    @Test fun rejectedRestoreIsSavedAsExplicitEmptyThenCannotRevive() {
        val snapshot = opened().save(); val previous = prefs.pack
        prefs.pack = "other"
        val rejected = ReportDraftState(snapshot).also { it.bind(data(), prefs) }
        assertNull(rejected.current()); assertEquals(listOf("0"), rejected.save())
        prefs.pack = previous
        val next = ReportDraftState(rejected.save()).also { it.bind(data(), prefs) }
        assertNull(next.current()); assertEquals(listOf("0"), next.save())
    }
    @Test fun sameManifestNewLoadedIdentityDiscardsLiveDraft() {
        val d = data(); val draft = opened(d)
        draft.bind(Loaded(d.manifest, d.graph), prefs)
        assertNull(draft.current()); assertEquals(listOf("0"), draft.save())
    }
    @Test fun changedContentFingerprintRejectsRestoration() {
        val restored = ReportDraftState(opened().save())
        restored.bind(data("different"), prefs)
        assertNull(restored.current())
    }
    @Test fun removedCaseRejectsRestoration() {
        val restored = ReportDraftState(opened().save())
        restored.bind(data(includeCase = false), prefs)
        assertNull(restored.current())
    }
    @Test fun disposedOwnerRejectsCapturedSave() {
        val draft = opened(); val token = draft.current()!!.token
        draft.deactivate(); draft.submit(token)
        assertTrue(prefs.reports().isEmpty())
    }
    @Test fun cancelledDraftRestoresEmptyAndDoesNotSaveReport() {
        val draft = opened(); draft.dismiss(draft.current()!!.token)
        val restored = ReportDraftState(draft.save()).also { it.bind(data(), prefs) }
        assertNull(restored.current()); assertTrue(prefs.reports().isEmpty())
    }
    @Test fun repeatedOpenDoesNotResetTypedNoteOrIdentity() {
        val draft = opened(); val token = draft.current()!!.token
        draft.open(ref)
        assertEquals("نص البلاغ", draft.current()!!.note)
        assertEquals(token, draft.current()!!.token)
    }

}
