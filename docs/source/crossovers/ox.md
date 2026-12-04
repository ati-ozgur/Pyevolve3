# OX: order crossover

Part of [Permutation crossovers](../permutation_crossovers.qmd), segment-based family.

| | |
|---|---|
| name in `pyevolve.planning.CROSSOVERS` | `"OX"` |
| function | `G1DListCrossoverOX` |
| what a child keeps | a segment of one parent in place, the rest in the other's cyclic order |
| random draws | 2 cut points |
| needs distances | no |
| time per call (two 3500-city parents) | 1.3 ms |

## How it works

A child keeps a segment of one parent in place and takes the other cities in the cyclic order of the other parent:

1. Two different cut points are drawn from 1 to n - 1 and sorted, `c1 < c2`; the segment is positions `c1..c2-1`.
2. The sister gets **dad's** segment at the same positions.
3. Mom is read starting at position `c2` and wrapping around to the start; the cities already in the segment are skipped.
4. The cities read in step 3 fill the free positions of the sister in the same way: from position `c2` to the end, then from the start.

The brother is made the same way with the parents swapped: mom's segment, the rest in dad's cyclic order.
Most descriptions give the first child the segment of the first parent; here it is the other way round, so the pair of children is the same but the names are swapped.

Because the cut points are drawn from 1 to n - 1, the segment never contains the first or the last position, and it is 1 to n - 2 cities long.

```{mermaid}
flowchart LR
  D["dad: 3 7 5 | 1 6 8 | 2 4"] -->|"copy the segment, same positions"| P["sister: _ _ _ | 1 6 8 | _ _"]
  M["mom from position 6, wrapping:<br>7 8 1 2 3 4 5 6"] -->|"skip 1 6 8"| R["7 2 3 4 5"]
  R -->|"fill from position 6, wrapping"| S["sister: 3 4 5 | 1 6 8 | 7 2"]
  P --> S
```

## Example

The example crosses the two parents of the [running example](../permutation_crossovers.qmd#the-running-example):

| | tour | length |
|---|---|---:|
| mom | `1 2 3 4 5 6 7 8` | 176 |
| dad | `3 7 5 1 6 8 2 4` | 274 |

Positions are counted from 0, and a cut point `c` lies before position `c`.
With cut points 3 and 6, the segment is positions 3, 4 and 5.
In the table, [blue]{.seg} cities come from the segment and [orange]{.fill} cities from the other parent; the last row gives the order in which the free positions are filled.

| position | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| dad | 3 | 7 | 5 | [1]{.seg} | [6]{.seg} | [8]{.seg} | 2 | 4 |
| mom | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| sister | [3]{.fill} | [4]{.fill} | [5]{.fill} | [1]{.seg} | [6]{.seg} | [8]{.seg} | [7]{.fill} | [2]{.fill} |
| filled as | 3rd | 4th | 5th | | | | 1st | 2nd |

Mom read from position 6 and wrapping around is `7 8 1 2 3 4 5 6`; without 1, 6 and 8 it is `7 2 3 4 5`, which fills positions 6, 7, 0, 1 and 2.

| | tour | length |
|---|---|---:|
| sister | `3 4 5 [1 6 8] 7 2` | 227 |
| brother | `7 1 8 [4 5 6] 2 3` | 226 |

## What it is good for

The segment keeps its edges (which city follows which), and the other cities keep the cyclic order of the other parent, so most of its edges survive as well, whether the edges are undirected (TSP) or directed (asymmetric TSP).
In the landscape analysis of Cicirello (2023), OX was one of three of the 13 crossovers that beat mutation alone on undirected edges, and the only one that clearly beat it on directed edges.
It is poor at passing on absolute positions, and the wrap-around reverses the precedence (which city comes first) of many pairs of cities, so it suits problems where a city's neighbours matter more than its place in the list.
On a 30-city TSP, Starkweather et al. (1991) found the optimum in 25 of 30 runs with OX against 1 of 30 with PMX.

## Other versions

Tutorials and libraries describe slightly different operators under the name OX, and they give different children for the same cut points:

| version | other parent read | free positions filled | in Pyevolve3 |
|---|---|---|---|
| Starkweather et al. (1991), Apache Commons Math `OrderedCrossover` | from the second cut point, wrapping | from the second cut point, wrapping | **OX** (this page) |
| Cicirello (2023) | from the start | from the second cut point, wrapping | none |
| Gen and Cheng; Wikipedia "OX1"; NWOX of Cicirello (2006) | from the start | left to right, around the segment | [OX6](ox6.md) |
| Davis (1985), the original | from the start | after a single cut point, the start of the parent kept | [CutCrossfill](cutcrossfill.md) |

For example, with parents `0 1 2 3 4 5 6 7` and `1 2 0 5 6 7 4 3` and the segment at positions 2 to 4, Cicirello's child keeping `0 5 6` is `4 7 0 5 6 1 2 3`, while this OX gives `3 4 0 5 6 7 1 2`.
Wikipedia's "OX1" also allows more than one segment.

The code reproduces the order crossover example of Starkweather et al. (1991, figure 2: `f g a j h d i b c e`) and the first child of the Apache Commons Math example.

## References

- T. Starkweather, S. McDaniel, K. Mathias, D. Whitley, C. Whitley, "A comparison of genetic sequencing operators", ICGA 1991, pages 69-76, [PDF](https://mat.uab.cat/~alseda/MasterOpt/A_Comparison_of_Genetic_Sequencing_Operators.pdf).
  The definition followed here, with a worked example; it credits Davis (1985) and Oliver et al. (1987).
- L. Davis, "Applying adaptive algorithms to epistatic domains", IJCAI 1985, pages 162-164, [PDF](https://www.ijcai.org/Proceedings/85-1/Papers/029.pdf).
  The origin of the order crossover, there called MODIFIED-CROSSOVER and used for bin packing and graph coloring: it has a single cut point, which is [CutCrossfill](cutcrossfill.md), not the two-point version above.
- I. M. Oliver, D. J. Smith, J. R. C. Holland, "A study of permutation crossover operators on the traveling salesman problem", ICGA 1987, pages 224-230.
- V. A. Cicirello, "A survey and analysis of evolutionary operators for permutations", ECTA 2023, pages 288-299, [arXiv 2311.14595](https://arxiv.org/abs/2311.14595).
  Compares the crossovers on landscapes where positions, edges or precedences matter.
