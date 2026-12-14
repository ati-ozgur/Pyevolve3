"""
Loaders of experiment results as score records, for comparing algorithms over several problems.

Results are read as *records* ``(problem, algorithm, score)``:

- from the SQLite statistics database of ``DBAdapters.DBSQLite`` or the CSV file of ``DBAdapters.DBFileCSV``: one record per run (identify), the score is the best raw score at the last recorded generation and the identify names the algorithm and the problem, ``"<algorithm>@<problem>"`` with an optional ``"#<run>"`` suffix, e.g. ``"PMX@berlin52#3"``;
- from a long-format CSV file with a header row containing (at least) the columns ``problem``, ``algorithm`` and ``score``, e.g. the ``results.csv`` written by ``pyevolve.planning.run_tsp``.

``build_score_table`` turns the records into the ``{problem: {algorithm: score}}`` table that ``pyevolve.statistical_tests`` and ``pyevolve.cd_diagram`` take.
"""  # noqa: E501

import csv
import fnmatch
import sqlite3
import statistics as _statistics
from collections import namedtuple

from . import Consts

# Column order of a DBFileCSV row: identify, generation, then Statistics.asTuple()
DB_CSV_COLUMNS = ("identify", "generation", "rawMax", "rawMin", "rawAve", "rawDev", "rawVar",
                  "fitMax", "fitMin", "fitAve")

DEFAULT_IDENTIFY_SEPARATOR = "@"
RUN_SEPARATOR = "#"

ScoreRecord = namedtuple("ScoreRecord", ["problem", "algorithm", "score"])


def default_score_column(minimize):
    """The statistics column holding the best raw score: ``rawMin`` when minimizing, else ``rawMax``."""
    return "rawMin" if minimize else "rawMax"


def parse_identify(identify, separator=DEFAULT_IDENTIFY_SEPARATOR):
    """Split an identify into ``(algorithm, problem)``.

    ``"PMX@berlin52#3"`` gives ``("PMX", "berlin52")``: the run suffix after the last ``"#"`` is dropped.
    Returns ``None`` when the separator is missing.

    ### Parameters

    - `identify`: the identify of a run
    - `separator`: the text between algorithm and problem
    """
    if separator not in identify:
        return None
    algorithm, problem = identify.split(separator, 1)
    if RUN_SEPARATOR in problem:
        problem = problem.rsplit(RUN_SEPARATOR, 1)[0]
    algorithm, problem = algorithm.strip(), problem.strip()
    if not algorithm or not problem:
        return None
    return algorithm, problem


def _matches(name, patterns):
    """True if *patterns* is empty or *name* matches one of the glob patterns."""
    return not patterns or any(fnmatch.fnmatchcase(name, pattern) for pattern in patterns)


def _records_from_identify_scores(identify_scores, separator, patterns):
    """Turn ``{identify: score}`` into records; identifies without the separator are skipped."""
    records = []
    skipped = []
    for identify, score in identify_scores.items():
        if not _matches(identify, patterns):
            continue
        parsed = parse_identify(identify, separator)
        if parsed is None:
            skipped.append(identify)
            continue
        algorithm, problem = parsed
        records.append(ScoreRecord(problem, algorithm, float(score)))
    if skipped:
        print("Skipped %d identify value(s) without the '%s' separator: %s"
              % (len(skipped), separator, ", ".join(sorted(skipped))))
    return records


def load_scores_sqlite(dbfile, minimize=False, separator=DEFAULT_IDENTIFY_SEPARATOR, patterns=None,
                       score_column=None):
    """Read one score per run from a ``DBAdapters.DBSQLite`` database.

    The score of a run is *score_column* at its last recorded generation.

    ### Parameters

    - `dbfile`: path of the SQLite database (``pyevolve.db``)
    - `minimize`: when ``score_column`` is ``None``, use ``rawMin`` instead of ``rawMax``
    - `separator`: separator between algorithm and problem in the identify
    - `patterns`: optional list of glob patterns; only matching identify values are used
    - `score_column`: the statistics column to use, e.g. ``"rawAve"``

    ### Returns

    A list of ``ScoreRecord(problem, algorithm, score)``.
    """
    column = score_column or default_score_column(minimize)
    if column not in DB_CSV_COLUMNS[2:]:
        raise ValueError("Unknown statistics column '%s', use one of: %s"
                         % (column, ", ".join(DB_CSV_COLUMNS[2:])))
    table = Consts.CDefSQLiteDBTable
    conn = sqlite3.connect(dbfile)
    try:
        rows = conn.execute(
            "select s.identify, s.%s from %s s join "
            "(select identify, max(generation) as last_generation from %s group by identify) m "
            "on s.identify = m.identify and s.generation = m.last_generation" % (column, table, table)
        ).fetchall()
    finally:
        conn.close()
    return _records_from_identify_scores(dict(rows), separator, patterns)


def _sniff_dialect(sample):
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        return csv.excel


