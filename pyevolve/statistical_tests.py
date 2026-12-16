"""
Statistical tests for comparing algorithms (pure Python, no scipy).

Over several problems (datasets), the way Demšar (2006) describes: the algorithms are ranked within each problem (``average_ranks``) and the Friedman test (``friedman_test``) checks whether the average ranks differ at all; then a post-hoc test:

- all pairs: the Nemenyi test (``critical_difference``), drawn as a critical difference diagram by ``pyevolve.cd_diagram`` and ``pyevolve.graph.graph_cd_diagram``;
- every algorithm against one control (``compare_with_control``, Demšar 2006, Section 3.2.2): Holm's step-down procedure and the Bonferroni-Dunn test on the same average ranks, k - 1 comparisons instead of the k (k - 1) / 2 of the Nemenyi test, so with more power.

On one problem (repeated runs of two algorithms): the Mann-Whitney U test (``mann_whitney_u``), the Holm correction for several tests (``holm``) and the Vargha-Delaney effect size A12 (``vargha_delaney_a12``).

The p-values and critical values come from distributions computed here (``chi2_sf``, ``f_sf``, ``inverse_normal_cdf``, ``nemenyi_q_alpha``, ``bonferroni_dunn_q_alpha``), so the module needs no third-party package.
The scores come as a ``{problem: {algorithm: score}}`` table, e.g. from ``pyevolve.score_loaders.build_score_table``.

References: J. Demšar, "Statistical Comparisons of Classifiers over Multiple Data Sets", Journal of Machine Learning Research 7 (2006) 1-30; A. Vargha, H. D. Delaney, "A Critique and Improvement of the CL Common Language Effect Size Statistics of McGraw and Wong", Journal of Educational and Behavioral Statistics 25 (2000) 101-132; S. Holm, "A Simple Sequentially Rejective Multiple Test Procedure", Scandinavian Journal of Statistics 6 (1979) 65-70.
"""  # noqa: E501

import functools
import math
from collections import namedtuple

RankResult = namedtuple("RankResult", ["average_ranks", "problems", "dropped_problems"])
RankResult.__doc__ = """Result of ``average_ranks``.

- `average_ranks`: ``{algorithm: average rank}``, rank 1 is the best
- `problems`: the problems used for ranking (those with a score for every algorithm)
- `dropped_problems`: ``{problem: [missing algorithms]}`` for the problems left out
"""

FriedmanResult = namedtuple("FriedmanResult", ["chi2", "chi2_pvalue", "f_statistic", "f_pvalue"])
FriedmanResult.__doc__ = """Result of ``friedman_test``.

- `chi2`, `chi2_pvalue`: Friedman statistic, chi-square distributed with k-1 degrees of freedom
- `f_statistic`, `f_pvalue`: Iman-Davenport statistic, F distributed with k-1 and (k-1)(N-1)
  degrees of freedom (less conservative, the one Demšar recommends)
"""


# ---------------------------------------------------------------------------
# Ranks
# ---------------------------------------------------------------------------

def rank_values(values, minimize=True):
    """Rank *values*, 1 for the best; ties get the average of the ranks they span.

    >>> rank_values([10, 30, 20, 20])
    [1.0, 4.0, 2.5, 2.5]
    """
    order = sorted(range(len(values)), key=lambda i: values[i], reverse=not minimize)
    ranks = [0.0] * len(values)
    position = 0
    while position < len(order):
        end = position
        while end + 1 < len(order) and values[order[end + 1]] == values[order[position]]:
            end += 1
        tied_rank = (position + end) / 2.0 + 1.0
        for i in order[position:end + 1]:
            ranks[i] = tied_rank
        position = end + 1
    return ranks


