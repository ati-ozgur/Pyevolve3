# TODO

## Open decisions and loose ends

- [ ] **Shrink normal clones** (~230 MB of Excel workbooks in the history, also under the old path `examples/experimental results/`): attach the files to a GitHub Release on the tag `burak-experimental-results`, remove them from every commit with `git filter-repo --invert-paths` (on a fresh `--mirror` clone, then force-push), and ask GitHub Support to garbage-collect cached objects.
      Rewrites every commit hash.
- [ ] **Check the split ranking and new tournament formulas against the paper** (TODO comments in `pyevolve/selections/SelectionRank.py`).
      The corrected split ranking sums to 1 with 0.7 / 0.3 for the better / worse half, but for populations of 30 or more the last of the better half gets less weight than the first of the worse half.
- [x] **`Scaling.SaturatedScaling`** computed `1 - e^score`, which gives positive scores a negative fitness that falls as the score rises.
      Now `1 - e^(-score)`.
- [x] **`Scaling.BoltzmannScaling` overflows**: `exp(score / T)` raised `OverflowError` for scores above about `700 * T` (and divided by zero for very negative scores).
      Fixed by subtracting the maximum score before `exp`, which gives the same fitness.

## Steel article

- [x] **Final comparison on tag `steel-article-v4`** (commit 5b0cc5d): run 48891826097, 11 crossovers (none heat PMX OX CutCrossfill TPX POS CX OX2 MPX EPMX) x 2 setups x 2 modes x 40 article datasets x seeds 1-30, ISM run mutator only, no time limit.
      All 258 jobs succeeded at the first attempt: 52,800 rows, every run reached its 1000 generations, one setting of plant rules, costs and GA; artifact `steel-crossover-comparison-report` expires 2027-03-11.
      Heat ranks first in random start (direct and order) and in sorted start order mode (average ranks 1.02-1.05, k = 11, N = 40, Nemenyi CD = 2.39).
      In sorted start direct mode none ranks first (1.15) and heat second (2.25), not significantly different (heat vs none per dataset: 39 no difference, 1 worse).
      The direct crossovers are not idle there: they split orders (heat 1.7, TPX 1.1, none 0.0 on average) and cost 1-4% more than none, because the sorted start is already good and a slab-level crossover breaks its orders and heats, while none is a mutation-only local search (about 10% below the sorted start).
- [ ] **Check the fully sorted pilot run** (run 48952474188 on `steel-article-v4`, dispatched 2026-12-12): `--ga sorted_share=1` (every individual of the first population sorted), 10 datasets (1day_c5_o50-400_seed1, 1day_c10_o250-350_seed1, 1day_ccont_o50-400_seed1, 2day_c5_o250-350_seed1, 2day_c10_o50-400_seed1, 2day_ccont_o250-350_seed1, both 7day, both csp), seeds 1-10, all 11 crossovers, 40 shards, 4,400 runs.
      Compare sorted start with v4 on the same datasets and seeds: the prediction is that none wins more clearly, the differences shrink (little diversity: with 5 carbon levels only 5! = 120 group orders for 80 individuals) and order heat stays first in order mode, maybe without beating none.
      Check reproducibility: random start ignores `sorted_share`, so its costs must equal the v4 rows of the same dataset, mode, crossover and seed exactly.
      An ablation for the supplement at most; it does not replace either v4 setup, and its CSV must not be merged with v4 (the report refuses mixed `ga` settings).
- [ ] **Statistics with heat as the control**: Bonferroni-Dunn CD with a control, Holm against the control, per crossover the datasets where heat is better / not different / worse and the median A12; run later on the downloaded v4 CSV.
      Open: the family of tests Holm corrects over, the control in the overall comparison (order or direct heat), paired or unpaired tests; the plan and recommendations are in `todo-statistics.md`.
- [ ] **Supplementary PDF docs**: pages for the heat crossover (direct and order), the heat mutator and the ISM run mutator; name mapping of the steel papers (one-point -> CutCrossfill, two-point -> TPX or OX?, PBX/PBS of Nandan et al. -> POS, not the library's PBX) checked against the papers (PDFs needed).
- [ ] **Zenodo**: code release (DOI) and the results dataset (v4 CSV, instance files, workflow run URLs) with its own DOI.

## Tests and coverage

- [ ] **Smoke test for `pyevolve/planning/selector_helper.py`** (0% coverage): `run_selector_ga` / `run_experiment_series` with a tiny population, a few generations and a temporary results directory.
- [ ] **Core engine coverage**: `GSimpleGA.py` (71%), `GPopulation.py` (68%), `FunctionSlot.py` (64%), `Util.py` (65%).
- [ ] **Raise `fail_under`** in `pyproject.toml` from 65 to 70 once the two items above are done.
- [ ] **Original Pyevolve genomes** (low priority): `MutatorG2DList.py` (4%), `MutatorTree.py` (4%), `InitializationTree.py` (7%), `GTree.py` (25%), `MutatorBinary.py` (41%), `CrossoverTree.py` (56%).

## TSP / permutation features

- [ ] **2-opt and Or-opt local search** (`perturbations/LocalSearchPermutations.py`, first- and best-improvement, from `distance_matrix_list`) and a way to apply it every generation (memetic GA): a mutator wrapper or an optional `localSearch` slot in `GSimpleGA.step()`.
      GPX2 is made for parents that are local optima, so it needs this to be useful in the GA.
- [x] **EAX (Edge Assembly Crossover)** as the strong reference crossover in the benchmark (`assembly.py`), and GPX2 (`partition.py`).
      Optional: the original GPX, AP (alternating position), VR (voting recombination); see `todo-new-crossovers.md`.
      Each new crossover goes into `PERMUTATION_CROSSOVERS` (and `DISTANCE_AWARE_CROSSOVERS` if it needs distances) and the golden file.
- [ ] **Distance-aware mutators**: none of the permutation mutators uses distances yet; the candidates are in `todo-new-mutations.md` (section "Distance-aware mutators").
- [ ] **Heuristic initializers**: nearest-neighbour, greedy-edge, random-insertion tours, seeding only part of the population (e.g. 10%) to keep diversity.
- [ ] **Asymmetric TSP (ATSP)**: a benchmark track for the bundled ATSP instances (`ftv*`, `br17`, `p43`, `ry48p`, `kro124p`, `rbg*`) and a flag on each operator saying whether it is valid for asymmetric costs (reversal-based operators change the tour cost).
      Also matters for the asymmetric steel transition costs.

## Engine

- [ ] **Diversity statistics for permutations** (edge entropy, average pairwise edge distance) in `Statistics` or a `stepCallback`.
- [ ] **Restart on stagnation**: keep the elite and reinitialize the rest when diversity or improvement stalls.
- [ ] **Adaptive operator selection**: a portfolio crossover that picks operators by their recent success.
- [ ] **Steady-state GA**: replace a few individuals per step instead of the whole population.
- [ ] **More selectors**: stochastic universal sampling (SUS), truncation selection.
- [ ] **Checkpoint and resume** for long runs: pickle the population, generation number and random state.

## CVRP

- [ ] **Prins' optimal Split** (shortest path over the giant tour) in `planning/cvrp.py` instead of the greedy split in `make_cvrp_fitness`.
- [ ] **Inter-route moves** (relocate, exchange) and a CVRP benchmark with the gap to the best-known solutions.
      Later: VRPTW with the Solomon instances.
