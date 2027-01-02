"""Writes one docs page per example, ``examples/<group>/<name>.md``, and the overview page ``examples.md``.

The left menu lists the pages of each group folder by itself (the globs in ``_quarto.yml``), in the order of ``GROUPS``.
A new example needs its title here; a new group also needs its glob in ``_quarto.yml``.
"""
import ast
import re
from pathlib import Path


SOURCE_DIR = Path(__file__).resolve().parent
REPOSITORY_DIR = SOURCE_DIR.parents[1]
EXAMPLES_DIR = REPOSITORY_DIR / "examples"
OVERVIEW_FILE = SOURCE_DIR / "examples.md"
PAGES_DIR = SOURCE_DIR / "examples"  # holds only generated pages
PREFIX = "pyevolve_"

# Every example gets a "Run in the browser" button (generate_notebooks.py makes the pages behind it), except these
NOT_IN_BROWSER = {
    "ex04_8_feature_selection": "downloads a dataset",
    "ex_tsp_14_steel_crossover_comparison": "needs hours on many cores",
    "ex_tsp_15_steel_literature_crossover_comparison": "downloads datasets, and needs hours on many cores",
}
# These need more than about two minutes in a browser, which uses only one core
SLOW_IN_BROWSER = {
    "ex04_solutions", "ex06_3_selectors_compared", "ex06_solutions", "ex07_solutions", "ex08_solutions",
    "ex09_1_initial_population", "ex09_solutions", "ex10_1_fair_comparison", "ex10_3_crossover_benchmark",
    "ex10_solutions", "ex11_7_relatives", "ex11_solutions", "ex12_1_n_queens", "ex12_2_thief_in_the_warehouse",
    "ex12_3_staff_rostering", "ex12_4_sensor_coverage", "ex12_5_a_year_of_rosters", "ex12_solutions",
    "ex13_1_why_tours_break", "ex13_11_hybrid_ga", "ex13_solutions", "ex_tsp_12_steel_coffin_campaigns",
    "ex_tsp_13_steel_slab_campaigns",
}

