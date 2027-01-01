"""A selector that balances exploration and exploitation, with every permutation crossover.

**The idea.**
Most selectors have one fixed pressure.
`SelectorExplorationExploitationBalance` splits the population into two groups, and chooses from both of them with two weights that change during the run.
This is *control* in the words of lesson 10.4.

The program runs it with all 31 permutation crossovers on fri26, an instance with 26 cities and the optimum 937.

**What to look for.**

- Every run adds a line to `experiments/results.csv`, with the crossover and the length of the best tour.
- This is one run per crossover, so it shows how to use the selector and not which crossover is the best one (lesson 10.1).
"""  # noqa: E501
from pyevolve.planning import PERMUTATION_CROSSOVERS, run_tsp
from pyevolve.selections import SelectionRank

if __name__ == "__main__":
    for crossover_name in PERMUTATION_CROSSOVERS:
        run_tsp(
            problem_name="fri26",
            crossover_method=crossover_name,
            selection_method=SelectionRank.SelectorExplorationExploitationBalance,
        )
