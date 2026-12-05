"""Synthetic backlog generator: random customer orders split into slabs, in the format of the bundled CSV files.

It follows the synthetic backlog data generator of the steel sequencing paper  Table 1: InBook Merten, Daniel / Hütt, Marc-Thorsten / Uygun, Yilmaz / Özgür, Atilla / Klein, Carsten-Andreas Novel Genetic Algorithm for Simultaneous Scheduling of Two Distinct Steel Production Lines 2024, Steel 4.0, Springer International Publishing, p. 167-187

restricted to the columns the transition and campaign costs of :mod:`pyevolve.planning.steel` read, except for the order weights: instead of the paper's 250-350 t orders split into ten 25-35 t pieces, an order weighs 50-400 t and is split into pieces of exactly 10 t.

==================  =============================================================================================== column              how it is generated ==================  =============================================================================================== ``width``           mm, symmetric truncated bimodal normal (STBN): modes 1250 and 1750 mm, standard deviation
                    125 mm, truncated to 1000-2000 mm (each mode is picked with probability 1/2, values outside the
                    range are drawn again)
``thickness_end``   mm, the CSP thickness computed from the order: ``order weight / (density * width * CSP length)``
                    with the CSP length uniform in 3.5e6-7.5e6 mm and the steel density 7.9 t/m^3 (the paper writes
                    "7.9 kg/m^3"; 7.9 t/m^3 = 7.9 g/cm^3 is the density of steel)
``carbon_content``  mass %, uniform in 0.03-0.27, or picked from a few carbon levels (``carbon_levels``) ``weight``          tonnes per slab, always 10 t: the order weight is a multiple of 10 t, uniform over 50, 60, ...,
                    400 t (so an order has 5-40 pieces); the paper uses 250-350 t split into ten 25-35 t pieces
``piece_id``        ``"<order>_<piece>"``: orders numbered from 1, pieces numbered from 1 across the whole file;
                    groups the slabs into orders (:class:`~pyevolve.planning.steel.slabs.SlabOrders`)
==================  ===============================================================================================

All pieces of an order are identical (same width, thickness, carbon content, weight), as the order models require.

Left out, because no cost uses them: the annealing temperature, the CSP length itself, the CG thickness (the paper only says it is a logarithmic transformation of the CSP thickness) and the CSP/CG sales decision: ``thickness_end`` is always the CSP thickness, as in the bundled ``slab_data_csp_final_*`` files.

**Size of a backlog.**
Either a number of orders (``n_orders``) or a total tonnage (``total_weight``): with a total tonnage, orders are added until the backlog weighs exactly that much (:func:`production_weight` turns days of production into tonnes: ``days * heats_per_day * heat_size``, by default 25 heats of 200 t = 5000 t per day).

**Bundled synthetic datasets** (:data:`SYNTHETIC_DATASETS`, written by :func:`write_synthetic_datasets`): 1, 2 and 7 days of production (5000, 10000 and 35000 t), 10 carbon levels, 2 seeds each, e.g. ``slab_data_synthetic_1day_seed1``.

**Article datasets** (:data:`ARTICLE_DATASETS`, also bundled, written by ``--article-datasets DIR``): a grid of generator settings for the crossover comparison of example 14, named after their settings, ``slab_data_synthetic_<days>day_c<carbon levels>_o<order weight range>_seed<seed>``, e.g. ``slab_data_synthetic_2day_c5_o250-350_seed3`` (``ccont``: continuous carbon content):

- 1 and 2 days x carbon levels 5, 10 and continuous x order weights 50-400 t and 250-350 t x seeds 1, 2, 3 (36 datasets)
- 7 days x 10 carbon levels x both order weight ranges x seed 1 (2 datasets)

All with 10 t pieces.
The cells ``c10_o50-400`` with seeds 1 and 2 hold the same slabs as the :data:`SYNTHETIC_DATASETS` of the same size and seed (same settings), under the systematic name.
Example 14 selects them, with the two ``slab_data_csp_final_*`` datasets, by ``--dataset article``.

Differences from the bundled ``slab_data_csp_final_*`` files, which were made with other settings: they have ten 25-35 t pieces per order (250-350 t orders), their widths come from the upper mode only (about 1500-2000 mm) and their carbon contents from the levels 0.03, 0.07, ..., 0.23.
The widths and carbon contents can be reproduced with the arguments of :func:`generate_slabs`, e.g. ``generate_slabs(200, width_modes=(1750,), width_range=(1500, 2000), carbon_levels=(0.03, 0.07, 0.11, 0.15, 0.19, 0.23))``; the pieces always weigh ``piece_weight``.

Command line (``pyevolve_steel_generate``, installed with the package)::

    pyevolve_steel_generate --orders 200 -o slabs.csv [--seed 1]            # a number of orders
    pyevolve_steel_generate --days 2 [--heats-per-day 25] [--heat-size 200] -o slabs.csv   # days of production
    pyevolve_steel_generate --days 7 --carbon-levels 10 --seed 1 -o slabs.csv
    pyevolve_steel_generate --synthetic-datasets DIR                        # rewrite the bundled synthetic datasets
    pyevolve_steel_generate --article-datasets DIR                          # rewrite the bundled article datasets
"""  # noqa: E501

