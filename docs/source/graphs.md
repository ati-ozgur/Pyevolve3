# Graphical Analysis - Plots

Pyevolve comes with an Graphical Plotting Tool. This utility uses the great
python plotting library called Matplotlib.

::: {.callout-tip}
[requirements](intro.md#requirements) section.
:::

The plotting tool is installed as the **pyevolve_graph** command. It needs
Matplotlib, which you can install with `pip install "Pyevolve3[graph]"`.
You can also run it as `python -m pyevolve.graph`.

### Google Colab / Jupyter

In a notebook you can call the tool from Python, so the graph shows inline
below the cell:

```python
from pyevolve.graph import main as pyevolve_graph
pyevolve_graph(["-i", "ex1", "-1"])
```

If you run it as a shell command (`!pyevolve_graph -i ex1 -1`), it runs without
a display. In that case the graph is saved to a file (`pyevolve_<graph>.png`, or
the name given with `-o`) instead of shown. You can view the file with
`from IPython.display import Image; Image("pyevolve_errorbars_raw.png")`.

## Graphical Plotting Tool Options

**pyevolve_graph**

This is the documentation you get by calling the *--help* option:

```
Pyevolve 0.6rc1 - Graph Plot Tool
By Christian S. Perone

Usage: pyevolve_graph.py [options]

Options:
  -h, --help            show this help message and exit
  -f FILENAME, --file=FILENAME
                        Database file to read (default is 'pyevolve.db').
  -i IDENTIFY, --identify=IDENTIFY
                        The identify of evolution.
  -o OUTFILE, --outfile=OUTFILE
                        Write the graph image to a file (don't use extension,
                        just the filename, default is png format, but you can
                        change using --extension (-e) parameter).
  -e EXTENSION, --extension=EXTENSION
                        Graph image file format. Supported options (formats)
                        are: emf, eps, pdf, png, ps, raw, rgba, svg, svgz.
                        Default is 'png'.
  -g GENRANGE, --genrange=GENRANGE
                        This is the generation range of the graph, ex: 1:30
                        (interval between 1 and 30).
  -l LINDRANGE, --lindrange=LINDRANGE
                        This is the individual range of the graph, ex: 1:30
                        (individuals between 1 and 30), only applies to
                        heatmaps.
  -c COLORMAP, --colormap=COLORMAP
                        Sets the Color Map for the graph types 8 and 9. Some
                        options are: summer, bone, gray, hot, jet, cooper,
                        spectral. The default is 'jet'.
  -m, --minimize        Sets the 'Minimize' mode, default is the Maximize
                        mode. This option makes sense if you are minimizing
                        your evaluation function.

  Graph types:
    This is the supported graph types

    -0                  Write all graphs to files. Graph types: 1, 2, 3, 4 and
                        5.
    -1                  Error bars graph (raw scores).
    -2                  Error bars graph (fitness scores).
    -3                  Max/min/avg/std. dev. graph (raw scores).
    -4                  Max/min/avg graph (fitness scores).
    -5                  Raw and Fitness min/max difference graph.
    -6                  Compare best raw score of two or more evolutions (you
                        must specify the identify comma-separed list with
                        --identify (-i) parameter, like 'one, two, three'),
                        the maximum is 6 items.
    -7                  Compare best fitness score of two or more evolutions
                        (you must specify the identify comma-separed list with
                        --identify (-i) parameter, like 'one, two, three'),
                        the maximum is 6 items.
    -8                  Show a heat map of population raw score distribution
                        between generations.
    -9                  Show a heat map of population fitness score
                        distribution between generations.
```

## Usage

To use this graphical plotting tool, you need to use the `DBAdapters.DBSQLite`
adapter and create the database file. Pyevolve uses the "identify" concept. The value
of this parameter means the same value used in the "identify" parameter of the DB Adapter.

See this example:

```
sqlite_adapter = DBAdapters.DBSQLite(identify="ex1")
ga.setDBAdapter(sqlite_adapter)
```

This DB Adapter attached to the GA Engine will create the database file named "pyevolve.db".

::: {.callout-tip}
[Sqliteman, a tool for sqlite3 databases](http://sqliteman.com/)

: I recommend the Sqliteman tool to open the database and see the contents or structure, if
  you are interested.
:::

When you run your GA, all the statistics will be dumped to this database, and you will have an ID
for this run, which is the identify parameter. So when you use the graph tool, it will read
the statistics from this database file. The "identify" parameter is passed to the tool using
the "-i" option, like this:

```
pyevolve_graph.py -i ex1 -1
```

By default, this tool will use the database file named *pyevolve.db*, but you can change that
using the "-f" option like this:

```
pyevolve_graph.py -i ex1 -1 -f another_db.db
```

## Usage Examples

**Writing graph to a file**

> PDF File:
>
> ```
> pyevolve_graph.py -i ex1 -1 -o graph_ex1 -e pdf
> ```
>
> PNG File (default extension when using "-o" option):
>
> ```
> pyevolve_graph.py -i ex1 -1 -o graph_ex1
> ```

**Using the generation range**

```
# this command wil plot the evolution of the generations between 10 and 20.
pyevolve_graph.py -i ex1 -1 -g 10:20
```

**When you have minimized the evaluation function**

```
pyevolve_graph.py -i ex1 -1 -m
```

**To specify an identify list (graphs "-6" and "-7")**

```
pyevolve_graph.py -i ex1_run1,ex1_run2,ex1_run3 -6
```

## Graph Types and Screenshots {#graphs_screens}

Here are described all the graph types and some screenshots.

### Error bars graph (raw scores) / "-1" option

In this graph, you will find the generations on the x-axis and the raw scores on
the y-axis. The green vertical bars represent the **maximum and the minimum raw
scores** of the current population at generation indicated in the x-axis. The blue
line between them is the **average raw score** of the population.

This graph was generated using:

```
pyevolve_graph.py -i ex1 -1
```

![](imgs/graph_1_ex1.png){fig-align="center"}

### Error bars graph (fitness scores) / "-2" option

The difference between this graph option and the "-1" option is that we
use the **fitness scores** instead of the raw scores.

This graph was generated using:

```
pyevolve_graph.py -i ex1 -2
```

![](imgs/graph_2_ex1.png){fig-align="center"}

::: {.callout-note}
This graph is from a GA using the **Linear Scaling** scheme and the **Roulette
Wheel** selection method.
:::

### Max/min/avg/std. dev. graph (raw scores) / "-3" option

In this graph we have the green line showing the maximum raw score at the
generation in the x-axis, the red line shows the minimum raw score, and the
blue line shows the average raw scores. The green shaded region represents
the difference between our max. and min. raw scores. The black line shows the
standard deviation of the average raw scores.
We also have some annotations like the maximum raw score, maximum std. dev.
and the min std. dev.

This graph was generated using:

```
pyevolve_graph.py -i ex1 -3
```

![](imgs/graph_3_ex1.png){fig-align="center"}

::: {.callout-note}
We can see in this graph the minimum standard deviation at the
convergence point. The GA Engine stopped the evolution
using these criteria.
:::

### Max/min/avg graph (fitness scores) / "-4" option

This graph shows the maximum fitness score from the population at the
x-axis generation using the green line. The red line shows the minimum
fitness score and the blue line shows the average fitness score from
the population. The green shaded region between the green and red line
shows the difference between the best and worst individual of population.

This graph was generated using:

```
pyevolve_graph.py -i ex1 -4
```

![](imgs/graph_4_ex1.png){fig-align="center"}

::: {.callout-note}
This graph is from a GA using the **Linear Scaling** scheme and the **Roulette
Wheel** selection method.
:::

### Min/max difference graph, raw and fitness scores / "-5" option

In this graph, we have two subplots, the first is the difference between
the best individual raw score and the worst individual raw score. The
second graph shows the difference between the best individual fitness score
and the worst individual fitness score
Both subplots show the generation on the x-axis and the score difference
in the y-axis.

This graph was generated using:

```
pyevolve_graph.py -i ex1 -5
```

![](imgs/graph_5_ex1.png){fig-align="center"}

### Compare best raw score of two or more evolutions / "-6" option

This graph is used to compare two or more evolutions (the max is 6 evolutions)
of the same or different GA.

It uses a different color for each identify you use, in the example, you can
see the three evolutions (green, blue and red lines) of the same GA.

All the lines have a shaded transparent region of the same line color, they
represent the difference between the maximum and the minimum raw scores of
the evolution.

This graph was generated using:

```
pyevolve_graph.py -i ex1_run1,ex1_run2,ex1_run3 -6
```

![](imgs/graph_6_ex1.png){fig-align="center"}

::: {.callout-note}
The evolution identified by "ex1_run3" (red color) is the
evolution in which the best raw score (20) was got first at the
generation 80, compared to the other runs.
:::

### Compare best fitness score of two or more evolutions / "-7" option

The difference between this graph option and the "-6" option is that we are
using the **fitness scores** instead of the raw scores.

This graph was generated using:

```
pyevolve_graph.py -i ex1_run1,ex1_run2,ex1_run3 -7
```

![](imgs/graph_7_ex1.png){fig-align="center"}

### Heat map of population raw score distribution / "-8" option

The heat map graph is a plot with the population individual plotted as the
x-axis and the generation plotted in the y-axis. On the right side we have
a legend with the color/score relation. As you can see, on the initial
populations, the last individals scores are the worst (represented in this
colormap with the dark blue). To create this graph, we use the Gaussian
interpolation method.

This graph was generated using:

```
pyevolve_graph.py -i ex1 -8
```

![](imgs/graph_8_ex1.png){fig-align="center"}

Using another colormap like the "spectral", we can see more interesting
patterns:

This graph was generated using:

```
pyevolve_graph.py -i ex1 -8 -c spectral
```

![](imgs/graph_8_ex1_spec.png){fig-align="center"}

::: {.callout-warning}
This graph generation can be very slow if you have too many generations.
You can use the "-g" option to limit your generations.
:::

### Heat map of population fitness score distribution / "-9" option

The difference between this graph option and the "-8" option is that we are
using the **fitness scores** instead of the raw scores.

This graph was generated using:

```
pyevolve_graph.py -i ex1 -9
```

![](imgs/graph_9_ex1.png){fig-align="center"}

::: {.callout-note}
Here you can note some interesting things, in this graph of the scaled
score, the individual's fitnesses seem almost equaly distributed in the
population.
:::

Now, the same plot using the "hot" colormap.

This graph was generated using:

```
pyevolve_graph.py -i ex1 -9 -c hot
```

![](imgs/graph_9_ex1_hot.png){fig-align="center"}

::: {.callout-warning}
This graph generation can be very slow if you have too many generations.
You can use the "-g" option to limit your generations.
:::
### Critical difference (CD) diagram / "--cd" option

The critical difference diagram (Demšar 2006) compares several algorithms over several problems.
The algorithms are ranked on every problem (rank 1 is the best), and the average ranks are placed on the axis at the top.
The Friedman test checks whether the average ranks differ at all.
The Nemenyi post-hoc test gives the critical difference (CD), drawn as the scale bar above the axis.
Two algorithms whose average ranks differ by less than the CD are not significantly different.
The thick bars join such groups of algorithms.

![](imgs/graph_cd_diagram.png){fig-align="center"}

The tool reads the scores from the file given with `-f`:

- **SQLite database** (`DBAdapters.DBSQLite`) or **CSV file** of `DBAdapters.DBFileCSV`:
  every identify is one run, named `algorithm@problem` with an optional `#run` suffix, e.g. `PMX@eil51#3`.
  The score of a run is its best raw score at the last recorded generation (`rawMin` with `-m`, else `rawMax`).
- **CSV file with a header** containing the columns `problem`, `algorithm` and `score` (other columns are ignored).
  `run_tsp` from `pyevolve.planning` appends a row to `experiments/results.csv` after every run, in this format.

Repeated runs of an algorithm on the same problem are combined by their mean (or median with `--aggregate median`).
Problems that have no score for some algorithm are left out, and the tool tells you which ones.
The ranks, the Friedman test, the CD and the groups are also printed.
If the Friedman test does not reject the null hypothesis, the diagram says so: the groups are then not meaningful.

```
# runs logged with DBSQLite(identify="PMX@eil51#1"), ...; minimized tour length
pyevolve_graph --cd -m

# only the runs of two crossovers, alpha = 0.10, written to cd.pdf
pyevolve_graph --cd -m -i "PMX@*,OX@*" --alpha 0.1 -o cd -e pdf

# results of run_tsp, comparing the crossovers only
pyevolve_graph --cd -m -f experiments/results.csv --algorithm-column crossover_method
```

The options of this graph type are:

- `-i`: optional, a comma-separated list of glob patterns selecting the identify values (database) or the algorithms (CSV with header).
- `--alpha`: significance level of the tests, default 0.05.
- `--id-sep`: separator between the algorithm and the problem in the identify, default `@`.
- `--aggregate`: `mean` (default) or `median` of the repeated runs.
- `--score-column`: the score column, e.g. `rawAve` in the database, or a column of the CSV file (default `score`).
- `--algorithm-column`, `--problem-column`: the columns naming the algorithm and the problem in a CSV file with header.

The `run_tsp` results file names the algorithm by its crossover, mutation and selection operators, e.g. `G1DListCrossoverPMX+G1DListMutatorSwap+SelectorLinearRanking`.
It accumulates every run, so use a separate `results_directory` for every study (different generation counts or population sizes are not told apart).

The statistics are in `pyevolve.cd_diagram`, which needs no third-party package, and can be used from Python:

```python
from pyevolve import cd_diagram
records = cd_diagram.load_scores("experiments/results.csv")
result = cd_diagram.compute_cd(cd_diagram.build_score_table(records), minimize=True)
print(cd_diagram.format_cd_report(result))
```

Reference: J. Demšar, "Statistical Comparisons of Classifiers over Multiple Data Sets", Journal of Machine Learning Research 7 (2006) 1-30.