def average_ranks(table, minimize=True):
    """Average rank of every algorithm over the problems of *table*.

    Problems without a score for every algorithm are left out (see ``dropped_problems``).

    ### Parameters

    - `table`: ``{problem: {algorithm: score}}`` as made by ``build_score_table``
    - `minimize`: True if a lower score is better

    ### Returns

    A ``RankResult(average_ranks, problems, dropped_problems)``.
    """
    algorithms = sorted({algorithm for by_algorithm in table.values() for algorithm in by_algorithm})
    if len(algorithms) < 2:
        raise ValueError("Ranking needs at least two algorithms, found: %s" % (algorithms,))
    dropped = {}
    problems = []
    rank_sums = dict.fromkeys(algorithms, 0.0)
    for problem in sorted(table):
        missing = [algorithm for algorithm in algorithms if algorithm not in table[problem]]
        if missing:
            dropped[problem] = missing
            continue
        problems.append(problem)
        ranks = rank_values([table[problem][algorithm] for algorithm in algorithms], minimize)
        for algorithm, rank in zip(algorithms, ranks):
            rank_sums[algorithm] += rank
    if len(problems) < 2:
        raise ValueError("Ranking needs at least two problems with a score for every algorithm, found %d"
                         " (problems missing algorithms: %s)" % (len(problems), dropped))
    return RankResult({algorithm: rank_sums[algorithm] / len(problems) for algorithm in algorithms},
                      problems, dropped)


# ---------------------------------------------------------------------------
# Distributions (pure Python, no scipy)
# ---------------------------------------------------------------------------

def _regularized_gamma_q(a, x):
    """Upper regularized incomplete gamma function Q(a, x) (Numerical Recipes gser / gcf)."""
    if x <= 0:
        return 1.0
    log_prefactor = -x + a * math.log(x) - math.lgamma(a)
    if x < a + 1.0:
        term = total = 1.0 / a
        n = a
        for _ in range(1000):
            n += 1.0
            term *= x / n
            total += term
            if abs(term) < abs(total) * 1e-15:
                break
        return max(0.0, 1.0 - total * math.exp(log_prefactor))
    tiny = 1e-300
    b = x + 1.0 - a
    c = 1.0 / tiny
    d = 1.0 / b
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        d = tiny if abs(d) < tiny else d
        c = b + an / c
        c = tiny if abs(c) < tiny else c
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    return math.exp(log_prefactor) * h


def chi2_sf(x, df):
    """Survival function P(X > x) of the chi-square distribution with *df* degrees of freedom."""
    return _regularized_gamma_q(df / 2.0, x / 2.0)


def _beta_continued_fraction(a, b, x):
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    d = tiny if abs(d) < tiny else d
    d = 1.0 / d
    h = d
    for m in range(1, 1000):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = tiny if abs(d) < tiny else d
        c = 1.0 + aa / c
        c = tiny if abs(c) < tiny else c
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = tiny if abs(d) < tiny else d
        c = 1.0 + aa / c
        c = tiny if abs(c) < tiny else c
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    return h


