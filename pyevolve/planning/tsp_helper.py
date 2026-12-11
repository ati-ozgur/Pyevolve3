"""TSP experiment harness: ``run_tsp`` and helpers for distance matrices, tour length and tour images.

TSPLIB instances are loaded from the data bundled with :mod:`pyevolve.planning.datasets`.
Tour images need the optional Pillow dependency.
"""
# todo: carry distance_matrix_dict-list parameters from genome to ga
# todo: add G1DListTSP inheriting from G1DList. add above parameters as getters to this one
# todo: add time, and other metrics to logging
# todo: add matrix_file argument to load weights from matrix file
import csv
import io
import math
from pathlib import Path
import random
import time
import inspect
import hashlib
from typing import Optional


from pyevolve.representations import G1DList
from pyevolve import GSimpleGA
from pyevolve import Consts
from pyevolve.initializations.InitializationPermutations import (
    G1DListTSPInitializatorRandom,
)
from pyevolve.planning.datasets import load_tsp_problem


from pyevolve.perturbations.permutation import (
    G1DListCrossoverPMX,
    G1DListCrossoverOX,
    G1DListCrossoverOX2,
    G1DListCrossoverCycle,
    G1DListCrossoverCX1,
    G1DListCrossoverPOS,
    G1DListCrossoverMPX,
    G1DListCrossoverEdge,
    G1DListCrossoverEPMX,
    G1DListCrossoverGreedy,
    G1DListCrossoverIGX,
    G1DListCrossoverSequentialConstructive,
    G1DListCrossoverCutCrossfill,
)
from pyevolve.perturbations.permutation import (
    G1DListCrossoverOX6,
    G1DListCrossoverHX,
    G1DListCrossoverSRX,
    G1DListCrossoverPropMC,
    G1DListCrossoverTPX,
    G1DListCrossoverCSOX,
    G1DListCrossoverCSRX,
    G1DListCrossoverICX,
    G1DListCrossoverCX2,
    G1DListCrossoverUPMX,
    G1DListCrossoverPPX,
    G1DListCrossoverUPPX,
    G1DListCrossoverPBX,
    G1DListCrossoverDPX,
    G1DListCrossoverEAX,
    G1DListCrossoverGPX2,
    G1DListCrossoverGSX,
    G1DListCrossoverUHX,
)
from pyevolve.perturbations.permutation import (
    G1DListMutatorDisplacement,
    G1DListMutatorExchange,
    G1DListMutatorInsertion,
    G1DListMutatorInversion,
    G1DListMutatorScramble,
    G1DListMutatorSimpleInversion,
)


tsp_file_list_all = (
    "a280",
    "att48",
    "att532",
    "bayg29",
    "berlin52",
    "br17",
    "dantzig42",
    "eil51",
    "eil76",
    "eil101",
    "fri26",
    "ft53",
    "ft70",
    "ftv33",
    "ftv35",
    "ftv38",
    "ftv44",
    "ftv47",
    "ftv55",
    "ftv64",
    "ftv70",
    "ftv170",
    "gr17",
    "gr21",
    "gr24",
    "gr666",
    "kro124p",
    "lin105",
    "p43",
    "pcb442",
    "pr76",
    "pr226",
    "rbg323",
    "rbg358",
    "rbg403",
    "rbg443",
    "ry48p",
    "st70",
    "xray14012_1",
    "xray14012_2",
)
tsp_file_list_euclid_2d = (
    "a280",
    "berlin52",
    "eil101",
    "eil51",
    "eil76",
    "lin105",
    "pcb442",
    "pr226",
    "pr76",
    "st70",
)

