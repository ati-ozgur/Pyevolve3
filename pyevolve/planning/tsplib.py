"""Minimal parser for TSPLIB (TSP/ATSP) and CVRPLIB (CVRP) instance files.

Covers the subset of the TSPLIB 95 format used by the bundled instances:

- header fields (``NAME``, ``TYPE``, ``DIMENSION``, ``CAPACITY``, ``EDGE_WEIGHT_TYPE``, ...) written as ``KEY: value`` or ``KEY : value``, plus the CVRPLIB fields ``VEHICLES`` and ``DISTANCE`` (max route length)
- ``NODE_COORD_SECTION``, ``DISPLAY_DATA_SECTION``, ``DEMAND_SECTION``, ``DEPOT_SECTION``, ``EDGE_WEIGHT_SECTION``
- coordinate distances ``EUC_2D``, ``EUC_3D``, ``CEIL_2D``, ``MAN_2D``, ``MAN_3D``, ``MAX_2D``, ``MAX_3D``, ``GEO``, ``ATT``, ``XRAY1``, ``XRAY2``, and explicit matrices in every ``EDGE_WEIGHT_FORMAT`` except ``FUNCTION``

It also accepts the non-standard CVRP files (Golden_*, Li_*):

- ``EDGE_WEIGHT_TYPE: FUNCTION`` means exact (unrounded) Euclidean distances
- a ``DEPOT_SECTION`` that holds coordinates instead of a node id adds the depot as node ``0`` with demand ``0``

The distance functions follow the TSPLIB 95 specification (and give the same values as the ``tsplib95`` package).
"""  # noqa: E501

import math

__all__ = ["TsplibProblem", "parse_tsplib", "DISTANCE_FUNCTIONS"]


def nint(value):
    """Round to the nearest integer, as defined by TSPLIB."""
    return int(value + 0.5)


def _deltas(start, end):
    return (e - s for e, s in zip(end, start))


def _check_dimensions(start, end):
    if len(start) != len(end):
        raise ValueError("dimension mismatch between start and end")


def euclidean(start, end, round=nint):
    """Euclidean distance (``EUC_2D``, ``EUC_3D``); pass ``round=math.ceil`` for ``CEIL_2D``."""
    _check_dimensions(start, end)
    return round(math.sqrt(sum(d * d for d in _deltas(start, end))))


def exact_euclidean(start, end):
    """Unrounded Euclidean distance, used for ``EDGE_WEIGHT_TYPE: FUNCTION`` CVRP files."""
    return euclidean(start, end, round=lambda value: value)


def manhattan(start, end, round=nint):
    """Manhattan distance (``MAN_2D``, ``MAN_3D``)."""
    _check_dimensions(start, end)
    return round(sum(abs(d) for d in _deltas(start, end)))


def maximum(start, end, round=nint):
    """Maximum distance (``MAX_2D``, ``MAX_3D``)."""
    _check_dimensions(start, end)
    return round(max(abs(d) for d in _deltas(start, end)))


def _geo_radians(component):
    """Convert a TSPLIB ``DDD.MM`` geographical coordinate (degrees.minutes) to radians."""
    degrees = int(component)
    minutes = component - degrees
    return math.radians(degrees + minutes * 5 / 3)


def geographical(start, end, radius=6378.388):
    """Geographical distance in km on an idealized sphere (``GEO``)."""
    _check_dimensions(start, end)
    start_lat, start_lng = (_geo_radians(c) for c in start)
    end_lat, end_lng = (_geo_radians(c) for c in end)
    q1 = math.cos(start_lng - end_lng)
    q2 = math.cos(start_lat - end_lat)
    q3 = math.cos(start_lat + end_lat)
    return int(radius * math.acos(0.5 * ((1 + q1) * q2 - (1 - q1) * q3)) + 1)


def pseudo_euclidean(start, end):
    """Pseudo-Euclidean distance (``ATT``)."""
    _check_dimensions(start, end)
    value = math.sqrt(sum(d * d for d in _deltas(start, end)) / 10)
    distance = nint(value)
    if distance < value:
        distance += 1
    return distance


def xray(start, end, sx=1.0, sy=1.0, sz=1.0):
    """X-ray crystallography distance (``XRAY1``; ``XRAY2`` uses motor speeds 1.25, 1.5, 1.15)."""
    if len(start) != 3 or len(end) != 3:
        raise ValueError("start and end must be 3-dimensional")
    dx = abs(start[0] - end[0])
    dx = min(dx, abs(dx - 360))
    dy = abs(start[1] - end[1])
    dz = abs(start[2] - end[2])
    return nint(100.0 * max(dx / sx, dy / sy, dz / sz))


