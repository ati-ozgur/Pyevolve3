# External steel datasets {#external-steel-datasets}

Some public steel scheduling instances come without a licence, so Pyevolve3 cannot redistribute them.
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