# folder: (heading, {example file without "pyevolve_" and ".py": title})
GROUPS = {
    "02_before_the_ga": ("2. Before the GA", {
        "ex02_1_four_landscapes": "2.1: Four landscapes",
        "ex02_2_one_setting": "2.2: From random search to hill climbing",
        "ex02_3_simulated_annealing": "2.3: Simulated annealing",
        "ex02_solutions": "Solutions of chapter 2",
    }),
    "03_first_ga": ("3. First GA", {
        "ex03_1_onemax_by_hand": "3.1: OneMax, a GA by hand",
        "ex03_2_onemax_pyevolve": "3.2: OneMax with Pyevolve",
        "ex03_3_minimize": "3.3: Minimizing",
        "ex03_4_step_callback": "3.4: Step callback",
        "ex03_solutions": "Solutions of chapter 3",
    }),
    "04_representation": ("4. Representation", {
        "ex04_1_thief_in_the_shop": "4.1: The thief in the shop",
        "ex04_2_text_matching": "4.2: Text matching",
        "ex04_3_deepest_point": "4.3: The deepest point of the lake",
        "ex04_4_tour": "4.4: A tour of ten cities",
        "ex04_5_smiley": "4.5: The smiley",
        "ex04_6_pc": "4.6: A PC for 1,000 euros",
        "ex04_7_three_codings": "4.7: One problem, three codings",
        "ex04_8_feature_selection": "4.8: Feature selection",
        "ex04_solutions": "Solutions of chapter 4",
    }),
    "05_fitness": ("5. Fitness", {
        "ex05_1_problem_to_score": "5.1: From problem to score",
        "ex05_2_why_scaling": "5.2: Why scaling",
        "ex05_solutions": "Solutions of chapter 5",
    }),
    "06_selection": ("6. Selection", {
        "ex06_1_who_gets_chosen": "6.1: Who gets chosen?",
        "ex06_2_takeover_time": "6.2: Takeover time",
        "ex06_3_selectors_compared": "6.3: Selectors compared",
        "ex06_solutions": "Solutions of chapter 6",
    }),
    "07_crossover": ("7. Crossover", {
        "ex07_1_cut_and_mix": "7.1: Cut and mix",
        "ex07_2_does_the_cut_matter": "7.2: Does the cut matter?",
        "ex07_3_real_crossover": "7.3: Crossover for real numbers",
        "ex07_solutions": "Solutions of chapter 7",
    }),
    "08_mutation": ("8. Mutation", {
        "ex08_1_step_size": "8.1: Small and large steps",
        "ex08_2_mutation_rate": "8.2: The mutation rate",
        "ex08_3_what_each_operator_does": "8.3: What does each operator do?",
        "ex08_solutions": "Solutions of chapter 8",
    }),
    "09_population": ("9. Population and stopping", {
        "ex09_1_initial_population": "9.1: Initial population",
        "ex09_2_elitism": "9.2: Elitism",
        "ex09_3_population_size": "9.3: Population size or generations?",
        "ex09_4_early_convergence": "9.4: Early convergence",
        "ex09_5_no_improvement": "9.5: Stop without improvement",
        "ex09_6_why_a_ga_works": "9.6: Why does a GA work?",
        "ex09_solutions": "Solutions of chapter 9",
    }),
    "10_experiments": ("10. Fair experiments", {
        "ex10_1_fair_comparison": "10.1: A fair comparison",
        "ex10_2_db_adapters": "10.2: Store statistics with DB adapters",
        "ex10_3_crossover_benchmark": "10.3: Crossover benchmark",
        "ex10_4_choosing_parameters": "10.4: Choosing parameters",
        "ex10_solutions": "Solutions of chapter 10",
    }),
    "11_functions": ("11. Function optimization", {
        "ex11_1_sphere": "11.1: Sphere function",
        "ex11_2_rosenbrock": "11.2: Rosenbrock function",
        "ex11_3_rastrigin": "11.3: Rastrigin function",
        "ex11_4_ackley": "11.4: Ackley function",
        "ex11_5_schaffer": "11.5: Schaffer F6 function",
        "ex11_6_putnam_b1": "11.6: Putnam B1 problem",
        "ex11_7_relatives": "11.7: The relatives of the GA",
        "ex11_solutions": "Solutions of chapter 11",
    }),
    "12_constraints": ("12. Constraints", {
        "ex12_1_n_queens": "12.1: N queens",
        "ex12_2_thief_in_the_warehouse": "12.2: The thief in the warehouse",
        "ex12_3_staff_rostering": "12.3: Staff rostering",
        "ex12_4_sensor_coverage": "12.4: Sensor coverage",
        "ex12_5_a_year_of_rosters": "12.5: A year of rosters",
        "ex12_6_several_objectives": "12.6: Several objectives",
        "ex12_solutions": "Solutions of chapter 12",
    }),
    "13_permutations": ("13. Permutations and TSP", {
        "ex13_1_why_tours_break": "13.1: Why do tours break?",
        "ex13_2_eight_queens": "13.2: Eight queens",
        "ex13_3_tsp": "13.3: Travelling salesman problem",
        "ex13_4_tsp_linear_ranking": "13.4: TSP, linear ranking selector",
        "ex13_5_tsp_three_crossovers": "13.5: TSP, PMX, IGX and Greedy crossover",
        "ex13_6_tsp_balance_selector": "13.6: TSP, exploration/exploitation selector",
        "ex13_7_tsp_all_crossovers": "13.7: TSP, all crossovers, many seeds",
        "ex13_8_tsp_hybrid_selection_images": "13.8: TSP, hybrid selection, coordinates",
        "ex13_9_tsp_hybrid_selection": "13.9: TSP, hybrid selection, distances",
        "ex13_10_cvrp_hybrid_selection": "13.10: CVRP, hybrid selection",
        "ex13_11_hybrid_ga": "13.11: Hybrid GA with local search",
        "ex13_solutions": "Solutions of chapter 13",
    }),
    "steel": ("Steel slab sequencing", {
        "ex_tsp_09_steel_slabs": "TSP 9: Steel slabs as a TSP",
        "ex_tsp_10_steel_slabs_direct": "TSP 10: Steel slabs without a TSP file",
        "ex_tsp_11_steel_orders": "TSP 11: Steel orders",
        "ex_tsp_12_steel_coffin_campaigns": "TSP 12: Order campaigns, coffin shape",
        "ex_tsp_13_steel_slab_campaigns": "TSP 13: Slab campaigns, coffin shape",
        "ex_tsp_14_steel_crossover_comparison": "TSP 14: Crossover comparison",
        "ex_tsp_15_steel_literature_crossover_comparison": "TSP 15: Literature crossover comparison",
    }),
    "gp": ("Genetic programming", {
        "ex_gp_1_tree": "GP 1: Tree genome",
        "ex_gp_2_formula": "GP 2: Find a formula",
        "ex_gp_3_lists": "GP 3: Genetic programming on lists",
        "ex_gp_4_dot_files": "GP 4: Write trees as dot files",
    }),
}


