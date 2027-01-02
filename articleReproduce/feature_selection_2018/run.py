"""Repeat the method of Özgür and Erdem (2018): feature selection and classifier fusion with a genetic algorithm.

The program of the article and its random seeds are not available, so this is a new program that follows the text.

    python articleReproduce/feature_selection_2018/run.py single   # Table 11: every classifier alone, about a minute
    python articleReproduce/feature_selection_2018/run.py ga       # Tables 7 and 10: the GA, about 25 minutes on 12 cores
    python articleReproduce/feature_selection_2018/run.py report   # the tables of the GA runs again

The data NSL-KDD is downloaded from the address in the article into a cache folder; it is not part of this repository.
"""  # noqa: E501
import argparse
import csv
import functools
import hashlib
import os
import time
import urllib.request
import warnings
from pathlib import Path
from statistics import mean, stdev

import numpy
from sklearn.ensemble import AdaBoostClassifier, GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import OrdinalEncoder
from sklearn.tree import DecisionTreeClassifier
from threadpoolctl import threadpool_limits

from pyevolve import GSimpleGA
from pyevolve.planning.parallel import run_parallel, run_parallel_as_completed
from pyevolve.representations.G1DBinaryString import G1DBinaryString
from pyevolve.selections.Selectors import GRouletteWheel

SOURCE = "https://raw.githubusercontent.com/ati-ozgur/NSL_KDD/548c23a4faeca61e52507652bc5ea81e99034afb/"
FILES = {
    "KDDTrain+.txt": "1b86d2f957b33082081bba410fe129b475efebcc13c9014c3f447c8271aadf95",
    "KDDTest+.txt": "fa46b0935342616aa83b7c2578db355b6a7aaabbc492248172c7a1e8b7ab8f84",
}
FEATURES = 41
TEXT_FEATURES = [1, 2, 3]  # protocol_type, service and flag
WEIGHT_BITS = 4
VALIDATION = 2254  # 10% of the test file; the other 90% are the test data (Table 3)

# the eight classifiers of the article, with the default settings of scikit-learn, because the article gives no others
CLASSIFIERS = {
    "AB": lambda seed: AdaBoostClassifier(random_state=seed),
    "DT": lambda seed: DecisionTreeClassifier(random_state=seed),
    "GB": lambda seed: GradientBoostingClassifier(random_state=seed),
    "KNN": lambda seed: KNeighborsClassifier(),
    "LR": lambda seed: LogisticRegression(solver="liblinear", random_state=seed),  # the default solver of 2016
    "NB": lambda seed: GaussianNB(),
    "RF": lambda seed: RandomForestClassifier(random_state=seed),
    "MLP": lambda seed: MLPClassifier(random_state=seed),
}
TABLE_11 = {"AB": 0.77, "DT": 0.78, "GB": 0.83, "KNN": 0.77, "LR": 0.67, "NB": 0.45, "RF": 0.77, "MLP": 0.75}
# the best three and four classifiers of Table 6, and one smaller and one larger fusion
FUSIONS = ("DT+LR", "AB+DT+LR", "AB+DT+LR+KNN", "AB+DT+LR+KNN+NB")
VOTES = ("simple", "probability", "weighted")

POPULATION = 80  # Table 5, as all settings of the GA
GENERATIONS = 100
CROSSOVER_RATE = 0.9
MUTATION_RATE = 0.02
SEEDS = range(1, 7)  # the article used 6 seeds, without their values
TRAINING = 1000  # rows for the GA; the article has 125,973 rows, but does not say how the GA could use them all
FIELDS = ("fusion", "seed", "features", "vote", "data", "accuracy", "chosen", "weights", "seconds")


def cache_folder():
    return Path(os.environ.get("PYEVOLVE_DATA_DIR") or Path.home() / ".cache" / "pyevolve" / "external") / "nsl-kdd"


def data_file(name):
    """The path of a file of the dataset; downloads it once and checks its SHA-256"""
    path = cache_folder() / name
    if not path.exists():
        with urllib.request.urlopen(SOURCE + name.replace("+", "%2B"), timeout=60) as response:
            content = response.read()
        if hashlib.sha256(content).hexdigest() != FILES[name]:
            raise OSError(f"{name}: the downloaded file is not the expected one")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    return path