#: ``EDGE_WEIGHT_TYPE`` -> distance function taking two coordinate sequences
DISTANCE_FUNCTIONS = {
    "EUC_2D": euclidean,
    "EUC_3D": euclidean,
    "CEIL_2D": lambda start, end: euclidean(start, end, round=math.ceil),
    "MAN_2D": manhattan,
    "MAN_3D": manhattan,
    "MAX_2D": maximum,
    "MAX_3D": maximum,
    "GEO": geographical,
    "ATT": pseudo_euclidean,
    "XRAY1": xray,
    "XRAY2": lambda start, end: xray(start, end, sx=1.25, sy=1.5, sz=1.15),
    "FUNCTION": exact_euclidean,
}

# EDGE_WEIGHT_FORMAT -> (part of the matrix given row by row, whether the diagonal is included).
# A column-wise upper triangle lists the same numbers as a row-wise lower triangle, and vice versa.
_TRIANGLE_FORMATS = {
    "UPPER_ROW": ("upper", False),
    "LOWER_ROW": ("lower", False),
    "UPPER_DIAG_ROW": ("upper", True),
    "LOWER_DIAG_ROW": ("lower", True),
    "UPPER_COL": ("lower", False),
    "LOWER_COL": ("upper", False),
    "UPPER_DIAG_COL": ("lower", True),
    "LOWER_DIAG_COL": ("upper", True),
}

_STRING_FIELDS = {
    "NAME": "name",
    "COMMENT": "comment",
    "TYPE": "type",
    "EDGE_WEIGHT_TYPE": "edge_weight_type",
    "EDGE_WEIGHT_FORMAT": "edge_weight_format",
    "EDGE_DATA_FORMAT": "edge_data_format",
    "NODE_COORD_TYPE": "node_coord_type",
    "DISPLAY_DATA_TYPE": "display_data_type",
}
_INTEGER_FIELDS = {"DIMENSION": "dimension", "CAPACITY": "capacity", "VEHICLES": "vehicles"}
_NUMBER_FIELDS = {"DISTANCE": "distance"}
_SECTIONS = {
    "NODE_COORD_SECTION",
    "DISPLAY_DATA_SECTION",
    "DEMAND_SECTION",
    "DEPOT_SECTION",
    "EDGE_WEIGHT_SECTION",
}


def _number(text):
    """Parse ``text`` as an ``int`` if possible, otherwise as a ``float``."""
    try:
        return int(text)
    except ValueError:
        return float(text)


class TsplibProblem:
    """A parsed TSPLIB/CVRPLIB instance.

    Absent header fields are ``""`` (strings) or ``0`` (numbers); absent sections are empty.
    ``node_coords``, ``display_data`` and ``demands`` are dicts keyed by node id, ``depots`` is a list of node ids.
    """

    def __init__(self):
        self.name = ""
        self.comment = ""
        self.type = ""
        self.dimension = 0
        self.capacity = 0
        self.vehicles = 0
        self.distance = 0
        self.edge_weight_type = ""
        self.edge_weight_format = ""
        self.edge_data_format = ""
        self.node_coord_type = ""
        self.display_data_type = ""
        self.node_coords = {}
        self.display_data = {}
        self.demands = {}
        self.depots = []
        self.edge_weights = []  # EDGE_WEIGHT_SECTION as a flat list of numbers
        self._matrix = None
        self._min_node = 0

    def __repr__(self):
        return f"<TsplibProblem {self.name!r} type={self.type!r} dimension={self.dimension}>"

    def get_nodes(self):
        """Return an iterator over the node ids in ascending order.

        The ids come from ``NODE_COORD_SECTION``, else ``DISPLAY_DATA_SECTION``, else ``DEMAND_SECTION``, else ``range(dimension)``, so explicit instances may be numbered from 0 or from 1.
        """  # noqa: E501
        for nodes in (self.node_coords, self.display_data, self.demands):
            if nodes:
                return iter(sorted(nodes))
        return iter(range(self.dimension))

    def get_weight(self, start, end):
        """Return the weight (distance) of the edge from node ``start`` to node ``end``."""
        if self._matrix is not None:
            row, column = start - self._min_node, end - self._min_node
            if not (0 <= row < self.dimension and 0 <= column < self.dimension):
                raise KeyError(f"no edge ({start}, {end}) in {self.name}")
            return self._matrix[row][column]
        distance_function = DISTANCE_FUNCTIONS[self.edge_weight_type]
        return distance_function(self.node_coords[start], self.node_coords[end])

    def _prepare_weights(self):
        if self.edge_weight_type == "EXPLICIT":
            self._min_node = min(self.get_nodes())
            self._matrix = _explicit_matrix(self.edge_weight_format, self.dimension, self.edge_weights)
        elif self.edge_weight_type not in DISTANCE_FUNCTIONS:
            raise ValueError(f"unsupported EDGE_WEIGHT_TYPE {self.edge_weight_type!r} in {self.name}")
        elif not self.node_coords:
            raise ValueError(f"EDGE_WEIGHT_TYPE {self.edge_weight_type} needs a NODE_COORD_SECTION ({self.name})")


