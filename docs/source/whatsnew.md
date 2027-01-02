# What's new ? {#whatsnew}

What's new on the release 0.10:

**New licence: Apache License 2.0**

> Pyevolve3 is now under the Apache License 2.0 (before: MIT).
> The licence of the original Pyevolve 0.6 is back in the repository, because it asks every derived version to keep it, and the MIT licence of GA-EAX, the source of the EAX crossover, is there too.
> See [License](license.md) and the file `NOTICE`.

**New block operators for `G1DList`: crossovers and mutators**

> `CrossoverG1DList.G1DListCrossoverUniformBlock` is a uniform crossover that swaps whole blocks of neighbouring genes, for genomes in which a group of genes describes one object, e.g. `x1, y1, x2, y2, ...`.
> The genome parameter *block_size* is the number of genes in a block (default `Consts.CDefG1DListBlockSize = 1`, every gene is its own block).
> `CrossoverG1DList.G1DListCrossoverMatchedBlock` is for blocks that are interchangeable, e.g. sensors of one type (*block_groups*): it rearranges dad's blocks to be as close as possible to mom's (Yoon and Kim 2013) and then calls any other crossover (*matched_crossover*, default the uniform block crossover).
> `CrossoverG1DList.G1DListCrossoverRegion` exchanges the blocks on one side of a random line on the map, for each kind of block, so it chooses blocks by their place and not by their index (cut and splice, Deaven and Ho 1995).
> `MutatorG1DList.G1DListMutatorRealGaussianBlock` gives every gene of a chosen block its own Gaussian step; its *pmut* is the probability per block.
> *gauss_sigma*, *rangemin* and *rangemax* can be lists there, with one value per gene of the block, and the new parameter *range_mode* chooses what happens to a value outside the range: `"clip"` (default) sets it to the limit, `"reflect"` mirrors it back inside.
> `MutatorG1DList.G1DListMutatorRealRangeBlock` moves one block to a random place, with the probability *block_range_rate* per genome (default: *pmut*), so it can be chained with the Gaussian mutator at its own rate.
> `MutatorG1DList.G1DListMutatorSwapBlock` exchanges two blocks, with the probability *block_swap_rate* per genome (default: *pmut*); with *block_groups*, the number of blocks of each kind, the two blocks are always of different kinds.
> `MutatorG1DList.G1DListMutatorVirtualForceBlock` is a local search for discs on a map, e.g. sensors with a range: overlapping discs push each other apart and the borders push them inwards (virtual forces, Yoon and Kim 2013), without calling the evaluator.
> The new example 12.4 (`pyevolve_ex12_4_sensor_coverage.py`) places 37 sensors of two types on a 2D map and compares the block operators with the other operators for real genes; the docs page [Sensor placement on a 2D map](sensor_coverage.qmd) shows the map, the tables and a critical difference diagram over ten maps, with a greedy placement as the baseline and as a start of the GA, from a quick version of the comparison.

**Examples: new names, in the order of a genetic algorithm course**

> The examples are now called `pyevolve_ex<chapter>_<lesson>_<topic>.py`, e.g. `pyevolve_ex03_3_minimize.py` (before: `pyevolve_ex01_simple_minimize.py`) and `pyevolve_ex11_3_rastrigin.py` (before: `pyevolve_ex07_rastrigin.py`), and the docs menu lists them by chapter.
> The steel examples (`pyevolve_ex_tsp_09` to `pyevolve_ex_tsp_15`) keep their names, and genetic programming is `pyevolve_ex_gp_*`.
> Older entries of this page use the old names and numbers: example 16 is now `pyevolve_ex10_3_crossover_benchmark.py`.

**Backward incompatible: the two tournament selectors have new names**

> | Old name | New name | The pool is drawn |
> |---|---|---|
> | `GTournamentSelectorAlternative` | `SelectorTournament` | at random: the tournament selection of the books |
> | `GTournamentSelector` | `SelectorRouletteTournament` | with the roulette wheel, so good individuals have an advantage twice |
>
> Only the names changed: the results are the same.
> The old names raise an error that says the new name.

**Changes results: the SBX crossover crosses each gene with a probability of 0.5**

> `G1DListCrossoverRealSBX` crossed every gene up to version 0.9.
> Now it crosses each gene with the probability 0.5, as in the paper of Deb and Agrawal (1995), and a genome with one gene always.
> So the children are closer to their parents, and every GA run that uses SBX on more than one gene gives different results.
> `genome.setParams(sbx_gene_rate=1.0)` gives the old children with the old random draws.
> The new genome parameter *sbx_eta* sets the distribution index, which was only the constant `Consts.CDefG1DListSBXEtac`.

**Changes results: the average step of the integer Gaussian mutators is 0**

> `G1DListMutatorIntegerGaussian`, `G2DListMutatorIntegerGaussian` and `GTreeMutatorIntegerGaussian` had an average step of 2, so they pushed the genes upwards.
> Now it is 0 (`Consts.CDefG1DListMutIntMU` and `Consts.CDefG2DListMutIntMU`), as in books and in the Gaussian mutators for real numbers.
> Programs that set *gauss_mu* keep their results, and `genome.setParams(gauss_mu=2)` brings the old steps back.

**Changes results: the integer Gaussian mutators round their step**

> The Gaussian mutators for integers (`G1DListMutatorIntegerGaussian`, `G2DListMutatorIntegerGaussian`, `GTreeMutatorIntegerGaussian`) and the two `...IntegerGaussianGradient` mutators cut off the fraction of a step; now they round it.
> Before, a step with *gauss_sigma* = 1 changed nothing in 68% of the cases, and now in 38%.
> The gradient mutators also pulled every gene towards 0, because cutting makes a number smaller.

**New warning: a `G1DList` or `G2DList` of numbers without a mutator**

> The default mutator of `G1DList` and `G2DList` only swaps genes, which is right for permutations and a trap for other lists, because it never makes a new value.
> `GSimpleGA` now prints a warning if the genome uses this default and is not a permutation.
> Choosing any mutator, also `G1DListMutatorSwap`, switches the warning off, and no result changes.

**Changes results: the hybrid selection uses the limits of the article**

> In `pyevolve.planning.selector_helper`, EEBS is now used for alpha up to and including 0.7, NTS up to and including 0.8, and RPS above 0.8, as in Dalkılıç, Özgür and Erdem (2026).
> Before, the limits themselves belonged to the next selector, and alpha = 1 kept the selector of the last generation.
> This matters most for the strategies `qlearning` and `bandit`, which choose 0.7 often.

**New on the web site: lessons that run in the browser**

