"""Makes the "Run in the browser" version of the lessons in ``BROWSER_LESSONS`` (``generate_examples.py``).

Every lesson stays one ``.py`` file in ``examples``.
This program wraps it into a marimo notebook in a temporary folder and exports it into the finished web site, ``_site/run``, where it runs in the browser of the reader (WebAssembly).
Nothing of it is stored in the repository.
Run it after ``quarto render``; it needs the packages ``marimo`` and ``build`` (``docs/requirements.txt``).
"""  # noqa: E501
import ast
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

from generate_examples import BROWSER_LESSONS, EXAMPLES_DIR, PREFIX, REPOSITORY_DIR, SOURCE_DIR

OUTPUT_DIR = SOURCE_DIR / "_site" / "run"

NOTEBOOK = '''\
import marimo

app = marimo.App(width="medium", app_title={title!r})


@app.cell(hide_code=True)
def _():
    import marimo as mo
    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
{text}
""")
    return


@app.cell(hide_code=True)
async def _(mo):
    import sys as _sys
    if _sys.platform == "emscripten":  # in the browser: get Pyevolve3 and the other files of the lesson
        import micropip as _micropip
        from pyodide.http import pyfetch as _pyfetch
        _folder = str(mo.notebook_location() / "public")
        await _micropip.install([_folder + "/{wheel}"], deps=False)
        await _micropip.install({packages!r})
        for _name in {files!r}:
            with open(_name, "w") as _file:
                _file.write(await (await _pyfetch(_folder + "/" + _name)).string())
        if "" not in _sys.path:
            _sys.path.insert(0, "")
    pyevolve_is_ready = True
    return (pyevolve_is_ready,)


@app.cell
def _(pyevolve_is_ready):
    assert pyevolve_is_ready

{code}

    lesson_has_run = object()  # a new value after every run, so that the pictures below are drawn again
    return (lesson_has_run,)


@app.cell(hide_code=True)
def _(lesson_has_run, mo):
    import pathlib as _pathlib
    assert lesson_has_run
    mo.vstack([mo.image(_picture.read_bytes()) for _picture in sorted(_pathlib.Path().glob("*.png"))])
    return


if __name__ == "__main__":
    app.run()
'''

HELP = """
**This page runs Python in your browser.**
Press the yellow button at the bottom right to run everything; the first start needs some seconds.
Then change the code below, and press the button again or Ctrl+Enter.
Your changes are lost when you close the page, so download the notebook in the menu if you want to keep them.
[Back to the lesson](../PAGE)

---

"""


def imported_lessons(source):
    """The example files that a program imports, and the ones these import"""
    names = set()
    for node in ast.walk(ast.parse(source)):
        modules = [alias.name for alias in node.names] if isinstance(node, ast.Import) else \
            [node.module or ""] if isinstance(node, ast.ImportFrom) else []
        for module in modules:
            if module.startswith(PREFIX):
                names |= {module} | imported_lessons((EXAMPLES_DIR / f"{module}.py").read_text(encoding="utf-8"))
    return names


def notebook(name, page, wheel):
    """The source of the marimo notebook of one lesson, and the names of the other files that it needs"""
    source = (EXAMPLES_DIR / f"{PREFIX}{name}.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    docstring = ast.get_docstring(tree)
    code = "\n".join(source.splitlines()[tree.body[0].end_lineno:]).strip()
    others = sorted(imported_lessons(source))
    # the links of the lessons start in docs/source, and this page is one folder below it
    text = re.sub(r"\]\(/([^)]*?)(?:\.md|\.qmd)?\)",
                  lambda link: "](../%s%s)" % (link[1], "" if link[0].endswith((".png)", ".svg)")) else ".html"),
                  docstring)
    text = re.sub(r"(?<!:)::$", ":", text, flags=re.MULTILINE)
    text = (HELP.replace("PAGE", page) + text).strip()
    packages = [package for package in ("matplotlib", "numpy") if re.search(rf"\bimport {package}\b", source)]
    return NOTEBOOK.format(title=docstring.splitlines()[0], text=text, wheel=wheel, packages=packages,
                           files=[f"{other}.py" for other in others], code=textwrap.indent(code, "    ")), others


def build_wheel(folder):
    """The package of this working tree, so that the lessons and the library always fit together"""
    with tempfile.TemporaryDirectory() as temporary:  # a clean copy, without the old files of a build folder
        for name in ("pyproject.toml", "README.md", "LICENSE", "NOTICE"):
            shutil.copy(REPOSITORY_DIR / name, temporary)
        for name in ("pyevolve", "licenses"):
            shutil.copytree(REPOSITORY_DIR / name, Path(temporary) / name, ignore=shutil.ignore_patterns("__pycache__"))
        subprocess.run([sys.executable, "-m", "build", "--wheel", "--outdir", str(folder), temporary],
                       check=True, stdout=subprocess.DEVNULL)
    return next(Path(folder).glob("*.whl")).name


def main():
    from generate_examples import page_of

    shutil.rmtree(OUTPUT_DIR, ignore_errors=True)
    OUTPUT_DIR.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as temporary:
        public = Path(temporary) / "public"  # marimo copies this folder next to the exported pages
        public.mkdir()
        wheel = build_wheel(public)
        for name in BROWSER_LESSONS:
            source, others = notebook(name, page_of(name).replace(".md", ".html"), wheel)
            for other in others:
                shutil.copy(EXAMPLES_DIR / f"{other}.py", public)
            path = Path(temporary) / f"{name}.py"
            path.write_text(source, encoding="utf-8")
            subprocess.run([sys.executable, "-m", "marimo", "export", "html-wasm", str(path), "--mode", "edit",
                            "--force", "--output", str(OUTPUT_DIR / f"{name}.html")],
                           check=True, stdout=subprocess.DEVNULL)
    print(f"{len(BROWSER_LESSONS)} lessons for the browser in {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
