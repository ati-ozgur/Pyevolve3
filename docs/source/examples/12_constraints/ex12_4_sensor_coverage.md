---
title: "12.4: Sensor coverage"
order: 4
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex12_4_sensor_coverage.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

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

The docs page [Sensor placement on a 2D map](/sensor_coverage.qmd) runs the quick version when the docs are built and shows its tables, map and diagram.

Filename: `examples/pyevolve_ex12_4_sensor_coverage.py`

```python
{{< include ../../../../examples/pyevolve_ex12_4_sensor_coverage.py >}}
```
