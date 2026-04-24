"""
test_scscn.py
=============
Comprehensive test suite for the SCS-CN runoff calculation module.

Tests cover:
    - All physical boundary conditions
    - Textbook verification case
    - Constraint: Q ≤ P for every test case
    - Edge cases for CN extremes (CN=100, CN near 0)
    - Input validation (invalid P, invalid CN)

Run with:
    python test_scscn.py
or (if pytest is installed):
    pytest test_scscn.py -v
"""

import math
import sys
import unittest

# Make sure the module is importable from the same directory
sys.path.insert(0, ".")
from scscn_runoff import calculate_runoff, calculate_s, calculate_initial_abstraction


class TestCalculateS(unittest.TestCase):
    """Tests for the calculate_s helper function."""

    def test_typical_cn_80(self):
        """S for CN=80 should be 63.5 mm (textbook value)."""
        self.assertAlmostEqual(calculate_s(80), 63.5, places=4)

    def test_cn_100_gives_zero_S(self):
        """CN=100 (impervious) → S = 0."""
        self.assertEqual(calculate_s(100), 0.0)

    def test_cn_raises_on_zero(self):
        """CN=0 is physically undefined → ValueError."""
        with self.assertRaises(ValueError):
            calculate_s(0)

    def test_cn_raises_on_negative(self):
        """Negative CN → ValueError."""
        with self.assertRaises(ValueError):
            calculate_s(-10)

    def test_cn_raises_above_100(self):
        """CN > 100 is physically impossible → ValueError."""
        with self.assertRaises(ValueError):
            calculate_s(101)


class TestCalculateInitialAbstraction(unittest.TestCase):
    """Tests for the calculate_initial_abstraction helper."""

    def test_ia_for_cn_80(self):
        """Ia for CN=80 → S=63.5 → Ia = 0.2 × 63.5 = 12.7 mm."""
        S = calculate_s(80)
        self.assertAlmostEqual(calculate_initial_abstraction(S), 12.7, places=4)

    def test_ia_is_zero_for_zero_S(self):
        """Ia = 0 when S = 0 (impervious surface)."""
        self.assertEqual(calculate_initial_abstraction(0.0), 0.0)


