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
- :func:`width_penalty_transition_cost` (asymmetric) scores only the width jump, with the stepwise penalty table
  :data:`WIDTH_PENALTY_TABLE` (points per inward jump in inches, from Kosiba, Wright & Cobbs 1992);
  :func:`make_width_penalty_cost` configures it
- :func:`thickness_penalty_transition_cost` (asymmetric) scores only the end thickness jump with
  :data:`THICKNESS_UP_PENALTY_TABLE` / :data:`THICKNESS_DOWN_PENALTY_TABLE` (the article's gauge table);
  :func:`make_thickness_penalty_cost` configures it
- :func:`hardness_penalty_transition_cost` (symmetric) scores only the hardness change, measured by carbon
  content, with :data:`HARDNESS_PENALTY_TABLE` (same article); :func:`make_hardness_penalty_cost` configures it
- :func:`combined_penalty_transition_cost` (asymmetric) is the article's total penalty: width + thickness + hardness;
  :func:`make_combined_penalty_cost` sets the weights or swaps the parts, :func:`weighted_sum_cost` adds any costs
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
import bisect
import csv
import io
from pathlib import Path

from pyevolve.planning.tsplib import nint

__all__ = [
    "THICKNESS_DOWN_PENALTY_TABLE",
    "THICKNESS_UP_PENALTY_TABLE",
    "HARDNESS_PENALTY_TABLE",
    "PENALTY_COST_WEIGHTS",
    "SIMPLE_COST_WEIGHTS",
    "TRANSITION_COSTS",
    "carbon_points",
    "combined_penalty_transition_cost",
    "convert_slab_csv_to_tsp",
    "thickness_penalty_transition_cost",
    "make_simple_transition_cost",
    "make_thickness_penalty_cost",
    "hardness_penalty_transition_cost",
    "make_combined_penalty_cost",
    "make_hardness_penalty_cost",
    "make_widening_transition_cost",
    "make_width_penalty_cost",
    "read_slabs",
    "simple_transition_cost",
    "slabs_to_tsp",
    "table_penalty",
    "transition_matrix",
    "weighted_sum_cost",
    "WIDTH_PENALTY_TABLE",
    "widening_transition_cost",
    "width_jump_penalty",
    "width_penalty_transition_cost",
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

#: Penalty points for an inward (narrowing) width jump: ``(upper bound in inches, points)``, ascending.
#: Source: Table 1 "Width penalty structure" in E. D. Kosiba, J. R. Wright, A. E. Cobbs, "Discrete event
#: sequencing as a traveling salesman problem", Computers in Industry 19(3), 1992, pp. 317-327
#: (hot strip mill scheduling formulated as a TSP).
#: A jump falls into the first row whose upper bound it does not exceed (0-1 in -> 1 point, 1-2 in -> 2, ...).
#: The source table prints 12-18 in -> 120, below 11-12 in -> 150; that looks like a typo, so 200 is used here
#: to keep the penalties increasing with the jump.
WIDTH_PENALTY_TABLE = (
    (1, 1),
    (2, 2),
    (3, 3),
    (4, 5),
    (5, 10),
    (6, 20),
    (7, 30),
    (8, 50),
    (9, 70),
    (10, 90),
    (11, 120),
    (12, 150),
    (18, 200),
    (30, 500),
    (50, 1000),
)

MM_PER_INCH = 25.4


def table_penalty(jump, table, beyond=None, what="jump"):
    """Return the points of ``jump`` (>= 0) in a stepwise ``table`` of ``(upper bound, points)`` rows.

    The jump falls into the first row whose upper bound it does not exceed; a jump of exactly 0 costs 0.
    A jump above the last bound costs ``beyond``; with ``beyond=None`` it raises ``ValueError``.
    """
    if jump < 0:
        raise ValueError(f"{what} must not be negative, got {jump}")
    if jump == 0:
        return 0
    bounds = [bound for bound, _ in table]
    row = bisect.bisect_left(bounds, jump)
    if row == len(table):
        if beyond is None:
            raise ValueError(f"{what} of {jump:.4f} in is beyond the penalty table (max {bounds[-1]} in)")
        return beyond
    return table[row][1]


def width_jump_penalty(jump_inches, table=WIDTH_PENALTY_TABLE, beyond=None):
    """Return the penalty points of a width jump of ``jump_inches`` (>= 0) from ``table``.

    A jump of exactly 0 (no width change) costs 0.
    A jump above the last bound costs ``beyond``; with ``beyond=None`` it raises ``ValueError``.
    """
    return table_penalty(jump_inches, table, beyond, what="width jump")


def make_width_penalty_cost(table=WIDTH_PENALTY_TABLE, outward_factor=3.0, units_per_inch=MM_PER_INCH, beyond=None):
    """Return a width-only cost using the stepwise penalty ``table`` (inward jumps, in inches).

    - inward jump (next slab narrower): ``width_jump_penalty(jump)``
    - outward jump (next slab wider): ``outward_factor * width_jump_penalty(jump)``; the table only defines
      inward jumps, so outward ones reuse it with a factor (a large factor practically forbids widening)
    - slab widths are divided by ``units_per_inch`` (the bundled data is in mm)

    Thickness, carbon and mold changes are ignored; add another cost to combine them, e.g.
    ``lambda a, b: width_cost(a, b) + make_simple_transition_cost(width=0)(a, b)``.
    """

    def cost(from_slab, to_slab):
        delta = (to_slab["width"] - from_slab["width"]) / units_per_inch
        penalty = width_jump_penalty(abs(delta), table, beyond)
        return outward_factor * penalty if delta > 0 else penalty

    cost.__name__ = cost.__qualname__ = "width_penalty_transition_cost"
    return cost


#: Width-penalty-table cost with the default settings of :func:`make_width_penalty_cost`.
width_penalty_transition_cost = make_width_penalty_cost()

#: Penalty points for an excess end thickness jump to a thicker slab: ``(upper bound in inches, points)``.
#: Source: Table 3 "Gauge penalty structure" (column "gauge jump up"; gauge is the end thickness) in
#: Kosiba, Wright & Cobbs 1992 (see
#: :data:`WIDTH_PENALTY_TABLE`). The table rows are 0.0001-0.0100, 0.0101-0.0200, ...; an excess between two
#: printed rows (e.g. 0.01005) falls into the higher row.
THICKNESS_UP_PENALTY_TABLE = (
    (0.0100, 3),
    (0.0200, 7),
    (0.0300, 12),
    (0.0400, 18),
    (0.0500, 25),
    (0.0600, 33),
    (0.0700, 42),
    (0.0800, 52),
    (0.1000, 66),
    (0.1500, 99),
    (0.9999, 199),
)

#: Penalty points for an excess end thickness jump to a thinner slab (Table 3, column "gauge jump down", twice the up
#: penalties).
THICKNESS_DOWN_PENALTY_TABLE = (
    (0.0100, 6),
    (0.0200, 14),
    (0.0300, 24),
    (0.0400, 36),
    (0.0500, 50),
    (0.0600, 66),
    (0.0700, 84),
    (0.0800, 104),
    (0.1000, 132),
    (0.1500, 198),
    (0.9999, 398),
)


def make_thickness_penalty_cost(up_table=THICKNESS_UP_PENALTY_TABLE, down_table=THICKNESS_DOWN_PENALTY_TABLE,
                                allowed_jump=0.0, units_per_inch=MM_PER_INCH, beyond=None):
    """Return an end-thickness-only cost using the stepwise penalty tables (excess jumps, in inches).

    The thickness is the slab's ``thickness_end`` (the article's gauge), divided by ``units_per_inch`` (the bundled
    data is in mm).
    Only the *excess* of a jump is penalized: ``excess = max(0, |jump| - allowed)``, where ``allowed_jump`` is a
    number of inches or a function ``allowed_jump(from_slab, to_slab) -> inches`` (e.g. a share of the current
    thickness).
    With the default ``allowed_jump=0.0`` the whole jump counts as excess.
    A thicker next slab is looked up in ``up_table``, a thinner one in ``down_table``.
    """
    allowance = allowed_jump if callable(allowed_jump) else (lambda from_slab, to_slab: allowed_jump)

    def cost(from_slab, to_slab):
        delta = (to_slab["thickness_end"] - from_slab["thickness_end"]) / units_per_inch
        excess = max(0.0, abs(delta) - allowance(from_slab, to_slab))
        table = up_table if delta > 0 else down_table
        return table_penalty(excess, table, beyond, what="excess thickness jump")

    cost.__name__ = cost.__qualname__ = "thickness_penalty_transition_cost"
    return cost


#: Thickness-penalty-table cost with the default settings of :func:`make_thickness_penalty_cost`.
thickness_penalty_transition_cost = make_thickness_penalty_cost()

#: Penalty points for a change of the hardness factor: ``(upper bound in whole units, points)``.
#: Source: Table 2 "Hardness penalty structure" in Kosiba, Wright & Cobbs 1992 (see :data:`WIDTH_PENALTY_TABLE`).
#: The rows are 0-9, 10-19, ..., 50-99 units; the change is rounded to whole units before the lookup.
HARDNESS_PENALTY_TABLE = (
    (9, 0),
    (19, 5),
    (29, 15),
    (39, 35),
    (49, 60),
    (99, 90),
)


def carbon_points(slab):
    """Hardness factor of a slab: its carbon content in "points" of carbon (1 point = 0.01 % C)."""
    return slab["carbon_content"] * 100


def make_hardness_penalty_cost(table=HARDNESS_PENALTY_TABLE, hardness=carbon_points, beyond=None):
    """Return a hardness-only cost using the stepwise penalty ``table`` (symmetric: up and down cost the same).

    ``hardness(slab)`` gives the hardness factor in table units; by default the carbon content in points
    (0.07 % C -> 7), as carbon content drives hardness and the bundled data has no hardness column.
    The absolute change is rounded to whole units (TSPLIB ``nint``) because the table lists whole units.
    """

    def cost(from_slab, to_slab):
        change = nint(abs(hardness(to_slab) - hardness(from_slab)))
        return table_penalty(change, table, beyond, what="hardness change")

    cost.__name__ = cost.__qualname__ = "hardness_penalty_transition_cost"
    return cost


#: Hardness-penalty-table cost with the default settings of :func:`make_hardness_penalty_cost`.
hardness_penalty_transition_cost = make_hardness_penalty_cost()


def weighted_sum_cost(weighted_costs, name="weighted_sum_cost"):
    """Return the cost ``sum(weight * cost(a, b))`` over the ``(cost, weight)`` pairs in ``weighted_costs``.

    Pairs with weight 0 are dropped, so their cost is never evaluated.
    """
    parts = [(cost, weight) for cost, weight in weighted_costs if weight]

    def cost(from_slab, to_slab):
        return sum(weight * part(from_slab, to_slab) for part, weight in parts)

    cost.__name__ = cost.__qualname__ = name
    return cost


#: Default weights of :func:`make_combined_penalty_cost`: the article simply adds the three penalties.
PENALTY_COST_WEIGHTS = {"width": 1, "thickness": 1, "hardness": 1}


def make_combined_penalty_cost(width=width_penalty_transition_cost, thickness=thickness_penalty_transition_cost,
                               hardness=hardness_penalty_transition_cost, weights=None):
    """Return the total transition penalty ``w_w * width + w_t * thickness + w_h * hardness``.

    ``width``, ``thickness`` and ``hardness`` are the part costs (the table-based ones by default; build others
    with :func:`make_width_penalty_cost`, :func:`make_thickness_penalty_cost`, :func:`make_hardness_penalty_cost`).
    ``weights`` overrides entries of :data:`PENALTY_COST_WEIGHTS`; a weight of 0 leaves that part out.
    """
    weights = {**PENALTY_COST_WEIGHTS, **(weights or {})}
    unknown = set(weights) - set(PENALTY_COST_WEIGHTS)
    if unknown:
        raise ValueError(f"unknown weight(s) {sorted(unknown)}; known: {sorted(PENALTY_COST_WEIGHTS)}")
    parts = {"width": width, "thickness": thickness, "hardness": hardness}
    return weighted_sum_cost(
        [(parts[key], weights[key]) for key in PENALTY_COST_WEIGHTS], name="combined_penalty_transition_cost"
    )


#: Width + thickness + hardness penalty with the default settings of :func:`make_combined_penalty_cost`.
combined_penalty_transition_cost = make_combined_penalty_cost()

#: Named transition costs usable from the command line or by string in :func:`slabs_to_tsp`.
TRANSITION_COSTS = {
    "simple": simple_transition_cost,
    "widening": widening_transition_cost,
    "width_penalty": width_penalty_transition_cost,
    "thickness_penalty": thickness_penalty_transition_cost,
    "hardness_penalty": hardness_penalty_transition_cost,
    "combined_penalty": combined_penalty_transition_cost,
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