def _regularized_beta(a, b, x):
    """Regularized incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    log_front = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(log_front) * _beta_continued_fraction(a, b, x) / a
    return 1.0 - math.exp(log_front) * _beta_continued_fraction(b, a, 1.0 - x) / b


def f_sf(x, df1, df2):
    """Survival function P(X > x) of the F distribution with *df1*, *df2* degrees of freedom."""
    if x <= 0:
        return 1.0
    if math.isinf(x):
        return 0.0
    return _regularized_beta(df2 / 2.0, df1 / 2.0, df2 / (df2 + df1 * x))


def _normal_cdf(z):
    return 0.5 * math.erfc(-z / math.sqrt(2.0))


def inverse_normal_cdf(p):
    """The z with ``P(Z <= z) = p`` for a standard normal Z (bisection on the normal CDF, to about 1e-12)."""
    if not 0.0 < p < 1.0:
        raise ValueError("p must be between 0 and 1")
    low, high = -40.0, 40.0
    for _ in range(200):
        middle = (low + high) / 2.0
        if _normal_cdf(middle) < p:
            low = middle
        else:
            high = middle
        if high - low < 1e-13:
            break
    return (low + high) / 2.0


def _range_cdf(q, k, steps=2000, limit=8.0):
    """P(range of k independent standard normals <= q): k * integral phi(z) (Phi(z+q) - Phi(z))^(k-1) dz."""
    h = 2.0 * limit / steps
    total = 0.0
    for i in range(steps + 1):
        z = -limit + i * h
        weight = 1 if i in (0, steps) else (4 if i % 2 else 2)
        density = math.exp(-0.5 * z * z) / math.sqrt(2.0 * math.pi)
        total += weight * density * (_normal_cdf(z + q) - _normal_cdf(z)) ** (k - 1)
    return min(1.0, k * total * h / 3.0)


_Q_ALPHA_CACHE = {}


def nemenyi_q_alpha(k, alpha=0.05):
    """Critical value q_alpha of the two-tailed Nemenyi test for *k* algorithms.

    It is the upper *alpha* quantile of the studentized range statistic for *k* groups and infinite degrees of freedom, divided by sqrt(2) (Demšar 2006, Table 5a; e.g. 2.569 for k=4, alpha=0.05).
    """  # noqa: E501
    if k < 2:
        raise ValueError("k must be at least 2")
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must be between 0 and 1")
    key = (k, alpha)
    if key not in _Q_ALPHA_CACHE:
        target = 1.0 - alpha
        low, high = 0.0, 20.0
        for _ in range(60):
            middle = (low + high) / 2.0
            if _range_cdf(middle, k) < target:
                low = middle
            else:
                high = middle
        _Q_ALPHA_CACHE[key] = (low + high) / 2.0 / math.sqrt(2.0)
    return _Q_ALPHA_CACHE[key]


# ---------------------------------------------------------------------------
# Tests over several problems
# ---------------------------------------------------------------------------

def friedman_test(average_rank_values, n_problems):
    """Friedman test on the average ranks of k algorithms over *n_problems* problems.

    ### Parameters

    - `average_rank_values`: the average ranks (a list, or the values of ``RankResult.average_ranks``)
    - `n_problems`: N, the number of problems the ranks were averaged over

    ### Returns

    A ``FriedmanResult(chi2, chi2_pvalue, f_statistic, f_pvalue)``.
    """
    ranks = list(average_rank_values)
    k = len(ranks)
    n = n_problems
    chi2 = 12.0 * n / (k * (k + 1)) * (sum(r * r for r in ranks) - k * (k + 1) ** 2 / 4.0)
    chi2 = max(chi2, 0.0)
    denominator = n * (k - 1) - chi2
    f_statistic = (n - 1) * chi2 / denominator if denominator > 0 else math.inf
    return FriedmanResult(chi2, chi2_sf(chi2, k - 1), f_statistic, f_sf(f_statistic, k - 1, (k - 1) * (n - 1)))


def critical_difference(k, n_problems, alpha=0.05):
    """Nemenyi critical difference ``q_alpha * sqrt(k (k + 1) / (6 N))``.

    ### Parameters

    - `k`: number of algorithms
    - `n_problems`: N, number of problems
    - `alpha`: significance level
    """
    return nemenyi_q_alpha(k, alpha) * math.sqrt(k * (k + 1) / (6.0 * n_problems))


# ---------------------------------------------------------------------------
# Multiple testing
# ---------------------------------------------------------------------------

#: p-values below this are printed as ``< 1e-300``:
#: the distribution functions lose their precision there and may return 0 or a subnormal number
PVALUE_FLOOR = 1e-300


def format_pvalue(pvalue, digits=3):
    """``0.01234`` -> ``"0.0123"``; below :data:`PVALUE_FLOOR` (also 0) ``"< 1e-300"``, never ``"0"``."""
    return f"< {PVALUE_FLOOR:g}" if pvalue < PVALUE_FLOOR else f"{pvalue:.{digits}g}"


def p_equals(pvalue, digits=3):
    """``"p = 0.0123"``, or ``"p < 1e-300"`` (:func:`format_pvalue`)."""
    text = format_pvalue(pvalue, digits)
    return f"p {text}" if text.startswith("<") else f"p = {text}"


def holm(pvalues):
    """Holm-adjusted p-values of several tests, in the order given (compare each with alpha)."""
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    adjusted = [0.0] * len(pvalues)
    running = 0.0
    for position, index in enumerate(order):
        running = max(running, min(1.0, (len(pvalues) - position) * pvalues[index]))
        adjusted[index] = running
    return adjusted


# ---------------------------------------------------------------------------
# Comparisons with a control (Demšar 2006, Section 3.2.2)
# ---------------------------------------------------------------------------

def bonferroni_dunn_q_alpha(k, alpha=0.05):
    """Critical value of the two-tailed Bonferroni-Dunn test of a control against the other *k* - 1 algorithms.

    It is the normal quantile ``z(1 - alpha / (2 (k - 1)))`` (Demšar 2006, Table 5b; e.g. 2.394 for k=4, alpha=0.05).
    """
    if k < 2:
        raise ValueError("k must be at least 2")
    if not 0.0 < alpha < 1.0:
        raise ValueError("alpha must be between 0 and 1")
    return inverse_normal_cdf(1.0 - alpha / (2.0 * (k - 1)))


def bonferroni_dunn_cd(k, n_problems, alpha=0.05):
    """Bonferroni-Dunn critical difference ``q_alpha * sqrt(k (k + 1) / (6 N))``: an algorithm whose average rank differs from the control's by at least this much is significantly different from the control."""  # noqa: E501
    return bonferroni_dunn_q_alpha(k, alpha) * math.sqrt(k * (k + 1) / (6.0 * n_problems))


