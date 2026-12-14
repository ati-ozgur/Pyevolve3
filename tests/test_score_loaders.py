import csv
import os
import sqlite3
import tempfile
from unittest import TestCase

from pyevolve import Consts, score_loaders


def stats_row(raw_max, raw_min):
    """Statistics values in ``Statistics.asTuple()`` order."""
    return (raw_max, raw_min, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)


# identify -> [(generation, rawMax, rawMin)]
RUNS = {
    "A@p1#1": [(0, 9.0, 5.0), (10, 9.0, 1.0)],
    "A@p1#2": [(0, 9.0, 5.0), (10, 9.0, 3.0)],
    "B@p1": [(0, 9.0, 6.0), (10, 9.0, 4.0)],
    "A@p2": [(0, 9.0, 7.0), (10, 9.0, 6.0)],
    "B@p2": [(0, 9.0, 8.0), (10, 9.0, 2.0)],
    "no_separator": [(0, 9.0, 1.0)],
}


class LoadingTestCase(TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def path(self, name):
        return os.path.join(self.tmp.name, name)

    def write_sqlite(self):
        dbfile = self.path("pyevolve.db")
        conn = sqlite3.connect(dbfile)
        conn.execute("create table %s(identify text, generation integer, rawMax real, rawMin real, rawAve real, "
                     "rawDev real, rawVar real, fitMax real, fitMin real, fitAve real)" % Consts.CDefSQLiteDBTable)
        for identify, rows in RUNS.items():
            for generation, raw_max, raw_min in rows:
                conn.execute("insert into %s values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)" % Consts.CDefSQLiteDBTable,
                             (identify, generation) + stats_row(raw_max, raw_min))
        conn.commit()
        conn.close()
        return dbfile

    def write_db_csv(self):
        filename = self.path("pyevolve.csv")
        with open(filename, "w", newline="") as file:
            writer = csv.writer(file, delimiter=";")
            for identify, rows in RUNS.items():
                for generation, raw_max, raw_min in rows:
                    writer.writerow((identify, generation) + stats_row(raw_max, raw_min))
        return filename

    def test_parse_identify(self):
        self.assertEqual(score_loaders.parse_identify("PMX@berlin52#3"), ("PMX", "berlin52"))
        self.assertEqual(score_loaders.parse_identify("PMX@berlin52"), ("PMX", "berlin52"))
        self.assertEqual(score_loaders.parse_identify("PMX|eil51", "|"), ("PMX", "eil51"))
        self.assertIsNone(score_loaders.parse_identify("PMX_berlin52"))
        self.assertIsNone(score_loaders.parse_identify("@berlin52"))

    def check_db_records(self, records):
        self.assertEqual(sorted(records), sorted([
            score_loaders.ScoreRecord("p1", "A", 1.0), score_loaders.ScoreRecord("p1", "A", 3.0),
            score_loaders.ScoreRecord("p1", "B", 4.0), score_loaders.ScoreRecord("p2", "A", 6.0),
            score_loaders.ScoreRecord("p2", "B", 2.0),
        ]))

    def test_load_sqlite_uses_last_generation(self):
        self.check_db_records(score_loaders.load_scores(self.write_sqlite(), minimize=True))

    def test_load_db_csv_uses_last_generation(self):
        self.check_db_records(score_loaders.load_scores(self.write_db_csv(), minimize=True))

    def test_load_db_formats_score_column_and_patterns(self):
        for filename in (self.write_sqlite(), self.write_db_csv()):
            with self.subTest(filename=filename):
                records = score_loaders.load_scores(filename, patterns=["*@p2"])
                self.assertEqual(sorted(records), [score_loaders.ScoreRecord("p2", "A", 9.0),
                                                   score_loaders.ScoreRecord("p2", "B", 9.0)])
                with self.assertRaises(ValueError):
                    score_loaders.load_scores(filename, score_column="nope")

    def test_load_long_csv(self):
        filename = self.path("results.csv")
        with open(filename, "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(["problem", "algorithm", "crossover_method", "score"])
            writer.writerow(["eil51", "PMX+Swap", "PMX", "430.5"])
            writer.writerow(["eil51", "OX+Swap", "OX", "440"])
        self.assertEqual(score_loaders.load_scores(filename), [
            score_loaders.ScoreRecord("eil51", "PMX+Swap", 430.5), score_loaders.ScoreRecord("eil51", "OX+Swap", 440.0),
        ])
        self.assertEqual(score_loaders.load_scores(filename, algorithm_column="crossover_method", patterns=["O*"]),
                         [score_loaders.ScoreRecord("eil51", "OX", 440.0)])
        with self.assertRaises(ValueError):
            score_loaders.load_scores(filename, algorithm_column="mutation_method")

    def test_build_score_table_aggregates_runs(self):
        records = score_loaders.load_scores(self.write_sqlite(), minimize=True)
        self.assertEqual(score_loaders.build_score_table(records), {"p1": {"A": 2.0, "B": 4.0},
                                                                 "p2": {"A": 6.0, "B": 2.0}})
        records.append(score_loaders.ScoreRecord("p1", "A", 10.0))
        self.assertEqual(score_loaders.build_score_table(records, "median")["p1"]["A"], 3.0)
        with self.assertRaises(ValueError):
            score_loaders.build_score_table(records, "max")
