#!/usr/bin/env python3
"""Static audit for the generated XeLaTeX source."""

from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "THETA12_POSITION_MAP_COMPLETE_DERIVATION_中文.tex"
REPORT = ROOT / "LATEX_STATIC_AUDIT.txt"


def main() -> None:
    text = SOURCE.read_text(encoding="utf-8")

    def strip_unescaped_comment(line: str) -> str:
        """Remove a TeX comment while preserving escaped percent signs (``\%``)."""
        for index, char in enumerate(line):
            if char != "%":
                continue
            backslashes = 0
            cursor = index - 1
            while cursor >= 0 and line[cursor] == "\\":
                backslashes += 1
                cursor -= 1
            if backslashes % 2 == 0:
                return line[:index]
        return line

    uncommented = "\n".join(strip_unescaped_comment(line) for line in text.splitlines())
    depth = 0
    escaped = False
    for index, char in enumerate(uncommented):
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth < 0:
                raise ValueError(f"closing brace without opener at character {index}")
    if depth != 0:
        raise ValueError(f"brace depth ends at {depth}")
    stack: list[str] = []
    for match in re.finditer(r"\\(begin|end)\{([^}]+)\}", uncommented):
        action, env = match.groups()
        if action == "begin":
            stack.append(env)
        elif not stack or stack.pop() != env:
            raise ValueError(f"environment mismatch at {env}")
    if stack:
        raise ValueError(f"unclosed environments: {stack}")
    if uncommented.count(r"\[") != uncommented.count(r"\]"):
        raise ValueError("display-math delimiter mismatch")
    missing: list[str] = []
    for path in re.findall(r"\\detokenize\{([^}]+)\}", uncommented):
        if path.startswith("figures/") and not (ROOT / path).exists():
            missing.append(path)
    if missing:
        raise FileNotFoundError("missing figures: " + ", ".join(missing))
    report = {
        "status": "PASS",
        "encoding": "UTF-8",
        "required_engine": "XeLaTeX",
        "sections": uncommented.count(r"\section{"),
        "display_math_blocks": uncommented.count(r"\["),
        "figures": uncommented.count(r"\begin{figure}"),
        "longtables": uncommented.count(r"\begin{longtable}"),
        "brace_balance": depth,
        "environment_stack_empty": not stack,
        "missing_figures": len(missing),
        "forbidden_pdftex_CJK_fallback": "CJKutf8" in uncommented,
        "hardcoded_ctex_fandol_fontset": "fontset=fandol" in uncommented,
    }
    REPORT.write_text("\n".join(f"{key}: {value}" for key, value in report.items()) + "\n", encoding="utf-8")
    print(REPORT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
