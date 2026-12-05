"""
Critical difference (CD) diagram statistics.

Compares several algorithms over several problems (datasets) the way Demšar (2006) describes: the algorithms are ranked within each problem, the Friedman test checks whether the average ranks differ at all, and the Nemenyi post-hoc test gives the critical difference: two algorithms whose average ranks differ by less than the CD are not significantly different.

For a few algorithms on single problems it also has the pairwise tests used per problem: the Mann-Whitney U test (``mann_whitney_u``), the Holm correction for several tests (``holm``) and the Vargha-Delaney effect size A12 (``vargha_delaney_a12``).

This module only computes; the drawing is ``pyevolve.graph.graph_cd_diagram`` (``pyevolve_graph --cd``).
It needs no third-party package: the Friedman p-values and the Nemenyi critical values are computed in pure Python.

Results are read as *records* ``(problem, algorithm, score)``:

- from the SQLite statistics database of ``DBAdapters.DBSQLite`` or the CSV file of ``DBAdapters.DBFileCSV``: one record per run (identify), the score is the best raw score at the last recorded generation and the identify names the algorithm and the problem, ``"<algorithm>@<problem>"`` with an optional ``"#<run>"`` suffix, e.g. ``"PMX@berlin52#3"``;
- from a long-format CSV file with a header row containing (at least) the columns ``problem``, ``algorithm`` and ``score``, e.g. the ``results.csv`` written by ``pyevolve.planning.run_tsp``.

References: J. Demšar, "Statistical Comparisons of Classifiers over Multiple Data Sets", Journal of Machine Learning Research 7 (2006) 1-30; A. Vargha, H. D. Delaney, "A Critique and Improvement of the CL Common Language Effect Size Statistics of McGraw and Wong", Journal of Educational and Behavioral Statistics 25 (2000) 101-132; S. Holm, "A Simple Sequentially Rejective Multiple Test Procedure", Scandinavian Journal of Statistics 6 (1979) 65-70.
"""  # noqa: E501

import csv
import fnmatch
import functools
import math
import sqlite3
import statistics as _statistics
from collections import namedtuple

from . import Consts

# Column order of a DBFileCSV row: identify, generation, then Statistics.asTuple()
DB_CSV_COLUMNS = ("identify", "generation", "rawMax", "rawMin", "rawAve", "rawDev", "rawVar",
                  "fitMax", "fitMin", "fitAve")

DEFAULT_IDENTIFY_SEPARATOR = "@"
RUN_SEPARATOR = "#"

ScoreRecord = namedtuple("ScoreRecord", ["problem", "algorithm", "score"])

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


def default_score_column(minimize):
    """The statistics column holding the best raw score: ``rawMin`` when minimizing, else ``rawMax``."""
    return "rawMin" if minimize else "rawMax"


def parse_identify(identify, separator=DEFAULT_IDENTIFY_SEPARATOR):
    """Split an identify into ``(algorithm, problem)``.

    ``"PMX@berlin52#3"`` gives ``("PMX", "berlin52")``: the run suffix after the last ``"#"`` is dropped.
    Returns ``None`` when the separator is missing.

    ### Parameters

    - `identify`: the identify of a run
    - `separator`: the text between algorithm and problem
    """
    if separator not in identify:
        return None
    algorithm, problem = identify.split(separator, 1)
    if RUN_SEPARATOR in problem:
        problem = problem.rsplit(RUN_SEPARATOR, 1)[0]
    algorithm, problem = algorithm.strip(), problem.strip()
    if not algorithm or not problem:
        return None
    return algorithm, problem


def _matches(name, patterns):
    """True if *patterns* is empty or *name* matches one of the glob patterns."""
    return not patterns or any(fnmatch.fnmatchcase(name, pattern) for pattern in patterns)


def _records_from_identify_scores(identify_scores, separator, patterns):
    """Turn ``{identify: score}`` into records; identifies without the separator are skipped."""
    records = []
    skipped = []
    for identify, score in identify_scores.items():
        if not _matches(identify, patterns):
            continue
        parsed = parse_identify(identify, separator)
        if parsed is None:
            skipped.append(identify)
            continue
        algorithm, problem = parsed
        records.append(ScoreRecord(problem, algorithm, float(score)))
    if skipped:
        print("Skipped %d identify value(s) without the '%s' separator: %s"
              % (len(skipped), separator, ", ".join(sorted(skipped))))
    return records


