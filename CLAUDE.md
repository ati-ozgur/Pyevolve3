# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Pyevolve3 is a Python 3 port of the Pyevolve genetic algorithm framework (forked from BubaVV/Pyevolve, originally perone/Pyevolve).
Current development focus is on additional GA operators, especially permutation operators for the Traveling Salesperson Problem (TSP) and related routing problems (CVRP).
Minimum Python is 3.9; CI tests 3.9–3.13 (`mise.toml` pins 3.13 locally).

Workflow: no pull request merges; changes are committed directly to `master`.
The tests workflow running only on pushes to `master` (no `pull_request` trigger) is intentional.

## Commands

```bash
pip install -e ".[test,examples]"              # packaging is pyproject.toml only (setuptools backend)
python -m build                                # sdist + wheel (needs `pip install build`)

pytest                                         # full test suite
coverage run -m pytest && coverage report     # what CI runs; fails below fail_under (pyproject.toml)
pytest tests/test_crossovers_G1DListTsp.py     # single file
pytest tests/test_mutators.py::G1DBinaryStringMutatorsTestCase::test_swap_mutator_small_pmut  # single test (Class::method)

# Lint: CI fails on any finding; config in pyproject.toml (line-length 120, mccabe 10, pylint design limits).
# Functions with many keyword arguments or long branching opt out per function with `# noqa: PLR0913` / `C901, PLR0912`.
ruff check .                                   # the CI gate

# Markdown and docstrings: one sentence per line, breaks only after . ? ! (no column wrapping); CI fails otherwise.
# A docstring with a line over 120 characters gets `# noqa: E501` after its closing quotes (the tool adds it).
# `#` comments follow the same rule: a new line after . ? ! or, in a long sentence, after ; or : or before a connecting word (and, but, while, ...).
# The tool joins wrapped comment prose and splits it so; it leaves code, lists, separators, labels (`sister: ...`) and todo notes alone, and a comment it cannot fit in 120 characters as it is.
python tools/reflow_md.py --check $(git ls-files '*.md' '*.py')   # what CI runs
python tools/reflow_md.py FILE.md pyevolve/Util.py   # reflow in place (.py: its docstrings)

# Examples (CI runs these via manual workflow_dispatch only)
python examples/pyevolve_ex13_3_tsp.py
for f in examples/pyevolve_ex13_*.py; do python "$f"; done