# Every permutation crossover of the package, by short name (run_tsp's crossover_method, the benchmark's
# crossovers, the steel examples)
PERMUTATION_CROSSOVERS = {
    "PMX": G1DListCrossoverPMX,
    "OX": G1DListCrossoverOX,
    "OX2": G1DListCrossoverOX2,
    "CX": G1DListCrossoverCycle,
    "CX1": G1DListCrossoverCX1,
    "POS": G1DListCrossoverPOS,
    "MPX": G1DListCrossoverMPX,
    "ERX": G1DListCrossoverEdge,
    "EPMX": G1DListCrossoverEPMX,
    "GX": G1DListCrossoverGreedy,
    "IGX": G1DListCrossoverIGX,
    "SCX": G1DListCrossoverSequentialConstructive,
    "CutCrossfill": G1DListCrossoverCutCrossfill,
    "OX6": G1DListCrossoverOX6,
    "HX": G1DListCrossoverHX,
    "SRX": G1DListCrossoverSRX,
    "PropMC": G1DListCrossoverPropMC,
    "TPX": G1DListCrossoverTPX,
    "CSOX": G1DListCrossoverCSOX,
    "CSRX": G1DListCrossoverCSRX,
    "ICX": G1DListCrossoverICX,
    "CX2": G1DListCrossoverCX2,
    "UPMX": G1DListCrossoverUPMX,
    "PPX": G1DListCrossoverPPX,
    "UPPX": G1DListCrossoverUPPX,
    "PBX": G1DListCrossoverPBX,
    "DPX": G1DListCrossoverDPX,
    "GSX": G1DListCrossoverGSX,
    "UHX": G1DListCrossoverUHX,
    "EAX": G1DListCrossoverEAX,
    "GPX2": G1DListCrossoverGPX2,
}

# The crossovers that need ``distance_matrix_list`` on the genome (they raise ValueError without it)
DISTANCE_AWARE_CROSSOVERS = ("GX", "IGX", "SCX", "CSOX", "SRX", "CSRX", "DPX", "UHX", "EAX", "GPX2")

crossover_methods = list(PERMUTATION_CROSSOVERS.keys())

# Every permutation mutator of the package, by the short name of Larrañaga et al. (1999) (run_tsp's mutation_method)
PERMUTATION_MUTATORS = {
    "EM": G1DListMutatorExchange,
    "ISM": G1DListMutatorInsertion,
    "DM": G1DListMutatorDisplacement,
    "SIM": G1DListMutatorSimpleInversion,
    "IVM": G1DListMutatorInversion,
    "SM": G1DListMutatorScramble,
}

PIL_SUPPORT = None


try:
    from PIL import Image, ImageDraw, ImageFont

    PIL_SUPPORT = True
except ImportError:
    PIL_SUPPORT = False


def get_relative_directory(relative):
    """Return the directory for storing results.

    Relative paths are resolved against the current working directory, absolute paths are kept as they are.
    ``None`` means ``./experiments``.
    """
    if relative is None:
        relative = "experiments"
    if not isinstance(relative, (str, Path)):
        raise ValueError("relative must be a string or Path object.")
    return Path.cwd() / relative


def get_distance_matrixes_from_coordinates(coords):
    """returns distance matrix as both dict and list"""
    matrix_dict = {}
    matrix_list = []
    for i, (x1, y1) in enumerate(coords):
        matrix_list.append([])
        for j, (x2, y2) in enumerate(coords):
            dx, dy = x1 - x2, y1 - y2
            distance_value = math.sqrt(dx * dx + dy * dy)
            matrix_dict[i, j] = distance_value
            matrix_list[i].insert(j, distance_value)
    return matrix_dict, matrix_list


def get_distance_matrixes_from_tsp_problem(problem_name):
    """returns distance matrix as both dict and list

    TSPLIB nodes may be numbered from 0 or from 1 depending on the instance; the matrices are always indexed by position ``0..n-1`` to match the tour genome.
    """  # noqa: E501
    matrix_dict = {}
    matrix_list = []

    problem = get_tsp_problem(problem_name)
    nodes = list(problem.get_nodes())

    for i, node_i in enumerate(nodes):
        row = []
        for j, node_j in enumerate(nodes):
            distance_value = problem.get_weight(node_i, node_j)
            matrix_dict[i, j] = distance_value
            row.append(distance_value)
        matrix_list.append(row)
    return matrix_dict, matrix_list


