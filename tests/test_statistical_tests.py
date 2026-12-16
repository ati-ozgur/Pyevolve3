from unittest import TestCase

from pyevolve import statistical_tests

# Scores of four algorithms on 14 problems (higher is better), made up
# so that the average ranks are those of the worked example in Demšar (2006), Section 3.2.4:
# 3.143, 2.000, 2.893, 1.964 (rank sums 44, 28, 40.5, 27.5)
DEMSAR_ALGORITHMS = ("C4.5", "C4.5+m", "C4.5+cf", "C4.5+m+cf")
DEMSAR_AUC = {
    "p01": (0.763, 0.768, 0.771, 0.798),
    "p02": (0.599, 0.591, 0.590, 0.569),
    "p03": (0.954, 0.971, 0.968, 0.967),
    "p04": (0.628, 0.661, 0.654, 0.657),
    "p05": (0.882, 0.888, 0.886, 0.898),
    "p06": (0.936, 0.931, 0.916, 0.931),
    "p07": (0.661, 0.668, 0.609, 0.685),
    "p08": (0.583, 0.583, 0.563, 0.625),
    "p09": (0.775, 0.838, 0.866, 0.875),
    "p10": (1.000, 1.000, 1.000, 1.000),
    "p11": (0.940, 0.962, 0.965, 0.962),
    "p12": (0.619, 0.666, 0.614, 0.669),
    "p13": (0.972, 0.981, 0.976, 0.975),
    "p14": (0.957, 0.978, 0.946, 0.970),
}
DEMSAR_AVERAGE_RANKS = {"C4.5": 44 / 14, "C4.5+m": 28 / 14, "C4.5+cf": 40.5 / 14, "C4.5+m+cf": 27.5 / 14}


def demsar_table():
    return {problem: dict(zip(DEMSAR_ALGORITHMS, scores)) for problem, scores in DEMSAR_AUC.items()}


class RankingTestCase(TestCase):
    def test_rank_values_ties_get_average_rank(self):
        self.assertEqual(statistical_tests.rank_values([10, 30, 20, 20]), [1.0, 4.0, 2.5, 2.5])
        self.assertEqual(statistical_tests.rank_values([10, 30, 20, 20], minimize=False), [4.0, 1.0, 2.5, 2.5])
        self.assertEqual(statistical_tests.rank_values([5, 5, 5]), [2.0, 2.0, 2.0])

    def test_average_ranks_demsar_example(self):
        result = statistical_tests.average_ranks(demsar_table(), minimize=False)
        for algorithm, rank in DEMSAR_AVERAGE_RANKS.items():
            self.assertAlmostEqual(result.average_ranks[algorithm], rank)
        self.assertAlmostEqual(result.average_ranks["C4.5+cf"], 2.893, places=3)
        self.assertEqual(len(result.problems), 14)
        self.assertEqual(result.dropped_problems, {})

    def test_average_ranks_drops_incomplete_problems(self):
        table = {"p1": {"A": 1, "B": 2}, "p2": {"A": 2, "B": 1}, "p3": {"A": 1}}
        result = statistical_tests.average_ranks(table)
        self.assertEqual(result.problems, ["p1", "p2"])
        self.assertEqual(result.dropped_problems, {"p3": ["B"]})
        self.assertEqual(result.average_ranks, {"A": 1.5, "B": 1.5})

    def test_average_ranks_needs_two_algorithms_and_problems(self):
        with self.assertRaises(ValueError):
            statistical_tests.average_ranks({"p1": {"A": 1}, "p2": {"A": 2}})
        with self.assertRaises(ValueError):
            statistical_tests.average_ranks({"p1": {"A": 1, "B": 2}})


