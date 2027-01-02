"""Compare the selectors of the code of 2024 with the selectors that the article describes.

    python articleReproduce/eebs_2025/report.py eebs_2025_results.csv --output report

It reads one or more results files of `run.py`, and writes `report.md`, `comparison.csv` and critical difference diagrams.
Runs of the version `code` that are not in the files come from `published_results.csv`, which has the same values.
"""  # noqa: E501
import argparse
import collections
import csv
from pathlib import Path
from statistics import mean

from pyevolve.cd_diagram import compute_cd
from pyevolve.statistical_tests import format_pvalue, mann_whitney_u

PUBLISHED = Path(__file__).resolve().parent / "published_results.csv"
SELECTORS = ("ERS", "LRS", "FPS", "TS", "SRS", "NTS", "EEBS")
CROSSOVERS = ("PMX", "OX", "CX")
ASYMMETRIC = ("br17", "ft", "p43", "ry48p", "kro124p", "rbg")  # how the names of these instances begin
ALPHA = 0.05
TOLERANCE = 1e-4

# which version of a selector a scenario uses; all others are those of the code
SCENARIOS = {
    "As published": (),
    "SRS and FPS as in the article": ("SRS", "FPS"),
    "All selectors as in the article": SELECTORS,
}


def read_results(paths):
    """`{(crossover, problem, selector, version): {seed: best}}`"""
    results = collections.defaultdict(dict)
    for path in paths:
        with open(path, newline="") as csv_file:
            for row in csv.DictReader(csv_file):
                key = row["crossover"], row["problem"], row["selector"], row.get("version") or "code"
                results[key][int(row["seed"])] = float(row["best"])
    return dict(results)


def check_reruns(rerun, published):
    """How many runs of the version `code` give exactly the published value, and the runs that do not"""
    equal, different = 0, []
    for key, runs in rerun.items():
        for seed, best in runs.items():
            old = published.get(key, {}).get(seed)
            if key[3] != "code" or old is None:
                continue
            if abs(best - old) <= TOLERANCE:
                equal += 1
            else:
                different.append((*key[:3], seed, old, best))
    return equal, different


def complete_problems(rerun, crossover):
    """`{problem: seeds}` of the problems that have runs of the version `article` for every selector"""
    problems = {}
    for problem in dict.fromkeys(key[1] for key in rerun if key[0] == crossover):
        seeds = [set(rerun.get((crossover, problem, selector, "article"), ())) for selector in SELECTORS]
        common = sorted(set.intersection(*seeds))
        if common:
            problems[problem] = common
    return problems


def scenario_samples(results, crossover, problems, corrected):
    """`{problem: {selector: [best of every seed]}}` for one scenario"""
    return {problem: {selector: [results[crossover, problem, selector, "article" if selector in corrected else "code"]
                                 [seed] for seed in seeds] for selector in SELECTORS}
            for problem, seeds in problems.items()}


def summarize(samples, function):
    return {problem: {selector: function(values) for selector, values in row.items()}
            for problem, row in samples.items()}


def markdown_table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return lines + ["| " + " | ".join(str(cell) for cell in row) + " |" for row in rows] + [""]


def rank_rows(scenarios, function, chosen):
    """One line of average ranks per scenario"""
    for name, samples in scenarios.items():
        table = summarize({problem: row for problem, row in samples.items() if chosen(problem)}, function)
        if len(table) < 2:  # noqa: PLR2004
            continue
        result = compute_cd(table, minimize=True, alpha=ALPHA)
        ranks = result.average_ranks
        best = min(ranks.values())
        yield [name, *(f"**{ranks[s]:.2f}**" if ranks[s] == best else f"{ranks[s]:.2f}" for s in SELECTORS),
               f"{result.cd:.2f}", format_pvalue(result.friedman.f_pvalue)]


def is_asymmetric(problem):
    return problem.startswith(ASYMMETRIC)


def rank_section(scenarios, problems):
    groups = {"all": lambda problem: True, "symmetric": lambda problem: not is_asymmetric(problem),
              "asymmetric": is_asymmetric}
    lines = []
    for measure, function in (("average tour", mean), ("best tour", min)):
        for group, chosen in groups.items():
            rows = list(rank_rows(scenarios, function, chosen))
            if rows:
                count = sum(chosen(problem) for problem in problems)
                lines += [f"Average ranks by the {measure}, {group} problems ({count}):", ""]
                lines += markdown_table(["Scenario", *SELECTORS, "CD", "Friedman p"], rows)
    return lines


def count_wins(pairs):
    """Shorter and longer averages, and how many of each are significant, of `[(first sample, second sample)]`"""
    counts = collections.Counter()
    for first, second in pairs:
        if mean(first) == mean(second):
            counts["equal"] += 1
            continue
        side = "shorter" if mean(first) < mean(second) else "longer"
        counts[side] += 1
        counts[side + " significant"] += mann_whitney_u(first, second).pvalue < ALPHA
    return [f"{counts['shorter']} ({counts['shorter significant']})",
            f"{counts['longer']} ({counts['longer significant']})", counts["equal"]]


def version_section(scenarios):
    """What the version of the article changes for each selector"""
    code, article = scenarios["As published"], scenarios["All selectors as in the article"]
    rows = []
    for selector in SELECTORS:
        change = mean(100 * (mean(article[p][selector]) / mean(code[p][selector]) - 1) for p in code)
        rows.append([selector, *count_wins([(article[p][selector], code[p][selector]) for p in code]),
                     f"{change:+.1f}%"])
    return ["The version of the article against the code, number of problems (significant ones in brackets):", "",
            *markdown_table(["Selector", "Article version shorter", "Article version longer", "Equal",
                             "Average change of the tour"], rows)]