> The examples have a button "Run in the browser": it opens the program as a [marimo](https://marimo.io) notebook, which runs in the browser without an installation or an account, and students can change the code there.
> Only three are missing: 4.8 and the steel examples 14 and 15, which download data or need hours on many cores.

**New on the web site: articles**

> The new menu item [Articles](publications.qmd) has pages that repeat the experiments of articles that used Pyevolve3.
> The first one is [feature selection and classifier fusion (2018)](articles/feature_selection_2018.qmd), with its program in the folder `articleReproduce`.

**Changes results: the EEBS selector follows its article**

> `SelectionRank.SelectorExplorationExploitationBalance` is now Algorithm 1 of Dalkılıç, Özgür and Erdem (2025).
> Before, its two lists had the opposite names, so a run started with parents from the best 80% of the population; now it starts with the worst 80%, as in the article.
> Only the first 7 selections of a run choose from another side of the population; after that, both versions take turns between the two lists.
> The two weights are no longer global variables: every GA has its own, and every run starts with 0.2 and 0.8.
> On seven small TSP instances (30 runs each) the old and the new version show no significant difference.

**Backward incompatible: `SelectorFitnessProportional` is now `SelectorRankProportional`**

> It uses the ranks and not the fitness, and gives the same results as before; the old name raises an error that says the new one.
> The fitness proportional selection of the books is the roulette wheel, `Selectors.GRouletteWheel`.
> In `pyevolve.planning.selector_helper`, `"FPS"` is now this roulette wheel and the rank version is `"RPS"`; the hybrid selection still uses the rank version, so this part of it does not change.

**The elitism no longer evaluates the best individuals again in every generation**

> Before, it called `evaluate()` again on the best individuals of the old population.
> With a normal evaluator the results stay the same, and a run needs fewer evaluations.
> Only an evaluator that can give another score to the same individual (noise, or a problem that changes during the run) gives other results; `ga.setElitismReevaluation(True)` brings the old behaviour back.

**New mutation settings: `setGeneMutationRate` and `setGenomeMutationCount`**

> `GSimpleGA.setGeneMutationRate(rate)` mutates every gene with this probability, as in most books, and `GSimpleGA.setGenomeMutationCount(count)` gives every child the same number of mutations.
> `setMutationRate` is still the default and keeps its results: it is a mix of the two, which changes its meaning when the rate times the number of genes reaches 1.
> The new page [What does the mutation rate mean?](mutation_rate.md) explains the difference, and how to describe it in an article.
> The examples of the course use `setGeneMutationRate` wherever the mutator has a chance per gene, and `setMutationRate` only stays for older programs and for mutators that make one move per genome.
> A mutator that does not fit the new setting, e.g. a permutation mutator, raises a `ValueError`.

**Bug fix: `G2DBinaryStringMutatorFlip`**

> The default mutator of `G2DBinaryString` stopped with an `UnboundLocalError` when the mutation rate times the number of bits was 1 or more.
> It now flips that many random bits, like `G1DBinaryStringMutatorFlip`.

**Bug fix: parallel runs could hang**

> `run_parallel_as_completed` did not wait for its worker processes when it was stopped early or a task failed.
> Workers that were started right after that could wait forever for a lock.
> It now waits until the running tasks are done; the results are the same.
> As a precaution, `run_parallel` closes its workers before it returns the last result.

**Examples: the first chapter of the course**

> `pyevolve_ex03_1_onemax_by_hand.py` is a whole GA in plain Python for the OneMax problem, and `pyevolve_ex03_2_onemax_pyevolve.py` is the same GA with Pyevolve: both need about 28 generations.
> `pyevolve_ex04_1_thief_in_the_shop.py` starts chapter 4 with the knapsack problem on a binary string, small enough to check the answer by trying all bags.
> `pyevolve_ex04_2_text_matching.py` now shows that the score and the mutation must treat a gene in the same way, as a number or as a symbol.
> `pyevolve_ex04_3_deepest_point.py` looks for the deepest point of a lake with two real genes, and draws how the population moves.
> `pyevolve_ex04_4_tour.py` introduces permutations with a round trip through ten Turkish cities.
> `pyevolve_ex04_5_smiley.py` evolves a small picture on a 2D binary string.
> `pyevolve_ex04_6_pc.py` chooses the parts of a PC with alleles: every gene has its own list of possible values.
> `pyevolve_ex04_7_three_codings.py` compares binary numbers, Gray code and real genes on the same problem.
> The lessons of chapter 4 replace the examples `pyevolve_ex10_g1dbinstr.py`, `pyevolve_ex02_realgauss.py`, `pyevolve_ex16_g2dbinstr.py` and `pyevolve_ex11_allele.py`, which are gone.
> `pyevolve_ex05_2_why_scaling.py` replaces `pyevolve_ex04_sigmatrunc.py`.
> `pyevolve_ex05_1_problem_to_score.py` starts chapter 5: the eight queens with the score "solved or not" and with the number of pairs that do not attack each other.
> `pyevolve_ex05_2_why_scaling.py` shows that roulette selection learns nothing when all scores are close together, and how linear, sigma truncation and rank scaling help.
> `pyevolve_ex06_1_who_gets_chosen.py` starts chapter 6: it counts how often each selector chooses each individual, and compares it with the theory.
> `pyevolve_ex06_2_takeover_time.py` runs selection alone, and shows how fast the best individual fills the population and the diversity disappears.
> `pyevolve_ex06_3_selectors_compared.py` runs the same GA with seven selectors on berlin52: the middle beats both too little and too much selection pressure.
> `pyevolve_ex07_1_cut_and_mix.py` starts chapter 7: it shows which genes of a child come from which parent with one-point, two-point and uniform crossover.
> `pyevolve_ex07_2_does_the_cut_matter.py` runs the same GA with three crossovers on a trap problem: crossover helps only if genes that depend on each other are neighbours.
> `pyevolve_ex07_3_real_crossover.py` draws 1,000 children of two parents with uniform, arithmetic and simulated binary crossover, and shows which of them can leave the region of the first population.
> `pyevolve_ex08_1_step_size.py` starts chapter 8: Gaussian mutation with small, medium, large and shrinking steps.
> `pyevolve_ex08_2_mutation_rate.py` runs the same GA with eight mutation rates: too low is slow, too high is a random search, and the best rates are near 1 / number of genes.
> `pyevolve_ex08_3_what_each_operator_does.py` runs the same GA with crossover and mutation, with only one of them, and with selection alone.
> `pyevolve_ex09_1_initial_population.py` is now a lesson: a random start, one greedy tour, 52 greedy tours and 100 copies on berlin52 (before, it only showed the calls).
> `pyevolve_ex09_2_elitism.py` shows the best score of every generation with 0, 1, 5, 25 and 45 elites.
> `pyevolve_ex09_3_population_size.py` spends 6,000 evaluations on small and large populations: an easy problem needs few individuals, and a hard one the middle.
> `pyevolve_ex09_4_early_convergence.py` shows a GA that converges too early, with the diversity of its population and four cures.
> `pyevolve_ex09_6_why_a_ga_works.py` counts three schemata in a GA, compares them with the schema theorem, and shows "no free lunch" on 1024 small landscapes.
> `pyevolve_ex10_1_fair_comparison.py` compares three crossovers, a greedy rule and random search with 30 runs, box plots, the Mann-Whitney U test and A12.
> `pyevolve_ex10_4_choosing_parameters.py` tunes two settings with a grid search, controls the step size during the run, and tests both with new seeds.
> `pyevolve_ex12_2_thief_in_the_warehouse.py` compares four ways to treat solutions that break a rule (score 0, penalty, repair, decoder) with the greedy rule and the exact optimum.
> `pyevolve_ex12_3_staff_rostering.py` plans the guard duties of a month with a list and with a table, and compares both with a greedy rule; it comes from a project of Atilla Özgür, Furkan Korkmaz and Kahraman Berkay.
> `pyevolve_ex12_6_several_objectives.py` looks for a valuable and quiet bag with a weighted sum, and compares the result with the whole Pareto front.
> `pyevolve_ex12_5_a_year_of_rosters.py` plans the guard duties of a year with leaves and holidays, and compares the GA with a greedy rule and hill climbing; from the same project.
> `pyevolve_ex12_1_n_queens.py` now compares three genomes for 16 queens, which can break fewer and fewer rules (before, it placed 64 queens without an explanation).
> `pyevolve_ex13_1_why_tours_break.py` counts the tours that one-point crossover breaks, and compares a simple repair with four permutation crossovers.
> `pyevolve_ex13_11_hybrid_ga.py` adds 2-opt to a GA, and compares it with the GA alone and with 2-opt alone on the same budget.
> `pyevolve_ex13_1_why_tours_break.py` counts the tours that one-point crossover breaks, and compares a simple repair with four permutation crossovers.
> `pyevolve_ex13_11_hybrid_ga.py` adds 2-opt to a GA, and compares it with the GA alone and with 2-opt alone on the same budget.
> `pyevolve_ex04_8_feature_selection.py` chooses the features and the votes of three classifiers for the dataset KDD Cup 99, similar to the article of Özgür and Erdem (2018); it needs scikit-learn, which is now in the extra `examples`.
> `pyevolve_ex02_1_four_landscapes.py` compares random search, hill climbing and restarts on four landscapes, before the first GA.
> `pyevolve_ex02_2_one_setting.py` moves hill climbing step by step to random search, with the step size or the time until a restart.
> `pyevolve_ex02_3_simulated_annealing.py` compares simulated annealing with hill climbing on berlin52.
> `pyevolve_ex11_7_relatives.py` compares a GA with an evolution strategy, differential evolution and a particle swarm on four functions.
> `pyevolve_ex11_6_putnam_b1.py` now allows only positive numbers, so it finds the right answer, 6; before, it stopped at once with a negative number.
> The Ackley function of `pyevolve_ex11_4_ackley.py` is now right for any number of genes, not only for 5.
> The old first example `pyevolve_ex01_simple.py` is gone, because it is nearly the same problem, and so are `pyevolve_ex08_gauss_int.py` (now lesson 8.1) and `pyevolve_ex09_g2dlist.py` (now lesson 12.3).
> The lessons of chapter 3 now explain the idea and have exercises, with the solutions in `pyevolve_ex03_solutions.py`.

**Examples: merged duplicates and two fixes**

> `pyevolve_ex13_5_tsp_three_crossovers.py` replaces the three examples for the PMX, IGX and Greedy crossovers, and `pyevolve_ex13_7_tsp_all_crossovers.py` the two examples that run every crossover (`--problem`, `--seeds`).
> `pyevolve_ex10_2_db_adapters.py` now really writes the SQLite database and the CSV file, and replaces `pyevolve_ex01_simple_dbadapter.py`.
> `pyevolve_ex_tsp_08_ga_hybrid_selection_distance.py` is removed, because it was the same as `pyevolve_ex13_9_tsp_hybrid_selection.py`.
> `pyevolve_ex13_6_tsp_balance_selector.py` (before: TSP example 4) repeated one run with the default crossover 31 times; now it uses every permutation crossover.

**New termination criterion: stop when the best score no longer improves**

> `GSimpleGA.NoImprovementCriteria` stops the evolution when the best raw score of the run has not improved for *noimprovement_generations* generations, a parameter of the GA engine (`ga.setParams(noimprovement_generations=100)`, default `Consts.CDefGANoImprovementGenerations = 50`).
> Unlike `ConvergenceCriteria`, it does not need the individuals to become equal, so it also stops runs in which mutation keeps the population diverse, e.g. on permutations.
> The new example `pyevolve_ex09_5_no_improvement.py` uses it on berlin52 with several numbers of generations and shows what a full run still finds after the stop.

**Changes results: `GPopulation.setInitialPopulation` keeps the given individuals**

> `GSimpleGA.evolve()` initialized all individuals again, so the individuals given with `setInitialPopulation` were replaced by random ones and the method had no effect.
> They now keep their genes, and only the rest of the population is made by the initializator; GA runs that use the method give different results.

What's new on the release 0.9:

**Changes results: `G1DListCrossoverRealSBX` no longer changes its parents**

> Where `mom[i] > dad[i]`, the SBX crossover swapped the two genes in the parents themselves.
> The parents are the selected individuals of the current population, so their genes changed while their scores did not, and later selections and the elitism of the same generation used scores of other genes.
> The parents are now left unchanged; one call gives the same children with the same random draws as before, but every GA run that uses SBX gives different results, and usually better ones (on a planar position problem with two real unknowns, the share of successful runs rose from about 51% to 97%).
> A new test runs every crossover of `G1DList`, `G2DList`, `G1DBinaryString` and `G2DBinaryString` and checks that the parents are unchanged.

**Changes results: the brother of the single horizontal point crossovers of 2D genomes**

> `G2DListCrossoverSingleHPoint` and `G2DBinaryStringXSingleHPoint` gave the brother all rows of mom, so the brother was a copy of mom.
> It now keeps dad's rows above the cut and takes mom's rows from the cut on, as the sister does the other way round; GA runs that use these crossovers give different results.

**New real-valued operators for `G1DList`: arithmetic crossover and a Gaussian mutator that follows the spread of the population**

> `CrossoverG1DList.G1DListCrossoverRealArithmetic` is the whole arithmetic crossover: each child is `w * mom + (1 - w) * dad`, with one weight `w` from U(0, 1) for all genes of that child and its own `w` for each child, so the children lie between their parents.
> `MutatorG1DList.G1DListMutatorRealGaussianSpread` adds a Gaussian step to every gene of a mutated genome with `sigma = clip(gauss_sigma_factor * spread, gauss_sigma_min, gauss_sigma_max)`, where `spread` is the mean Euclidean distance of the parent population to its best individual by raw score, computed once per generation: large steps while the population is spread out, small ones once it has converged.
> Unlike `G1DListMutatorRealGaussian`, its *pmut* is the probability per genome, not per gene.
> The defaults of the genome parameters are `Consts.CDefG1DListMutRealSpreadSigmaFactor = 1.0`, `CDefG1DListMutRealSpreadSigmaMin = 0.001` and `CDefG1DListMutRealSpreadSigmaMax = inf` (no limit); the genes are clipped to *rangemin* and *rangemax*.

**The elitism can skip the evaluation of the old best individuals**

> `GSimpleGA.setElitismReevaluation(False)` stops the elitism from calling `evaluate()` again on each of the `nElitismReplacement` best individuals of the old population every generation.
> With a deterministic evaluator the run is the same with fewer evaluations (6 elites in a population of 150 is 4% of the evaluations); the default, `True`, keeps existing runs unchanged.

What's new on the release 0.8:

**Steel comparisons: the same GA for every setup, the start's cost**

> The steel comparisons (examples 14 and 15) now give every GA setup the same selection and crossover rate: `--ga selection=tournament` (pool 3, the default) or `ranking`, and one `crossover_rate` (0.9), so the random and sorted starts differ only in their initial population.
> Up to the article-2026-12-14 runs the sorted start used linear ranking and crossover rate 0.5, the random start the tournament and 0.9; that is `--ga "selection=split sorted_crossover_rate=0.5"`, older results files are read in these keys, and `random_crossover_rate` is refused.
> Every run records `initial_cost`, the lowest cost of its initial population: the start without the GA.
> The overall CD comparison counts `none` once per setup when its runs are the same in both modes, and the reports print p-values below 1e-300 as `p < 1e-300` (`statistical_tests.format_pvalue`), never `p = 0`.

**Steel comparisons: the literature comparison (example 15), crossover times and comparisons with a control**

> The new example 15 (`pyevolve_ex_tsp_15_steel_literature_crossover_comparison.py`) runs the article crossovers on 27 datasets of four sources in one results file and one comparison: one generated dataset per design cell of the generator (12), the 2 csp datasets, Torres et al. (2024) A-D and the 9 WRoKS-SMC instances; every row keeps its source, and the crossovers are ranked within each dataset.
> `--heat-size 150|200|250` sets the plant rules (150 t heats in 1950 t campaigns), one results file and report per heat size; the GitHub Actions workflow `steel-literature-comparison.yml` runs it on GitHub-hosted runners split into shards (merged by the report job), or on a self-hosted runner in one job that resumes a stopped run.
> Every run now records the time spent in the crossover (`crossover_seconds`, `crossover_calls`), its CPU time, the CPU model and the code version (`git describe` and commit); `--timing` reports the times and ranks the crossovers by them, and `--control heat none` compares every crossover with these controls (Friedman test, Holm and Bonferroni-Dunn, Demšar 2006), on the cost and on the time.
> The code of example 14 moved into `pyevolve.planning.steel.comparison` (runs, results file), `comparison_report` (report from the results file alone) and `comparison_cli` (the shared command line), so both examples use the same runs and report.

**Steel comparison (example 14): one GA setup per sorted share**

> The sorted start runs once per share of sorted individuals in the initial population, `--sorted-share` (default `0.2 0.5 1`), and every share is a GA setup of its own (`sorted start 20%`, `sorted start 50%`, `sorted start 100%`), so the default article comparison is 105,600 runs and the CD comparisons and the report treat the shares like any other setup.
> The share is in the new CSV column `sorted_share` (0 for the random start) and no longer a `--ga` key; results files of v4 are read as `sorted start 20%`, so they resume and compare with the new runs.
> The GitHub Actions workflow has the new inputs `setup` and `sorted_shares`.

**Comparisons with a control (Demšar 2006); the statistics split into three modules**

> The new module `pyevolve.statistical_tests` holds the tests (ranks, Friedman, Nemenyi, Holm, Mann-Whitney U, Vargha-Delaney A12 and the distributions behind them) and `pyevolve.score_loaders` the loaders of results (`load_scores`, `build_score_table`, ...); `pyevolve.cd_diagram` keeps the CD diagram (`compute_cd`, `cliques`, `format_cd_report`) and re-exports every moved name, so existing code keeps working.
> `statistical_tests.compare_with_control(table, control)` compares every algorithm with one control over several problems as Demšar (2006, Section 3.2.2) suggests: Friedman test, then `z = (R_i - R_control) / sqrt(k (k + 1) / (6 N))` with Holm's step-down procedure and the Bonferroni-Dunn critical difference (`bonferroni_dunn_cd`, `bonferroni_dunn_q_alpha`, `inverse_normal_cdf`); `format_control_report` prints it.

**External steel datasets: the WRoKS-SMC hot strip mill data (Wu et al. 2026)**

> `pyevolve.planning.steel.external` also downloads the WRoKS-SMC production records published with Wu et al. (2026), a 2250 mm hot strip mill in 2022 (`python -m pyevolve.planning.steel download wroks2026`), checks their SHA-256 and never ships them.
> `read_wroks` reads the Excel files (the new `external` extra: openpyxl, xlrd; also part of `examples`) and replaces the customer names at once by their MD5 hash; `wroks_to_slabs` converts the coils into slabs with a `grade`, a `hardness_class`, the plant heat and the plant's rolling position, an order being a sales order line split by grade, hardness class, width and thickness.
> The nine instances `wroks_roll`, `wroks_day` and `wroks_week_d1` to `wroks_week_d7` are the paper's ROLL, DAY and WEEK files, the week split by production date.
> `make_hardness_class_cost` scores a hardness class jump with a table, `wroks_hardness_cost` with the plant's own points read from the downloaded `penalty_func.xls`; with a hardness class, the coffin figures color `hardness` by it.
> Example 14 runs them with `--dataset wroks` and `--hardness wroks|none` into `steel_crossover_comparison_wroks2026.csv`, and its report adds the plant's own rolling sequence scored with the same objective as a reference.
> See [External steel datasets](external_steel_datasets.md).

**External steel datasets: the Torres et al. (2024) instances, downloaded on demand**

> The new module `pyevolve.planning.steel.external` downloads the Nucor coil instances of Torres et al. (2024) from the authors' repository at a pinned commit, checks the SHA-256 of every file and keeps them in a cache outside the package (`PYEVOLVE_DATA_DIR`, else `~/.cache/pyevolve/external`); the repository has no licence, so Pyevolve3 never ships the files.
> `python -m pyevolve.planning.steel download torres2024` downloads them, `torres_to_slabs` converts the coils into slabs (mm, tonnes, a `grade` label, orders by grade, gauge and width) and `load_external_orders("torres2024_A")` loads an instance.
> The campaign models take the heat key as `grade=` (default `carbon_content_of`, unchanged; `grade_of` for grade labels) and keep it as `model.grade`; the pieces of an order must share the fields of the data (`order_attributes`), the hardness costs raise a clear error for a slab without a carbon content, and the coffin figures color by `grade` (new option) when there is no carbon content.
> Example 14 runs them with `--dataset torres2024`, into its own results file, with a new `data_source` column that keeps them apart from the runs on the bundled datasets; the runs on the bundled datasets are unchanged.
> See [External steel datasets](external_steel_datasets.md).

**The selection pressure of the linear ranking selector is a parameter**

> `SelectionRank.SelectorLinearRanking`, the default selector, reads its selection pressure `s` from the population parameter `linearRankingPressure` (`1 <= s <= 2`, default `Consts.CDefLinearRankingPressure = 1.5`, the old fixed value), e.g. `ga.getPopulation().setParams(linearRankingPressure=2.0)`.
> `s = 1` picks uniformly, `s = 2` never picks the worst; `s = q * mu` gives the linear ranking selection `ga_lrSelection` of the R package GA, whose defaults are `s = 2`.

**The base of the exponential ranking selector is a parameter**

> `SelectionRank.SelectorExponentialRanking` reads its base `c` from the population parameter `exponentialRankingBase` (`0 < c < 1`, default `Consts.CDefExponentialRankingBase = 0.99`, the old fixed value), e.g. `ga.getPopulation().setParams(exponentialRankingBase=0.75)`.
> A smaller base gives a higher selection pressure; `c = 1 - q` gives the nonlinear ranking selection `ga_nlrSelection` of the R package GA.

**Backward incompatible: new default selector, `GRankSelector` renamed**

> The default selector of `GSimpleGA` (`Consts.CDefGASelector`) is now linear ranking,
> `SelectionRank.SelectorLinearRanking`. The old default, `Selectors.GRankSelector`, always picked the best
> individual, so both parents of every crossover were the same individual and crossover barely mattered. It is
> renamed to `Selectors.GRankBestSelector`; the name `GRankSelector` is removed, so code that uses it must
> switch to `GRankBestSelector`. Every GA that relies on the default selector now gives different results.

**Elitism with the raw sort type keeps the best children**

> `GSimpleGA.step()` now sorts the new population before the elitism step.
> `GPopulation.bestRaw()` sorts only with the scaled sort type (the default), so with `Consts.sortType["raw"]` the old best was compared with the first child, not the best one, and replaced the last child, not the worst one.
> The best score never got worse, but a good child could be lost.
> GAs that use the raw sort type (the TSP benchmark, steel examples 13 and 14) now give different results.

**Backward incompatible: the permutation crossovers moved to `pyevolve.perturbations.permutation`**

> The modules `CrossoverG1DListTspPermutations`, `CrossoverG1DListTspPermutations2` and `G1DListCrossoverSRX_Helper`
> of `pyevolve.perturbations` are removed. The crossovers are in the new package `pyevolve.perturbations.permutation`,
> one module per family: `order` (OX, OX2, OX6, POS, MPX, HX, TPX, CutCrossfill), `mapping` (PMX, EPMX, UPMX, PropMC),
> `cycle` (CX, CX1, ICX, CX2), `edge` (ERX), `greedy` (GX, IGX, SCX) and `subtour` (SRX, CSOX, CSRX, with
> `srx_sub_tours` and `connect_sub_tours`). The package re-exports every crossover, so
> `from pyevolve.perturbations.CrossoverG1DListTspPermutations import G1DListCrossoverPMX` becomes
> `from pyevolve.perturbations.permutation import G1DListCrossoverPMX`. Code that patches a crossover's random
> functions must patch its family module, e.g. `pyevolve.perturbations.permutation.order.rand_randint`. The
> crossovers give the same children as before.
>
> `checkTspListIntegrity` is removed: 13 of the crossovers called it on every call, where it took about a third of
> the time of OX and PMX. The tests (`tests/test_permutation_invariants.py`) check that every permutation crossover
> gives valid tours.

**Backward incompatible: the permutation mutators moved to `pyevolve.perturbations.permutation`, in one registry**

> The module `pyevolve.perturbations.MutatorG1DListPermutations` is removed; its mutators are in `pyevolve.perturbations.permutation.mutation` and re-exported from `pyevolve.perturbations.permutation`.
> They are the six mutation operators of Larrañaga et al. (1999), and `pyevolve.planning.PERMUTATION_MUTATORS` maps their short names to them: `"EM"` (exchange), `"ISM"` (insertion), `"DM"` (displacement), `"SIM"` (simple inversion), `"IVM"` (inversion) and `"SM"` (scramble).
> `run_tsp(mutation_method="ISM")` and the like work.
> The permutation `G1DListMutatorSwap` is renamed to `G1DListMutatorExchange`, so it no longer shares its name with `MutatorG1DList.G1DListMutatorSwap`, a different operator (one coin per gene, several swaps per call) that stays the default `G1DList` mutator.
> `run_tsp` now names its default mutator `G1DListMutatorExchange` in its log and `results.csv` (`...+G1DListMutatorExchange+...` instead of `...+G1DListMutatorSwap+...`); the mutator and its random draws are unchanged.
> `MutatorG1DList.G1DListMutatorSIM` is removed: it is `G1DListMutatorSimpleInversion` with its random draws in another order.
> Code that patches a permutation mutator's random functions must patch `pyevolve.perturbations.permutation.mutation.rand_randint`.
> DM and IVM (`G1DListMutatorDisplacement`, `G1DListMutatorInversion`) put their segment back with one slice assignment instead of one city at a time, about 15 times faster on 3500-city tours (0.3 ms to 20 µs per call); their results and random draws are unchanged.

**Backward incompatible: the steel crossover comparison uses a standard mutator**

> Example 14 (`pyevolve_ex_tsp_14_steel_crossover_comparison.py`) now mutates with ISM, the standard insertion mutation (`G1DListMutatorInsertion`), applied to the runs of slabs of one order by the new `make_run_mutator` of `pyevolve.planning.steel`: it moves one order (or one piece of a split order) between two others, never splits an order and keeps the splits a sequence has, in both modes.
> `make_run_mutator(slab_orders, mutator)` takes any permutation mutator.
> Before, example 14 used `make_block_move_mutator`, which can put the moved run inside another order, and the heat mutator `make_heat_mutator`.
> With one mutator instead of two, a child gets about half as many mutations at the same `mutation_rate`.
> The `--ga` keys `block_move_mutator`, `heat_mutator` and `insertion_mutator` are removed, so ISM on the runs of one order is the only mutator of example 14; `make_block_move_mutator` and `make_heat_mutator` stay in `pyevolve.planning.steel`.
> Example 13 and `benchmarks/steel_benchmark.py` use the same mutator instead of the block move, the single-slab insertion and the heat mutator, so example 13 no longer splits orders.
> Results of examples 13 and 14 change, and results files of example 14 from before cannot be resumed (their `ga` settings differ).

**Example 14 runs the article comparison by default**

> Without options, example 14 and its workflow (`steel-crossover-comparison.yml`) now run the comparison of the steel article: `--crossover article` (`ARTICLE_CROSSOVERS`: the no-crossover baseline `none`, the heat crossover `heat` and the 9 crossovers of GA studies of hot rolling mills, PMX, OX, CutCrossfill, TPX, POS, CX, OX2, MPX and EPMX), `--dataset article` (40 datasets), `--seeds 1-30` and `--max-minutes none` (no time limit; before, 50 minutes).
> The workflow's defaults are 256 jobs and the pairwise tests of `heat` against every other algorithm.
> `--crossover all` still runs every crossover, heatIGX, heatChain and heatInsert included.
> The report (`--report`) stops if its files hold runs with different plant rules, costs or GA settings, instead of warning.
> The workflow `steel-crossover-shortlist.yml` is removed, and so is example 15 (`pyevolve_ex_tsp_15_steel_heats.py`), which compared GA configurations with and without the heat mutator; example 14 covers the heats, and `make_heat_mutator` stays in `pyevolve.planning.steel`.

**Backward incompatible: ERX follows edge recombination**

> The edge recombination crossover (`G1DListCrossoverEdge`, `"ERX"`, the default crossover of `run_tsp`) kept
> only one neighbour per city and parent (`Util.G1DListGetEdges` now lists both), treated city 0 as "no city" and
> picked the next city at random; about 20% of a child's edges were in neither parent. It now follows Whitley et
> al. (1989) with the common edges first (Starkweather et al. 1991): the neighbour with the fewest unvisited
> neighbours left, so only 3 to 4% of the edges are new. It also builds only the children `count` asks for. Results
> of GAs using ERX change.

**Backward incompatible: CSOX cuts the tour as Toathom and Champrasert do**

> The complete sub-tour order crossover (`G1DListCrossoverCSOX`, `"CSOX"`) cut the tour into `[0, r1)`, `[r1, r2]`
> and `(r2, n)`, so the last sub-tour could be a single city. It now cuts at two different points `r1 < r2` drawn from
> 1 to n - 2 into `[0, r1)`, `[r1, r2)` and `[r2, n)`, as in the paper (2022), and no longer fails on tours of two
> cities (tours of fewer than four cities give copies of the parents). Results of GAs using CSOX change.

**New: `ox_read_from_start`, OX as Cicirello (2023) describes it**

> With the genome parameter `ox_read_from_start`, OX reads the other parent from its start rather than from the second
> cut point, as Cicirello (2023) and Chips-n-Salsa's `OrderCrossover` do. The default is unchanged.

**New: `ox2_u` and `pos_u`, the share of positions OX2 and POS choose**

> OX2 and POS choose each position with probability `u`, the genome parameter `ox2_u` or `pos_u` (default 0.5), as in
> Cicirello (2023). With the default they draw one coin per position as before, so their children do not change.

**New: EAX, the edge assembly crossover of Nagata and Kobayashi**

> `G1DListCrossoverEAX` (`"EAX"` in `pyevolve.planning.PERMUTATION_CROSSOVERS`, now 30 crossovers, and in `DISTANCE_AWARE_CROSSOVERS`), in the new module `pyevolve.perturbations.permutation.assembly`, is the edge assembly crossover of Nagata and Kobayashi (1997), ported from the authors' C++ code GA-EAX (<https://github.com/nagata-yuichi/GA-EAX>, MIT licence), the code of Nagata and Kobayashi (2013).
> It splits the union of the parents' edges into AB-cycles, replaces the edges of one parent in one AB-cycle by the other parent's (EAX-Single), joins the subtours this leaves by the shortest exchange of two edges, and keeps the shortest of `eax_children` (30) such children if it is shorter than the parent, else a copy of the parent (the greedy selection of the C++ code).
> A test replays the random draws of the compiled C++ code and checks that the port makes the same children.
> It needs distances.
> The examples that compare every crossover and the benchmark of example 16 (now 3000 runs) include it.

**New: GPX2, the generalized partition crossover of Tinós, Whitley and Ochoa**

> `G1DListCrossoverGPX2` (`"GPX2"` in `pyevolve.planning.PERMUTATION_CROSSOVERS`, now 31 crossovers, and in `DISTANCE_AWARE_CROSSOVERS`), in the new module `pyevolve.perturbations.permutation.partition`, is the generalized partition crossover GPX2 of Tinós, Whitley and Ochoa (2020), written from the paper.
> It splits the union of the parents' edges into components that both parents enter and leave at the same cities, and keeps the shorter parent's path in each: the sister is the shortest of the 2^k children of k components, the brother the second shortest.
> It makes no new edges, draws no random numbers and never makes a sister longer than the shorter parent; it is made for parents that are local optima.
> The authors' code (GPL) was run as a black box to compare children: a test checks 42 recorded cases.
> It needs distances.
> The examples that compare every crossover and the benchmark of example 16 (now 3100 runs) include it.

**New: UHX, the heuristic crossover of Vahdati et al.**

> `G1DListCrossoverUHX` (`"UHX"` in `pyevolve.planning.PERMUTATION_CROSSOVERS`, now 29 crossovers, and in
> `DISTANCE_AWARE_CROSSOVERS`) is the heuristic crossover of Vahdati, Yaghoubi, Poostchi and Naghibi (2009), named
> UHX by Ismkhan and Zamanifar: four pointers start at a random city, going right and left in both parents, and the
> child takes the nearest of the cities they show; only the pointers on that city move on. It needs distances. The
> examples that compare every crossover and the benchmark of example 16 (now 2900 runs) include it.

**New: `gx_version`, the older four-neighbour versions of GX**

> The genome parameter `gx_version` of `G1DListCrossoverGreedy` selects a version that compares the four neighbours
> of the current city in both parents: `"nearest"` (Grefenstette et al. 1985 as Ismkhan and Zamanifar 2013 read it:
> the nearest neighbour, or a random city if it is placed), `"neighbours"` (Liepins et al. 1987, Suh and Van Gucht
> 1987: the nearest unvisited neighbour, or a random city), `"sample"` (Jog, Suh and Van Gucht 1989: as
> `"neighbours"`, but the nearest of `gx_sample_size`, 20, random cities) or `"very_greedy"` (VGX, the same as
> `gx_very_greedy=True`). The default, `"next"`, is GX as before.

**New: `mpx_sjx`, the Stefan Jakobs crossover**

> With the genome parameter `mpx_sjx`, MPX is the Stefan Jakobs crossover (SJX) as Söke and Bingül (2004) describe
> it: a segment of any length, from a random start, goes to the front of the child, and the rest follow in the other
> parent's order. Without it MPX does not change. The literature tests now also reproduce the worked examples of
> Söke and Bingül for CutCrossfill (their OBX), CX, OX6 (LX), PMX and OX2 (UX).

**New: GSX, the greedy subtour crossover**

> `G1DListCrossoverGSX` (`"GSX"` in `pyevolve.planning.PERMUTATION_CROSSOVERS`, now 28 crossovers) grows a subtour from a random
> city, to the right with mom's cities and to the left with dad's, until the next city is already in the child, and
> adds the rest in the order dad goes on. By default it is GSX-2 of Nguyen, Yoshihara, Yamamori and Yasunaga (2002),
> which reads dad the same way round as mom and stops at exchangeable subtours; the genome parameter `gsx_version`
> selects GSX-1 (Takeda et al. 1999) or GSX-0 (Sengoku and Yoshihara 1998, the rest in random order). It needs no
> distances. The examples that compare every crossover and the benchmark of example 16 (now 2800 runs) include it.

**New: DPX, the distance preserving crossover of Freisleben and Merz**

> `G1DListCrossoverDPX` (`"DPX"` in `pyevolve.planning.PERMUTATION_CROSSOVERS`, now 27 crossovers, and in
> `DISTANCE_AWARE_CROSSOVERS`) is the distance preserving crossover of Freisleben and Merz (1996): it keeps the edges
> both parents share and joins the fragments they leave from a random fragment end, each time to the nearest free
> fragment end whose edge is in neither parent (the nearest one anyway if there is none, the one-pass DPX of Merz and
> Freisleben 2001). It was made for a GA that improves every child by local search; on random parents it builds
> nearly a nearest-neighbour tour. The examples that compare every crossover and the benchmark of example 16 (now
> 2700 runs) include it.

**New: PBX, the position-based crossover of Barecke and Detyniecki**

> `G1DListCrossoverPBX` (`"PBX"` in `pyevolve.planning.PERMUTATION_CROSSOVERS`, now 26 crossovers) is the strict position based
> crossover of Barecke and Detyniecki (2007): it takes the cities in a random order and chooses each with probability
> 0.5; the sister puts a chosen city at its position in dad, the others at their positions in mom (the brother the
> other way round), a city whose position is taken tries its position in the other parent, and the rest fill the
> empty positions. A child keeps about as many positions from each parent. It is not Syswerda's position-based
> crossover, `POS`. The examples that compare every crossover and the benchmark of example 16 (now 2600 runs)
> include it.

**New: PPX and UPPX, the precedence preservative crossovers**

> `G1DListCrossoverPPX` and `G1DListCrossoverUPPX` (`"PPX"` and `"UPPX"` in `pyevolve.planning.PERMUTATION_CROSSOVERS`, now 25
> crossovers) are the two-point and uniform versions of the crossover of Bierwirth, Mattfeld and Kopfer (1996): each
> child takes the next unplaced city of its own parent or of the other, so every pair of cities keeps the order of
> one of the parents. PPX takes the other parent's cities between two drawn positions, UPPX at random steps (with
> probability `1 - uppx_u`, a genome parameter, default 0.5). The examples that compare every crossover and the
> benchmark of example 16 (now 2500 runs) include them.

