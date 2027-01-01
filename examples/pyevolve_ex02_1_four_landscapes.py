"""Random search, hill climbing and restarts: which search is the best one?

**The problem.**
You stand somewhere on a line with 10,000 places, and you look for the highest one.
It is foggy, so you see the height of a place only when you look at it, and you may look at 200 places.

Every optimization problem is like this: a place is a solution, its height is the *fitness*, and looking at it is an *evaluation*.

**The idea.**

- **Random search** looks at 200 random places.
  It only *explores*: it learns nothing from what it has seen.
- **Hill climbing** starts at a random place, looks at a neighbour, and goes there if it is not lower.
  It only *exploits*: it improves what it has.
- **Hill climbing with restarts** starts again from a new random place after 50 evaluations, and the best result counts.

We try them on four landscapes, like the ones in Figure 6 of Luke's *Essentials of Metaheuristics*:

![The four landscapes](/imgs/ex02_1_four_landscapes.png)

**What to look for.**
How many of 1,000 runs reach the top (a height of at least 99.9)?

| Search | One hill | Many hills | Needle | Deceptive |
|---|---|---|---|---|
| random search | 26% | 22% | 34% | 3% |
| hill climbing | 98% | 24% | 15% | 15% |
| hill climbing with restarts | 76% | 58% | 23% | 19% |

- *One hill:* every step up is a step to the top, so hill climbing is nearly perfect.
- *Many hills:* hill climbing stops on the first small hill, a *local optimum*.
  Restarts give it more chances.
- *Needle:* the flat land gives no information, so nothing is clearly better than random search.
- *Deceptive:* most of the land leads up to the wrong end.
  Hill climbing finds the top only if it starts on the right side.

So no search is the best one for all problems.
A good search needs exploration and exploitation, and a GA has both: a population that looks at many places, and a selection that prefers the good ones.

**Exercises** ([solutions](/examples/02_before_the_ga/ex02_solutions.md)):

1. Give hill climbing and the restarts 2,000 evaluations instead of 200.
   Which of them uses the additional time better?
2. Random search is best on the needle.
   How likely is it to find the needle with 200 evaluations?
   Calculate it: 21 of the 10,000 places are high.
3. Think of a problem of your own.
   What is a place, what is a neighbour, and which landscape do you expect?
"""  # noqa: E501
import random
from math import cos, pi
from statistics import mean

PLACES = 10000
EVALUATIONS = 200
STEP = 100
RESTART = 50  # evaluations
RUNS = 1000
TOP = 99.9  # a run reaches the top if it finds a place as high as this


# Four landscapes: the height of every place, from 0 to 100
def one_hill(place):
    return 100 - abs(place - 7000) / 70


def many_hills(place):
    """The same hill, with a smaller hill every 2000 places"""
    return max(0, one_hill(place) - 15 + 15 * cos(2 * pi * (place - 7000) / 2000))


def needle(place):
    """Flat, and one thin tower"""
    return 100 if abs(place - 7000) <= 10 else 50


def deceptive(place):
    """A long way up to the wrong place, and the best place at the other end"""
    return 100 * (place - 8500) / 1499 if place >= 8500 else 80 - 80 * place / 8500


LANDSCAPES = {"one hill": one_hill, "many hills": many_hills, "needle": needle, "deceptive": deceptive}


# The three searches: each of them may look at the same number of places
def random_search(height):
    """Only exploration: every place has nothing to do with the others"""
    return max(height(random.randrange(PLACES)) for _ in range(EVALUATIONS))


def neighbour(place, step=STEP):
    """A place near this one; small steps are more likely than large ones"""
    while True:
        new = place + round(random.gauss(0, step))
        if 0 <= new < PLACES and new != place:
            return new


def hill_climbing(height, evaluations=EVALUATIONS, step=STEP):
    """Only exploitation: looks at a neighbour, and goes there if it is not lower"""
    place = random.randrange(PLACES)
    best = height(place)
    for _ in range(evaluations - 1):
        new = neighbour(place, step)
        new_height = height(new)
        if new_height >= best:
            place, best = new, new_height
    return best


def with_restarts(height, evaluations=EVALUATIONS, step=STEP, restart=RESTART):
    """Hill climbing from a new random place after some time; the best result counts"""
    return max(hill_climbing(height, restart, step) for _ in range(evaluations // restart))


SEARCHES = {"random search": random_search, "hill climbing": hill_climbing,
            "hill climbing with restarts": with_restarts}


def compare():
    """Returns the average height and the share of runs that reach the top, for every search and landscape"""
    table = {}
    for search_name, search in SEARCHES.items():
        for name, height in LANDSCAPES.items():
            random.seed(1)
            results = [search(height) for _ in range(RUNS)]
            table[search_name, name] = mean(results), mean(result >= TOP for result in results)
    return table


def draw(filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, parts = plt.subplots(2, 2, figsize=(8, 4.5), sharex=True, sharey=True, layout="constrained")
    for axes, (name, height) in zip(parts.flat, LANDSCAPES.items()):
        axes.plot(range(0, PLACES, 5), [height(place) for place in range(0, PLACES, 5)])
        axes.set_title(name)
    figure.supxlabel("place")
    figure.supylabel("height")
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    for (search_name, name), (height, share) in compare().items():
        print("%-28s %-11s average height %5.1f, top in %3.0f%% of the runs" % (search_name, name, height, 100 * share))
    try:
        draw("four_landscapes.png")
        print("The picture is in four_landscapes.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
