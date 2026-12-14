"""External steel datasets: downloaded from their authors' repositories, never shipped with Pyevolve3.

Pyevolve3 only stores where a dataset lives (repository, pinned commit, file paths) and the SHA-256 of every file, in :data:`EXTERNAL_DATASETS`.
:func:`download_external_dataset` fetches the files into a cache folder outside the package and the git work tree and checks every checksum; nothing is downloaded at import time or by :func:`~pyevolve.planning.steel.slabs.list_steel_datasets`, which lists only the bundled files.

The external datasets (their repositories have no licence: all rights stay with the authors, so the files are not redistributed and are downloaded from the original repositories):

- ``torres2024``: the Nucor coil instances of Torres et al. (2024), *Optimizing the production schedule of a steel plant*, EJOR, doi:10.1016/j.ejor.2023.10.005, from https://github.com/borelian/TorresEtAl2023; :func:`torres_to_slabs` converts an instance (one coil per row, inches and pounds) into slab dicts (mm, metric tonnes) with a ``grade`` label instead of ``carbon_content``; instances ``torres2024_A`` to ``torres2024_D`` and ``torres2024_small1`` to ``torres2024_small9``
- ``wroks2026``: the 2022 production records of a 2250 mm hot strip mill published with Wu, Wang, Zhao & Wang (2026), *A weak-robust modeling and knowledge-driven solution approach for scheduling margin calculation of hot rolling process*, IEEE TNNLS, doi:10.1109/tnnls.2026.3690558, from https://github.com/wangty-dut/WRoKS-SMC (Excel files, read with the ``external`` extra: openpyxl, xlrd); :func:`read_wroks` reads a file, :func:`wroks_to_slabs` converts it into slab dicts with a ``grade`` label and a ``hardness_class``; instances ``wroks_roll``, ``wroks_day`` and ``wroks_week_d1`` to ``wroks_week_d7`` (the paper's ROLL, DAY and WEEK test files, the week split by production date)

:func:`load_external_orders` downloads (if needed), converts and groups an instance into orders (:class:`~pyevolve.planning.steel.slabs.SlabOrders`); :func:`list_external_instances` lists the instance names.

Cache folder (:func:`external_cache_dir`): the ``cache_dir`` argument, else the environment variable ``PYEVOLVE_DATA_DIR``, else the user cache directory (``$XDG_CACHE_HOME`` or ``~/.cache`` on Linux and macOS, ``%LOCALAPPDATA%`` on Windows) + ``pyevolve/external``; the files go to ``<that folder>/<dataset>/<commit>/<path in the repository>``.
On a machine without network access, copy the files there by hand (the error message names every URL and path); they are checked like downloaded ones.

Command line::

    python -m pyevolve.planning.steel download torres2024|wroks2026 [--cache-dir DIR] [--force]
"""  # noqa: E501

import argparse
import csv
import hashlib
import os
from collections import namedtuple
from datetime import date, datetime
from functools import lru_cache
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.request import urlopen

from pyevolve.planning.steel.costs import MM_PER_INCH, make_hardness_class_cost
from pyevolve.planning.steel.slabs import SlabOrders