ControlTest = namedtuple("ControlTest", ["algorithm", "average_rank", "rank_difference", "z", "pvalue", "p_holm",
                                         "holm_significant", "bonferroni_dunn_significant", "result"])
ControlTest.__doc__ = """One algorithm compared with the control (``compare_with_control``).

- `average_rank`: the algorithm's average rank (1 = best)
- `rank_difference`: its average rank minus the control's (positive: the control is ranked better)
- `z`, `pvalue`: ``z = rank_difference / sqrt(k (k + 1) / (6 N))`` and its two-sided p-value
- `p_holm`: the p-value after Holm's step-down correction over the k - 1 comparisons with the control
- `holm_significant`: ``p_holm <= alpha``
- `bonferroni_dunn_significant`: ``|rank_difference| >= `` the Bonferroni-Dunn critical difference
- `result`: by Holm, ``"control better"``, ``"control worse"`` or ``"no difference"``
"""

ControlResult = namedtuple("ControlResult", ["control", "average_ranks", "problems", "dropped_problems", "friedman",
                                             "alpha", "standard_error", "bonferroni_dunn_cd", "tests"])
ControlResult.__doc__ = """Result of ``compare_with_control``: the control, the ``RankResult`` fields, `friedman` (``FriedmanResult``), `alpha`, `standard_error` (``sqrt(k (k + 1) / (6 N))``), `bonferroni_dunn_cd` and `tests` (one ``ControlTest`` per other algorithm, best average rank first).

Demšar (2006) applies the post-hoc tests only when the Friedman test rejects the null hypothesis (``friedman.f_pvalue <= alpha``); the tests are computed anyway, the caller decides.
"""  # noqa: E501


