"""Store the statistics of every generation, to draw or analyse them later.

**The idea.**
An experiment can take hours, and a question often comes after it: how fast was it, and when did it get stuck?
So store the results while the GA runs, and do not run it again for every picture.
In Pyevolve, a *DB adapter* does this.

The same GA runs twice, because an engine has one adapter:

- `DBSQLite` writes the database `pyevolve.db`, which the command `pyevolve_graph` draws, e.g. `pyevolve_graph -i ex1 --stats-raw`.
- `DBFileCSV` writes the text file `pyevolve.csv`, for a spreadsheet or your own script.

Both are written to the current directory, and a new run replaces the old data of the same name (*identify*).

**What to look for.**
The first line of `pyevolve.csv` is the first generation:

| Name | Generation | Raw score: max, min, average, deviation, variance | Fitness: max, min, average |
|---|---|---|---|
| ex1 | 0 | 12.0, 1.0, 4.49, 2.03, 4.10 | 5.39, 4.07, 4.49 |

- The *raw score* comes from your evaluator, and the *fitness* is the scaled score (lesson 5.2).
- Give every run its own name, e.g. `ox@berlin52#1` for the method, the problem and the run.
  Then `pyevolve_graph --cd` can compare the methods.
- Store also the seed, all settings and the version of your program.
  Without them nobody can repeat the experiment, and that includes you.
"""  # noqa: E501
from pyevolve import DBAdapters, GSimpleGA
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorIntegerRange
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections import Selectors

SEED = 1


# The score is the number of zeros in the list
def eval_func(genome):
    return float(sum(1 for value in genome if value == 0))


def run(adapter):
    genome = G1DList(50)
    genome.setParams(rangemin=0, rangemax=10)
    genome.evaluator.set(eval_func)
    genome.mutator.set(G1DListMutatorIntegerRange)

    ga = GSimpleGA.GSimpleGA(genome, seed=SEED)
    ga.selector.set(Selectors.GRouletteWheel)
    ga.setGenerations(500)
    ga.setGeneMutationRate(0.005)
    ga.terminationCriteria.set(GSimpleGA.ConvergenceCriteria)

    # From now on the engine gives the statistics of every generation to the adapter
    ga.setDBAdapter(adapter)
    ga.evolve(freq_stats=50)
    return ga.bestIndividual()


def run_main():
    for adapter in (DBAdapters.DBSQLite(identify="ex1", frequency=1),
                    DBAdapters.DBFileCSV(filename="pyevolve.csv", identify="ex1", frequency=1)):
        best = run(adapter)
        print("%s: best score %d\n" % (type(adapter).__name__, best.score))


if __name__ == "__main__":
    run_main()
