"""A whole genetic algorithm by hand, in plain Python and without Pyevolve.

**The problem** is OneMax, the "hello world" of genetic algorithms: a string of 50 bits, and the score is the number of ones.
We know the answer, all ones, so we can watch how the GA finds it.
It is a standard test problem: see "Max Ones" in Section 11.2.1 of the course book, Sean Luke, *Essentials of Metaheuristics*, [page 221](https://people.cs.gmu.edu/~sean/book/metaheuristics/Essentials.pdf#page=223).
The book credits it to David Ackley, *A Connectionist Machine for Genetic Hillclimbing*, 1987.

**The idea.**
One generation has four steps:

- *selection*: two random individuals play a tournament, and the better one becomes a parent
- *crossover*: two parents are cut at the same random place and exchange their ends
- *mutation*: every bit flips with a small probability
- *elitism*: the best parent survives if no child is as good

**What to look for.**
No step knows the answer, and still all bits are 1 after about 30 generations, i.e. about 2,400 evaluated strings out of 2^50 (about 10^15).

**Exercises** ([solutions](/examples/03_first_ga/ex03_solutions.md)):

1. Run it without crossover, then without mutation.
   Which one hurts more, and what goes wrong?
2. Use tournaments of 1 and of 5 individuals.
   What does a tournament of 1 mean?
"""  # noqa: E501
import random

BITS = 50
POPULATION_SIZE = 80
CROSSOVER_RATE = 0.9
MUTATION_RATE = 0.01  # for every bit
TOURNAMENT_SIZE = 2
MAX_GENERATIONS = 200


def fitness(bits):
    return sum(bits)


def select(population):
    return max(random.choices(population, k=TOURNAMENT_SIZE), key=fitness)


def crossover(mom, dad):
    if random.random() >= CROSSOVER_RATE:
        return mom[:], dad[:]
    cut = random.randint(1, BITS - 1)
    return mom[:cut] + dad[cut:], dad[:cut] + mom[cut:]


def mutate(bits):
    return [1 - bit if random.random() < MUTATION_RATE else bit for bit in bits]


def next_generation(population):
    children = []
    while len(children) < len(population):
        for child in crossover(select(population), select(population)):
            children.append(mutate(child))
    children.sort(key=fitness, reverse=True)
    # Elitism: the best parent replaces the worst child, if no child is as good
    best = max(population, key=fitness)
    if fitness(best) > fitness(children[0]):
        children[-1] = best
    return children


def run(seed, verbose=False):
    """Returns (generations, best bits)"""
    random.seed(seed)
    population = [[random.randint(0, 1) for _ in range(BITS)] for _ in range(POPULATION_SIZE)]
    for generation in range(MAX_GENERATIONS + 1):
        scores = [fitness(bits) for bits in population]
        if verbose and generation % 5 == 0:
            print("generation %3d: best %2d, average %.1f" % (generation, max(scores), sum(scores) / len(scores)))
        if max(scores) == BITS or generation == MAX_GENERATIONS:
            return generation, max(population, key=fitness)
        population = next_generation(population)


if __name__ == "__main__":
    generations, best = run(seed=1, verbose=True)
    print("stopped at generation %d with %d ones:\n%s" % (generations, fitness(best), "".join(map(str, best))))