def tour_length(distance_matrix_dict, tour, cities_count):
    """Returns the total length of the tour"""
    total = 0
    t = tour.getInternalList()
    for i in range(cities_count):
        j = (i + 1) % cities_count
        total += distance_matrix_dict[t[i], t[j]]
    return total


def write_tour_to_img(coords, tour, image_file, max_generation_count):
    """The function to plot the graph"""

    if coords is None:
        return

    padding = 20
    coords = [(x + padding, y + padding) for (x, y) in coords]
    maxx, maxy = 0, 0
    for x, y in coords:
        maxx, maxy = max(x, maxx), max(y, maxy)
    maxx += padding
    maxy += padding
    img = Image.new("RGB", (int(maxx), int(maxy)), color=(255, 255, 255))
    font = ImageFont.load_default()
    d = ImageDraw.Draw(img)
    num_cities = len(tour)
    for i in range(num_cities):
        j = (i + 1) % num_cities
        city_i = tour[i]
        city_j = tour[j]
        x1, y1 = coords[city_i]
        x2, y2 = coords[city_j]
        d.line((int(x1), int(y1), int(x2), int(y2)), fill=(0, 0, 0))
        d.text((int(x1) + 7, int(y1) - 5), str(i), font=font, fill=(32, 32, 32))

    for x, y in coords:
        x, y = int(x), int(y)
        d.ellipse((x - 5, y - 5, x + 5, y + 5), outline=(0, 0, 0), fill=(196, 196, 196))
    del d
    img.save(image_file, "PNG")
    print(
        f"The plot was saved into the {image_file} file. max generation: {max_generation_count}"
    )


# This is to make a video of best individuals along the evolution, e.g. with ffmpeg in the image directory:
# ffmpeg -framerate 24 -pattern_type glob -i 'tsp_result_*.png' -vf "scale=trunc(iw/2)*2:trunc(ih/2)*2"
#        -c:v libx264 -pix_fmt yuv420p -crf 18 -tune stillimage output.mp4


def evolve_callback_xy(ga_engine):
    max_generation_count = ga_engine.getGenerations()
    current_generation = ga_engine.getCurrentGeneration()

    results_directory = ga_engine.getParam("results_directory")
    if results_directory is None:
        raise ValueError(
            "results_directory parameter is not set in the GA engine parameters"
        )

    results_directory.mkdir(parents=True, exist_ok=True)

    image_directory = ga_engine.getParam("image_directory")
    if image_directory is None:
        raise ValueError(
            "image_directory parameter is not set in the GA engine parameters"
        )

    image_directory.mkdir(parents=True, exist_ok=True)

    coordinates = ga_engine.getParam("coordinates")

    experiment_name = ga_engine.getParam("experiment_name")
    if experiment_name is None:
        raise ValueError(
            "experiment_name parameter is not set in the GA engine parameters"
        )

    if current_generation % 100 == 0:
        best = ga_engine.bestIndividual()
        last_score = ga_engine.getParam("last_score")

        if last_score < best.getRawScore():
            image_filename_digit_count = (
                int(math.floor(math.log10(max_generation_count))) + 1
            )
            generation_str = f"{current_generation:0{image_filename_digit_count}}"
            image_filename = f"{image_directory}/tsp_result_{experiment_name}_{generation_str}.png"
            write_tour_to_img(coordinates, best, image_filename, max_generation_count)
            last_score = best.getRawScore()
            ga_engine.setParam("last_score", last_score)
    return False


def get_tsp_problem(problem_name):
    """Load a bundled TSPLIB instance by name (e.g. ``"att48"``)."""
    return load_tsp_problem(problem_name)


