"""Vehicle routing (CVRP): several vans bring goods from one depot to all customers.

**One gene means:** the customer who comes next.

**The idea.**
Every customer orders some goods, and every van has a limit (its *capacity*).
The genome is one long tour through all customers.
The fitness function cuts it into routes: when the goods of the next customer do not fit any more, the van goes back to the depot, and a new route starts.
So this is a *decoder* (lesson 12.2), and no genome can overload a van.

The program uses the hybrid selection of lesson 13.9 on A-n33-k5: 32 customers, one depot and 5 vans, and the shortest known solution is 661 long.

**What to look for.**

- All permutation crossovers and mutations work without a change, because the genome is still a permutation.
- It runs 11 crossovers with 30 seeds each, and writes one file per run into the folder `experiments`.
- `GENERATION_COUNT` is only 3, so that you can try the program in a few seconds.
  For a real experiment, use about 1000.
"""  # noqa: E501
from pyevolve.planning import PERMUTATION_CROSSOVERS, load_cvrp_instance, make_cvrp_fitness
from pyevolve.planning.selector_helper import run_experiment_series, run_selector_ga


GENERATION_COUNT = 3
STRATEGY = "deterministic"
CVRP_CROSSOVER_METHODS = (
    "PMX",
    "CX",
    "OX",
    "OX2",
    "MPX",
    "POS",
    "ERX",
    "EPMX",
    "GX",
    "IGX",
    "SCX",
)


def main_run(crossover_func, problemname, log_file):
    instance = load_cvrp_instance(problemname, size="small")

    run_selector_ga(
        crossover_func,
        instance.distance_matrix_dict,
        instance.node_count,
        log_file,
        STRATEGY,
        generation_count=GENERATION_COUNT,
        evaluator=make_cvrp_fitness(instance),
        genome_values=instance.customers,
        distance_matrix_list=instance.distance_matrix_list,
    )


if __name__ == "__main__":
    run_experiment_series(
        main_run,
        CVRP_CROSSOVER_METHODS,
        PERMUTATION_CROSSOVERS,
        "A-n33-k5",
        STRATEGY,
    )
