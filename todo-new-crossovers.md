# New crossovers to-do

Permutation crossovers from the literature that Pyevolve3 does not implement yet.
For each one, follow the usual process: get the original paper (ask for the PDF if it cannot be downloaded), implement it as the paper describes, add it to `CROSSOVERS` in `pyevolve/planning/tsp_helper.py` (and to `DISTANCE_AWARE_CROSSOVERS` if it needs distances), to the golden file, to `PERMUTATION_CROSSOVERS` in `tests/test_permutation_invariants.py`, add a page `docs/source/crossovers/<name>.qmd` and literature tests for the paper's worked examples.

## From Ismkhan and Zamanifar (2013)

Ismkhan and Zamanifar, "Study of Some Recent Crossovers Effects on Speed and Accuracy of Genetic Algorithm, Using Symmetric Travelling Salesman Problem", *International Journal of Computer Applications* 80(6), 1-6, 2013 ([arXiv:1504.02590](https://arxiv.org/abs/1504.02590), `recentcrossovers` in `docs/source/references.bib`) compares nine crossovers on eil51, eil76 and kroA100.
PMX, EPMX and VGX (`GX` with `gx_very_greedy`) are implemented; these are not.

### Suggested first

- **DPX (distance preserving crossover)**, Freisleben and Merz, "A Genetic Local Search Algorithm for Solving Symmetric and Asymmetric Traveling Salesman Problems", IEEE ICEC 1996, pp. 616-621, and "New Genetic Local Search Operators for the Traveling Salesman Problem", PPSN IV, 1996, pp. 890-900.
  It keeps the edges both parents share and reconnects the fragments greedily; in the original, edges that are in only one parent are forbidden, so the child is as far from each parent as the parents are from each other.
  It was designed for a GA with local search (the paper's runs use 2-opt/3-opt after every crossover).
  Needs distances.
  The most distinctive addition: nothing in Pyevolve3 works like it.
- **GSX-2 (improved greedy subtour crossover)**, the GSX family of Takeda, Yamada, Sugawara, Yoshihara and Abe (GSX-0, GSX-1, GSX-2; the paper's references [6]-[9]).
  Non-heuristic, no distances: from a random city it grows a sub-tour to the right in one parent and to the left in the other until it meets a city already in the child; GSX-0 fills the rest randomly, GSX-1 in the order of a parent (which can give repeated tours), and GSX-2 chooses the direction by looking at the neighbours of the first city.
  It was the fastest crossover in the paper's runs after DPX.
  The original GSX-2 paper is needed for the details of filling the remaining cities.

### Other versions of GX

The "Other versions" table of `docs/source/crossovers/gx.qmd` lists them as not implemented.
All look at the four neighbours of the current city (both neighbours in both parents) and differ in what happens when the nearest, or all four, are already in the child; they would be options of `GX`, like `gx_very_greedy`, not new crossovers.

- **GX [2]**, Grefenstette, Gopal, Rosmaita and Van Gucht 1985 as this paper reads it: the nearest of the four neighbours; if it is already placed, a random unvisited city.
  Very poor in the paper's runs (68 % to 121 % above the optimum).
- **GX [3][4]**, Liepins, Hilliard, Palmer and Morrow 1987; Suh and Van Gucht 1987: the four neighbours, nearest first; all four placed: a random unvisited city.
- **GX [5]**, Jog, Suh and Van Gucht 1989: as [3][4], but all four placed: the nearest of 20 random unvisited cities.
  Among the best in the paper's runs.

### UHX (unnamed heuristic crossover)

Vahdati, Yaghoubi, Poostchi and Naghibi, "A New Approach to Solve Traveling Salesman Problem Using Genetic Algorithm Based on Heuristic Crossover and Mutation Operator", SoCPaR 2009, pp. 112-116 (named UHX by Ismkhan and Zamanifar).
It looks like four-neighbour GX but is not: it keeps four pointers (left and right in each parent), takes the nearest unplaced pointed city, and only the pointer whose city was taken moves on in its direction.
Ismkhan and Zamanifar only summarize it; read Vahdati et al. before implementing.
