# Examples as a genetic algorithm course

Goal: order the examples like a classical introduction course to genetic algorithms, for students.
We go through the items one by one and write the decision next to each: an item with "Decision" or "decided" is settled, the others are suggestions.
The course itself is at <https://github.com/ati-ozgur/course-genetic-algorithm>, one file per lesson, and follows Sean Luke, [*Essentials of Metaheuristics*](https://people.cs.gmu.edu/~sean/book/metaheuristics/) (2nd edition, free online).
File names are given without the prefix `pyevolve_` and without `.py`.

## 1. Decisions to make

Each item has a suggestion, and the decision is filled in after we talk about it.

- [x] **1.1 Order of the chapters.**
      Decision: selection first, as the GA runs: representation, fitness, selection, crossover, mutation.
      (Eiben and Smith, *Introduction to Evolutionary Computing*, 2nd edition, 2015, teach the operators before selection.)
- [x] **1.2 Students.**
      Decision: master students, all graduates of computer engineering, with good programming knowledge.
      So the lessons do not explain Python, and exercises may ask for own operators.
- [ ] **1.3 Length.**
      How many weeks is the course, and do the 13 chapters fit?
      The weekly plan (section 8) assumes 13 weeks, 11 of them with a lesson, as in autumn 2026.
      Decision:
- [x] **1.4 File names.**
      Decision: `pyevolve_ex<chapter>_<lesson>_<topic>.py`, e.g. `pyevolve_ex06_2_takeover_time.py`, so a new lesson never renumbers another chapter.
      The prefix `pyevolve_ex` stays, because the workflows and the docs generator find the files by it.
- [x] **1.5 Plots.**
      Decision: the course examples may use matplotlib (the `graph` extra).
      They also print the numbers as text, so they still work without it.
- [ ] **1.6 Format.**
      Only scripts, or also docs pages that run the code and show the plots, like `eight_queens.qmd`?
      Suggestion: such pages for chapters 6 to 9 (selection to population), scripts for the rest.
      Decision:
- [x] **1.7 Exercises.**
      Decision: the solutions are public.
- [x] **1.8 Steel examples.**
      Decision: `ex_tsp_09` to `ex_tsp_15` keep their names, because the article runs, the workflows and the tests use the names of 14 and 15.
- [x] **1.9 First step.**
      Decision: step by step, with a commit and a report after each step.
      Order: fixes and merges, renames, then chapters 3 (first GA) and 6 (selection) as a sample to review before the others are written.
- [x] **1.10 Problems first.**
      Decision: the course starts with the list of problems that a GA can solve, each with a link to its Pyevolve example.

- [x] **1.11 Genetic programming.**
      Decision: not part of the course.
      `ex_gp_1_tree`, `ex_gp_2_formula`, `ex_gp_3_lists` and `ex_gp_4_dot_files` stay in the repository, in their own docs group after the course: GP is a feature of the library, and the GP tutorial links to `ex_gp_2_formula`.
- [x] **1.12 Toy problems.**
      Decision: the representation examples no longer count zeros: each genome gets a problem that needs it (section 2.1).
- [x] **1.13 Exploration and exploitation.**
      Decision: the thread through all chapters (section 2.0).
- [x] **1.14 Language.**
      Decision: the course pages are in Turkish and English.
      Open: how to keep the two in step, e.g. two pages per lesson with one shared script, whose code and comments stay in English.

## 2. Course outline

Chapter 1, "What can a GA solve?" (decision 1.10), is one docs page with the problems below, a picture of each where we have one, and the links:

