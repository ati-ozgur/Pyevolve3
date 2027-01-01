# Examples

All the examples can be downloaded from the [download sec](intro.md#download_sec) section, **they are not** included in the installation package.

## Example01 Simple

Filename: `examples/pyevolve_ex01_simple.py`

```python

{{< include ../../examples/pyevolve_ex01_simple.py >}}

```

## Example01 Simple Dbadapter

Filename: `examples/pyevolve_ex01_simple_dbadapter.py`

```python

{{< include ../../examples/pyevolve_ex01_simple_dbadapter.py >}}

```

## Example01 Simple Minimize

Filename: `examples/pyevolve_ex01_simple_minimize.py`

```python

{{< include ../../examples/pyevolve_ex01_simple_minimize.py >}}

```

## Example02 Realgenetic Algorithmuss

Filename: `examples/pyevolve_ex02_realgauss.py`

```python

{{< include ../../examples/pyevolve_ex02_realgauss.py >}}

```

## Example03 Schaffer


Minimize the Schaffer F6 function with a real-valued genetic algorithm.

The Schaffer F6 function is a deceptive function, considered a GA-hard function to optimize:

The two-dimensional genome is initialized with real values and evolved using Gaussian mutation and roulette-wheel selection.

Run this example with ``python examples/pyevolve_ex03_schaffer.py``.

Public functions:
    schafferF6(genome): Evaluate the Schaffer F6 objective for a genome.
    run_main(): Configure and run the genetic algorithm.

Filename: `examples/pyevolve_ex03_schaffer.py`

```python

{{< include ../../examples/pyevolve_ex03_schaffer.py >}}

```

## Example04 Sigmatrunc


This example shows the use of the sigma truncation scale method.
It tries to minimize a function with negative results:

Filename: `examples/pyevolve_ex04_sigmatrunc.py`

```python

{{< include ../../examples/pyevolve_ex04_sigmatrunc.py >}}

```

## Example05 Callback


This example shows the use of the `step callback function`:

Filename: `examples/pyevolve_ex05_callback.py`

```python

{{< include ../../examples/pyevolve_ex05_callback.py >}}

```

## Example06 Dbadapter


This example shows the use of the DB Adapters (`DBAdapters`) : You can use the DB Adapters to store the evolution data in
    - a database,
    - CSV file.

Filename: `examples/pyevolve_ex06_dbadapter.py`

```python

{{< include ../../examples/pyevolve_ex06_dbadapter.py >}}

```

## Example07 Rastrigin


This example minimizes the deceptive function Rastrigin with 20 variables:

Filename: `examples/pyevolve_ex07_rastrigin.py`

```python

{{< include ../../examples/pyevolve_ex07_rastrigin.py >}}

```

## Example08 Genetic Algorithmuss Int


This example shows the use of the Gaussian Integer Mutator: (`Mutators.G1DListMutatorIntegerGaussian`):

Filename: `examples/pyevolve_ex08_gauss_int.py`

```python

{{< include ../../examples/pyevolve_ex08_gauss_int.py >}}

```

## Example09 G2Dlist


This example shows the use of the 2D list genome (`G2DList.G2DList`):

Filename: `examples/pyevolve_ex09_g2dlist.py`

```python

{{< include ../../examples/pyevolve_ex09_g2dlist.py >}}

```

## Example10 G1Dbinstr


This example shows the use of the 1D Binary String genome:

Filename: `examples/pyevolve_ex10_g1dbinstr.py`

```python

{{< include ../../examples/pyevolve_ex10_g1dbinstr.py >}}

```

## Example11 Allele

Filename: `examples/pyevolve_ex11_allele.py`

```python

{{< include ../../examples/pyevolve_ex11_allele.py >}}

```

## Example13 Sphere


This is the GA to solve the sphere function:

Filename: `examples/pyevolve_ex13_sphere.py`

```python

{{< include ../../examples/pyevolve_ex13_sphere.py >}}

```

## Example14 Ackley


This example minimizes the Ackley F1 function, a deceptive function:

Filename: `examples/pyevolve_ex14_ackley.py`

```python

{{< include ../../examples/pyevolve_ex14_ackley.py >}}

```

## Example15 Rosenbrock


This example minimizes the Rosenbrock function, another deceptive function:

Filename: `examples/pyevolve_ex15_rosenbrock.py`

```python

{{< include ../../examples/pyevolve_ex15_rosenbrock.py >}}

```

## Example16 G2Dbinstr

Filename: `examples/pyevolve_ex16_g2dbinstr.py`

```python

{{< include ../../examples/pyevolve_ex16_g2dbinstr.py >}}

```

## Example17 Gtree

Filename: `examples/pyevolve_ex17_gtree.py`

```python

{{< include ../../examples/pyevolve_ex17_gtree.py >}}

```

## Example18 Gp

Filename: `examples/pyevolve_ex18_gp.py`

```python

{{< include ../../examples/pyevolve_ex18_gp.py >}}

```

## Example19 Gp

Filename: `examples/pyevolve_ex19_gp.py`

```python

{{< include ../../examples/pyevolve_ex19_gp.py >}}

```

## Example20 Gp Dotwrite

Filename: `examples/pyevolve_ex20_gp_dotwrite.py`

```python

{{< include ../../examples/pyevolve_ex20_gp_dotwrite.py >}}

```

## Example21 8Queens


The eight-queens problem solved with every permutation crossover

Place eight queens on a chessboard so that no two attack each other.
As in the eight-queens example of Eiben and Smith (*Introduction to Evolutionary Computing*), a board is a permutation of the rows 0-7: the queen of column `i` stands in row `board[i]`, so no two queens share a row or a column, and only diagonal attacks are left.
The penalty of a queen is the number of queens it attacks, the penalty of a board the sum over its queens (twice the number of attacking pairs), and the GA minimizes it; a board with penalty 0 is a solution.

The example solves the problem with each of the 31 crossovers of `pyevolve.planning.PERMUTATION_CROSSOVERS`, with CutCrossfill as Eiben and Smith fill it (`cutcrossfill_after_cut=True`, "CutCrossfill (E&S)") and with no crossover at all ("none", children are copies of their parents), over `SEEDS` (50) runs each: population `POPULATION_SIZE` (20), crossover rate 1.0, swap mutation with probability 0.2 per child, linear ranking selection (the `GSimpleGA` default) with elitism, at most `GENERATIONS` (500) generations, stopping as soon as a board has penalty 0.
With a population of 100 (Eiben and Smith's) a random first population often already holds a solution (92 of the 40320 boards are solutions), and every crossover needs only a few generations; the small population makes the crossovers' differences visible.

The distance-aware crossovers (GX, IGX, SCX, CSOX, SRX, CSRX, DPX, UHX, EAX, GPX2) need distances between "cities", here rows: the distance from row `a` to row `b` is 1 when queens in rows `a` and `b` of neighbouring columns attack each other (`|a - b| == 1`) and 0 otherwise, so these crossovers prefer to put rows that do not attack next to each other.

It prints a table with, per crossover, the runs that found a solution, the generations they needed (median, mean and the slowest run) and the mean time of a run, and writes `eight_queens_crossovers.png` to the current directory (needs matplotlib, the `graph` extra): the share of solved runs and the generations each solved run needed, per crossover.
The runs are spread over the CPU cores (`WORKERS`); every run seeds `random` itself, so the results do not depend on the number of workers.

Every crossover finds a solution in every run; what differs is how many generations it needs.
The docs page [Eight queens: every crossover compared](eight_queens.qmd) runs this example when the docs are built and shows its table and figure.
The distance-aware crossovers are usually the fastest, but their "distances" are part of the penalty, so they get knowledge of the problem that the blind crossovers do not have.

Filename: `examples/pyevolve_ex21_8queens.py`

```python

{{< include ../../examples/pyevolve_ex21_8queens.py >}}

```

## Example21 Nqueens


This example shows the use of GA to solve the n-queens problem for a chess board of size 64x64:

Filename: `examples/pyevolve_ex21_nqueens.py`

```python

{{< include ../../examples/pyevolve_ex21_nqueens.py >}}

```

## Example22 Monkey


This example was kindly contributed by Jelle Feringa, it shows the [Infinite Monkey Theorem](http://en.wikipedia.org/wiki/Infinite_monkey_theorem):

Filename: `examples/pyevolve_ex22_monkey.py`

```python

{{< include ../../examples/pyevolve_ex22_monkey.py >}}

```

## Example23 Initial Population

Filename: `examples/pyevolve_ex23_initial_population.py`

```python

{{< include ../../examples/pyevolve_ex23_initial_population.py >}}

```

## Example24 Real Minimum Putnam B1

Filename: `examples/pyevolve_ex24_real_minimum_Putnam_B1.py`

```python

{{< include ../../examples/pyevolve_ex24_real_minimum_Putnam_B1.py >}}

```

## Example25 Sensor Coverage


Sensor placement: cover a 2D map with 37 sensors of two types, and compare the operators for lists of real genes

Place 37 sensors on a map of 100 x 100 pixels so that they cover as many pixels as possible: 10 sensors with a radius of 14 pixels and 27 with a radius of 8 (`SENSOR_TYPES`).
Their discs have 116% of the area of the map, so it looks as if they could cover everything.
But discs that leave no gap must overlap, and a disc near the border also covers area outside the map, which uses up the 16% quickly.
So the GA has to find a good compromise between gaps, overlaps and area lost outside the map, and good places for the large and the small sensors.

The genome is a flat list of 74 real genes, `x1, y1, x2, y2, ...`, and two neighbouring genes describe one sensor; the first 10 sensors are the large ones.
The genome parameter `block_size=2` tells this to the block operators:

- `G1DListCrossoverUniformBlock` gives a child whole sensors of its parents, never the x of one parent and the y of the other
- `G1DListCrossoverMatchedBlock` first gives the sensors of one parent the numbers of the nearest sensors of the other one, only among sensors of the same type, and then calls another crossover
- `G1DListCrossoverRegion` gives a child the sensors of one parent on one side of a random line and those of the other parent on the other side
- `G1DListMutatorRealGaussianBlock` moves a sensor a little, in x and y at once
- `G1DListMutatorRealRangeBlock` moves a sensor to a random place
- `G1DListMutatorSwapBlock` exchanges a large and a small sensor
- `G1DListMutatorVirtualForceBlock` is a local search: overlapping sensors push each other apart (Yoon and Kim 2013)

`block_groups=[10, 27]` tells these operators which sensors are of the same type.

The score is the share of covered pixels in percent; a pixel is covered when its center is inside the disc of a sensor.

The example compares these operators with the similar ones of Pyevolve3, over `SEEDS` (20) runs each:

- every crossover for lists of real genes, and no crossover ("none", children are copies of their parents), all with the Gaussian block mutator
- three of these crossovers with and without the matching of the sensors (Yoon and Kim 2013)
- the mutators for lists of real genes, all with the uniform block crossover; the range block, swap block and virtual force mutators are added to the Gaussian block mutator
- combinations of the block crossovers and the block mutators
- three of these combinations with and without a greedy start: the greedy placement (see below) is one individual of the initial population, the others are random

Every table also has a greedy placement as a baseline without a GA (`greedy_placement`): it places the sensors one after the other, the large ones first, each where it covers the most pixels that are not covered yet.

Those tables are about one map.
The critical difference diagram (Demšar 2006) compares eight combinations, two of them also with a greedy start, and the greedy placement over ten problems (`PROBLEMS`), maps with other numbers and radii of sensors: the score of a combination on a problem is its mean over `CD_SEEDS` (5) runs, and the combinations are ranked within every problem.

The settings of every mutator (`MUTATORS`) are among the best of a small search on this problem with other seeds, so no mutator loses only because its steps are too large or too many.

It prints a table for each of these comparisons and writes the map of one run of the best combination to `sensor_coverage.png` in the current directory (needs matplotlib), and the diagram to `sensor_coverage_cd.png`.
The column "p" is the Mann-Whitney test against the setup in bold, corrected for the number of tests in the table (Holm).
The runs are spread over the CPU cores (`WORKERS`) and take about nine minutes on 12 cores; it needs the `examples` extra.
With `--quick` it makes fewer and shorter runs (`QUICK`), for a first look only.

The docs page [Sensor placement on a 2D map](sensor_coverage.qmd) runs the quick version when the docs are built and shows its tables, map and diagram.

Filename: `examples/pyevolve_ex25_sensor_coverage.py`

```python

{{< include ../../examples/pyevolve_ex25_sensor_coverage.py >}}

```

## Example Cvrp Genetic Algorithm Hybrid Selection

Filename: `examples/pyevolve_ex_cvrp_ga_hybrid_selection.py`

```python

{{< include ../../examples/pyevolve_ex_cvrp_ga_hybrid_selection.py >}}

```

## Example Traveling Sales Person 01


The Travelling Salesman Problem (TSP)


This example shows the use of Pyevolve to solve the [TSP](http://en.wikipedia.org/wiki/Traveling_salesman_problem):

This example will plot a file called `tsp_result.png` in the same current working directory.
The generated image will be the best result of the TSP, it looks like:

> ![](imgs/ex_12_tsp_result.png){fig-align="center"}

To plot this image, you will need the Python Imaging Library (PIL).

::: {.callout-tip}
[Python Imaging Library (PIL)](http://www.pythonware.com/products/pil/)

: The Python Imaging Library (PIL) adds image processing capabilities to your Python interpreter.
  This library supports many file formats, and provides powerful image processing and graphics capabilities.
:::

Filename: `examples/pyevolve_ex_tsp_01.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_01.py >}}

```

## Example Traveling Sales Person 02 Selector

Filename: `examples/pyevolve_ex_tsp_02_selector.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_02_selector.py >}}

```

## Example Traveling Sales Person 03 Genetic Algorithm Crossover Greedy

Filename: `examples/pyevolve_ex_tsp_03_ga_crossover_Greedy.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_03_ga_crossover_Greedy.py >}}

```

## Example Traveling Sales Person 03 Genetic Algorithm Crossover Igx

Filename: `examples/pyevolve_ex_tsp_03_ga_crossover_IGX.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_03_ga_crossover_IGX.py >}}

```

## Example Traveling Sales Person 03 Genetic Algorithm Crossover Pmx

Filename: `examples/pyevolve_ex_tsp_03_ga_crossover_PMX.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_03_ga_crossover_PMX.py >}}

```

## Example Traveling Sales Person 04 Selectorexplorationexploitationbalance

Filename: `examples/pyevolve_ex_tsp_04_SelectorExplorationExploitationBalance.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_04_SelectorExplorationExploitationBalance.py >}}

```

## Example Traveling Sales Person 05 Genetic Algorithm Crossover Distance

Filename: `examples/pyevolve_ex_tsp_05_ga_crossover_distance.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_05_ga_crossover_distance.py >}}

```

## Example Traveling Sales Person 05 Genetic Algorithm Crossover Distance Loop

Filename: `examples/pyevolve_ex_tsp_05_ga_crossover_distance_loop.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_05_ga_crossover_distance_loop.py >}}

```

## Example Traveling Sales Person 06 Genetic Algorithm Hybrid Selection Coordinate

Filename: `examples/pyevolve_ex_tsp_06_ga_hybrid_selection_coordinate.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_06_ga_hybrid_selection_coordinate.py >}}

```

## Example Traveling Sales Person 07 Genetic Algorithm Hybrid Selection Distance

Filename: `examples/pyevolve_ex_tsp_07_ga_hybrid_selection_distance.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_07_ga_hybrid_selection_distance.py >}}

```

## Example Traveling Sales Person 08 Genetic Algorithm Hybrid Selection Distance

Filename: `examples/pyevolve_ex_tsp_08_ga_hybrid_selection_distance.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_08_ga_hybrid_selection_distance.py >}}

```

## Example Traveling Sales Person 09 Steel Slabs


Steel slab sequencing as a TSP

The bundled steel datasets (`pyevolve/planning/data/steel/*.csv`, 800 and 2000 slabs) are converted into TSPLIB files with `pyevolve.planning.steel` and the slab order is then optimized by the GA.
Each slab is a city; the distance from slab `a` to slab `b` is the cost of processing `b` right after `a`.

Two transition costs are compared:

- `simple`: weighted width/thickness/carbon content differences (a symmetric `TSP`)
- `widening`: the same, but moving to a wider slab costs 3x as much as moving to a narrower one (an `ATSP`)

The `.tsp` files are written to `./steel_tsp` in the current working directory (the 2000-slab `ATSP` file is about 17 MB) and read back with the TSPLIB parser.
The GA minimizes the length of the closed tour, the same objective as the other TSP examples.

Filename: `examples/pyevolve_ex_tsp_09_steel_slabs.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_09_steel_slabs.py >}}

```

## Example Traveling Sales Person 10 Steel Slabs Direct


Steel slab sequencing without a TSP file

Same datasets as the previous example (`pyevolve/planning/data/steel/*.csv`), but no `.tsp` file and no distance matrix: the GA evolves a permutation of the slabs and the evaluator (`pyevolve.planning.steel.make_slab_sequence_cost`) computes the transition cost directly from the slab rows.

- the sequence is an **open path** (no cost from the last slab back to the first), as on a caster
- memory is O(n) instead of O(n²), and any `cost(from_slab, to_slab)` function can be plugged in
- only matrix-free crossovers can be used (OX, PMX, Edge, Cycle, POS, ...); the distance-aware ones (Greedy, IGX, SCX, CSOX, SRX, CSRX) need `distance_matrix_list` on the genome

Both bundled transition costs are run: `simple` (symmetric) and `widening` (moving to a wider slab costs 3x).

Filename: `examples/pyevolve_ex_tsp_10_steel_slabs_direct.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_10_steel_slabs_direct.py >}}

```

## Example Traveling Sales Person 11 Steel Orders


Steel order sequencing: evolve orders instead of slabs

In the bundled steel datasets (`pyevolve/planning/data/steel/*.csv`) every order has 10 pieces, identified by the `piece_id` prefix (`"12_118"` is a piece of order `12`).
Its pieces are identical, so they cost nothing to cast one after another and stay together in a good sequence anyway.

Instead of a permutation of 800/2000 slabs, the GA evolves a permutation of the 80/200 **orders** (`pyevolve.planning.steel.SlabOrders` groups the slabs, `make_order_sequence_cost` scores an order permutation):

- each order keeps its pieces in file order; the cost inside an order is a constant computed once
- the evaluator adds the transition cost from the last piece of an order to the first piece of the next one, which is exact even when the pieces of an order differ
- the sequence is an open path, as in the previous example, and the best order sequence is expanded back to slabs

The search space shrinks from 800! (2000!) to 80! (200!) and every evaluation is 10x cheaper, so with the same GA settings the result is far better than sequencing slabs directly.

Filename: `examples/pyevolve_ex_tsp_11_steel_orders.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_11_steel_orders.py >}}

```

## Example Traveling Sales Person 12 Steel Coffin Campaigns


Steel order sequencing with rolling campaigns and the coffin shape

Builds on the order-level example (`pyevolve_ex_tsp_11_steel_orders.py`): the GA evolves a permutation of orders, but the evaluator (`pyevolve.planning.steel.OrderCampaignModel`) walks the sequence with **state**, which a TSP edge cost cannot express:

- **campaigns**: the sequence is cut greedily into rolling campaigns (rounds between roll changes); a new campaign starts when the next order would push the campaign above `max_weight`, and every campaign costs `roll_change_cost`; there is no transition penalty across a roll change
- **coffin shape**: within a campaign the widths may rise during the warm-up, which is at most the first `warmup_length` **slabs** (default 5; `None` = unlimited) and ends early at the first narrowing step; after it the campaign is in its body and must only get narrower; each widening in the body costs `coffin_violation_penalty` on top of its width penalty
- **transition penalties** inside a campaign come from the Kosiba, Wright & Cobbs (1992) tables in `pyevolve.planning.steel`: width (looked up in both directions, the coffin rule takes care of widening), thickness and hardness

The rules are a `CampaignRules` object.
The campaign GA starts from `make_sorted_initializator`: a `SORTED_SHARE` of the individuals are sorted by carbon content (carbon contents in a random order) and descending width inside one carbon content, a coffin-friendly start; the rest are random.
For comparison, the same GA is also run on the plain order-level objective (combined penalty, no campaigns, no coffin rule) and its best sequence is scored by the campaign rules: it ignores the coffin and pays for it.
The pieces of an order are identical in the bundled data, so an order is represented by its first piece and its total weight; the model checks this.

Filename: `examples/pyevolve_ex_tsp_12_steel_coffin_campaigns.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_12_steel_coffin_campaigns.py >}}

```

## Example Traveling Sales Person 13 Steel Slab Campaigns


Steel slab sequencing with rolling campaigns, the coffin shape and a warm-up counted in slabs

Same rules as `pyevolve_ex_tsp_12_steel_coffin_campaigns.py`, but the genome is a permutation of **slabs**, so the model can score split orders (a few slabs of an order in a campaign's warm-up and the rest later, or an order spread over two campaigns), although the operators below never split one.
The evaluator is `pyevolve.planning.steel.SlabCampaignModel`:

- **campaigns**: a new campaign starts when the next slab would push the campaign above `max_weight`; every campaign costs `roll_change_cost` and there is no transition penalty across a roll change
- **coffin shape**: the first `warmup_length` slabs of a campaign may widen (the warm-up ends early at the first narrowing step); after that every widening costs `coffin_violation_penalty` on top of its width penalty
- **transition penalties** come from the Kosiba, Wright & Cobbs (1992) tables in `pyevolve.planning.steel` (width, thickness, hardness)

Operators that keep orders mostly together, so the GA does not have to rediscover them:

- `make_sorted_initializator(unit="slab")`: whole orders as blocks; a share of the individuals sorted by carbon content (carbon contents in a random order) and descending width, the rest in a random order
- `make_order_crossover`: a permutation crossover applied to the parents' order sequences; children keep every order as one block
- `make_run_mutator`: ISM, the standard insertion mutation `G1DListMutatorInsertion`, applied to the runs of one order, so it moves one order between two others and never splits an order (the mutator of example 14)

With these operators no order is ever split; up to version 0.8 the example also used `make_block_move_mutator` and the single-slab insertion mutator, which split orders.

The example compares the library's 31 permutation crossovers (`CROSSOVERS`: PMX, OX, OX2, CX, CX1, POS, MPX, ERX, EPMX, GX, IGX, SCX, CutCrossfill, OX6, HX, SRX, PropMC, TPX, CSOX, CSRX, ICX, CX2, UPMX, PPX, UPPX, PBX, DPX, GSX, UHX, EAX, GPX2 from `pyevolve.planning.PERMUTATION_CROSSOVERS`) wrapped by `make_order_crossover`; the distance-aware ones (GX, IGX, SCX, CSOX, SRX, CSRX, DPX, UHX, EAX, GPX2) get the model's order-to-order `distance_matrix` (the transition penalties plus the expected cost of a carbon change when heats are scored).
The row `none` is a baseline without recombination (the children are copies of the parents): a crossover only helps if it beats `none`.
Every crossover runs once per seed in `SEEDS` and the table shows the mean and best campaign cost.

Two GA setups (`SETUPS`) are compared:

- **sorted start**: 20% sorted individuals, the GA's default selection (linear ranking, `SelectionRank.SelectorLinearRanking`), crossover rate 0.5
- **random start**: no sorted individuals, tournament selection (pool of 3), crossover rate 0.9; worse schedules, but a setup where the crossover shapes the result, so it measures the crossovers

The runs are independent, so they run in parallel processes (`run_parallel`, `WORKERS`; `1` = one after another); every run seeds its own random numbers, so the results do not depend on the number of workers.
Shorten `CROSSOVERS`, `SEEDS`, `SETUPS` or `GENERATIONS` for a quick run, or add the 2000-slab dataset to `DATASETS`.

The pieces of an order are identical in the bundled data, so the penalties are order-to-order matrices indexed through each slab's order; the model checks this.

Filename: `examples/pyevolve_ex_tsp_13_steel_slab_campaigns.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_13_steel_slab_campaigns.py >}}

```

## Example Traveling Sales Person 14 Steel Crossover Comparison


Steel slab sequencing: compare all permutation crossovers, applied directly and wrapped by make_order_crossover

Same problem as `pyevolve_ex_tsp_13_steel_slab_campaigns.py` (a permutation of slabs scored by `SlabCampaignModel`: rolling campaigns, coffin shape, 5-slab warm-up), plus heats (200 t heats of one carbon content cut off the slab sequence by `split_into_heats`; unused tonnes are penalized and every carbon change inside a campaign costs one full heat of waste, so every crossover is scored on the same objective including heats), on **both** steel datasets.

Two text options set the problem, as space-separated ``key=value`` pairs (keys left out keep their default):

- ``--plant-rules``: ``max_weight`` (campaign tonnes, 2000), ``heat_size`` (tonnes per heat, 200), ``warmup_length`` (slabs that may widen at a campaign's start, 5; ``none`` = unlimited)
- ``--costs``: ``coffin_violation_penalty``, ``roll_change_cost``, ``heat_waste_penalty`` (defaults: the constants of `pyevolve/planning/steel/costs.py`), ``carbon_change_penalty`` (per carbon change between heats; ``none``, the default, = one full heat of waste: ``heat_size x heat_waste_penalty``) and ``thickness_down_factor`` (thinner-next penalty relative to thicker-next, ``THICKNESS_DOWN_FACTOR``)

Every CSV row records both settings, and the report shows them.
Every crossover of `pyevolve.planning.PERMUTATION_CROSSOVERS` (PMX, OX, OX2, CX, CX1, POS, MPX, ERX, EPMX, GX, IGX, SCX, CutCrossfill, OX6, HX, SRX, PropMC, TPX, CSOX, CSRX, ICX, CX2, UPMX, PPX, UPPX, PBX, DPX, GSX, UHX, EAX, GPX2) and the `none` baseline (children are copies of the parents) is run in two modes:

- **direct**: the standard TSP crossover on the slab permutation; it may split orders anywhere
- **order**: the same crossover wrapped by `make_order_crossover`, recombining the parents' order sequences; the children keep every order as one block

The heat-aware crossover `heat` runs in both modes too:

- **direct heat** (`make_heat_crossover` with the campaign tonnage): copies a run of complete heats (cut at roll changes like the evaluator) from one parent and inserts it where the carbon content matches; it splits orders
- **order heat** (`make_order_heat_crossover`): copies a run of whole carbon runs (consecutive orders of one carbon content) of one parent's order sequence and inserts it where the carbon content matches, preferring places where the width does not widen; orders stay whole

`heatIGX` is the heat crossover of the mode with the distance matrix below: in order mode `make_order_heat_crossover(..., distance_matrix=...)` copies a run of carbon runs the same way, but chains the other orders like IGX (nearest neighbour in either parent) and inserts the run where it adds the least distance, instead of keeping their sequence in the other parent; in direct mode `make_heat_crossover(..., distance_matrix=...)` does the same with slabs: it copies a run of complete heats, chains the other slabs like IGX and inserts the heats at the heat boundary where they add the least distance.

heatIGX differs from heat in two steps, the sequence of the rest (the orders or slabs not copied) and where the copied run is inserted; two more heat crossovers change one step each (the `rest_sequence` and `insertion` options of both heat crossovers), to tell which step matters:

- `heatChain`: the rest chained like IGX, as heatIGX, but the run inserted where the carbon content matches, as heat (the distances are not looked at for the insertion)
- `heatInsert`: the rest in its sequence in the other parent (`"parent"`), as heat, but the run inserted where it adds the least distance, as heatIGX

All four heat crossovers draw the same random numbers, so for the same seed they copy the same run; heatIGX, heatChain and heatInsert get the distance matrix of their mode.

The distance-aware crossovers (`DISTANCE_AWARE_CROSSOVERS`: GX, IGX, SCX, CSOX, SRX, CSRX, DPX, UHX, EAX, GPX2) get the campaign model's `distance_matrix`: its transition penalties plus the expected cost of a carbon change (`carbon_change_pair_cost`: the carbon change penalty plus half a heat of waste, 1500 with the defaults) between orders of different carbon content (``--ga carbon_aware_distances=0`` leaves the carbon penalty out, as up to version 0.8), order-to-order in order mode, slab-to-slab (looked up through each slab's order) in direct mode.
Each combination runs for every seed and every GA setup: `sorted start` (a share of sorted individuals) and `random start`.
``--ga`` sets the GA as ``key=value`` pairs: ``generations`` (1000), ``population_size`` (80), ``mutation_rate`` (0.5), ``selection`` (``tournament``, with ``tournament_pool`` 3; or ``ranking``, the GA's default linear ranking), ``crossover_rate`` (0.9), ``sorted_crossover_rate`` (``none``: the sorted start too uses ``crossover_rate``) and ``carbon_aware_distances`` (1, see above).
So the GA setups differ only in their initial population.
The v4 runs and the article-2026-12-14 runs of example 15 split them as example 13 does: the sorted start with linear ranking and crossover rate 0.5, the random start with the tournament and 0.9, which is ``--ga "selection=split sorted_crossover_rate=0.5"``; their results files are read with the ``ga`` column in these keys, and the removed key ``random_crossover_rate`` is refused.
Every run also records ``initial_cost``, the lowest cost in its initial population (for a sorted start, of its sorted sequences): the start without the GA.
The sorted start runs once per share of sorted individuals in the initial population (``--sorted-share``, default ``0.2 0.5 1``), and every share is a GA setup of its own, ``sorted start 20%``, ``sorted start 50%`` and ``sorted start 100%`` (column ``setup``; the share alone in the column ``sorted_share``, 0 for the random start).
With a share of 1 every individual starts sorted: they differ only in the order of the heat-key groups (carbon content or grade) and of ties inside a group, so the start has little diversity on purpose.
``--setup sorted`` or ``--setup random`` runs one setup only.
Up to v4 the share was the ``--ga`` key ``sorted_share`` (0.2); results files of that version are read as the setup ``sorted start 20%``, so they resume and compare with the new runs.
The mutator of every run is ISM, the standard insertion mutation `G1DListMutatorInsertion`, applied to the runs of one order by `make_run_mutator`: it moves one order (or one piece of a split order) between two others and never splits an order.
Up to version 0.8 the ``--ga`` keys ``block_move_mutator``, ``heat_mutator`` and ``insertion_mutator`` chose other mutators (`make_block_move_mutator`, `make_heat_mutator`, single-slab `G1DListMutatorInsertion`); they are gone, so results files that hold them cannot be resumed.

Some library crossovers are very slow on 800-2000 slabs (one direct IGX or SCX call on 800 slabs takes over a second), so ``--max-minutes`` can stop every run after that many minutes, if it has not reached its generations before; the default ``none`` has no time limit, so every run stops only after its generations (as in the final comparison of the article).
The table reports the generations each run reached, and the report warns about every run that did not reach its generations, so their costs are not mistaken for comparable ones.

`--crossover` (like `--dataset`) takes names or unique parts of names separated by spaces or commas, e.g. `--crossover "none PMX CSOX"`, `all` or `article` (the default): `ARTICLE_CROSSOVERS`, the no-crossover baseline, the heat crossover and the 9 crossovers of GA studies of hot rolling mills (``none heat PMX OX CutCrossfill TPX POS CX OX2 MPX EPMX``).
`--seeds` takes seeds and ranges, e.g. ``--seeds 1-10`` or ``--seeds 1 2 3`` (the default ``1-30``).
`--shard K/N` runs only the K-th of N nearly equal parts of the selected runs (every N-th run from the K-th on, so every part mixes datasets and crossovers), for parallel jobs whose results files are merged afterwards.

The full comparison takes many hours.
It is meant to run in the cloud: the GitHub Actions workflow `.github/workflows/steel-crossover-comparison.yml` splits the selected runs into one job per `--shard` (by default the article datasets, the article crossovers in both modes, seeds 1-30, no time limit, 256 jobs), and a final job merges the results files and prints the report (`--report`): a podium table with the three best crossovers and the no-crossover baselines per scenario (dataset and GA setup), one table of all results ranked within each scenario, the critical difference (CD) comparisons and, with its `pairwise` input (default `heat`), the pairwise tests; it is headed by the commit and the URL of the workflow run.

**Critical difference comparisons** (`pyevolve.cd_diagram`, Demšar 2006).
Every dataset (instance) is one problem: the GA seeds are repeated runs on the same instance, not independent problems, so the costs of the seeds of an algorithm on a dataset are first combined (``--cd-aggregate``: ``mean``, the default, or ``median``), then the algorithms are ranked by that cost within each dataset and the average ranks tested (Friedman test, Nemenyi critical difference).
The number of problems N is the number of datasets, whatever the number of seeds.
The GA setup and the mode belong to the algorithm, not to the problem: there is one comparison per GA setup and mode, whose algorithms are the crossovers (``heat``, ``PMX``, ...), and one overall comparison, whose algorithms are setup + mode + crossover (``sorted start 20%, order heat``, ...).
Each table gives N and k (the number of algorithms) and lists the average ranks with letters for the groups that are not significantly different; ``--cd-diagram FILE`` also draws every diagram (needs matplotlib; the file extension sets the format, ``cd.png`` gives ``cd_sorted_start_20pct_order.png``, ..., ``cd_overall.png``) and ``--alpha`` sets the significance level (0.05).
An algorithm missing from some dataset (e.g. a failed job) is left out of the comparison, and the report says so.

**Pairwise tests per dataset** (for a confirmation run with many seeds; `pyevolve.statistical_tests`).
``--pairwise "heat heatIGX"`` compares these crossovers (in every mode) with every other algorithm on every dataset and GA setup: the two-sided Mann-Whitney U test of their seeds' costs (exact p-values without ties up to 60 runs; with 3 seeds the smallest possible p-value is 0.1, so use many), Holm-corrected over the tests of a dataset and setup, with the Vargha-Delaney effect size A12.
The report counts per pair on how many datasets the reference is significantly better, not different or worse; ``--pairwise-csv FILE`` writes every test.

``--dataset`` takes one or more dataset names or unique parts of them (``"80 200"``), ``all`` or ``article``: the 38 generated datasets of `pyevolve.planning.steel.ARTICLE_DATASETS` (1 and 2 days x 5, 10 or continuous carbon levels x 50-400 t or 250-350 t orders x 3 seeds, and two 7-day datasets) and the two csp datasets.
Run it locally with a selection, e.g.::

    python examples/pyevolve_ex_tsp_14_steel_crossover_comparison.py --dataset 80 --mode order --crossover OX \
        --ga "generations=100" --seeds 1

Without arguments it runs the whole article comparison (105,600 runs: 40 datasets x 4 GA setups x 2 modes x 11 crossovers x 30 seeds) and prints the table at the end.

**External datasets (a side experiment).**
``--dataset torres2024`` selects the four Nucor instances A-D of Torres et al. (2024), ``torres2024_small`` their nine small instances, and ``torres2024_A`` etc. single ones (`pyevolve.planning.steel.external`).
They are not shipped: the first run downloads them from the authors' repository at the pinned commit into the cache (``$PYEVOLVE_DATA_DIR`` or ``~/.cache/pyevolve/external``) and checks every SHA-256, or ``python -m pyevolve.planning.steel download torres2024`` does it beforehand.
The coils become slabs (inches to mm, pounds to tonnes) with a ``grade`` label and no carbon content, so the campaign model uses the grade as heat key (`grade_of`; heats hold one grade, a grade change costs like a carbon change) and leaves out the hardness penalty, which is estimated from carbon; the heat crossovers and the sorted start group by the same key.
The objective is ours (one caster, Kosiba penalties, coffin, heats), not the one of Torres et al., so the costs cannot be compared with theirs.
Their results go to ``steel_crossover_comparison_torres2024.csv`` by default, every row records the source, commit and heat key in the column ``data_source``, and neither a resume nor the report mixes them with runs on the bundled datasets.
``--dataset wroks`` selects the nine WRoKS-SMC instances of Wu et al. (2026) (``wroks_roll``, ``wroks_day``, ``wroks_week_d1`` to ``wroks_week_d7``; real 2022 coils of a hot strip mill, used as an order book; reading them needs the ``external`` extra).
They have a grade and a hardness class: ``--hardness wroks`` (the default) scores the hardness class jump with the plant's own points from its downloaded ``penalty_func.xls``, ``--hardness none`` leaves the hardness out; the option is part of ``data_source``.
Their results go to ``steel_crossover_comparison_wroks2026.csv``, and the report adds the plant's own rolling sequence of every instance, scored with the same objective, as a reference.

**Results file, resuming and progress.**
Every finished run is appended at once to ``--csv`` (default ``steel_crossover_comparison.csv`` in the current directory).
Started again with the same file, the example skips the runs already in it (a run is its dataset, setup, mode, crossover and seed), so an interrupted comparison (Ctrl+C, a crash, a reboot) resumes where it stopped; the report at the end covers every run in the file.
A resume must use the same ``--plant-rules``, ``--costs``, ``--ga`` and ``--max-minutes`` as the runs in the file (otherwise the example stops), and ``--fresh`` starts over.
The report (``--report``) also stops if its files hold runs with different settings, since their costs are not comparable.
Each finished run prints a line like ``[137/1968] ... 1h12m elapsed, ~9h40m left``: the runs done out of all selected ones, and an estimate of the time left from the average time per run so far.
The ``stop_reason`` column says whether a run reached its generations (``generations``) or was stopped by ``--max-minutes`` (``time limit``); ``max_minutes`` is ``none`` without a time limit.
The report can be printed again from the file at any time, even while the runs go on, with ``--report steel_crossover_comparison.csv``.

**Coffin-shape figures.**
Every CSV row also stores the best slab order of its run (column ``sequence``).
``--coffin-dir DIR`` draws, for every dataset and GA setup, the first campaign of the best run like the classic coffin figure (slab widths in rolling order between two roll changes, the warm-up and the body bracketed as the campaign model sees them), all campaigns of that run, and one campaign (the one with the most coffin violations) of the best run of every mode + crossover (`pyevolve.planning.steel.plot`).
``--coffin-color`` sets the line color (``carbon``, the default, ``hardness``, ``thickness``, ``weight``, ``heat``, ``order``, ``phase`` or ``none``) and ``--coffin-y tonnes`` makes the row height the slab weight; heat changes, carbon changes and violations are always marked.
It works with ``--report`` too::

    python examples/pyevolve_ex_tsp_14_steel_crossover_comparison.py --report results/*.csv --coffin-dir coffins

**GA graphs with pyevolve_graph.**
``--db FILE`` records every run with ``DBAdapters.DBSQLite`` (statistics and population every ``--db-frequency`` generations, default 10) into one SQLite file, which the ``pyevolve_graph`` tool plots.
A run's identify is ``<setup>_<mode>_<crossover>@<dataset>#<seed>``, with the dataset's short name (``csp_80orders``, ``synthetic_1day_seed1``, ...), e.g. ``sorted_start_20pct_direct_heat@csp_80orders#1`` (also stored in the CSV column ``identify``); ``pyevolve_graph --cd`` so treats every dataset as one problem and averages the seeds, like the overall comparison of the report.
For example::

    python examples/pyevolve_ex_tsp_14_steel_crossover_comparison.py --dataset 80 --mode direct --crossover heat         --ga "generations=200" --seeds 1 --db steel.db
    pyevolve_graph -f steel.db -m -i sorted_start_20pct_direct_heat@csp_80orders#1 --stats-raw  # best/average/worst cost
    pyevolve_graph -f steel.db -m -i sorted_start_20pct_direct_heat@csp_80orders#1 --hm-raw     # population heat map
    pyevolve_graph -f steel.db -m --compare-raw         -i sorted_start_20pct_direct_heat@csp_80orders#1,sorted_start_20pct_order_ERX@csp_80orders#1  # compare (up to 6)
    pyevolve_graph -f steel.db -m --cd  # CD diagram

The runs write separate database files that are merged into ``FILE`` as they finish, so parallel workers never share a database; ``--merge-db TARGET SOURCE...`` merges such files (e.g. the databases of the GitHub Actions jobs).
The runs are independent, so they run in parallel processes (`--workers`, default all CPU cores; `1` = one after another); every run seeds its own random numbers, so the results do not depend on the number of workers.
The time cap is per run, so on a busy machine (more workers than free cores) runs reach fewer generations before the cap.

Every row also records the time spent in the crossover (``crossover_seconds``, ``crossover_calls``), the run's CPU time (``cpu_seconds``), the CPU model and the code version (``code_version``: version, ``git describe`` and commit); ``--timing`` reports the crossover times and ``--control heat none`` compares every crossover with these controls (Friedman test, then Holm and Bonferroni-Dunn, Demšar 2006).
The runs, the results file and the report are in `pyevolve.planning.steel.comparison`, `comparison_report` and `comparison_cli`, shared with example 15 (`pyevolve_ex_tsp_15_steel_literature_crossover_comparison.py`, all data sources in one comparison).

Filename: `examples/pyevolve_ex_tsp_14_steel_crossover_comparison.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_14_steel_crossover_comparison.py >}}

```

## Example Traveling Sales Person 15 Steel Literature Crossover Comparison


Steel slab sequencing: the literature crossovers on generated, csp and real plant data in one comparison

The same runs as `pyevolve_ex_tsp_14_steel_crossover_comparison.py` (a permutation of slabs scored by `SlabCampaignModel`: rolling campaigns, coffin shape, warm-up, heats of one carbon content or grade; ISM on the runs of one order), on a balanced set of 27 datasets from four sources, so that one critical difference comparison covers all of them:

- 12 generated datasets: one per design cell of the generator (1 and 2 days x 5, 10 or continuous carbon levels x 50-400 t or 250-350 t orders), generator seed 1 of each
- the 2 csp datasets (80 and 200 orders)
- the 4 instances A-D of Torres et al. (2024) and the 9 WRoKS-SMC instances of Wu et al. (2026), downloaded on the first run (`pyevolve.planning.steel.external`; see the page on the external steel datasets)

The crossovers are those of the article (``--crossover article-2026-12-14``, the same as ``article``): the no-crossover baseline ``none``, the heat-aware crossover ``heat`` and the 9 crossovers of GA studies of hot rolling mills (PMX, OX, CutCrossfill, TPX, POS, CX, OX2, MPX, EPMX), each applied directly and wrapped by `make_order_crossover`.
The GA setups are the random start and the sorted start with 20%, 50% and 100% sorted individuals (``--sorted-share``, one setup each), every combination with the GA seeds 1-30: 27 x 4 x 2 x 11 x 30 = 71,280 runs per heat size.
Every setup uses the same GA, tournament selection (pool 3) and crossover rate 0.9, so the setups differ only in the share of sorted individuals; ``initial_cost`` keeps each run's best start, the cost without the GA.
The runs on tag article-2026-12-14 split them instead (sorted start: linear ranking and crossover rate 0.5), ``--ga "selection=split sorted_crossover_rate=0.5"`` (see example 14).

**One heat size per run.**
``--heat-size`` sets the plant rules (`LITERATURE_PLANT_RULES`): 150 t heats in 1950 t campaigns (13 whole heats; 2000 t would end every full campaign with a partial heat), 200 t and 250 t heats in 2000 t campaigns, a 5-slab warm-up.
Every heat size has its own results file, ``steel_literature_comparison_<heat size>t.csv`` (``--csv``), and its own report: the costs of different heat sizes are not comparable.

**Mixed sources.**
The costs of datasets from different sources are on different scales, but the comparisons never compare costs across datasets: the crossovers are ranked within every dataset, so every dataset is one problem (N = 27) and the average ranks can be compared (Demšar 2006).
Every row keeps its source in the column ``data_source`` (bundled; Torres, or WRoKS with its hardness option, each with the repository commit), and the report lists the sources with their datasets.

**Results file.**
One row per run (resumable: an interrupted run continues where it stopped), with everything the statistics and figures need: the cost and its parts, the best slab order (``sequence``, for the coffin figures), the settings, ``setup`` and ``sorted_share``, and for the timing comparison ``crossover_seconds`` (time spent in the crossover calls, measured around the crossover function), ``crossover_calls``, ``cpu_seconds`` (CPU time of the run), ``cpu_model`` and ``code_version`` (package version, ``git describe`` and commit, e.g. the tag ``steel-article-v5``).
The time in the crossover is measured while other runs share the machine (``--workers``), so compare it within one machine: the report lists the CPU models and code versions of the runs.

**Report** (also ``--report FILE.csv``, from the results file alone):

- the settings, the data sources, the code versions and CPU models, runs that stopped early, the best crossovers and all results per scenario (dataset and GA setup)
- critical difference comparisons per GA setup and mode and overall (Friedman test, Nemenyi; ``--cd-diagram cd.png`` draws them)
- comparisons with a control, by default ``heat`` and ``none`` (``--control``): per GA setup and mode, every crossover against the control by ``z = (R_i - R_control) / sqrt(k (k + 1) / (6 N))``, Holm's step-down procedure over the k - 1 comparisons of each control and the Bonferroni-Dunn critical difference (Demšar 2006, Section 3.2.2); ``--control-csv FILE`` writes every test, ``--cd-diagram`` also draws them
- the time in the crossovers (by default, ``--timing``): a table of the median times, then the same CD comparisons and comparisons with the controls on ``crossover_seconds``
- ``--coffin-dir DIR``: the coffin-shape figures of the best runs

Run it locally with a selection, e.g.::

    python examples/pyevolve_ex_tsp_15_steel_literature_crossover_comparison.py --heat-size 200 --dataset "80 torres2024_A" \
        --crossover "none heat PMX" --ga "generations=50" --seeds 1-3

The full comparison runs with the GitHub Actions workflow `.github/workflows/steel-literature-comparison.yml`, one heat size per workflow run: on GitHub-hosted runners split into shards (`--shard K/N`) whose results files the report job merges, or on a self-hosted runner in one job, its results file kept on the runner so that a stopped run resumes.
Every other option is that of example 14 (``--help``).

Filename: `examples/pyevolve_ex_tsp_15_steel_literature_crossover_comparison.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_15_steel_literature_crossover_comparison.py >}}

```

## Example Traveling Sales Person 16 Crossover Benchmark


TSP crossover benchmark with a fixed protocol, for results that can go into a paper.

Every crossover runs on every instance with every seed under one GA budget; the tour lengths are TSPLIB lengths, so the gaps compare with the published optima.
The default protocol: all 31 permutation crossovers of the package (the 11 ``run_tsp`` ones plus CX1, CutCrossfill, OX6, HX, SRX, PropMC, TPX, CSOX, CSRX, ICX, CX2, UPMX, PPX, UPPX, PBX, DPX, GSX, UHX, EAX and GPX2) on ten TSPLIB instances of 26-105 cities, seeds 1-10, 1000 generations of 100 tours, with tournament selection and swap mutation (3100 runs, about 5 CPU-hours: roughly 40-45 minutes on 8 cores).

Runs are appended to ``<results-dir>/runs.csv`` as they finish and a rerun skips the finished ones, so an interrupted benchmark resumes where it stopped.
At the end ``report.md``, ``table.tex`` (booktabs) and the critical difference diagram ``cd_diagram.pdf`` / ``.png`` are written (Friedman test and Nemenyi post-hoc test over the instances, Demšar 2006).

Usage::

    python examples/pyevolve_ex_tsp_16_crossover_benchmark.py                    # the full protocol
    python examples/pyevolve_ex_tsp_16_crossover_benchmark.py --quick            # a two-minute smoke run
    python examples/pyevolve_ex_tsp_16_crossover_benchmark.py --crossovers OX ERX IGX --workers 4
    python examples/pyevolve_ex_tsp_16_crossover_benchmark.py --report-only      # rewrite the report

Filename: `examples/pyevolve_ex_tsp_16_crossover_benchmark.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_16_crossover_benchmark.py >}}

```

## Example Traveling Sales Person 17 No Improvement Criteria


Stop the GA when the best tour no longer improves: `GSimpleGA.NoImprovementCriteria` on berlin52.

The criterion stops a run when its best raw score has not improved for *noimprovement_generations* generations, here called the patience; `setGenerations` remains the upper limit::

    ga.setGenerations(1200)
    ga.setParams(noimprovement_generations=100)
    ga.terminationCriteria.set(GSimpleGA.NoImprovementCriteria)

The example solves the TSPLIB instance berlin52 (optimum 7542) with 100 tours, at most 1200 generations, several patiences and two selectors.
All runs of a selector use the same seed, so a stopped run is the beginning of the full run, and the last column shows what the full run still finds after the stop::

    selector    patience  stopped at  last improvement  tour length  full run finds
    ranking           50         314               264        16711    17.2% shorter
    ranking          100         364               264        16711    17.2% shorter
    ranking          200        1200              1116        13837     0.0% shorter
    ranking          300        1200              1116        13837     0.0% shorter
    ranking         none        1200              1116        13837     0.0% shorter
    tournament        50         509               459         8539     1.3% shorter
    tournament       100         559               459         8539     1.3% shorter
    tournament       200         845               645         8442     0.2% shorter
    tournament       300        1187               887         8425     0.0% shorter
    tournament      none        1200               887         8425     0.0% shorter

**Advice: choose the patience carefully.**
With linear ranking (the default selector) and a patience of 100, the rule stopped as intended, but the longer run still found a tour about 17% shorter.
Even 100 generations without improvement did not mean the search was finished.

- The loss depends on the seed and on the GA: over the seeds 1-10 with a patience of 100, the full run found tours 0.6% to 18.3% shorter with linear ranking (10.9% on average), but only 0% to 3.9% shorter with the tournament (0.6% on average).
- Test a few patiences, e.g. 100, 200 and 300, with several seeds on your own problem, and compare them with full runs before you fix one.
- A GA that is still improving at the generation limit, like the one with linear ranking here, needs more generations or a stronger selection, not an earlier stop.
- A stop does not mean that the optimum was found: the best tour of the table is still 12% longer than the optimum.

Filename: `examples/pyevolve_ex_tsp_17_no_improvement_criteria.py`

```python

{{< include ../../examples/pyevolve_ex_tsp_17_no_improvement_criteria.py >}}

```