import argparse
import csv
import math
import random
import sys
from pathlib import Path

__all__ = [
    "ARTICLE_DATASETS",
    "HEAT_SIZE",
    "HEATS_PER_DAY",
    "SLAB_COLUMNS",
    "STEEL_DENSITY",
    "SYNTHETIC_DATASETS",
    "evenly_spaced_levels",
    "generate_slabs",
    "production_weight",
    "truncated_bimodal_normal",
    "write_slabs_csv",
    "article_dataset_name",
    "write_synthetic_datasets",
]

#: Columns written by :func:`write_slabs_csv`, in the order of the bundled files.
SLAB_COLUMNS = ("width", "thickness_end", "carbon_content", "weight", "piece_id")

#: Steel density in t/m^3 (= 7.9e-9 t/mm^3).
STEEL_DENSITY = 7.9

_MM3_PER_M3 = 1e9

#: Heats a plant casts per day: the middle of a normal 20-30.
HEATS_PER_DAY = 25

#: Tonnes of liquid steel per heat (as the default ``CampaignRules.heat_size``).
HEAT_SIZE = 200


def production_weight(days, heats_per_day=HEATS_PER_DAY, heat_size=HEAT_SIZE):
    """Tonnes a plant produces in ``days``: ``days * heats_per_day * heat_size`` (1 day = 25 x 200 t = 5000 t)."""
    return days * heats_per_day * heat_size


def evenly_spaced_levels(count, low=0.03, high=0.27, decimals=3):
    """Return ``count`` evenly spaced values from ``low`` to ``high`` (both included), rounded to ``decimals``.

    ``evenly_spaced_levels(10)`` gives the carbon levels 0.03, 0.057, 0.083, 0.11, 0.137, ..., 0.27 %.
    """
    if count < 1:
        raise ValueError(f"need at least one level, got {count}")
    if count == 1:
        return (round((low + high) / 2, decimals),)
    step = (high - low) / (count - 1)
    return tuple(round(low + i * step, decimals) for i in range(count))


def truncated_bimodal_normal(rng, modes=(1250, 1750), sigma=125, low=1000, high=2000):
    """Draw from the equal mixture of ``N(mode, sigma)`` over ``modes``, truncated to ``[low, high]`` by rejection."""
    if not low < high:
        raise ValueError(f"need low < high, got {low}, {high}")
    while True:
        value = rng.gauss(rng.choice(modes), sigma)
        if low <= value <= high:
            return value


def _splittable(pieces, min_pieces, max_pieces):
    """True if ``pieces`` can be split into orders of ``min_pieces`` to ``max_pieces`` pieces (some ``k`` orders with ``k * min_pieces <= pieces <= k * max_pieces``)."""  # noqa: E501
    orders = math.ceil(pieces / max_pieces)
    return orders * min_pieces <= pieces


def _draw_pieces(rng, min_pieces, max_pieces, remaining):
    """Number of pieces of the next order; with ``remaining`` (pieces left of a total) the draw never leaves a rest that cannot be split into orders (too small for an order, or e.g. 36-49 pieces with 25-35 pieces per order), and takes the whole rest when it fits one order."""  # noqa: E501
    if remaining is None:
        return rng.randint(min_pieces, max_pieces)
    choices = [pieces for pieces in range(min_pieces, min(max_pieces, remaining - min_pieces) + 1)
               if _splittable(remaining - pieces, min_pieces, max_pieces)]
    if remaining <= max_pieces:
        choices.append(remaining)
    if not choices:
        raise ValueError("the total weight cannot be split into orders of the order weight range")
    return rng.choice(choices)


