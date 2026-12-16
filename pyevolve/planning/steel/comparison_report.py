"""
Reports of the steel crossover comparisons (examples 14 and 15), from the results CSV alone.

- tables: :func:`summarize`, :func:`print_podium`, :func:`print_results_table`, :func:`print_settings`, :func:`print_stop_reasons`
- critical difference comparisons (Demšar 2006, one problem per dataset, the seeds aggregated first): :func:`cd_comparisons`, :func:`print_cd_comparison`, :func:`draw_cd_diagram`
- comparisons with a control (Demšar 2006, Section 3.2.2: Holm and Bonferroni-Dunn): :func:`control_comparisons`, :func:`print_control_comparison`, :func:`write_control_csv`, :func:`draw_control_diagram`
- crossover times: :func:`print_timing_table` (and the comparisons above with ``value="crossover_seconds"``)
- pairwise tests per dataset: :func:`pairwise_tests`, :func:`print_pairwise_summary`, :func:`write_pairwise_csv`
- the plant's own sequence (WRoKS-SMC) as a reference: :func:`plant_references`, :func:`print_plant_references`
- coffin-shape figures of the best runs: :func:`draw_coffins`
- everything at once: :func:`print_report`
"""  # noqa: E501

import contextlib
import csv
import os
import re
import sys
from collections import defaultdict, namedtuple
from statistics import mean, median

from pyevolve import cd_diagram, statistical_tests
from pyevolve.statistical_tests import format_pvalue, p_equals
from pyevolve.planning.steel import ExternalDataError, is_external_instance
from pyevolve.planning.steel.comparison import (
    BUNDLED_SOURCE,
    COST_DEFAULTS,
    PLANT_RULE_DEFAULTS,
    dataset_label,
    hardness_option,
    make_model,
    parse_settings,
)


def summarize(rows):
    """Group the CSV rows by scenario (slabs, dataset, setup) and mode/crossover; return ``{scenario: [stats, ...]}``.

    Scenarios are sorted by slab count, then dataset name; :func:`scenario_name` labels them.

    Every stats dict holds the means over the seeds; the lists are sorted by mean cost (rank 1 first).
    """
    groups = defaultdict(lambda: defaultdict(list))
    for row in rows:
        scenario = (int(row["slabs"]), dataset_label(row["dataset"]), row["setup"])
        groups[scenario][(row["mode"], row["crossover"])].append(row)
    scenarios = {}
    for scenario, combos in sorted(groups.items()):
        stats = []
        for (mode, crossover), runs in combos.items():
            costs = [float(run["cost"]) for run in runs]
            stats.append({
                "mode": mode, "crossover": crossover, "mean": mean(costs), "best": min(costs),
                "violations": mean(float(run["violations"]) for run in runs),
                "splits": mean(float(run["splits"]) for run in runs),
                "heats": mean(float(run.get("heats") or 0) for run in runs),
                "waste": mean(float(run.get("heat_waste") or 0) for run in runs),
                "carbon_changes": mean(float(run.get("carbon_changes") or 0) for run in runs),
                "generations": f"{mean(int(run['generations']) for run in runs):.0f} / {runs[0]['target_generations']}",
                "seconds": mean(float(run["seconds"]) for run in runs), "seeds": len(runs),
            })
        stats.sort(key=lambda entry: (entry["mean"], entry["mode"], entry["crossover"]))
        scenarios[scenario] = stats
    return scenarios


def scenario_name(scenario):
    """``(slabs, dataset label, setup)`` -> ``"synthetic_1day_seed1 (500 slabs), sorted start 20%"``."""
    slabs, label, setup = scenario
    return f"{label} ({slabs} slabs), {setup}"


def _label(entry):
    return f"{entry['mode']} {entry['crossover']} {entry['mean']:,.0f}"


def print_podium(scenarios, out=sys.stdout):
    """Print one row per scenario: the three best mode/crossover combinations and the no-crossover baselines."""
    print("\n### Best crossovers per scenario (mean cost over the seeds, lower is better)\n", file=out)
    print("| scenario | 1st | 2nd | 3rd | no crossover (direct / order) |", file=out)
    print("|---|---|---|---|---|", file=out)
    for scenario, stats in scenarios.items():
        podium = [_label(entry) for entry in stats[:3]] + [""] * (3 - min(3, len(stats)))
        baselines = {entry["mode"]: f"{entry['mean']:,.0f}" for entry in stats if entry["crossover"] == "none"}
        baseline = f"{baselines.get('direct', '-')} / {baselines.get('order', '-')}"
        print(f"| {scenario_name(scenario)} | {' | '.join(podium)} | {baseline} |", file=out)


def print_results_table(scenarios, out=sys.stdout):
    """Print every scenario, mode and crossover in one table, ranked by mean cost within each scenario."""
    print("\n### All results (rank within the scenario, means over the seeds)\n", file=out)
    print("| scenario | rank | mode | crossover | mean cost | best cost | violations | splits | heats | waste t "
          "| carbon changes | generations | seconds | seeds |", file=out)
    print("|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|", file=out)
    for scenario, stats in scenarios.items():
        for rank, entry in enumerate(stats, start=1):
            print(f"| {scenario_name(scenario)} | {rank} | {entry['mode']} | {entry['crossover']} "
                  f"| {entry['mean']:.0f} "
                  f"| {entry['best']:.0f} | {entry['violations']:.1f} | {entry['splits']:.1f} | {entry['heats']:.0f} "
                  f"| {entry['waste']:.0f} | {entry['carbon_changes']:.1f} | {entry['generations']} "
                  f"| {entry['seconds']:.0f} | {entry['seeds']} |",
                  file=out)


