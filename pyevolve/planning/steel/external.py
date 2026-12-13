"""External steel datasets: downloaded from their authors' repositories, never shipped with Pyevolve3.

Pyevolve3 only stores where a dataset lives (repository, pinned commit, file paths) and the SHA-256 of every file, in :data:`EXTERNAL_DATASETS`.
:func:`download_external_dataset` fetches the files into a cache folder outside the package and the git work tree and checks every checksum; nothing is downloaded at import time or by :func:`~pyevolve.planning.steel.slabs.list_steel_datasets`, which lists only the bundled files.

The one external dataset so far is ``torres2024``, the Nucor coil instances of Torres et al. (2024), *Optimizing the production schedule of a steel plant*, EJOR, doi:10.1016/j.ejor.2023.10.005, from https://github.com/borelian/TorresEtAl2023.
That repository has no licence: all rights stay with its authors, so the files are not redistributed and are downloaded from the original repository.

:func:`torres_to_slabs` converts a Torres instance (one coil per row, inches and pounds) into slab dicts in the format of the bundled datasets (mm, metric tonnes), with a ``grade`` label instead of ``carbon_content``; :func:`load_external_orders` downloads (if needed), converts and groups them into orders (:class:`~pyevolve.planning.steel.slabs.SlabOrders`).
The instances are named ``torres2024_A`` ...
``torres2024_D`` and ``torres2024_small1`` ...
``torres2024_small9`` (:func:`list_external_instances`).

Cache folder (:func:`external_cache_dir`): the ``cache_dir`` argument, else the environment variable ``PYEVOLVE_DATA_DIR``, else the user cache directory (``$XDG_CACHE_HOME`` or ``~/.cache`` on Linux and macOS, ``%LOCALAPPDATA%`` on Windows) + ``pyevolve/external``; the files go to ``<that folder>/<dataset>/<commit>/<path in the repository>``.
On a machine without network access, copy the files there by hand (the error message names every URL and path); they are checked like downloaded ones.

Command line::

    python -m pyevolve.planning.steel download torres2024 [--cache-dir DIR] [--force]
"""  # noqa: E501

import argparse
import csv
import hashlib
import os
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.request import urlopen

from pyevolve.planning.steel.costs import MM_PER_INCH
from pyevolve.planning.steel.slabs import SlabOrders

__all__ = [
    "CACHE_ENVIRONMENT_VARIABLE",
    "EXTERNAL_DATASETS",
    "EXTERNAL_INSTANCES",
    "ExternalDataError",
    "ExternalDataset",
    "KG_PER_POUND",
    "POUNDS_PER_TONNE",
    "TORRES_COLUMNS",
    "describe_dataset",
    "download_external_dataset",
    "external_cache_dir",
    "external_file",
    "is_external_instance",
    "list_external_instances",
    "load_external_orders",
    "load_external_slabs",
    "read_torres_coils",
    "read_torres_grade_change_costs",
    "torres_to_slabs",
]

#: Environment variable that sets the cache folder of the external datasets.
CACHE_ENVIRONMENT_VARIABLE = "PYEVOLVE_DATA_DIR"

#: Kilograms per avoirdupois pound (exact).
KG_PER_POUND = 0.45359237
#: Pounds per metric tonne (2204.62...).
POUNDS_PER_TONNE = 1000 / KG_PER_POUND


class ExternalDataError(OSError):
    """An external dataset file could not be downloaded or failed its checksum."""


@dataclass(frozen=True)
class ExternalDataset:
    """Where an external dataset lives: ``repository`` (GitHub ``owner/name``), the pinned ``commit``, its ``files`` as ``(path in the repository, SHA-256)``, how to cite it, its ``licence`` status and a ``note`` (e.g. on copies elsewhere)."""  # noqa: E501

    name: str
    repository: str
    commit: str
    files: tuple
    citation: str
    doi: str
    licence: str
    note: str = ""

    def url(self, path):
        """The raw download URL of ``path`` at the pinned commit."""
        return f"https://raw.githubusercontent.com/{self.repository}/{self.commit}/{path}"

    @property
    def repository_url(self):
        return f"https://github.com/{self.repository}"


