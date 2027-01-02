"""Feature selection: which columns of a dataset should a machine learning model use?

**One gene means:** use this feature, yes or no, for the first 41 genes.
The other 12 genes are three numbers of 4 bits: how much the vote of each classifier counts, from 0 to 15.
So one genome has two parts with different meanings, and both are found at the same time.

**The problem.**
Every row of the dataset KDD Cup 99 describes a network connection with 41 features, and the model must say if it is an attack.
Features that do not help cost time, and they can even make the model worse.
There are 2^41 ways to choose them, so we cannot try them all.

**The idea.**
Three classifiers (a decision tree, logistic regression and the nearest neighbours) vote, and the genome says how.
The score is the share of right answers, and the data has three parts:

- the classifiers learn from 500 *training* connections,
- the GA gets its score from 2,000 *validation* connections,
- 5,000 *test* connections, which the GA never sees, tell us how good the result really is.

**What to look for.**
Average of 30 runs, each with other connections:

| Method | Validation | Test | Features |
|---|---|---|---|
| decision tree | 97.91% | 97.95% | 41 |
| logistic regression | 98.31% | 98.39% | 41 |
| nearest neighbours | 97.75% | 97.85% | 41 |
| equal votes | 98.40% | 98.46% | 41 |
| random search | 99.14% | 98.92% | 21.8 |
| GA | 99.34% | 99.04% | 21.6 |

- With about half of the features, the model makes fewer mistakes: 1.0% instead of 1.5%.
- The GA is better than random search with the same 600 evaluations, but on the test data this can still be luck (p = 0.08).
- For the GA the test result is worse than the validation result, and for the methods with all features it is not.
  The GA chose what works best on the validation data, and a part of this was luck: this is *overfitting*.
  So never report the score of the GA as the quality of the model.

**These settings are small, so that the program is fast.**
For better and more realistic results, increase `POPULATION`, `GENERATIONS` and `TRAINING`.

**The article behind this lesson.**
Özgür and Erdem (2018) use the same two-part genome with up to 8 classifiers, 80 individuals, 100 generations, and Pyevolve.
Their GA keeps 20.78 of the 41 features on average.
They use NSL-KDD, a version of this dataset without repeated rows, whose test data has new kinds of attacks.
So their problem is harder: their best accuracy is 91%.
We only remove the repeated rows, and our test data has the same kinds of attacks as the training data.
The dataset is old, so a model for it does not protect a network of today.

**To run it** you need scikit-learn (`pip install scikit-learn`).
The first run downloads the dataset into the folder `scikit_learn_data` of your home folder.

**Exercises** ([solutions](/examples/04_representation/ex04_solutions.md)):

1. Take 0.05 points off the score for every feature.
   How many features are left, and what happens to the accuracy on the test data?
2. Give the GA only 100 validation connections.
   What happens to the difference between validation and test?
3. Draw the genome for a dataset of your own project.
   What does your model lose if it chooses the features with the test data?
"""  # noqa: E501
import random
from collections import Counter
from statistics import mean
from warnings import catch_warnings, simplefilter

import numpy
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.preprocessing import OrdinalEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier
from threadpoolctl import threadpool_limits

from pyevolve import Consts, GSimpleGA
from pyevolve.perturbations.CrossoverBinary import G1DBinaryStringXUniform
from pyevolve.planning import run_parallel
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.selections.Selectors import SelectorTournament
from pyevolve.statistical_tests import mann_whitney_u

CLASSIFIERS = {
    "decision tree": lambda: DecisionTreeClassifier(random_state=0),
    "logistic regression": lambda: LogisticRegression(max_iter=200),
    "nearest neighbours": lambda: KNeighborsClassifier(5),
}
FEATURES = 41
WEIGHT_BITS = 4  # a weight from 0 to 15 for every classifier
TRAINING, VALIDATION, TEST = 500, 2000, 5000  # connections
# Small numbers, so that the program ends in about a minute.
# The article uses 80 and 100: increase both for better and more realistic results.
POPULATION = 30
GENERATIONS = 20
SEEDS = range(1, 31)


def load():
    """Returns the features as numbers, if a connection is an attack, and the names of the features"""
    from sklearn.datasets import fetch_kddcup99
    table = fetch_kddcup99()
    rows = dict.fromkeys((*row, label) for row, label in zip(table.data.tolist(), table.target))  # no row twice
    rows = numpy.array(list(rows), dtype=object)
    texts = [place for place, value in enumerate(rows[0][:-1]) if isinstance(value, bytes)]
    rows[:, texts] = OrdinalEncoder().fit_transform(rows[:, texts])
    return rows[:, :-1].astype(float), rows[:, -1] != b"normal.", table.feature_names