def print_settings(rows, out=sys.stdout, mixed=False):
    """Print the plant rules, costs and GA settings of the rows (and the data source, unless bundled); stop if they differ (the costs are not comparable).

    With ``mixed`` (example 15) the rows may come from different data sources: the sources are listed with their datasets instead (the crossovers are ranked within each dataset, so the costs of different sources are never compared), and so are the code versions and CPU models of the runs.
    """  # noqa: E501
    if mixed:
        print_sources(rows, out)
        rows = [{**row, "data_source": BUNDLED_SOURCE} for row in rows]
    settings = sorted({tuple(row.get(key) or "not recorded" for key in ("plant_rules", "costs", "ga"))
                       + (row.get("data_source") or BUNDLED_SOURCE,) for row in rows})
    if len(settings) > 1:
        listed = "; ".join(f"plant rules {plant_rules!r}, costs {costs!r}, ga {ga!r}, data {source!r}"
                           for plant_rules, costs, ga, source in settings)
        raise SystemExit(f"the results were run with {len(settings)} different settings ({listed}); their costs are "
                         "not comparable, so report each setting from its own files")
    for plant_rules, costs, ga, source in settings:
        print(f"\n**Plant rules:** `{plant_rules}`  \n**Costs:** `{costs}`  \n**GA:** `{ga}`", file=out)
        if source != BUNDLED_SOURCE:
            print(f"**Data:** `{source}`", file=out)


def print_sources(rows, out=sys.stdout):
    """Print the data sources of the rows with their datasets, then the code versions and CPU models of the runs."""
    datasets = defaultdict(set)
    for row in rows:
        datasets[row.get("data_source") or BUNDLED_SOURCE].add(dataset_label(row["dataset"]))
    print("\n### Data sources\n", file=out)
    print("| source | datasets | names |", file=out)
    print("|---|---:|---|", file=out)
    for source, names in sorted(datasets.items()):
        print(f"| {source} | {len(names)} | {', '.join(sorted(names))} |", file=out)
    for field, title in (("code_version", "Code versions"), ("cpu_model", "CPU models")):
        counts = defaultdict(int)
        for row in rows:
            counts[row.get(field) or "not recorded"] += 1
        listed = "; ".join(f"`{value}` ({count} runs)" for value, count in sorted(counts.items()))
        print(f"\n**{title}:** {listed}", file=out)


#: How the GA seeds of one dataset and algorithm are combined into its score for the CD comparisons (``--cd-aggregate``)
CD_AGGREGATES = ["mean", "median"]

CDComparison = namedtuple("CDComparison", ["title", "name", "result", "left_out", "seeds"])
CDComparison.__doc__ = """One critical difference comparison of :func:`cd_comparisons`.

- `title`: e.g. ``"sorted start 20%, order mode"`` or ``"overall"``
- `name`: the same for file names, e.g. ``"sorted_start_20pct_order"``
- `result`: the ``cd_diagram.CDResult`` (``None`` when fewer than two algorithms or datasets remain)
- `left_out`: the algorithms without a score on every dataset
- `seeds`: ``(fewest, most)`` seeds behind one score
"""


def _cd_comparison(title, name, records, alpha, aggregate):
    """One comparison from ``(dataset, algorithm, cost)`` records: the seeds of a dataset and algorithm are aggregated first."""  # noqa: E501
    table, left_out, seeds = _complete_table(records, aggregate)
    try:
        result = cd_diagram.compute_cd(table, minimize=True, alpha=alpha)
    except ValueError:
        result = None
    return CDComparison(title, name, result, left_out, seeds)


#: values the comparisons can rank (lower is better): the cost, or the time spent in the crossover
COMPARED_VALUES = {"cost": "cost", "crossover_seconds": "time in the crossover"}


#: the crossover that recombines nothing: its runs are the same in both modes (only mutation), see :func:`mode_free`
NO_CROSSOVER = "none"


def mode_free(rows, crossover=NO_CROSSOVER):
    """True if ``crossover`` has the same cost in direct and order mode in every run of ``rows`` that has both modes.

    ``none`` recombines nothing, so its runs do not depend on the mode; the overall comparison then counts it once per GA setup instead of once per setup and mode.
    """  # noqa: E501
    costs = defaultdict(dict)
    for row in rows:
        if row["crossover"] == crossover:
            costs[(row["dataset"], row["setup"], str(row["seed"]))][row["mode"]] = row["cost"]
    pairs = [modes for modes in costs.values() if {"direct", "order"} <= set(modes)]
    return bool(pairs) and all(modes["direct"] == modes["order"] for modes in pairs)