def _piece_counts(piece_weight, order_weight_range, n_orders, total_weight):
    """Check the size arguments of :func:`generate_slabs`; return ``(min_pieces, max_pieces, total_pieces)`` per order and in total (``None`` without ``total_weight``)."""  # noqa: E501
    if (n_orders is None) == (total_weight is None):
        raise ValueError("pass either n_orders or total_weight")
    if n_orders is not None and n_orders < 1:
        raise ValueError("need at least one order")
    if piece_weight <= 0:
        raise ValueError(f"piece_weight must be positive, got {piece_weight}")
    min_pieces = max(1, math.ceil(order_weight_range[0] / piece_weight))
    max_pieces = math.floor(order_weight_range[1] / piece_weight)
    if min_pieces > max_pieces:
        raise ValueError(f"no multiple of {piece_weight} t lies in the order weight range {order_weight_range}")
    if total_weight is None:
        return min_pieces, max_pieces, None
    total_pieces = round(total_weight / piece_weight)
    if total_pieces < min_pieces or not math.isclose(total_pieces * piece_weight, total_weight):
        raise ValueError(f"total_weight {total_weight} must be a multiple of the piece weight {piece_weight} "
                         f"of at least {min_pieces * piece_weight} t")
    return min_pieces, max_pieces, total_pieces


