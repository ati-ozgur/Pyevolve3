"""Solutions of the exercises of chapter 10, fair experiments.

**10.1, exercise 1: a method against itself.**
The p-value is 0.73, and the means are 8884 and 8871.
There is no difference, and the test does not find one.
But with the limit 0.05, about one of 20 such tests finds a difference by luck: in exercise 2 we count between 3.9% and 4.4%.

**10.1, exercise 2: how many runs?**
We draw 1,000 times from 100 runs of each method, and count how often p is at most 0.05:

| Runs of each method | OX against ERX (large difference) | OX against PMX (small difference) | OX against itself |
|---|---|---|---|
| 3 | 0.0% | 0.0% | 0.0% |
| 5 | 38.4% | 5.1% | 4.3% |
| 10 | 80.5% | 11.2% | 3.9% |
| 30 | 100.0% | 24.9% | 4.4% |

With 3 runs, the test can never find anything: its smallest p-value is 0.1.
30 runs are enough for a large difference, but not for a small one.

**10.1, exercise 3: more runs.**
The p-value of this single pair falls from 0.099 to 0.023 and 0.0082, and A12 stays at 0.38, 0.38 and 0.39.
So PMX is probably a little better than OX here, and 30 runs were too few to show it.
But if you test again after every new run and stop as soon as p is below 0.05, you stop at a lucky moment, and you will find differences that do not exist.
Fix the number of runs first.

**10.1, exercise 4: your own plan.**
A good plan names everything before the first run, and it also says what result would show that your idea does *not* work.

**10.4, exercise 1: tuning with one seed.**
On average, the tuning promises 1.79, and with new seeds the chosen settings give 2.81.
With seed 6 it promises even 0.32.
The more settings you try and the fewer seeds you use, the more the winner is only the luckiest one.

**10.4, exercise 2: tuning on another problem.**
On the bowl, the best pair is 10 individuals and the step size 1, with the score 0.0008.
On the valleys, the same pair gives 105.9, because steps of this size do not reach the next valley.
The pair from the valleys is good enough on both (0.0026 on the bowl).
So tune on problems that are like the ones you want to solve, and take more than one.

**10.4, exercise 3: fixed or shrinking steps?**
No: p = 0.13 and A12 = 0.62, so the difference is small, and 30 runs do not show it.
The honest sentence in an article is: "the schedule had a better mean, but the difference was not significant".
"""  # noqa: E501
import random
from statistics import mean

import pyevolve_ex10_1_fair_comparison as fair
import pyevolve_ex10_4_choosing_parameters as parameters

from pyevolve.statistical_tests import mann_whitney_u, vargha_delaney_a12


def found(first, second, runs, trials=1000):
    """How often, in percent, the test finds a difference between some runs of both methods"""
    chance = random.Random(1)
    count = 0
    for _ in range(trials):
        if first is second:  # two samples without a common run
            both = chance.sample(first, 2 * runs)
            one, other = both[:runs], both[runs:]
        else:
            one, other = chance.sample(first, runs), chance.sample(second, runs)
        count += mann_whitney_u(one, other).pvalue <= 0.05
    return 100 * count / trials


def solve_fair_comparison():
    results = fair.compare(("GA with OX", "GA with PMX", "GA with ERX"), range(1, 101))
    order, mapped, edge = results.values()
    print("10.1, 1 OX against itself: means %.0f and %.0f, p = %.2f" % (
        mean(order[:30]), mean(order[30:60]), mann_whitney_u(order[:30], order[30:60]).pvalue))
    for runs in (3, 5, 10, 30):
        print("10.1, 2 %2d runs: ERX %.1f%%, PMX %.1f%%, itself %.1f%%" % (
            runs, found(order, edge, runs), found(order, mapped, runs), found(order, order, runs)))
    for runs in (30, 60, 100):
        print("10.1, 3 OX against PMX, %3d runs: p = %.4f, A12 = %.2f" % (
            runs, mann_whitney_u(order[:runs], mapped[:runs]).pvalue,
            vargha_delaney_a12(mapped[:runs], order[:runs])))


def solve_choosing_parameters():
    real = parameters.tune(seeds=parameters.TEST_SEEDS)
    promised, chosen = [], []
    for seed in parameters.TUNING_SEEDS:
        scores = parameters.tune(seeds=[seed])
        best = min(scores, key=scores.get)
        promised.append(scores[best])
        chosen.append(real[best])
    print("10.4, 1 tuning with one seed promises %.2f and gives %.2f" % (mean(promised), mean(chosen)))

    scores = parameters.tune(parameters.bowl)
    size, step = min(scores, key=scores.get)
    print("10.4, 2 best on the bowl: %d individuals, step size %s: %.4f, on the valleys %.1f" % (
        size, step, scores[size, step], real[size, step]))
    print("10.4, 2 best on the valleys: on the bowl %.4f" % scores[10, 3])

    fixed, shrinking = ([parameters.run(seed, 10, step) for seed in parameters.TEST_SEEDS]
                        for step in (parameters.fixed(3), parameters.shrinking(10, 1)))
    print("10.4, 3 fixed or shrinking steps: p = %.2f, A12 = %.2f" % (
        mann_whitney_u(fixed, shrinking).pvalue, vargha_delaney_a12(fixed, shrinking)))


if __name__ == "__main__":
    solve_fair_comparison()
    solve_choosing_parameters()
