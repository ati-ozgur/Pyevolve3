"""Reflow Markdown prose to one sentence per line, with line breaks only after `.`, `?` or `!`.

Lines inside a paragraph or list item are joined, then split again at sentence ends.
Fenced and indented code, front matter, headings, tables, images, HTML, blockquotes, Quarto divs and shortcodes are left untouched, and hard line breaks (two trailing spaces or a backslash) are kept.

For a `.py` file the docstrings are reflowed (they are Markdown, rendered into the docs by quartodoc and docs/source/generate_examples.py); doctest lines, reST directives (`.. note::`) and fields (`:param x:`) are kept.

Usage:
    python tools/reflow_md.py FILE...            # rewrite the files in place
    python tools/reflow_md.py --check FILE...    # list files that need reflowing, exit 1 if any
"""  # noqa: E501

import argparse
import ast
import re
import sys

MAX_LINE_LENGTH = 120  # ruff line-length in pyproject.toml
NOQA = "  # noqa: E501"

FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
LIST_ITEM = re.compile(r"^(\s*(?::\s+)?(?:[-*+]|\d+[.)])(?:\s+\[[ xX]\])?\s+|\s*:\s+)")
SPECIAL = re.compile(
    r"^\s*(#|!\[|\||<|>|:::|\{\{<|\$\$|\[\^?[^\]]+\]:\s|[-*_]{3,}\s*$|={3,}\s*$"
    r"|\.\.\s|:[A-Za-z][^:]*:(\s|$))"  # reST directives and fields in docstrings
)
ENDS_SENTENCE = re.compile(r"[.?!][\"')\]*_`]*$")
BOUNDARY = re.compile(r"(?<=[.?!])([\"')\]*_]*)\s+(?=[A-Z`*\[\"])")
CODE_SPAN = re.compile(r"(`+)([^`]*)(`+)")
ABBREVIATIONS = {
    "e.g", "i.e", "etc", "vs", "cf", "fig", "no", "al", "dr", "mr", "ms", "approx", "resp", "eq", "sec",
    "incl", "ca", "ex", "pp", "vol", "std", "dev", "max", "min", "avg",
}


def is_hard_break(line):
    return line.endswith("  ") or line.endswith("\\")


def is_abbreviation(text):
    if text.rstrip().endswith("..."):
        return False  # an ellipsis ends the sentence even after "etc"
    words = text.rstrip(".?!").split()
    last_word = words[-1].lower().lstrip("(*_\"'") if words else ""
    return last_word in ABBREVIATIONS or (len(last_word) == 1 and last_word.isalpha())


def split_sentences(text):
    """Split one line of prose after each sentence end, ignoring inline code and abbreviations."""
    masked = CODE_SPAN.sub(lambda m: m.group(1) + "x" * len(m.group(2)) + m.group(3), text)
    sentences, pos = [], 0
    for match in BOUNDARY.finditer(masked):
        if not match.group(1) and is_abbreviation(masked[pos : match.start()]):
            continue
        sentences.append(text[pos : match.start()] + match.group(1))
        pos = match.end()
    sentences.append(text[pos:])
    return [s.strip() for s in sentences if s.strip()]


def join_lines(block):
    """Join wrapped lines; keep a break after a hard break or a sentence end (unless lowercase text follows)."""
    segments = [block[0]]
    for piece in block[1:]:
        last = segments[-1]
        ends_sentence = ENDS_SENTENCE.search(last.rstrip()) and not piece[:1].islower() and not is_abbreviation(last)
        if is_hard_break(last) or ends_sentence:
            segments.append(piece)
        else:
            segments[-1] = last.rstrip() + " " + piece
    return segments


def strip_line(line, prefix_length=None):
    text = line[prefix_length:] if prefix_length is not None else line.lstrip()
    return text if is_hard_break(text) else text.strip()


def reflow_block(lines, start):
    """Reflow the paragraph or list item starting at lines[start]; return (new lines, next index)."""
    line = lines[start]
    item = LIST_ITEM.match(line)
    if item:
        prefix = item.group(1)
        continuation = " " * len(prefix.replace(":", " "))
    else:
        prefix = continuation = line[: len(line) - len(line.lstrip())]
    block = [strip_line(line, len(prefix))]
    end = start + 1
    while end < len(lines):
        nxt = lines[end]
        deeper = not item and len(nxt.expandtabs(4)) - len(nxt.lstrip()) >= len(prefix.expandtabs(4)) + 4
        if not nxt.strip() or SPECIAL.match(nxt) or FENCE.match(nxt) or LIST_ITEM.match(nxt) or deeper:
            break  # a line indented deeper than a paragraph (e.g. a docstring section) is kept as it is
        block.append(strip_line(nxt))
        end += 1
    sentences = []
    for segment in join_lines(block):
        sentences.extend([segment] if is_hard_break(segment) else split_sentences(segment))
    return [prefix + sentences[0]] + [continuation + s for s in sentences[1:]], end


