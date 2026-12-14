"""Transition costs between two slabs: ``cost(from_slab, to_slab) -> number``.

- :func:`simple_transition_cost` (weighted absolute differences plus group-change penalties) and :func:`make_simple_transition_cost` to build it with other weights
- :func:`widening_transition_cost` (asymmetric): the simple cost, but widening the next slab costs more than narrowing it; :func:`make_widening_transition_cost` sets the factor and weights
- :func:`width_penalty_transition_cost` (asymmetric) scores only the width jump, with the stepwise penalty table :data:`WIDTH_INWARD_PENALTY_TABLE` (points per inward jump in mm, converted from the inch table of Kosiba, Wright & Cobbs 1992); :func:`make_width_penalty_cost` configures it
- :func:`thickness_penalty_transition_cost` (asymmetric) scores only the end thickness jump with :data:`THICKNESS_UP_PENALTY_TABLE` / :data:`THICKNESS_DOWN_PENALTY_TABLE` (the article's gauge table, in mm); :func:`make_thickness_penalty_cost` configures it
- :func:`hardness_penalty_transition_cost` (symmetric) scores only the hardness change, measured as the estimated as-cast Brinell hardness from the carbon content (:func:`brinell_hardness`, :func:`estimate_as_cast_hardness`), with :data:`HARDNESS_PENALTY_TABLE` (same article); :func:`make_hardness_penalty_cost` configures it
- :func:`combined_penalty_transition_cost` (asymmetric) is the article's total penalty: width + thickness + hardness; :func:`make_combined_penalty_cost` sets the weights or swaps the parts, :func:`weighted_sum_cost` adds any costs
- any other function with that signature can be passed as ``cost``, or registered by name in :data:`TRANSITION_COSTS` (:func:`resolve_cost` turns a name into the function); a cost that needs the whole slab set (e.g. for normalization) can be built by a factory that takes the slabs and returns the cost function

Units follow the bundled data: width and thickness in mm, carbon content in mass %, weight in tonnes, hardness in HB.
The article's tables are in inches; they are kept as :data:`WIDTH_INWARD_PENALTY_TABLE_INCHES` and :data:`THICKNESS_UP_PENALTY_TABLE_INCHES`, and the tables used by default are their mm conversions (1 in = :data:`MM_PER_INCH` mm), rounded to two significant digits; to keep even steps in the first rows, the width bounds 50.8 and 76.2 mm become 50 and 75 mm (not 51 and 76) and the thickness bounds 0.508 and 0.762 mm become 0.5 and 0.75 mm (not 0.51 and 0.76).
The rounding gives round plant-like limits (e.g. the 6-7 in row, exactly 152.4-177.8 mm, becomes 150-180 mm) but moves every bound by up to about 2.5 % (1270 mm -> 1300 mm is the largest move), so a jump close to a bound can fall into a different row than in the article; use ``scale_table_bounds(table_in_inches, MM_PER_INCH)`` for the exact conversion.
Data in other units is converted with the ``mm_per_unit`` argument of the width and thickness costs.

The **full cost of a sequence** (rolling campaigns, coffin shape, heats) is defined in one place, :func:`cost_components` / :func:`campaign_cost`::

    total = transition penalties                      (sum of the table penalties between consecutive orders)
          + campaigns         x roll_change_cost        (ROLL_CHANGE_COST, every campaign is a roll change)
          + coffin violations x coffin_violation_penalty (COFFIN_VIOLATION_PENALTY)
          + unused heat tonnes x heat_waste_penalty      (HEAT_WASTE_PENALTY)
          + carbon changes    x carbon_change_penalty    (carbon_change_penalty(rules): by default one full heat of
                                                          waste, heat_size x heat_waste_penalty)

A heat is one carbon content (physically it cannot mix two), so a carbon change inside a campaign always starts a new heat; the carbon change penalty is paid for each of them, on top of the waste of the heat it cut short.

The **pairwise part** of that cost, what one order following another costs, is what the distance-aware crossovers optimize (``distance_matrix`` of the campaign models): the transition penalty plus, for a change of carbon content, :func:`carbon_change_pair_cost`.
The roll changes (set by the tonnage) and the coffin violations (only in a campaign's body, after the warm-up) depend on the position in the sequence, so they are left out.

The campaign models of :mod:`pyevolve.planning.steel.sequencing` only measure a sequence (:class:`CostBreakdown`) and call :func:`campaign_cost`; the weights come from their ``CampaignRules`` (defaults: the constants above).
"""  # noqa: E501