**New: UPMX, the uniform partially matched crossover**

> `G1DListCrossoverUPMX` (`"UPMX"` in `pyevolve.planning.PERMUTATION_CROSSOVERS`, now 23 crossovers) is the crossover of Cicirello
> and Smith (2000): PMX's swaps at random positions instead of a segment, each position chosen with probability
> `upmx_u` (a genome parameter, default 1/3). The examples that compare every crossover and the benchmark of example
> 16 (now 2300 runs) include it.

**New: plain edge recombination**

> `G1DListCrossoverEdge` (`"ERX"`) with the genome parameter `erx_plain` is the original edge recombination of Whitley
> et al. (1989), without the priority for edges both parents share.

**New: CX2, the modified cycle crossover**

> `G1DListCrossoverCX2` (`"CX2"` in `pyevolve.planning.PERMUTATION_CROSSOVERS`, now 22 crossovers) is the crossover of Hussain et
> al. (2017): it follows the cycles of CX and gives every third city to each child. It draws no random numbers. Where
> the paper leaves Step 6 open (a cycle whose length is a multiple of 3), each child removes its own cities from the
> parents. The examples that compare every crossover and the benchmark of example 16 (now 2200 runs) include it.

**New: ICX, the improved cycle crossover**

> `G1DListCrossoverICX` (`"ICX"` in `pyevolve.planning.PERMUTATION_CROSSOVERS`, now 21 crossovers) is the crossover of Hussain,
> Muhammad and Sajid (2018): the cycles of CX, each written down as a run of cities in the order the cycle is
> followed. It draws no random numbers. The examples that compare every crossover (13, 14, 16, 21) and the benchmark
> of example 16 (now 2100 runs by default) include it.

