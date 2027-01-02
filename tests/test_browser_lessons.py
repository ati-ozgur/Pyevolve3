"""The marimo notebooks of the lessons that run in the browser; the export itself needs marimo and is not tested here"""
import ast
import importlib.util
import sys
import textwrap
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from pyevolve.planning.parallel import default_workers

SOURCE_DIR = Path(__file__).resolve().parent.parent / "docs" / "source"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SOURCE_DIR / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # generate_notebooks imports generate_examples
    spec.loader.exec_module(module)
    return module


examples = load("generate_examples")
notebooks = load("generate_notebooks")


class BrowserLessonsTestCase(TestCase):
    def test_the_notebook_has_the_whole_program(self):
        for name in examples.browser_lessons():
            with self.subTest(lesson=name):
                program = ast.parse((examples.EXAMPLES_DIR / f"pyevolve_{name}.py").read_text(encoding="utf-8"))
                source, _ = notebooks.notebook(name, "page.html", "pyevolve3.whl")
                # marimo takes the indentation of a cell away when it loads the file, also inside strings
                cell = source.split("    assert pyevolve_is_ready\n")[1].split("    lesson_has_run = object()")[0]
                code = ast.parse(textwrap.dedent(cell)).body
                self.assertEqual([ast.dump(node) for node in code], [ast.dump(node) for node in program.body[1:]])

    def test_every_exception_is_an_example(self):
        known = {name for _, titles in examples.GROUPS.values() for name in titles}
        self.assertLessEqual(set(examples.NOT_IN_BROWSER) | examples.SLOW_IN_BROWSER, known)
        self.assertFalse(set(examples.NOT_IN_BROWSER) & examples.SLOW_IN_BROWSER)

    def test_the_browser_uses_one_process(self):
        with patch("pyevolve.planning.parallel.sys.platform", "emscripten"):
            self.assertEqual(default_workers(), 1)

    def test_a_lesson_brings_the_lessons_that_it_imports(self):
        _, others = notebooks.notebook("ex03_2_onemax_pyevolve", "page.html", "pyevolve3.whl")
        self.assertEqual(others, ["pyevolve_ex03_1_onemax_by_hand"])

    def test_the_links_start_one_folder_below_the_site(self):
        source, _ = notebooks.notebook("ex08_1_step_size", "examples/08_mutation/ex08_1_step_size.html", "x.whl")
        for link in ("../examples/08_mutation/ex08_solutions.html", "../imgs/ex08_1_step_size.png",
                     "../examples/08_mutation/ex08_1_step_size.html"):
            self.assertIn(f"]({link})", source)

    def test_the_exceptions_have_no_button(self):
        for name, button in (("ex03_3_minimize", True), ("ex04_8_feature_selection", False)):
            self.assertEqual("Run in the browser" in examples.page(name, "title", 1), button)