def front_matter_end(lines):
    if not lines or lines[0].strip() != "---":
        return 0
    return next((k for k in range(1, len(lines)) if lines[k].strip() in ("---", "...")), 0) + 1


def reflow(text):
    lines = text.split("\n")
    i = front_matter_end(lines)
    out = lines[:i]
    fence, in_list, doctest = None, False, False
    while i < len(lines):
        line = lines[i]
        indent = len(line.expandtabs(4)) - len(line.lstrip())
        doctest = line.lstrip().startswith(">>>") or (doctest and bool(line.strip()))  # doctest output stays
        if fence or FENCE.match(line):
            if fence is None:
                fence = FENCE.match(line).group(1)
            elif line.strip().startswith(fence):
                fence = None
        elif line.strip() and not doctest and not SPECIAL.match(line) and (in_list or indent < 4):
            in_list = bool(LIST_ITEM.match(line)) or (in_list and indent > 0)
            new_lines, i = reflow_block(lines, i)
            out.extend(new_lines)
            continue
        elif line.lstrip().startswith("#"):
            in_list = False
        out.append(line)
        i += 1
    return "\n".join(out)


def too_long(line):
    """Whether ruff's E501 reports the line (it skips one-word lines and a URL that starts before the limit)."""
    if len(line) <= MAX_LINE_LENGTH:
        return False
    words = line.split()
    if len(words) <= 1:
        return False
    last_word = line.rstrip().rsplit(None, 1)[-1]
    url_start = len(line.rstrip()) - len(last_word)
    return not ("://" in last_word and url_start <= MAX_LINE_LENGTH)


def docstring_expressions(tree):
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            expr = node.body[0]
            value = getattr(expr, "value", None)
            if isinstance(expr, ast.Expr) and isinstance(value, ast.Constant) and isinstance(value.value, str):
                yield expr


def reflow_docstring(lines, expr):
    """Return the reflowed source lines of one docstring (lines[first..last]), or None if it is not handled."""
    first, last = expr.lineno - 1, expr.end_lineno - 1
    opening = re.match(r"^(\s*)[rRuU]?(\"\"\"|''')", lines[first])
    if not opening or len(opening.group(1)) != expr.col_offset:
        return None  # not a triple-quoted string on its own line
    indent, quote = opening.group(1), opening.group(2)
    end = lines[last].rindex(quote)
    if first == last:
        body = [lines[first][opening.end() : end]]
    else:
        rest = [line[len(indent) :] if line.startswith(indent) else line.lstrip() for line in lines[first + 1 : last]]
        body = [lines[first][opening.end() :]] + rest + [lines[last][:end]]
    closing_alone = first != last and not body[-1].strip()
    if closing_alone:
        body.pop()
    else:
        body[-1] = body[-1].lstrip() if first != last else body[-1]
    new_body = reflow("\n".join(body)).split("\n")
    closing_alone = closing_alone or (first == last and len(new_body) > 1)  # a split one-line docstring
    new_lines = [lines[first][: opening.end()] + new_body[0]] + [indent + line if line else "" for line in new_body[1:]]
    tail = lines[last][end + 3 :].replace(NOQA, "")
    if closing_alone:
        new_lines.append(indent + quote)
    else:
        new_lines[-1] += quote
    if any(too_long(line) for line in new_lines):
        tail = NOQA + tail
    new_lines[-1] += tail
    return new_lines


def reflow_python(source):
    """Reflow the Markdown in every module, class and function docstring.

    A docstring with lines over ruff's limit gets `# noqa: E501` after its closing quotes.
    """
    lines = source.split("\n")
    expressions = sorted(docstring_expressions(ast.parse(source)), key=lambda e: e.lineno, reverse=True)
    for expr in expressions:  # bottom-up, so the line numbers of the docstrings above stay valid
        new_lines = reflow_docstring(lines, expr)
        if new_lines is not None:
            lines[expr.lineno - 1 : expr.end_lineno] = new_lines
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="do not write; exit 1 if any file needs reflowing")
    parser.add_argument("files", nargs="+")
    args = parser.parse_args(argv)
    changed = []
    for path in args.files:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        new = reflow_python(text) if path.endswith(".py") else reflow(text)
        if new != text:
            changed.append(path)
            if not args.check:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(new)
    for path in changed:
        print(("needs reflowing: " if args.check else "reflowed: ") + path)
    return 1 if args.check and changed else 0


if __name__ == "__main__":
    sys.exit(main())