def split(features, attack, seed):
    """Draws the training, validation and test connections; every seed gets others"""
    rows = numpy.random.default_rng(seed).permutation(len(attack))[:TRAINING + VALIDATION + TEST]
    parts = numpy.split(rows, [TRAINING, TRAINING + VALIDATION])
    scaler = StandardScaler().fit(features[parts[0]])
    return [(scaler.transform(features[part]), attack[part]) for part in parts]


def read(genome):
    """The two parts of the genome: the chosen features, and the weight of every classifier"""
    chosen = [place for place in range(FEATURES) if genome[place]]
    bits = "".join(map(str, genome[FEATURES:]))
    return chosen, [int(bits[start:start + WEIGHT_BITS], 2) for start in range(0, len(bits), WEIGHT_BITS)]


def accuracy(chosen, weights, training, other):
    """Trains the classifiers, lets them vote with their weights, and returns the share of right answers in percent"""
    if not chosen or not any(weights):
        return 0
    votes = 0
    for make, weight in zip(CLASSIFIERS.values(), weights):
        if weight:
            classifier = make().fit(training[0][:, chosen], training[1])
            votes = votes + weight * classifier.predict_proba(other[0][:, chosen])[:, 1]
    return 100 * float(((votes > sum(weights) / 2) == other[1]).mean())


def length():
    return FEATURES + WEIGHT_BITS * len(CLASSIFIERS)


def ga(seed, score):
    genome = G1DBinaryString(length())
    genome.evaluator.set(score)
    genome.crossover.set(G1DBinaryStringXUniform)
    engine = GSimpleGA.GSimpleGA(genome, seed=seed)
    engine.setPopulationSize(POPULATION)
    engine.setGenerations(GENERATIONS - 1)  # the first population is evaluated too
    engine.setCrossoverRate(0.9)
    engine.setGeneMutationRate(0.02)
    engine.selector.set(SelectorTournament)
    engine.setSortType(Consts.sortType["raw"])
    engine.evolve(freq_stats=0)
    return list(engine.bestIndividual())


def random_search(seed, score):
    """The best of as many random genomes as the GA evaluates"""
    random.seed(seed)
    return max(([random.randint(0, 1) for _ in range(length())] for _ in range(POPULATION * GENERATIONS)), key=score)


def run(seed, training, validation, test):
    """Returns for every method: the accuracy on the validation and the test data, the features and the weights"""
    def score(genome):
        return accuracy(*read(genome), training, validation)

    everything = list(range(FEATURES))
    solutions = {"all features, " + name: (everything, [int(name == other) for other in CLASSIFIERS])
                 for name in CLASSIFIERS}
    solutions["all features, equal votes"] = everything, [1] * len(CLASSIFIERS)
    with threadpool_limits(1), catch_warnings():  # every run has its own process, so one thread each
        simplefilter("ignore")  # logistic regression says when it stops early
        solutions["random search"] = read(random_search(seed, score))
        solutions["GA"] = read(ga(seed, score))
        return {name: (accuracy(*solution, training, validation), accuracy(*solution, training, test), *solution)
                for name, solution in solutions.items()}


def compare(features, attack, seeds=SEEDS, workers=None):
    """Returns the results of `run` for every seed"""
    return list(run_parallel(run, [(seed, *split(features, attack, seed)) for seed in seeds], workers=workers))


def report(results, names):
    for method in results[0]:
        validation, test, chosen, _ = zip(*(result[method] for result in results))
        print("%-34s validation %.2f%%, test %.2f%%, %.1f features" % (
            method, mean(validation), mean(test), mean(map(len, chosen))))
    tests = {method: [result[method][1] for result in results] for method in results[0]}
    for other in ("all features, equal votes", "random search"):
        print("GA against %s: p = %.4f" % (other, mann_whitney_u(tests["GA"], tests[other]).pvalue))
    counts = Counter(names[place] for result in results for place in result["GA"][2])
    print("chosen most often: %s" % ", ".join("%s (%d)" % pair for pair in counts.most_common(5)))
    print("chosen least often: %s" % ", ".join("%s (%d)" % (name, counts[name]) for name in sorted(
        names, key=counts.__getitem__)[:5]))
    for name, weights in zip(CLASSIFIERS, zip(*(result["GA"][3] for result in results))):
        print("weight of the %-20s %.1f" % (name, mean(weights)))


if __name__ == "__main__":
    data, attacks, feature_names = load()
    print("%d different connections, %.0f%% of them attacks" % (len(attacks), 100 * attacks.mean()))
    report(compare(data, attacks), feature_names)