_TORRES_COMMIT = "9f6efb358f2607f3c11d7685a88f9f86381f8344"
#: Files of the Torres et al. instances at the pinned commit: ``(path in the repository, SHA-256)``.
_TORRES_FILES = (
    ("Instances/instanceA.csv", "64b79a69ab8cb9938f0ee79e6aa227fc07f6cbc5e9c282dcdf541ea3fd7b3a5a"),
    ("Instances/instanceB.csv", "16bd4d68cad399683cc4f69a8b8116d9a910ce6a24a71a8e099c85d3d8887221"),
    ("Instances/instanceC.csv", "a7761724a0141caf1ea018c4ecc53e47ab27ece5031b1ccfb82ff0412e1cc2be"),
    ("Instances/instanceD.csv", "d4f7c711a23b076d1fa1f8003bee647bdcb5328c58ce1c30cfb8b8f27aa9c384"),
    ("Instances/grade_change_costs.csv", "4074f4bb744a62837fd1754f164327d9b8c4fb76d879e79fc644ba75d44aebeb"),
    ("Instances/small_instances/small1.csv", "ae282ed7903b7c22b1fcde0946030711fee8d0e000a4b2acd836cdb3d85aeb3e"),
    ("Instances/small_instances/small2.csv", "84acac8c884f74caaaca90db05511a8d3c51c417903ac0e6bdf8a1b2081f3459"),
    ("Instances/small_instances/small3.csv", "82a5c3ba0ffef1aa015ab117fe208aa7c9088d44f771daf8014e4a4e25554461"),
    ("Instances/small_instances/small4.csv", "5ef279e9b3dd2cd727066aa8f5445c85056075dd43bdc4e4e45faacb1b2a0c33"),
    ("Instances/small_instances/small5.csv", "972263f2fc99e82a10d0e97e24b11a4fb1169a783a097cb918f68828dda95a7e"),
    ("Instances/small_instances/small6.csv", "429ebfa38dc2a188ce16d66356aaee2144a76169075957e2b1ce765166760e01"),
    ("Instances/small_instances/small7.csv", "6efdba3d2b21a9b5ee132fdc6828b81f6ddfde5f699cfb3bb131973188af0c3c"),
    ("Instances/small_instances/small8.csv", "af5d4cdd3363dc8435be2a20638960c79afc4e1ea5f3d142f65f17845a30967b"),
    ("Instances/small_instances/small9.csv", "ad15b00cf1a6d4fa7398bf2024362df125c03230aa06760b82a25bd2d6c4c622"),
)

#: The external datasets by name.
EXTERNAL_DATASETS = {
    "torres2024": ExternalDataset(
        name="torres2024",
        repository="borelian/TorresEtAl2023",
        commit=_TORRES_COMMIT,
        files=_TORRES_FILES,
        citation="Torres, A. et al. (2024). Optimizing the production schedule of a steel plant. "
                 "European Journal of Operational Research.",
        doi="10.1016/j.ejor.2023.10.005",
        licence="none: all rights reserved by the authors; not redistributed, downloaded from the original repository",
        note="A byte-identical copy of the instances is in "
             "https://github.com/jenifer-mcclary/Iterated_Greedy_for_Steel_Coil_Scheduling_BeckerEtAl.",
    ),
}

#: External instance name -> (dataset name, path in its repository).
EXTERNAL_INSTANCES = {
    **{f"torres2024_{letter}": ("torres2024", f"Instances/instance{letter}.csv") for letter in "ABCD"},
    **{f"torres2024_small{number}": ("torres2024", f"Instances/small_instances/small{number}.csv")
       for number in range(1, 10)},
}