import bisect
from dataclasses import dataclass

from pyevolve.planning.tsplib import nint

__all__ = [
    "CostBreakdown",
    "campaign_cost",
    "carbon_change_pair_cost",
    "carbon_change_penalty",
    "cost_components",
    "describe_cost",
    "THICKNESS_DOWN_FACTOR",
    "WIDTH_OUTWARD_FACTOR",
    "WIDTH_OUTWARD_PENALTY_TABLE",
    "scale_penalty_table",
    "HEAT_WASTE_PENALTY",
    "MM_PER_INCH",
    "THICKNESS_UP_PENALTY_TABLE_INCHES",
    "WIDTH_INWARD_PENALTY_TABLE_INCHES",
    "scale_table_bounds",
    "ROLL_CHANGE_COST",
    "coffin_transition_cost",
    "COFFIN_VIOLATION_PENALTY",
    "HARDNESS_PENALTY_TABLE",
    "PENALTY_COST_WEIGHTS",
    "SIMPLE_COST_WEIGHTS",
    "THICKNESS_DOWN_PENALTY_TABLE",
    "THICKNESS_UP_PENALTY_TABLE",
    "TRANSITION_COSTS",
    "WIDTH_INWARD_PENALTY_TABLE",
    "WIDTH_PENALTY_TABLE",
    "brinell_hardness",
    "carbon_points",
    "combined_penalty_transition_cost",
    "estimate_as_cast_hardness",
    "hardness_penalty_transition_cost",
    "make_combined_penalty_cost",
    "make_hardness_class_cost",
    "make_hardness_penalty_cost",
    "make_simple_transition_cost",
    "make_thickness_penalty_cost",
    "make_widening_transition_cost",
    "make_width_penalty_cost",
    "resolve_cost",
    "simple_transition_cost",
    "table_penalty",
    "thickness_penalty_transition_cost",
    "weighted_sum_cost",
    "widening_transition_cost",
    "width_jump_penalty",
    "width_penalty_transition_cost",
]


#: Default weights of :func:`make_simple_transition_cost`.
SIMPLE_COST_WEIGHTS = {
    "width": 1.0,
    "thickness": 100.0,
    "carbon_content": 1000.0,
}


def make_simple_transition_cost(round=nint, **weights):
    """Return a symmetric cost: weighted absolute differences of width, thickness and carbon content.

    ``cost = width * |dw| + thickness * |dt| + carbon_content * |dc|``, rounded with ``round`` (TSPLIB's ``nint`` by default; pass ``round=None`` to keep floats).
    ``weights`` override entries of :data:`SIMPLE_COST_WEIGHTS`.
    The default weights only bring the columns to a similar scale (width in mm ~ hundreds, thickness in mm ~ units, carbon in % ~ tenths); they are a starting point, not a calibrated plant model.
    """  # noqa: E501
    unknown = set(weights) - set(SIMPLE_COST_WEIGHTS)
    if unknown:
        raise TypeError(f"unknown weight(s) {sorted(unknown)}; known: {sorted(SIMPLE_COST_WEIGHTS)}")
    w = {**SIMPLE_COST_WEIGHTS, **weights}

    def cost(from_slab, to_slab):
        value = (
            w["width"] * abs(from_slab["width"] - to_slab["width"])
            + w["thickness"] * abs(from_slab["thickness_end"] - to_slab["thickness_end"])
            + w["carbon_content"] * abs(from_slab["carbon_content"] - to_slab["carbon_content"])
        )
        return value if round is None else round(value)

    cost.__name__ = cost.__qualname__ = "simple_transition_cost"
    return cost