def get_coordinates_for_tsp_problem(problem_name):
    problem = get_tsp_problem(problem_name)
    coordinates = None
    if problem.edge_weight_type == "EUC_2D":
        coordinates = [
            tuple(problem.node_coords[i])
            for i in range(1, len(list(problem.get_nodes())) + 1)
        ]
        return coordinates

    raise ValueError(
        f"TSP Problem type is not supported, edge_weight_type: {problem.edge_weight_type}"
    )


def get_coordinates_for_random_cities(
    cities_count=100,
    cities_random_width=1024,
    cities_random_height=768,
    random_seed=1024,
):
    random.seed(random_seed)
    coordinates = [
        (
            random.randint(0, cities_random_width),
            random.randint(0, cities_random_height),
        )
        for i in range(cities_count)
    ]
    return coordinates


def _experiment_name(run_args, signature, problem_name, random_seed):
    """Name of a ``run_tsp`` run: its non-default arguments as ``key-value;`` pairs, always with the seed."""
    experiment_name = ""
    for key, value in run_args.items():
        default_value = signature.parameters[key].default

        if default_value is not inspect.Parameter.empty and value == default_value:
            continue

        if value is not None:
            # Check if the value is a function/class and has a __name__ attribute
            if hasattr(value, "__name__"):
                formatted_value = value.__name__
            else:
                formatted_value = str(value)

            experiment_name += f"{key}-{formatted_value};"

    if not experiment_name:
        experiment_name = problem_name

    if "random_seed" not in experiment_name:
        experiment_name = f"{experiment_name}random_seed-{random_seed}"
    return experiment_name


def _problem_distances(problem_name, random_cities_info):
    """``(coordinates, distance_matrix_dict, distance_matrix_list)`` of a ``run_tsp`` problem.

    TSPLIB instances use the TSPLIB distances (``EUC_2D`` rounded to the nearest integer), so tour lengths compare with the published optima; random cities use exact Euclidean distances.
    ``coordinates`` (for the tour images) is ``None`` for a TSPLIB instance that is not ``EUC_2D``.
    """  # noqa: E501
    coordinates = None
    if "random" in problem_name.lower():
        if random_cities_info is not None:
            coordinates = get_coordinates_for_random_cities(**random_cities_info)
        else:
            coordinates = get_coordinates_for_random_cities()
        distance_matrix_dict, distance_matrix_list = (
            get_distance_matrixes_from_coordinates(coordinates)
        )
    elif problem_name not in tsp_file_list_all:
        raise ValueError("Problem should be random or in the tsp file list")

    if problem_name in tsp_file_list_euclid_2d:
        coordinates = get_coordinates_for_tsp_problem(problem_name)
    if problem_name in tsp_file_list_all:
        distance_matrix_dict, distance_matrix_list = (
            get_distance_matrixes_from_tsp_problem(problem_name)
        )
    return coordinates, distance_matrix_dict, distance_matrix_list


def _set_genome_operators(genome, crossover_method, mutation_method, initialization_method):
    """Set the ``run_tsp`` operators on *genome*, falling back to Edge crossover, exchange mutation and random tours.

    *crossover_method* may be a key of ``PERMUTATION_CROSSOVERS``, *mutation_method* a key of ``PERMUTATION_MUTATORS``.
    """
    if crossover_method is not None:
        if isinstance(crossover_method, str):
            genome.crossover.set(PERMUTATION_CROSSOVERS[crossover_method])
        else:
            genome.crossover.set(crossover_method)

    else:
        genome.crossover.set(G1DListCrossoverEdge)
    if mutation_method is not None:
        if isinstance(mutation_method, str):
            genome.mutator.set(PERMUTATION_MUTATORS[mutation_method])
        else:
            genome.mutator.set(mutation_method)
    else:
        genome.mutator.set(G1DListMutatorExchange)
    if initialization_method is not None:
        genome.initializator.set(initialization_method)
    else:
        genome.initializator.set(G1DListTSPInitializatorRandom)