def read_rows(path):
    with open(path, newline="") as csv_file:
        return numpy.array(list(csv.reader(csv_file)), dtype=object)


@functools.lru_cache(maxsize=1)
def load():
    """The features as numbers and if a connection is an attack, for the training and the test file"""
    training, test = (read_rows(data_file(name)) for name in FILES)
    encoder = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1).fit(training[:, TEXT_FEATURES])
    parts = []
    for rows in (training, test):
        features = rows[:, :FEATURES].copy()
        features[:, TEXT_FEATURES] = encoder.transform(features[:, TEXT_FEATURES])
        # not scaled: naive Bayes then has the accuracy of Table 11
        parts.append((features.astype(float), rows[:, FEATURES] != "normal"))
    return parts


def split(seed, training_rows):
    """A sample of the training rows, and the test file divided into 10% validation and 90% test rows"""
    (training, attack), (other, other_attack) = load()
    generator = numpy.random.default_rng(seed)
    sample = generator.permutation(len(attack))[:training_rows]
    order = generator.permutation(len(other_attack))
    return {"training": (training[sample], attack[sample]),
            "validation": (other[order[:VALIDATION]], other_attack[order[:VALIDATION]]),
            "test": (other[order[VALIDATION:]], other_attack[order[VALIDATION:]])}


def probabilities(names, chosen, training, others, seed):
    """For every part of `others`: the probability of an attack, one line for each classifier"""
    models = [CLASSIFIERS[name](seed).fit(training[0][:, chosen], training[1]) for name in names]
    return [numpy.array([model.predict_proba(part[0][:, chosen])[:, 1] for model in models]) for part in others]


def accuracy(probability, weights, attack, vote="weighted"):
    """The share of right answers of one of the three ways to vote"""
    if vote == "simple":
        probability, weights = probability > 0.5, [1] * len(weights)
    elif vote == "probability":
        weights = [1] * len(weights)
    if not any(weights):
        return 0.0
    answer = numpy.average(probability, axis=0, weights=weights) > 0.5
    return float((answer == attack).mean())


def read_genome(genome, count):
    """The chosen features, and one weight from 0 to 15 for each classifier"""
    bits = list(genome)
    weights = [int("".join(map(str, bits[start:start + WEIGHT_BITS])), 2)
               for start in range(FEATURES, FEATURES + WEIGHT_BITS * count, WEIGHT_BITS)]
    return tuple(place for place in range(FEATURES) if bits[place]), weights


def evolve(names, data, seed, generations=GENERATIONS, population=POPULATION):
    """The GA of the article: 41 bits for the features and 4 bits for the weight of each classifier"""
    known = {}  # the same features give the same classifiers, so they are trained only once

    def score(genome):
        chosen, weights = read_genome(genome, len(names))
        if not chosen or not any(weights):
            return 0.0
        if chosen not in known:
            known[chosen] = probabilities(names, list(chosen), data["training"], [data["validation"]], seed)[0]
        return accuracy(known[chosen], weights, data["validation"][1])

    genome = G1DBinaryString(FEATURES + WEIGHT_BITS * len(names))
    genome.evaluator.set(score)
    ga = GSimpleGA.GSimpleGA(genome, seed=seed)
    ga.setPopulationSize(population)
    ga.setGenerations(generations)
    ga.setCrossoverRate(CROSSOVER_RATE)
    ga.setMutationRate(MUTATION_RATE)  # 0.02 * 49 to 61 bits: about one bit per child, as in Pyevolve of 2016
    ga.selector.set(GRouletteWheel)
    ga.evolve(freq_stats=0)
    return read_genome(ga.bestIndividual(), len(names))


