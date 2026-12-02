"""Reflow Markdown prose to one sentence per line, with line breaks only after `.`, `?` or `!`.

Lines inside a paragraph or list item are joined, then split again at sentence ends.
Fenced and indented code, front matter, headings, tables, images, HTML, blockquotes, Quarto divs and
shortcodes are left untouched, and hard line breaks (two trailing spaces or a backslash) are kept.

For a `.py` file only the module docstring is reflowed (the example docstrings are Markdown rendered into
docs/source/examples.md).

Usage:
    python tools/reflow_md.py FILE...            # rewrite the files in place
    python tools/reflow_md.py --check FILE...    # list files that need reflowing, exit 1 if any
"""

import argparse
import ast
import re
import sys

MAX_LINE_LENGTH = 120  # ruff line-length in pyproject.toml

FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
LIST_ITEM = re.compile(r"^(\s*(?::\s+)?(?:[-*+]|\d+[.)])(?:\s+\[[ xX]\])?\s+|\s*:\s+)")
SPECIAL = re.compile(r"^\s*(#|!\[|\||<|>|:::|\{\{<|\$\$|\[\^?[^\]]+\]:\s|[-*_]{3,}\s*$|={3,}\s*$)")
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
    fence, in_list = None, False
    while i < len(lines):
        line = lines[i]
        indent = len(line.expandtabs(4)) - len(line.lstrip())
        if fence or FENCE.match(line):
            if fence is None:
                fence = FENCE.match(line).group(1)
            elif line.strip().startswith(fence):
                fence = None
        elif line.strip() and not SPECIAL.match(line) and (in_list or indent < 4):
            in_list = bool(LIST_ITEM.match(line)) or (in_list and indent > 0)
            new_lines, i = reflow_block(lines, i)
            out.extend(new_lines)
            continue
        elif line.lstrip().startswith("#"):
            in_list = False
        out.append(line)
        i += 1
    return "\n".join(out)


def reflow_python(source):
    """Reflow the Markdown in a module docstring (as rendered into the docs by generate_examples.py).

    A docstring with lines over ruff's limit gets `# noqa: E501` after its closing quotes.
    """
    tree = ast.parse(source)
    node = tree.body[0] if tree.body else None
    if not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)):
        return source
    lines = source.split("\n")
    first, last = node.lineno - 1, node.end_lineno - 1
    opening, closing = lines[first], lines[last]
    quote = opening.lstrip()[:3]
    if quote not in ('"""', "'''") or first == last or not closing.startswith(quote):
        return source  # only docstrings with the quotes on their own line at column 0 are handled
    start = opening.index(quote) + 3
    new_body = reflow("\n".join([opening[start:]] + lines[first + 1 : last])).split("\n")
    noqa = "  # noqa: E501"
    closing = closing.replace(noqa, "")
    if any(len(line) > MAX_LINE_LENGTH for line in new_body):
        closing += noqa
    new_opening = opening[:start] + new_body[0]
    return "\n".join(lines[:first] + [new_opening] + new_body[1:] + [closing] + lines[last + 1 :])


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
