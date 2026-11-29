import math
from unittest import TestCase

from pyevolve.planning.tsplib import parse_tsplib

SYMMETRIC_3 = [[0, 1, 2], [1, 0, 3], [2, 3, 0]]


def coordinate_problem(weight_type, *coords):
    lines = [f"{index} {' '.join(str(c) for c in coord)}" for index, coord in enumerate(coords, start=1)]
    return parse_tsplib(
        f"NAME : test\nTYPE : TSP\nDIMENSION : {len(coords)}\nEDGE_WEIGHT_TYPE : {weight_type}\n"
        "NODE_COORD_SECTION\n" + "\n".join(lines) + "\nEOF\n"
    )


def explicit_problem(weight_format, weights, extra=""):
    return parse_tsplib(
        f"NAME: test\nTYPE: TSP\nDIMENSION: 3\nEDGE_WEIGHT_TYPE: EXPLICIT\nEDGE_WEIGHT_FORMAT: {weight_format}\n"
        f"{extra}EDGE_WEIGHT_SECTION\n{weights}\nEOF\n"
    )


def as_matrix(problem):
    nodes = list(problem.get_nodes())
    return [[problem.get_weight(i, j) for j in nodes] for i in nodes]


class TsplibHeaderTestCase(TestCase):
    def test_header_fields_with_both_separators_and_tabs(self):
        problem = parse_tsplib(
            "NAME : sample\nCOMMENT : a: comment with colons\nTYPE:\tCVRP\t\nDIMENSION: 2\nCAPACITY : 30\n"
            "VEHICLES : 4\nDISTANCE : 12.5\nEDGE_WEIGHT_TYPE:\tEUC_2D\t\n"
            "NODE_COORD_SECTION\n1 0 0\n2 3 4\nDEMAND_SECTION\n1 0\n2 7\nDEPOT_SECTION\n\t1\t\n\t-1\t\nEOF\t\n"
        )
        self.assertEqual(problem.name, "sample")
        self.assertEqual(problem.comment, "a: comment with colons")
        self.assertEqual(problem.type, "CVRP")
        self.assertEqual(problem.dimension, 2)
        self.assertEqual(problem.capacity, 30)
        self.assertEqual(problem.vehicles, 4)
        self.assertEqual(problem.distance, 12.5)
        self.assertEqual(problem.demands, {1: 0, 2: 7})
        self.assertEqual(problem.depots, [1])
        self.assertEqual(problem.get_weight(1, 2), 5)

    def test_absent_fields_have_defaults(self):
        problem = coordinate_problem("EUC_2D", (0, 0), (1, 0))
        self.assertEqual((problem.capacity, problem.vehicles, problem.distance), (0, 0, 0))
        self.assertEqual(problem.demands, {})
        self.assertEqual(problem.depots, [])

    def test_missing_eof_is_accepted(self):
        problem = parse_tsplib("NAME: t\nDIMENSION: 2\nEDGE_WEIGHT_TYPE: EUC_2D\nNODE_COORD_SECTION\n1 0 0\n2 0 2\n")
        self.assertEqual(problem.get_weight(1, 2), 2)

    def test_unsupported_section_raises(self):
        with self.assertRaises(ValueError):
            parse_tsplib("NAME: t\nDIMENSION: 2\nEDGE_WEIGHT_TYPE: EUC_2D\nFIXED_EDGES_SECTION\n1 2\n-1\nEOF\n")

    def test_unsupported_edge_weight_type_raises(self):
        with self.assertRaises(ValueError):
            coordinate_problem("SPECIAL", (0, 0), (1, 0))


class TsplibDistanceTestCase(TestCase):
    def test_euc_2d_rounds_to_nearest_integer(self):
        problem = coordinate_problem("EUC_2D", (0, 0), (3, 4), (1, 1), (1.5, 1))
        self.assertEqual(problem.get_weight(1, 2), 5)
        self.assertEqual(problem.get_weight(1, 3), 1)  # sqrt(2) = 1.41
        self.assertEqual(problem.get_weight(1, 4), 2)  # sqrt(3.25) = 1.80
        self.assertIsInstance(problem.get_weight(1, 2), int)

    def test_ceil_2d_rounds_up(self):
        problem = coordinate_problem("CEIL_2D", (0, 0), (1, 1))
        self.assertEqual(problem.get_weight(1, 2), 2)

    def test_euc_3d(self):
        problem = coordinate_problem("EUC_3D", (0, 0, 0), (1, 2, 2))
        self.assertEqual(problem.get_weight(1, 2), 3)

    def test_att_pseudo_euclidean_rounds_up(self):
        problem = coordinate_problem("ATT", (0, 0), (10, 0), (0, 0))
        self.assertEqual(problem.get_weight(1, 2), 4)  # sqrt(100 / 10) = 3.16 -> 4
        self.assertEqual(problem.get_weight(1, 3), 0)

    def test_geo_one_degree_along_the_equator(self):
        # 1 degree = 6378.388 * pi / 180 = 111.3 km; TSPLIB adds 1 before truncating
        problem = coordinate_problem("GEO", (0.0, 0.0), (0.0, 1.0))
        self.assertEqual(problem.get_weight(1, 2), 112)

    def test_geo_minutes_are_decimal_digits(self):
        # 0.30 means 30 minutes = half a degree
        problem = coordinate_problem("GEO", (0.0, 0.0), (0.0, 0.30))
        self.assertEqual(problem.get_weight(1, 2), int(6378.388 * math.radians(0.5) + 1))

    def test_xray1_wraps_the_first_angle(self):
        problem = coordinate_problem("XRAY1", (0, 0, 0), (359, 0, 0), (0, 0, 2))
        self.assertEqual(problem.get_weight(1, 2), 100)
        self.assertEqual(problem.get_weight(1, 3), 200)

    def test_xray2_uses_motor_speeds(self):
        problem = coordinate_problem("XRAY2", (0, 0, 0), (0, 3, 0))
        self.assertEqual(problem.get_weight(1, 2), 200)


