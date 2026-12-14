# External steel datasets {#external-steel-datasets}

Some public steel scheduling data come without a licence, so Pyevolve3 cannot redistribute them.
For those, Pyevolve3 stores only where they are (repository, pinned commit, file paths) and the SHA-256 of every file, and downloads them on demand: `pyevolve.planning.steel.external`.
Neither the package, the git repository nor its Zenodo archive contains these data files.

## Torres et al. (2024): Nucor coil instances

| | |
|---|---|
| Paper | Torres, A. et al. (2024), *Optimizing the production schedule of a steel plant*, European Journal of Operational Research, doi:[10.1016/j.ejor.2023.10.005](https://doi.org/10.1016/j.ejor.2023.10.005) |
| Repository | <https://github.com/borelian/TorresEtAl2023> |
| Pinned commit | `9f6efb358f2607f3c11d7685a88f9f86381f8344` |
| Licence | none: all rights reserved by the authors; the files are not included in Pyevolve3 or its Zenodo archive, they are downloaded from the authors' repository |
| Files | `Instances/instanceA.csv` ... `instanceD.csv`, `Instances/small_instances/small1.csv` ... `small9.csv`, `Instances/grade_change_costs.csv` (14 files, each checked against its SHA-256) |

A byte-identical copy of the instances is in <https://github.com/jenifer-mcclary/Iterated_Greedy_for_Steel_Coil_Scheduling_BeckerEtAl> (Becker et al.); Pyevolve3 uses only the Torres repository.

The instances A-D have 134, 124, 108 and 124 coils (3236, 2949, 3039 and 2836 metric tonnes, coils of 19-36 t), 2-3 grades each with one dominant grade, and 49, 49, 36 and 18 orders.
The small instances have 28-38 coils each.
There is no carbon content: grades are labels such as `Grade_11`.

### Downloading

```bash
python -m pyevolve.planning.steel download torres2024            # prints the citation and licence note
python -m pyevolve.planning.steel download torres2024 --force    # download every file again
```

```python
from pyevolve.planning.steel import download_external_dataset, load_external_orders

folder = download_external_dataset("torres2024")   # cached files with the right checksum are kept
orders = load_external_orders("torres2024_A")      # downloads first if needed
```

The files go to `<cache>/torres2024/<commit>/<path in the repository>`, where `<cache>` is the `cache_dir` argument, else the environment variable `PYEVOLVE_DATA_DIR`, else `$XDG_CACHE_HOME/pyevolve/external` (default `~/.cache/pyevolve/external`; `%LOCALAPPDATA%\pyevolve\external` on Windows).
A cache folder inside the installed package is refused, and the downloader writes a `.gitignore` into the cache in case it lies inside a git work tree.
Every file is downloaded to a temporary file and renamed only after its SHA-256 matched; a file with a wrong checksum is deleted and raises `ExternalDataError`.
Nothing is downloaded at import time, and `list_steel_datasets()` lists only the bundled files.

Without network access (e.g. a self-hosted runner), the error message lists every URL and the path to put the file at by hand; files placed there are checked like downloaded ones.

### Conversion to slabs

`torres_to_slabs` turns every coil (one row) into one slab in the format of the bundled datasets, in file order:

| Slab field | From Torres | Conversion |
|---|---|---|
| `width` (mm) | `OrderWidth` (in) | x 25.4; with `width="cast"` the `CastWidth` instead |
| `thickness_end` (mm) | `Gauge` (in) | x 25.4 |
| `weight` (t) | `Weight` (lb) | / 2204.62 (exactly 1000 / 0.45359237: metric tonnes) |
| `grade` | `Grade` | as it is (a label) |
| `piece_id` | - | `<order>_<piece>`: an order is a group of coils with the same `Grade`, `Gauge` and `OrderWidth`, numbered from 1 in the order of its first coil in the file; the pieces are numbered from 1 in file order |

Full precision is kept, nothing is rounded.
There is no `carbon_content`: the data has none, and none is invented.
`CoilLength`, `EdgeCode`, `CleanSteelCategory`, `CastWidth` (unless `width="cast"`), `Caster`, `RollerCampaign` and `MustCast, OrderBook, Stock` are dropped; `read_torres_coils` keeps every column for later studies.
With `width="cast"` the coils of an order can differ in width, so a campaign model refuses that grouping.
`read_torres_grade_change_costs` reads the asymmetric 8 x 8 grade change matrix (a blank cell is a forbidden change, `None`); its costs are in the authors' units, not in ours, and the campaign models do not use it.

The instances are named `torres2024_A` ...
`torres2024_D` and `torres2024_small1` ...
`torres2024_small9` (`list_external_instances()`).

### Our objective on their instances

Without a carbon content, the campaign models take the grade label as the heat key: `SlabCampaignModel(orders, rules, transition_cost=..., grade=grade_of)`.
A heat then holds one grade, and a grade change between heats costs what a carbon change costs (by default one full heat of waste).
The hardness penalty is estimated from the carbon content, so it is left out with `make_combined_penalty_cost(..., weights={"hardness": 0})`; computing it for a slab without a carbon content raises an error instead of giving 0.
Pass `model.grade` to `make_heat_crossover`, `make_order_heat_crossover`, `make_heat_mutator` and `make_sorted_initializator` (`group=`), so they cut the same heats as the model.
Coffin figures colored by `carbon` use the grade labels instead.

Example 14 does all of this for `--dataset torres2024` (or `torres2024_small`, or single instances):

```bash
python examples/pyevolve_ex_tsp_14_steel_crossover_comparison.py --dataset torres2024
```

Its results go to `steel_crossover_comparison_torres2024.csv` by default, and every row records the source, the commit and the heat key in its `data_source` column; a resume or a report refuses to mix them with runs on the bundled datasets.

**The costs are not comparable with those of Torres et al.**
Their objective has two casters, roller campaigns, must-cast coils and their own grade change costs; these runs use our single-line objective (Kosiba width and thickness penalties, coffin shape, campaigns by tonnage, heats, heat waste, grade changes) on their coils.

## WRoKS-SMC (Wu et al. 2026): hot strip mill production records

| | |
|---|---|
| Paper | Wu, Y., Wang, T., Zhao, J. and Wang, W. (2026), *A weak-robust modeling and knowledge-driven solution approach for scheduling margin calculation of hot rolling process*, IEEE Transactions on Neural Networks and Learning Systems 37(11), 6639-6652, doi:[10.1109/tnnls.2026.3690558](https://doi.org/10.1109/tnnls.2026.3690558) |
| Repository | <https://github.com/wangty-dut/WRoKS-SMC> |
| Pinned commit | `327289445fa5b31bd2af34480c0f70932ad95db6` |
| Licence | none: all rights reserved by the authors; the files are not included in Pyevolve3 or its Zenodo archive, they are downloaded from the authors' repository |
| Files | `WRoKS-SMC/data/one_roll_test.xlsx`, `one_day_test.xlsx`, `one_week_test.xlsx`, `two_mo_train.xlsx`, `test_data.xlsx` and `penalty_func.xls` (6 files, each checked against its SHA-256); the pickled results in the repository are never downloaded |

The data are real 2022 production records of the 2250 mm hot strip mill of a Chinese steel company: one row per coil, in rolling order, 33 columns with Chinese names.
The ROLL, DAY and WEEK files are the test scales of the paper and are all part of `test_data.xlsx` (50 production days of January and February 2022); `two_mo_train.xlsx` (May 2022) is the authors' training data.
Reading the Excel files needs the `external` extra (openpyxl, xlrd):

```bash
pip install "Pyevolve3[external]"
python -m pyevolve.planning.steel download wroks2026
```

**An order book, not the plant's problem.**
WRoKS is a conventional hot strip mill (230 mm slabs, reheating furnaces): in the plant the heats were cast before rolling, and the rolling units follow the plant's own rules (unit length, same-width limits).
Pyevolve3 uses the coils as a realistic order book for a single casting and rolling line with our objective (Kosiba width and thickness penalties, coffin shape, campaigns by tonnage, heats, heat waste, grade changes), so **the results are not comparable with the numbers of Wu et al.**

### Reading and conversion

`read_wroks` reads a file into one dict per coil with English column names (`position`, `production_time`, `slab_id`, `nominal_width`, `nominal_thickness`, `hardness_class`, `steel_grade`, `slab_weight`, `sales_order_line`, ...; see `WROKS_COLUMNS`).

**Customer names.**
The end customer column (`最终用户`) holds real company names.
`read_wroks` replaces it at once by `customer_md5`, the MD5 hex digest of the stripped UTF-8 name, so the plain names never reach a converted slab, a results file, a plot or a log.
An unsalted MD5 of a company name can be reversed by hashing candidate names, so this is a pseudonym, not an anonymisation; it is enough here because the names are public in the authors' repository, and its purpose is only to keep plain names out of our files.

`wroks_to_slabs` turns every coil into one slab in the plant's rolling order (sorted by production time, then row number):

| Slab field | From WRoKS-SMC | Notes |
|---|---|---|
| `width` (mm) | `公称宽度` (nominal width) | `width="coil"`: the measured coil width `钢卷宽度` |
| `thickness_end` (mm) | `公称厚度` (nominal thickness) | one coil of the week file has none and takes its target thickness `目标厚度` |
| `weight` (t) | `原料重量` (slab weight, what a heat holds) | `weight="coil"`: the coil weight `钢卷重量` |
| `grade` | `冶炼钢种` (steelmaking grade, e.g. `SPHC12`) | the heat key |
| `hardness_class` | `硬度` (hardness class, 1-10) | for the plant's hardness penalty |
| `heat_id` | `板坯号` (slab number), first 8 characters | taken to be the plant heat (one grade per group; not confirmed by the authors); for plots and analysis only |
| `plant_position` | rolling order | 0, 1, ... within the instance: the plant sequence is `range(len(slabs))` |
| `customer_md5` | `最终用户` | MD5 pseudonym, not used by the objective |
| `piece_id` | - | `<order>_<piece>`, see below |

There is no carbon content, and none is invented; every other column is dropped.

**Orders.**
The coils of one sales order line (`销售订单号`) do not always share their grade, hardness class or width, while the pieces of an order must be identical.
An order is therefore one value of (sales order line, steelmaking grade, hardness class, nominal width, nominal thickness), numbered from 1 by its first coil in rolling order, with its pieces numbered from 1.
Coils without a sales order line (34 coils of the week file) are grouped by the four attributes alone.
Orders are small (about four coils), so a production day has many of them.

### Instances

| Instance | File | Coils | Orders | Tonnes (slab) | Grades | Hardness classes | Plant heats |
|---|---|---:|---:|---:|---:|---:|---:|
| `wroks_roll` | `one_roll_test` (one rolling unit, 2022-01-01) | 115 | 32 | 2,865 | 4 | 3 | 34 |
| `wroks_day` | `one_day_test` (one production day, 2022-01-01/02) | 638 | 198 | 16,787 | 6 | 2 | 98 |
| `wroks_week_d1` | `one_week_test`, coils produced on 2022-02-01 | 399 | 179 | 9,840 | 12 | 4 | 63 |
| `wroks_week_d2` | 2022-02-02 | 430 | 111 | 10,401 | 18 | 5 | 79 |
| `wroks_week_d3` | 2022-02-03 | 463 | 144 | 11,548 | 16 | 8 | 86 |
| `wroks_week_d4` | 2022-02-04 | 521 | 288 | 12,792 | 23 | 9 | 100 |
| `wroks_week_d5` | 2022-02-05 | 534 | 251 | 13,204 | 25 | 6 | 113 |
| `wroks_week_d6` | 2022-02-06 | 606 | 228 | 14,763 | 12 | 3 | 101 |
| `wroks_week_d7` | 2022-02-07 | 390 | 140 | 9,618 | 19 | 6 | 84 |

The week file (3,343 coils) is split by the calendar date of the production time, as it is far larger than the other datasets; `wroks_to_slabs(..., day="2022-02-03")` takes any day of any file, so more days can be added without code changes.

### Hardness from the class, the plant reference

`penalty_func.xls` holds the plant's penalty points by jump (width in mm, thickness down and up, hardness class, temperatures); the row index is the jump.
With the hardness class there is no need to estimate hardness from carbon: `wroks_hardness_cost()` reads the hardness column of the downloaded file and scores the absolute class jump with it (`make_hardness_class_cost`; a jump beyond the table costs 1000, as in the authors' code).
Width and thickness keep the Kosiba tables, so the objective is the article's apart from the hardness.

Example 14 runs them with `--dataset wroks` (all nine) or single instances, `--hardness wroks` (the default: the plant's hardness points) or `--hardness none` (no hardness penalty, as for Torres et al.):

```bash
python examples/pyevolve_ex_tsp_14_steel_crossover_comparison.py --dataset wroks --plant-rules "heat_size=250 max_weight=2800"
```

Results go to `steel_crossover_comparison_wroks2026.csv` by default; the `data_source` column records the source, commit, heat key, hardness option and weight, so a resume or a report never mixes them with other data or another hardness option.
The report adds the **plant sequence** of every instance, the plant's own rolling order scored with the same objective and settings (a slab sequence, as in direct mode; not a GA run, no seeds), next to the best GA mean cost.
The plant scheduled for its own rules, not for this objective, so the comparison shows how far the plant's order is from what this objective prefers, not which schedule is better.