def list_external_instances(dataset=None):
    """Return the names of the external instances (of ``dataset`` only, if given), in a fixed order; no download."""
    return [name for name, (source, _) in EXTERNAL_INSTANCES.items() if dataset in (None, source)]


def is_external_instance(name):
    """Return whether ``name`` is an external instance (:data:`EXTERNAL_INSTANCES`)."""
    return name in EXTERNAL_INSTANCES


def _dataset(name):
    try:
        return EXTERNAL_DATASETS[name]
    except KeyError:
        raise ValueError(f"unknown external dataset {name!r}; known: {sorted(EXTERNAL_DATASETS)}") from None


def _user_cache_root():
    """The user cache directory + ``pyevolve/external`` (``%LOCALAPPDATA%`` on Windows, else ``$XDG_CACHE_HOME`` or ``~/.cache``)."""  # noqa: E501
    if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        base = Path(os.environ["LOCALAPPDATA"])
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return base / "pyevolve" / "external"


def external_cache_dir(name, cache_dir=None):
    """Return the folder that holds (or will hold) the files of the external dataset ``name``.

    ``<root>/<name>/<commit>``, the root being ``cache_dir``, else ``$PYEVOLVE_DATA_DIR``, else the user cache directory + ``pyevolve/external``.
    A root inside the installed ``pyevolve`` package raises ``ValueError``: the data must never end up in the package.
    """  # noqa: E501
    dataset = _dataset(name)
    root = cache_dir or os.environ.get(CACHE_ENVIRONMENT_VARIABLE) or _user_cache_root()
    root = Path(root).expanduser().resolve()
    package = Path(__file__).resolve().parents[2]
    if root == package or package in root.parents:
        raise ValueError(f"the cache folder {root} is inside the pyevolve package; choose a folder outside it")
    return root / dataset.name / dataset.commit


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 16), b""):
            digest.update(block)
    return digest.hexdigest()


def _manual_help(dataset, folder):
    lines = [f"Without network access, download these files elsewhere and put them under {folder}:"]
    lines += [f"  {dataset.url(path)}\n    -> {folder / path}" for path, _ in dataset.files]
    return "\n".join(lines)


def _fetch(url, target, expected):
    """Download ``url`` to ``target`` through a temporary file in the same folder; check its SHA-256 before the rename."""  # noqa: E501
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".part", dir=target.parent)
    try:
        with os.fdopen(handle, "wb") as out, urlopen(url, timeout=60) as response:  # noqa: S310 (fixed https URLs)
            while True:
                block = response.read(1 << 16)
                if not block:
                    break
                out.write(block)
        actual = _sha256(temporary)
        if actual != expected:
            raise ExternalDataError(f"checksum mismatch for {url}: expected SHA-256 {expected}, got {actual}; the "
                                    "file was not kept")
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)


def download_external_dataset(name, cache_dir=None, force=False):
    """Download the files of the external dataset ``name`` into its cache folder (:func:`external_cache_dir`); return the folder.

    Every file is checked against its SHA-256 in :data:`EXTERNAL_DATASETS`.
    A cached file with the right checksum is not downloaded again (unless ``force``); one with a wrong checksum is downloaded again.
    A downloaded file with a wrong checksum is deleted and raises :class:`ExternalDataError`, as does a failed download (its message names every URL and the paths to copy the files to by hand).
    """  # noqa: E501
    dataset = _dataset(name)
    folder = external_cache_dir(name, cache_dir)
    folder.mkdir(parents=True, exist_ok=True)
    ignore = folder.parent / ".gitignore"  # in case someone puts the cache inside a git work tree
    if not ignore.exists():
        ignore.write_text("# external data, downloaded by pyevolve.planning.steel.external; never commit it\n*\n")
    for path, expected in dataset.files:
        target = folder / path
        if not force and target.is_file() and _sha256(target) == expected:
            continue
        url = dataset.url(path)
        try:
            _fetch(url, target, expected)
        except ExternalDataError:
            raise
        except OSError as error:  # URLError, timeouts, ...
            raise ExternalDataError(f"could not download {url} ({error}).\n{_manual_help(dataset, folder)}") from error
    return folder