class TestCalculateRunoff(unittest.TestCase):
    """Main tests for calculate_runoff(P, CN)."""

    # ── Boundary Condition Tests ────────────────────────────────────────────

    def test_BC1_zero_rainfall(self):
        """BC-1: P = 0 → Q = 0 (no rain, no runoff)."""
        Q = calculate_runoff(0, 75)
        self.assertEqual(Q, 0.0, msg="Zero rainfall must produce zero runoff.")

    def test_BC2_P_less_than_Ia(self):
        """BC-2: P < Ia → Q = 0 (rainfall doesn't exceed initial abstraction)."""
        # CN=80 → S=63.5, Ia=12.7; choose P=5 (< 12.7)
        Q = calculate_runoff(5, 80)
        self.assertEqual(Q, 0.0, msg="Rainfall below Ia must produce zero runoff.")

    def test_BC3_P_equals_Ia(self):
        """BC-3: P = Ia → Q = 0 (boundary: exactly at initial abstraction)."""
        S  = calculate_s(80)
        Ia = calculate_initial_abstraction(S)
        Q  = calculate_runoff(Ia, 80)
        self.assertEqual(Q, 0.0, msg="Runoff at P = Ia must be zero.")

    def test_BC4_normal_case_P50_CN80(self):
        """BC-4: Textbook case P=50 mm, CN=80 → Q ≈ 13.8 mm."""
        Q = calculate_runoff(50, 80)
        self.assertAlmostEqual(Q, 13.8, delta=0.05,
                               msg="Textbook result: Q ≈ 13.8 mm for P=50, CN=80.")

    def test_BC5_maximum_CN_impervious(self):
        """BC-5: CN=100 (impervious) → Q = P (all rain becomes runoff)."""
        P = 50.0
        Q = calculate_runoff(P, 100)
        self.assertAlmostEqual(Q, P, places=6,
                               msg="Impervious surface (CN=100): Q must equal P.")

    def test_BC6_Q_never_exceeds_P(self):
        """BC-6: Q ≤ P for all test configurations."""
        test_cases = [
            (0, 75), (5, 80), (12.7, 80), (50, 80),
            (50, 100), (100, 60), (200, 95), (1000, 90),
        ]
        for P, CN in test_cases:
            with self.subTest(P=P, CN=CN):
                Q = calculate_runoff(P, CN)
                self.assertLessEqual(
                    Q, P + 1e-9,
                    msg=f"Q={Q:.4f} exceeds P={P} for CN={CN}."
                )

    # ── Additional Physical Correctness Tests ───────────────────────────────

    def test_higher_CN_produces_more_runoff(self):
        """Higher CN → higher runoff for the same rainfall."""
        P = 50.0
        CN_values = [60, 70, 80, 90, 95, 100]
        Q_values  = [calculate_runoff(P, CN) for CN in CN_values]

        for i in range(len(Q_values) - 1):
            self.assertLessEqual(
                Q_values[i], Q_values[i + 1],
                msg=f"Q(CN={CN_values[i]}) should be ≤ Q(CN={CN_values[i+1]})."
            )

    def test_more_rain_more_runoff_for_fixed_CN(self):
        """Increasing rainfall should produce non-decreasing runoff."""
        CN = 80
        P_range = [0, 5, 13, 20, 50, 100, 200]
        Q_values = [calculate_runoff(P, CN) for P in P_range]

        for i in range(len(Q_values) - 1):
            self.assertLessEqual(
                Q_values[i], Q_values[i + 1] + 1e-9,
                msg=f"Runoff should be non-decreasing with rainfall."
            )

    def test_Q_is_non_negative(self):
        """Q must never be negative."""
        for P in [0, 1, 10, 50, 100]:
            for CN in [60, 75, 80, 90, 100]:
                with self.subTest(P=P, CN=CN):
                    Q = calculate_runoff(P, CN)
                    self.assertGreaterEqual(Q, 0.0,
                                            msg=f"Q must be ≥ 0 (P={P}, CN={CN}).")

    def test_large_rainfall_approaches_P(self):
        """For very large P, Q should approach P (retention becomes negligible)."""
        P  = 10_000.0   # extremely large rainfall
        CN = 80
        Q  = calculate_runoff(P, CN)
        ratio = Q / P
        self.assertGreater(ratio, 0.99,
                           msg="For very large P, Q/P should approach 1.0.")

    # ── Input Validation Tests ───────────────────────────────────────────────

    def test_negative_rainfall_raises(self):
        """Negative rainfall is physically impossible → ValueError."""
        with self.assertRaises(ValueError):
            calculate_runoff(-1, 80)

    def test_cn_zero_raises(self):
        """CN=0 is undefined → ValueError."""
        with self.assertRaises(ValueError):
            calculate_runoff(50, 0)

    def test_cn_above_100_raises(self):
        """CN > 100 is undefined → ValueError."""
        with self.assertRaises(ValueError):
            calculate_runoff(50, 110)

    def test_cn_negative_raises(self):
        """Negative CN → ValueError."""
        with self.assertRaises(ValueError):
            calculate_runoff(50, -5)


# ── Test Runner ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  SCS-CN Runoff — Test Suite")
    print("=" * 60)

    loader = unittest.TestLoader()
    suite  = loader.loadTestsFromModule(sys.modules[__name__])
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print("\n" + "=" * 60)
    total  = result.testsRun
    passed = total - len(result.failures) - len(result.errors)
    print(f"  Results: {passed}/{total} tests passed")
    if result.wasSuccessful():
        print("  ✅  ALL TESTS PASSED — Physical constraints verified!")
    else:
        print("  ❌  Some tests FAILED — see details above.")
    print("=" * 60)
