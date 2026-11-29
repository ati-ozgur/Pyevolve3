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

Beyond the TSP conversion the module has what a GA needs to sequence the slabs directly:

- datasets: :func:`list_steel_datasets`, :func:`load_steel_slabs`, :func:`load_steel_orders`
- orders: :class:`SlabOrders` groups slabs by the ``piece_id`` prefix (expand, runs, splits)
- evaluators: :func:`make_slab_sequence_cost` (slab permutation), :func:`make_order_sequence_cost` (order
  permutation), both summing a transition cost along an open path
- rolling campaigns with the coffin shape: :class:`CampaignRules`, :class:`OrderCampaignModel` (order permutation)
  and :class:`SlabCampaignModel` (slab permutation, orders may be split)
- operators for slab permutations: :func:`make_order_block_initializator`, :func:`make_block_move_mutator`

Command line::

    python -m pyevolve.planning.steel slabs.csv [-o slabs.tsp] [--cost simple|widening]
"""

import argparse
import bisect
import csv
import io
from pathlib import Path
from random import randint as rand_randint, randrange as rand_randrange, sample as rand_sample

from pyevolve.Util import randomFlipCoin
from pyevolve.planning.datasets import DATA_ROOT
from pyevolve.planning.tsplib import nint

__all__ = [
    "CampaignResult",
    "CampaignRules",
    "ORDER_ATTRIBUTES",
    "OrderCampaignModel",
    "SlabCampaignModel",
    "SlabOrders",
    "coffin_transition_cost",
    "list_steel_datasets",
    "load_steel_orders",
    "load_steel_slabs",
    "make_block_move_mutator",
    "make_order_block_initializator",
    "make_order_sequence_cost",
    "make_slab_sequence_cost",
    "order_id_of",
    "sequence_cost",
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


# ---------------------------------------------------------------------------------------------------------------
# Bundled datasets
# ---------------------------------------------------------------------------------------------------------------


def list_steel_datasets():
    """Return the sorted names of the bundled steel slab datasets (without ``.csv``)."""
    return sorted(
        entry.name[: -len(".csv")]
        for entry in DATA_ROOT.joinpath("steel").iterdir()
        if entry.name.endswith(".csv")
    )


def load_steel_slabs(dataset):
    """Read a bundled steel dataset (a name from :func:`list_steel_datasets`) with :func:`read_slabs`."""
    resource = DATA_ROOT.joinpath("steel", f"{dataset}.csv")
    if not resource.is_file():
        raise FileNotFoundError(f"Bundled steel dataset not found: {dataset}")
    with resource.open(newline="") as csv_file:
        return read_slabs(csv_file)


# ---------------------------------------------------------------------------------------------------------------
# Orders: the pieces (slabs) of one order, identified by the piece_id prefix ("12_118" is a piece of order "12")
# ---------------------------------------------------------------------------------------------------------------

#: Slab columns that must match for the pieces of an order to count as identical.
ORDER_ATTRIBUTES = ("width", "thickness_end", "carbon_content", "carbon_group", "mold_group")


def order_id_of(slab):
    """Return the order id of a slab: the ``piece_id`` prefix before ``_``."""
    return str(slab["piece_id"]).split("_")[0]


class SlabOrders:
    """The slabs of a dataset grouped into orders (orders and their pieces in file order).

    - ``slabs``: the slab dicts
    - ``orders``: one list of slab indexes per order
    - ``order_ids``: the order id of each order
    - ``order_of_slab``: the order index of each slab
    - ``heads``: the first slab (dict) of each order, which represents the order when its pieces are identical
    - ``weights`` / ``pieces``: total weight and number of slabs per order
    """

    def __init__(self, slabs, order_id=order_id_of):
        self.slabs = slabs
        by_order = {}
        for index, slab in enumerate(slabs):
            by_order.setdefault(order_id(slab), []).append(index)
        self.order_ids = list(by_order)
        self.orders = list(by_order.values())
        self.order_of_slab = [0] * len(slabs)
        for order_index, members in enumerate(self.orders):
            for slab in members:
                self.order_of_slab[slab] = order_index
        self.heads = [slabs[members[0]] for members in self.orders]
        self.weights = [sum(slabs[slab]["weight"] for slab in members) for members in self.orders]
        self.pieces = [len(members) for members in self.orders]

    def __len__(self):
        return len(self.orders)

    def pieces_identical(self, attributes=ORDER_ATTRIBUTES):
        """Return whether every order's pieces agree on ``attributes``."""
        return all(
            all(self.slabs[slab][key] == self.slabs[members[0]][key] for slab in members for key in attributes)
            for members in self.orders
        )

    def require_identical_pieces(self, attributes=ORDER_ATTRIBUTES):
        """Raise ``ValueError`` unless every order's pieces agree on ``attributes``."""
        if not self.pieces_identical(attributes):
            raise ValueError("the pieces of an order differ; an order cannot be represented by its first piece")

    def expand(self, order_sequence):
        """Turn a sequence of order indexes into the sequence of slab indexes."""
        return [slab for order in order_sequence for slab in self.orders[order]]

    def runs(self, slab_sequence):
        """Split a slab sequence into runs of consecutive slabs of one order (lists of slab indexes)."""
        runs = []
        previous = None
        for slab in slab_sequence:
            order = self.order_of_slab[slab]
            if runs and order == previous:
                runs[-1].append(slab)
            else:
                runs.append([slab])
            previous = order
        return runs

    def count_splits(self, slab_sequence):
        """Return how many runs beyond one per order the slab sequence has (0 = every order kept together)."""
        return len(self.runs(slab_sequence)) - len({self.order_of_slab[slab] for slab in slab_sequence})