def eebs_section(scenarios):
    lines = []
    for name, samples in scenarios.items():
        rows = [[other, *count_wins([(row["EEBS"], row[other]) for row in samples.values()])]
                for other in SELECTORS[:-1]]
        lines += [f"EEBS against the others, scenario '{name}' (significant ones in brackets):", "",
                  *markdown_table(["Against", "EEBS shorter", "EEBS longer", "Equal"], rows)]
    return lines


def average_section(scenarios):
    """The comparison table: the average tours of both versions for every problem"""
    code, article = scenarios["As published"], scenarios["All selectors as in the article"]
    rows = []
    for problem in code:
        for name, samples in (("code", code), ("article", article)):
            averages = {selector: mean(samples[problem][selector]) for selector in SELECTORS}
            best = min(averages.values())
            rows.append([problem if name == "code" else "", name,
                         *(f"**{averages[s]:.1f}**" if averages[s] == best else f"{averages[s]:.1f}"
                           for s in SELECTORS)])
    return ["Average tours (the shortest of a line in bold):", "",
            *markdown_table(["Problem", "Version", *SELECTORS], rows)]


def comparison_rows(results, crossover, problems):
    for problem, seeds in problems.items():
        for selector in SELECTORS:
            code, article = ([results[crossover, problem, selector, version][seed] for seed in seeds]
                             for version in ("code", "article"))
            yield [crossover, problem, selector, len(seeds), min(code), round(mean(code), 2), min(article),
                   round(mean(article), 2), round(100 * (mean(article) / mean(code) - 1), 2),
                   f"{mann_whitney_u(code, article).pvalue:.3g}"]


def draw_diagrams(scenarios, crossover, folder):
    """One CD diagram per scenario (by the average tour); nothing without matplotlib"""
    try:
        import matplotlib
        matplotlib.use("Agg")
        from pyevolve.graph import graph_cd_diagram
    except ImportError:
        return
    for name, samples in scenarios.items():
        if len(samples) > 1:
            result = compute_cd(summarize(samples, mean), minimize=True, alpha=ALPHA)
            graph_cd_diagram(result.average_ranks, result.cd, result.cliques, f"{crossover}: {name}",
                             str(folder / f"cd_{crossover}_{name.replace(' ', '_').lower()}.png"))


def check_section(rerun, published):
    equal, different = check_reruns(rerun, published)
    if not equal and not different:
        return ["The runs of the code of 2024 were not repeated: their values are the published ones.", ""]
    lines = ["## Do the runs repeat the published results?", "",
             f"{equal} of {equal + len(different)} runs with the code of 2024 give exactly the published tour length.",
             ""]
    if different:
        lines += markdown_table(["Crossover", "Problem", "Selector", "Seed", "Published", "Now"], different[:50])
    return lines


INTRODUCTION = """# The selectors of the 2025 EEBS article: code against text

Dalkılıç, Özgür and Erdem (2025), *Balancing exploration and exploitation in genetic algorithm optimization: a novel selection operator*, Evolutionary Intelligence 18, 40.

All runs use the GA engine, the crossovers and the mutator of 2024, and differ only in the selectors.
"Code" is the selector of the program of 2024, and "article" the selector that the text describes.
Shorter tours are better, and rank 1 is the best.
A significant difference has p < 0.05 in the Mann-Whitney U test for one problem, without a correction for the number of problems.
"""  # noqa: E501


def write_report(paths, folder):
    published, rerun = read_results([PUBLISHED]), read_results(paths)
    results = {key: {**published.get(key, {}), **rerun.get(key, {})} for key in {**published, **rerun}}
    folder.mkdir(parents=True, exist_ok=True)
    lines, rows = [INTRODUCTION, *check_section(rerun, published)], []
    for crossover in CROSSOVERS:
        problems = complete_problems(rerun, crossover)
        if not problems:
            continue
        scenarios = {name: scenario_samples(results, crossover, problems, corrected)
                     for name, corrected in SCENARIOS.items()}
        seeds = sorted({len(values) for values in problems.values()})
        lines += [f"## Crossover {crossover}", "",
                  f"{len(problems)} problems, {' to '.join(str(n) for n in dict.fromkeys((seeds[0], seeds[-1])))} "
                  "runs for each problem, selector and version.", ""]
        lines += rank_section(scenarios, problems) + version_section(scenarios) + eebs_section(scenarios)
        lines += average_section(scenarios)
        rows += comparison_rows(results, crossover, problems)
        draw_diagrams(scenarios, crossover, folder)
    (folder / "report.md").write_text("\n".join(lines), encoding="utf-8")
    with open(folder / "comparison.csv", "w", newline="") as csv_file:
        writer = csv.writer(csv_file, lineterminator="\n")
        writer.writerow(["crossover", "problem", "selector", "runs", "code_best", "code_average", "article_best",
                         "article_average", "change_percent", "p"])
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("results", nargs="+", type=Path, help="results files of run.py")
    parser.add_argument("--output", type=Path, default=Path("eebs_2025_report"))
    args = parser.parse_args()
    write_report(args.results, args.output)
    print((args.output / "report.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