def _records_by_setup_and_mode(rows, value):
    """``({(setup, mode): [(dataset, crossover, value)]}, [(dataset, "setup, mode crossover", value)])``, rows without the value left out (e.g. no timing recorded).

    In the overall records, ``none`` is ``"setup, none"`` once (its direct runs) when :func:`mode_free` holds.
    """  # noqa: E501
    groups, overall = defaultdict(list), []
    merge_none = mode_free(rows)
    for row in rows:
        if row.get(value) in (None, ""):
            continue
        dataset, number = dataset_label(row["dataset"]), float(row[value])
        groups[(row["setup"], row["mode"])].append((dataset, row["crossover"], number))
        if merge_none and row["crossover"] == NO_CROSSOVER:
            if row["mode"] == "direct":
                overall.append((dataset, f"{row['setup']}, {NO_CROSSOVER}", number))
            continue
        overall.append((dataset, f"{row['setup']}, {row['mode']} {row['crossover']}", number))
    return groups, overall


def _complete_table(records, aggregate):
    """``(table, left out, (fewest, most) seeds)``: the scores of the crossovers with a value on every dataset."""
    counts = defaultdict(int)
    for problem, algorithm, _ in records:
        counts[(problem, algorithm)] += 1
    table = cd_diagram.build_score_table(records, aggregate=aggregate)
    algorithms = {algorithm for scores in table.values() for algorithm in scores}
    complete = sorted(algorithm for algorithm in algorithms if all(algorithm in scores for scores in table.values()))
    table = {problem: {algorithm: scores[algorithm] for algorithm in complete} for problem, scores in table.items()}
    seeds = (min(counts.values()), max(counts.values())) if counts else (0, 0)
    return table, sorted(algorithms - set(complete)), seeds


def cd_comparisons(rows, alpha=0.05, aggregate="mean", value="cost"):
    """Critical difference comparisons of the crossovers (Demšar 2006), with every dataset (instance) as one problem.

    The GA seeds are repeated runs on the same instance, not independent problems, so the costs of the seeds of a dataset and algorithm are first combined (``aggregate``: ``"mean"`` or ``"median"``), then ranked; the number of problems N is the number of datasets, whatever the number of seeds.
    The GA setup (sorted / random start) and the mode belong to the algorithm, not to the problem:

    - one comparison per GA setup and mode, the algorithms being the crossovers (``"heat"``, ``"PMX"``, ...)
    - one overall comparison, the algorithms being setup + mode + crossover (``"sorted start 20%, order heat"``, ...), ``none`` once per setup (``"sorted start 20%, none"``) when its runs are the same in both modes (:func:`mode_free`)

    Algorithms without a cost on every dataset are left out.
    ``value`` is the CSV column ranked (:data:`COMPARED_VALUES`): ``"cost"`` or ``"crossover_seconds"`` (the titles and file names then say ``time``).
    Returns a list of :class:`CDComparison`.
    """  # noqa: E501
    groups, overall = _records_by_setup_and_mode(rows, value)
    prefix, suffix = ("", "") if value == "cost" else ("time_", f" ({COMPARED_VALUES[value]})")
    comparisons = [_cd_comparison(f"{setup}, {mode} mode{suffix}", prefix + _file_part(f"{setup}_{mode}"), records,
                                  alpha, aggregate)
                   for (setup, mode), records in sorted(groups.items())]
    if len(groups) > 1:
        comparisons.append(_cd_comparison(f"overall (GA setup + mode + crossover){suffix}", prefix + "overall",
                                          overall, alpha, aggregate))
    return comparisons


def cd_image_name(filename, comparison):
    """``cd.png`` + the comparison ``sorted_start_order`` -> ``cd_sorted_start_20pct_order.png``."""
    stem, extension = os.path.splitext(filename)
    return f"{stem}_{comparison.name}{extension}"


def _group_letters(index):
    """0 -> a, 25 -> z, 26 -> aa, ..."""
    letters = ""
    index += 1
    while index:
        index, remainder = divmod(index - 1, 26)
        letters = chr(ord("a") + remainder) + letters
    return letters


def print_cd_comparison(comparison, aggregate="mean", image=None, out=sys.stdout):
    """Print one CD comparison: N and k, test results, CD and the average ranks with their groups (markdown)."""
    result, left_out = comparison.result, comparison.left_out
    print(f"\n### Critical difference comparison: {comparison.title}\n", file=out)
    if left_out:
        print(f"Left out (no cost on every dataset): {', '.join(left_out)}.\n", file=out)
    if result is None:
        print("Not enough results: the comparison needs at least two algorithms and two datasets with a cost for "
              "each.", file=out)
        return
    fewest, most = comparison.seeds
    seeds = f"{fewest}" if fewest == most else f"{fewest}-{most}"
    value = COMPARED_VALUES["crossover_seconds"] if COMPARED_VALUES["crossover_seconds"] in comparison.title else "cost"
    print(f"**N = {len(result.problems)} datasets, k = {len(result.average_ranks)} algorithms.** "
          f"Every algorithm's {value} on a dataset is the {aggregate} over its {seeds} GA seeds; the algorithms are "
          f"ranked by it within each dataset (rank 1 is the lowest {value}).  ", file=out)
    friedman = result.friedman
    print(f"Friedman test: chi2 = {friedman.chi2:.2f}, {p_equals(friedman.chi2_pvalue)}; Iman-Davenport "
          f"F = {friedman.f_statistic:.2f}, {p_equals(friedman.f_pvalue)}.  ", file=out)
    print(f"Nemenyi critical difference (alpha = {result.alpha:g}): **CD = {result.cd:.2f}**: two algorithms "
          f"whose average ranks differ by less than the CD are not significantly different.", file=out)
    if friedman.f_pvalue > result.alpha:
        print(f"\n**The Friedman test finds no significant difference (p > {result.alpha:g}),** so the groups below "
              "are not meaningful.", file=out)
    print("\nAlgorithms sharing a letter are not significantly different; `-`: significantly different from "
          "every other algorithm.\n", file=out)
    groups_of = defaultdict(list)
    for index, group in enumerate(result.cliques):
        for algorithm in group:
            groups_of[algorithm].append(_group_letters(index))
    print("| rank | algorithm | average rank | groups |", file=out)
    print("|---:|---|---:|---|", file=out)
    ranked = sorted(result.average_ranks, key=lambda algorithm: (result.average_ranks[algorithm], algorithm))
    for position, algorithm in enumerate(ranked, start=1):
        print(f"| {position} | {algorithm} | {result.average_ranks[algorithm]:.2f} "
              f"| {' '.join(groups_of[algorithm]) or '-'} |", file=out)
    if image:
        print(f"\nThe diagram is in `{image}`.", file=out)


