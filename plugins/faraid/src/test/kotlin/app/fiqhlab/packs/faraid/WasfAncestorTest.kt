package app.fiqhlab.packs.faraid

import org.junit.Assert.*
import org.junit.Test

/** Synthetic ambiguity regressions; no holdout examples or shipping claim. */
class WasfAncestorTest {
    private fun parse(s: String) = WasfParserEn.parse(s)
    private fun unknown(s: String, count: Int?) {
        val d = parse(s)
        assertEquals(s, emptyMap<Heir, Int>(), d.heirs)
        assertNull(s, d.deceased)
        val a = d.asks.single { it.code == WasfAskCode.UNKNOWN_RELATIVE }
        assertTrue(s, a.options.isEmpty())
        assertEquals(s, count, a.count)
    }
    @Test fun singularAndPluralStayAmbiguous() {
        unknown("An ancestor", 1)
        unknown("Ancestors", null)
        unknown("Three ancestors", 3)
    }
    @Test fun sexAndSideDoNotInventAnHeirOrDeceasedSex() {
        for (s in listOf("A female ancestor", "A male ancestor", "A maternal ancestor", "A paternal ancestor")) unknown(s, 1)
    }
    @Test fun possessiveChainDoesNotFillDescendantAsOwnChild() {
        for (s in listOf("An ancestor's son", "An ancestor’s daughter", "The son of an ancestor", "The ancestors' son", "The ancestors’ daughter")) unknown(s, 1)
    }
    @Test fun nestedCountsCannotEscapeAmbiguousAncestorChains() {
        for ((s, c) in listOf(
            "An ancestor's two sons" to 2,
            "An ancestor's 2 sons" to 2,
            "Two ancestors' three daughters" to 3,
            "A son of two ancestors" to 1,
            "A son of 2 ancestors" to 1,
            "An ancestor's son's two daughters" to 2,
            "An ancestor's 100 sons" to null,
            "An ancestor's one hundred sons" to null,
            "A son of one hundred ancestors" to 1,
            "Two ancestors' 3 daughters" to 3
        )) unknown(s, c)
    }
    @Test fun negationDoesNotAskOrFill() {
        for (s in listOf("No ancestors", "Without an ancestor", "Neither ancestor")) {
            val d = parse(s)
            assertTrue(s, d.heirs.isEmpty())
            assertFalse(s, d.asks.any { it.code == WasfAskCode.UNKNOWN_RELATIVE })
        }
    }
    @Test fun clauseBoundaryPreservesAdjacentHeirs() {
        val d = parse("No ancestors. A daughter and an ancestor")
        assertEquals(mapOf(Heir.DAUGHTER to 1), d.heirs)
        assertEquals(1, d.asks.count { it.code == WasfAskCode.UNKNOWN_RELATIVE })
        val adjacent = parse("An ancestor, two sons and a daughter")
        assertEquals(mapOf(Heir.SON to 2, Heir.DAUGHTER to 1), adjacent.heirs)
        assertEquals(1, adjacent.asks.count { it.code == WasfAskCode.UNKNOWN_RELATIVE })
    }
    @Test fun quotedAncestorsAtListAndSentenceBoundariesRemainMentions() {
        for (s in listOf("An 'ancestor' and a son", "'ancestors' and a son", "'female ancestors' and a son", "'ancestors'. A son")) {
            val d = parse(s)
            assertEquals(s, mapOf(Heir.SON to 1), d.heirs)
            assertEquals(s, 1, d.asks.count { it.code == WasfAskCode.UNKNOWN_RELATIVE })
        }
    }
    @Test fun wordBoundariesDoNotMatchRelatedWords() {
        for (s in listOf("ancestral", "ancestry", "ancestorhood")) {
            val d = parse(s)
            assertTrue(d.heirs.isEmpty())
            assertFalse(s, d.asks.any { it.code == WasfAskCode.UNKNOWN_RELATIVE })
        }
    }
}
