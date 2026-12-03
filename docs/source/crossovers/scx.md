# SCX: sequential constructive crossover

Part of [Permutation crossovers](../permutation_crossovers.qmd), distance-aware greedy family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"SCX"` |
| function | `G1DListCrossoverSequentialConstructive` |
| what a child keeps | the cheaper of the parents' next unvisited cities |
| random draws | none |
| needs distances | yes |
| time per call (two 3500-city parents) | 86 ms |

## How it works

The sister starts at mom's first city, the brother at dad's first city.
For the current city SCX takes, in each parent, the "legitimate" next city: the first unvisited city after the current one in that parent's list, or, if there is none, the first unvisited city from the start of the list.
It goes to the cheaper of the two.
SCX draws no random numbers.

## Example

The example crosses the two parents of the [running example](../permutation_crossovers.qmd#the-running-example):

| | tour | length |
|---|---|---:|
| mom | `1 2 3 4 5 6 7 8` | 176 |
| dad | `3 7 5 1 6 8 2 4` | 274 |

Positions are counted from 0, and a cut point `c` lies before position `c`.
Where the crossover draws random numbers, the example fixes them.

| | tour | length |
|---|---|---:|
| sister | `1 2 3 4 5 6 8 7` | 168 |
| brother | `3 4 5 6 8 2 7 1` | 195 |

## Reference

Z. H. Ahmed, "Genetic algorithm for the traveling salesman problem using sequential constructive crossover operator", International Journal of Biometrics & Bioinformatics 3(6), 2010, [IJBB-41](https://www.cscjournals.org/manuscript/Journals/IJBB/Volume3/Issue6/IJBB-41.pdf).
