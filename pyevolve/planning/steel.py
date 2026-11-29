"""Convert steel slab data (CSV) into TSPLIB ``.tsp`` files.

Sequencing slabs on a caster/rolling mill is a TSP: every slab is a node and the edge weight from slab ``a`` to
slab ``b`` is the cost of processing ``b`` directly after ``a`` (width change, thickness change, steel grade
change, ...).
The bundled CSV files in ``pyevolve/planning/data/steel`` have one slab per row with the columns
``width, thickness_end, carbon_content, weight, piece_id, carbon_group, mold_group, job_id``.

The conversion is pluggable through the *transition cost* function ``cost(from_slab, to_slab) -> number``,
where a slab is a dict of one CSV row (numeric columns converted to numbers):

- :func:`simple_transition_cost` is the default (weighted absolute differences plus group-change penalties)
- :func:`make_simple_transition_cost` builds the same cost with other weights
- :func:`widening_transition_cost` (asymmetric) is the simple cost, but widening the next slab costs more than
  narrowing it; :func:`make_widening_transition_cost` sets the factor and weights
- any other function with that signature can be passed as ``cost``, or registered by name in
  :data:`TRANSITION_COSTS`; a cost that needs the whole slab set (e.g. for normalization) can be built by a
  factory that takes the slabs and returns the cost function

Symmetric costs are written as ``TYPE: TSP`` with an ``UPPER_ROW`` matrix, asymmetric ones as ``TYPE: ATSP``
with a ``FULL_MATRIX``.
Either way the result is read back by :func:`pyevolve.planning.tsplib.parse_tsplib` (nodes ``0..n-1`` in CSV row
order).

Command line::

    python -m pyevolve.planning.steel slabs.csv [-o slabs.tsp] [--cost simple|widening]
"""

import argparse
import csv
import io
from pathlib import Path

from pyevolve.planning.tsplib import nint

__all__ = [
    "SIMPLE_COST_WEIGHTS",
    "TRANSITION_COSTS",
    "convert_slab_csv_to_tsp",
    "make_simple_transition_cost",
    "make_widening_transition_cost",
    "read_slabs",
    "simple_transition_cost",
    "slabs_to_tsp",
    "transition_matrix",
    "widening_transition_cost",
]


def _convert(value):
    """Turn a CSV cell into an ``int`` or ``float`` when possible, else keep the string.

    Cells with ``_`` stay strings: Python would read ``"1_10"`` (a ``piece_id``) as the number ``110``.
    """
    if "_" in value:
        return value
    for number_type in (int, float):
        try:
            return number_type(value)
        except ValueError:
            pass
    return value


def read_slabs(source):
    """Read slab rows from a CSV file path, or from a file object, into a list of dicts.

    Numeric cells become ``int``/``float``; others (e.g. ``piece_id`` like ``"1_10"``) stay strings.
    """
    if isinstance(source, (str, Path)):
        with open(source, newline="") as handle:
            return read_slabs(handle)
    return [{key: _convert(value) for key, value in row.items()} for row in csv.DictReader(source)]


#: Default weights of :func:`make_simple_transition_cost`.
SIMPLE_COST_WEIGHTS = {
    "width": 1.0,
    "thickness": 100.0,
    "carbon_content": 1000.0,
    "carbon_group_change": 500.0,
    "mold_group_change": 500.0,
}


def make_simple_transition_cost(round=nint, **weights):
    """Return a symmetric cost: weighted absolute differences plus a penalty for each group change.

    ``cost = width * |dw| + thickness * |dt| + carbon_content * |dc|
    + carbon_group_change * [carbon groups differ] + mold_group_change * [mold groups differ]``,
    rounded with ``round`` (TSPLIB's ``nint`` by default; pass ``round=None`` to keep floats).
    ``weights`` override entries of :data:`SIMPLE_COST_WEIGHTS`.
    The default weights only bring the columns to a similar scale (width in mm ~ hundreds, thickness in mm ~
    units, carbon in % ~ tenths); they are a starting point, not a calibrated plant model.
    """
    unknown = set(weights) - set(SIMPLE_COST_WEIGHTS)
    if unknown:
        raise TypeError(f"unknown weight(s) {sorted(unknown)}; known: {sorted(SIMPLE_COST_WEIGHTS)}")
    w = {**SIMPLE_COST_WEIGHTS, **weights}

    def cost(from_slab, to_slab):
        value = (
            w["width"] * abs(from_slab["width"] - to_slab["width"])
            + w["thickness"] * abs(from_slab["thickness_end"] - to_slab["thickness_end"])
            + w["carbon_content"] * abs(from_slab["carbon_content"] - to_slab["carbon_content"])
            + w["carbon_group_change"] * (from_slab["carbon_group"] != to_slab["carbon_group"])
            + w["mold_group_change"] * (from_slab["mold_group"] != to_slab["mold_group"])
        )
        return value if round is None else round(value)

    cost.__name__ = cost.__qualname__ = "simple_transition_cost"
    return cost


#: Default transition cost (see :func:`make_simple_transition_cost` for the weights).
simple_transition_cost = make_simple_transition_cost()


def make_widening_transition_cost(widening_factor=3.0, round=nint, **weights):
    """Return an asymmetric cost: the simple cost, with the width term multiplied by ``widening_factor``
    when the next slab is wider than the current one.

    Going from wide to narrow slabs is the easy direction on a caster/rolling mill, so a factor above 1 makes
    the optimizer prefer descending widths (``widening_factor=1`` gives back the simple, symmetric cost).
    ``round`` and ``weights`` are as in :func:`make_simple_transition_cost`.
    """
    base = make_simple_transition_cost(round=None, **weights)
    width_weight = {**SIMPLE_COST_WEIGHTS, **weights}["width"]
    extra_per_mm = (widening_factor - 1) * width_weight

    def cost(from_slab, to_slab):
        widening = max(0, to_slab["width"] - from_slab["width"])
        value = base(from_slab, to_slab) + extra_per_mm * widening
        return value if round is None else round(value)

    cost.__name__ = cost.__qualname__ = "widening_transition_cost"
    return cost


#: Default asymmetric transition cost (widening costs 3x narrowing, see :func:`make_widening_transition_cost`).
widening_transition_cost = make_widening_transition_cost()

#: Named transition costs usable from the command line or by string in :func:`slabs_to_tsp`.
TRANSITION_COSTS = {
    "simple": simple_transition_cost,
    "widening": widening_transition_cost,
}


def _resolve_cost(cost):
    if callable(cost):
        return cost
    try:
        return TRANSITION_COSTS[cost]
    except KeyError:
        raise ValueError(f"unknown transition cost {cost!r}; known: {sorted(TRANSITION_COSTS)}") from None


def transition_matrix(slabs, cost=simple_transition_cost):
    """Return the full ``n x n`` matrix ``[[cost(a, b) for b in slabs] for a in slabs]`` (diagonal 0)."""
    cost = _resolve_cost(cost)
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
    cost = _resolve_cost(cost)
    slabs = read_slabs(csv_path)
    if comment is None:
        comment = f"{len(slabs)} slabs from {csv_path.name}, transition cost {getattr(cost, '__name__', cost)}"
    with open(tsp_path, "w") as out:
        slabs_to_tsp(slabs, cost, name or csv_path.stem, comment, out)
    return tsp_path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Convert steel slab CSV files into TSPLIB .tsp files.")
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


if __name__ == "__main__":
    main()