def _save_best_tour_image(ga, coordinates, experiment_name, max_generation_count):
    """Draw the best tour of a finished ``run_tsp`` run into the ``image_directory`` param of *ga*."""
    if coordinates is None or not PIL_SUPPORT:
        print("No coordinates or No PIL detected, cannot plot the graph !")
        return
    image_directory = ga.getParam("image_directory")
    image_directory.mkdir(parents=True, exist_ok=True)
    # take 12 first chars instead of all 64
    experiment_name_hash = hashlib.sha256(experiment_name.encode("utf-8")).hexdigest()[:12]
    safe_experiment_name = experiment_name[:100]
    img_filename = image_directory / f"tsp_result_{safe_experiment_name}-{experiment_name_hash}.png"
    write_tour_to_img(coordinates, ga.bestIndividual(), img_filename, max_generation_count)


def run_tsp(  # noqa: PLR0913
    problem_name: str,
    random_cities_info: Optional[dict] = None,
    max_generation_count=100,
    crossover_rate=1.0,
    mutation_rate=0.02,
    population_size=80,
    crossover_method=None,
    mutation_method=None,
    selection_method=None,
    initialization_method=None,
    results_directory="experiments",
    image_directory="tsp_img",
    log_experiments=True,
    random_seed=1024,
    freq_stats=10,
):

    # 1. Capture the local variables immediately
    current_locals = locals().copy()

    # 2. Get the signature of the function
    sig = inspect.signature(run_tsp)

    # 3. Bind using the clean snapshot of locals
    bound_args = sig.bind_partial(**current_locals).arguments

    print("--- Non-Default run_tsp Function Arguments ---")
    experiment_name = _experiment_name(bound_args, sig, problem_name, random_seed)
    random.seed(random_seed)
    print("experiment_name", experiment_name)

    results_directory = get_relative_directory(results_directory)
    image_directory = get_relative_directory(image_directory)

    coordinates, distance_matrix_dict, distance_matrix_list = _problem_distances(problem_name, random_cities_info)

    cities_count = len(distance_matrix_list)
    genome: G1DList.G1DList = G1DList.G1DList(cities_count)

    genome.setParams(
        distance_matrix_dict=distance_matrix_dict,
        distance_matrix_list=distance_matrix_list,
    )
    genome.evaluator.set(
        lambda chromosome: tour_length(distance_matrix_dict, chromosome, cities_count)
    )
    _set_genome_operators(genome, crossover_method, mutation_method, initialization_method)

    ga = GSimpleGA.GSimpleGA(genome)
    ga.setGenerations(max_generation_count)
    ga.setMinimax(Consts.minimaxType["minimize"])
    ga.setCrossoverRate(crossover_rate)
    ga.setMutationRate(mutation_rate)
    ga.setPopulationSize(population_size)

    if selection_method is not None:
        ga.selector.set(selection_method)

    ga.setParams(results_directory=results_directory)
    ga.setParams(image_directory=image_directory)
    if coordinates is not None:
        ga.setParams(coordinates=coordinates)

    ga.setParams(experiment_name=experiment_name)
    ga.setParams(last_score=float("inf"))

    if PIL_SUPPORT:
        ga.stepCallback.set(evolve_callback_xy)

    start = time.time()
    ga.evolve(freq_stats=freq_stats)
    end = time.time()
    duration = end - start
    print("duration:", duration)

    if log_experiments:
        log_experiment(ga, current_locals, experiment_name, duration)
    _save_best_tour_image(ga, coordinates, experiment_name, max_generation_count)


def _slot_function_names(slot):
    """Names of the functions in a ``FunctionSlot``, e.g. ``"G1DListCrossoverEdge"``."""
    return ", ".join(func.__name__ for func in slot)


RESULTS_CSV_NAME = "results.csv"

RESULTS_CSV_COLUMNS = (
    "problem", "algorithm", "crossover_method", "mutation_method", "selection_method",
    "random_seed", "max_generation_count", "population_size", "crossover_rate", "mutation_rate",
    "duration", "score",
)


