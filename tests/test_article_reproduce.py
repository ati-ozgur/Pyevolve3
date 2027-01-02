import csv
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path
from statistics import mean

import pytest

FOLDER = Path(__file__).resolve().parent.parent / "articleReproduce" / "eebs_2025"
sys.path.insert(0, str(FOLDER))

import article_selectors as selectors  # noqa: E402
import report  # noqa: E402
import run  # noqa: E402


class Individual:
    def __init__(self, score):
        self.score = score


class Population(list):
    sorted = True


def _population(size=10):
    return Population(Individual(float(score)) for score in range(100, 100 + size))


@pytest.mark.parametrize("weights", [selectors.exponential_weights, selectors.linear_weights, selectors.split_weights,
                                     selectors.new_tournament_weights])
def test_the_probabilities_of_the_article_add_up_to_1(weights):
    assert sum(weights(80)) == pytest.approx(1)


def test_weights_of_the_equations():
    assert sum(selectors.split_weights(80)[:40]) == pytest.approx(0.7)
    assert selectors.linear_weights(80)[0] * 80 == pytest.approx(1.1)
    assert selectors.linear_weights(80)[-1] * 80 == pytest.approx(0.9)
    assert selectors.fitness_weights([1, 2, 4]) == pytest.approx([4 / 7, 2 / 7, 1 / 7])


@pytest.mark.parametrize("name", run.SELECTORS)
def test_every_selector_of_the_article_returns_individuals(name):
    random.seed(1)
    population = _population()
    select = selectors.article_selector(name)
    assert all(select(population, popID=0) in population for _ in range(200))


def test_binary_tournament_has_the_probabilities_of_equation_2():
    random.seed(1)
    population = _population(4)
    counts = Counter(selectors.select_tournament(population).score for _ in range(20000))
    for index, individual in enumerate(population):
        rank = 4 - index
        assert counts[individual.score] / 20000 == pytest.approx((rank ** 2 - (rank - 1) ** 2) / 16, abs=0.015)


def test_eebs_starts_with_the_worst_80_percent_in_every_run():
    population = _population()
    for _ in range(50):
        assert selectors.article_selector("EEBS")(population, popID=0) in population[2:]


def test_shards_have_every_run_once():
    shards = [run.make_tasks(run.parse_args(["--shard", f"{number}/7"])) for number in range(1, 8)]
    tasks = [task for shard in shards for task in shard]
    assert len(tasks) == len(set(tasks)) == 37800


def test_published_results_give_the_averages_of_table_5():
    published = report.read_results([report.PUBLISHED])
    assert len(published) == 3 * 30 * 7
    assert all(len(runs) == 30 for runs in published.values())
    averages = {("gr21", "SRS"): 2844.90, ("gr21", "FPS"): 2827.50, ("berlin52", "EEBS"): 9174.13,
                ("pr76", "TS"): 189275.32}
    for (problem, selector), average in averages.items():
        assert mean(published["PMX", problem, selector, "code"].values()) == pytest.approx(average, abs=0.01)


def test_report_compares_the_versions(tmp_path):
    published = report.read_results([report.PUBLISHED])
    with open(tmp_path / "results.csv", "w", newline="") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(run.FIELDS)
        for problem in ("gr21", "ftv33"):
            for selector in run.SELECTORS:
                for seed, best in published["PMX", problem, selector, "code"].items():
                    changed = best + 1 if (seed, selector) == (1001, "TS") else best
                    writer.writerow(["PMX", problem, selector, "code", seed, changed, 1])
                    writer.writerow(["PMX", problem, selector, "article", seed, best * (1 + (selector == "SRS")), 1])
    report.write_report([tmp_path / "results.csv"], tmp_path / "report")
    text = (tmp_path / "report" / "report.md").read_text(encoding="utf-8")
    assert "418 of 420 runs" in text
    assert "| PMX | gr21 | TS | 1001 |" in text
    assert "| SRS | 0 (0) | 2 (2) | 0 | +100.0% |" in text
    with open(tmp_path / "report" / "comparison.csv", newline="") as csv_file:
        rows = {(row["problem"], row["selector"]): row for row in csv.DictReader(csv_file)}
    assert len(rows) == 14
    assert float(rows["gr21", "SRS"]["change_percent"]) == 100


def _has_engine():
    command = ["git", "-C", str(FOLDER), "cat-file", "-e", run.ENGINE_COMMIT + "^{commit}"]
    return subprocess.run(command, capture_output=True, check=False).returncode == 0


@pytest.mark.skipif(not _has_engine(), reason="a clone without the whole history does not have the code of 2024")
def test_the_code_of_2024_repeats_the_published_runs(tmp_path):
    pytest.importorskip("numpy")  # a module of 2024 imports it
    results = tmp_path / "results.csv"
    command = [sys.executable, str(FOLDER / "run.py"), "--problem", "br17", "gr21", "--crossover", "PMX", "--seeds",
               "1002", "--version", "code", "--workers", "2", "--csv", str(results)]
    subprocess.run(command, check=True, cwd=tmp_path, capture_output=True)
    equal, different = report.check_reruns(report.read_results([results]), report.read_results([report.PUBLISHED]))
    assert (equal, different) == (14, [])