def generate_slabs(n_orders=None, seed=None, rng=None, *, total_weight=None, piece_weight=10,  # noqa: PLR0913
                   order_weight_range=(50, 400), width_modes=(1250, 1750), width_sigma=125,
                   width_range=(1000, 2000), csp_length_range=(3.5e6, 7.5e6), carbon_range=(0.03, 0.27),
                   carbon_levels=None, carbon_decimals=2, density=STEEL_DENSITY):
    """Return the slab dicts (columns :data:`SLAB_COLUMNS`) of random orders, order by order.

    - ``n_orders`` or ``total_weight`` (exactly one): the number of orders, or the backlog's total weight in tonnes (a multiple of ``piece_weight``; e.g. :func:`production_weight` of some days): orders are drawn until the total is reached exactly; the last orders are drawn only from the weights that leave a rest that still makes an order, so every order stays in ``order_weight_range``
    - ``seed`` / ``rng``: a seed for a private ``random.Random``, or a ``random.Random`` to draw from (the global random state is never touched)
    - ``piece_weight`` (t): the weight of every slab; ``order_weight_range`` (t): the order weight is a multiple of ``piece_weight`` in this range, every multiple equally likely (50-400 t: 5-40 pieces of 10 t)
    - ``width_*``: the STBN width distribution in mm (:func:`truncated_bimodal_normal`)
    - ``csp_length_range`` (mm): uniform range of the CSP length
    - ``carbon_range``: uniform carbon content in mass %, rounded to ``carbon_decimals``; with ``carbon_levels`` the content is picked uniformly from those levels instead (a number ``n`` means ``n`` evenly spaced levels over ``carbon_range``, :func:`evenly_spaced_levels`)
    - ``density``: steel density in t/m^3, for the thickness
    """  # noqa: E501
    min_pieces, max_pieces, remaining = _piece_counts(piece_weight, order_weight_range, n_orders, total_weight)
    if isinstance(carbon_levels, int):
        carbon_levels = evenly_spaced_levels(carbon_levels, *carbon_range)
    if rng is None:
        rng = random.Random(seed)
    elif seed is not None:
        raise ValueError("pass seed or rng, not both")
    slabs = []
    piece = 0
    order = 0
    while (order < n_orders) if remaining is None else (remaining > 0):
        order += 1
        width = truncated_bimodal_normal(rng, width_modes, width_sigma, *width_range)
        csp_length = rng.uniform(*csp_length_range)
        pieces = _draw_pieces(rng, min_pieces, max_pieces, remaining)
        if remaining is not None:
            remaining -= pieces
        order_weight = pieces * piece_weight
        if carbon_levels:
            carbon = rng.choice(carbon_levels)
        else:
            carbon = round(rng.uniform(*carbon_range), carbon_decimals)
        thickness = order_weight / (density / _MM3_PER_M3 * width * csp_length)
        for _ in range(pieces):
            piece += 1
            slabs.append({
                "width": width,
                "thickness_end": thickness,
                "carbon_content": carbon,
                "weight": piece_weight,
                "piece_id": f"{order}_{piece}",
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


#: The bundled synthetic datasets: ``name -> generate_slabs keyword arguments``; 1, 2 and 7 days of production
#: (:func:`production_weight`: 25 heats of 200 t per day), 10 carbon levels, seeds 1 and 2.
SYNTHETIC_DATASETS = {
    f"slab_data_synthetic_{days}day_seed{seed}": {
        "total_weight": production_weight(days), "carbon_levels": 10, "seed": seed,
    }
    for days in (1, 2, 7)
    for seed in (1, 2)
}


def article_dataset_name(days, carbon_levels, order_weight_range, seed):
    """``(2, 5, (250, 350), 3)`` -> ``"slab_data_synthetic_2day_c5_o250-350_seed3"`` (``carbon_levels`` None: ``ccont``)."""  # noqa: E501
    carbon = "cont" if carbon_levels is None else carbon_levels
    return f"slab_data_synthetic_{days}day_c{carbon}_o{order_weight_range[0]}-{order_weight_range[1]}_seed{seed}"


def _article_datasets():
    cells = [(days, carbon, orders, seed) for days in (1, 2) for carbon in (5, 10, None)
             for orders in ((50, 400), (250, 350)) for seed in (1, 2, 3)]
    cells += [(7, 10, orders, 1) for orders in ((50, 400), (250, 350))]
    return {article_dataset_name(*cell): {"total_weight": production_weight(cell[0]), "carbon_levels": cell[1],
                                          "order_weight_range": cell[2], "seed": cell[3]} for cell in cells}


#: The article datasets (see the module docstring): ``name -> generate_slabs keyword arguments``, a grid of size (1, 2
#: days; 7 days for two cells), carbon levels (5, 10, continuous), order weight range (50-400 t, 250-350 t) and seed.
ARTICLE_DATASETS = _article_datasets()


def write_synthetic_datasets(directory, datasets=None):
    """Write the :data:`SYNTHETIC_DATASETS` (or ``datasets``, same form) as ``<name>.csv`` into ``directory``.

    Returns the written paths.
    The bundled files are ``pyevolve/planning/data/steel``.
    """
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, settings in (SYNTHETIC_DATASETS if datasets is None else datasets).items():
        path = directory / f"{name}.csv"
        write_slabs_csv(generate_slabs(**settings), path)
        paths.append(path)
    return paths


def main(argv=None):
    """Command line, installed as ``pyevolve_steel_generate`` (see the module docstring)."""
    parser = argparse.ArgumentParser(prog="pyevolve_steel_generate",
                                     description="Generate a synthetic steel slab backlog CSV.")
    size = parser.add_mutually_exclusive_group(required=True)
    size.add_argument("--orders", type=int, help="number of customer orders")
    size.add_argument("--days", type=float, help="days of production (heats per day x heat size tonnes per day)")
    size.add_argument("--total-weight", type=float, help="total backlog weight in tonnes")
    size.add_argument("--synthetic-datasets", metavar="DIR",
                      help="write the bundled synthetic datasets (1, 2, 7 days x 2 seeds) into DIR")
    size.add_argument("--article-datasets", metavar="DIR",
                      help="write the bundled article datasets (ARTICLE_DATASETS, 38 files) into DIR")
    parser.add_argument("--heats-per-day", type=float, default=HEATS_PER_DAY,
                        help=f"heats per day for --days (default: {HEATS_PER_DAY})")
    parser.add_argument("--heat-size", type=float, default=HEAT_SIZE,
                        help=f"tonnes per heat for --days (default: {HEAT_SIZE})")
    parser.add_argument("--carbon-levels", type=int,
                        help="number of evenly spaced carbon levels (default: continuous carbon content)")
    parser.add_argument("--piece-weight", type=float, default=10, help="weight of every slab in tonnes (default: 10)")
    parser.add_argument("--seed", type=int, help="random seed")
    parser.add_argument("-o", "--output", help="CSV file to write (default: standard output)")
    args = parser.parse_args(argv)
    if args.synthetic_datasets or args.article_datasets:
        datasets = SYNTHETIC_DATASETS if args.synthetic_datasets else ARTICLE_DATASETS
        for path in write_synthetic_datasets(args.synthetic_datasets or args.article_datasets, datasets):
            print(path)
        return

    def plain(number):  # 10.0 -> 10, so whole tonnages are written as integers
        return int(number) if float(number).is_integer() else number

    total_weight = args.total_weight
    if args.days is not None:
        total_weight = production_weight(args.days, args.heats_per_day, args.heat_size)
    slabs = generate_slabs(args.orders, seed=args.seed, piece_weight=plain(args.piece_weight),
                           total_weight=None if total_weight is None else plain(total_weight),
                           carbon_levels=args.carbon_levels)
    write_slabs_csv(slabs, args.output or sys.stdout)