**New: IPMX, PMX with a sorted segment**

> `G1DListCrossoverPMX` with the genome parameter `pmx_sorted_segment=True` is IPMX, the increasing partially mapped
> crossover of Sharma, Chaudhary, Rathour and Mishra (2024): the PMX children with each child's segment sorted in
> increasing order of city. By default PMX is unchanged.

**New: CutCrossfill as Eiben and Smith fill it**

> `G1DListCrossoverCutCrossfill` with the genome parameter `cutcrossfill_after_cut=True` reads the other parent from
> the cut point on, wrapping around, as in the eight-queens example of Eiben and Smith, instead of from its start (Davis
> 1985, still the default, whose children are unchanged).

**Backward incompatible: PropMC follows Kumar, Gopal and Kumar**

> The proposed mixed crossover (`G1DListCrossoverPropMC`, `"PropMC"`) ran PMX and OX with separate cut points and
> returned PMX's sister and OX's brother. As in Kumar, Gopal and Kumar (2013), it now draws one pair of cut points, and
> both children keep dad's segment: the sister is the PMX child with mom's positions, the brother the OX child with
> mom's order. It is also faster (0.9 ms instead of 3.3 ms per call on 3500 cities). Results of GAs using PropMC
> change.

**EPMX builds only the children `count` asks for**

