import unittest

from fiqhlab_factory.guards import check_decisions, check_invariants, check_state


class DecisionGuardTest(unittest.TestCase):
    def test_accepts_sequential(self):
        self.assertEqual([], check_decisions("- **D-000** a\n- **D-001** b\n"))

    def test_rejects_duplicate(self):
        self.assertTrue(check_decisions("- **D-000** a\n- **D-000** b\n"))

    def test_rejects_gap(self):
        self.assertTrue(check_decisions("- **D-000** a\n- **D-002** b\n"))

    def test_rejects_disorder(self):
        self.assertTrue(check_decisions("- **D-001** a\n- **D-000** b\n"))


class OtherGuardsTest(unittest.TestCase):
    def test_invariants_contiguous(self):
        self.assertEqual([], check_invariants("| INV-01 | a\n| INV-02 | b\n"))
        self.assertTrue(check_invariants("| INV-01 | a\n| INV-03 | b\n"))

    def test_state_sections(self):
        self.assertTrue(check_state("DONE CURRENT NEXT"))
        self.assertEqual([], check_state("DONE CURRENT NEXT BLOCKED DEFERRED"))


if __name__ == "__main__":
    unittest.main()
