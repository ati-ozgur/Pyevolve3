---
title: "10.2: Store statistics with DB adapters"
order: 2
---

Store the statistics of a run with the DB adapters (`DBAdapters`), to plot or analyse them later.

The same GA runs twice, because an engine has one adapter:

- `DBSQLite` writes the database `pyevolve.db`, which `pyevolve_graph` plots, e.g. `pyevolve_graph -i ex1 --stats-raw`
- `DBFileCSV` writes the text file `pyevolve.csv`, for a spreadsheet or your own script

Both are written to the current directory, and a new run replaces the old data of the same name (*identify*).

Filename: `examples/pyevolve_ex10_2_db_adapters.py`

```python
{{< include ../../../../examples/pyevolve_ex10_2_db_adapters.py >}}
```