def load_scores_csv(filename, minimize=False, separator=DEFAULT_IDENTIFY_SEPARATOR, patterns=None,  # noqa: PLR0913
                    score_column=None, algorithm_column="algorithm", problem_column="problem"):
    """Read scores from a CSV file, either long format or ``DBAdapters.DBFileCSV`` format.

    - **Long format**: a header row with the problem, algorithm and score columns (``problem``, ``algorithm``, ``score`` by default; other columns are ignored).
      Delimiter ``,``, ``;`` or tab.
      Every row is one record; *patterns* filter the algorithm names.
    - **DBFileCSV format**: ``;``-separated rows without a header, ``identify;generation;rawMax;rawMin;...``.
      As for ``load_scores_sqlite``, every identify gives one record with the score at its last generation.

    ### Parameters

    - `filename`: path of the CSV file
    - `minimize`: DBFileCSV format only: when ``score_column`` is ``None`` use ``rawMin``, else ``rawMax``
    - `separator`: DBFileCSV format only: separator between algorithm and problem in the identify
    - `patterns`: optional list of glob patterns, matched against the identify (DBFileCSV format) or the algorithm (long format)
    - `score_column`: column holding the score (``"score"`` by default for the long format)
    - `algorithm_column`: long format only: column naming the algorithm, e.g. ``"crossover_method"``
    - `problem_column`: long format only: column naming the problem

    ### Returns

    A list of ``ScoreRecord(problem, algorithm, score)``.
    """  # noqa: E501
    with open(filename, newline="") as file:
        sample = file.read(4096)
        file.seek(0)
        reader = csv.reader(file, _sniff_dialect(sample))
        rows = [row for row in reader if row and any(cell.strip() for cell in row)]
    if not rows:
        return []

    header = [cell.strip() for cell in rows[0]]
    if problem_column in header or algorithm_column in header or "score" in header:
        return _records_from_long_csv(header, rows[1:], filename, score_column or "score",
                                      algorithm_column, problem_column, patterns)
    return _records_from_db_csv(rows, filename, minimize, separator, patterns, score_column)


def _records_from_long_csv(header, rows, filename, score_column, algorithm_column, problem_column, patterns):  # noqa: PLR0913
    missing = [name for name in (problem_column, algorithm_column, score_column) if name not in header]
    if missing:
        raise ValueError("CSV file '%s' has no column(s) %s; the header is: %s"
                         % (filename, ", ".join(missing), ", ".join(header)))
    problem_index = header.index(problem_column)
    algorithm_index = header.index(algorithm_column)
    score_index = header.index(score_column)
    records = []
    for line_number, row in enumerate(rows, start=2):
        try:
            problem = row[problem_index].strip()
            algorithm = row[algorithm_index].strip()
            score = float(row[score_index])
        except (IndexError, ValueError):
            raise ValueError("CSV file '%s', line %d: cannot read problem, algorithm and score from %r"
                             % (filename, line_number, row))
        if _matches(algorithm, patterns):
            records.append(ScoreRecord(problem, algorithm, score))
    return records


def _records_from_db_csv(rows, filename, minimize, separator, patterns, score_column):  # noqa: PLR0913
    column = score_column or default_score_column(minimize)
    if column not in DB_CSV_COLUMNS[2:]:
        raise ValueError("Unknown statistics column '%s', use one of: %s"
                         % (column, ", ".join(DB_CSV_COLUMNS[2:])))
    score_index = DB_CSV_COLUMNS.index(column)
    last = {}  # identify -> (generation, score)
    for line_number, row in enumerate(rows, start=1):
        try:
            identify = row[0]
            generation = int(row[1])
            score = float(row[score_index])
        except (IndexError, ValueError):
            raise ValueError("CSV file '%s', line %d is neither a DBFileCSV row (identify;generation;stats...) "
                             "nor is there a header row with problem, algorithm and score columns" %
                             (filename, line_number))
        if identify not in last or generation >= last[identify][0]:
            last[identify] = (generation, score)
    return _records_from_identify_scores({identify: score for identify, (_, score) in last.items()},
                                         separator, patterns)


def load_scores(filename, **kwargs):
    """Read records from *filename*: CSV for ``.csv``/``.tsv``/``.txt`` files, else SQLite.

    The keyword arguments are passed to ``load_scores_csv`` or ``load_scores_sqlite``.
    """
    if filename.lower().endswith((".csv", ".tsv", ".txt")):
        return load_scores_csv(filename, **kwargs)
    kwargs.pop("algorithm_column", None)
    kwargs.pop("problem_column", None)
    return load_scores_sqlite(filename, **kwargs)


def build_score_table(records, aggregate="mean"):
    """Group the records into ``{problem: {algorithm: score}}``.

    Repeated runs of the same algorithm on the same problem are combined.

    ### Parameters

    - `records`: iterable of ``(problem, algorithm, score)``
    - `aggregate`: ``"mean"`` or ``"median"`` of the repeated runs
    """
    functions = {"mean": _statistics.fmean, "median": _statistics.median}
    if aggregate not in functions:
        raise ValueError("aggregate must be one of: %s" % ", ".join(functions))
    grouped = {}
    for problem, algorithm, score in records:
        grouped.setdefault(problem, {}).setdefault(algorithm, []).append(score)
    return {problem: {algorithm: functions[aggregate](scores) for algorithm, scores in by_algorithm.items()}
            for problem, by_algorithm in grouped.items()}
