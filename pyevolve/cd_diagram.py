"""
Critical difference (CD) diagram statistics.

Compares several algorithms over several problems (datasets) the way Demšar (2006) describes: the algorithms are ranked within each problem, the Friedman test checks whether the average ranks differ at all, and the Nemenyi post-hoc test gives the critical difference: two algorithms whose average ranks differ by less than the CD are not significantly different (``compute_cd``, ``cliques``, ``format_cd_report``).

This module only computes; the drawing is ``pyevolve.graph.graph_cd_diagram`` (``pyevolve_graph --cd``).
The tests themselves are in ``pyevolve.statistical_tests`` (also the comparisons with a control and the pairwise tests on one problem) and the loaders of results in ``pyevolve.score_loaders``; their public names are re-exported here, so ``cd_diagram.load_scores``, ``cd_diagram.holm`` etc. keep working.

Reference: J. Demšar, "Statistical Comparisons of Classifiers over Multiple Data Sets", Journal of Machine Learning Research 7 (2006) 1-30.
"""  # noqa: E501

from collections import namedtuple

from .score_loaders import (DB_CSV_COLUMNS, DEFAULT_IDENTIFY_SEPARATOR, RUN_SEPARATOR, ScoreRecord, build_score_table,
                            default_score_column, load_scores, load_scores_csv, load_scores_sqlite, parse_identify)
from .statistical_tests import (ControlResult, ControlTest, FriedmanResult, MannWhitneyResult, RankResult,
                                a12_magnitude, average_ranks, bonferroni_dunn_cd, bonferroni_dunn_q_alpha, chi2_sf,
                                compare_with_control, critical_difference, f_sf, format_control_report,
                                format_pvalue, friedman_test, holm, inverse_normal_cdf, mann_whitney_u,
                                nemenyi_q_alpha, p_equals, rank_values, vargha_delaney_a12)

__all__ = [
    # CD diagram
    "CDResult", "cliques", "compute_cd", "format_cd_report",
    # re-exported from score_loaders
    "DB_CSV_COLUMNS", "DEFAULT_IDENTIFY_SEPARATOR", "RUN_SEPARATOR", "ScoreRecord", "build_score_table",
    "default_score_column", "load_scores", "load_scores_csv", "load_scores_sqlite", "parse_identify",
    # re-exported from statistical_tests
    "ControlResult", "ControlTest", "FriedmanResult", "MannWhitneyResult", "RankResult", "a12_magnitude",
    "average_ranks", "bonferroni_dunn_cd", "bonferroni_dunn_q_alpha", "chi2_sf", "compare_with_control",
    "critical_difference", "f_sf", "format_control_report", "format_pvalue", "friedman_test", "holm",
    "inverse_normal_cdf", "mann_whitney_u", "nemenyi_q_alpha", "p_equals", "rank_values", "vargha_delaney_a12",
]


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
    lines.append(f"Friedman chi2 = {friedman.chi2:.4f}, {p_equals(friedman.chi2_pvalue, 4)}; "
                 f"Iman-Davenport F = {friedman.f_statistic:.4f}, {p_equals(friedman.f_pvalue, 4)}")
    if friedman.f_pvalue > result.alpha:
        lines.append("  The ranks do not differ significantly (p > %g): the post-hoc test is not meaningful."
                     % result.alpha)
    lines.append("Nemenyi critical difference (alpha = %g): CD = %.4f" % (result.alpha, result.cd))
    for group in result.cliques:
        lines.append("  not significantly different: %s" % ", ".join(group))
    return "\n".join(lines)
