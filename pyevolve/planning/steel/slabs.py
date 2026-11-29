"""Steel slab data: reading the CSV files, the bundled datasets and grouping slabs into orders.

The bundled CSV files in ``pyevolve/planning/data/steel`` have one slab per row with the columns
``width, thickness_end, carbon_content, weight, piece_id, carbon_group, mold_group, job_id``.
A slab is a dict of one CSV row with the numeric columns converted to numbers (:func:`read_slabs`).
"""

import csv
from pathlib import Path

from pyevolve.planning.datasets import DATA_ROOT

__all__ = [
    "ORDER_ATTRIBUTES",
    "SlabOrders",
    "list_steel_datasets",
    "load_steel_orders",
    "load_steel_slabs",
    "order_id_of",
    "read_slabs",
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
