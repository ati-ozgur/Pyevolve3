"""The travelling salesman problem (TSP): visit every city once, return home, and keep the tour short.

**One gene means:** the city that comes next.

**The idea.**
`run_tsp` of `pyevolve.planning` is a ready GA for this problem, so one call is enough to try another crossover, mutation or selection.
It knows the instances of TSPLIB, a collection with published optimal lengths.
Here it solves berlin52: 52 places in Berlin, and the shortest tour is 7542 long.

![The tour that the GA finds](/imgs/ex13_3_tsp.png)

**What to look for.**

- The GA starts with a tour of the length 24729, and after 300 generations it is at 9707.
- The tour still crosses itself at some places.
  In a map, a tour with a crossing is never the shortest one: take out the two steps that cross, connect the cities the other way, and the tour is shorter.
  Lesson 13.11 gives the GA a local search that does exactly this.
- `run_tsp` uses linear ranking, the default selection of Pyevolve.
  With tournament selection, ERX reaches 8280 on average in lesson 13.1.

The program writes the picture into the folder `tsp_img` (this needs the package Pillow), and a log and one line of `results.csv` into the folder `experiments`.
"""  # noqa: E501
from pyevolve.planning import run_tsp

if __name__ == "__main__":
    run_tsp(problem_name="berlin52", crossover_method="ERX", mutation_method="SIM", mutation_rate=0.2,
            max_generation_count=300, freq_stats=50)