> `G1DListCrossoverEPMX` (`"EPMX"`) returned a brother even for `count=1`, which GSimpleGA ignored. Like the other
> crossovers it now returns `(sister, None)` then. Its random draws and sisters are unchanged, so GA results are the
> same.

**New: CSRX, the circular shift reversal crossover**

> `G1DListCrossoverCSRX` (`"CSRX"` in `pyevolve.planning.PERMUTATION_CROSSOVERS`, now 20 crossovers) is the crossover of Uray,
> Wintersteller and Huber (2023): a one-point crossover that continues along the other parent's cycle from the last
> copied city, in the direction that gives the shorter tour, so it ignores where the other parent starts and in which
> direction it runs. It is distance-aware (`DISTANCE_AWARE_CROSSOVERS`). The examples that loop over the registry and
> the benchmark of example 16 (now 2000 runs by default) include it.

**Backward incompatible: SRX follows Kuroda et al. and needs distances**

> The sub-tour recombination crossover (`G1DListCrossoverSRX`, `"SRX"`) built its sub-tours from every second city of
> a shrinking list, so they were not runs of the parents' edges, and joined them by the closest city numbers. As in
> Kuroda et al. (2010), a sub-tour now grows from a random city along one parent's tour in both directions to at most
> int(sqrt(n)) + 1 cities, stopping at copied cities, the parents taking turns, and the sub-tours are joined nearest
> end first. SRX is now distance-aware: it is in `DISTANCE_AWARE_CROSSOVERS` and raises `ValueError` without
> `distance_matrix_list` on the genome. The helper function `generate_genome` of `G1DListCrossoverSRX_Helper` is
> replaced by `srx_sub_tours`, and `connect_sub_tours` takes the distances. Results of GAs using SRX change.

