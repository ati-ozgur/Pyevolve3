# PropMC

Part of [Permutation crossovers](../permutation_crossovers.qmd), combined family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"PropMC"` |
| function | `G1DListCrossoverPropMC` |
| what a child keeps | sister from PMX, brother from OX |
| random draws | 4 cut points |
| needs distances | no |
| time per call (two 3500-city parents) | 3.3 ms |

## How it works

PropMC calls PMX and OX on the same parents (each draws its own cut points) and returns PMX's sister and OX's brother.

## Example

The example crosses the two parents of the [running example](../permutation_crossovers.qmd#the-running-example):

| | tour | length |
|---|---|---:|
| mom | `1 2 3 4 5 6 7 8` | 176 |
| dad | `3 7 5 1 6 8 2 4` | 274 |

Positions are counted from 0, and a cut point `c` lies before position `c`.
Where the crossover draws random numbers, the example fixes them.

With cut points 3 and 6 for both:

| | tour | length |
|---|---|---:|
| sister (PMX) | `3 7 8 4 5 6 2 1` | 237 |
| brother (OX) | `7 1 8 4 5 6 2 3` | 226 |

## Reference

[Novel crossover operator for genetic algorithm for permutation problems](https://citeseerx.ist.psu.edu/document?repid=rep1&type=pdf&doi=a3cba4955512230e4a8314d4bbd8b3aa5bf85b53).