def draw_cd_diagram(comparison, filename):
    """Draw the CD diagram of a :class:`CDComparison` to ``filename`` (needs matplotlib)."""
    import matplotlib
    matplotlib.use("Agg")
    from pyevolve.graph import graph_cd_diagram

    result = comparison.result
    note = f"{comparison.title}: N = {len(result.problems)} datasets, k = {len(result.average_ranks)}"
    if result.friedman.f_pvalue > result.alpha:
        note += (f"; Friedman test: no significant difference ({p_equals(result.friedman.f_pvalue)} > "
                 f"{result.alpha:g})")
    with contextlib.redirect_stdout(sys.stderr):  # the report goes to stdout, the "saved" message does not
        graph_cd_diagram(result.average_ranks, result.cd, result.cliques, note, filename)


ControlComparison = namedtuple("ControlComparison", ["title", "name", "control", "result", "left_out", "seeds"])
ControlComparison.__doc__ = """One comparison with a control of :func:`control_comparisons`.

- `title`: e.g. ``"sorted start 20%, order mode"``; `name`: the same for file names
- `control`: the control crossover, e.g. ``"heat"``
- `result`: the ``statistical_tests.ControlResult`` (``None`` when the control or enough datasets are missing)
- `left_out`, `seeds`: as in :class:`CDComparison`
"""

CONTROL_FIELDS = ["value", "setup", "mode", "control", "datasets", "algorithms", "friedman_chi2", "friedman_p",
                  "iman_davenport_f", "iman_davenport_p", "alpha", "standard_error", "bonferroni_dunn_cd", "crossover",
                  "average_rank", "control_average_rank", "rank_difference", "z", "p", "p_holm", "holm_significant",
                  "bonferroni_dunn_significant", "result"]


def control_comparisons(rows, controls, alpha=0.05, aggregate="mean", value="cost"):
    """Compare every crossover with each control crossover, per GA setup and mode, over the datasets (Demšar 2006, Section 3.2.2).

    As in :func:`cd_comparisons`, every dataset is one problem (the seeds aggregated first, ``aggregate``) and the crossovers are ranked within each dataset (lower ``value`` is better); then ``statistical_tests.compare_with_control``: the Friedman test, Holm's step-down procedure on the k - 1 comparisons with the control and the Bonferroni-Dunn critical difference.
    Every control of every setup and mode is its own family of k - 1 tests (Holm-corrected within it).
    Returns a list of :class:`ControlComparison`, by setup, mode and control.
    """  # noqa: E501
    groups, _ = _records_by_setup_and_mode(rows, value)
    prefix, suffix = ("", "") if value == "cost" else ("time_", f" ({COMPARED_VALUES[value]})")
    comparisons = []
    for (setup, mode), records in sorted(groups.items()):
        table, left_out, seeds = _complete_table(records, aggregate)
        for control in controls:
            try:
                result = statistical_tests.compare_with_control(table, control, minimize=True, alpha=alpha)
            except ValueError:
                result = None
            comparisons.append(ControlComparison(f"{setup}, {mode} mode{suffix}",
                                                 prefix + _file_part(f"{setup}_{mode}_vs_{control}"), control,
                                                 result, left_out, seeds))
    return comparisons


