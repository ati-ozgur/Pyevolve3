"""A GA draws a smiley: it starts with random black and white pixels.

**One gene means:** one pixel, black (1) or white (0).
The genome is a `G2DBinaryString` of 12 x 12 pixels, so it has the same shape as the picture.

**The idea.**
The score is the number of right pixels.
This is OneMax in two dimensions, and we know the answer, but you can *see* how a population gets better.

![The best picture in five generations](/imgs/ex04_5_smiley.png)

**What to look for.**
The first best picture already has 87 of 144 pixels right, because half of all random pixels are right anyway.
After 20 generations you can guess the face, and after 46 it is finished.
The crossover `G2DBinaryStringXUniform` takes every pixel from one of the two parents.

**Exercises** ([solutions](/examples/04_representation/ex04_solutions.md)):

1. Use a `G1DBinaryString` of 144 bits instead, row after row.
   Does the GA need more generations?
2. Replace the crossover by `G2DBinaryStringXSingleHPoint`, which cuts both pictures at one row and exchanges the lower parts.
   What changes?
3. Write a score that does not know the smiley: it only counts how many pixels are the same as their mirror image on the other side.
   What does the GA draw now?
4. Draw your own picture in `PICTURE`.
"""  # noqa: E501
from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverBinary import G2DBinaryStringXUniform
from pyevolve.perturbations.MutatorBinary import G2DBinaryStringMutatorFlip
from pyevolve.representations.G2DBinaryString import G2DBinaryString
from pyevolve.selections.Selectors import GTournamentSelectorAlternative

PICTURE = """
....####....
..##....##..
.#........#.
.#..#..#..#.
#...#..#...#
#..........#
#..#....#..#
#...####...#
.#........#.
.#........#.
..##....##..
....####....
"""
TARGET = [[int(pixel == "#") for pixel in row] for row in PICTURE.split()]
SIZE = len(TARGET)
PIXELS = SIZE * SIZE


def right_pixels(genome):
    return sum(genome[i][j] == TARGET[i][j] for i in range(SIZE) for j in range(SIZE))


def text(picture):
    return "\n".join("".join(".#"[pixel] for pixel in row) for row in picture)


def run(seed, evaluator=right_pixels, best=PIXELS, crossover=G2DBinaryStringXUniform, callback=None):
    """Returns (generations, best individual); the GA stops at the score best"""
    genome = G2DBinaryString(SIZE, SIZE)
    genome.evaluator.set(evaluator)
    genome.crossover.set(crossover)
    genome.mutator.set(G2DBinaryStringMutatorFlip)
    genome.setParams(bestrawscore=best)

    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(80)
    ga.setGenerations(300)
    ga.setMutationRate(0.005)
    ga.selector.set(GTournamentSelectorAlternative)
    ga.setSortType(Consts.sortType["raw"])
    ga.terminationCriteria.set(GSimpleGA.RawScoreCriteria)
    if callback:
        ga.stepCallback.set(callback)
    ga.evolve(freq_stats=0)
    return ga.getCurrentGeneration(), ga.bestIndividual()


def stages(seed, generations=(0, 5, 10, 20)):
    """Returns (generation, score, picture) of the best individual in some generations and at the end"""
    pictures = []

    def remember(engine):
        if engine.getCurrentGeneration() in generations:
            best = engine.bestIndividual()
            pictures.append((engine.getCurrentGeneration(), best.score, [list(row) for row in best]))
        return False

    last, best = run(seed, callback=remember)
    return pictures + [(last, best.score, [list(row) for row in best])]


def draw(pictures, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, row = plt.subplots(1, len(pictures), figsize=(2.2 * len(pictures), 2.6), layout="constrained")
    for (generation, score, picture), axes in zip(pictures, row):
        axes.imshow(picture, cmap="Greys", vmin=0, vmax=1)
        axes.set_title("generation %d\n%d pixels right" % (generation, score), fontsize=10)
        axes.set_xticks([])
        axes.set_yticks([])
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    evolution = stages(seed=1)
    for generation, score, picture in evolution:
        print("generation %d, %d of %d pixels are right\n%s\n" % (generation, score, PIXELS, text(picture)))
    try:
        draw(evolution, "smiley.png")
        print("The picture is in smiley.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
