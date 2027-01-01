"""One problem, three codings: open a safe with five dials, each from 0 to 1023, whose secret number is 512.

**One gene means:** it depends on the coding.

| Coding | Genome | One gene |
|---|---|---|
| binary | 50 bits, 10 for each dial | one digit of the usual binary number |
| Gray | 50 bits, 10 for each dial | one digit of the Gray code |
| real | 5 real numbers | one dial |

**The idea.**
The score is how far all dials together are from the secret number, and the GA looks for 0.
The problem, the population and the selection are the same, and only the coding with its mutation changes.
From 511 to 512 is one small step for us, but not for the binary code:

| Number | Binary | Gray |
|---|---|---|
| 511 | 0111111111 | 0100000000 |
| 512 | 1000000000 | 1100000000 |

In binary all 10 bits must change at the same time; this is called a *Hamming cliff*.
In Gray code, neighbours always differ in exactly one bit.

![The average error of 30 runs in every generation](/imgs/ex04_7_three_codings.png)

**What to look for.**
Over 30 seeds::

    binary  solved in  2 of 30 runs, average error  2.6
    Gray    solved in 20 of 30 runs, average error  0.6
    real    solved in 28 of 30 runs, average error  0.1

All three come close quickly, but with the binary code nearly half of the dials stay at 511, one step before the answer.
So the same problem can be easy or hard, and the coding decides.

**Exercises** ([solutions](/examples/04_representation/ex04_solutions.md)):

1. Write 7 and 8 with four bits, in binary and in Gray code.
   How many bits change?
2. Try the secret numbers 1023 and 300.
   Is the binary code always the worst one?
3. Try mutation steps of 1, 3, 30 and 100 for the real genes.
   Is the real coding always the best one?
4. Which coding fits the genome of your own project, and what is a small step there?
"""
from statistics import mean

from pyevolve import Consts, GSimpleGA
from pyevolve.initializations.InitializationG1DList import G1DListInitializatorReal
from pyevolve.perturbations.MutatorG1DList import G1DListMutatorRealGaussian
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.representations.G1DList import G1DList
from pyevolve.selections.Selectors import GTournamentSelectorAlternative

DIALS = 5
BITS = 10  # per dial: 0 to 1023
LARGEST = 2 ** BITS - 1
SECRET = 512
GENERATIONS = 100
SEEDS = range(1, 31)


def from_binary(bits):
    """The usual binary code: 0111 is 7 and 1000 is 8"""
    number = 0
    for bit in bits:
        number = 2 * number + bit
    return number


def from_gray(bits):
    """Gray code: neighbours differ in one bit, 0100 is 7 and 1100 is 8"""
    number = 0
    for bit in bits:
        number = 2 * number + (bit ^ (number & 1))
    return number


def to_binary(number):
    return format(number, "0%db" % BITS)


def to_gray(number):
    return to_binary(number ^ (number >> 1))


def error(dials, secret):
    """How far all dials together are from the secret number"""
    return sum(abs(dial - secret) for dial in dials)


def split(genome):
    return [genome[i:i + BITS] for i in range(0, DIALS * BITS, BITS)]


def bit_genome(decode):
    """Returns a genome of bits, and the function that reads the five dials from it"""
    genome = G1DBinaryString(DIALS * BITS)
    return genome, lambda bits: [decode(part) for part in split(bits)], 0.015


def real_genome(step=10):
    """One real gene for each dial; step is the size of a mutation"""
    genome = G1DList(DIALS)
    genome.setParams(rangemin=0, rangemax=LARGEST, gauss_mu=0, gauss_sigma=step)
    genome.initializator.set(G1DListInitializatorReal)
    genome.mutator.set(G1DListMutatorRealGaussian)
    return genome, lambda numbers: [round(number) for number in numbers], 0.15


CODINGS = {
    "binary": lambda: bit_genome(from_binary),
    "Gray": lambda: bit_genome(from_gray),
    "real": real_genome,
}


def run(seed, make_genome, secret=SECRET):
    """Returns the five dials of the best individual, and the best error of every generation"""
    genome, read, mutation_rate = make_genome()
    genome.evaluator.set(lambda genes: error(read(genes), secret))

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setPopulationSize(50)
    ga.setGenerations(GENERATIONS)
    ga.setMutationRate(mutation_rate)
    ga.selector.set(GTournamentSelectorAlternative)
    ga.setSortType(Consts.sortType["raw"])
    errors = []
    ga.stepCallback.set(lambda engine: errors.append(engine.bestIndividual().score))
    ga.evolve(freq_stats=0)
    return read(ga.bestIndividual()), errors


def compare(secret=SECRET, codings=CODINGS):
    """Returns for every coding the dials of all runs, and the average error of every generation"""
    results = {}
    for name, make_genome in codings.items():
        runs = [run(seed, make_genome, secret) for seed in SEEDS]
        results[name] = [dials for dials, _ in runs], [mean(errors) for errors in zip(*(errors for _, errors in runs))]
    return results


def report(results, secret=SECRET):
    for name, (runs, _) in results.items():
        errors = [error(dials, secret) for dials in runs]
        print("%-7s solved in %2d of %d runs, average error %4.1f, e.g. %s" % (
            name, errors.count(0), len(errors), mean(errors), runs[0]))


def draw(results, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, axes = plt.subplots(figsize=(7, 4), layout="constrained")
    for name, (_, errors) in results.items():
        axes.plot(errors, label=name)
    axes.set_yscale("log")
    axes.set_xlabel("generation")
    axes.set_ylabel("average error (log scale)")
    axes.legend()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    for number in (510, 511, 512, 513):
        print("%d is %s in binary and %s in Gray code" % (number, to_binary(number), to_gray(number)))
    comparison = compare()
    report(comparison)
    try:
        draw(comparison, "three_codings.png")
        print("The picture is in three_codings.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
