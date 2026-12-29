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
- [ ] **DOI for citable versions** (the tag `v0.9` exists, so an article can cite it once it has a DOI).
      Options:
      - Zenodo with GitHub (most common for software): sign in to Zenodo with GitHub and turn on the repository; Zenodo then makes a DOI for every GitHub Release (a bare tag is not enough), so turn it on first and then publish a Release from `v0.9`; a concept DOI always points to the latest version.
      - Zenodo by hand: upload the `v0.9` source archive as a Zenodo record with its metadata; one DOI for that upload, nothing automatic for later versions.
      - Figshare: links to GitHub releases or takes uploads, DataCite DOI; like Zenodo but less used for software.
      - The university's repository: many give DataCite DOIs for research outputs, software included.
      - A JOSS paper (Journal of Open Source Software): a DOI for a short peer-reviewed paper, with the code archived in Zenodo anyway; review takes weeks to months.
      - Whichever option: add a `CITATION.cff` (GitHub's "Cite this repository" button, read by Zenodo).
      - Not a DOI: Software Heritage archives the code too, but gives a SWHID.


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
