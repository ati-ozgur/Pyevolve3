# CX: cycle crossover

Part of [Permutation crossovers](../permutation_crossovers.qmd), position-based family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"CX"` |
| function | `G1DListCrossoverCycle` |
| what a child keeps | every city at a position it has in one of the parents |
| random draws | none |
| needs distances | no |
| time per call (two 3500-city parents) | 3.3 ms |

## How it works

CX follows cycles between the parents: start at the first free position, take mom's city there, look up dad's city at that position, go to where mom has that city, and repeat until the cycle closes.
The cities of the first cycle come from mom, of the second from dad, of the third from mom, and so on.
CX draws no random numbers.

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
| sister | `1 7 3 4 5 6 2 8` | 214 |
| brother | `3 2 5 1 6 8 7 4` | 269 |

The first cycle visits positions 0, 2, 4, 5, 7 and 3 (cities 1, 3, 5, 6, 8, 4 from mom); the second takes positions 1 and 6 from dad (cities 7 and 2).
Every city of a child is at a position it has in one of the parents.
When the parents are very different, the first cycle may cover almost the whole tour and the child is almost a copy of mom.

## Reference

I. M. Oliver, D. J. Smith, J. R. C. Holland, "A study of permutation crossover operators on the traveling salesman problem", ICGA 1987.
