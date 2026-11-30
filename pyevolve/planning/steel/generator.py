"""Synthetic backlog generator: random customer orders split into slabs, in the format of the bundled CSV files.

It follows the synthetic backlog data generator of the steel sequencing paper (its Table 1), restricted to the
columns the transition and campaign costs of :mod:`pyevolve.planning.steel` read:

==================  ===============================================================================================
column              how it is generated
==================  ===============================================================================================
``width``           mm, symmetric truncated bimodal normal (STBN): modes 1250 and 1750 mm, standard deviation
                    125 mm, truncated to 1000-2000 mm (each mode is picked with probability 1/2, values outside the
                    range are drawn again)
``thickness_end``   mm, the CSP thickness computed from the order: ``order weight / (density * width * CSP length)``
                    with the CSP length uniform in 3.5e6-7.5e6 mm and the steel density 7.9 t/m^3 (the paper writes
                    "7.9 kg/m^3"; 7.9 t/m^3 = 7.9 g/cm^3 is the density of steel)
``carbon_content``  mass %, uniform in 0.03-0.27
``weight``          tonnes per slab: the order weight (uniform in 250-350 t) split into ``pieces_per_order`` equal
                    pieces (25-35 t each for the paper's 10 pieces)
``carbon_group``    10 for low carbon (``carbon_content <= 0.13``), else 100, as in the bundled data (not in the
                    paper); used by :func:`~pyevolve.planning.steel.costs.simple_transition_cost`
``piece_id``        ``"<order>_<piece>"``: orders numbered from 1, pieces numbered from 1 across the whole file;
                    groups the slabs into orders (:class:`~pyevolve.planning.steel.slabs.SlabOrders`)
==================  ===============================================================================================

All pieces of an order are identical (same width, thickness, carbon content, weight), as the order models require.

Left out, because no cost uses them: the annealing temperature, the CSP length itself, the CG thickness (the paper
only says it is a logarithmic transformation of the CSP thickness) and the CSP/CG sales decision: ``thickness_end``
is always the CSP thickness, as in the bundled ``slab_data_csp_final_*`` files.

Differences from the bundled ``slab_data_csp_final_*`` files, which were made with other settings: their widths come
from the upper mode only (about 1500-2000 mm) and their carbon contents from the levels 0.03, 0.07, ..., 0.23.
Both can be reproduced with the arguments of :func:`generate_slabs`, e.g.
``generate_slabs(200, width_modes=(1750,), width_range=(1500, 2000), carbon_levels=(0.03, 0.07, 0.11, 0.15, 0.19,
0.23))``.

Command line::

    python -m pyevolve.planning.steel.generate 200 -o slabs.csv [--pieces 10] [--seed 1]
"""

import argparse
import csv
import random
import sys

__all__ = [
    "DEFAULT_CARBON_GROUP_LIMIT",
    "SLAB_COLUMNS",
    "STEEL_DENSITY",
    "default_carbon_group",
    "generate_slabs",
    "truncated_bimodal_normal",
    "write_slabs_csv",
]

#: Columns written by :func:`write_slabs_csv`, in the order of the bundled files.
SLAB_COLUMNS = ("width", "thickness_end", "carbon_content", "weight", "piece_id", "carbon_group")

#: Steel density in t/m^3 (= 7.9e-9 t/mm^3).
STEEL_DENSITY = 7.9

_MM3_PER_M3 = 1e9

#: Largest carbon content (mass %) of carbon group 10; higher contents are group 100.
DEFAULT_CARBON_GROUP_LIMIT = 0.13


def default_carbon_group(carbon_content):
    """Carbon group of the bundled data: 10 for ``carbon_content <= 0.13`` %, else 100."""
    return 10 if carbon_content <= DEFAULT_CARBON_GROUP_LIMIT else 100


