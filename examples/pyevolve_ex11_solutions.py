"""Solutions of the exercises of chapter 11, function optimization.

**11.7, exercise 1: few or many genes at once.**

| Rate | Sphere | Rosenbrock | Rastrigin | Ackley |
|---|---|---|---|---|
| 0.1 | 1.3e-16 | 4.5 | 2.9e-10 | 1.4e-07 |
| 0.5 | 1.3e-19 | 4.7 | 8.8 | 3.5e-09 |
| 0.9 | 3.2e-20 | 3.8 | 27 | 1.6e-09 |

With 0.1, a child changes only one or two genes.
In the Rastrigin function every gene counts for itself, so the genes can be solved one after the other, and the result is nearly 0.
In the Rosenbrock function the genes depend on each other, so changing one gene alone does not help.

**11.7, exercise 2: slow and fast particles.**

| Inertia | Sphere | Rosenbrock | Rastrigin | Ackley |
|---|---|---|---|---|
| 0.4 | 3.1e-87 | 1.3 | 14 | 3.1e-15 |
| 0.73 | 1.1e-25 | 2.7 | 7.5 | 2.8e-12 |
| 1.0 | 7.2 | 120 | 69 | 15 |

With 1.0 the particles never slow down: this is only exploration, and the results are bad everywhere.
With 0.4 they come together quickly: this is exploitation, which is very good on the sphere and worse on the Rastrigin function with its many pits.

**11.7, exercise 3: bags and tours.**
Not directly, because "a bit more in this direction" means nothing for a yes or a no, or for a tour.
There are versions for such genomes, or you use a *decoder*: for a tour, the random keys of lesson 13.1, exercise 3.
For a bag and for a tour, a GA with fitting operators is usually the simpler way.
"""  # noqa: E501
import random
from statistics import median

import pyevolve_ex11_7_relatives as relatives

from pyevolve.planning import run_parallel


def run(method, name, seed, settings):
    """One run of a method with other settings"""
    random.seed(seed)
    return method(*relatives.FUNCTIONS[name], **settings)


def solve_relatives():
    for title, method, setting, values in (
            ("11.7, 1", relatives.differential_evolution, "rate", (0.1, 0.5, 0.9)),
            ("11.7, 2", relatives.particle_swarm, "inertia", (0.4, 0.73, 1.0))):
        for value in values:
            medians = []
            for name in relatives.FUNCTIONS:
                tasks = [(method, name, seed, {setting: value}) for seed in relatives.SEEDS]
                medians.append("%s %.2g" % (name, median(run_parallel(run, tasks))))
            print("%s %s %.2f: %s" % (title, setting, value, ", ".join(medians)))


if __name__ == "__main__":
    solve_relatives()