**Backward incompatible: MPX segment length follows Mühlenbein et al.**

> The maximal preservative crossover (`G1DListCrossoverMPX`, `"MPX"`) halved its segment until it was shorter than
> 10 cities and never started it at the first city, nor let it reach the last one, and it hung on tours of two
> cities. As in Mühlenbein, Gorges-Schleuter and Krämer (1988), it now draws a length from 10 to n / 2 (n / 2 on
> tours of fewer than 20 cities) and then a start anywhere in the tour. Results of GAs using MPX change.

**Backward incompatible: TPX cut points include the last position**

> The two-point crossover for permutations (`G1DListCrossoverTPX`, `"TPX"`) drew its cut points from 0 to n - 1, so
> the city at the last position was never reordered. Like OX6, it now draws two different cut points from 0 to n (not
> 0 and n together). Results of GAs using TPX change.

**Backward incompatible: OX6 cut points include the last position**

> The non-wrapping order crossover (`G1DListCrossoverOX6`, `"OX6"`) drew its cut points from 0 to n - 1, so the last
> position was never in the kept segment. It now draws two different cut points from 0 to n (not 0 and n together),
> so every position can be kept. It is also faster (0.5 ms instead of about 76 ms per call on 3500 cities). Results of
> GAs using OX6 change.