#: Default transition cost (see :func:`make_simple_transition_cost` for the weights).
simple_transition_cost = make_simple_transition_cost()


def make_widening_transition_cost(widening_factor=3.0, round=nint, **weights):
    """Return an asymmetric cost: the simple cost, with the width term multiplied by ``widening_factor`` when the next slab is wider than the current one.

    Going from wide to narrow slabs is the easy direction on a caster/rolling mill, so a factor above 1 makes the optimizer prefer descending widths (``widening_factor=1`` gives back the simple, symmetric cost).
    ``round`` and ``weights`` are as in :func:`make_simple_transition_cost`.
    """  # noqa: E501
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

#: Millimetres per inch, for converting the article's inch tables.
MM_PER_INCH = 25.4

#: Penalty points for an inward (narrowing) width jump: ``(upper bound in inches, points)``, ascending, as printed.
#: Source: Table 1 "Width penalty structure" in E. D. Kosiba, J. R. Wright, A. E. Cobbs, "Discrete event
#: sequencing as a traveling salesman problem", Computers in Industry 19(3), 1992, pp. 317-327
#: (hot strip mill scheduling formulated as a TSP).
#: A jump falls into the first row whose upper bound it does not exceed (0-1 in -> 1 point, 1-2 in -> 2, ...).
#: The source table prints 12-18 in -> 120, below 11-12 in -> 150; that looks like a typo, so 200 is used here
#: to keep the penalties increasing with the jump.
WIDTH_INWARD_PENALTY_TABLE_INCHES = (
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

#: :data:`WIDTH_INWARD_PENALTY_TABLE_INCHES` in mm: ``(upper bound in mm, points)`` (0-25 mm -> 1 point, ...).
#: The bounds are rounded to two significant digits (e.g. 152.4 mm -> 150, 177.8 mm -> 180, 1270 mm -> 1300),
#: except 50.8 mm -> 50 and 76.2 mm -> 75 (not 51 and 76), which keep the even 25 mm steps of the first rows.
#: This is the table the width costs use by default.
WIDTH_INWARD_PENALTY_TABLE = (
    (25, 1),
    (50, 2),
    (75, 3),
    (100, 5),
    (130, 10),
    (150, 20),
    (180, 30),
    (200, 50),
    (230, 70),
    (250, 90),
    (280, 120),
    (300, 150),
    (460, 200),
    (760, 500),
    (1300, 1000),
)

#: Old name of :data:`WIDTH_INWARD_PENALTY_TABLE`, kept for compatibility.
WIDTH_PENALTY_TABLE = WIDTH_INWARD_PENALTY_TABLE


def _round_significant(number, digits):
    """Round ``number`` to ``digits`` significant digits (152.4 -> 150 for 2 digits); whole results become ints."""
    rounded = float(f"{number:.{digits}g}")
    return int(rounded) if rounded.is_integer() else rounded


def scale_table_bounds(table, factor, significant_digits=None):
    """Return ``table`` (rows ``(upper bound, points)``) with every bound multiplied by ``factor`` (a unit change, e.g. ``scale_table_bounds(table_in_inches, MM_PER_INCH)``).

    With ``significant_digits`` the bounds are rounded to that many significant digits (the default mm tables use 2); without it they are only rounded to 6 decimals to drop float noise.
    """  # noqa: E501
    if significant_digits is None:
        return tuple((round(bound * factor, 6), points) for bound, points in table)
    return tuple((_round_significant(bound * factor, significant_digits), points) for bound, points in table)


def scale_penalty_table(table, factor):
    """Return ``table`` (rows ``(upper bound, points)``) with every penalty multiplied by ``factor``."""
    return tuple((bound, points * factor) for bound, points in table)


#: Penalty multiplier for an outward (widening) width jump relative to an inward one;
#: the article's Table 1 only defines inward jumps.
WIDTH_OUTWARD_FACTOR = 3

#: Penalty points for an outward (widening) width jump:
#: :data:`WIDTH_INWARD_PENALTY_TABLE` scaled by :data:`WIDTH_OUTWARD_FACTOR`.
WIDTH_OUTWARD_PENALTY_TABLE = scale_penalty_table(WIDTH_INWARD_PENALTY_TABLE, WIDTH_OUTWARD_FACTOR)


def table_penalty(jump, table, beyond=None, what="jump", unit="mm"):
    """Return the points of ``jump`` (>= 0) in a stepwise ``table`` of ``(upper bound, points)`` rows.

    The jump falls into the first row whose upper bound it does not exceed; a jump of exactly 0 costs 0.
    A jump above the last bound costs ``beyond``; with ``beyond=None`` it raises ``ValueError``.
    ``what`` and ``unit`` only name the jump in that error message.
    """
    if jump < 0:
        raise ValueError(f"{what} must not be negative, got {jump}")
    if jump == 0:
        return 0
    bounds = [bound for bound, _ in table]
    row = bisect.bisect_left(bounds, jump)
    if row == len(table):
        if beyond is None:
            raise ValueError(f"{what} of {jump:.4f} {unit} is beyond the penalty table (max {bounds[-1]} {unit})")
        return beyond
    return table[row][1]


def width_jump_penalty(jump_mm, table=WIDTH_INWARD_PENALTY_TABLE, beyond=None):
    """Return the penalty points of a width jump of ``jump_mm`` (>= 0) from ``table`` (bounds in mm).

    A jump of exactly 0 (no width change) costs 0.
    A jump above the last bound costs ``beyond``; with ``beyond=None`` it raises ``ValueError``.
    """
    return table_penalty(jump_mm, table, beyond, what="width jump")


def make_width_penalty_cost(table=WIDTH_INWARD_PENALTY_TABLE, outward_factor=WIDTH_OUTWARD_FACTOR,
                            mm_per_unit=1.0, beyond=None):
    """Return a width-only cost using the stepwise penalty ``table`` (inward jumps, in mm).

    - inward jump (next slab narrower): ``width_jump_penalty(jump)`` looked up in ``table``
    - outward jump (next slab wider): looked up in ``scale_penalty_table(table, outward_factor)`` (default factor :data:`WIDTH_OUTWARD_FACTOR`); the article only defines inward jumps, so the outward table is derived from the inward one (a large factor practically forbids widening)
    - slab widths are multiplied by ``mm_per_unit`` to get mm (1 for the bundled data, which is in mm; :data:`MM_PER_INCH` for widths in inches)
    - a jump beyond the table costs ``beyond`` inward and ``outward_factor * beyond`` outward

    Thickness and carbon changes are ignored; add another cost to combine them, e.g. ``lambda a, b: width_cost(a, b) + make_simple_transition_cost(width=0)(a, b)``.
    """  # noqa: E501

    outward_table = scale_penalty_table(table, outward_factor)
    outward_beyond = None if beyond is None else outward_factor * beyond

    def cost(from_slab, to_slab):
        delta = (to_slab["width"] - from_slab["width"]) * mm_per_unit
        if delta > 0:
            return width_jump_penalty(delta, outward_table, outward_beyond)
        return width_jump_penalty(-delta, table, beyond)

    cost.__name__ = cost.__qualname__ = "width_penalty_transition_cost"
    return cost


#: Width-penalty-table cost with the default settings of :func:`make_width_penalty_cost`.
width_penalty_transition_cost = make_width_penalty_cost()

#: Penalty points for an excess end thickness jump to a thicker slab: ``(upper bound in inches, points)``, as printed.
#: Source: Table 3 "Gauge penalty structure" (column "gauge jump up"; gauge is the end thickness) in
#: Kosiba, Wright & Cobbs 1992 (see :data:`WIDTH_INWARD_PENALTY_TABLE_INCHES`).
#: The table rows are 0.0001-0.0100, 0.0101-0.0200, ...;
#: an excess between two printed rows (e.g. 0.01005) falls into the higher row.
THICKNESS_UP_PENALTY_TABLE_INCHES = (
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

#: :data:`THICKNESS_UP_PENALTY_TABLE_INCHES` in mm: ``(upper bound in mm, points)`` (0-0.25 mm -> 3 points, ...).
#: The bounds are rounded to two significant digits (e.g. 0.254 mm -> 0.25, 1.27 mm -> 1.3, 25.39746 mm -> 25),
#: except 0.508 mm -> 0.5 and 0.762 mm -> 0.75 (not 0.51 and 0.76), which keep the even 0.25 mm steps of the first
#: rows.
#: This is the table the thickness costs use by default.
THICKNESS_UP_PENALTY_TABLE = (
    (0.25, 3),
    (0.5, 7),
    (0.75, 12),
    (1.0, 18),
    (1.3, 25),
    (1.5, 33),
    (1.8, 42),
    (2.0, 52),
    (2.5, 66),
    (3.8, 99),
    (25, 199),
)

#: Penalty multiplier for a thickness jump down (to a thinner slab) relative to a jump up;
#: the article's Table 3 "gauge jump down" column is exactly twice its "gauge jump up" column.
THICKNESS_DOWN_FACTOR = 2

#: Penalty points for an excess end thickness jump to a thinner slab:
#: :data:`THICKNESS_UP_PENALTY_TABLE` scaled by :data:`THICKNESS_DOWN_FACTOR` (Table 3, column "gauge jump down").
THICKNESS_DOWN_PENALTY_TABLE = scale_penalty_table(THICKNESS_UP_PENALTY_TABLE, THICKNESS_DOWN_FACTOR)


def make_thickness_penalty_cost(up_table=THICKNESS_UP_PENALTY_TABLE, down_table=THICKNESS_DOWN_PENALTY_TABLE,
                                allowed_jump=0.0, mm_per_unit=1.0, beyond=None):
    """Return an end-thickness-only cost using the stepwise penalty tables (excess jumps, in mm).

    The thickness is the slab's ``thickness_end`` (the article's gauge), multiplied by ``mm_per_unit`` to get mm (1 for the bundled data, which is in mm; :data:`MM_PER_INCH` for thicknesses in inches).
    Only the *excess* of a jump is penalized: ``excess = max(0, |jump| - allowed)``, where ``allowed_jump`` is a number of mm or a function ``allowed_jump(from_slab, to_slab) -> mm`` (e.g. a share of the current thickness).
    With the default ``allowed_jump=0.0`` the whole jump counts as excess.
    A thicker next slab is looked up in ``up_table``, a thinner one in ``down_table``.
    """  # noqa: E501
    allowance = allowed_jump if callable(allowed_jump) else (lambda from_slab, to_slab: allowed_jump)

    def cost(from_slab, to_slab):
        delta = (to_slab["thickness_end"] - from_slab["thickness_end"]) * mm_per_unit
        excess = max(0.0, abs(delta) - allowance(from_slab, to_slab))
        table = up_table if delta > 0 else down_table
        return table_penalty(excess, table, beyond, what="excess thickness jump")

    cost.__name__ = cost.__qualname__ = "thickness_penalty_transition_cost"
    return cost


#: Thickness-penalty-table cost with the default settings of :func:`make_thickness_penalty_cost`.
thickness_penalty_transition_cost = make_thickness_penalty_cost()

#: Penalty points for a change of the hardness factor: ``(upper bound in whole units, points)``.
#: Source: Table 2 "Hardness penalty structure" in Kosiba, Wright & Cobbs 1992
#: (see :data:`WIDTH_INWARD_PENALTY_TABLE_INCHES`).
#: The rows are 0-9, 10-19, ..., 50-99 units; the change is rounded to whole units before the lookup.
HARDNESS_PENALTY_TABLE = (
    (9, 0),
    (19, 5),
    (29, 15),
    (39, 35),
    (49, 60),
    (99, 90),
)


def estimate_as_cast_hardness(carbon_content: float) -> float:
    """
    Estimate the as-cast Brinell hardness (HB) of carbon steel based on its carbon content.

    Formula:
        HB = 80 + 300 * C

    Where:
        HB: Estimated Brinell hardness (HB)
        C: Carbon content in weight percent (wt. %)

    Explanation:
        This empirical approximation assumes a predominantly
        ferrite-pearlite microstructure under relatively slow
        cooling conditions.

        Carbon generally increases hardness by increasing the
        pearlite fraction and strengthening the steel matrix.

        The formula is intended for rough engineering estimates,
        not precise hardness predictions.

    Args:
        carbon_content: Carbon content in wt. % (e.g., 0.20
                        represents 0.20% carbon).

    Returns:
        Estimated Brinell hardness (HB).

    Example:
        >>> estimate_as_cast_hardness(0.20)
        140.0
    """
    return 80 + 300 * carbon_content


def carbon_points(slab):
    """Carbon content of a slab in "points" of carbon (1 point = 0.01 % C); the hardness factor used before :func:`brinell_hardness` became the default (pass ``hardness=carbon_points`` to get the old costs back)."""  # noqa: E501
    return _carbon_content(slab) * 100


def _carbon_content(slab):
    """The slab's ``carbon_content``; ``ValueError`` for a slab without one (the hardness costs need it)."""
    try:
        return slab["carbon_content"]
    except KeyError:
        raise ValueError(
            "the slab has no carbon_content, so its hardness cannot be estimated (an external dataset with grade "
            "labels only?); leave the hardness out with make_combined_penalty_cost(weights={'hardness': 0})"
        ) from None


def brinell_hardness(slab):
    """Hardness factor of a slab: its estimated as-cast Brinell hardness in HB (:func:`estimate_as_cast_hardness` of its ``carbon_content``; 0.07 % C -> 101 HB).

    A slab without ``carbon_content`` raises ``ValueError`` (never a silent 0).
    """  # noqa: E501
    return estimate_as_cast_hardness(_carbon_content(slab))


def make_hardness_penalty_cost(table=HARDNESS_PENALTY_TABLE, hardness=brinell_hardness, beyond=None):
    """Return a hardness-only cost using the stepwise penalty ``table`` (symmetric: up and down cost the same).

    ``hardness(slab)`` gives the hardness factor in table units; by default the estimated as-cast Brinell hardness (:func:`brinell_hardness`, HB = 80 + 300 x %C), as the bundled data has no hardness column.
    A carbon change of 0.01 % is then 3 HB, so the 0-9 row (no penalty) covers changes up to 0.03 % C and the table's last bound (99) a change of 0.33 % C. The absolute change is rounded to whole units (TSPLIB ``nint``) because the table lists whole units.
    """  # noqa: E501

    def cost(from_slab, to_slab):
        change = nint(abs(hardness(to_slab) - hardness(from_slab)))
        return table_penalty(change, table, beyond, what="hardness change", unit="points")

    cost.__name__ = cost.__qualname__ = "hardness_penalty_transition_cost"
    return cost


#: Hardness-penalty-table cost with the default settings of :func:`make_hardness_penalty_cost`.
hardness_penalty_transition_cost = make_hardness_penalty_cost()


def make_hardness_class_cost(points, key="hardness_class", missing=1000):
    """Return a hardness-only cost from a hardness class column (symmetric): ``points[|class(to) - class(from)|]``.

    For data that gives a hardness class instead of a carbon content (the WRoKS-SMC coils of :mod:`~pyevolve.planning.steel.external`, classes 1-10).
    ``points`` is indexed by the absolute class jump (``points[0]`` for no change); a jump beyond the list, or a ``None`` entry, costs ``missing``, as in the plant's own penalty function.
    Plug it into :func:`make_combined_penalty_cost` as ``hardness=``.
    """  # noqa: E501
    points = tuple(points)

    def cost(from_slab, to_slab):
        jump = abs(to_slab[key] - from_slab[key])
        value = points[jump] if jump < len(points) else None
        return missing if value is None else value

    cost.__name__ = cost.__qualname__ = "hardness_class_transition_cost"
    return cost


def weighted_sum_cost(weighted_costs, name="weighted_sum_cost"):
    """Return the cost ``sum(weight * cost(a, b))`` over the ``(cost, weight)`` pairs in ``weighted_costs``.

    Pairs with weight 0 are dropped, so their cost is never evaluated.
    """
    parts = [(cost, weight) for cost, weight in weighted_costs if weight]

    def cost(from_slab, to_slab):
        return sum(weight * part(from_slab, to_slab) for part, weight in parts)

    cost.__name__ = cost.__qualname__ = name
    return cost


#: Penalty for every widening in a rolling campaign's body (a break of the coffin shape), on top of the transition
#: penalty; the default of ``CampaignRules.coffin_violation_penalty``. It is in the range of the table penalties (a
#: 150-180 mm (6-7 in) width jump costs 20-30 points), so the coffin shape is a strong preference, not a hard rule.
COFFIN_VIOLATION_PENALTY = 50

#: Cost of one rolling campaign (a roll change); the default of ``CampaignRules.roll_change_cost``.
ROLL_CHANGE_COST = 200

#: Cost per unused tonne of heat capacity (heat size minus the heat's tonnage);
#: the default of ``CampaignRules.heat_waste_penalty``.
HEAT_WASTE_PENALTY = 5


def carbon_change_penalty(rules):
    """Return the cost of one carbon change between consecutive heats of a campaign under ``rules``.

    ``rules.carbon_change_penalty`` when it is set; when it is ``None`` (the default) a carbon change costs one full heat of waste, ``rules.heat_size * rules.heat_waste_penalty``, so it follows those two settings (0 when heat waste is not scored).
    """  # noqa: E501
    if rules.carbon_change_penalty is not None:
        return rules.carbon_change_penalty
    return rules.heat_size * rules.heat_waste_penalty


def carbon_change_pair_cost(rules):
    """Return the expected cost of a carbon change between two consecutive orders under ``rules``, for distances between orders.

    It is :func:`carbon_change_penalty` plus the waste of the heat the change leaves underfilled, half a heat on average: ``carbon_change_penalty(rules) + rules.heat_size / 2 * rules.heat_waste_penalty`` (1500 with the defaults: 1000 + 100 t x 5).
    It follows ``rules``, so changing a penalty or the heat size changes the evaluator and the distances alike; 0 when heats are not scored.
    Summed along the best sequences of the crossover comparison (example 14), the transition penalties plus this cost per carbon change came within a few percent of the evaluator's total (correlation 0.99 on 7 days of production), against 0.53 for the transition penalties alone.
    """  # noqa: E501
    return carbon_change_penalty(rules) + rules.heat_size / 2 * rules.heat_waste_penalty


@dataclass
class CostBreakdown:
    """What a campaign model measured in a sequence; :func:`campaign_cost` turns it into the total cost.

    - ``transitions``: sum of the transition penalties between consecutive orders inside campaigns
    - ``campaigns``: number of rolling campaigns (each one is a roll change)
    - ``violations``: coffin shape violations (widenings in a campaign body)
    - ``heats`` / ``heat_waste``: number of heats and their unused capacity in tonnes (0 when not measured)
    - ``carbon_changes``: heats started because the carbon content changed (inside a campaign; a roll change is not a carbon change), 0 when not measured
    """  # noqa: E501

    transitions: float = 0
    campaigns: int = 0
    violations: int = 0
    heats: int = 0
    heat_waste: float = 0
    carbon_changes: int = 0


def cost_components(breakdown, rules):
    """Return the terms of the total cost as ``{name: (amount, weight, cost)}``, in the order they are added.

    ``rules`` is a ``CampaignRules`` (the weights).
    This is the definition of the full sequence cost.
    """
    carbon_weight = carbon_change_penalty(rules)
    return {
        "transitions": (breakdown.transitions, 1, breakdown.transitions),
        "roll changes": (breakdown.campaigns, rules.roll_change_cost, breakdown.campaigns * rules.roll_change_cost),
        "coffin violations": (breakdown.violations, rules.coffin_violation_penalty,
                              breakdown.violations * rules.coffin_violation_penalty),
        "heat waste (t)": (breakdown.heat_waste, rules.heat_waste_penalty,
                         breakdown.heat_waste * rules.heat_waste_penalty),
        "carbon changes": (breakdown.carbon_changes, carbon_weight, breakdown.carbon_changes * carbon_weight),
    }


def campaign_cost(breakdown, rules):
    """Return the total cost of a measured sequence: the sum of :func:`cost_components`."""
    return sum(cost for _, _, cost in cost_components(breakdown, rules).values())


def _plain(number):
    """Format a number without trailing zeros, at most two decimals."""
    return f"{round(number, 2):.2f}".rstrip("0").rstrip(".")


def describe_cost(breakdown, rules):
    """Return the cost formula with the numbers of one sequence, e.g. ``"transitions 4686 + 13 roll changes x 200
    + 5 coffin violations x 50 + 3154.25 heat waste (t) x 1 = 10690.25"``."""
    terms = []
    for name, (amount, weight, _) in cost_components(breakdown, rules).items():
        if name == "transitions":
            terms.append(f"transitions {_plain(amount)}")
        else:
            terms.append(f"{_plain(amount)} {name} x {_plain(weight)}")
    return " + ".join(terms) + f" = {_plain(campaign_cost(breakdown, rules))}"


#: Default weights of :func:`make_combined_penalty_cost`: the article simply adds the three penalties.
PENALTY_COST_WEIGHTS = {"width": 1, "thickness": 1, "hardness": 1}


def make_combined_penalty_cost(width=width_penalty_transition_cost, thickness=thickness_penalty_transition_cost,
                               hardness=hardness_penalty_transition_cost, weights=None):
    """Return the total transition penalty ``w_w * width + w_t * thickness + w_h * hardness``.

    ``width``, ``thickness`` and ``hardness`` are the part costs (the table-based ones by default; build others with :func:`make_width_penalty_cost`, :func:`make_thickness_penalty_cost`, :func:`make_hardness_penalty_cost`).
    ``weights`` overrides entries of :data:`PENALTY_COST_WEIGHTS`; a weight of 0 leaves that part out.
    """  # noqa: E501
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

#: Transition penalty inside a rolling campaign:
#: the article's tables, with widening looked up like narrowing
#: because the coffin rule (``CampaignRules.coffin_violation_penalty``) decides when widening is acceptable.
coffin_transition_cost = make_combined_penalty_cost(width=make_width_penalty_cost(outward_factor=1))

#: Named transition costs usable from the command line or by string in :func:`slabs_to_tsp`.
TRANSITION_COSTS = {
    "simple": simple_transition_cost,
    "widening": widening_transition_cost,
    "width_penalty": width_penalty_transition_cost,
    "thickness_penalty": thickness_penalty_transition_cost,
    "hardness_penalty": hardness_penalty_transition_cost,
    "combined_penalty": combined_penalty_transition_cost,
}


def resolve_cost(cost):
    """Return ``cost`` if it is callable, else the :data:`TRANSITION_COSTS` entry named ``cost``."""
    if callable(cost):
        return cost
    try:
        return TRANSITION_COSTS[cost]
    except KeyError:
        raise ValueError(f"unknown transition cost {cost!r}; known: {sorted(TRANSITION_COSTS)}") from None