class StatisticsTestCase(TestCase):
    def test_friedman_demsar_example(self):
        friedman = statistical_tests.friedman_test(DEMSAR_AVERAGE_RANKS.values(), 14)
        self.assertAlmostEqual(friedman.chi2, 9.28, places=2)
        self.assertAlmostEqual(friedman.f_statistic, 3.69, places=2)
        # F(3, 39) critical value at 0.05 is 2.85, so the null hypothesis is rejected
        self.assertLess(friedman.f_pvalue, 0.05)
        self.assertLess(friedman.chi2_pvalue, 0.05)

    def test_nemenyi_q_alpha_matches_demsar_table(self):
        table = {
            0.05: (1.960, 2.343, 2.569, 2.728, 2.850, 2.949, 3.031, 3.102, 3.164),
            0.10: (1.645, 2.052, 2.291, 2.459, 2.589, 2.693, 2.780, 2.855, 2.920),
        }
        for alpha, values in table.items():
            for k, value in enumerate(values, start=2):
                with self.subTest(alpha=alpha, k=k):
                    self.assertAlmostEqual(statistical_tests.nemenyi_q_alpha(k, alpha), value, delta=0.0011)

    def test_critical_difference_demsar_example(self):
        self.assertAlmostEqual(statistical_tests.critical_difference(4, 14, 0.05), 1.25, places=2)
        self.assertAlmostEqual(statistical_tests.critical_difference(4, 14, 0.10), 1.12, places=2)

    def test_chi2_and_f_survival_functions(self):
        # chi2 with 2 degrees of freedom: sf(x) = exp(-x / 2)
        self.assertAlmostEqual(statistical_tests.chi2_sf(3.0, 2), 0.22313016, places=7)
        self.assertAlmostEqual(statistical_tests.chi2_sf(0.0, 3), 1.0)
        # F(2, 10): sf(x) = (1 + 2x / 10) ** -5
        self.assertAlmostEqual(statistical_tests.f_sf(10.0, 2, 10), 3.0 ** -5, places=10)
        self.assertEqual(statistical_tests.f_sf(float("inf"), 3, 39), 0.0)


class PairwiseTestCase(TestCase):
    def test_mann_whitney_exact_matches_scipy(self):
        # reference values from scipy.stats.mannwhitneyu(..., method="exact")
        result = statistical_tests.mann_whitney_u([1, 2, 3], [4, 5, 6])
        self.assertEqual((result.u, result.exact), (0.0, True))
        self.assertAlmostEqual(result.pvalue, 0.1)  # the smallest p-value with 3 runs each
        result = statistical_tests.mann_whitney_u([1.1, 2.2, 3.5, 4, 8, 9], [5, 6, 7, 10, 11, 12])
        self.assertEqual(result.u, 6.0)
        self.assertAlmostEqual(result.pvalue, 0.06493506493506493)
        result = statistical_tests.mann_whitney_u(list(range(30)), [x + 10.5 for x in range(30)])
        self.assertTrue(result.exact)
        self.assertAlmostEqual(result.pvalue, 7.215017756201367e-05, places=12)

    def test_mann_whitney_normal_approximation_matches_scipy(self):
        # scipy.stats.mannwhitneyu(..., method="asymptotic") (continuity and tie correction)
        result = statistical_tests.mann_whitney_u(list(range(30)), [x + 10.5 for x in range(30)], exact_limit=0)
        self.assertFalse(result.exact)
        self.assertAlmostEqual(result.pvalue, 0.00012477053789099933, places=12)
        result = statistical_tests.mann_whitney_u([1, 1, 2], [2, 3, 3])  # ties: always the approximation
        self.assertFalse(result.exact)
        self.assertAlmostEqual(result.pvalue, 0.11014892418594699, places=12)
        self.assertEqual(statistical_tests.mann_whitney_u([5, 5], [5, 5]).pvalue, 1.0)
        with self.assertRaises(ValueError):
            statistical_tests.mann_whitney_u([], [1])

    def test_vargha_delaney_a12(self):
        self.assertAlmostEqual(statistical_tests.vargha_delaney_a12([1, 2, 3], [2, 3, 4]), 2 / 9)
        self.assertEqual(statistical_tests.vargha_delaney_a12([1, 2], [1, 2]), 0.5)
        self.assertEqual(statistical_tests.a12_magnitude(0.52), "negligible")
        self.assertEqual(statistical_tests.a12_magnitude(0.4), "small")
        self.assertEqual(statistical_tests.a12_magnitude(0.67), "medium")
        self.assertEqual(statistical_tests.a12_magnitude(0.0), "large")

    def test_holm(self):
        self.assertEqual(statistical_tests.holm([0.01, 0.04, 0.03, 0.005]), [0.03, 0.06, 0.06, 0.02])
        self.assertEqual(statistical_tests.holm([0.5, 0.9]), [1.0, 1.0])
        self.assertEqual(statistical_tests.holm([]), [])


