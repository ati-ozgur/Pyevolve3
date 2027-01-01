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

# folder: (heading, {example file without "pyevolve_" and ".py": title})
GROUPS = {
    "general": ("General examples", {
        "ex01_simple": "1: Simple GA",
        "ex01_simple_dbadapter": "1: Simple GA with a DB adapter",
        "ex01_simple_minimize": "1: Simple GA, minimizing",
        "ex02_realgauss": "2: Real genes, Gaussian mutator",
        "ex03_schaffer": "3: Schaffer F6 function",
        "ex04_sigmatrunc": "4: Sigma truncation scaling",
        "ex05_callback": "5: Step callback",
        "ex06_dbadapter": "6: DB adapters",
        "ex07_rastrigin": "7: Rastrigin function",
        "ex08_gauss_int": "8: Integer Gaussian mutator",
        "ex09_g2dlist": "9: 2D list genome",
        "ex10_g1dbinstr": "10: 1D binary string genome",
        "ex11_allele": "11: Alleles",
        "ex13_sphere": "13: Sphere function",
        "ex14_ackley": "14: Ackley function",
        "ex15_rosenbrock": "15: Rosenbrock function",
        "ex16_g2dbinstr": "16: 2D binary string genome",
        "ex17_gtree": "17: Tree genome",
        "ex21_8queens": "21: Eight queens",
        "ex21_nqueens": "21: N queens",
        "ex22_monkey": "22: Infinite monkey theorem",
        "ex23_initial_population": "23: Initial population",
        "ex24_real_minimum_Putnam_B1": "24: Minimum of a real function (Putnam B1)",
        "ex25_sensor_coverage": "25: Sensor coverage",
    }),
    "gp": ("Genetic programming", {
        "ex18_gp": "18: Genetic programming",
        "ex19_gp": "19: Genetic programming on lists",
        "ex20_gp_dotwrite": "20: Write GP trees as dot files",
    }),
    "tsp": ("TSP and CVRP", {
        "ex_tsp_01": "TSP 1: Travelling salesman problem",
        "ex_tsp_02_selector": "TSP 2: Linear ranking selector",
        "ex_tsp_03_ga_crossover_Greedy": "TSP 3: Greedy crossover",
        "ex_tsp_03_ga_crossover_IGX": "TSP 3: IGX crossover",
        "ex_tsp_03_ga_crossover_PMX": "TSP 3: PMX crossover",
        "ex_tsp_04_SelectorExplorationExploitationBalance": "TSP 4: Exploration/exploitation selector",
        "ex_tsp_05_ga_crossover_distance": "TSP 5: Crossovers on gr21",
        "ex_tsp_05_ga_crossover_distance_loop": "TSP 5: Crossovers on fri26, many seeds",
        "ex_tsp_06_ga_hybrid_selection_coordinate": "TSP 6: Hybrid selection, coordinates",
        "ex_tsp_07_ga_hybrid_selection_distance": "TSP 7: Hybrid selection, distances",
        "ex_tsp_08_ga_hybrid_selection_distance": "TSP 8: Hybrid selection, distances (2)",
        "ex_tsp_16_crossover_benchmark": "TSP 16: Crossover benchmark",
        "ex_tsp_17_no_improvement_criteria": "TSP 17: Stop without improvement",
        "ex_cvrp_ga_hybrid_selection": "CVRP: Hybrid selection",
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


def page(name: str, title: str, order: int) -> str:
    file_name = f"{PREFIX}{name}.py"
    docstring = ast.get_docstring(ast.parse((EXAMPLES_DIR / file_name).read_text(encoding="utf-8")))
    lines = ["---", f'title: "{title}"', f"order: {order}", "---", ""]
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
