import importlib.util
from pathlib import Path

import pytest

numpy = pytest.importorskip("numpy")
pytest.importorskip("sklearn")

ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "articleReproduce" / "feature_selection_2018"
spec = importlib.util.spec_from_file_location("feature_selection_2018", FOLDER / "run.py")
article = importlib.util.module_from_spec(spec)
spec.loader.exec_module(article)


@pytest.fixture
def data():
    """Invented data: only feature 2 says if a connection is an attack"""
    generator = numpy.random.default_rng(1)
    parts = {}
    for name, rows in (("training", 60), ("validation", 40), ("test", 50)):
        features = generator.random((rows, article.FEATURES))
        parts[name] = features, features[:, 2] > 0.5
    return parts


def test_the_genome_has_the_features_and_the_weights():
    bits = [0] * article.FEATURES + [1, 0, 1, 0] + [0, 0, 0, 1]
    bits[1] = bits[40] = 1
    assert article.read_genome(bits, 2) == ((1, 40), [10, 1])


def test_the_three_votes():
    probability = numpy.array([[0.9, 0.9], [0.4, 0.3], [0.4, 0.1]])
    attack = numpy.array([True, True])
    assert article.accuracy(probability, [1, 1, 1], attack, "simple") == 0
    assert article.accuracy(probability, [1, 1, 1], attack, "probability") == 0.5
    assert article.accuracy(probability, [9, 1, 1], attack, "weighted") == 1
    assert article.accuracy(probability, [0, 0, 0], attack) == 0


def test_the_ga_finds_the_useful_feature(data):
    chosen, weights = article.evolve(["DT", "NB"], data, seed=1, generations=8, population=10)
    assert 2 in chosen
    assert any(weights)


def test_a_run_has_one_row_for_every_vote(data, monkeypatch):
    monkeypatch.setattr(article, "split", lambda seed, rows: data)
    rows = article.run("DT+NB", 1, 60, generations=2, population=6)
    assert len(rows) == 2 * 2 * 3
    assert all(len(row) == len(article.FIELDS) for row in rows)


def test_the_page_has_the_numbers_of_the_results_file(capsys):
    article.report(article.read_results(FOLDER / "results.csv"))
    lines = capsys.readouterr().out
    page = (ROOT / "docs" / "source" / "articles" / "feature_selection_2018.qmd").read_text(encoding="utf-8")
    tests = {}
    for line in lines.splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if cells[0] in article.FUSIONS:
            tests[tuple(cells[:3])] = cells[4], cells[7]
    for fusion in article.FUSIONS:
        average, best = tests[fusion, "GA", "weighted"]
        assert f"| {fusion.replace('+', ', ')} | {average} | {best} |" in page
    group = "AB+DT+LR+KNN"
    for vote in ("simple", "probability"):
        assert f"| {tests[group, 'all', vote][0]} | {tests[group, 'GA', vote][0]} |" in page
    assert "Chosen features: 19.5 on average, 15 to 26, in 24 runs" in lines