| Problem | Examples |
|---|---|
| Function minimization | `ex11_1_sphere`, `ex11_2_rosenbrock`, `ex11_3_rastrigin`, `ex11_4_ackley`, `ex11_5_schaffer`, `ex11_6_putnam_b1` |
| N queens | `ex13_2_eight_queens`, `ex12_1_n_queens` |
| Travelling salesman (TSP) | `ex13_3_tsp` to `ex13_9_tsp_hybrid_selection`, `ex10_3_crossover_benchmark`, `ex09_5_no_improvement` |
| Vehicle routing (CVRP) | `ex13_10_cvrp_hybrid_selection` |
| Steel production sequencing | `ex_tsp_09` to `ex_tsp_15` |
| Sensor placement | `ex12_4_sensor_coverage` |
| Text matching | `ex04_2_text_matching` |
| Staff rostering | `ex12_3_staff_rostering`, `ex12_5_a_year_of_rosters` |
| Knapsack (binary genes) | `ex04_1_thief_in_the_shop`, `ex12_2_thief_in_the_warehouse` |

| Chapter | Existing examples | New lessons |
|---|---|---|
| 1. What can a GA solve? | the page `docs/source/course-problems.qmd`, also in Turkish | none, the chapter is finished |
| 2. Before the GA | `ex02_1_four_landscapes` to `ex02_3_simulated_annealing` | none, the chapter is finished |
| 3. First GA | `ex03_1_onemax_by_hand`, `ex03_2_onemax_pyevolve`, `ex03_3_minimize`, `ex03_4_step_callback` | 3.1, 3.2 |
| 4. Representation | `ex04_1_thief_in_the_shop` to `ex04_7_three_codings` | none, the chapter is finished (section 2.1) |
| 5. Fitness and scaling | `ex05_1_problem_to_score`, `ex05_2_why_scaling` | none, the chapter is finished (section 2.2) |
| 6. Selection | `ex06_1_who_gets_chosen`, `ex06_2_takeover_time`, `ex06_3_selectors_compared` | none, the chapter is finished (section 2.3) |
| 7. Crossover | `ex07_1_cut_and_mix`, `ex07_2_does_the_cut_matter`, `ex07_3_real_crossover` | none, the chapter is finished (section 2.4) |
| 8. Mutation | `ex08_1_step_size`, `ex08_2_mutation_rate`, `ex08_3_what_each_operator_does`, `ex_old_gauss_int` | the chapter is finished (section 2.4); delete `ex_old_gauss_int`, which 8.1 replaces |
| 9. Population and stopping | `ex09_1_initial_population` to `ex09_6_why_a_ga_works` | none, the chapter is finished |
| 10. Fair experiments | `ex10_1_fair_comparison` to `ex10_4_choosing_parameters` | none, the chapter is finished |
| 11. Function optimization | `ex11_1_sphere`, `ex11_2_rosenbrock`, `ex11_3_rastrigin`, `ex11_4_ackley`, `ex11_5_schaffer`, `ex11_6_putnam_b1`, `ex11_7_relatives` | none, the chapter is finished |
| 12. Constraints | `ex12_1_n_queens` to `ex12_6_several_objectives` | none, the chapter is finished |
| 13. Permutations and TSP | `ex13_1_why_tours_break` to `ex13_11_hybrid_ga` | none, the chapter is finished |
| Applications | `ex_tsp_09` to `ex_tsp_15` (steel) | 3.20 |

Fair experiments (chapter 10) come before the last three chapters, so that students know them before they run their own projects.

The groups of the docs menu (`GROUPS` in `docs/source/generate_examples.py` and the globs in `docs/source/_quarto.yml`) would become these chapters.

### 2.0 Exploration and exploitation in every chapter

Every lesson from chapter 6 on asks: which way does this setting push the GA?

| Setting | More exploration | More exploitation |
|---|---|---|
| Selection | small tournament | large tournament |
| Mutation | large or frequent changes | small or rare changes |
| Population | large | small |
| Elitism | off | on |

- Crossover fits neither side: it makes big jumps while the parents differ, and small ones once they are alike.
- The two extremes are random search (only exploration) and careful hill climbing (only exploitation), Luke section 2.2.
- His rule of thumb: exploit as much as you can, because it is fastest, but the "uglier" the problem, the more you must explore.
- The selection, mutation and population chapters show a diversity curve next to the score curve, so students see the GA move from exploring to exploiting.