def print_control_comparison(comparison, aggregate="mean", image=None, out=sys.stdout):
    """Print one comparison with a control (markdown): N and k, the Friedman test, the Bonferroni-Dunn CD and every crossover against the control with z, p, Holm-adjusted p and the decision."""  # noqa: E501
    result = comparison.result
    print(f"\n### {comparison.control} against every crossover: {comparison.title}\n", file=out)
    if comparison.left_out:
        print(f"Left out (no value on every dataset): {', '.join(comparison.left_out)}.\n", file=out)
    if result is None:
        print(f"Not enough results: the comparison needs {comparison.control} and at least one other crossover on at "
              "least two datasets.", file=out)
        return
    fewest, most = comparison.seeds
    seeds = f"{fewest}" if fewest == most else f"{fewest}-{most}"
    friedman = result.friedman
    print(f"**N = {len(result.problems)} datasets, k = {len(result.average_ranks)} crossovers,** control "
          f"**{comparison.control}** (average rank {result.average_ranks[comparison.control]:.2f}); every crossover's "
          f"value on a dataset is the {aggregate} over its {seeds} GA seeds.  ", file=out)
    print(f"Friedman test: chi2 = {friedman.chi2:.2f}, {p_equals(friedman.chi2_pvalue)}; Iman-Davenport "
          f"F = {friedman.f_statistic:.2f}, {p_equals(friedman.f_pvalue)}.  ", file=out)
    print(f"z = (R_crossover - R_control) / SE with SE = sqrt(k (k + 1) / (6 N)) = {result.standard_error:.3f}; "
          f"Holm's step-down procedure over the {len(result.tests)} comparisons with the control "
          f"(alpha = {result.alpha:g}); Bonferroni-Dunn critical difference **CD = {result.bonferroni_dunn_cd:.2f}**.",
          file=out)
    if friedman.f_pvalue > result.alpha:
        print(f"\n**The Friedman test finds no significant difference (p > {result.alpha:g}),** so the post-hoc tests "
              "below are not meaningful.", file=out)
    print("\n| crossover | average rank | rank difference | z | p | Holm p | Holm | Bonferroni-Dunn |", file=out)
    print("|---|---:|---:|---:|---:|---:|---|---|", file=out)
    for test in result.tests:
        dunn = "significant" if test.bonferroni_dunn_significant else "within CD"
        print(f"| {test.algorithm} | {test.average_rank:.2f} | {test.rank_difference:+.2f} | {test.z:+.2f} "
              f"| {format_pvalue(test.pvalue)} | {format_pvalue(test.p_holm)} | {test.result} | {dunn} |", file=out)
    if image:
        print(f"\nThe diagram is in `{image}`.", file=out)


def control_rows(comparisons, value="cost"):
    """The rows of :func:`write_control_csv`: one per comparison with a control and crossover (:data:`CONTROL_FIELDS`)."""  # noqa: E501
    rows = []
    for comparison in comparisons:
        result = comparison.result
        if result is None:
            continue
        setup, _, mode = comparison.title.partition(", ")
        friedman = result.friedman
        for test in result.tests:
            rows.append({
                "value": value, "setup": setup, "mode": mode.split(" mode")[0], "control": comparison.control,
                "datasets": len(result.problems), "algorithms": len(result.average_ranks),
                "friedman_chi2": friedman.chi2, "friedman_p": friedman.chi2_pvalue,
                "iman_davenport_f": friedman.f_statistic, "iman_davenport_p": friedman.f_pvalue,
                "alpha": result.alpha, "standard_error": result.standard_error,
                "bonferroni_dunn_cd": result.bonferroni_dunn_cd, "crossover": test.algorithm,
                "average_rank": test.average_rank, "control_average_rank": result.average_ranks[comparison.control],
                "rank_difference": test.rank_difference, "z": test.z, "p": test.pvalue, "p_holm": test.p_holm,
                "holm_significant": test.holm_significant,
                "bonferroni_dunn_significant": test.bonferroni_dunn_significant, "result": test.result})
    return rows