def external_file(name, path, cache_dir=None, download=True):
    """Return the local path of ``path`` of the external dataset ``name``, checked against its SHA-256.

    With ``download`` a missing or changed file is downloaded first (:func:`download_external_dataset`); without it they raise :class:`ExternalDataError`.
    """  # noqa: E501
    dataset = _dataset(name)
    expected = dict(dataset.files).get(path)
    if expected is None:
        raise ValueError(f"{path!r} is not a file of the external dataset {name!r}")
    folder = external_cache_dir(name, cache_dir)
    target = folder / path
    if target.is_file() and _sha256(target) == expected:
        return target
    if not download:
        state = "has a wrong checksum" if target.is_file() else "is missing"
        raise ExternalDataError(f"{target} {state}; run python -m pyevolve.planning.steel download {name}.\n"
                                f"{_manual_help(dataset, folder)}")
    download_external_dataset(name, cache_dir)
    return target


# ---------------------------------------------------------------------------------------------------------------
# Torres et al. (2024): one coil per row, inches and pounds
# ---------------------------------------------------------------------------------------------------------------

#: The columns of a Torres et al. instance file (as in the files; the units are inches and pounds).
TORRES_COLUMNS = ("Grade", "Gauge", "OrderWidth", "Weight", "CoilLength", "EdgeCode", "CleanSteelCategory",
                  "CastWidth", "Caster", "RollerCampaign", "MustCast, OrderBook, Stock")
_TORRES_NUMBERS = {"Gauge": float, "OrderWidth": float, "Weight": float, "CoilLength": float, "CastWidth": float,
                   "Caster": int, "RollerCampaign": int, "MustCast, OrderBook, Stock": int}


def read_torres_coils(source):
    """Read a Torres et al. instance (a path or a file object) into one dict per coil with every column.

    Numbers are converted (``Gauge``, ``OrderWidth``, ``CastWidth`` in inches, ``Weight`` in pounds, ``CoilLength``, and the integer codes ``Caster``, ``RollerCampaign``, ``MustCast, OrderBook, Stock``); ``Grade``, ``EdgeCode`` and ``CleanSteelCategory`` stay strings.
    Nothing is dropped, so the columns that :func:`torres_to_slabs` leaves out stay available.
    """  # noqa: E501
    if isinstance(source, (str, Path)):
        with open(source, newline="", encoding="utf-8-sig") as handle:
            return read_torres_coils(handle)
    reader = csv.DictReader(source)
    missing = [column for column in TORRES_COLUMNS if column not in (reader.fieldnames or ())]
    if missing:
        raise ValueError(f"not a Torres et al. instance: missing columns {missing}")
    return [{key: _TORRES_NUMBERS[key](value) if key in _TORRES_NUMBERS else value for key, value in row.items()}
            for row in reader]


