# SRX: sub-tour recombination

Part of [Permutation crossovers](../permutation_crossovers.qmd), edge-based family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"SRX"` |
| function | `G1DListCrossoverSRX` |
| what a child keeps | short sub-tours of both parents, joined |
| random draws | random choices |
| needs distances | no |
| time per call (two 3500-city parents) | 141 ms |

## How it works

SRX cuts both parents into short sub-tours of `int(sqrt(n))` cities (2 for 8 cities) and joins them.
It alternates between the parents: from a random place in what is left of mom it takes up to that many cities, then the same from dad, and every used city is removed from both parents, until no city is left.
Because a taken city is removed from the list being walked, the next city taken is the one after its neighbour: a sub-tour is every second remaining city (with mom `1 2 3 4 5 6 7 8` and start 0, the first sub-tour is `1 3`), not a run of consecutive cities.
The sub-tours are then joined one by one: starting with the first, it attaches the sub-tour whose end city is "nearest" to an end of the joined tour, reversing it if needed.

## Example

The example crosses the two parents of the [running example](../permutation_crossovers.qmd#the-running-example):

| | tour | length |
|---|---|---:|
| mom | `1 2 3 4 5 6 7 8` | 176 |
| dad | `3 7 5 1 6 8 2 4` | 274 |

Positions are counted from 0, and a cut point `c` lies before position `c`.
Where the crossover draws random numbers, the example fixes them.

With `random.seed(1)`:

| | tour | length |
|---|---|---:|
| sister | `8 7 6 1 2 3 5 4` | 211 |
| brother | `8 7 5 4 3 2 6 1` | 232 |

"Nearest" compares the city **numbers** (`abs(a - b)`), not the distances, so the joining step only makes geometric sense when nearby cities have close numbers.
In the steel slab data the slabs of one order have consecutive numbers, so there it tends to join slabs of the same order.
Since its sub-tours skip cities and are joined by number, SRX keeps few of the parents' edges.
SRX is also the slowest crossover here (141 ms per call on 3500 cities): removing cities from lists and searching all sub-tours for the nearest takes time proportional to n squared.

## Reference

[Artificial Life and Robotics, 2010](https://link.springer.com/article/10.1007/s10015-010-0866-8).