def compare_with_control(table, control, minimize=True, alpha=0.05):
    """Compare every algorithm with one control algorithm over several problems (Demšar 2006, Section 3.2.2).

    The algorithms are ranked within every problem (``average_ranks``) and the Friedman test checks the ranks; then every other algorithm is compared with the control by ``z = (R_i - R_control) / sqrt(k (k + 1) / (6 N))`` with two post-hoc procedures:

    - Holm's step-down procedure on the two-sided p-values of the k - 1 comparisons (``holm``), which Demšar recommends as the more powerful one
    - the Bonferroni-Dunn test: a difference of average ranks of at least ``bonferroni_dunn_cd`` is significant (the control's CD in a diagram)

    Only the k - 1 comparisons with the control are corrected for, not all k (k - 1) / 2 pairs, so these tests have more power than the Nemenyi test when the question is "the control against the others".

    ### Parameters

    - `table`: ``{problem: {algorithm: score}}`` (``build_score_table``); problems without a score for every algorithm are left out
    - `control`: the control algorithm, a key of the inner dicts
    - `minimize`: True if a lower score is better
    - `alpha`: significance level

    ### Returns

    A ``ControlResult``.
    """  # noqa: E501
    ranked = average_ranks(table, minimize)
    ranks = ranked.average_ranks
    if control not in ranks:
        raise ValueError(f"control {control!r} has no score on every problem")
    k, n = len(ranks), len(ranked.problems)
    friedman = friedman_test(ranks.values(), n)
    standard_error = math.sqrt(k * (k + 1) / (6.0 * n))
    cd = bonferroni_dunn_cd(k, n, alpha)
    others = sorted((name for name in ranks if name != control), key=lambda name: (ranks[name], name))
    differences = [ranks[name] - ranks[control] for name in others]
    zs = [difference / standard_error for difference in differences]
    pvalues = [min(1.0, 2.0 * (1.0 - _normal_cdf(abs(z)))) for z in zs]
    tests = []
    for name, difference, z, pvalue, adjusted in zip(others, differences, zs, pvalues, holm(pvalues)):
        significant = adjusted <= alpha
        result = "no difference" if not significant else ("control better" if difference > 0 else "control worse")
        tests.append(ControlTest(name, ranks[name], difference, z, pvalue, adjusted, significant,
                                 abs(difference) >= cd, result))
    return ControlResult(control, ranks, ranked.problems, ranked.dropped_problems, friedman, alpha, standard_error,
                         cd, tests)


