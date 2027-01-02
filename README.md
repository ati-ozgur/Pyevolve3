# PyEvolve 3

This project started as Python 3 version of pyevolve.
But right now, more focus is given to more genetic algorithm operators, especially those special operators which works for TSP (Traveling Salesperson Problem).


## Installation

	python -m pip install git+https://github.com/ati-ozgur/Pyevolve3.git

Optional extras:

- `graph`: matplotlib, for the `pyevolve_graph` plotting tool and interactive plots
- `external`: openpyxl and xlrd, to read the Excel files of the WRoKS-SMC steel dataset (downloaded on demand, see the docs page "External steel datasets")
- `examples`: everything the scripts in `examples/` need (Pillow, scipy, scikit-fuzzy, matplotlib, openpyxl, xlrd)
- `test`: pytest, coverage, ruff

Extras are given in brackets before the git URL (keep the quotes, shells like zsh treat `[...]` as a glob):

	# one extra, e.g. to run the examples
	python -m pip install "Pyevolve3[examples] @ git+https://github.com/ati-ozgur/Pyevolve3.git"

	# several extras
	python -m pip install "Pyevolve3[graph,test] @ git+https://github.com/ati-ozgur/Pyevolve3.git"

	# a specific branch, tag or commit
	python -m pip install "Pyevolve3[examples] @ git+https://github.com/ati-ozgur/Pyevolve3.git@master"

In a `requirements.txt` file the same form is used without quotes:

	Pyevolve3[examples] @ git+https://github.com/ati-ozgur/Pyevolve3.git

For development, from a clone of the repository:

	python -m pip install -e ".[test,examples]"

## Scientific articles that use Pyevolve3

- Dalkılıç, Özgür and Erdem (2026), [Parameter control in genetic algorithm optimization: A hybrid selection operator](https://doi.org/10.1016/j.swevo.2026.102439), *Swarm and Evolutionary Computation* 107
- Dalkılıç, Özgür and Erdem (2025), [Balancing exploration and exploitation in genetic algorithm optimization: a novel selection operator](https://doi.org/10.1007/s12065-025-01028-8), *Evolutionary Intelligence* 18
- Dalkılıç, Özgür and Erdem (2025), [Comparison of Genetic Crossover Operators for Traveling Salesman Problem](https://doi.org/10.35378/gujs.1582521), *Gazi University Journal of Science* 38
- Dalkılıç, Özgür and Erdem (2024), [A Comparison of Crossover Operators in Genetic Algorithms for Steel Domain](https://doi.org/10.1007/978-3-031-57468-9_6), in *Steel 4.0*
- Özgür and Erdem (2018), [Feature selection and multiple classifier fusion using genetic algorithms in intrusion detection systems](https://doi.org/10.17341/gazimmfd.406781), *Journal of the Faculty of Engineering and Architecture of Gazi University* 33

The BibTeX entries are in [`docs/source/uses-pyevolve.bib`](docs/source/uses-pyevolve.bib).

## Licence

Pyevolve3 is licensed under the [Apache License 2.0](LICENSE).
It contains parts of Pyevolve 0.6 by Christian S. Perone and of GA-EAX by Yuichi Nagata, which keep their own licences: see [`NOTICE`](NOTICE).

## Python support

The minimum supported Python version is 3.9.
The CI matrix targets Python 3.9 through 3.13.

## Python 3 Version of PyEvolve

- See this [stackoverflow question for more info](https://stackoverflow.com/questions/38647052/use-pyevolve-in-python-3/41539338)

- [Original Python 2 Version](https://github.com/perone/Pyevolve)

- Python 3 version is cloned from [BubaVV/Pyevolve](https://github.com/BubaVV/Pyevolve)


- The old documentation (html rendered) is still hosted at sourceforge.net at http://pyevolve.sourceforge.net/0_6rc1/