def append_result_row(results_csv, row):
    """Append one ``run_tsp`` result to the results CSV, writing the header when the file is new.

    The header is written only by the call that creates the file and the row with a single ``write`` on a file opened in append mode, so parallel runs (``pyevolve.planning.run_parallel``) can share one file.

    ### Parameters

    - `results_csv`: path of the CSV file
    - `row`: ``{column: value}`` with the ``RESULTS_CSV_COLUMNS`` keys
    """  # noqa: E501
    def as_line(values):
        buffer = io.StringIO()
        csv.writer(buffer, lineterminator="\n").writerow(values)
        return buffer.getvalue()

    try:
        with open(results_csv, "x", newline="") as file:
            file.write(as_line(RESULTS_CSV_COLUMNS))
    except FileExistsError:
        pass
    with open(results_csv, "a", newline="") as file:
        file.write(as_line([row[column] for column in RESULTS_CSV_COLUMNS]))


def log_experiment(ga, run_args, experiment_name, duration):
    """Write the settings and best result of a finished ``run_tsp`` run to a text file.

    The file is ``<results_directory>/<experiment_name[:100]>-<hash>.txt``.
    One row is also appended to ``<results_directory>/results.csv`` (columns ``RESULTS_CSV_COLUMNS``), the input of the critical difference diagram: ``pyevolve_graph --cd -m -f experiments/results.csv``.
    The ``algorithm`` column joins the crossover, mutation and selection names with ``+``; use ``--algorithm-column crossover_method`` to compare crossovers only.

    ### Parameters

    - `ga`: the evolved engine; the best individual, the operator slots and the ``results_directory`` param are read from it
    - `run_args`: the ``run_tsp`` arguments as passed; the numeric settings are read from it
    - `experiment_name`: the name built by ``run_tsp``
    - `duration`: evolve time in seconds
    """  # noqa: E501
    best = ga.bestIndividual()
    results_directory = ga.getParam("results_directory")
    results_directory.mkdir(parents=True, exist_ok=True)
    experiment_name_bytes = experiment_name.encode("utf-8")
    experiment_name_hash = hashlib.sha256(experiment_name_bytes).hexdigest()[:12]
    max_name_length = 100
    safe_experiment_name = experiment_name[:max_name_length]
    full_log_file = results_directory / f"{safe_experiment_name}-{experiment_name_hash}.txt"
    entries = {
        "experiment_name": experiment_name,
        "experiment_duration": duration,
        "max_generation_count": run_args["max_generation_count"],
        "population_size": run_args["population_size"],
        "crossover_method": _slot_function_names(best.crossover),
        "crossover_rate": run_args["crossover_rate"],
        "mutation_method": _slot_function_names(best.mutator),
        "mutation_rate": run_args["mutation_rate"],
        "selection_method": _slot_function_names(ga.selector),
        "initialization_method": _slot_function_names(best.initializator),
        "raw_score": best.getRawScore(),
        "fitness": best.getFitnessScore(),
        "tour": best.getInternalList(),
    }
    with open(full_log_file, "w") as file:
        for key, value in entries.items():
            file.write(f"{key}: {value}\n")
        print("log saved to", full_log_file)

    append_result_row(results_directory / RESULTS_CSV_NAME, {
        "problem": run_args["problem_name"],
        "algorithm": "+".join((entries["crossover_method"], entries["mutation_method"],
                               entries["selection_method"])),
        "crossover_method": entries["crossover_method"],
        "mutation_method": entries["mutation_method"],
        "selection_method": entries["selection_method"],
        "random_seed": run_args["random_seed"],
        "max_generation_count": run_args["max_generation_count"],
        "population_size": run_args["population_size"],
        "crossover_rate": run_args["crossover_rate"],
        "mutation_rate": run_args["mutation_rate"],
        "duration": duration,
        "score": entries["raw_score"],
    })