# Docs (Quarto + quartodoc, published to GitHub Pages from docs/source)
python docs/source/generate_examples.py        # regenerates docs/source/examples.md and one page per example in docs/source/examples/
docs/build_docs.sh                             # quartodoc build && quarto render && generate_notebooks.py
# docs/source/eight_queens.qmd runs examples/pyevolve_ex13_2_eight_queens.py in {python} cells at render time (no freeze, no stored results):
# docs/source/sensor_coverage.qmd does the same with examples/pyevolve_ex12_4_sensor_coverage.py, but only its short runs (QUICK) to keep the build short.
# rendering needs jupyter (docs/requirements.txt) and the examples extra.
```

Dependencies: the core library has no third-party dependencies (keep it that way; e.g. use `random`, not numpy, in operators).
The one exception is an optional speed-up: GX with `gx_very_greedy` (VGX) uses numpy when it can be imported and gives the same children in pure Python (a test compares both).
Extras in `pyproject.toml`: `graph` (matplotlib), `planning` (numpy, Pillow, scikit-fuzzy plus scipy, networkx, packaging, which scikit-fuzzy imports without declaring — needed by `pyevolve.planning`), `examples` (`graph` + `planning` + `external`, and scikit-learn for lesson 4.8, whose dataset is downloaded and never committed), `test`.
The package version comes from `pyevolve.__version__`.

## Architecture

### Engine / population / genome, wired together by FunctionSlots

- `pyevolve/GSimpleGA.py` — `GSimpleGA` engine.
  `evolve()` loops `step()`; each step clones the population, selects pairs, applies crossover (always if `pCrossover >= 1.0`, else by coin flip), mutates, evaluates, applies elitism (respecting `minimax`; the elites are not evaluated again, `setElitismReevaluation(True)` switches that on for noisy evaluators), and sorts.
  Termination is via `nGenerations`, `setMaxTime`, or the `terminationCriteria` slot (e.g. `RawScoreCriteria`, `ConvergenceCriteria`, `NoImprovementCriteria`).
  `stepCallback` slot runs every generation.
- `pyevolve/GPopulation.py` — holds individuals, evaluation (optional multiprocessing), scaling, sorting, statistics.
- `pyevolve/representations/GenomeBase.py` — every genome has four `FunctionSlot`s: `evaluator`, `initializator`, `mutator`, `crossover`.
  Genome types: `G1DList`, `G1DBinaryString`, `G2DList`, `G2DBinaryString`, `GTree` (incl. GP trees), plus `GAllele` for per-position allele sets.
- `pyevolve/FunctionSlot.py` — the plugin mechanism.
  Operators are **plain functions** assigned with `slot.set(fn)` / `slot += fn`, not subclasses.
  Signatures:
  - initializator: `fn(genome, **args)`
  - mutator: `fn(genome, **args)` → returns number of mutations (`args["pmut"]`, `args["ga_engine"]`)
  - crossover: `fn(genome, **args)` → `(sister, brother)`; uses `args["mom"]`, `args["dad"]`, `args["count"]` (1 or 2; `None` for a child not requested)
  - selector: `fn(population, **args)` → individual
  - evaluator: `fn(genome)` → score
- `pyevolve/Consts.py` — all defaults (`CDefGA*`, default operators per genome type, `minimaxType`, `CDefRangeMin/Max`, etc.).
  Defaults for a new operator/genome usually belong here.

### Operator packages

- `perturbations/` — crossovers and mutators, one module per genome type.
  TSP/permutation crossovers live in the subpackage `perturbations/permutation/`, one module per family: `order.py` (OX, OX2, OX6, POS, MPX, HX, TPX, CutCrossfill, PPX, UPPX, PBX), `mapping.py` (PMX/IPMX, EPMX, UPMX, PropMC), `cycle.py` (CX, CX1, ICX, CX2), `edge.py` (ERX), `assembly.py` (EAX, a port of the authors' C++ code GA-EAX; `tests/test_crossovers_eax.py` replays the C++ code's random draws from `tests/data/eax_cpp_reference.json`, recorded by `tools/eax_cpp_reference/generate.py`), `partition.py` (GPX2, written from the paper of Tinós et al. 2020: the authors' C++ code is GPL, so never port it; `tools/gpx2_cpp_reference/generate.py` only runs it as a black box to record `tests/data/gpx2_cpp_reference.json`), `greedy.py` (GX/VGX, IGX, UHX, SCX, DPX) and `subtour.py` (SRX with its sub-tour helpers, CSOX, CSRX, GSX); `mutation.py` holds the permutation mutators (the six of Larrañaga et al. 1999: EM `G1DListMutatorExchange`, ISM, DM, SIM, IVM, SM); `_common.py` holds shared helpers that draw no random numbers (`_empty_child`, `_positions`, ...), and `__init__.py` re-exports every crossover and mutator.
  A helper that draws random numbers lives in the module of the crossover that calls it, so a test patches one module per crossover (e.g. `pyevolve.perturbations.permutation.order.rand_randint`); a new crossover goes into its family's module (and its module into `docs/source/_quarto.yml` and `module_crossovers.md` if it starts a new family).
  `MutatorG1DList.G1DListMutatorSwap` (per-gene `pmut`, the default `G1DList` mutator) is a different operator from the permutation mutators, which make at most one move per genome.
  Permutation crossovers must produce valid tours; `tests/test_permutation_invariants.py` checks that (the crossovers do not check their children at runtime, for speed).
  `docs/source/permutation_crossovers.qmd` is the overview and `docs/source/crossovers/<name>.md` explains each one with a worked example (produced by running the code); update them when a crossover's behaviour changes, and add a page for a new one.
  `docs/source/permutation_mutations.qmd` does the same for the mutators on one page (worked examples, the share of calls that change nothing, timings); update it when a mutator changes or is added.
  `tests/test_crossovers_G1DListTsp_golden.py` replays recorded outputs (`tests/data/tsp_crossover_golden.json`): a speed-up of a crossover must keep its children and its random draws identical.
  Add every new permutation crossover to `PERMUTATION_CROSSOVERS` in `planning/tsp_helper.py` (and to `DISTANCE_AWARE_CROSSOVERS` if it needs distances) and to the golden file, and every new permutation mutator to `PERMUTATION_MUTATORS` there (`tests/test_permutation_invariants.py` checks both registries against the package's exports and sweeps every registered operator, seeded: valid tours, parents unchanged, `count=1` works; GSimpleGA uses `count=1` for the last child of an odd-sized population).
- `perturbations/MutationRate.py` — what *pmut* means: `GSimpleGA.setMutationRate` is the old mix (a chance per gene while `pmut * genes < 1`, else a fixed rounded number), `setGeneMutationRate` passes `per_gene=True`, `setGenomeMutationCount` passes `mutation_count`.
  A new mutator gets its number from `expected_mutations(args, genes)` and declares its unit with `@mutation_unit("gene"|"part"|"genome")`, so the engine can refuse a setting that does not fit.
  `tests/test_mutators_golden.py` replays the results of the mix (`tests/data/mutator_golden.json`): they must not change.
- `selections/` — `Selectors.py` (roulette, tournament, rank, uniform, …) and `SelectionRank.py`.
- `initializations/` — per-genome initializers; `InitializationPermutations.py` for TSP random tours.

### Passing problem data to operators

Operators receive data through parameter dicts, not globals:
- `genome.setParams(...)` → read in operators via `genome.getParam(key, default)` or `genome.internalParams`.
  Distance-aware TSP crossovers (`DISTANCE_AWARE_CROSSOVERS`: Greedy/GX, IGX, SCX, CSOX, SRX, CSRX, DPX, UHX, EAX, GPX2) require `distance_matrix_list` / `distance_matrix_dict` set on the genome and raise `ValueError` otherwise.
  Params are copied on `clone()`, so every individual sees them.
- `ga.setParams(...)` → read from `ga_engine.getParam(...)` in callbacks/termination criteria.

### Planning package (TSP/CVRP harness and datasets)

- `pyevolve/planning/` holds the TSP/CVRP experiment code and data that ships with the package (extra `planning`: numpy, Pillow, scikit-fuzzy and its undeclared deps; core `pyevolve` never imports `pyevolve.planning`, so it stays dependency-free).
- `planning/datasets.py` loads the bundled instances via `importlib.resources`: `data/tsp/*.tsp` (`load_tsp_problem`), `data/vrp/{small,big}/*.vrp` (`load_vrp_problem`).
  Non-standard CVRP files (Golden_*, Li_*: depot given as coordinates, `EDGE_WEIGHT_TYPE: FUNCTION`) are normalized while parsing (depot → node 0, exact Euclidean distances).
- `planning/tsplib.py` is the in-house TSPLIB/CVRPLIB parser (`parse_tsplib` → `TsplibProblem` with `get_nodes()`, `get_weight(i, j)`, `node_coords`, `demands`, `depots`, `capacity`, `vehicles`, …); it replaced the `tsplib95` dependency and must keep giving the same weights (EUC_2D/ATT/GEO/XRAY rounding per the TSPLIB spec).
- `planning/tsp_helper.py` → `run_tsp(problem_name, crossover_method, mutation_method, selection_method, ...)` is the shared driver for the TSP experiments (`pyevolve_ex13_*`): it loads a bundled TSPLIB instance (or generates random cities when `problem_name` contains "random"), sets distance matrices on the genome, minimizes tour length, logs results to `./experiments` and (with Pillow) writes tour images to `./tsp_img` — both relative to the current working directory.
  `crossover_method` may be a string key into `PERMUTATION_CROSSOVERS` (all 31 permutation crossovers; the benchmark's `BENCHMARK_CROSSOVERS` is the same dict) or a function, `mutation_method` a key into `PERMUTATION_MUTATORS` (`"EM"`, `"ISM"`, `"DM"`, `"SIM"`, `"IVM"`, `"SM"`; default EM) or a function.
- `planning/steel/` is the steel slab sequencing package (data in `data/steel/*.csv`, one slab per row, orders by `piece_id` prefix): `slabs.py` (CSV reading, bundled datasets, `SlabOrders`), `generator.py` (synthetic backlog per the paper's Table 1: `generate_slabs`, `write_slabs_csv`, the `pyevolve_steel_generate` console script in `pyproject.toml`; the bundled `slab_data_synthetic_{1,2,7}day_seed{1,2}.csv` are 1/2/7 days of production at 25 heats x 200 t, regenerated with `--synthetic-datasets pyevolve/planning/data/steel`; the 38 article datasets `ARTICLE_DATASETS`, `slab_data_synthetic_<days>day_c<5|10|cont>_o<50-400|250-350>_seed<n>.csv`, with `--article-datasets`; both checked by tests, so a generator change must keep the existing files identical), `costs.py` (transition costs `cost(from_slab, to_slab)` incl. the Kosiba et al. 1992 width/thickness/hardness penalty tables, registry `TRANSITION_COSTS`; the penalty constants and the one definition of the full sequence cost, `cost_components` / `campaign_cost`: the campaign models only measure a `CostBreakdown`), `tsp.py` (TSPLIB conversion, `python -m pyevolve.planning.steel`), `sequencing.py` (GA evaluators, rolling campaign/coffin models, order-preserving operators; `campaign_profiles` lists every campaign slab by slab with the model's own warm-up/body phases, violations and heats — a test keeps it in step with `SlabCampaignModel`/`OrderCampaignModel`), `plot.py` (coffin-shape figures `draw_campaign` / `draw_schedule` / `draw_comparison`, colored by carbon etc.; matplotlib imported inside the functions; example 14 keeps each run's best slab order in the CSV `sequence` column and draws them with `--coffin-dir`).
  Examples 14 and 15 are thin command lines over `comparison.py` (settings, crossovers, GA setups, datasets, `run_task` / `evolve`, the resumable results CSV with `upgrade_row` for older files), `comparison_report.py` (tables, CD, comparisons with a control, crossover times, pairwise tests, coffin figures; needs only the CSV) and `comparison_cli.py` (`build_parser`, `prepare_args`, `run_or_report`); tests patch names such as `load_external_orders` in `pyevolve.planning.steel.comparison`.
  Every run row also records `crossover_seconds` / `crossover_calls` (a timer around the crossover, no random draws), `cpu_seconds`, `cpu_model` and `code_version` (`git describe` + commit).
  Example 15 (the literature comparison) mixes sources in one CSV (`--dataset article-2026-12-14`, crossovers `article-2026-12-14` = `article`: 12 generated seed-1 design cells, 2 csp, Torres A-D, 9 WRoKS = 27; `mixed=True`, `data_source` then per dataset), one heat size per run (`--heat-size 150|200|250`, `LITERATURE_PLANT_RULES`, 150 t in 1950 t campaigns), reports `--control heat none` (Demšar comparisons with a control) and `--timing` by default, and runs with `steel-literature-comparison.yml` (GitHub-hosted by default, split into shards whose CSVs the report job merges; or on the self-hosted runner in one job, results kept on the runner per ref and commit so a stopped run resumes).
  The GA settings (`GA_DEFAULTS`) are the same for every setup: `selection=tournament` (pool 3) and `crossover_rate` 0.9; `selection=split sorted_crossover_rate=0.5` (`SPLIT_GA`) is the setting of the v4 and article-2026-12-14 runs (sorted start: linear ranking, 0.5), which the v4 replay test uses, and `upgrade_ga` reads their `ga` column in these keys; every row records `initial_cost` (the best of the initial population, via `stepCallback`, no random draws).
  Example 14's CD comparisons use one problem per dataset (seeds aggregated first, never one problem per seed), with GA setup and mode part of the algorithm (the sorted start is one setup per `--sorted-share`, `sorted start 20%` etc., the share also in the `sorted_share` column; v4 rows are read as 20% by `upgrade_row`); `--pairwise` adds per-dataset Mann-Whitney / Holm / A12 tests (`statistical_tests.mann_whitney_u`, `holm`, `vargha_delaney_a12`); `--shard K/N` splits the runs for the GitHub Actions jobs; `--dataset article` selects the article grid plus the csp datasets.
  Everything is re-exported from `pyevolve.planning.steel`; tests patch the `rand_*` names in `pyevolve.planning.steel.sequencing`.
  `external.py` downloads datasets without a licence (Torres et al. 2024, `torres2024`) from the authors' repository at a pinned commit into a cache outside the package (`PYEVOLVE_DATA_DIR`, else `~/.cache/pyevolve/external`), checking every SHA-256; never commit such data (tests use the invented `tests/data/torres_like_fixture.csv`, the real download only with `PYEVOLVE_NETWORK_TESTS=1`).
  Their slabs have a `grade` label and no `carbon_content`: the campaign models then take `grade=grade_of` (default `carbon_content_of`, which must keep the v4 runs bit for bit; `tests/test_steel_external.py` replays them) and no hardness penalty, and the operators take `model.grade`.
  WRoKS-SMC (Wu et al. 2026, `wroks2026`, Excel files: the `external` extra) is read by `read_wroks`, which replaces the customer names at once by their MD5 hash (plain names must never reach any file, plot or log), and has a `hardness_class` scored by `wroks_hardness_cost` (points read from the downloaded `penalty_func.xls`, never stored in the repository).
  Example 14 runs them with `--dataset torres2024` / `--dataset wroks` (with `--hardness wroks|none`) into their own CSVs; the `data_source` column keeps them apart from bundled runs, and the report adds the WRoKS plant sequence as a reference.
- `planning/benchmark.py` is the reproducible TSP crossover benchmark (example 10.3): a `Protocol` (instances with known optima in `TSPLIB_OPTIMA`, crossovers from `BENCHMARK_CROSSOVERS`, seeds, GA budget), a resumable `runs.csv` (long format, also read by `pyevolve_graph --cd`) and `write_report` (`report.md`, booktabs `table.tex`, CD diagram).
  Like `run_tsp` (since 0.8), it scores tours with TSPLIB distances (EUC_2D rounded; only random cities use exact Euclidean distances), and it uses tournament selection.
  The `GSimpleGA` default selector is linear ranking (`SelectionRank.SelectorLinearRanking`, `Consts.CDefGASelector`); up to version 0.7 it was `Selectors.GRankSelector`, renamed in 0.8 to `GRankBestSelector` (the old name is gone, a backward incompatible change), which always returns the best individual, so both parents are the same and crossover barely matters.
- `planning/selector_helper.py` is the analogous harness for adaptive-selector experiments (`run_selector_ga`, `run_experiment_series`); `planning/cvrp.py` has `load_cvrp_instance` / `make_cvrp_fitness`.
- `planning/parallel.py` → `run_parallel(function, tasks, workers=None)` runs independent experiment runs in worker processes (results in task order, identical to a sequential run when every task seeds `random` itself); example 13 uses it (`WORKERS`); example 14 uses `run_parallel_as_completed` (results as they finish), appending every run at once to its resumable results CSV (`--csv`, default `steel_crossover_comparison.csv`; `--fresh` starts over).
- Public names are re-exported from `pyevolve.planning` (e.g. `from pyevolve.planning import run_tsp`).

### Examples

- `examples/pyevolve_ex<chapter>_<lesson>_<topic>.py` are the demos, numbered like the chapters of the course planned in `todo-examples.md` (the steel examples keep `pyevolve_ex_tsp_09` to `15`); their module docstrings are rendered into the docs by `docs/source/generate_examples.py`, one page per example in `docs/source/examples/<group>/` (generated and committed, never edit them by hand).
  A chapter has its exercises in the lesson docstrings, the solutions in `pyevolve_ex<chapter>_solutions.py` and its tests in `tests/test_example_<topic>.py`.
  Every number in a lesson must be printed by its program (or by the solutions program), so run them after a change that can alter results.
  A lesson that uses `run_parallel` passes its settings to the worker as arguments, because patched module values do not reach workers that are started with `spawn` (Windows, macOS).
  The course pages are `docs/source/course*.qmd`, each in English and Turkish (`-tr`); a new lesson goes into the week of both.
  Every example except the ones in `NOT_IN_BROWSER` there gets a "Run in the browser" button: `docs/source/generate_notebooks.py` wraps their `.py` file into a marimo notebook (WebAssembly) and exports it into `_site/run` after `quarto render`; notebooks are never stored in the repository.
  A browser has one core and no processes (`default_workers()` is 1 there); a slow example goes into `SLOW_IN_BROWSER`, which adds a note, and a package that an example imports goes into `PACKAGES` of `generate_notebooks.py`.
  A new example needs its title in `GROUPS` there (the generator refuses an example without one); the left menu picks the page up by itself.
  TSP/CVRP examples import from `pyevolve.planning`.

### Repeating articles

- `articleReproduce/<article>/` repeats the experiments of an article with the code of its time; it is not part of the package.
  `eebs_2025/run.py` takes the engine of commit `8ee9c8c` out of the git history (so its workers import the old package under the name `pyevolve`), and runs every selector as in the code of 2024 and as in the text of the article; the code version must give exactly the values of `published_results.csv`.
  `eebs_2025/report.py` uses today's package for the tables; the workflow is `reproduce-eebs-2025.yml`.

### Other

- `DBAdapters.py` — stats output adapters (CSV, SQLite → `pyevolve.db`, URL post, VPython, MySQL); `pyevolve/graph.py` (installed as the `pyevolve_graph` command) plots from the SQLite DB.
- Comparing algorithms (pure Python, no scipy), three modules:
  - `statistical_tests.py` — the tests: ranks, Friedman, Nemenyi, comparisons with a control (`compare_with_control`: Holm and Bonferroni-Dunn, Demšar 2006 Section 3.2.2), Holm, Mann-Whitney U, Vargha-Delaney A12, and the distributions behind them.
  - `score_loaders.py` — loaders for the SQLite DB, `DBFileCSV` files (identify = `algorithm@problem[#run]`) and long-format CSV (`problem,algorithm,score`); `build_score_table`.
  - `cd_diagram.py` — the critical difference diagram (`compute_cd`, `cliques`, `format_cd_report`), drawn by `graph_cd_diagram` / `pyevolve_graph --cd`; it re-exports the public names of the other two (`__all__`), so old imports keep working.
    `run_tsp` appends every run to `<results_directory>/results.csv` in that long format.
- `Interaction.py` — interactive mode hooks; `Scaling.py` — fitness scaling functions; `Statistics.py`; `Util.py` — random helpers (`randomFlipCoin`, etc.) and `raiseException`.

## Tests

Tests are `unittest.TestCase` classes run with pytest.
Operator tests patch the module-level random functions imported into the operator module (e.g. `@patch('pyevolve.perturbations.CrossoverG1DList.rand_randint')`) and feed deterministic `side_effect` sequences, so when adding an operator keep `from random import randint as rand_randint`-style module-level imports to stay mockable.
Crossover tests subclass `CrossoverTestCase` from `tests/test_crossovers.py` (`assertCrossoverResultsEqual`).
`tests/test_crossovers_literature.py` replays the published worked examples that the crossover pages say the code reproduces (Starkweather et al. 1991, Davis 1985, Cicirello 2023, Wikipedia, Apache Commons Math); add a test there whenever a page makes such a claim.