def check_titles() -> None:
    """Every example file has exactly one title, and every title has its file."""
    files = {path.stem.removeprefix(PREFIX) for path in EXAMPLES_DIR.glob(PREFIX + "ex*.py")}
    titled = [name for _, titles in GROUPS.values() for name in titles]
    problems = {
        "examples without a title": files - set(titled),
        "titles without an example file": set(titled) - files,
        "examples with two titles": {name for name in titled if titled.count(name) > 1},
    }
    for problem, names in problems.items():
        if names:
            raise ValueError(f"{problem} in GROUPS of {Path(__file__).name}: {', '.join(sorted(names))}")


def browser_lessons() -> list[str]:
    """The examples that run in the browser, in the order of the menu."""
    return [name for _, titles in GROUPS.values() for name in titles if name not in NOT_IN_BROWSER]


def slow_note(name: str) -> str:
    """What the reader of a slow lesson should know before the start, or an empty text."""
    if name not in SLOW_IN_BROWSER:
        return ""
    return "This program needs several minutes in the browser; with fewer seeds or generations it is faster."


def page_of(name: str) -> str:
    """The docs page of an example, relative to docs/source."""
    return next(f"examples/{folder}/{name}.md" for folder, (_, titles) in GROUPS.items() if name in titles)


def page(name: str, title: str, order: int) -> str:
    file_name = f"{PREFIX}{name}.py"
    docstring = ast.get_docstring(ast.parse((EXAMPLES_DIR / file_name).read_text(encoding="utf-8")))
    lines = ["---", f'title: "{title}"', f"order: {order}", "---", ""]
    if name not in NOT_IN_BROWSER:  # raw HTML, because the page does not exist yet when Quarto checks the links
        button = f'<a class="btn btn-primary" href="../../run/{name}.html">Run in the browser</a>'
        lines += ["```{=html}", f"<p>{button} {slow_note(name)}".rstrip() + "</p>", "```", ""]
    if docstring:
        docstring = "\n".join(line.rstrip() for line in docstring.splitlines())
        # The docstrings link relative to docs/source; a leading slash means that folder on every page
        docstring = re.sub(r"\]\((?!https?:|mailto:|#|/)", "](/", docstring)
        # "::" before a code block is reST; Markdown would show both colons
        docstring = re.sub(r"(?<!:)::$", ":", docstring, flags=re.MULTILINE)
        lines += [docstring, ""]
    lines += [
        f"Filename: `examples/{file_name}`",
        "",
        "```python",
        f"{{{{< include ../../../../examples/{file_name} >}}}}",
        "```",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    check_titles()
    for old_page in PAGES_DIR.glob("*/*.md"):
        old_page.unlink()

    overview = [
        "# Examples",
        "",
        "All the examples can be downloaded from the [download sec](intro.md#download_sec) section, **they are not** "
        "included in the installation package.",
        "",
    ]
    count = 0
    for folder, (heading, titles) in GROUPS.items():
        (PAGES_DIR / folder).mkdir(parents=True, exist_ok=True)
        overview += [f"## {heading}", ""]
        for order, (name, title) in enumerate(titles.items(), start=1):
            (PAGES_DIR / folder / f"{name}.md").write_text(page(name, title, order), encoding="utf-8")
            overview.append(f"- [{title}](examples/{folder}/{name}.md)")
            count += 1
        overview.append("")

    OVERVIEW_FILE.write_text("\n".join(overview), encoding="utf-8")
    print(f"Generated {OVERVIEW_FILE} and {count} example pages in {PAGES_DIR}.")


if __name__ == "__main__":
    main()