def load_scores_sqlite(dbfile, minimize=False, separator=DEFAULT_IDENTIFY_SEPARATOR, patterns=None,
                       score_column=None):
    """Read one score per run from a ``DBAdapters.DBSQLite`` database.

    The score of a run is *score_column* at its last recorded generation.

    ### Parameters

    - `dbfile`: path of the SQLite database (``pyevolve.db``)
    - `minimize`: when ``score_column`` is ``None``, use ``rawMin`` instead of ``rawMax``
    - `separator`: separator between algorithm and problem in the identify
    - `patterns`: optional list of glob patterns; only matching identify values are used
    - `score_column`: the statistics column to use, e.g. ``"rawAve"``

    ### Returns

    A list of ``ScoreRecord(problem, algorithm, score)``.
    """
    column = score_column or default_score_column(minimize)
    if column not in DB_CSV_COLUMNS[2:]:
        raise ValueError("Unknown statistics column '%s', use one of: %s"
                         % (column, ", ".join(DB_CSV_COLUMNS[2:])))
    table = Consts.CDefSQLiteDBTable
    conn = sqlite3.connect(dbfile)
    try:
        rows = conn.execute(
            "select s.identify, s.%s from %s s join "
            "(select identify, max(generation) as last_generation from %s group by identify) m "
            "on s.identify = m.identify and s.generation = m.last_generation" % (column, table, table)
        ).fetchall()
    finally:
        conn.close()
    return _records_from_identify_scores(dict(rows), separator, patterns)


def _sniff_dialect(sample):
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        return csv.excel


def load_scores_csv(filename, minimize=False, separator=DEFAULT_IDENTIFY_SEPARATOR, patterns=None,  # noqa: PLR0913
                    score_column=None, algorithm_column="algorithm", problem_column="problem"):
    """Read scores from a CSV file, either long format or ``DBAdapters.DBFileCSV`` format.

    - **Long format**: a header row with the problem, algorithm and score columns (``problem``, ``algorithm``, ``score`` by default; other columns are ignored).
      Delimiter ``,``, ``;`` or tab.
      Every row is one record; *patterns* filter the algorithm names.
    - **DBFileCSV format**: ``;``-separated rows without a header, ``identify;generation;rawMax;rawMin;...``.
      As for ``load_scores_sqlite``, every identify gives one record with the score at its last generation.

    ### Parameters

    - `filename`: path of the CSV file
    - `minimize`: DBFileCSV format only: when ``score_column`` is ``None`` use ``rawMin``, else ``rawMax``
    - `separator`: DBFileCSV format only: separator between algorithm and problem in the identify
    - `patterns`: optional list of glob patterns, matched against the identify (DBFileCSV format) or the algorithm (long format)
    - `score_column`: column holding the score (``"score"`` by default for the long format)
    - `algorithm_column`: long format only: column naming the algorithm, e.g. ``"crossover_method"``
    - `problem_column`: long format only: column naming the problem

    ### Returns

    A list of ``ScoreRecord(problem, algorithm, score)``.
    """  # noqa: E501
    with open(filename, newline="") as file:
        sample = file.read(4096)
        file.seek(0)
        reader = csv.reader(file, _sniff_dialect(sample))
        rows = [row for row in reader if row and any(cell.strip() for cell in row)]
    if not rows:
        return []

    header = [cell.strip() for cell in rows[0]]
    if problem_column in header or algorithm_column in header or "score" in header:
        return _records_from_long_csv(header, rows[1:], filename, score_column or "score",
                                      algorithm_column, problem_column, patterns)
    return _records_from_db_csv(rows, filename, minimize, separator, patterns, score_column)


def _records_from_long_csv(header, rows, filename, score_column, algorithm_column, problem_column, patterns):  # noqa: PLR0913
    missing = [name for name in (problem_column, algorithm_column, score_column) if name not in header]
    if missing:
        raise ValueError("CSV file '%s' has no column(s) %s; the header is: %s"
                         % (filename, ", ".join(missing), ", ".join(header)))
    problem_index = header.index(problem_column)
    algorithm_index = header.index(algorithm_column)
    score_index = header.index(score_column)
    records = []
    for line_number, row in enumerate(rows, start=2):
        try:
            problem = row[problem_index].strip()
            algorithm = row[algorithm_index].strip()
            score = float(row[score_index])
        except (IndexError, ValueError):
            raise ValueError("CSV file '%s', line %d: cannot read problem, algorithm and score from %r"
                             % (filename, line_number, row))
        if _matches(algorithm, patterns):
            records.append(ScoreRecord(problem, algorithm, score))
    return records


def _records_from_db_csv(rows, filename, minimize, separator, patterns, score_column):  # noqa: PLR0913
    column = score_column or default_score_column(minimize)
    if column not in DB_CSV_COLUMNS[2:]:
        raise ValueError("Unknown statistics column '%s', use one of: %s"
                         % (column, ", ".join(DB_CSV_COLUMNS[2:])))
    score_index = DB_CSV_COLUMNS.index(column)
    last = {}  # identify -> (generation, score)
    for line_number, row in enumerate(rows, start=1):
        try:
            identify = row[0]
            generation = int(row[1])
            score = float(row[score_index])
        except (IndexError, ValueError):
            raise ValueError("CSV file '%s', line %d is neither a DBFileCSV row (identify;generation;stats...) "
                             "nor is there a header row with problem, algorithm and score columns" %
                             (filename, line_number))
        if identify not in last or generation >= last[identify][0]:
            last[identify] = (generation, score)
    return _records_from_identify_scores({identify: score for identify, (_, score) in last.items()},
                                         separator, patterns)