### 2.1 The representation chapter

Every lesson asks the same question: what does one gene mean?

| Lesson | Genome | Problem | One gene means | Replaced, now deleted |
|---|---|---|---|---|
| 1 | Binary string | The thief in the shop (3.15a, done) | take this item or not | `ex_old_g1dbinstr` |
| 2 | Integer list | Text matching (done, `ex04_2_text_matching`): a gene as a number or as a symbol | one letter | nothing |
| 3 | Real list | The deepest point of a lake, drawn as a landscape (done, `ex04_3_deepest_point`) | one coordinate | `ex_old_realgauss` |
| 4 | Permutation | A round trip through ten Turkish cities (done, `ex04_4_tour`) | the next city to visit | nothing, new |
| 5 | 2D binary grid | Evolve a smiley (done, `ex04_5_smiley`) | one pixel, black or white | `ex_old_g2dbinstr` |
| 6 | Alleles | Build a PC within a budget: processor, memory, disk, ... (done, `ex04_6_pc`) | the chosen part | `ex_old_allele` |
| 7 | One problem, three codings (3.3, done, `ex04_7_three_codings`) | The same problem with binary, Gray and real genes | depends on the coding | nothing, new |

- Core: lessons 1 to 4 and 7; lessons 5 and 6 are extra material.
- Lesson 4 only introduces permutations: why one-point crossover breaks tours comes in the TSP chapter (3.16).
- Lesson 7 closes the chapter: the same problem can be easy or hard depending on the coding, e.g. from 7 to 8 four bits change in binary (0111, 1000) and one in Gray code.
- `ex_old_g2dlist` (2D list) has no lesson here: staff rostering (3.19) replaces it.

### 2.2 The fitness chapter

| Lesson | Topic | Problem | Message |
|---|---|---|---|
| 1 | From problem to score (3.21, done, `ex05_1_problem_to_score`) | N queens with two fitness functions | "solved or not" gives the GA no direction, counting the conflicts does |
| 2 | Why scaling (3.4, done, `ex05_2_why_scaling`) | scores that are close together, e.g. 1001 and 1005 | roulette hardly prefers the better one, and scaling brings the difference back |

- Lesson 2 replaced `ex_old_sigmatrunc` (now deleted), whose function was artificial; sigma truncation becomes one of the scaling methods that it compares.
- Pyevolve scales by default (`Consts.CDefPopScale = LinearScaling`), so lesson 2 compares it with a run without scaling: `ga.setSortType(Consts.sortType["raw"])`, with which the roulette uses the raw scores.

### 2.3 The selection chapter

| Lesson | Topic | What students see |
|---|---|---|
| 1 | Who gets chosen? (3.22, done, `ex06_1_who_gets_chosen`) | one population of 10 individuals, each selector asked 10,000 times: a bar chart of how often each individual is picked, next to the theoretical chance |
| 2 | Takeover time (3.6, done, `ex06_2_takeover_time`) | selection only, without crossover and mutation: a curve of how fast copies of the best fill the population, for tournament sizes 2, 3 and 5, roulette and ranking |
| 3 | Selectors in a real GA (3.5, done, `ex06_3_selectors_compared`) | berlin52 (optimum 7542) with each selector, over several seeds: too little pressure is slow, too much gets stuck early |

- Lesson 3 takes the permutation crossover as given, it is explained in the TSP chapter.
- Exercise "what goes wrong?": `GRankBestSelector` always returns the best individual, so both parents are the same and crossover hardly matters.

### 2.4 The crossover and mutation chapters

Decided: three lessons for each chapter.

