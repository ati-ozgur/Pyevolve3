"""The marimo notebooks of the lessons that run in the browser; the export itself needs marimo and is not tested here"""
import ast
import importlib.util
import sys
from pathlib import Path
from unittest import TestCase

SOURCE_DIR = Path(__file__).resolve().parent.parent / "docs" / "source"
NO_BROWSER = {"multiprocessing", "subprocess", "concurrent"}


def load(name):
    spec = importlib.util.spec_from_file_location(name, SOURCE_DIR / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # generate_notebooks imports generate_examples
    spec.loader.exec_module(module)
    return module


examples = load("generate_examples")
notebooks = load("generate_notebooks")


def cells(source):
    """The functions of a marimo file, one for every cell"""
    return [node for node in ast.parse(source).body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]


class BrowserLessonsTestCase(TestCase):
    def test_the_notebook_has_the_whole_program(self):
        for name in examples.BROWSER_LESSONS:
            with self.subTest(lesson=name):
                program = ast.parse((examples.EXAMPLES_DIR / f"pyevolve_{name}.py").read_text(encoding="utf-8"))
                source, _ = notebooks.notebook(name, "page.html", "pyevolve3.whl")
                # the cell starts with one assert and ends with a marker and the return
                code = cells(source)[3].body[1:-2]
                self.assertEqual([ast.dump(node) for node in code], [ast.dump(node) for node in program.body[1:]])

    def test_the_lessons_fit_into_a_browser(self):
        for name in examples.BROWSER_LESSONS:
            source = (examples.EXAMPLES_DIR / f"pyevolve_{name}.py").read_text(encoding="utf-8")
            with self.subTest(lesson=name):
                self.assertNotIn("run_parallel", source)
                imported = {alias.name.split(".")[0] for node in ast.walk(ast.parse(source))
                            if isinstance(node, ast.Import) for alias in node.names}
                self.assertFalse(imported & NO_BROWSER)

    def test_a_lesson_brings_the_lessons_that_it_imports(self):
        _, others = notebooks.notebook("ex03_2_onemax_pyevolve", "page.html", "pyevolve3.whl")
        self.assertEqual(others, ["pyevolve_ex03_1_onemax_by_hand"])

    def test_the_links_start_one_folder_below_the_site(self):
        source, _ = notebooks.notebook("ex08_1_step_size", "examples/08_mutation/ex08_1_step_size.html", "x.whl")
        for link in ("../examples/08_mutation/ex08_solutions.html", "../imgs/ex08_1_step_size.png",
                     "../examples/08_mutation/ex08_1_step_size.html"):
            self.assertIn(f"]({link})", source)

    def test_only_these_lessons_have_the_button(self):
        for name, button in (("ex03_3_minimize", True), ("ex03_1_onemax_by_hand", False)):
            self.assertEqual("Run in the browser" in examples.page(name, "title", 1), button)
