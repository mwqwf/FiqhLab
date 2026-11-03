package app.fiqhlab

import app.fiqhlab.engine.*
import kotlinx.coroutines.*
import kotlinx.coroutines.flow.first
import org.junit.Assert.*
import org.junit.Test
import java.io.File

/** Local JVM diagnostic, not a phone benchmark or an Android UI journey. */
class LabSessionAdapterPackTest {
    @Test fun `real five pack sessions remain verified and return without doing planning inline`() = runBlocking {
        val graph = Graph.merge(listOf("faraid", "zakat", "salah", "sawm", "hajj").map {
            Graph.fromJsonl(File("../packs/$it/graph.jsonl").readText())
        })
        val content = LabContent("fixture:five-current-packs", graph, Evaluators())
        val parent = CoroutineScope(SupervisorJob() + Dispatchers.Default)
        val a = LabSessionAdapter(parent)
        try {
            for (round in 0..2) for (plan in Plan.entries) {
                val start = System.nanoTime()
                val ticket = a.load(content, LabSessionInput(seed = round, plan = plan, today = 20_000))
                val submitted = System.nanoTime()
                val state = withTimeout(30_000) { a.state.first { it !is LabPreparation.Loading && it != LabPreparation.Idle } }
                val end = System.nanoTime()
                assertTrue(state.toString(), state is LabPreparation.Ready)
                val ready = state as LabPreparation.Ready
                assertEquals(ticket, ready.ticket)
                assertTrue(ready.session.items.size in 1..5)
                assertTrue(ready.session.items.all { ExerciseVerifier(graph, content.evaluators).verify(it.exercise).ok })
                println("adapter round=$round plan=$plan masail=${graph.of("Masala").size} submit_ms=${(submitted-start)/1e6} total_ms=${(end-start)/1e6} items=${ready.session.items.size}")
            }
        } finally { a.close(); parent.cancel() }
    }
}