def torres_to_slabs(source, width="order"):
    """Convert a Torres et al. instance (a path, a file object or the rows of :func:`read_torres_coils`) into slab dicts.

    Every coil becomes one slab in the format of the bundled datasets, in file order:

    - ``width`` (mm): ``OrderWidth`` x 25.4, or ``CastWidth`` x 25.4 with ``width="cast"``
    - ``thickness_end`` (mm): ``Gauge`` x 25.4
    - ``weight`` (metric tonnes): ``Weight`` (pounds) / :data:`POUNDS_PER_TONNE`
    - ``grade``: ``Grade`` as it is (a label such as ``"Grade_11"``); there is no ``carbon_content``, the data has none
    - ``piece_id``: ``"<order>_<piece>"``; an order is a group of coils with the same (``Grade``, ``Gauge``, ``OrderWidth``), numbered from 1 in the order of their first coil in the file, and ``piece`` numbers its coils from 1 in file order

    Full precision is kept (no rounding).
    ``CoilLength``, ``EdgeCode``, ``CleanSteelCategory``, ``CastWidth`` (unless ``width="cast"``), ``Caster``, ``RollerCampaign`` and ``MustCast, OrderBook, Stock`` are dropped; :func:`read_torres_coils` keeps them.
    With ``width="cast"`` the coils of an order may differ in width, so a campaign model refuses them unless the orders are regrouped.
    """  # noqa: E501
    if width not in ("order", "cast"):
        raise ValueError(f"width must be 'order' or 'cast', got {width!r}")
    coils = source if isinstance(source, list) else read_torres_coils(source)
    width_column = "OrderWidth" if width == "order" else "CastWidth"
    orders, slabs = {}, []
    for coil in coils:
        key = (coil["Grade"], coil["Gauge"], coil["OrderWidth"])
        number = orders.setdefault(key, [len(orders) + 1, 0])
        number[1] += 1
        slabs.append({
            "width": coil[width_column] * MM_PER_INCH,
            "thickness_end": coil["Gauge"] * MM_PER_INCH,
            "weight": coil["Weight"] / POUNDS_PER_TONNE,
            "grade": coil["Grade"],
            "piece_id": f"{number[0]}_{number[1]}",
        })
    return slabs


def read_torres_grade_change_costs(source):
    """Read ``grade_change_costs.csv`` of Torres et al. into ``{from grade: {to grade: cost or None}}``.

    The matrix is asymmetric; a blank cell (``None``) is a forbidden change.
    The costs are in the authors' own units, not in the units of :mod:`~pyevolve.planning.steel.costs`.
    """
    if isinstance(source, (str, Path)):
        with open(source, newline="", encoding="utf-8-sig") as handle:
            return read_torres_grade_change_costs(handle)
    rows = list(csv.reader(source))
    grades = rows[0][1:]
    return {row[0]: {to: float(cell) if cell.strip() else None for to, cell in zip(grades, row[1:])}
            for row in rows[1:] if row}


def load_external_slabs(name, cache_dir=None, download=True, width="order"):
    """Return the slab dicts of the external instance ``name`` (:func:`list_external_instances`), downloading the dataset if needed (:func:`external_file`)."""  # noqa: E501
    try:
        dataset, path = EXTERNAL_INSTANCES[name]
    except KeyError:
        raise ValueError(f"unknown external instance {name!r}; known: {list(EXTERNAL_INSTANCES)}") from None
    return torres_to_slabs(external_file(dataset, path, cache_dir, download), width=width)


def load_external_orders(name, cache_dir=None, download=True, width="order"):
    """Load the external instance ``name`` grouped into orders (:class:`~pyevolve.planning.steel.slabs.SlabOrders`)."""
    return SlabOrders(load_external_slabs(name, cache_dir, download, width))


def describe_dataset(name):
    """Return the citation, source and licence of the external dataset ``name`` as text."""
    dataset = _dataset(name)
    text = (f"{dataset.citation} doi:{dataset.doi}\n"
            f"Source: {dataset.repository_url} at commit {dataset.commit}\n"
            f"Licence: {dataset.licence}")
    return text + (f"\n{dataset.note}" if dataset.note else "")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m pyevolve.planning.steel download",
                                     description="Download an external steel dataset into the cache and check it.")
    parser.add_argument("dataset", choices=sorted(EXTERNAL_DATASETS))
    parser.add_argument("--cache-dir", type=Path,
                        help=f"cache root (default: ${CACHE_ENVIRONMENT_VARIABLE}, else the user cache directory)")
    parser.add_argument("--force", action="store_true", help="download every file again")
    args = parser.parse_args(argv)
    print(describe_dataset(args.dataset))
    try:
        folder = download_external_dataset(args.dataset, args.cache_dir, args.force)
    except ExternalDataError as error:
        sys.exit(str(error))
    print(f"{len(_dataset(args.dataset).files)} files checked in {folder}")
