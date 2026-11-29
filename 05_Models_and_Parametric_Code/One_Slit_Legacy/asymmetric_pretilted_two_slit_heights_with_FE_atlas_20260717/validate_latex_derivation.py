#!/usr/bin/env python3
"""Static validation for the standalone LaTeX derivation.

This is intentionally compiler-independent so the source can be audited on a
machine where a TeX distribution is not installed.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path


BEGIN_END = re.compile(r"\\(begin|end)\{([^{}]+)\}")
BARE_MATH_COMMAND = re.compile(
    r"(?<!\\)\b(lambda|operatorname|left|right|qquad|quad|partial|theta|"
    r"epsilon|alpha|beta|kappa|sigma|rho|phi|chi|Delta|Pi|nu|varphi|"
    r"Theta|delta|ge|le|text|mathrm|sqrt|frac|tan|sin|cos|arccos|min|max)\b"
)


def strip_comments(text: str) -> str:
    kept: list[str] = []
    for line in text.splitlines():
        cut = None
        for index, char in enumerate(line):
            if char == "%" and (index == 0 or line[index - 1] != "\\"):
                cut = index
                break
        kept.append(line if cut is None else line[:cut])
    return "\n".join(kept)


def validate(
    text: str,
    expected: dict[str, int] | None = None,
) -> tuple[list[str], dict[str, int]]:
    clean = strip_comments(text)
    errors: list[str] = []

    stack: list[str] = []
    for match in BEGIN_END.finditer(clean):
        kind, env = match.groups()
        if kind == "begin":
            stack.append(env)
        elif not stack:
            errors.append(f"unexpected \\end{{{env}}}")
        else:
            opened = stack.pop()
            if opened != env:
                errors.append(f"environment mismatch: {opened} -> {env}")
    if stack:
        errors.append("unclosed environments: " + ", ".join(stack))

    brace_depth = 0
    escaped = False
    for index, char in enumerate(clean):
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
        elif char == "{":
            brace_depth += 1
        elif char == "}":
            brace_depth -= 1
            if brace_depth < 0:
                errors.append(f"unexpected closing brace at character {index}")
                brace_depth = 0
    if brace_depth:
        errors.append(f"unclosed brace depth: {brace_depth}")

    in_math = False
    math_blocks = 0
    for number, line in enumerate(clean.splitlines(), start=1):
        stripped = line.strip()
        if stripped == r"\[":
            if in_math:
                errors.append(f"nested display math at line {number}")
            in_math = True
            math_blocks += 1
            continue
        if stripped == r"\]":
            if not in_math:
                errors.append(f"unmatched display-math close at line {number}")
            in_math = False
            continue
        if in_math and BARE_MATH_COMMAND.search(line):
            errors.append(f"bare math command at line {number}: {line.strip()}")
    if in_math:
        errors.append("unclosed display-math block")

    for marker in ("�", "Ã", "Â"):
        if marker in text:
            errors.append(f"possible encoding corruption marker: {marker!r}")

    metrics = {
        "sections": len(re.findall(r"^\\section\{", clean, re.MULTILINE)),
        "subsections": len(re.findall(r"^\\subsection\{", clean, re.MULTILINE)),
        "display_math_blocks": math_blocks,
        "longtables": len(re.findall(r"^\\begin\{longtable\}", clean, re.MULTILINE)),
        "characters": len(text),
    }
    if expected:
        for key, value in expected.items():
            if metrics[key] != value:
                errors.append(f"{key}: expected {value}, got {metrics[key]}")
    return errors, metrics


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--expected-sections", type=int)
    parser.add_argument("--expected-subsections", type=int)
    parser.add_argument("--expected-math", type=int)
    parser.add_argument("--expected-tables", type=int)
    args = parser.parse_args()
    text = args.source.read_text(encoding="utf-8-sig")
    expected = {
        key: value
        for key, value in {
            "sections": args.expected_sections,
            "subsections": args.expected_subsections,
            "display_math_blocks": args.expected_math,
            "longtables": args.expected_tables,
        }.items()
        if value is not None
    }
    errors, metrics = validate(text, expected or None)
    lines = ["LaTeX derivation static audit", f"source={args.source}"]
    lines.extend(f"{key}={value}" for key, value in metrics.items())
    lines.append(f"errors={len(errors)}")
    lines.extend(errors)
    report = "\n".join(lines) + "\n"
    print(report, end="")
    if args.report:
        args.report.write_text(report, encoding="utf-8", newline="\n")
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
