# GX: greedy crossover

Part of [Permutation crossovers](../permutation_crossovers.qmd), distance-aware greedy family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"GX"` |
| function | `G1DListCrossoverGreedy` |
| what a child keeps | the shorter of the parents' next edges |
| random draws | 1 start |
| needs distances | yes |
| time per call (two 3500-city parents) | 23 ms |

## How it works

A start position is drawn; the sister starts at mom's city there.
From the current city, GX looks at the city that follows it in mom and the one that follows it in dad, and takes the one with the shorter edge, or the other one if that city is already in the child.
If both are already in the child, it steps forward along mom one city at a time and compares the cities that follow that city in mom and in dad, until one of them is still free.
The brother is built the same way on both parents read backwards.

## Example

The example crosses the two parents of the [running example](../permutation_crossovers.qmd#the-running-example):

| | tour | length |
|---|---|---:|
| mom | `1 2 3 4 5 6 7 8` | 176 |
| dad | `3 7 5 1 6 8 2 4` | 274 |

Positions are counted from 0, and a cut point `c` lies before position `c`.
Where the crossover draws random numbers, the example fixes them.

With start position 0:

| | tour | length |
|---|---|---:|
| sister | `1 2 3 4 5 6 8 7` | 168 |
| brother | `8 7 6 5 4 3 2 1` | 176 |

The sister is the shortest tour of these cities.

## Reference

J. Grefenstette et al., "Genetic algorithms for the traveling salesman problem", ICGA 1985; see also [Greedy crossover](https://polen.itu.edu.tr/bitstream/11527/413/1/13612.pdf) and [arXiv 1209.5339](https://arxiv.org/ftp/arxiv/papers/1209/1209.5339.pdf).