def _explicit_matrix(weight_format, size, numbers):
    """Expand an ``EDGE_WEIGHT_SECTION`` into a full ``size x size`` matrix (list of rows)."""
    if weight_format == "FULL_MATRIX":
        expected = size * size
    elif weight_format in _TRIANGLE_FORMATS:
        part, diagonal = _TRIANGLE_FORMATS[weight_format]
        expected = size * (size + 1) // 2 if diagonal else size * (size - 1) // 2
    else:
        raise ValueError(f"unsupported EDGE_WEIGHT_FORMAT {weight_format!r}")
    if len(numbers) != expected:
        raise ValueError(f"EDGE_WEIGHT_SECTION has {len(numbers)} numbers, {weight_format} of size {size} "
                         f"needs {expected}")

    if weight_format == "FULL_MATRIX":
        return [numbers[row * size:(row + 1) * size] for row in range(size)]

    matrix = [[0] * size for _ in range(size)]
    values = iter(numbers)
    for row in range(size):
        if part == "upper":
            columns = range(row if diagonal else row + 1, size)
        else:
            columns = range(row + 1 if diagonal else row)
        for column in columns:
            matrix[row][column] = matrix[column][row] = next(values)
    return matrix


def _split_keyword(line):
    """Return ``(keyword, value)`` for a header or section line, or ``(None, None)`` for a data line."""
    keyword, _, value = line.partition(":")
    keyword = keyword.strip()
    if keyword in _STRING_FIELDS or keyword in _INTEGER_FIELDS or keyword in _NUMBER_FIELDS:
        return keyword, value.strip()
    if keyword in _SECTIONS or keyword == "EOF":
        return keyword, None
    if keyword.isupper() and "_" in keyword or keyword.endswith("SECTION"):
        raise ValueError(f"unsupported TSPLIB keyword {keyword!r}")
    return None, None


def _read_indexed(rows, section):
    """``NODE_COORD_SECTION``/``DISPLAY_DATA_SECTION`` rows ``id x y [z]`` -> ``{id: [x, y, ...]}``."""
    result = {}
    for row in rows:
        if len(row) not in (3, 4):
            raise ValueError(f"bad {section} line: {' '.join(row)}")
        result[int(row[0])] = [_number(value) for value in row[1:]]
    return result


def _read_demands(rows):
    result = {}
    for row in rows:
        if len(row) != 2:
            raise ValueError(f"bad DEMAND_SECTION line: {' '.join(row)}")
        result[int(row[0])] = int(row[1])
    return result


def _read_depots(rows):
    """Return ``(depot ids, depot coordinates or None)``; the section ends with ``-1``."""
    depots = []
    for row in rows:
        if row == ["-1"]:
            break
        if len(row) == 2:  # non-standard: the depot given by its coordinates
            return [], [_number(value) for value in row]
        depots.extend(int(value) for value in row if value != "-1")
        if "-1" in row:
            break
    return depots, None


def _set_field(problem, keyword, value):
    if keyword in _STRING_FIELDS:
        setattr(problem, _STRING_FIELDS[keyword], value)
    elif keyword in _INTEGER_FIELDS:
        setattr(problem, _INTEGER_FIELDS[keyword], int(value))
    else:
        setattr(problem, _NUMBER_FIELDS[keyword], _number(value))


def _read_lines(text, problem):
    """Store the header fields on ``problem``; return ``{section keyword: [tokens of each data line]}``."""
    sections = {}
    current = None
    for line in text.splitlines():
        if not line.strip():
            continue
        keyword, value = _split_keyword(line)
        if keyword == "EOF":
            break
        if keyword in _SECTIONS:
            current = sections.setdefault(keyword, [])
        elif keyword is not None:
            current = None
            _set_field(problem, keyword, value)
        elif current is not None:
            current.append(line.split())
        else:
            raise ValueError(f"unexpected line outside of a section: {line!r}")
    return sections


def parse_tsplib(text):
    """Parse the text of a TSPLIB/CVRPLIB file into a :class:`TsplibProblem`."""
    problem = TsplibProblem()
    sections = _read_lines(text, problem)

    problem.node_coords = _read_indexed(sections.get("NODE_COORD_SECTION", []), "NODE_COORD_SECTION")
    problem.display_data = _read_indexed(sections.get("DISPLAY_DATA_SECTION", []), "DISPLAY_DATA_SECTION")
    problem.demands = _read_demands(sections.get("DEMAND_SECTION", []))
    problem.edge_weights = [_number(value) for row in sections.get("EDGE_WEIGHT_SECTION", []) for value in row]

    problem.depots, depot_coords = _read_depots(sections.get("DEPOT_SECTION", []))
    if depot_coords is not None:
        if 0 in problem.node_coords:
            raise ValueError("depot given by coordinates, but node 0 already exists")
        problem.node_coords = {0: depot_coords, **problem.node_coords}
        problem.demands = {0: 0, **problem.demands}
        problem.depots = [0]

    problem._prepare_weights()
    return problem
