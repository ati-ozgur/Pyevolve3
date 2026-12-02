"""Convert steel slab data into TSPLIB ``.tsp`` files.

Sequencing slabs on a caster/rolling mill is a TSP: every slab is a node and the edge weight from slab ``a`` to slab ``b`` is the cost of processing ``b`` directly after ``a``, given by a transition cost from :mod:`pyevolve.planning.steel.costs`.

Symmetric costs are written as ``TYPE: TSP`` with an ``UPPER_ROW`` matrix, asymmetric ones as ``TYPE: ATSP`` with a ``FULL_MATRIX``.
Either way the result is read back by :func:`pyevolve.planning.tsplib.parse_tsplib` (nodes ``0..n-1`` in CSV row order).

Command line::

    python -m pyevolve.planning.steel slabs.csv [-o slabs.tsp] [--cost simple|widening|combined_penalty|...]
"""  # noqa: E501

import argparse
import io
from pathlib import Path

from pyevolve.planning.steel.costs import TRANSITION_COSTS, resolve_cost, simple_transition_cost
from pyevolve.planning.steel.slabs import read_slabs

__all__ = [
    "convert_slab_csv_to_tsp",
    "main",
    "slabs_to_tsp",
    "transition_matrix",
]


def transition_matrix(slabs, cost=simple_transition_cost):
    """Return the full ``n x n`` matrix ``[[cost(a, b) for b in slabs] for a in slabs]`` (diagonal 0)."""
    cost = resolve_cost(cost)
    return [[0 if i == j else cost(a, b) for j, b in enumerate(slabs)] for i, a in enumerate(slabs)]


def _is_symmetric(matrix):
    return all(matrix[i][j] == matrix[j][i] for i in range(len(matrix)) for j in range(i + 1, len(matrix)))


def _format_number(value):
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def slabs_to_tsp(slabs, cost=simple_transition_cost, name="steel", comment="", out=None):
    """Write the slabs as a TSPLIB problem with ``EXPLICIT`` edge weights computed by ``cost``.

    ``cost`` is a function ``cost(from_slab, to_slab)`` or a key of :data:`TRANSITION_COSTS`.
    The output goes to the file object ``out``; without one the TSPLIB text is returned.
    """
    if len(slabs) < 2:
        raise ValueError("need at least two slabs")
    matrix = transition_matrix(slabs, cost)
    symmetric = _is_symmetric(matrix)
    if out is None:
        buffer = io.StringIO()
        slabs_to_tsp(slabs, cost, name, comment, buffer)
        return buffer.getvalue()

    size = len(matrix)
    out.write(f"NAME: {name}\n")
    out.write(f"TYPE: {'TSP' if symmetric else 'ATSP'}\n")
    if comment:
        out.write(f"COMMENT: {comment}\n")
    out.write(f"DIMENSION: {size}\n")
    out.write("EDGE_WEIGHT_TYPE: EXPLICIT\n")
    out.write(f"EDGE_WEIGHT_FORMAT: {'UPPER_ROW' if symmetric else 'FULL_MATRIX'}\n")
    out.write("EDGE_WEIGHT_SECTION\n")
    for i, row in enumerate(matrix):
        values = row[i + 1:] if symmetric else row
        if values:
            out.write(" ".join(_format_number(value) for value in values) + "\n")
    out.write("EOF\n")
    return None


def convert_slab_csv_to_tsp(csv_path, tsp_path=None, cost=simple_transition_cost, name=None, comment=None):
    """Convert one slab CSV file into a ``.tsp`` file and return the path written.

    ``tsp_path`` defaults to the CSV path with a ``.tsp`` suffix, ``name`` to the CSV file stem.
    """
    csv_path = Path(csv_path)
    tsp_path = Path(tsp_path) if tsp_path is not None else csv_path.with_suffix(".tsp")
    cost = resolve_cost(cost)
    slabs = read_slabs(csv_path)
    if comment is None:
        comment = f"{len(slabs)} slabs from {csv_path.name}, transition cost {getattr(cost, '__name__', cost)}"
    with open(tsp_path, "w") as out:
        slabs_to_tsp(slabs, cost, name or csv_path.stem, comment, out)
    return tsp_path


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m pyevolve.planning.steel",
                                     description="Convert steel slab CSV files into TSPLIB .tsp files.")
    parser.add_argument("csv_files", nargs="+", type=Path, help="slab CSV file(s)")
    parser.add_argument("-o", "--output", type=Path,
                        help="output .tsp file (one input) or directory (default: next to each CSV)")
    parser.add_argument("--cost", default="simple", choices=sorted(TRANSITION_COSTS), help="transition cost")
    args = parser.parse_args(argv)

    for csv_path in args.csv_files:
        tsp_path = args.output
        if tsp_path is not None and (tsp_path.is_dir() or len(args.csv_files) > 1):
            tsp_path = tsp_path / csv_path.with_suffix(".tsp").name
        print(convert_slab_csv_to_tsp(csv_path, tsp_path, cost=args.cost))
