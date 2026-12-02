from pyevolve.planning import crossover_methods, dict_crossoever_operators, get_distance_matrixes_from_tsp_problem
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
    run_experiment_series(main_run, crossover_methods, dict_crossoever_operators, "br17", STRATEGY)
