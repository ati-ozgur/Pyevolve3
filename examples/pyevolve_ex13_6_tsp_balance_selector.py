"""A selector that balances exploration and exploitation, with every permutation crossover.

**The idea.**
Most selectors have one fixed pressure.
`SelectorExplorationExploitationBalance` (EEBS) changes its pressure during the run.
It sorts the population and cuts it into two lists: the best individuals are the *exploitation* list, and the others are the *exploration* list.
Two weights, 0.2 and 0.8 at the start, decide where to cut and from which list the next parent comes:

- The first list has the share of the exploitation weight, so 20% of the population at the start.
- The larger weight chooses the list, and the parent is a random individual of this list.
- Then the larger weight shrinks by 10%, and the smaller one grows by 10%.

This is *control* in the words of lesson 10.4.

The program runs it with all 31 permutation crossovers on fri26, an instance with 26 cities and the optimum 937.

**What to look for.**

- The program first prints the two weights.
  The first 7 parents come from the exploration list, and after that the two lists take turns.
- A weight that grows by 10% and then shrinks by 10% keeps only 99% of its value, so both weights become smaller and smaller.
  After 300 selections, which are less than 4 generations with 80 individuals, both are near 0.1.
  So the exploitation list is then only about the best tenth of the population, and every second parent comes from it: this is a high pressure.
- Every run adds a line to `experiments/results.csv`, with the crossover and the length of the best tour.
- This is one run per crossover, so it shows how to use the selector and not which crossover is the best one (lesson 10.1).

**Pyevolve and the article.**
The selector is Algorithm 1 of Dalkılıç, Özgür and Erdem (2025), [Balancing exploration and exploitation in genetic algorithm optimization: a novel selection operator](https://doi.org/10.1007/s12065-025-01028-8).
The article also says that the two weights always add up to 1, and its Figure 5a shows them near 0.5.
That is true for their shares, but not for the weights in the algorithm, which this program prints.
"""  # noqa: E501
from pyevolve.planning import PERMUTATION_CROSSOVERS, run_tsp
from pyevolve.selections import SelectionRank


def weights_after(selections):
    """The exploitation and the exploration weight after this number of selections"""
    weights = SelectionRank.EEBS_EXPLOITATION_WEIGHT, SelectionRank.EEBS_EXPLORATION_WEIGHT
    for _ in range(selections):
        weights = SelectionRank.eebs_next_weights(*weights)
    return weights


def print_weights():
    print("selections  exploitation  exploration  next parent from")
    for selections in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 100, 300, 301):
        exploitation, exploration = weights_after(selections)
        source = "exploration list" if exploitation < exploration else "exploitation list"
        print(f"{selections:10d}  {exploitation:12.3f}  {exploration:11.3f}  {source}")


if __name__ == "__main__":
    print_weights()
    for crossover_name in PERMUTATION_CROSSOVERS:
        run_tsp(
            problem_name="fri26",
            crossover_method=crossover_name,
            selection_method=SelectionRank.SelectorExplorationExploitationBalance,
        )
