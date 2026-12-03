# ERX: edge recombination

Part of [Permutation crossovers](../permutation_crossovers.qmd), edge-based family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"ERX"` |
| function | `G1DListCrossoverEdge` |
| what a child keeps | the parents' edges (which city follows which) |
| random draws | random choices |
| needs distances | no |
| time per call (two 3500-city parents) | 30 ms |

## How it works

ERX builds a child city by city from the parents' edges (which city is next to which).
It starts at a random city.
The next city is chosen at random among the unvisited cities that are next to the current one in **both** parents; if there is none, among those next to it in either parent; if there is none either, among all unvisited cities.
Both children are built the same way, each with its own random choices.

## Example

The example crosses the two parents of the [running example](../permutation_crossovers.qmd#the-running-example):

| | tour | length |
|---|---|---:|
| mom | `1 2 3 4 5 6 7 8` | 176 |
| dad | `3 7 5 1 6 8 2 4` | 274 |

Positions are counted from 0, and a cut point `c` lies before position `c`.
Where the crossover draws random numbers, the example fixes them.

With `random.seed(2)`:

| | tour | length |
|---|---|---:|
| sister | `1 2 3 7 8 6 5 4` | 225 |
| brother | `4 5 6 8 2 3 7 1` | 225 |

The edge table comes from `Util.G1DListGetEdges`, which keeps only one neighbour of each city instead of two (it drops the first edge it sees for each city).
ERX therefore sees about half of each parent's edges, unlike the textbook version.
A city numbered 0 is treated as "no city": when an edge leads to it, ERX jumps to a random unvisited city instead (possibly 0 itself), so an edge to city 0 is followed only by chance (the TSP examples number their cities from 0).

## Reference

D. Whitley, T. Starkweather, D. Fuquay, "Scheduling problems and traveling salesmen: the genetic edge recombination operator", ICGA 1989.