| Lesson | Topic | What students see |
|---|---|---|
| Crossover 1 | Cut and mix (3.7, done, `ex07_1_cut_and_mix`) | two parents, all A and all B: which genes come from whom with one-point, two-point and uniform crossover |
| Crossover 2 | Does the cut matter? (3.24, done, `ex07_2_does_the_cut_matter`) | the same GA with the three crossovers on the trap problem, whose groups of 4 or 5 bits only pay off together |
| Crossover 3 | Crossover for real numbers (3.8, done, `ex07_3_real_crossover`) | a plot of two parents and 1,000 children: arithmetic stays between the parents, SBX also goes outside |
| Mutation 1 | Small and large steps (3.25, done, `ex08_1_step_size`) | Gaussian mutation with a small and a large step, as a plot; it replaces `ex_old_gauss_int` |
| Mutation 2 | The mutation rate (3.9, done, `ex08_2_mutation_rate`) | one curve over many rates: too low gets stuck, too high becomes a random search |
| Mutation 3 | What does each operator do? (3.10, done, `ex08_3_what_each_operator_does`) | the same GA without crossover, without mutation and with both |

## 3. New examples

- [x] **3.1 OneMax on a binary string** (`ex03_2_onemax_pyevolve`): the standard first problem of most courses.
- [x] **3.2 A GA by hand** (`ex03_1_onemax_by_hand`): a whole GA in about 40 lines of plain Python, then the same GA in Pyevolve.
- [x] **3.3 One function, three codings** (`ex04_7_three_codings`): the same function with binary, Gray and real coding.
- [x] **3.4 Why scaling** (`ex05_2_why_scaling`): how roulette selection loses its pressure when all scores are close, and how scaling brings it back.
- [x] **3.5 Selectors compared** (`ex06_3_selectors_compared`): roulette, ranking and tournament on berlin52, over several seeds.
- [x] **3.6 Takeover time** (`ex06_2_takeover_time`): how fast the best individual fills the population without crossover and mutation, per selector and tournament size.
- [x] **3.7 One-point, two-point and uniform crossover** (`ex07_1_cut_and_mix`): which genes come from whom.
- [x] **3.8 Crossover for real genes** (`ex07_3_real_crossover`): SBX and arithmetic crossover, and where the children lie.
- [x] **3.9 The mutation rate** (`ex08_2_mutation_rate`): too low, good and too high.
      Compare also `setMutationRate`, `setGeneMutationRate` and `setGenomeMutationCount` at 1 divided by the number of genes (docs page `mutation_rate.md`).
- [x] **3.10 What each operator does** (`ex08_3_what_each_operator_does`): a GA without crossover, a GA without mutation, and both together.
- [x] **3.11 Elitism on and off** (`ex09_2_elitism`): the best score of every generation with and without elitism.
- [x] **3.12 Population size against generations** (`ex09_3_population_size`) with the same number of evaluations.
- [x] **3.13 Premature convergence** (`ex09_4_early_convergence`): the diversity of the population over time, and what helps.
- [x] **3.14 Random search, hill climbing and restarts** (`ex02_1_four_landscapes`), decided: with the same number of evaluations on the four landscapes of Luke's Figure 6 (unimodal, noisy, needle in a haystack, deceptive).
      No method wins on all of them; chapter 3 then adds the GA to the same comparison.
- [x] **3.15 Knapsack**, decided: two lessons with the story of the thief who can carry only so much.
      One gene per item, 1 = take it and 0 = leave it (`G1DBinaryString`).
  - [x] **3.15a The thief in the shop** (`ex04_1_thief_in_the_shop`, chapter Representation): about 15 named items with a weight and a value, e.g. laptop, painting, gold ring, television.
        Overweight loot scores 0, and the answer is checked by trying all combinations.
  - [x] **3.15b The thief in the warehouse** (`ex12_2_thief_in_the_warehouse`, chapter Constraints): about 100 generated items with a tight limit and values close to the weights, which is harder for the greedy choice.
        It compares four ways to treat overweight loot: score 0, a penalty per kilo too much, a repair (remove the items with the worst value per kilo) and a decoder (skip an item that does not fit).
        Baselines: the exact optimum by dynamic programming and the greedy choice by value per kilo, over several seeds.
        Show that random loot is nearly always too heavy with a tight limit, so score 0 gives the GA no direction, and that the penalty weight matters.
  - Say honestly that dynamic programming solves this plain knapsack exactly: we use it because the result can be checked.
    A GA becomes interesting with extra rules, e.g. several limits at once or items whose values depend on each other.