def load_steel_orders(dataset):
    """Load a bundled steel dataset grouped into orders (:class:`SlabOrders`)."""
    return SlabOrders(load_steel_slabs(dataset))


# ---------------------------------------------------------------------------------------------------------------
# Evaluators for permutation genomes (G1DList)
# ---------------------------------------------------------------------------------------------------------------


def sequence_cost(slabs, cost, slab_sequence):
    """Summed transition cost along a slab sequence (an open path: no cost back to the first slab)."""
    return sum(cost(slabs[a], slabs[b]) for a, b in zip(slab_sequence, slab_sequence[1:]))


def make_slab_sequence_cost(slabs, cost=combined_penalty_transition_cost):
    """Return an evaluator for a permutation of slab indexes: :func:`sequence_cost` computed on the fly.

    No matrix is built, so memory stays O(n) and ``cost`` may be any ``cost(from_slab, to_slab)`` function.
    """
    cost = _resolve_cost(cost)

    def slab_sequence_cost(chromosome):
        return sequence_cost(slabs, cost, chromosome.getInternalList())

    return slab_sequence_cost


def make_order_sequence_cost(slab_orders, cost=combined_penalty_transition_cost):
    """Return an evaluator for a permutation of order indexes (each order keeps its pieces in file order).

    The cost inside the orders is a constant, the order-to-order costs (last piece -> first piece) are precomputed,
    so the score equals :func:`sequence_cost` of the expanded slab sequence even when the pieces of an order differ.
    """
    cost = _resolve_cost(cost)
    slabs, orders = slab_orders.slabs, slab_orders.orders
    internal = sum(sequence_cost(slabs, cost, members) for members in orders)
    between = [[cost(slabs[a[-1]], slabs[b[0]]) for b in orders] for a in orders]

    def order_sequence_cost(chromosome):
        sequence = chromosome.getInternalList()
        return internal + sum(between[a][b] for a, b in zip(sequence, sequence[1:]))

    return order_sequence_cost


# ---------------------------------------------------------------------------------------------------------------
# Rolling campaigns with the coffin shape
# ---------------------------------------------------------------------------------------------------------------

#: Transition penalty inside a campaign: the article's tables, with widening looked up like narrowing because the
#: coffin rule of :class:`CampaignRules` decides when widening is acceptable.
coffin_transition_cost = make_combined_penalty_cost(width=make_width_penalty_cost(outward_factor=1))


class CampaignRules:
    """Rolling campaign rules used by :class:`OrderCampaignModel` and :class:`SlabCampaignModel`.

    - ``max_weight``: a new campaign starts when the next order/slab would push the campaign above it (same unit as
      the CSV ``weight`` column)
    - ``roll_change_cost``: paid once per campaign; there is no transition penalty across a roll change
    - ``coffin_violation_penalty``: paid for every widening in the campaign body, on top of its transition penalty
    - ``warmup_length``: the first ``warmup_length`` **slabs** of a campaign may widen (the warm-up ends early at
      the first narrowing step); ``None`` = unlimited
    """

    def __init__(self, max_weight=2000, roll_change_cost=200, coffin_violation_penalty=1000, warmup_length=5):
        if warmup_length is not None and warmup_length < 1:
            raise ValueError(f"warmup_length must be at least 1 or None, got {warmup_length}")
        self.max_weight = max_weight
        self.roll_change_cost = roll_change_cost
        self.coffin_violation_penalty = coffin_violation_penalty
        self.warmup_length = warmup_length

    def __repr__(self):
        return (f"CampaignRules(max_weight={self.max_weight}, roll_change_cost={self.roll_change_cost}, "
                f"coffin_violation_penalty={self.coffin_violation_penalty}, warmup_length={self.warmup_length})")


class CampaignResult:
    """Details of a campaign walk: ``total`` cost, ``campaigns`` (lists of order or slab indexes), ``violations``."""

    def __init__(self, total, campaigns, violations):
        self.total = total
        self.campaigns = campaigns
        self.violations = violations

    def __repr__(self):
        return f"CampaignResult(total={self.total}, campaigns={len(self.campaigns)}, violations={self.violations})"


