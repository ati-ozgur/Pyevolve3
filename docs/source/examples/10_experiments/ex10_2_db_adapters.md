---
title: "10.2: Store statistics with DB adapters"
order: 2
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex10_2_db_adapters.html">Run in the browser</a></p>
```

Store the statistics of every generation, to draw or analyse them later.

**The idea.**
An experiment can take hours, and a question often comes after it: how fast was it, and when did it get stuck?
So store the results while the GA runs, and do not run it again for every picture.
In Pyevolve, a *DB adapter* does this.

The same GA runs twice, because an engine has one adapter:

- `DBSQLite` writes the database `pyevolve.db`, which the command `pyevolve_graph` draws, e.g. `pyevolve_graph -i ex1 --stats-raw`.
- `DBFileCSV` writes the text file `pyevolve.csv`, for a spreadsheet or your own script.

Both are written to the current directory, and a new run replaces the old data of the same name (*identify*).

**What to look for.**
The first line of `pyevolve.csv` is the first generation:

| Name | Generation | Raw score: max, min, average, deviation, variance | Fitness: max, min, average |
|---|---|---|---|
| ex1 | 0 | 12.0, 1.0, 4.49, 2.03, 4.10 | 5.39, 4.07, 4.49 |

- The *raw score* comes from your evaluator, and the *fitness* is the scaled score (lesson 5.2).
- Give every run its own name, e.g. `ox@berlin52#1` for the method, the problem and the run.
  Then `pyevolve_graph --cd` can compare the methods.
- Store also the seed, all settings and the version of your program.
  Without them nobody can repeat the experiment, and that includes you.

Filename: `examples/pyevolve_ex10_2_db_adapters.py`

```python
{{< include ../../../../examples/pyevolve_ex10_2_db_adapters.py >}}
```