- [x] **3.16 Why one-point crossover breaks tours** (`ex13_1_why_tours_break`): the invalid children, and the permutation crossovers as the answer.
- [x] **3.17 A fair comparison** (`ex10_1_fair_comparison`): many seeds, box plots and a statistical test (`pyevolve.statistical_tests`) instead of one lucky run.
- [x] **3.18 Symbolic regression with bloat**: dropped, no genetic programming (1.11).
- [x] **3.19 Staff rostering** (`ex12_3_staff_rostering` for a month, `ex12_5_a_year_of_rosters` for a year): assign people to duties, from a students' project about guard duties; it also covers timetabling.
      Decision: solve the same instance in two ways and compare them: with the genome of the project, and with a 2D list (`G2DList`), people as rows and days as columns.
      Both use the same fitness function and the same number of evaluations, over several seeds.
      Waiting for the answers in `handoff-staff-rostering.md`, which an agent fills in inside that project.
- [ ] **3.20 Feature selection**: a link to machine learning (suggested, not decided).
- [x] **3.21 From problem to score** (`ex05_1_problem_to_score`): the same N queens problem with a good and a bad fitness function, everything else equal.
- [x] **3.22 Who gets chosen?** (`ex06_1_who_gets_chosen`): how often each selector picks each individual of one small population, without a GA.
- [x] **3.23 From random search to hill climbing** (`ex02_2_one_setting`): one setting, the step size or the time between restarts, moves the search from one extreme to the other.
- [x] **3.24 Does the cut matter?** (`ex07_2_does_the_cut_matter`): the trap problem, decided (Luke's book gives the trap problems as classic deceptive functions); the picture of the representation chapter becomes an exercise.
- [x] **3.25 Small and large steps** (`ex08_1_step_size`): Gaussian mutation with two step sizes.

## 4. Fixes

- [x] **4.1** `ex_tsp_04_SelectorExplorationExploitationBalance` loops over all permutation crossovers but never passes the crossover to `run_tsp`, so it repeats the same run with the default crossover.
- [x] **4.2** `ex06_dbadapter` has all its adapters commented out, so it shows nothing.
- [ ] **4.3** Check `SelectorExplorationExploitationBalance` against its paper (<https://link.springer.com/article/10.1007/s12065-025-01028-8>), before it is used in the course or in an article.
  - [ ] Its two groups may be swapped, a suspicion and not a confirmed bug: the population is sorted best first, and `exploration_candidates` are its first, i.e. best, individuals, while `exploitation_candidates` are the rest.
  - [ ] Its two weights are global variables of the module, so they are shared by all runs of a program: in `ex13_6_tsp_balance_selector` each of the 31 crossover runs starts with the weights that the run before it left, so the comparison is not fair.
        They should belong to one GA run.
  - [ ] `pyevolve/planning/selector_helper.py` offers the same selector as `"EEBS"`: check whether an article used it as a comparison, and whether its results change.
- [x] **4.4** `pyevolve/planning/parallel.py` could hang when a new pool of workers started while the threads of an older pool were still running.
      Both functions now close their pool first, and `tests/test_parallel.py` checks it.

## 5. Merges

- [x] **5.1** The three `ex_tsp_03_ga_crossover_*` files into one: they differ only in the crossover.
- [x] **5.2** `ex_tsp_05_ga_crossover_distance` and `ex_tsp_05_ga_crossover_distance_loop` into one, with the instance and the number of seeds as options.
- [x] **5.3** `ex_tsp_07_*` and `ex_tsp_08_*` into one: the same algorithm, only the formatting and the name of the log file differ.
- [x] **5.4** `ex01_simple_dbadapter` and `ex06_dbadapter` into one that really uses the SQLite and CSV adapters.

## 6. Renames

Done, names by the decisions 1.4 and 1.8:

| Old name | New name |
|---|---|
| `ex01_simple` | `ex_old_simple` (OneMax replaces it) |
| `ex01_simple_minimize` | `ex03_3_minimize` |
| `ex05_callback` | `ex03_4_step_callback` |
| `ex22_monkey` | `ex04_2_text_matching` |
| `ex23_initial_population` | `ex09_1_initial_population` |
| `ex_tsp_17_no_improvement_criteria` | `ex09_5_no_improvement` |
| `ex06_dbadapter` | `ex10_2_db_adapters` |
| `ex_tsp_16_crossover_benchmark` | `ex10_3_crossover_benchmark` |
| `ex13_sphere` | `ex11_1_sphere` |
| `ex15_rosenbrock` | `ex11_2_rosenbrock` |
| `ex07_rastrigin` | `ex11_3_rastrigin` |
| `ex14_ackley` | `ex11_4_ackley` |
| `ex03_schaffer` | `ex11_5_schaffer` |
| `ex24_real_minimum_Putnam_B1` | `ex11_6_putnam_b1` |
| `ex21_nqueens` | `ex12_1_n_queens` |
| `ex25_sensor_coverage` | `ex12_4_sensor_coverage` |
| `ex21_8queens` | `ex13_2_eight_queens` |
| `ex_tsp_01` | `ex13_3_tsp` |
| `ex_tsp_02_selector` | `ex13_4_tsp_linear_ranking` |
| `ex_tsp_03_crossovers` | `ex13_5_tsp_three_crossovers` |
| `ex_tsp_04_SelectorExplorationExploitationBalance` | `ex13_6_tsp_balance_selector` |
| `ex_tsp_05_crossovers_many_seeds` | `ex13_7_tsp_all_crossovers` |
| `ex_tsp_06_ga_hybrid_selection_coordinate` | `ex13_8_tsp_hybrid_selection_images` |
| `ex_tsp_07_ga_hybrid_selection_distance` | `ex13_9_tsp_hybrid_selection` |
| `ex_cvrp_ga_hybrid_selection` | `ex13_10_cvrp_hybrid_selection` |
| `ex17_gtree`, `ex18_gp`, `ex19_gp`, `ex20_gp_dotwrite` | `ex_gp_1_tree`, `ex_gp_2_formula`, `ex_gp_3_lists`, `ex_gp_4_dot_files` |

- The gaps in the numbers are for the new lessons, e.g. `ex12_2` and `ex12_3` for the knapsack and staff rostering.
- `ex02_realgauss`, `ex04_sigmatrunc`, `ex08_gauss_int`, `ex09_g2dlist`, `ex10_g1dbinstr`, `ex11_allele` and `ex16_g2dbinstr` get no new name: new lessons replace them.
  Until then they move to `ex_old_*`, so their numbers are not taken for chapters.

- [x] **6.1** No number for two different examples: now `ex01` and `ex21` stand for two files each.
- [x] **6.2** No abbreviations in the names: `realgauss`, `gauss_int`, `sigmatrunc`, `g1dbinstr` and `g2dbinstr`.
- [x] **6.3** One style, lower case with underscores: `ex_tsp_04_SelectorExplorationExploitationBalance` and `ex24_real_minimum_Putnam_B1` differ.
- [x] **6.4** Update what uses the names: `docs/source/eight_queens.qmd`, `sensor_coverage.qmd`, `permutation_crossovers.qmd`, `GROUPS` in `generate_examples.py`, the tests of `ex25` and `ex_tsp_17`, the workflows (they skip `ex_tsp_14` to `ex_tsp_16` by name) and `CLAUDE.md`.

## 7. Every lesson

- [x] **7.1** The same parts in every docstring: the idea, what to look for in the output, and two or three exercises ("what to change").
- [x] **7.2** Write descriptions for the existing examples without one: about half of their docs pages show only code.
- [x] **7.3** Short runs with a fixed seed, so that students get the output that the page shows.
- [x] **7.4** A test for each new example, with a short seeded run.

## 8. Weekly plan

The public version is on the docs pages `course.qmd` (English) and `course-tr.qmd` (Turkish): change all three together.
The introductions to Git, Quarto and AI tools are `course-git.qmd`, `course-quarto.qmd` and `course-ai.qmd`, each with a `-tr` version.
The writing advice is only in <https://github.com/ati-ozgur/article-template>: the pages link to it and do not repeat it.

Draft for the next course, 13 weeks as in autumn 2026, with the exam in week 8 and project meetings in week 11.
Each week has a GA part and a small writing step, so the article grows with the project.

| Week | GA part | Chapters | Luke's book | Writing step and project |
|---|---|---|---|---|
| 1 | What can a GA solve? The articles of section 9, calculus examples, local optima | 1 | 1 | what a research article is; ideas for projects; the AI rule; Git |
| 2 | Random search, hill climbing, restarts, simulated annealing: exploration and exploitation measured | 2 | 2.1, 2.2, 2.4 | groups and topics; private repository from the template; Quarto, JabRef |
| 3 | First GA, by hand and in Pyevolve (Google Colab) | 3 | 3.2 | choosing a journal, its AI rules; AI tools; AI declaration shown |
| 4 | Representation: what does one gene mean? | 4 | 4.1 | the problem in words, a small example, notation; the genome |
| 5 | Fitness and scaling | 5 | 3.2.3 | objective and constraints as equations, assumptions, difficulty; fitness function; synthetic data |
| 6 | Selection and takeover time | 6 | 3.2.3 | literature search |
| 7 | Crossover and mutation | 7, 8 | 3.2.1, 3.2.2 | related work and introduction (CARS) |
| 8 | Exam week: no lesson | | | hand in: problem, literature, first prototype with a greedy or random baseline; AI declaration shown |
| 9 | Population, elitism, stopping, premature convergence; short: why a GA works (10.6) | 9 | 3.3.1 | the methods section |
| 10 | Fair experiments: seeds, baselines, tests, figures, choosing parameters | 10 | | the plan of the experiments |
| 11 | Project meetings: no lesson | | | the experiments run |
| 12 | Constraints: the thief in the warehouse, staff rostering; several objectives as a weighted sum | 12 | | results, discussion, conclusion; audit script |
| 13 | Permutations and TSP, hybrid GA, the steel articles | 13 | | abstract, cover letter, short talks; final AI declaration |

- Chapter 11 (function optimization) and the relatives of the GA (10.7) are homework or a reserve lesson.
- The notes of 2026 have about five weeks on algorithms, then mostly writing; Pyevolve appears in week 5.
  This plan uses Pyevolve from week 3.
- [ ] **8.1** Agree on the plan, and on the number of weeks (1.3).
- [ ] **8.2** Check the sections of the book for every week.

## 9. The teacher's own GA articles

Decision: the first lesson introduces them, as real problems solved with a GA, and each is explained in the lesson whose topic is similar.

Two lists: `docs/source/uses-pyevolve.bib` (articles that use Pyevolve3) and `docs/source/course-examples.bib` (other articles for the course, which do not use Pyevolve3).
The lessons are suggested from the titles and the owner's remarks, the articles are not read yet.

| Article | Topic | Explained in |
|---|---|---|
| `Oezguer2009Stochastic`, pharmacies on duty (course list) | a duty roster solved with simulated annealing | week 2, simulated annealing as an alternative (10.4); again in chapter 12, next to staff rostering |
| `Oezguer2018Feature`, feature selection and classifier fusion for intrusion detection | one yes or no per feature, a link to machine learning | chapter 4, binary genes, and example 3.20 |
| `Oezguer2020review`, planning and scheduling of hot rolling mills (course list) | a review that shows how widely GAs are used in steel scheduling | week 1: GAs are used for real problems; again in week 6 as a model for the literature search |
| `Dalkilic2024Comparison`, crossover operators for the steel domain | comparing crossovers | chapter 7 or 13, and chapter 10 (fair experiments) |
| `Merten2024Novel`, two steel production lines (course list) | scheduling, synthetic data (the generator follows its Table 1) | chapter 13, and week 5 for the data |
| `Merten2024Comparative`, two GAs under different order backlogs (course list) | comparing two GAs | chapter 10, fair experiments |
| `Dalkilic2026Parameter`, parameter control with a hybrid selection operator | parameter control, exploration and exploitation | chapter 6 and lesson 10.3, choosing parameters |

- [x] **9.1** The full list of the articles, in the two BibTeX files.
- [ ] **9.2** For each article: the problem, the genome, the fitness function, the operators and the lesson that it fits.
- [x] **9.3** Link the articles from the page "What can a GA solve?" and from their lessons.
      They are on that page and in the weeks of the course page.
- [ ] **9.4** Where the data allows it, a small example that solves a simple version of the article's problem.
- [x] **9.5** "Scientific articles that use Pyevolve3" in `README.md` and on the docs page `publications.qmd`, which lists all entries of `uses-pyevolve.bib` by itself.
      A new article needs a line in `README.md` too.
- [ ] **9.6** Compare the articles that use Pyevolve3 (`uses-pyevolve.bib`) with the library as it is now, because the code has changed a lot since they were written.
      The owner does this check.
  - [ ] For each article: the version or commit that it used, and the operators, selectors and settings that it describes.
  - [ ] What is different now, and whether it changes the results: start with the entries "Changes results" and "backward incompatible" in `whatsnew.md`, e.g. the default selector (0.8) and the roulette wheel (0.8).
  - [ ] Which tournament each article used: `SelectorTournament` is the one of the books, and `SelectorRouletteTournament` (until 0.9 `GTournamentSelector`) draws its pool with the roulette wheel.
        `"TS"` in `pyevolve/planning/selector_helper.py` is the roulette version; decide whether to change it.
  - [ ] `SelectorFitnessProportional` (`"FPS"` in the same file) uses the ranks and not the fitness: in books, fitness proportional selection is the roulette wheel.
        Compare it with the paper that its docstring cites, then rename it.
  - [ ] How each article describes its mutation rate: `setMutationRate` is a chance per gene only while the rate times the number of genes is below 1 (docs page `mutation_rate.md`).
  - [ ] `Dalkilic2026Parameter` first, because the hybrid selection code contains the selector of 4.3.
  - [ ] Correct the code where it is wrong, and explain the differences to each article in the docs, e.g. on the page `publications.qmd`.

## 10. Added after the comparison with a standard GA course

Decided, compared with the usual topics of an introduction (Luke; Eiben and Smith).

- [x] **10.1 Several objectives** (`ex12_6_several_objectives`) as a weighted sum, week 12.
      Multi-objective optimization (Pareto front, NSGA-II) is only mentioned, not covered.
- [x] **10.2 Hybrid GA** (`ex13_11_hybrid_ga`): a GA with local search (memetic algorithm), e.g. 2-opt on a TSP, week 13.
- [x] **10.3 Choosing parameters** (`ex10_4_choosing_parameters`): tuning before the run and control during the run, week 10.
- [x] **10.4 Simulated annealing** (`ex02_3_simulated_annealing`) as an alternative to a GA, week 2.
- [x] **10.5 Baselines** (`ex10_1_fair_comparison`, `ex12_2_thief_in_the_warehouse`): greedy and exact solutions to compare the GA with, e.g. dynamic programming for the knapsack, weeks 10 and 12.
- [x] **10.6 Theory** (`ex09_6_why_a_ga_works`), a short lesson without proofs: building blocks, the schema theorem with its criticism, "no free lunch".
- [x] **10.7 The relatives** (`ex11_7_relatives`), a short lesson: evolution strategies, differential evolution, particle swarm and ant colony.

Not chosen for now: lessons on niching, crowding and islands, and on generational against steady-state GA.
