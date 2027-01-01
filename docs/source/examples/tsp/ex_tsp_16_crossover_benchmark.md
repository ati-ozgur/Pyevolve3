---
title: "TSP 16: Crossover benchmark"
order: 12
---

TSP crossover benchmark with a fixed protocol, for results that can go into a paper.

Every crossover runs on every instance with every seed under one GA budget; the tour lengths are TSPLIB lengths, so the gaps compare with the published optima.
The default protocol: all 31 permutation crossovers of the package (the 11 ``run_tsp`` ones plus CX1, CutCrossfill, OX6, HX, SRX, PropMC, TPX, CSOX, CSRX, ICX, CX2, UPMX, PPX, UPPX, PBX, DPX, GSX, UHX, EAX and GPX2) on ten TSPLIB instances of 26-105 cities, seeds 1-10, 1000 generations of 100 tours, with tournament selection and swap mutation (3100 runs, about 5 CPU-hours: roughly 40-45 minutes on 8 cores).

Runs are appended to ``<results-dir>/runs.csv`` as they finish and a rerun skips the finished ones, so an interrupted benchmark resumes where it stopped.
At the end ``report.md``, ``table.tex`` (booktabs) and the critical difference diagram ``cd_diagram.pdf`` / ``.png`` are written (Friedman test and Nemenyi post-hoc test over the instances, Demšar 2006).

Usage:

    python examples/pyevolve_ex_tsp_16_crossover_benchmark.py                    # the full protocol
    python examples/pyevolve_ex_tsp_16_crossover_benchmark.py --quick            # a two-minute smoke run
    python examples/pyevolve_ex_tsp_16_crossover_benchmark.py --crossovers OX ERX IGX --workers 4
    python examples/pyevolve_ex_tsp_16_crossover_benchmark.py --report-only      # rewrite the report

Filename: `examples/pyevolve_ex_tsp_16_crossover_benchmark.py`

```python
{{< include ../../../../examples/pyevolve_ex_tsp_16_crossover_benchmark.py >}}
```
