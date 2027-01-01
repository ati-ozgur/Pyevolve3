"""Hybrid selection: a GA that changes its selector during the run.

**The idea.**
Different selectors are good at different times of a run.
So this GA has several selectors, and a *controller* chooses one of them in every generation.
The controller calculates a number between 0 and 1: below 0.7 it uses the balance selector of lesson 13.6, below 0.8 a tournament, and above that a selection by rank.

`STRATEGY` says how the number is calculated:

- `deterministic`: it grows with the time, as in this example
- `entropy` and `fuzzy`: it depends on the diversity of the population
- `adaptive`, `qlearning` and `bandit`: it depends on the success of the last generations
- `selfadaptive`: it is the average of a number that every individual carries

In lesson 10.4, the first one is the simple schedule, and the others are adaptive or self-adaptive control.

**What to look for.**

- The instance is br17, with 17 cities and the optimum 39.
  The way from A to B can be longer than the way back, so it gives only distances and no map.
- The program runs 31 crossovers with 30 seeds each, and writes one file per run into the folder `experiments`.
- `GENERATION_COUNT` is only 3, so that you can try the program in a few seconds.
  For a real experiment, use about 1000.
"""  # noqa: E501
from pyevolve.planning import crossover_methods, PERMUTATION_CROSSOVERS, get_distance_matrixes_from_tsp_problem
from pyevolve.planning.selector_helper import run_experiment_series, run_selector_ga


GENERATION_COUNT = 3
STRATEGY = "deterministic"


def main_run(crossover_operator_func, problemname, log_file):
    # TSPLIB distances indexed 0..n-1, whether the instance numbers its nodes from 0 (br17) or from 1 (eil51)
    distance_matrix, distance_matrix_list = get_distance_matrixes_from_tsp_problem(problemname)
    city_count = len(distance_matrix_list)
    run_selector_ga(
        crossover_operator_func,
        distance_matrix,
        city_count,
        log_file,
        STRATEGY,
        generation_count=GENERATION_COUNT,
        distance_matrix_list=distance_matrix_list,
    )


if __name__ == "__main__":
    run_experiment_series(main_run, crossover_methods, PERMUTATION_CROSSOVERS, "br17", STRATEGY)
