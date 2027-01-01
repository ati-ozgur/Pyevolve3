---
title: "11.5: Schaffer F6 function"
order: 5
---

Minimize the Schaffer F6 function with a real-valued genetic algorithm.

The Schaffer F6 function is a deceptive function, considered a GA-hard function to optimize:

The two-dimensional genome is initialized with real values and evolved using Gaussian mutation and roulette-wheel selection.

Run this example with ``python examples/pyevolve_ex11_5_schaffer.py``.

Public functions:
    schafferF6(genome): Evaluate the Schaffer F6 objective for a genome.
    run_main(): Configure and run the genetic algorithm.

Filename: `examples/pyevolve_ex11_5_schaffer.py`

```python
{{< include ../../../../examples/pyevolve_ex11_5_schaffer.py >}}
```