def truncated_bimodal_normal(rng, modes=(1250, 1750), sigma=125, low=1000, high=2000):
    """Draw from the equal mixture of ``N(mode, sigma)`` over ``modes``, truncated to ``[low, high]`` by rejection."""
    if not low < high:
        raise ValueError(f"need low < high, got {low}, {high}")
    while True:
        value = rng.gauss(rng.choice(modes), sigma)
        if low <= value <= high:
            return value


def generate_slabs(n_orders, pieces_per_order=10, seed=None, rng=None, *,
                   width_modes=(1250, 1750), width_sigma=125, width_range=(1000, 2000),
                   csp_length_range=(3.5e6, 7.5e6), order_weight_range=(250, 350),
                   carbon_range=(0.03, 0.27), carbon_levels=None, carbon_decimals=2,
                   density=STEEL_DENSITY, carbon_group=default_carbon_group):
    """Return ``n_orders * pieces_per_order`` slab dicts (columns :data:`SLAB_COLUMNS`), order by order.

    - ``seed`` / ``rng``: a seed for a private ``random.Random``, or a ``random.Random`` to draw from (the global
      random state is never touched)
    - ``width_*``: the STBN width distribution in mm (:func:`truncated_bimodal_normal`)
    - ``csp_length_range`` (mm), ``order_weight_range`` (t): uniform ranges of the CSP length and order weight
    - ``carbon_range``: uniform carbon content in mass %, rounded to ``carbon_decimals``; with ``carbon_levels``
      the content is picked uniformly from those levels instead
    - ``density``: steel density in t/m^3, for the thickness
    - ``carbon_group(carbon_content)``: the ``carbon_group`` column
    """
    if n_orders < 1 or pieces_per_order < 1:
        raise ValueError("need at least one order and one piece per order")
    if rng is None:
        rng = random.Random(seed)
    elif seed is not None:
        raise ValueError("pass seed or rng, not both")
    slabs = []
    piece = 0
    for order in range(1, n_orders + 1):
        width = truncated_bimodal_normal(rng, width_modes, width_sigma, *width_range)
        csp_length = rng.uniform(*csp_length_range)
        order_weight = rng.uniform(*order_weight_range)
        if carbon_levels:
            carbon = rng.choice(carbon_levels)
        else:
            carbon = round(rng.uniform(*carbon_range), carbon_decimals)
        thickness = order_weight / (density / _MM3_PER_M3 * width * csp_length)
        for _ in range(pieces_per_order):
            piece += 1
            slabs.append({
                "width": width,
                "thickness_end": thickness,
                "carbon_content": carbon,
                "weight": order_weight / pieces_per_order,
                "piece_id": f"{order}_{piece}",
                "carbon_group": carbon_group(carbon),
            })
    return slabs


def write_slabs_csv(slabs, out):
    """Write slab dicts as CSV with the :data:`SLAB_COLUMNS` header to a path or a text file object."""
    if isinstance(out, str) or hasattr(out, "__fspath__"):
        with open(out, "w", newline="") as handle:
            write_slabs_csv(slabs, handle)
        return
    writer = csv.DictWriter(out, fieldnames=SLAB_COLUMNS, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()
    writer.writerows(slabs)


def main(argv=None):
    """Command line (run as ``python -m pyevolve.planning.steel.generate``): ``N_ORDERS [-o FILE] [--pieces P]
    [--seed S]``."""
    parser = argparse.ArgumentParser(description="Generate a synthetic steel slab backlog CSV.")
    parser.add_argument("orders", type=int, help="number of customer orders")
    parser.add_argument("-o", "--output", help="CSV file to write (default: standard output)")
    parser.add_argument("--pieces", type=int, default=10, help="slabs per order (default: 10)")
    parser.add_argument("--seed", type=int, help="random seed")
    args = parser.parse_args(argv)
    slabs = generate_slabs(args.orders, args.pieces, seed=args.seed)
    write_slabs_csv(slabs, args.output or sys.stdout)