class _CampaignModel:
    """Order-to-order transition penalties and width changes shared by the campaign models.

    The pieces of an order must be identical: an order is represented by its first piece.
    """

    def __init__(self, slab_orders, rules=None, transition_cost=coffin_transition_cost):
        slab_orders.require_identical_pieces()
        self.slab_orders = slab_orders
        self.rules = rules if rules is not None else CampaignRules()
        transition_cost = _resolve_cost(transition_cost)
        heads = slab_orders.heads
        self.width_delta = [[b["width"] - a["width"] for b in heads] for a in heads]
        self.transition = [[transition_cost(a, b) for b in heads] for a in heads]
        self.slab_weight = [slab["weight"] for slab in slab_orders.slabs]
        # an unlimited warm-up never ends by length
        self._warmup = self.rules.warmup_length if self.rules.warmup_length is not None else float("inf")

    def walk(self, sequence):
        """Return the total cost of ``sequence``."""
        return self._walk(sequence, details=False)

    def details(self, sequence):
        """Return the :class:`CampaignResult` of ``sequence``."""
        return self._walk(sequence, details=True)

    def evaluator(self, chromosome):
        """Genome evaluator (bind the model's method: ``genome.evaluator.set(model.evaluator)``)."""
        return self._walk(chromosome.getInternalList(), details=False)

    def _walk(self, sequence, details):
        raise NotImplementedError


class OrderCampaignModel(_CampaignModel):
    """Campaign/coffin walk over a permutation of **order** indexes; campaigns break between orders.

    The pieces of an order share one width, so the warm-up (counted in slabs) is checked where an order starts.
    """

    def _walk(self, sequence, details):
        rules, weights, pieces = self.rules, self.slab_orders.weights, self.slab_orders.pieces
        total = rules.roll_change_cost
        campaigns = [[sequence[0]]] if details else None
        load = weights[sequence[0]]
        slabs = pieces[sequence[0]]  # slabs rolled so far in the current campaign
        in_body = False
        violations = 0
        for previous, current in zip(sequence, sequence[1:]):
            if load + weights[current] > rules.max_weight:
                total += rules.roll_change_cost
                load, slabs, in_body = weights[current], pieces[current], False
                if details:
                    campaigns.append([current])
                continue
            load += weights[current]
            if details:
                campaigns[-1].append(current)
            if slabs >= self._warmup:
                in_body = True  # the current order starts after the warm-up slabs
            slabs += pieces[current]
            total += self.transition[previous][current]
            delta = self.width_delta[previous][current]
            if delta < 0:
                in_body = True
            elif delta > 0 and in_body:
                total += rules.coffin_violation_penalty
                violations += 1
        return CampaignResult(total, campaigns, violations) if details else total


class SlabCampaignModel(_CampaignModel):
    """Campaign/coffin walk over a permutation of **slab** indexes; orders may be split, campaigns break anywhere.

    Two consecutive slabs of the same order cost nothing (same width, thickness and carbon).
    """

    def _walk(self, sequence, details):
        rules = self.rules
        order_of, weight = self.slab_orders.order_of_slab, self.slab_weight
        total = rules.roll_change_cost
        campaigns = [[sequence[0]]] if details else None
        load = weight[sequence[0]]
        position = 1  # 0-based position in the campaign of the slab being added
        in_body = False
        violations = 0
        previous = order_of[sequence[0]]
        for slab in sequence[1:]:
            current = order_of[slab]
            if load + weight[slab] > rules.max_weight:
                total += rules.roll_change_cost
                load, position, in_body = weight[slab], 1, False
                if details:
                    campaigns.append([slab])
                previous = current
                continue
            load += weight[slab]
            if details:
                campaigns[-1].append(slab)
            if current != previous:
                if position >= self._warmup:
                    in_body = True
                total += self.transition[previous][current]
                delta = self.width_delta[previous][current]
                if delta < 0:
                    in_body = True
                elif delta > 0 and in_body:
                    total += rules.coffin_violation_penalty
                    violations += 1
            position += 1
            previous = current
        return CampaignResult(total, campaigns, violations) if details else total


# ---------------------------------------------------------------------------------------------------------------
# GA operators for slab permutations that keep orders together
# ---------------------------------------------------------------------------------------------------------------


def make_order_block_initializator(slab_orders):
    """Return an initializator for a slab permutation: the orders in a random order, each as one block."""
    orders = slab_orders.orders

    def order_block_initializator(genome, **args):
        shuffled = rand_sample(orders, len(orders))
        genome.setInternalList([slab for members in shuffled for slab in members])

    return order_block_initializator


def make_block_move_mutator(slab_orders):
    """Return a mutator for a slab permutation that moves a run of same-order slabs to another position.

    With probability ``pmut`` it takes the run around a random position and reinserts it at a random position;
    returns the number of mutations (0 or 1).
    """
    order_of_slab = slab_orders.order_of_slab

    def block_move_mutator(genome, **args):
        if not randomFlipCoin(args["pmut"]):
            return 0
        sequence = genome.genomeList
        start = end = rand_randrange(len(sequence))
        order = order_of_slab[sequence[start]]
        while start > 0 and order_of_slab[sequence[start - 1]] == order:
            start -= 1
        while end + 1 < len(sequence) and order_of_slab[sequence[end + 1]] == order:
            end += 1
        block = sequence[start:end + 1]
        del sequence[start:end + 1]
        target = rand_randint(0, len(sequence))
        sequence[target:target] = block
        return 1

    return block_move_mutator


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
