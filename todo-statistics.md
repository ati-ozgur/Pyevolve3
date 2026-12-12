# Statistics with heat as the control

Plan for the statistics of the steel article on the results of tag `steel-article-v4` (run 48891826097, 52,800 runs).
They read only the downloaded results CSV, so they can be written at any later commit without touching the runs.

## Why a control

The article's claim is "the heat crossover against the existing crossovers", so heat is compared with each of the other 10 algorithms, not every algorithm with every other.
Demšar (2006) recommends control-based tests for this: 10 comparisons instead of 55, so the tests have more power.

## What to compute

1. **Bonferroni-Dunn test** on the average ranks of the current CD diagrams (40 datasets, the 30 seeds averaged first).
   It asks only whether each algorithm differs significantly from heat.
   For k = 11 algorithms and N = 40 datasets: CD = z(1 - 0.05 / 20) x sqrt(k (k + 1) / (6 N)) = 2.81 x 0.742, about 2.08 ranks (the all-pairs Nemenyi CD is 2.39).
   The diagram marks heat and the algorithms within the CD of it.
   Needs an inverse normal function (pure Python, e.g. bisection on `cd_diagram._normal_cdf`).
2. **Holm's step-down on the same ranks** against the control: z = (R_i - R_heat) / sqrt(k (k + 1) / (6 N)), p-values corrected with `cd_diagram.holm`.
   A bit more powerful than Bonferroni-Dunn; Demšar (2006) and García and Herrera (2008) recommend it.
3. **Per-dataset tests**: on every dataset, heat's 30 seed costs against each other algorithm's 30 (two-sided Mann-Whitney U, `cd_diagram.mann_whitney_u`), Holm-corrected, with the Vargha-Delaney A12 effect size (`cd_diagram.vargha_delaney_a12`).
   Output per algorithm: the number of datasets where heat is significantly better / not different / worse, and the median A12.
   Example 14's `--pairwise heat` already does most of this, but against every algorithm in both modes (21 tests per dataset).

Library code with tests: known small examples, Holm checked against a hand computation; no SciPy (the core stays dependency-free).
The article calls it from its own scripts.

## Open decisions and recommendations

1. **Which tests does Holm correct together?**
   Options: heat vs the other 10 on one dataset (10 tests), all datasets of one setup and mode (400 tests), or everything (1,600 tests).
   The larger the group, the stricter each test.
   **Recommendation: one group per setup and mode (400 tests).**
   The article states one claim per setup and mode ("in random start, order mode, heat beats X on N datasets"), so that is the honest group.
   With 30 seeds the effects are large enough that the results should hardly change.
2. **Which heat is the control in the overall comparison?**
   The overall diagram has 44 entries (setup x mode x crossover) and a control test needs one control: order heat (the best overall), a separate control per setup, or no overall control test.
   **Recommendation: four control comparisons, one per setup and mode with 11 algorithms and heat of that mode as the control; keep the overall diagram as the descriptive all-pairs Nemenyi one.**
   Choosing one heat as the overall control after seeing the results looks like picking the winner.
3. **Paired or unpaired per-dataset tests?**
   Mann-Whitney treats heat's 30 runs and the other algorithm's 30 runs as unrelated.
   If seed s gives the same starting population for every crossover, the runs come in pairs and a paired test (Wilcoxon signed-rank) would be more powerful, but the pairing is weak: the runs share the first population and diverge after the first crossover.
   **Recommendation: keep Mann-Whitney** (conservative, standard in evolutionary computation papers, already implemented).
   Optional check: whether the seeds really give identical starting populations across crossovers.

## References

- Demšar, J. (2006).
  Statistical comparisons of classifiers over multiple data sets.
  Journal of Machine Learning Research 7, 1-30.
- García, S. and Herrera, F. (2008).
  An extension on "Statistical comparisons of classifiers over multiple data sets" for all pairwise comparisons.
  Journal of Machine Learning Research 9, 2677-2694.