def write_control_csv(rows, path):
    """Write the rows of :func:`control_rows` (of every value) to ``path``."""
    with open(path, "w", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CONTROL_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def draw_control_diagram(comparison, filename):
    """Draw a comparison with a control as a CD diagram (needs matplotlib): the bar joins the control with the crossovers within its Bonferroni-Dunn critical difference."""  # noqa: E501
    import matplotlib
    matplotlib.use("Agg")
    from pyevolve.graph import graph_cd_diagram

    result = comparison.result
    ranks = result.average_ranks
    within = sorted([comparison.control] + [test.algorithm for test in result.tests
                                            if not test.bonferroni_dunn_significant],
                    key=lambda name: (ranks[name], name))
    note = (f"{comparison.title}: control {comparison.control}, N = {len(result.problems)}, k = {len(ranks)}, "
            f"Bonferroni-Dunn CD = {result.bonferroni_dunn_cd:.2f}")
    with contextlib.redirect_stdout(sys.stderr):
        graph_cd_diagram(ranks, result.bonferroni_dunn_cd, [within] if len(within) > 1 else [], note, filename)


def _median_of(runs, field):
    values = [float(run[field]) for run in runs if run.get(field) not in (None, "")]
    return median(values) if values else None


def print_timing_table(rows, out=sys.stdout):
    """Print the time of every mode and crossover over all runs (markdown): median time per crossover call, median time in the crossover per run, its median share of the run's CPU time and the median CPU time of a run.

    Datasets of different sizes are pooled here, so the table only describes; the comparisons on ``crossover_seconds`` rank the crossovers within each dataset.
    """  # noqa: E501
    timed = [row for row in rows if row.get("crossover_seconds") not in (None, "")]
    print("\n### Time in the crossovers (all runs, medians)\n", file=out)
    if not timed:
        print("No run recorded its crossover time (results files written before the timing columns).", file=out)
        return
    groups = defaultdict(list)
    for row in timed:
        groups[(row["mode"], row["crossover"])].append(row)
    print("| mode | crossover | runs | ms per call | crossover s per run | share of CPU time | CPU s per run |",
          file=out)
    print("|---|---|---:|---:|---:|---:|---:|", file=out)
    entries = []
    for (mode, crossover), runs in groups.items():
        per_call = [1000 * float(run["crossover_seconds"]) / int(run["crossover_calls"]) for run in runs
                    if int(run.get("crossover_calls") or 0) > 0]
        shares = [float(run["crossover_seconds"]) / float(run["cpu_seconds"]) for run in runs
                  if float(run.get("cpu_seconds") or 0) > 0]
        entries.append((_median_of(runs, "crossover_seconds"), mode, crossover, len(runs),
                        median(per_call) if per_call else None, median(shares) if shares else None,
                        _median_of(runs, "cpu_seconds")))
    for seconds, mode, crossover, count, per_call, share, cpu in sorted(entries):
        call = "-" if per_call is None else f"{per_call:.3f}"
        part = "-" if share is None else f"{100 * share:.1f}%"
        print(f"| {mode} | {crossover} | {count} | {call} | {seconds:.2f} | {part} | {cpu:.1f} |", file=out)


PAIRWISE_FIELDS = ["dataset", "setup", "reference", "other", "runs_reference", "runs_other", "median_reference",
                   "median_other", "u", "p", "exact", "p_holm", "a12", "magnitude", "result"]


def pairwise_tests(rows, references, alpha=0.05):
    """Per-dataset pairwise tests of the reference crossovers against every other algorithm (the confirmation run).

    Within every dataset and GA setup the algorithms are the mode + crossover combinations (``"order heat"``); every algorithm whose crossover is in ``references`` is compared with every other one (each pair once) by the two-sided Mann-Whitney U test on the costs of their seeds, the p-values of a dataset and setup Holm-corrected together, with the Vargha-Delaney effect size A12 (below 0.5: the reference tends to cost less).
    ``result`` is ``better`` / ``worse`` (Holm-corrected p <= ``alpha``, by the side of A12) or ``no difference``.
    Returns one dict per test (:data:`PAIRWISE_FIELDS`).
    """  # noqa: E501
    scenarios = defaultdict(lambda: defaultdict(list))
    for row in rows:
        scenarios[(dataset_label(row["dataset"]), row["setup"])][f"{row['mode']} {row['crossover']}"].append(
            float(row["cost"]))
    tests = []
    for (dataset, setup), costs in sorted(scenarios.items()):
        algorithms = sorted(costs)
        pairs = []
        for reference in algorithms:
            if reference.split(" ", 1)[1] not in references:
                continue
            for other in algorithms:
                if other != reference and (other, reference) not in pairs:
                    pairs.append((reference, other))
        scenario_tests = []
        for reference, other in pairs:
            test = statistical_tests.mann_whitney_u(costs[reference], costs[other])
            a12 = statistical_tests.vargha_delaney_a12(costs[reference], costs[other])
            scenario_tests.append({
                "dataset": dataset, "setup": setup, "reference": reference, "other": other,
                "runs_reference": len(costs[reference]), "runs_other": len(costs[other]),
                "median_reference": median(costs[reference]), "median_other": median(costs[other]), "u": test.u,
                "p": test.pvalue, "exact": test.exact, "a12": a12, "magnitude": statistical_tests.a12_magnitude(a12)})
        for test, adjusted in zip(scenario_tests, statistical_tests.holm([test["p"] for test in scenario_tests])):
            test["p_holm"] = adjusted
            test["result"] = ("no difference" if adjusted > alpha else "better" if test["a12"] < 0.5 else "worse")
        tests.extend(scenario_tests)
    return tests


def print_pairwise_summary(tests, alpha=0.05, out=sys.stdout):
    """Print how often every reference is significantly better / not different / worse than every other algorithm."""
    print("\n### Pairwise tests per dataset (confirmation)\n", file=out)
    if not tests:
        print("No tests: no algorithm of the reference crossovers (`--pairwise`) in the results.", file=out)
        return
    runs = sorted({test["runs_reference"] for test in tests} | {test["runs_other"] for test in tests})
    runs = f"{runs[0]}" if len(runs) == 1 else f"{runs[0]}-{runs[-1]}"
    print(f"Two-sided Mann-Whitney U test of the costs of the GA seeds ({runs}"
          f" runs per algorithm) of every reference against every other algorithm, on every dataset and GA setup; "
          f"the p-values of a dataset and setup are Holm-corrected together (alpha = {alpha:g}). "
          "better / worse: significant, by the side of the Vargha-Delaney A12 (the probability that the reference "
          "costs more; below 0.5 it tends to cost less); the last column counts the datasets with a large effect "
          "(|A12 - 0.5| >= 0.21) in the reference's favour.\n", file=out)
    counts = defaultdict(lambda: defaultdict(int))
    for test in tests:
        key = (test["setup"], test["reference"], test["other"])
        counts[key][test["result"]] += 1
        counts[key]["large"] += test["magnitude"] == "large" and test["a12"] < 0.5
    print("| setup | reference | other | better | no difference | worse | large effect for reference |", file=out)
    print("|---|---|---|---:|---:|---:|---:|", file=out)
    for (setup, reference, other), count in sorted(counts.items()):
        print(f"| {setup} | {reference} | {other} | {count['better']} | {count['no difference']} | {count['worse']} "
              f"| {count['large']} |", file=out)


def write_pairwise_csv(tests, path):
    """Write every pairwise test (:data:`PAIRWISE_FIELDS`) to ``path``."""
    with open(path, "w", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=PAIRWISE_FIELDS)
        writer.writeheader()
        writer.writerows(tests)


def print_stop_reasons(rows, out=sys.stdout):
    """Warn about runs that did not reach their generations (``stop_reason`` other than ``generations``)."""
    stopped = defaultdict(int)
    for row in rows:
        if row.get("stop_reason", "generations") != "generations":
            stopped[(row["mode"], row["crossover"], row.get("stop_reason") or "not recorded")] += 1
    if not stopped:
        print(f"\nAll {len(rows)} runs reached their generations (`stop_reason` = generations).", file=out)
        return
    print(f"\n**Warning: {sum(stopped.values())} of {len(rows)} runs did not reach their generations**, so their "
          "costs are not comparable with the others':\n", file=out)
    print("| mode | crossover | stop reason | runs |", file=out)
    print("|---|---|---|---:|", file=out)
    for (mode, crossover, reason), count in sorted(stopped.items()):
        print(f"| {mode} | {crossover} | {reason} | {count} |", file=out)


def _file_part(text):
    """``"sorted start 20%"`` -> ``"sorted_start_20pct"`` (safe in file names)."""
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", text.replace("%", "pct"))


def draw_coffins(rows, directory, color_by="carbon", y="slab", out=sys.stdout):
    """Draw the coffin figures of the best runs into ``directory`` and print a markdown list of them.

    For every scenario (dataset and GA setup), from the rows that recorded their ``sequence``:

    - ``<dataset>_<setup>_best_campaign.png``: the first campaign of the best run, like the classic coffin figure
    - ``<dataset>_<setup>_best_schedule.png``: every campaign of the best run
    - ``<dataset>_<setup>_crossovers.png``: the best run of every mode + crossover, ranked by cost, each with its campaign with the most coffin violations

    The campaign model is rebuilt from the dataset and the ``plant_rules`` / ``costs`` recorded in the row.
    Returns the written files.
    """  # noqa: E501
    import matplotlib
    matplotlib.use("Agg")
    from pyevolve.planning.steel import campaign_profiles, draw_campaign, draw_comparison, draw_schedule

    print("\n### Coffin shapes of the best runs\n", file=out)
    scenarios = defaultdict(list)
    for row in rows:
        if row.get("sequence"):
            scenarios[(int(row["slabs"]), row["dataset"], row["setup"])].append(row)
    if not scenarios:
        print("No run recorded its slab sequence (CSV files written before the `sequence` column), so there are "
              "no coffin figures.", file=out)
        return []
    os.makedirs(directory, exist_ok=True)
    written = []
    for (_, dataset, setup), runs in sorted(scenarios.items()):
        runs.sort(key=lambda row: (float(row["cost"]), row["mode"], row["crossover"], int(row["seed"])))
        best = runs[0]
        model = make_model(dataset, parse_settings(best["plant_rules"], PLANT_RULE_DEFAULTS, "plant-rules"),
                           parse_settings(best["costs"], COST_DEFAULTS, "costs"), hardness_option(best))
        name = f"{dataset_label(dataset)}_{_file_part(setup)}"
        label = f"{best['mode']} {best['crossover']}, seed {best['seed']}"
        sequence = [int(slab) for slab in best["sequence"].split()]
        files = {"best_campaign": os.path.join(directory, f"{name}_best_campaign.png"),
                 "best_schedule": os.path.join(directory, f"{name}_best_schedule.png"),
                 "crossovers": os.path.join(directory, f"{name}_crossovers.png")}
        first = campaign_profiles(model, sequence)[0]
        draw_campaign(first, color_by=color_by, y=y, filename=files["best_campaign"],
                      title=f"{dataset_label(dataset)}, {setup}: best run ({label})\ncampaign 1: {len(first.slabs)} "
                            f"slabs, {first.weight:,.0f} t, {first.heats} heats, {first.violations} violations")
        draw_schedule(model, sequence, filename=files["best_schedule"], color_by=color_by, y=y,
                      title=f"{dataset_label(dataset)}, {setup}: best run ({label}), cost {float(best['cost']):,.0f}")
        best_per_combination = {}
        for row in runs:  # sorted by cost: the first row of a combination is its best run
            best_per_combination.setdefault((row["mode"], row["crossover"]), row)
        comparison = [(f"{row['mode']} {row['crossover']} (seed {row['seed']})",
                       [int(slab) for slab in row["sequence"].split()]) for row in best_per_combination.values()]
        draw_comparison(model, comparison, filename=files["crossovers"], campaign="worst", color_by=color_by, y=y,
                        title=f"{dataset_label(dataset)}, {setup}: the best run of every mode + crossover, "
                              "its campaign with the most coffin violations")
        print(f"- {dataset_label(dataset)}, {setup}: `{os.path.basename(files['best_campaign'])}` (first campaign "
              f"of the best run, {label}), `{os.path.basename(files['best_schedule'])}` (all its campaigns), "
              f"`{os.path.basename(files['crossovers'])}` (best run of each of the {len(comparison)} "
              "mode + crossover combinations)", file=out)
        written.extend(files.values())
    print(f"\nLine color: {color_by}; widths are zoomed so the coffin shape shows (the figures give the true "
          "width range).", file=out)
    return written


def plant_references(rows):
    """Evaluate the plant's own rolling sequence of every dataset of ``rows`` that has one (WRoKS-SMC: slabs with ``plant_position``) under the rows' settings; return ``{dataset: CampaignResult}``.

    The slabs are stored in the plant's rolling order, so the plant sequence is ``range(len(slabs))``; it may split orders, so it is evaluated as a slab permutation (direct mode).
    It is not a GA run and has no seeds; it depends on the plant rules and costs, so it is evaluated for the settings of the report.
    """  # noqa: E501
    references = {}
    for row in rows:
        dataset = row["dataset"]
        if dataset in references or not is_external_instance(dataset):
            continue
        model = make_model(dataset, parse_settings(row["plant_rules"], PLANT_RULE_DEFAULTS, "plant-rules"),
                           parse_settings(row["costs"], COST_DEFAULTS, "costs"), hardness_option(row))
        slabs = model.slab_orders.slabs
        if all("plant_position" in slab for slab in slabs):
            references[dataset] = model.details(list(range(len(slabs))))
    return references


def print_plant_references(rows, scenarios, out=sys.stdout):
    """Print the plant's own sequence of every dataset that has one, next to the best GA mean cost of each GA setup."""
    try:
        references = plant_references(rows)
    except (ExternalDataError, ImportError) as error:
        print(f"\n### Plant sequence (reference)\n\nNot evaluated: {error}", file=out)
        return
    if not references:
        return
    best = defaultdict(list)
    for (_, label, setup), stats in scenarios.items():
        best[label].append(f"{setup}: {stats[0]['mode']} {stats[0]['crossover']} {stats[0]['mean']:,.0f}")
    print("\n### Plant sequence (reference)\n", file=out)
    print("The plant's own rolling order of every dataset, scored with the same objective and settings as the GA runs "
          "(a slab sequence, as in direct mode; not a GA run, no seeds). The plant scheduled for its own rules, not "
          "for this objective.\n", file=out)
    print("| dataset | plant cost | violations | splits | campaigns | heats | waste t | carbon changes "
          "| best GA mean cost |", file=out)
    print("|---|---:|---:|---:|---:|---:|---:|---:|---|", file=out)
    for dataset, result in sorted(references.items(), key=lambda item: dataset_label(item[0])):
        label = dataset_label(dataset)
        print(f"| {label} | {result.total:.0f} | {result.violations} | {result.splits} | {len(result.campaigns)} "
              f"| {result.heats} | {result.heat_waste:.0f} | {result.carbon_changes} | {'; '.join(best[label])} |",
              file=out)


def print_cd_section(rows, value="cost", cd_image=None, alpha=0.05, aggregate="mean", out=sys.stdout):  # noqa: PLR0913
    """Print (and with ``cd_image`` draw) the CD comparisons of ``value`` (:func:`cd_comparisons`)."""
    for comparison in cd_comparisons(rows, alpha, aggregate, value):
        image = None
        if comparison.result is not None and cd_image:
            image = cd_image_name(cd_image, comparison)
            draw_cd_diagram(comparison, image)
        print_cd_comparison(comparison, aggregate, image, out)


def print_control_section(rows, controls, value="cost", cd_image=None, alpha=0.05, aggregate="mean",  # noqa: PLR0913
                          out=sys.stdout):
    """Print (and with ``cd_image`` draw) the comparisons of ``value`` with every control (:func:`control_comparisons`); return their :func:`control_rows`."""  # noqa: E501
    comparisons = control_comparisons(rows, controls, alpha, aggregate, value)
    for comparison in comparisons:
        image = None
        if comparison.result is not None and cd_image:
            image = cd_image_name(cd_image, comparison)
            draw_control_diagram(comparison, image)
        print_control_comparison(comparison, aggregate, image, out)
    return control_rows(comparisons, value)


def print_report(rows, out=sys.stdout, cd_image=None, alpha=0.05, aggregate="mean", pairwise=None,  # noqa: PLR0913
                 pairwise_csv=None, mixed=False, controls=None, control_csv=None, timing=False):
    """Print the settings, the runs that stopped early, the podium table (best crossovers per scenario), the table of all results and the critical difference comparisons (one per GA setup and mode, and overall), in markdown.

    - ``pairwise`` (reference crossover names): also the per-dataset pairwise tests; ``pairwise_csv``: every test to that file
    - ``controls`` (crossover names, e.g. ``["heat", "none"]``): also every crossover against each control (Demšar 2006, :func:`control_comparisons`); ``control_csv``: every test to that file
    - ``timing``: also the time in the crossovers (:func:`print_timing_table`), its CD comparisons and with ``controls`` its comparisons with the controls
    - ``mixed``: the datasets come from different sources (example 15; :func:`print_settings`)
    - ``cd_image``: also draw every diagram (:func:`cd_image_name`)
    """  # noqa: E501
    print_settings(rows, out, mixed)
    print_stop_reasons(rows, out)
    scenarios = summarize(rows)
    print_podium(scenarios, out)
    print_results_table(scenarios, out)
    print_plant_references(rows, scenarios, out)
    tests = []
    for value in ["cost", "crossover_seconds"] if timing else ["cost"]:
        if value == "crossover_seconds":
            print_timing_table(rows, out)
        print_cd_section(rows, value, cd_image, alpha, aggregate, out)
        if controls:
            tests += print_control_section(rows, controls, value, cd_image, alpha, aggregate, out)
    if controls and control_csv:
        write_control_csv(tests, control_csv)
        print(f"\nEvery comparison with a control is in `{control_csv}`.", file=out)
    if pairwise:
        tests = pairwise_tests(rows, pairwise, alpha)
        print_pairwise_summary(tests, alpha, out)
        if pairwise_csv:
            write_pairwise_csv(tests, pairwise_csv)
            print(f"\nEvery test is in `{pairwise_csv}`.", file=out)
