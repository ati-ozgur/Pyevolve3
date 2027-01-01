"""From random search to hill climbing: one number decides between exploration and exploitation.

**The idea.**
Random search and hill climbing look like two different methods, but they are the two ends of one scale:

- **The step size:** hill climbing with very large steps can jump anywhere, so it is nearly a random search.
- **The time until a restart:** if hill climbing restarts after every single evaluation, it *is* random search.
  If it never restarts, it is the hill climbing of lesson 2.1.

So we can try everything between the two ends, on the same four landscapes and with 200 evaluations.

![The share of runs that reach the top](/imgs/ex02_2_one_setting.png)

**What to look for.**
How many of 1,000 runs reach the top?

| Step size | 1 | 10 | 100 | 1,000 | 10,000 |
|---|---|---|---|---|---|
| One hill | 4% | 16% | 98% | 70% | 26% |
| Many hills | 4% | 18% | 24% | 63% | 24% |
| Needle | 1% | 3% | 15% | 36% | 36% |
| Deceptive | 1% | 8% | 15% | 6% | 5% |

| Restart after | 1 | 10 | 50 | 100 | 200 |
|---|---|---|---|---|---|
| One hill | 26% | 40% | 76% | 86% | 98% |
| Many hills | 22% | 37% | 58% | 37% | 24% |
| Needle | 34% | 33% | 23% | 19% | 15% |
| Deceptive | 3% | 5% | 19% | 21% | 15% |

- With many hills, the best setting is in the middle: a step of 1,000, or a restart after 50 evaluations.
  A step of 1,000 is large enough to jump from one hill to the next one.
- Very small steps are bad everywhere, because 200 of them do not get far.
- The best number depends on the landscape, and we do not know the landscape of a real problem.
  So settings have to be tested, also for a GA (lesson 10.4).

A GA has such numbers too: the mutation rate and the step of the mutation (chapter 8), the pressure of the selection (chapter 6), and the size of the population (lesson 9.1).

**Exercises** ([solutions](/examples/02_before_the_ga/ex02_solutions.md)):

1. What does hill climbing do with a step size of 0?
   And why does our function `neighbour` not allow it?
2. Use two step sizes: 100 in most cases, and 3,000 in one of ten cases.
   On which landscapes is this better than every single step size?
"""  # noqa: E501
import random
from statistics import mean

from pyevolve_ex02_1_four_landscapes import EVALUATIONS, LANDSCAPES, TOP, hill_climbing, with_restarts

from pyevolve.planning import run_parallel

RUNS = 1000
STEPS = (1, 3, 10, 30, 100, 300, 1000, 3000, 10000)
RESTARTS = (1, 2, 5, 10, 20, 50, 100, 200)  # evaluations until the next restart


def share_of_tops(setting, number, name):
    """The share of runs that reach the top of the landscape, in percent"""
    random.seed(1)
    height = LANDSCAPES[name]
    if setting == "step":
        results = [hill_climbing(height, step=number) for _ in range(RUNS)]
    else:
        results = [with_restarts(height, restart=number) for _ in range(RUNS)]
    return 100 * mean(result >= TOP for result in results)


def compare(setting, numbers, workers=None):
    """Returns the shares for all numbers, for every landscape"""
    tasks = [(setting, number, name) for name in LANDSCAPES for number in numbers]
    shares = list(run_parallel(share_of_tops, tasks, workers=workers))
    size = len(numbers)
    return {name: shares[index * size:(index + 1) * size] for index, name in enumerate(LANDSCAPES)}


def report(title, numbers, results):
    print("%-11s" % title + "".join("%7d" % number for number in numbers))
    for name, shares in results.items():
        print("%-11s" % name + "".join("%6.0f%%" % share for share in shares))


def draw(steps, restarts, filename):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    figure, parts = plt.subplots(1, 2, figsize=(10, 4), sharey=True, layout="constrained")
    for axes, numbers, results in ((parts[0], STEPS, steps), (parts[1], RESTARTS, restarts)):
        for name, shares in results.items():
            axes.plot(numbers, shares, ".-", label=name)
        axes.set_xscale("log")
    parts[0].set_xlabel("step size (left: exploit, right: explore)")
    parts[1].set_xlabel("evaluations until a restart (left: explore, right: exploit)")
    parts[0].set_ylabel("runs that reach the top (%)")
    parts[0].legend()
    figure.savefig(filename, dpi=90)
    plt.close(figure)


if __name__ == "__main__":
    with_steps = compare("step", STEPS)
    report("step size", STEPS, with_steps)
    after = compare("restart", RESTARTS)
    report("restart", RESTARTS, after)
    print("every run looks at %d places" % EVALUATIONS)
    try:
        draw(with_steps, after, "one_setting.png")
        print("The picture is in one_setting.png")
    except ImportError:
        print("No picture, matplotlib is not installed")
