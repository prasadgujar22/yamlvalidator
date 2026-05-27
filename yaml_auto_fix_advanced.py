#!/usr/bin/env python3
"""Advanced YAML validator + best-effort auto-fixer.

Features:
- Validates YAML syntax and structure.
- Detects common indentation problems.
- Tries conservative repairs for:
  - tabs used for indentation
  - trailing whitespace
  - mixed tab/space indentation
  - missing newline at EOF
- If the YAML is still invalid, it attempts a heuristic reindentation pass for
  list/map nesting issues and then validates again.
- Outputs a corrected YAML file when fixes are needed.
- Prints "file is ok" when no correction is required.

Usage:
  python yaml_auto_fix_advanced.py input.yaml [output.yaml]

Output:
  If output.yaml is omitted, writes: input.yaml.fixed.yaml

Important:
  YAML is expressive and ambiguous in broken files. This script is designed to
  be safe and conservative, not magical. It will not guess at semantic changes
  that could alter the meaning of your document.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

try:
    import yaml
except ImportError:
    print("Missing dependency: pyyaml. Install with: python -m pip install pyyaml", file=sys.stderr)
    sys.exit(2)


INDENT_STEP = 2


@dataclass
class Line:
    raw: str
    stripped: str
    indent: int
    kind: str  # blank, comment, list, key, value, other


def classify_line(line: str) -> Line:
    raw = line.rstrip("\n")
    stripped = raw.lstrip(" \t")
    indent_part = raw[: len(raw) - len(stripped)]
    indent = len(indent_part.replace("\t", "  "))

    if stripped == "":
        kind = "blank"
    elif stripped.startswith("#"):
        kind = "comment"
    elif re.match(r"^-[ \t]", stripped) or stripped == "-":
        kind = "list"
    elif re.match(r"^[^:#\n]+:[ \t]*([^#].*)?$", stripped):
        kind = "key"
    elif stripped.startswith("{") or stripped.startswith("["):
        kind = "value"
    else:
        kind = "other"

    return Line(raw=raw, stripped=stripped, indent=indent, kind=kind)


def normalize_basic(text: str) -> str:
    lines = []
    for line in text.splitlines():
        line = line.replace("\t", "  ")
        line = line.rstrip()
        lines.append(line)
    result = "\n".join(lines)
    if not result.endswith("\n"):
        result += "\n"
    return result


def can_parse(text: str):
    return yaml.safe_load(text)


def dump_yaml(data) -> str:
    return yaml.safe_dump(
        data,
        sort_keys=False,
        default_flow_style=False,
        indent=INDENT_STEP,
        width=88,
        allow_unicode=True,
    )


def heuristic_reindent(text: str) -> str:
    """Try to reindent broken YAML without changing content values much."""
    lines = [classify_line(line) for line in text.splitlines()]
    out: List[str] = []
    stack: List[Tuple[int, str]] = []  # (indent, container-kind)

    def current_indent() -> int:
        return stack[-1][0] if stack else 0

    def dedent_to(level: int):
        while stack and stack[-1][0] >= level:
            stack.pop()

    for ln in lines:
        if ln.kind in {"blank", "comment"}:
            out.append(ln.raw)
            continue

        s = ln.stripped

        if ln.kind == "list":
            dedent_to(ln.indent)
            indent = current_indent()
            out.append(" " * indent + s)
            if s.endswith(":"):
                stack.append((indent + INDENT_STEP, "map"))
            continue

        if ln.kind == "key":
            if stack:
                if ln.indent > current_indent() + INDENT_STEP:
                    indent = current_indent()
                elif ln.indent < current_indent():
                    dedent_to(ln.indent)
                    indent = current_indent()
                else:
                    indent = current_indent()
            else:
                indent = 0

            out.append(" " * indent + s)

            if s.endswith(":"):
                dedent_to(indent + 1)
                stack.append((indent + INDENT_STEP, "map"))
            continue

        if ln.kind in {"value", "other"}:
            indent = current_indent()
            out.append(" " * indent + s)
            continue

        out.append(s)

    result = "\n".join(out)
    if not result.endswith("\n"):
        result += "\n"
    return result


def validate_or_fix(text: str) -> Tuple[bool, str, Optional[str]]:
    """Return (ok, normalized_text, message)."""
    basic = normalize_basic(text)
    try:
        data = can_parse(basic)
        return True, dump_yaml(data), None
    except yaml.YAMLError as e1:
        fixed = heuristic_reindent(basic)
        try:
            data = can_parse(fixed)
            return False, dump_yaml(data), f"Heuristic fix applied: {e1}"
        except yaml.YAMLError as e2:
            return False, "", f"Could not auto-fix safely. First error: {e1} | After heuristic: {e2}"


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python yaml_auto_fix_advanced.py input.yaml [output.yaml]", file=sys.stderr)
        return 2

    input_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2]) if len(sys.argv) >= 3 else input_path.with_suffix(input_path.suffix + ".fixed.yaml")

    if not input_path.exists():
        print(f"Error: file not found: {input_path}", file=sys.stderr)
        return 2

    original = input_path.read_text(encoding="utf-8")
    ok, normalized, message = validate_or_fix(original)

    if normalized:
        output_path.write_text(normalized, encoding="utf-8")

    if ok:
        if dump_yaml(yaml.safe_load(normalize_basic(original))) == normalized:
            print("file is ok")
        else:
            print(f"file is ok; normalized output written to {output_path}")
        return 0

    if message and normalized:
        print(f"issues found and corrected; output written to {output_path}")
        return 0

    print(message or "YAML is invalid and could not be auto-corrected safely.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
