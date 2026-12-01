"""
Remove the LinkML metadata from a generated pydantic model, to archive it for migrations.

The migrations only use the archived models to validate data, so the metadata
(``linkml_meta`` class variables and ``json_schema_extra`` in fields), which makes up
most of the generated file, is not needed. Everything else is kept as is.

Usage: python strip_model_metadata.py INPUT OUTPUT
"""

import ast
import sys


def strip_model_metadata(source: str) -> str:
    tree = ast.parse(source)
    line_starts = [0]
    for line in source.splitlines(keepends=True):
        line_starts.append(line_starts[-1] + len(line))

    def offset(lineno: int, col: int) -> int:
        return line_starts[lineno - 1] + col

    def whole_lines(node: ast.AST) -> tuple[int, int]:
        return line_starts[node.lineno - 1], line_starts[node.end_lineno]

    # (start, end, replacement) character spans
    edits: list[tuple[int, int, str]] = []

    for node in tree.body:
        is_meta_assignment = isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "linkml_meta" for t in node.targets
        )
        if is_meta_assignment or (isinstance(node, ast.ClassDef) and node.name == "LinkMLMeta"):
            edits.append((*whole_lines(node), ""))

    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name != "LinkMLMeta":
            meta = [
                stmt
                for stmt in node.body
                if isinstance(stmt, ast.AnnAssign)
                and isinstance(stmt.target, ast.Name)
                and stmt.target.id == "linkml_meta"
            ]
            for i, stmt in enumerate(meta):
                start, end = whole_lines(stmt)
                # Keep the class body valid if the metadata was its only statement
                replacement = " " * stmt.col_offset + "pass\n" if len(node.body) == len(meta) and i == 0 else ""
                edits.append((start, end, replacement))

        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "Field":
            for kw in node.keywords:
                if kw.arg != "json_schema_extra":
                    continue
                start = offset(kw.lineno, kw.col_offset)
                end = offset(kw.end_lineno, kw.end_col_offset)
                # Remove the comma that separates it from the other arguments, and
                # the trailing comma if it was the last one (so that the formatter
                # can collapse the call into a single line)
                after = source[end:].lstrip()
                if after.startswith(","):
                    end = len(source) - len(after) + 1
                    after = after[1:].lstrip()
                if after.startswith(")"):
                    before = source[:start].rstrip()
                    if before.endswith(","):
                        start = len(before) - 1
                edits.append((start, end, ""))

    for start, end, replacement in sorted(edits, reverse=True):
        source = source[:start] + replacement + source[end:]

    ast.parse(source)  # Make sure the result is still valid python
    return source


if __name__ == "__main__":
    input_file, output_file = sys.argv[1:]
    with open(input_file) as f:
        source = f.read()
    with open(output_file, "w") as f:
        f.write(strip_model_metadata(source))
