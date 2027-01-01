"""Hybrid selection for the travelling salesman problem, with the coordinates of the cities.

This is the program of lesson 13.9 for eil51 (51 cities, optimum 426).
It also gives the coordinates to the GA, so with `save_images=True` it can draw the best tours.

**What to look for.**

- It runs 31 crossovers with 30 seeds each, and writes one file per run into the folder `experiments`.
- Every line of a file is the best length of one generation.
- `GENERATION_COUNT` is only 3, so that you can try the program in a few seconds.
  For a real experiment, use about 1000.
"""
from pyevolve.planning import (
    crossover_methods,
    PERMUTATION_CROSSOVERS,
    get_distance_matrixes_from_tsp_problem,
    load_tsp_problem,
)
from pyevolve.planning.selector_helper import run_experiment_series, run_selector_ga


GENERATION_COUNT = 3
STRATEGY = "deterministic"


def main_run(crossover_operator_func, problemname, log_file):
    problem = load_tsp_problem(problemname)
    coordinates = [tuple(problem.node_coords[index]) for index in problem.get_nodes()]  # for the tour images
    # TSPLIB distances (EUC_2D rounded to the nearest integer), so tour lengths compare with the published optima
    distance_matrix, distance_matrix_list = get_distance_matrixes_from_tsp_problem(problemname)
    run_selector_ga(
        crossover_operator_func,
        distance_matrix,
        len(coordinates),
        log_file,
        STRATEGY,
        generation_count=GENERATION_COUNT,
        coordinates=coordinates,
        save_images=False,
        distance_matrix_list=distance_matrix_list,
    )


if __name__ == "__main__":
    run_experiment_series(main_run, crossover_methods, PERMUTATION_CROSSOVERS, "eil51", STRATEGY)
