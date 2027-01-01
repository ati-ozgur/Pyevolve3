"""Store the statistics of a run with the DB adapters (`DBAdapters`), to plot or analyse them later.

The same GA runs twice, because an engine has one adapter:

- `DBSQLite` writes the database `pyevolve.db`, which `pyevolve_graph` plots, e.g. `pyevolve_graph -i ex1 --stats-raw`
- `DBFileCSV` writes the text file `pyevolve.csv`, for a spreadsheet or your own script

Both are written to the current directory, and a new run replaces the old data of the same name (*identify*).
"""
from pyevolve import DBAdapters, GSimpleGA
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

    ga = GSimpleGA.GSimpleGA(genome, seed=SEED)
    ga.selector.set(Selectors.GRouletteWheel)
    ga.setGenerations(500)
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
