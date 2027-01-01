"""The selector `SelectionRank.SelectorExplorationExploitationBalance` with every permutation crossover on the TSPLIB instance fri26 (optimum 937)."""  # noqa: E501
from pyevolve.planning import PERMUTATION_CROSSOVERS, run_tsp
from pyevolve.selections import SelectionRank

if __name__ == "__main__":
    for crossover_name in PERMUTATION_CROSSOVERS:
        run_tsp(
            problem_name="fri26",
            crossover_method=crossover_name,
            selection_method=SelectionRank.SelectorExplorationExploitationBalance,
        )