def load_scores(filename, **kwargs):
    """Read records from *filename*: CSV for ``.csv``/``.tsv``/``.txt`` files, else SQLite.

    The keyword arguments are passed to ``load_scores_csv`` or ``load_scores_sqlite``.
    """
    if filename.lower().endswith((".csv", ".tsv", ".txt")):
        return load_scores_csv(filename, **kwargs)
    kwargs.pop("algorithm_column", None)
    kwargs.pop("problem_column", None)
    return load_scores_sqlite(filename, **kwargs)


def build_score_table(records, aggregate="mean"):
    """Group the records into ``{problem: {algorithm: score}}``.

    Repeated runs of the same algorithm on the same problem are combined.

    ### Parameters

    - `records`: iterable of ``(problem, algorithm, score)``
    - `aggregate`: ``"mean"`` or ``"median"`` of the repeated runs
    """
    functions = {"mean": _statistics.fmean, "median": _statistics.median}
    if aggregate not in functions:
        raise ValueError("aggregate must be one of: %s" % ", ".join(functions))
    grouped = {}
    for problem, algorithm, score in records:
        grouped.setdefault(problem, {}).setdefault(algorithm, []).append(score)
    return {problem: {algorithm: functions[aggregate](scores) for algorithm, scores in by_algorithm.items()}
            for problem, by_algorithm in grouped.items()}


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
        raise ValueError("A CD diagram needs at least two algorithms, found: %s" % (algorithms,))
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
        raise ValueError("A CD diagram needs at least two problems with a score for every algorithm, found %d"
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
# Tests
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


def cliques(average_rank_dict, cd):
    """Groups of algorithms that are not significantly different.

    A group is a maximal run of algorithms (sorted by average rank) whose ranks span less than *cd*; single algorithms and groups inside another group are not returned.

    ### Returns

    A list of algorithm lists, best ranked group first.
    """  # noqa: E501
    names = sorted(average_rank_dict, key=lambda name: (average_rank_dict[name], name))
    groups = []
    last_end = -1
    for start in range(len(names)):
        end = start
        while end + 1 < len(names) and average_rank_dict[names[end + 1]] - average_rank_dict[names[start]] < cd:
            end += 1
        if end > start and end > last_end:
            groups.append(names[start:end + 1])
            last_end = end
    return groups


CDResult = namedtuple("CDResult", ["average_ranks", "problems", "dropped_problems", "friedman", "cd", "alpha",
                                   "cliques"])
CDResult.__doc__ = """Result of ``compute_cd``: the ``RankResult`` fields plus
`friedman` (``FriedmanResult``), `cd`, `alpha` and `cliques`."""


def compute_cd(table, minimize=True, alpha=0.05):
    """Everything a CD diagram needs, from a ``{problem: {algorithm: score}}`` table.

    ### Parameters

    - `table`: the scores, see ``build_score_table``
    - `minimize`: True if a lower score is better
    - `alpha`: significance level of the Friedman and Nemenyi tests

    ### Returns

    A ``CDResult``.
    """
    ranked = average_ranks(table, minimize)
    k = len(ranked.average_ranks)
    n = len(ranked.problems)
    friedman = friedman_test(ranked.average_ranks.values(), n)
    cd = critical_difference(k, n, alpha)
    return CDResult(ranked.average_ranks, ranked.problems, ranked.dropped_problems, friedman, cd, alpha,
                    cliques(ranked.average_ranks, cd))


def format_cd_report(result):
    """A plain-text summary of a ``CDResult`` (ranks, Friedman test, CD, groups)."""
    lines = []
    k = len(result.average_ranks)
    n = len(result.problems)
    lines.append("%d algorithms, %d problems" % (k, n))
    for problem, missing in sorted(result.dropped_problems.items()):
        lines.append("  left out problem '%s' (no score for: %s)" % (problem, ", ".join(missing)))
    lines.append("Average ranks (1 = best):")
    width = max(len(name) for name in result.average_ranks)
    for name in sorted(result.average_ranks, key=lambda name: (result.average_ranks[name], name)):
        lines.append("  %-*s  %.3f" % (width, name, result.average_ranks[name]))
    friedman = result.friedman
    lines.append("Friedman chi2 = %.4f, p = %.4g; Iman-Davenport F = %.4f, p = %.4g"
                 % (friedman.chi2, friedman.chi2_pvalue, friedman.f_statistic, friedman.f_pvalue))
    if friedman.f_pvalue > result.alpha:
        lines.append("  The ranks do not differ significantly (p > %g): the post-hoc test is not meaningful."
                     % result.alpha)
    lines.append("Nemenyi critical difference (alpha = %g): CD = %.4f" % (result.alpha, result.cd))
    for group in result.cliques:
        lines.append("  not significantly different: %s" % ", ".join(group))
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


def holm(pvalues):
    """Holm-adjusted p-values of several tests, in the order given (compare each with alpha)."""
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    adjusted = [0.0] * len(pvalues)
    running = 0.0
    for position, index in enumerate(order):
        running = max(running, min(1.0, (len(pvalues) - position) * pvalues[index]))
        adjusted[index] = running
    return adjusted