**Faster: HX**

> The half crossover (`"HX"`) gives the same children about 200 times faster (0.5 ms instead of about 120 ms per call
> on 3500 cities).

**Faster: SCX, and the 2010 rule as an option**

> The sequential constructive crossover (`"SCX"`) gives the same children about nine times faster (10 ms instead of
> 88 ms per call on 3500 cities). With the genome parameter `scx_lowest_city=True` it follows the original rule of
> Ahmed (2010): a parent with no unvisited city after the current one offers the lowest-numbered unvisited city,
> instead of its own first unvisited city (Ahmed's 2014 change, still the default).

**New: the very greedy crossover (VGX) as a GX option**

> `G1DListCrossoverGreedy` with the genome parameter `gx_very_greedy=True` is the very greedy crossover of Julstrom
> (1995): from each city it goes to the nearest unvisited of its neighbours in both parents, and when there is none,
> to the nearest unvisited city. It uses numpy for that search when numpy is installed; the core library still does
> not need it.

**Backward incompatible: GX takes a random city when both next cities are placed**

> The greedy crossover (`G1DListCrossoverGreedy`, `"GX"`) stepped forward along mom when the cities after the
> current one in both parents were already in the child (about 17% of the steps on random tours). It now takes a
> random unvisited city there, as Grefenstette et al. (1985) describe it, and is faster (about 9 ms instead of 23 ms
> per call on 3500 cities). Results of GAs using GX change.

**Backward incompatible: UX removed, use POS**

> `G1DListCrossoverUX` (uniform order-based crossover) was the same operator as the position-based crossover
> `G1DListCrossoverPOS`: it kept a parent's cities where its coin was 0 instead of 1 and swapped sister and brother, so
> the two gave the same pairs of children. UX is removed; use `G1DListCrossoverPOS` (`"POS"`).

**Backward incompatible: OX2 and POS choose each position with probability 1/2**

> The order-based (`"OX2"`) and position-based (`"POS"`) crossovers drew a number of positions uniformly from 1 to
> n - 1 and then the positions from 1 to n - 1, so the city at position 0 was never chosen. Each position, 0 included,
> is now chosen with probability 1/2 (one coin per position), as Syswerda (1991) describes them. Results of GAs using
> OX2 or POS change.

**Backward incompatible: linear ranking follows its formula**

> `SelectionRank.SelectorLinearRanking` used ranks 1 to *mu* instead of 0 to *mu - 1*, which lowered the
> selection pressure below the stated 1.5; individuals with equal scores now share their average rank, and its
> cache no longer mixes up two GAs at the same generation.

**Backward incompatible: split ranking selection follows its formula**

> `SelectionRank.SelectorSplitRanking` multiplied by *mu (mu + 2)* and *mu (3 mu + 2)* where its formula divides,
> which gave the better half of the population about 7 times the weight of the worse half at their border
> (*mu* = 10). The better half now gets 0.7 and the worse half 0.3 of the selection probability. Results of GAs
> using split ranking change. (The new tournament selector had the same slip, which only scaled its weights, so
> its selection is unchanged.) Both formulas are still to be checked against the paper. The ranking selectors
> `SelectorFitnessProportional`, `SelectorExponentialRanking`, `SelectorSplitRanking` and `SelectorNewTournament`
> no longer mix up the cached weights of two GAs at the same generation and no longer need `popID`.

**Backward incompatible: roulette wheel, linear scaling and Boltzmann scaling fixes**

> - `Selectors.GRouletteWheel` (and `GTournamentSelector`, which draws its pool with it) favoured the worst
>   individual when every score (or fitness) was negative, and with scores of both signs it built no wheel and
>   always picked the second best. Negative values are now turned around (`value - (max + min)` when maximizing,
>   `-value` when minimizing), and values of both signs are shifted so that the worst gets weight 0. Positive
>   values are weighted as before.
> - `Scaling.LinearScaling` (the default scaling scheme) tested `c * avg - max / c - 1` instead of Goldberg's
>   `(c * avg - max) / (c - 1)` to decide whether the worst individual stays non-negative, so some populations
>   were not scaled (or were scaled to a negative worst, truncated to 0). Only the selectors that use the fitness
>   values (roulette wheel, `GTournamentSelector`) see a difference.
> - `Scaling.BoltzmannScaling` stored the lowered temperature as `boltzTemperature` but read
>   `boltz_temperature`, so the temperature never fell below its start minus one `boltz_factor`. It now falls by
>   `boltz_factor` every time the population is scaled (about once per generation) down to `boltz_min`.
> - `Scaling.SaturatedScaling` computed `1 - e^score`, which falls as the score rises and is negative for every
>   positive score; it is now `1 - e^(-score)`, rising with the score and saturating at 1. Scores below
>   -690 (`Scaling.SATURATED_MIN_SCORE`) are scaled as -690, so `e^(-score)` cannot overflow.
> - `Scaling.BoltzmannScaling` no longer overflows for scores above about `700 * T` (e.g. TSP tour lengths).
> - `Scaling.RankScaling` no longer recurses forever with the `scaled` sort type, and `GRouletteWheel` /
>   `GRankBestSelector` no longer share their cache between two GAs at the same generation.

**Backward incompatible: `run_tsp` scores EUC_2D instances with TSPLIB distances**

> `run_tsp` computed the distances of `EUC_2D` instances (berlin52, eil51, st70, ...) from the coordinates
> without the TSPLIB rounding to the nearest integer, so its tour lengths did not compare with the published
> optima (the optimal pcb442 tour scored 50783.5 instead of 50778). It now uses the TSPLIB distances of every
> bundled instance; random cities keep exact Euclidean distances. Example 06 builds its distances the same way
> now. Scores of `EUC_2D` runs change.

**`GSimpleGA`: the last child of an odd-sized population**

> With an odd population size the last child, created by a one-child crossover, was not mutated, and a genome
> without a crossover function raised an exception there. The child is now mutated like every other child and
> the crossover is skipped when the slot is empty. Runs with an odd population size give different results.

**Backward incompatible: `pyevolve_graph` graph types have names**

> The graph types of `pyevolve_graph` are chosen by name instead of by digit; the digit options are removed:
>
> | Before | Now |
> |---|---|
> | `-0` | `--all-files` |
> | `-1` / `-2` | `--errorbars-raw` / `--errorbars-fitness` |
> | `-3` / `-4` | `--stats-raw` / `--stats-fitness` |
> | `-5` | `--diff` |
> | `-6` / `-7` | `--compare-raw` / `--compare-fitness` |
> | `-8` / `-9` | `--hm-raw` / `--hm-fitness` |
>
> The image files named by the tool follow the new names too: `pyevolve_stats_raw.png` (was
> `pyevolve_maxmin_raw.png`) when there is no display, `graphs_<identify>/<identify>_stats_raw.png` with
> `--all-files`, and so on. The new `--all` shows the five graphs of one evolution that `--all-files` writes.
> Combining graphs that read different data (one evolution, a comparison, a heat map) is now an error instead of a
> crash. Writing two or more graphs to one file with `-o`, where each graph overwrote the previous one, is an error
> as well. The command line moved from the deprecated `optparse` to `argparse`, so stray positional arguments,
> which were silently ignored, are now an error too.
>
> The plotting functions in `pyevolve.graph` are renamed the same way: `graph_maxmin_raw` / `graph_maxmin_fitness`
> are now `graph_stats_raw` / `graph_stats_fitness`, `graph_diff_raw` is `graph_diff`, and `graph_pop_heatmap_raw` /
> `graph_pop_heatmap_fitness` are `graph_hm_raw` / `graph_hm_fitness`; the old names are removed.

**Permutation crossover fixes**

> The Sequential Constructive Crossover (SCX) crashed for odd population sizes; HX and SRX crashed for one or two
> children; TPX and CSOX are rewritten so their children are valid tours.

**Backward incompatible: all permutation crossovers in one registry, `PERMUTATION_CROSSOVERS`**

> The crossover registry of `pyevolve.planning`, `dict_crossoever_operators`, is renamed to `PERMUTATION_CROSSOVERS`; the old
> (misspelled) name is removed. It now holds all 19 permutation crossovers: CX1 (the one-cycle cycle crossover, also
> `CX` with the genome parameter `cx_random_cycle`), CutCrossfill, OX6, HX, SRX, PropMC, TPX and CSOX joined the 11
> it had, so `run_tsp(crossover_method="CSOX")` and the like work. The benchmark's
> `BENCHMARK_CROSSOVERS` is now the same dict. `DISTANCE_AWARE_CROSSOVERS` names the ones that need
> `distance_matrix_list` (GX, IGX, SCX, CSOX, SRX). The examples that loop over the registry (04, 06, 07, 08, 13, 14 and
> the CVRP example) now run every crossover, so they take longer. Example 14's `--crossover` takes a list of names, and
> the steel comparison workflow has a `crossovers` input (default: the same jobs as before, the 11 older crossovers
> with `none` and `heat`; `all` for every one).

**Backward incompatible: population sorting uses key functions**

> `GPopulation.sort()` sorts with the key functions `key_raw_score` / `key_fitness_score` instead of the old compare
> functions, which is about 5 times faster and gives the same order. `Util.cmp_individual_raw` and
> `Util.cmp_individual_scaled` are removed; use `GPopulation.key_raw_score` / `GPopulation.key_fitness_score`
> (with `sort(key=...)`) instead.

**TSP crossover benchmark**

> `pyevolve.planning.benchmark` and example 16 run every permutation crossover on TSPLIB instances with known
> optima under a fixed protocol and write a report, a LaTeX table and a critical difference diagram.

What's new on the release 0.7:

**Optimizations and bug-fixes**

> Added many general optimizations and bug-fixes. The code is more *pythonic* and stable
> now.

**Documentation, documentation and documentation**

> Added documentation about the new GP core, new features, changes were done
> to reflect API changes here and there, etc...

**Function Slots - Functions now have weights**

> Added a new `weight` parameter to the `add` method of the
> `FunctionSlot.FunctionSlot` class. This parameter is
> used when you enable the *random apply* of the slot. See
> the class for more information.

**Scaling Scheme - the Boltzmann scaling**

> Added the Boltzmann scaling scheme, this scheme uses a temperature which is reduced
> each generation by a small amount. As the temperature decreases, the difference
> spread between the high and low fitnesses increases. See the description
> on the `Scaling.BoltzmannScaling` function.

**Scaling Scheme - Exponential and Saturated scaling**

> Added the Exponential and Saturated scaling schemes, using the exponential function
> to calculate the fitness values. See more in `Scaling.ExponentialScaling` and
> `Scaling.SaturatedScaling`.

**Selectors - the alternative Tournament Selection**

> Added an alternative Tournament selection method, the `Selectors.GTournamentAlternative`.
> This new Tournament Selector **don't uses** the Roulette Wheel method to pick individuals.

**Statistics - two new statistical measures**

> Added the **fitTot** and the **rawTot** parameters to the `Statistics.Statistics`
> class. See the class documentation for more information.

**Elitism - replacement option**

> Added the method `GSimpleGA.GSimpleGA.setElitismReplacement`. This method is used to set
> the number of individuals cloned on the elitism.

**String representation - resumeString**

> Added the method *resumeString* to all native chromosomes. This method returns a
> small as possible string representation of the chromosome.

**DB Adapter - XML RPC**

> Added a new DB Adapter to send Pyevolve statistics, the XML RPC, to see more information,
> access the docs of the `DBAdapters.DBXMLRPC`.

**DB Adapters - OO redesigned**

> The DB Adapters were redesigned and now there is a super class for all DB Adapters, you
> can create your own DB Adapters subclassing the `DBAdapters.DBBaseAdapter` class.

**The Network module - lan/wan networking**

> Added the `Network` module, this module is used to keep all the
> networking related classes, currently it contains the threaded UDP client/server.

**The Migration module - distributed GA**

> Added the `Migration` module, this module is used to control the
> migration of the distributed GA.

**The G2DBinaryString module - the 2D Binary String**

> Added the `G2DBinaryString` module. This module contains
> the 2D Binary String chromosome representation.

**1D chromosomes - new base class**

> All the 1D choromsomes representation is now extending the
> `GenomeBase.G1DBase` base class.

**Tree chromosome - new Tree representation chromosome**

> Added the module `GTree`, this module contains the
> new `GTree.GTree` chromosome representation and all tree related
> functions and the `GTree.GTreeGP` chromosome used by Genetic Programming.

**VPython DB Adapter - real-time graph statistics**

> Added the new `DBAdapters.DBVPythonGraph` class, this DB
> Adapter uses the VPython to create real-time statistics graphs.

**MySQL DB Adapter - dump statistics to MySQL**

> Added the new `DBAdapters.DBMySQLAdapter` class, this DB Adapter
> will dump statistics to a local or remote MySQL database.

**Genetic Programming - Pyevolve now supports GP**

> Added new support for the Genetic Programming, you can check the
> examples with symbolic regression. The GTreeGP choromsome representation
> is used for the GP main tree.

**Interactive mode - no more platform independent code**

> Code that was platform independent from the Interactive Mode was removed,
> so if you are unable to enter in the Interactive Mode using the ESC key,
> try using the method call to enter in the mode at a defined generation.

**Mutators**

> Added the Simple Inversion Mutation (`Mutators.G1DListMutatorSIM`) for G1DList genome.
>
> Added the Integer Range Mutation (`Mutators.G2DListMutatorIntegerRange`) for the G2DList genome.
>
> Added the Binary String Swap Mutator (`Mutators.G2DListMutatorIntegerRange`) for the G2DBinaryString genome.
>
> Added the Binary String Flip Mutator (`Mutators.G2DBinaryStringMutatorFlip`) for the G2DBinaryString genome.
>
> Added the GTree Swap Mutator (`Mutators.GTreeMutatorSwap`) for the GTree genome.
>
> Added the GTree Integer Range Mutator (`Mutators.GTreeMutatorIntegerRange`) for the GTree genome.
>
> Added the GTree Integer Gaussian Mutator (`Mutators.GTreeMutatorIntegerGaussian`) for the GTree genome.
>
> Added the GTree Real Range Mutator (`Mutators.GTreeMutatorRealRange`) for the GTree genome.
>
> Added the GTree Real Gaussian Mutator (`Mutators.GTreeMutatorRealGaussian`) for the GTree genome.
>
> Added the GTreeGP Operation Mutator (`Mutators.GTreeGPMutatorOperation`) for the GTreeGP genome.
>
> Added the GTreeGP Subtree Mutator (`Mutators.GTreeGPMutatorSubtree`) for the GTreeGP genome.

**Crossovers**

> Added the Cut and Crossfill Crossover (`Crossovers.G1DListCrossoverCutCrossfill`), used for permutations, for
> the G1DList genome.
>
> Added the Uniform Crossover (`Crossovers.G2DBinaryStringXUniform`) for the G2DBinaryString genome.
>
> Added the Single Vert. Point Crossover (`Crossovers.G2DBinaryStringXSingleVPoint`) for the G2DBinaryString genome.
>
> Added the Single Horiz. Point Crossover (`Crossovers.G2DBinaryStringXSingleHPoint`) for the G2DBinaryString genome.
>
> Added the Single Point Crossover (`Crossovers.GTreeCrossoverSinglePoint`) for the GTree genome.
>
> Added the Single Point Strict Crossover (`Crossovers.GTreeCrossoverSinglePointStrict`) for the GTree genome.
>
> Added the Single Point Crossover (`Crossovers.GTreeGPCrossoverSinglePoint`) for the GTreeGP genome.
>
> Added the SBX Crossover (`Crossovers.G1DListCrossoverRealSBX`) for G1DList genome, thanks to Amit Saha.
>
> Added the Edge Recombination (`Crossovers.G1DListCrossoverEdge`) for G1DList genome.

**Initializators**

> Added the Integer Initializator (`Initializators.G2DBinaryStringInitializator`) for the G2DBinaryString genome.
>
> Added the Integer Initializator (`Initializators.GTreeInitializatorInteger`) for the GTree genome.
>
> Added the Allele Initializator (`Initializators.GTreeInitializatorAllele`) for the GTree genome.
>
> Added the GTreeGP (Genetic Programming genome) Initializator (`Initializators.GTreeGPInitializator`).
> It accept the methods: grow, full and ramped.