class TsplibExplicitMatrixTestCase(TestCase):
    def test_every_format_gives_the_same_symmetric_matrix(self):
        formats = {
            "FULL_MATRIX": "0 1 2\n1 0 3\n2 3 0",
            "UPPER_ROW": "1 2\n3",
            "LOWER_ROW": "1\n2 3",
            "UPPER_DIAG_ROW": "0 1 2\n0 3\n0",
            "LOWER_DIAG_ROW": "0\n1 0\n2 3 0",
            "UPPER_COL": "1\n2 3",
            "LOWER_COL": "1 2\n3",
            "UPPER_DIAG_COL": "0\n1 0\n2 3 0",
            "LOWER_DIAG_COL": "0 1 2\n0 3\n0",
        }
        for weight_format, weights in formats.items():
            with self.subTest(weight_format=weight_format):
                self.assertEqual(as_matrix(explicit_problem(weight_format, weights)), SYMMETRIC_3)

    def test_full_matrix_keeps_asymmetric_weights(self):
        problem = explicit_problem("FULL_MATRIX", "0 5 9\n1 0 7\n2 4 0")
        self.assertEqual(problem.get_weight(0, 1), 5)
        self.assertEqual(problem.get_weight(1, 0), 1)

    def test_rows_may_wrap_across_lines(self):
        problem = explicit_problem("FULL_MATRIX", "0 1\n2 1 0 3 2\n3\n0")
        self.assertEqual(as_matrix(problem), SYMMETRIC_3)

    def test_nodes_are_zero_based_without_coordinates(self):
        problem = explicit_problem("UPPER_ROW", "1 2 3")
        self.assertEqual(list(problem.get_nodes()), [0, 1, 2])
        with self.assertRaises(KeyError):
            problem.get_weight(0, 3)

    def test_nodes_follow_display_data_numbering(self):
        extra = "DISPLAY_DATA_TYPE: TWOD_DISPLAY\nDISPLAY_DATA_SECTION\n1 0 0\n2 1 1\n3 2 2\n"
        problem = explicit_problem("UPPER_ROW", "1 2 3", extra)
        self.assertEqual(list(problem.get_nodes()), [1, 2, 3])
        self.assertEqual(problem.get_weight(2, 3), 3)
        self.assertEqual(problem.display_data[3], [2, 2])

    def test_wrong_number_of_weights_raises(self):
        with self.assertRaises(ValueError):
            explicit_problem("UPPER_ROW", "1 2")


class TsplibCvrpDepotCoordinatesTestCase(TestCase):
    TEXT = (
        "NAME : golden_like\nTYPE : CVRP\nDIMENSION : 3\nVEHICLES : 2\nCAPACITY : 10\n"
        "EDGE_WEIGHT_TYPE : FUNCTION\nEDGE_WEIGHT_FORMAT : EUC_2D\nNODE_COORD_TYPE : TWOD_COORDS\n"
        "NODE_COORD_SECTION\n1 1 1\n2 3 4\nDEMAND_SECTION\n1 4\n2 5\nDEPOT_SECTION\n0.00000 0.00000\n-1\nEOF\n"
    )

    def test_depot_coordinates_become_node_zero(self):
        problem = parse_tsplib(self.TEXT)
        self.assertEqual(problem.depots, [0])
        self.assertEqual(problem.node_coords[0], [0.0, 0.0])
        self.assertEqual(problem.demands, {0: 0, 1: 4, 2: 5})
        self.assertEqual(list(problem.get_nodes()), [0, 1, 2])

    def test_function_weights_are_exact_euclidean(self):
        problem = parse_tsplib(self.TEXT)
        self.assertEqual(problem.get_weight(0, 1), math.sqrt(2))
        self.assertEqual(problem.get_weight(0, 2), 5.0)
