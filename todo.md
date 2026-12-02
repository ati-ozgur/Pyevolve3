# TODO

## Open decisions and loose ends

- [ ] **Shrink normal clones** (~230 MB of Excel workbooks in the history, also under the old path
      `examples/experimental results/`): attach the files to a GitHub Release on the tag
      `burak-experimental-results`, remove them from every commit with `git filter-repo --invert-paths`
      (on a fresh `--mirror` clone, then force-push), and ask GitHub Support to garbage-collect cached objects.
      Rewrites every commit hash.
- [ ] **Check the split ranking and new tournament formulas against the paper** (TODO comments in
      `pyevolve/selections/SelectionRank.py`). The corrected split ranking sums to 1 with 0.7 / 0.3 for the
      better / worse half, but for populations of 30 or more the last of the better half gets less weight
      than the first of the worse half.
- [ ] **`Scaling.SaturatedScaling`** computes `1 - e^score`, as its docstring says, which gives positive scores
      a negative fitness that falls as the score rises; probably meant `1 - e^(-score)`.
- [ ] **`Scaling.BoltzmannScaling` overflows**: `exp(score / T)` raises `OverflowError` for scores above about
      `700 * T` (700 at the default minimum temperature of 1.0; TSP tour lengths are far larger).
      Subtracting the maximum score before `exp` gives the same fitness without overflow.

## Tests and coverage

- [ ] **Smoke test for `pyevolve/planning/selector_helper.py`** (0% coverage): `run_selector_ga` /
      `run_experiment_series` with a tiny population, a few generations and a temporary results directory.
- [ ] **Core engine coverage**: `GSimpleGA.py` (71%), `GPopulation.py` (68%), `FunctionSlot.py` (64%),
      `Util.py` (65%).
- [ ] **Raise `fail_under`** in `pyproject.toml` from 65 to 70 once the two items above are done.
- [ ] **Original Pyevolve genomes** (low priority): `MutatorG2DList.py` (4%), `MutatorTree.py` (4%),
      `InitializationTree.py` (7%), `GTree.py` (25%), `MutatorBinary.py` (41%), `CrossoverTree.py` (56%).

## TSP / permutation features

- [ ] **2-opt and Or-opt local search** (`perturbations/LocalSearchPermutations.py`, first- and
      best-improvement, from `distance_matrix_list`) and a way to apply it every generation (memetic GA):
      a mutator wrapper or an optional `localSearch` slot in `GSimpleGA.step()`.
- [ ] **EAX (Edge Assembly Crossover)** as the strong reference crossover in the benchmark. Optional:
      GPX / GPX2 (partition crossover), AP (alternating position), VR (voting recombination).
      Each new crossover goes into `CROSSOVERS` (and `DISTANCE_AWARE_CROSSOVERS` if it needs distances),
      the golden file and `PERMUTATION_CROSSOVERS` in `tests/test_permutation_invariants.py`.
- [ ] **Distance-aware mutators**: greedy 2-opt (best of k random reversals), Or-opt move, double-bridge
      (the iterated local search kick), greedy insertion. Add them to `PERMUTATION_MUTATORS`.
- [ ] **Heuristic initializers**: nearest-neighbour, greedy-edge, random-insertion tours, seeding only part
      of the population (e.g. 10%) to keep diversity.
- [ ] **Asymmetric TSP (ATSP)**: a benchmark track for the bundled ATSP instances (`ftv*`, `br17`, `p43`,
      `ry48p`, `kro124p`, `rbg*`) and a flag on each operator saying whether it is valid for asymmetric costs
      (reversal-based operators change the tour cost). Also matters for the asymmetric steel transition costs.

## Engine

- [ ] **Diversity statistics for permutations** (edge entropy, average pairwise edge distance) in
      `Statistics` or a `stepCallback`.
- [ ] **Restart on stagnation**: keep the elite and reinitialize the rest when diversity or improvement stalls.
- [ ] **Adaptive operator selection**: a portfolio crossover that picks operators by their recent success.
- [ ] **Steady-state GA**: replace a few individuals per step instead of the whole population.
- [ ] **More selectors**: stochastic universal sampling (SUS), truncation selection.
- [ ] **Checkpoint and resume** for long runs: pickle the population, generation number and random state.

## CVRP

- [ ] **Prins' optimal Split** (shortest path over the giant tour) in `planning/cvrp.py` instead of the
      greedy split in `make_cvrp_fitness`.
- [ ] **Inter-route moves** (relocate, exchange) and a CVRP benchmark with the gap to the best-known
      solutions. Later: VRPTW with the Solomon instances.