def format_control_report(result):
    """A plain-text summary of a ``ControlResult`` (Friedman test, Bonferroni-Dunn CD, every comparison with Holm)."""
    k, n = len(result.average_ranks), len(result.problems)
    friedman = result.friedman
    lines = [f"{k} algorithms, {n} problems, control {result.control} (average rank "
             f"{result.average_ranks[result.control]:.3f})",
             f"Friedman chi2 = {friedman.chi2:.4f}, {p_equals(friedman.chi2_pvalue, 4)}; Iman-Davenport "
             f"F = {friedman.f_statistic:.4f}, {p_equals(friedman.f_pvalue, 4)}"]
    if friedman.f_pvalue > result.alpha:
        lines.append(f"  The ranks do not differ significantly (p > {result.alpha:g}): the post-hoc tests are not "
                     "meaningful.")
    lines.append(f"Bonferroni-Dunn CD (alpha = {result.alpha:g}) = {result.bonferroni_dunn_cd:.3f}")
    width = max(len(test.algorithm) for test in result.tests)
    for test in result.tests:
        lines.append(f"  {test.algorithm:<{width}}  rank {test.average_rank:.3f}  diff {test.rank_difference:+.3f}  "
                     f"z {test.z:+.3f}  p {format_pvalue(test.pvalue, 4)}  "
                     f"Holm p {format_pvalue(test.p_holm, 4)}  {test.result}"
                     f"{'' if test.bonferroni_dunn_significant else '  (within the Bonferroni-Dunn CD)'}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Pairwise tests on one problem (repeated runs of two algorithms)
# ---------------------------------------------------------------------------

MannWhitneyResult = namedtuple("MannWhitneyResult", ["u", "pvalue", "exact"])
MannWhitneyResult.__doc__ = """Result of ``mann_whitney_u``.

- `u`: the U statistic of the first sample (number of pairs in which it is larger, ties count 1/2)
- `pvalue`: two-sided p-value
- `exact`: True if the p-value comes from the exact distribution of U, False for the normal approximation
"""


@functools.lru_cache(maxsize=None)
def _u_counts(n1, n2):
    """Number of arrangements of two samples of sizes n1, n2 (no ties) giving each U = 0 ... n1 * n2."""
    # counts[m][u] for the current n: arrangements of m first-sample and n second-sample values with U = u
    counts = [[1] + [0] * (n1 * n2) for _ in range(n1 + 1)]  # n = 0: U is always 0
    for n in range(1, n2 + 1):
        new = [[1] + [0] * (n1 * n2)]  # m = 0
        for m in range(1, n1 + 1):
            # the largest value belongs to the first sample (it beats all n second values) or to the second
            row = [counts[m][u] + (new[m - 1][u - n] if u >= n else 0) for u in range(n1 * n2 + 1)]
            new.append(row)
        counts = new
    return tuple(counts[n1])


def mann_whitney_u(sample1, sample2, exact_limit=60):
    """Two-sided Mann-Whitney U (Wilcoxon rank-sum) test of two independent samples.

    The p-value is exact (from the distribution of U) when there are no ties and ``len(sample1) + len(sample2) <= exact_limit``, otherwise it uses the normal approximation with tie and continuity correction.
    With 3 runs each the smallest possible p-value is 0.1, with 5 runs 0.0079; 30 runs each (60 values) still get the exact p-value.

    ### Parameters

    - `sample1`, `sample2`: the scores of the two algorithms (at least one each)
    - `exact_limit`: largest total sample size for the exact p-value

    ### Returns

    A ``MannWhitneyResult(u, pvalue, exact)``.
    """  # noqa: E501
    n1, n2 = len(sample1), len(sample2)
    if not n1 or not n2:
        raise ValueError("both samples need at least one value")
    values = list(sample1) + list(sample2)
    ranks = rank_values(values)
    u = sum(ranks[:n1]) - n1 * (n1 + 1) / 2.0
    tie_sizes = {}
    for value in values:
        tie_sizes[value] = tie_sizes.get(value, 0) + 1
    ties = any(size > 1 for size in tie_sizes.values())
    if not ties and n1 + n2 <= exact_limit:
        counts = _u_counts(n1, n2)
        total = float(sum(counts))
        extreme = min(u, n1 * n2 - u)
        tail = sum(counts[:int(round(extreme)) + 1]) / total
        return MannWhitneyResult(u, min(1.0, 2.0 * tail), True)
    n = n1 + n2
    tie_term = sum(size ** 3 - size for size in tie_sizes.values()) / float(n * (n - 1))
    variance = n1 * n2 / 12.0 * ((n + 1) - tie_term)
    if variance <= 0:  # every value equal
        return MannWhitneyResult(u, 1.0, False)
    z = (abs(u - n1 * n2 / 2.0) - 0.5) / math.sqrt(variance)
    return MannWhitneyResult(u, min(1.0, 2.0 * (1.0 - _normal_cdf(max(z, 0.0)))), False)


def vargha_delaney_a12(sample1, sample2):
    """Vargha-Delaney A12: the probability that a value of ``sample1`` is larger than one of ``sample2`` (ties 1/2).

    0.5 means no difference; for costs (lower is better) A12 < 0.5 means the first algorithm tends to be better.
    Usual thresholds for ``|A12 - 0.5|``: 0.06 small, 0.14 medium, 0.21 large.
    """
    if not sample1 or not sample2:
        raise ValueError("both samples need at least one value")
    wins = sum((a > b) + 0.5 * (a == b) for a in sample1 for b in sample2)
    return wins / float(len(sample1) * len(sample2))


def a12_magnitude(a12):
    """``"negligible"``, ``"small"``, ``"medium"`` or ``"large"`` for an A12 value (Vargha and Delaney 2000)."""
    distance = abs(a12 - 0.5)
    if distance < 0.06:
        return "negligible"
    if distance < 0.14:
        return "small"
    if distance < 0.21:
        return "medium"
    return "large"