class ControlTestCase(TestCase):
    """Comparisons with a control, Demšar (2006), Section 3.2.2 and Table 5b."""

    def test_inverse_normal_cdf(self):
        self.assertAlmostEqual(statistical_tests.inverse_normal_cdf(0.975), 1.959964, places=6)
        self.assertAlmostEqual(statistical_tests.inverse_normal_cdf(0.5), 0.0, places=10)
        self.assertAlmostEqual(statistical_tests.inverse_normal_cdf(0.05), -1.644854, places=6)
        for p in (0.0, 1.0, -0.1):
            with self.assertRaises(ValueError):
                statistical_tests.inverse_normal_cdf(p)

    def test_bonferroni_dunn_q_alpha_matches_demsar_table(self):
        table = {
            0.05: (1.960, 2.241, 2.394, 2.498, 2.576, 2.638, 2.690, 2.724, 2.773),
            0.10: (1.645, 1.960, 2.128, 2.241, 2.326, 2.394, 2.450, 2.498, 2.539),
        }
        for alpha, values in table.items():
            for k, value in enumerate(values, start=2):
                with self.subTest(alpha=alpha, k=k):
                    # Demšar's table rounds 2.734 (k = 9, alpha = 0.05) to 2.724
                    delta = 0.011 if (alpha, k) == (0.05, 9) else 0.0011
                    self.assertAlmostEqual(statistical_tests.bonferroni_dunn_q_alpha(k, alpha), value, delta=delta)
        with self.assertRaises(ValueError):
            statistical_tests.bonferroni_dunn_q_alpha(1)

    def test_compare_with_control_demsar_example(self):
        # Demšar (2006), Section 3.2.4: control C4.5, SE = sqrt(4 * 5 / (6 * 14)) = 0.488;
        # his z values come from ranks rounded to three decimals, so they differ in the fourth digit.
        result = statistical_tests.compare_with_control(demsar_table(), "C4.5", minimize=False)
        self.assertAlmostEqual(result.standard_error, 0.488, places=3)
        self.assertAlmostEqual(result.bonferroni_dunn_cd, 1.17, places=2)
        tests = {test.algorithm: test for test in result.tests}
        self.assertEqual([test.algorithm for test in result.tests], ["C4.5+m+cf", "C4.5+m", "C4.5+cf"])
        self.assertAlmostEqual(tests["C4.5+m+cf"].z, -2.416, delta=0.002)
        self.assertAlmostEqual(tests["C4.5+m"].z, -2.342, delta=0.002)
        self.assertAlmostEqual(tests["C4.5+cf"].z, -0.512, delta=0.002)
        self.assertAlmostEqual(tests["C4.5+m+cf"].pvalue, 0.016, delta=0.002)
        self.assertAlmostEqual(tests["C4.5+m"].pvalue, 0.019, delta=0.002)
        self.assertAlmostEqual(tests["C4.5+cf"].pvalue, 0.607, delta=0.002)
        # Holm: 0.016 < 0.05 / 3 and 0.019 < 0.05 / 2 are rejected, 0.607 is not
        self.assertEqual([test.holm_significant for test in result.tests], [True, True, False])
        self.assertEqual([test.result for test in result.tests], ["control worse", "control worse", "no difference"])
        # Bonferroni-Dunn: of the differences 1.179 and 1.143 only 1.179 reaches CD = 1.168
        self.assertEqual([test.bonferroni_dunn_significant for test in result.tests], [True, False, False])
        report = statistical_tests.format_control_report(result)
        self.assertIn("control C4.5", report)
        self.assertIn("Bonferroni-Dunn CD (alpha = 0.05) = 1.168", report)

    def test_compare_with_control_better_control_and_errors(self):
        result = statistical_tests.compare_with_control(demsar_table(), "C4.5+m+cf", minimize=False)
        self.assertEqual({test.algorithm: test.result for test in result.tests},
                         {"C4.5+m": "no difference", "C4.5+cf": "no difference", "C4.5": "control better"})
        self.assertTrue(all(test.rank_difference > 0 for test in result.tests))
        with self.assertRaises(ValueError):
            statistical_tests.compare_with_control(demsar_table(), "C5.0")


class PValueFormatTestCase(TestCase):
    def test_tiny_pvalues_are_not_zero(self):
        self.assertEqual(statistical_tests.format_pvalue(0.0), "< 1e-300")
        self.assertEqual(statistical_tests.format_pvalue(3.72e-319), "< 1e-300")
        self.assertEqual(statistical_tests.format_pvalue(0.01234), "0.0123")
        self.assertEqual(statistical_tests.format_pvalue(2e-12, 4), "2e-12")
        self.assertEqual(statistical_tests.p_equals(0.0), "p < 1e-300")
        self.assertEqual(statistical_tests.p_equals(0.5), "p = 0.5")