def run(fusion, seed, training_rows, generations=GENERATIONS, population=POPULATION):
    """One GA run: the accuracy with all features and with the chosen ones, for every vote"""
    names = fusion.split("+")
    start = time.perf_counter()
    rows = []
    with threadpool_limits(1), warnings.catch_warnings():
        warnings.simplefilter("ignore")  # some classifiers say when they stop early
        data = split(seed, training_rows)
        everything = tuple(range(FEATURES)), [1] * len(names)
        solutions = {"all": everything, "GA": evolve(names, data, seed, generations, population)}
        for features, (chosen, weights) in solutions.items():
            parts = probabilities(names, list(chosen), data["training"], [data["validation"], data["test"]], seed)
            for part, probability in zip(("validation", "test"), parts):
                for vote in VOTES:
                    rows.append([fusion, seed, features, vote, part,
                                 round(accuracy(probability, weights, data[part][1], vote), 4),
                                 " ".join(map(str, chosen)), " ".join(map(str, weights))])
    return [[*row, round(time.perf_counter() - start, 1)] for row in rows]


def run_single(name, seed):
    """Table 11, first line: one classifier with all features and all training rows, on the whole test file"""
    with threadpool_limits(1), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        training, test = load()
        model = CLASSIFIERS[name](seed).fit(*training)
        return float((model.predict(test[0]) == test[1]).mean())


def single(workers):
    load()  # downloads the data once, before the workers start
    results = list(run_parallel(run_single, [(name, 1) for name in CLASSIFIERS], workers=workers))
    print("| Classifier | Here | Article |\n|---|---|---|")
    for name, result in zip(CLASSIFIERS, results):
        print(f"| {name} | {result:.2f} | {TABLE_11[name]:.2f} |")


def read_results(path):
    if not path.exists():
        return []
    with open(path, newline="") as csv_file:
        return list(csv.DictReader(csv_file))


def run_ga(args):
    load()
    done = {(row["fusion"], int(row["seed"])) for row in read_results(args.csv)}
    tasks = [(fusion, seed, args.training, args.generations) for seed in args.seeds for fusion in args.fusion
             if (fusion, seed) not in done]
    with open(args.csv, "a", newline="") as csv_file:
        writer = csv.writer(csv_file, lineterminator="\n")
        if not csv_file.tell():
            writer.writerow(FIELDS)
        for result in run_parallel_as_completed(run, tasks, workers=args.workers):
            writer.writerows(result[-1] if isinstance(result, tuple) else result)
            csv_file.flush()
            print("one more run is finished", flush=True)


def report(rows):
    """Average, standard deviation, minimum and maximum of every fusion on the test data"""
    print("| Classifiers | Features | Vote | Validation | Test | Std | Min | Max |\n|---|---|---|---|---|---|---|---|")
    for fusion in dict.fromkeys(row["fusion"] for row in sorted(rows, key=lambda row: row["fusion"].count("+"))):
        for features in ("all", "GA"):
            for vote in VOTES[:2] if features == "all" else VOTES:  # all weights are 1 with all features
                values = {part: [float(row["accuracy"]) for row in rows if (
                    row["fusion"], row["features"], row["vote"], row["data"]) == (fusion, features, vote, part)]
                    for part in ("validation", "test")}
                test = values["test"]
                print(f"| {fusion} | {features} | {vote} | {mean(values['validation']):.3f} | {mean(test):.3f} | "
                      f"{stdev(test) if len(test) > 1 else 0:.3f} | {min(test):.3f} | {max(test):.3f} |")
    counts = {(row["fusion"], row["seed"]): len(row["chosen"].split()) for row in rows if row["features"] == "GA"}
    print(f"\nChosen features: {mean(counts.values()):.1f} on average, {min(counts.values())} to "
          f"{max(counts.values())}, in {len(counts)} runs")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("part", choices=("single", "ga", "report"))
    parser.add_argument("--fusion", nargs="+", default=FUSIONS, help="e.g. AB+DT+LR; names: " + " ".join(CLASSIFIERS))
    parser.add_argument("--seeds", nargs="+", type=int, default=SEEDS)
    parser.add_argument("--training", type=int, default=TRAINING, help="training rows for the GA")
    parser.add_argument("--generations", type=int, default=GENERATIONS)
    parser.add_argument("--workers", type=int)
    parser.add_argument("--csv", type=Path, default=Path("feature_selection_2018_results.csv"))
    args = parser.parse_args()
    if args.part == "single":
        single(args.workers)
        return
    if args.part == "ga":
        run_ga(args)
    report(read_results(args.csv))


if __name__ == "__main__":
    main()
