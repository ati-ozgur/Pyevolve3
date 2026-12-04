# IGX: improved greedy crossover

Part of [Permutation crossovers](../permutation_crossovers.qmd), distance-aware greedy family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"IGX"` |
| function | `G1DListCrossoverIGX` |
| what a child keeps | the nearest neighbour among the parents' neighbours |
| random draws | 1 start |
| needs distances | yes |
| time per call (two 3500-city parents) | 13 ms |

## How it works

The sister starts at a random city (`random.choice`), the brother at another random city.
At each step IGX looks at the four neighbours of the current city in both parents, the previous and the next city in dad and in mom, taking the tours as circles from which the visited cities have been removed, and goes to the nearest one (on a tie the first of dad's previous, dad's next, mom's previous, mom's next).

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
| sister | `1 2 8 7 6 5 4 3` | 187 |
| brother | `7 8 2 1 6 5 4 3` | 206 |

## References

The improved greedy crossover was proposed by @ismkhan2012.

::: {#refs}
:::
