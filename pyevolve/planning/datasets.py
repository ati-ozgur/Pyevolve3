"""Bundled TSPLIB (TSP) and CVRP problem instances.

The instances ship inside the package under ``pyevolve/planning/data``:

- ``data/tsp/<name>.tsp`` (plus a few ``.opt.tour`` optimal tours)
- ``data/vrp/small/<name>.vrp`` and ``data/vrp/big/<name>.vrp``

They are parsed by :mod:`pyevolve.planning.tsplib` (no third-party dependency).
"""

from importlib.resources import files

from pyevolve.planning.tsplib import parse_tsplib


DATA_ROOT = files("pyevolve.planning") / "data"


def _resource(*parts):
    resource = DATA_ROOT.joinpath(*parts)
    if not resource.is_file():
        raise FileNotFoundError(f"Bundled dataset not found: {'/'.join(parts)}")
    return resource


def list_tsp_problems():
    """Return the sorted names of all bundled TSP instances (without ``.tsp``)."""
    return sorted(
        entry.name[: -len(".tsp")]
        for entry in DATA_ROOT.joinpath("tsp").iterdir()
        if entry.name.endswith(".tsp")
    )


def list_vrp_problems(size="small"):
    """Return the sorted names of bundled CVRP instances; ``size`` is ``"small"`` or ``"big"``."""
    return sorted(
        entry.name[: -len(".vrp")]
        for entry in DATA_ROOT.joinpath("vrp", size).iterdir()
        if entry.name.endswith(".vrp")
    )


def load_tsp_problem(problem_name):
    """Load a bundled TSP/ATSP instance as a :class:`~pyevolve.planning.tsplib.TsplibProblem`."""
    return parse_tsplib(_resource("tsp", f"{problem_name}.tsp").read_text())


def load_vrp_problem(problem_name, size="small"):
    """Load a bundled CVRP instance as a :class:`~pyevolve.planning.tsplib.TsplibProblem`.

    The problem also has ``vehicles`` and ``distance`` (max route length) when the file defines them.
    Non-standard files (Golden_*, Li_*) are normalized: the depot becomes node ``0`` with demand ``0`` and distances are exact (unrounded) Euclidean.
    """  # noqa: E501
    return parse_tsplib(_resource("vrp", size, f"{problem_name}.vrp").read_text())
