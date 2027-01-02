---
title: "10.3: Crossover benchmark"
order: 3
---

```{=html}
<p><a class="btn btn-primary" href="../../run/ex10_3_crossover_benchmark.html">Run in the browser</a> This program needs several minutes in the browser; with fewer seeds or generations it is faster.</p>
```

TSP crossover benchmark with a fixed protocol, for results that can go into a paper.

**The idea.**
Lesson 10.1 compares methods on one problem, but a method that is best there can be bad on the next one.
So this program runs every method on many problems, and gives it a rank on each: 1 for the best, 2 for the second one, and so on.
The *Friedman test* asks if the average ranks differ by more than luck, and the *critical difference diagram* shows which methods do.
Methods that are connected by a bar are not significantly different.
One problem counts once, no matter how many runs it has: 10 problems with 10 seeds are not 100 problems.

**The protocol.**
Every crossover runs on every instance with every seed under one GA budget; the tour lengths are TSPLIB lengths, so the gaps compare with the published optima.
The default protocol: all 31 permutation crossovers of the package (the 11 ``run_tsp`` ones plus CX1, CutCrossfill, OX6, HX, SRX, PropMC, TPX, CSOX, CSRX, ICX, CX2, UPMX, PPX, UPPX, PBX, DPX, GSX, UHX, EAX and GPX2) on ten TSPLIB instances of 26-105 cities, seeds 1-10, 1000 generations of 100 tours, with tournament selection and swap mutation (3100 runs, about 5 CPU-hours: roughly 40-45 minutes on 8 cores).

Runs are appended to ``<results-dir>/runs.csv`` as they finish and a rerun skips the finished ones, so an interrupted benchmark resumes where it stopped.
At the end ``report.md``, ``table.tex`` (booktabs) and the critical difference diagram ``cd_diagram.pdf`` / ``.png`` are written (Friedman test and Nemenyi post-hoc test over the instances, Demšar 2006).

Usage:

    python examples/pyevolve_ex10_3_crossover_benchmark.py                    # the full protocol
    python examples/pyevolve_ex10_3_crossover_benchmark.py --quick            # a two-minute smoke run
    python examples/pyevolve_ex10_3_crossover_benchmark.py --crossovers OX ERX IGX --workers 4
    python examples/pyevolve_ex10_3_crossover_benchmark.py --report-only      # rewrite the report

Filename: `examples/pyevolve_ex10_3_crossover_benchmark.py`

```python
{{< include ../../../../examples/pyevolve_ex10_3_crossover_benchmark.py >}}
```
