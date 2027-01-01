"""Run every permutation crossover on one TSPLIB instance, with one or many seeds.

One run of a GA says little, because the next seed can give another winner.
Every run is added to `experiments/results.csv`, which `pyevolve_graph --cd` can read to compare the crossovers.

The default is a short run, one seed on gr21 (optimum 2707); for a comparison use many seeds::

    python examples/pyevolve_ex_tsp_05_crossovers_many_seeds.py
    python examples/pyevolve_ex_tsp_05_crossovers_many_seeds.py --problem fri26 --seeds 31
"""
import argparse

from pyevolve.planning import crossover_methods, run_tsp

FIRST_SEED = 1000

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Every permutation crossover on one TSPLIB instance")
    parser.add_argument("--problem", default="gr21", help="a bundled TSPLIB instance (default: gr21)")
    parser.add_argument("--seeds", type=int, default=1, help="number of seeds per crossover (default: 1)")
    args = parser.parse_args()

    for crossover_name in crossover_methods:
        for random_seed in range(FIRST_SEED, FIRST_SEED + args.seeds):
            run_tsp(problem_name=args.problem, crossover_method=crossover_name, random_seed=random_seed)