__all__ = [
    "CACHE_ENVIRONMENT_VARIABLE",
    "EXTERNAL_DATASETS",
    "EXTERNAL_INSTANCES",
    "ExternalDataError",
    "ExternalDataset",
    "ExternalInstance",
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
    "read_wroks",
    "read_wroks_penalty_table",
    "torres_to_slabs",
    "WROKS_COLUMNS",
    "WROKS_HARDNESS_COLUMN",
    "WROKS_WEEK_DAYS",
    "wroks_hardness_cost",
    "wroks_to_slabs",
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

_WROKS_COMMIT = "327289445fa5b31bd2af34480c0f70932ad95db6"
#: Files of WRoKS-SMC at the pinned commit (only the data; the pickled results of the authors are never fetched).
_WROKS_FILES = (
    ("WRoKS-SMC/data/one_roll_test.xlsx", "2393d1ea1728c5b30a52db8b32c5f8fad73ebc498f2cf9896a4ab86ec2de3f04"),
    ("WRoKS-SMC/data/one_day_test.xlsx", "c80ff128579d0c7074052ffd5d8c4c6bf6cd476e2d5c2f72ca93a31db4517a9b"),
    ("WRoKS-SMC/data/one_week_test.xlsx", "141979ba7bcc2aaf4d61e836c96c489218a48d7542e87620c6ccabd289476f36"),
    ("WRoKS-SMC/data/two_mo_train.xlsx", "59738f3a1f1744ff307d9a53cda5d96fd409e61d6e7edce6201f491e6079dbd5"),
    ("WRoKS-SMC/data/test_data.xlsx", "c9001b2981ef33af8b7ca651c279f13b84ce96eb4b0d6c70caa39b14533ef6be"),
    ("WRoKS-SMC/data/penalty_func.xls", "59c286536cb4613f257ba14177ec3ca7cfd4f06a695b37906e610b7c489bc3f6"),
)
EXTERNAL_DATASETS["wroks2026"] = ExternalDataset(
    name="wroks2026",
    repository="wangty-dut/WRoKS-SMC",
    commit=_WROKS_COMMIT,
    files=_WROKS_FILES,
    citation="Wu, Y., Wang, T., Zhao, J. and Wang, W. (2026). A weak-robust modeling and knowledge-driven solution "
             "approach for scheduling margin calculation of hot rolling process. IEEE Transactions on Neural Networks "
             "and Learning Systems 37(11), 6639-6652.",
    doi="10.1109/tnnls.2026.3690558",
    licence="none: all rights reserved by the authors; not redistributed, downloaded from the original repository",
    note="Real 2022 production records of a 2250 mm hot strip mill, one row per coil in rolling order; the customer "
         "names are replaced by their MD5 hash when read.",
)

ExternalInstance = namedtuple("ExternalInstance", ["dataset", "path", "day"], defaults=[None])
ExternalInstance.__doc__ = """An external instance: its ``dataset`` (a key of :data:`EXTERNAL_DATASETS`), the ``path`` of its file in the repository and, for WRoKS-SMC, the production ``day`` (``"YYYY-MM-DD"``) taken from the file, or ``None`` for the whole file."""  # noqa: E501

#: The production days of the WRoKS-SMC week test file, one instance each (``wroks_week_d1`` ...).
WROKS_WEEK_DAYS = tuple(f"2022-02-0{day}" for day in range(1, 8))

#: External instance name -> :class:`ExternalInstance`.
EXTERNAL_INSTANCES = {
    **{f"torres2024_{letter}": ExternalInstance("torres2024", f"Instances/instance{letter}.csv") for letter in "ABCD"},
    **{f"torres2024_small{number}": ExternalInstance("torres2024", f"Instances/small_instances/small{number}.csv")
       for number in range(1, 10)},
    "wroks_roll": ExternalInstance("wroks2026", "WRoKS-SMC/data/one_roll_test.xlsx"),
    "wroks_day": ExternalInstance("wroks2026", "WRoKS-SMC/data/one_day_test.xlsx"),
    **{f"wroks_week_d{number}": ExternalInstance("wroks2026", "WRoKS-SMC/data/one_week_test.xlsx", day)
       for number, day in enumerate(WROKS_WEEK_DAYS, start=1)},
}


def list_external_instances(dataset=None):
    """Return the names of the external instances (of ``dataset`` only, if given), in a fixed order; no download."""
    return [name for name, instance in EXTERNAL_INSTANCES.items() if dataset in (None, instance.dataset)]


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


# ---------------------------------------------------------------------------------------------------------------
# WRoKS-SMC (Wu et al. 2026): one coil per row in rolling order, Chinese column names, Excel files
# ---------------------------------------------------------------------------------------------------------------

#: The columns of a WRoKS-SMC data file and the English names :func:`read_wroks` gives them.
#: ``最终用户`` (the end customer, a company name) becomes ``customer_md5``: the MD5 hex digest of the stripped name.
WROKS_COLUMNS = {
    "序号": "position",
    "生产时间": "production_time",
    "入库时间": "storage_time",
    "月": "month",
    "板坯号": "slab_id",
    "钢卷号": "coil_id",
    "轧机出口钢种": "rolling_grade",
    "轧制长度": "rolled_length",
    "公称宽度": "nominal_width",
    "钢卷宽度": "coil_width",
    "公称厚度": "nominal_thickness",
    "目标厚度": "target_thickness",
    "钢卷厚度": "coil_thickness",
    "钢卷重量": "coil_weight",
    "硬度": "hardness_class",
    "电力消耗指标": "power_class",
    "冶炼钢种": "steel_grade",
    "原料重量": "slab_weight",
    "原料厚度": "slab_thickness",
    "原料宽度": "slab_width",
    "生产系列ID": "series_id",
    "物料号": "material_id",
    "判定结果": "quality_result",
    "判定描述": "quality_description",
    "销售订单号": "sales_order_line",
    "订单号": "order_number",
    "行项目号": "line_item",
    "发货时间": "shipping_time",
    "最终用户": "customer_md5",
    "加热炉号": "furnace",
    "卷曲机号": "coiler",
    "R1道次数": "r1_passes",
    "R2道次数": "r2_passes",
}
_WROKS_INTEGERS = {"position", "month", "hardness_class", "power_class", "series_id", "material_id", "order_number",
                   "line_item", "furnace", "coiler", "r1_passes", "r2_passes", "nominal_width", "coil_width",
                   "slab_thickness", "slab_width"}
_WROKS_FLOATS = {"rolled_length", "nominal_thickness", "target_thickness", "coil_thickness", "coil_weight",
                 "slab_weight"}
_WROKS_TIMES = {"production_time", "storage_time", "shipping_time"}
_WROKS_REQUIRED = ("production_time", "position", "slab_id", "nominal_width", "steel_grade", "hardness_class",
                   "slab_weight", "coil_weight")
_EXTRA_HINT = "install the external extra: pip install 'Pyevolve3[external]'"


def _customer_md5(name):
    """The MD5 hex digest of a stripped customer name (UTF-8), ``None`` for an empty cell; the name itself is never kept."""  # noqa: E501
    if name is None or not str(name).strip():
        return None
    return hashlib.md5(str(name).strip().encode("utf-8")).hexdigest()  # noqa: S324 (a pseudonym, not security)


def _wroks_value(column, value):
    """Convert a cell of a CSV file (text) like openpyxl converts an Excel cell; empty cells become ``None``."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    if not isinstance(value, str):
        return value
    if column in _WROKS_TIMES:
        return datetime.fromisoformat(value.strip())
    if column in _WROKS_INTEGERS:
        number = float(value)
        return int(number) if number.is_integer() else number
    if column in _WROKS_FLOATS:
        return float(value)
    return value


def _wroks_table(path):
    """The header and the data rows of a WRoKS-SMC file: ``.xlsx`` (openpyxl) or ``.csv`` (UTF-8, used by the tests)."""
    if Path(path).suffix.lower() == ".csv":
        with open(path, newline="", encoding="utf-8-sig") as handle:
            rows = list(csv.reader(handle))
        return rows[0], rows[1:]
    try:
        import openpyxl
    except ImportError:
        raise ImportError(f"reading the WRoKS-SMC Excel files needs openpyxl; {_EXTRA_HINT}") from None
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        rows = list(workbook.worksheets[0].iter_rows(values_only=True))
    finally:
        workbook.close()
    return list(rows[0]), rows[1:]


@lru_cache(maxsize=4)
def _read_wroks_cached(path, size, modified):
    header, rows = _wroks_table(path)
    unknown = [column for column in header if column not in WROKS_COLUMNS]
    missing = [column for column in WROKS_COLUMNS if column not in header]
    if unknown or missing:
        raise ValueError(f"not a WRoKS-SMC data file: unknown columns {unknown}, missing columns {missing}")
    names = [WROKS_COLUMNS[column] for column in header]
    coils = []
    for row in rows:
        if all(cell is None or cell == "" for cell in row):
            continue
        coil = {}
        for name, cell in zip(names, row):
            coil[name] = _customer_md5(cell) if name == "customer_md5" else _wroks_value(name, cell)
        coils.append(coil)
    return tuple(coils)


def read_wroks(path):
    """Read a WRoKS-SMC data file (``.xlsx``; ``.csv`` with the same Chinese header also works) into one dict per coil, in file order.

    The columns get the English names of :data:`WROKS_COLUMNS`; cells keep their types (numbers, ``datetime``), empty cells are ``None``.
    The end customer (``最终用户``, a company name) is replaced at once by ``customer_md5``, the MD5 hex digest of the stripped UTF-8 name, so the plain name never leaves this function: it is a pseudonym that keeps plain names out of every file we write, not an anonymisation (the names are public in the authors' repository).
    Excel files need openpyxl (the ``external`` extra).
    The result of a file is cached in memory (up to four files; a changed file is read again), so do not change the dicts.
    """  # noqa: E501
    path = Path(path).resolve()
    stat = path.stat()
    return list(_read_wroks_cached(str(path), stat.st_size, stat.st_mtime_ns))


def _as_day(day):
    if day is None or isinstance(day, date):
        return day
    return date.fromisoformat(str(day))


def wroks_to_slabs(coils, weight="slab", width="nominal", day=None):
    """Convert WRoKS-SMC coils (the rows of :func:`read_wroks`) into slab dicts, in the plant's rolling order.

    The coils are sorted by production time, then ``position`` (the plant's rolling order; the files are already in it).
    With ``day`` (a ``date`` or ``"YYYY-MM-DD"``) only the coils whose production time falls on that calendar day are kept (the split of the week file into ``wroks_week_d1`` to ``wroks_week_d7``).
    One coil is one slab:

    - ``width`` (mm): the nominal width (``公称宽度``), or the measured coil width (``钢卷宽度``) with ``width="coil"``
    - ``thickness_end`` (mm): the nominal thickness (``公称厚度``); a coil without one (one coil of the week file) takes its target thickness (``目标厚度``)
    - ``weight`` (t): the slab weight (``原料重量``, what a heat holds), or the coil weight (``钢卷重量``) with ``weight="coil"``
    - ``grade``: the steelmaking grade (``冶炼钢种``, e.g. ``"SPHC12"``), the heat key; there is no ``carbon_content``, the data has none
    - ``hardness_class``: the plant's hardness class (``硬度``, 1-10), for :func:`~pyevolve.planning.steel.costs.make_hardness_class_cost`
    - ``heat_id``: the first 8 characters of the slab number (``板坯号``), taken to be the plant's heat (one grade per group, not confirmed by the authors); for plots and analysis only
    - ``plant_position``: the coil's place in the plant's rolling order of this instance (0, 1, ...), so the plant sequence is ``range(len(slabs))``
    - ``customer_md5``: the MD5 pseudonym of the end customer (not used by the objective)
    - ``piece_id``: ``"<order>_<piece>"``; an order is one value of (sales order line ``销售订单号``, grade, hardness class, nominal width, nominal thickness), numbered from 1 by its first coil in rolling order, with its pieces numbered from 1; coils without an order line are grouped by the other four

    A sales order line is split by these attributes because its coils do not always share them, while the pieces of an order must be identical (with ``width="coil"`` they differ, so a campaign model refuses that grouping).
    Every other column is dropped.
    """  # noqa: E501
    if weight not in ("slab", "coil"):
        raise ValueError(f"weight must be 'slab' or 'coil', got {weight!r}")
    if width not in ("nominal", "coil"):
        raise ValueError(f"width must be 'nominal' or 'coil', got {width!r}")
    day = _as_day(day)
    selected = [coil for coil in coils if day is None or coil["production_time"].date() == day]
    if not selected:
        raise ValueError(f"no coils produced on {day}")
    for coil in selected:
        missing = [column for column in _WROKS_REQUIRED if coil.get(column) is None]
        if missing:
            raise ValueError(f"coil at position {coil.get('position')} has no {', '.join(missing)}")
    selected.sort(key=lambda coil: (coil["production_time"], coil["position"]))
    weight_column = "slab_weight" if weight == "slab" else "coil_weight"
    width_column = "nominal_width" if width == "nominal" else "coil_width"
    orders, slabs = {}, []
    for position, coil in enumerate(selected):
        thickness = coil["nominal_thickness"]
        if thickness is None:
            thickness = coil["target_thickness"]
        key = (coil["sales_order_line"], coil["steel_grade"], coil["hardness_class"], coil["nominal_width"],
               float(thickness))
        number = orders.setdefault(key, [len(orders) + 1, 0])
        number[1] += 1
        slabs.append({
            "width": float(coil[width_column]),
            "thickness_end": float(thickness),
            "weight": float(coil[weight_column]),
            "grade": coil["steel_grade"],
            "hardness_class": int(coil["hardness_class"]),
            "heat_id": str(coil["slab_id"])[:8],
            "plant_position": position,
            "customer_md5": coil["customer_md5"],
            "piece_id": f"{number[0]}_{number[1]}",
        })
    return slabs


def read_wroks_penalty_table(path):
    """Read ``penalty_func.xls`` of WRoKS-SMC into ``{column: [points for a jump of 0, 1, 2, ...]}`` (a ``.csv`` with the same header also works).

    The columns are the width jump (mm, ``宽度惩罚点数``), the thickness down and up jumps (``厚度反跳惩罚``, ``厚度正跳惩罚``), the hardness class jump (``硬度跳跃惩罚``) and three temperature jumps; the row index is the jump, as in the authors' ``penalty_func.py``.
    Empty cells are ``None``.
    ``.xls`` files need xlrd (the ``external`` extra).
    """  # noqa: E501
    if Path(path).suffix.lower() == ".csv":
        with open(path, newline="", encoding="utf-8-sig") as handle:
            rows = list(csv.reader(handle))
    else:
        try:
            import xlrd
        except ImportError:
            raise ImportError(f"reading penalty_func.xls needs xlrd; {_EXTRA_HINT}") from None
        sheet = xlrd.open_workbook(str(path)).sheet_by_index(0)
        rows = [sheet.row_values(row) for row in range(sheet.nrows)]
    header = [str(column).strip() for column in rows[0]]
    table = {column: [] for column in header}
    for row in rows[1:]:
        for column, cell in zip(header, row):
            table[column].append(None if cell is None or str(cell).strip() == "" else float(cell))
    return table


#: The hardness column of ``penalty_func.xls``.
WROKS_HARDNESS_COLUMN = "硬度跳跃惩罚"


def wroks_hardness_cost(cache_dir=None, download=True, path=None):
    """Return the hardness transition cost of the WRoKS-SMC plant: the hardness column of its ``penalty_func.xls`` on the absolute jump of ``hardness_class`` (:func:`~pyevolve.planning.steel.costs.make_hardness_class_cost`; a jump beyond the table costs 1000, as in the authors' code).

    The points are read from the downloaded file (or from ``path``), never stored in Pyevolve3.
    """  # noqa: E501
    if path is None:
        path = external_file("wroks2026", "WRoKS-SMC/data/penalty_func.xls", cache_dir, download)
    points = read_wroks_penalty_table(path)[WROKS_HARDNESS_COLUMN]
    return make_hardness_class_cost(points, missing=1000)


def load_external_slabs(name, cache_dir=None, download=True, **options):
    """Return the slab dicts of the external instance ``name`` (:func:`list_external_instances`), downloading the dataset if needed (:func:`external_file`).

    ``options`` go to the converter: ``width`` for :func:`torres_to_slabs`, ``weight`` and ``width`` for :func:`wroks_to_slabs`.
    """  # noqa: E501
    try:
        instance = EXTERNAL_INSTANCES[name]
    except KeyError:
        raise ValueError(f"unknown external instance {name!r}; known: {list(EXTERNAL_INSTANCES)}") from None
    path = external_file(instance.dataset, instance.path, cache_dir, download)
    if instance.dataset == "wroks2026":
        return wroks_to_slabs(read_wroks(path), day=instance.day, **options)
    return torres_to_slabs(path, **options)


def load_external_orders(name, cache_dir=None, download=True, **options):
    """Load the external instance ``name`` grouped into orders (:class:`~pyevolve.planning.steel.slabs.SlabOrders`)."""
    return SlabOrders(load_external_slabs(name, cache_dir, download, **options))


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
