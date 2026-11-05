package app.fiqhlab

import app.fiqhlab.engine.UpdateResult
import app.fiqhlab.engine.UpdateResult.Outcome
import kotlinx.coroutines.*
import org.junit.Assert.*
import org.junit.Test

class PackUpdateSessionTest {
    private val updated = UpdateResult(Outcome.UPDATED, fetchedChunks = 2, fetchedBytes = 75, version = 4)
    private val rejected = UpdateResult(Outcome.REJECTED, reasonCode = "graph_unreadable")

    @Test fun everyResultRetainsItsPackIdentityAndAllMetadataInRequestOrder() = runBlocking {
        val ids = mutableListOf("a", "b", "c", "d")
        val session = PackUpdateSession(ids)
        ids.clear()
        val expected = listOf(updated, rejected, UpdateResult(Outcome.OFFLINE, reasonCode = "manifest_fetch"), UpdateResult(Outcome.UP_TO_DATE, version = 6))
        var index = 0
        session.run { expected[index++] }
        assertEquals(listOf("a", "b", "c", "d"), session.results.map { it.packId })
        assertEquals(expected, session.results.map { it.result })
        assertFalse(session.running)
    }

    @Test fun duplicateAndReentrantRequestsCannotStartAnotherBatchButFinishedBatchCanBeRetried() = runBlocking {
        val session = PackUpdateSession(listOf("a"))
        val gate = CompletableDeferred<Unit>()
        var calls = 0
        val first = launch(start = CoroutineStart.UNDISPATCHED) {
            session.run {
                calls++
                session.run { fail("Reentrant batch started"); rejected }
                gate.await()
                updated
            }
        }
        session.run { calls++; rejected }
        assertTrue(session.running); assertEquals(1, calls)
        gate.complete(Unit); first.join()
        assertEquals(updated, session.results.single().result)
        session.run { calls++; rejected }
        assertEquals(2, calls); assertEquals(rejected, session.results.single().result)
        assertFalse(session.running)
    }

    @Test fun unexpectedFailureIsLocalToItsPackAndNextRetryReplacesOldResults() = runBlocking {
        val session = PackUpdateSession(listOf("a", "b"))
        session.run { if (it == "a") error("Private diagnostic") else updated }
        assertEquals(Outcome.REJECTED, session.results.first().result.outcome)
        assertNull(session.results.first().result.reason)
        assertEquals(updated, session.results.last().result)
        session.run { UpdateResult(Outcome.UP_TO_DATE) }
        assertEquals(2, session.results.size)
        assertTrue(session.results.all { it.result.outcome == Outcome.UP_TO_DATE })
        assertFalse(session.running)
    }

    @Test fun closeWhileWorkIsBlockedRejectsLatePublicationAndLaterPacks() = runBlocking {
        val session = PackUpdateSession(listOf("a", "b"))
        val gate = CompletableDeferred<Unit>(); var calls = 0
        val job = launch(start = CoroutineStart.UNDISPATCHED) {
            session.run { calls++; gate.await(); updated }
        }
        session.close(); session.close(); gate.complete(Unit); job.join()
        session.run { calls++; updated }
        assertEquals(1, calls); assertTrue(session.results.isEmpty()); assertFalse(session.running)
    }

    @Test fun invalidLiveContextRejectsBothNewAndLateWork() = runBlocking {
        var current = false; var calls = 0
        val session = PackUpdateSession(listOf("a", "b")) { current }
        session.run { calls++; updated }
        assertEquals(0, calls)
        current = true
        session.run { calls++; current = false; updated }
        assertEquals(1, calls); assertTrue(session.results.isEmpty()); assertFalse(session.running)
    }

    @Test fun cancellationIsNotReportedAsRejectionAndClearsBusyState() = runBlocking {
        val session = PackUpdateSession(listOf("a", "b")); var calls = 0
        val job = launch(start = CoroutineStart.UNDISPATCHED) {
            session.run { calls++; awaitCancellation() }
        }
        job.cancelAndJoin()
        assertEquals(1, calls); assertTrue(session.results.isEmpty()); assertFalse(session.running)
    }

    @Test fun cancellationAfterANonCancellableOperationStillStopsTheRemainingBatch() = runBlocking {
        val session = PackUpdateSession(listOf("a", "b"))
        val gate = CompletableDeferred<Unit>(); var calls = 0
        val job = launch(start = CoroutineStart.UNDISPATCHED) {
            session.run { calls++; withContext(NonCancellable) { gate.await() }; updated }
        }
        job.cancel(); gate.complete(Unit); job.join()
        assertEquals(1, calls); assertTrue(session.results.isEmpty()); assertFalse(session.running)
    }

    @Test fun completedResultsAreAvailableDuringTheNextPackAndSurviveItsFailure() = runBlocking {
        val session = PackUpdateSession(listOf("a", "b"))
        session.run {
            if (it == "b") { assertEquals(updated, session.results.single().result); error("failure") }
            updated
        }
        assertEquals(listOf(Outcome.UPDATED, Outcome.REJECTED), session.results.map { it.result.outcome })
    }
}
