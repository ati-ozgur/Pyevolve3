"""A GA writes a sentence: it starts with random letters and ends with "Just living is not enough, said the butterfly".

**One gene means:** one letter, stored as its character code, e.g. 97 for a and 98 for b. So the genome is a `G1DList` of integers, with one gene for each of the 45 letters.

**The idea.**
This is OneMax again, but every gene has 91 possible values instead of 2.
The score is the distance to the right letters, and a mutation moves a letter by a small step, e.g. from a to c. Both treat a letter as a *number*.

**What to look for.**
The sentence appears slowly out of the noise, and after a while the wrong letters are neighbours of the right ones, e.g. "Iust" instead of "Just".
A monkey that types at random would need about 10^88 attempts: this is the [infinite monkey theorem](https://en.wikipedia.org/wiki/Infinite_monkey_theorem).
The GA needs about 300 generations, because it keeps what is already good.

As in OneMax, we know the answer, so nobody needs a GA here.
The lesson is about the meaning of an integer gene.

**Exercises** ([solutions](/examples/04_representation/ex04_solutions.md)):

1. Write another score that treats a letter as a *symbol*: it only counts the wrong letters.
   Does the GA still find the sentence?
2. Now replace the mutator by `G1DListMutatorIntegerRange`, which puts in a random letter.
   Try it with both scores.
   Which pairs of score and mutator work, and why?
3. Are these genes numbers or symbols: a temperature, a colour, the nurse of a shift, the number of trucks, a city?
   What does one gene mean in your own project?

The first version of this example was kindly contributed by Jelle Feringa.
"""  # noqa: E501
from pyevolve import Consts, GSimpleGA
from pyevolve.initializations.InitializationG1DList import G1DListInitializatorInteger
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorIntegerGaussian
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import GTournamentSelectorAlternative

SENTENCE = "Just living is not enough, said the butterfly"
TARGET = [ord(letter) for letter in SENTENCE]
FIRST, LAST = ord(" "), ord("z")  # the 91 characters that a gene can be


def distance(genome):
    """How far the letters are from the right ones: b is closer to a than z is"""
    return sum(abs(gene - target) for gene, target in zip(genome, TARGET))


def text(genome):
    return "".join(map(chr, genome))


def show_best(ga_engine):
    generation = ga_engine.getCurrentGeneration()
    if generation % 50 == 0:
        best = ga_engine.bestIndividual()
        print("generation %3d, distance %4d: %s" % (generation, best.score, text(best)))
    return False


def run(seed, evaluator=distance, mutator=G1DListMutatorIntegerGaussian, callback=None):
    """Returns (generations, best individual)"""
    genome = G1DList(len(TARGET))
    genome.setParams(rangemin=FIRST, rangemax=LAST, gauss_mu=0, gauss_sigma=4, bestrawscore=0)
    genome.initializator.set(G1DListInitializatorInteger)
    genome.mutator.set(mutator)
    genome.evaluator.set(evaluator)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setPopulationSize(80)
    ga.setGenerations(1000)
    ga.setMutationRate(0.02)
    ga.selector.set(GTournamentSelectorAlternative)
    ga.setSortType(Consts.sortType["raw"])
    ga.terminationCriteria.set(GSimpleGA.RawScoreCriteria)
    if callback:
        ga.stepCallback.set(callback)
    ga.evolve(freq_stats=0)
    return ga.getCurrentGeneration(), ga.bestIndividual()


if __name__ == "__main__":
    generations, best = run(seed=1, callback=show_best)
    print("stopped at generation %d, distance %d: %s" % (generations, best.score, text(best)))
