#!/usr/bin/env python3
"""Convert the report's controlled Markdown subset into XeLaTeX."""

from __future__ import annotations

import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "THETA12_POSITION_MAP_COMPLETE_DERIVATION_中文.md"
TARGET = ROOT / "THETA12_POSITION_MAP_COMPLETE_DERIVATION_中文.tex"

SPECIALS = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


def escape(text: str) -> str:
    return "".join(SPECIALS.get(ch, ch) for ch in text)


INLINE = re.compile(r"(`[^`]*`|\*\*[^*]+\*\*)")


def inline(text: str) -> str:
    out: list[str] = []
    cursor = 0
    for match in INLINE.finditer(text):
        out.append(escape(text[cursor : match.start()]))
        token = match.group(0)
        if token.startswith("`"):
            out.append(r"\texttt{" + escape(token[1:-1]) + "}")
        else:
            out.append(r"\textbf{" + inline(token[2:-2]) + "}")
        cursor = match.end()
    out.append(escape(text[cursor:]))
    return "".join(out)


def split_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def table_to_tex(lines: list[str]) -> list[str]:
    rows = [split_row(line) for line in lines]
    columns = len(rows[0])
    body = rows[2:]
    if any(len(row) != columns for row in rows):
        raise ValueError("inconsistent table columns")
    width = 0.94 / columns
    spec = "@{}" + "".join(rf">{{\raggedright\arraybackslash}}p{{{width:.3f}\textwidth}}" for _ in range(columns)) + "@{}"
    size = r"\scriptsize" if columns >= 6 else r"\footnotesize"
    header = " & ".join(r"\textbf{" + inline(cell) + "}" for cell in rows[0]) + r" \\"
    out = [r"\begingroup", size, rf"\begin{{longtable}}{{{spec}}}", r"\toprule", header, r"\midrule", r"\endfirsthead", r"\toprule", header, r"\midrule", r"\endhead"]
    out.extend(" & ".join(inline(cell) for cell in row) + r" \\" for row in body)
    out.extend([r"\bottomrule", r"\end{longtable}", r"\endgroup", ""])
    return out


def convert(markdown: str) -> str:
    lines = markdown.splitlines()
    if not lines or not lines[0].startswith("# "):
        raise ValueError("first line must be a level-one title")
    title = lines[0][2:].strip()
    lines = lines[1:]
    preamble = rf"""% !TeX program = xelatex
% UTF-8 source. Compile with XeLaTeX twice.
\RequirePackage{{iftex}}
\ifXeTeX\else
  \PackageError{{theta12-report}}{{This document requires XeLaTeX}}{{In Overleaf choose Menu -> Settings -> Compiler -> XeLaTeX.}}
\fi
\documentclass[UTF8,11pt,a4paper,fontset=none]{{ctexart}}
\usepackage{{fontspec}}
\IfFontExistsTF{{Microsoft YaHei}}{{
  \setCJKmainfont{{Microsoft YaHei}}
  \setCJKsansfont{{Microsoft YaHei}}
  \setCJKmonofont{{Microsoft YaHei}}
}}{{
  \IfFontExistsTF{{Noto Serif CJK SC}}{{
    \setCJKmainfont{{Noto Serif CJK SC}}
    \setCJKsansfont{{Noto Sans CJK SC}}
    \setCJKmonofont{{Noto Sans Mono CJK SC}}
  }}{{
    \setCJKmainfont{{FandolSong-Regular.otf}}
    \setCJKsansfont{{FandolHei-Regular.otf}}
    \setCJKmonofont{{FandolFang-Regular.otf}}
  }}
}}
\IfFontExistsTF{{TeX Gyre Termes}}{{\setmainfont{{TeX Gyre Termes}}}}{{}}
\usepackage[a4paper,margin=22mm,headheight=15pt]{{geometry}}
\usepackage{{amsmath,amssymb,mathtools,bm}}
\usepackage{{graphicx}}
\usepackage{{booktabs,longtable,array,tabularx}}
\usepackage{{enumitem}}
\usepackage{{xcolor}}
\usepackage{{hyperref}}
\usepackage{{microtype}}
\usepackage{{fancyhdr}}
\definecolor{{linkblue}}{{RGB}}{{23,92,116}}
\hypersetup{{unicode=true,colorlinks=true,linkcolor=linkblue,urlcolor=linkblue,citecolor=linkblue,pdftitle={{{escape(title)}}}}}
\setcounter{{secnumdepth}}{{3}}
\setcounter{{tocdepth}}{{2}}
\setlist{{nosep,leftmargin=2em}}
\allowdisplaybreaks[3]
\setlength{{\parindent}}{{2em}}
\setlength{{\parskip}}{{0.32em}}
\pagestyle{{fancy}}
\fancyhf{{}}
\fancyhead[L]{{独立角单 slit 模型}}
\fancyhead[R]{{推导与 Abaqus 验证}}
\fancyfoot[C]{{\thepage}}
\begin{{document}}
\title{{{escape(title)}}}
\author{{}}
\date{{2026 年 7 月 19 日}}
\maketitle
\tableofcontents
\clearpage
"""
    output: list[str] = []
    paragraph: list[str] = []
    list_env: str | None = None
    in_math = False

    def flush_paragraph() -> None:
        if paragraph:
            output.append(inline(" ".join(item.strip() for item in paragraph)))
            output.append("")
            paragraph.clear()

    def close_list() -> None:
        nonlocal list_env
        if list_env:
            output.extend([rf"\end{{{list_env}}}", ""])
            list_env = None

    index = 0
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if in_math:
            output.append(line)
            if stripped == r"\]":
                in_math = False
            index += 1
            continue
        if stripped == r"\[":
            flush_paragraph()
            close_list()
            output.append(line)
            in_math = True
            index += 1
            continue
        if line.startswith("|"):
            flush_paragraph()
            close_list()
            table_lines: list[str] = []
            while index < len(lines) and lines[index].startswith("|"):
                table_lines.append(lines[index])
                index += 1
            output.extend(table_to_tex(table_lines))
            continue
        image_match = re.fullmatch(r"!\[(.+)]\((.+)\)", stripped)
        if image_match:
            flush_paragraph()
            close_list()
            caption, path = image_match.groups()
            output.extend(
                [
                    r"\begin{figure}[p]",
                    r"\centering",
                    rf"\includegraphics[width=\textwidth,height=0.82\textheight,keepaspectratio]{{\detokenize{{{path}}}}}",
                    rf"\caption{{{inline(caption)}}}",
                    r"\end{figure}",
                    r"\clearpage",
                    "",
                ]
            )
            index += 1
            continue
        heading = re.match(r"^(#{2,5})\s+(.+)$", line)
        if heading:
            flush_paragraph()
            close_list()
            level = len(heading.group(1))
            command = {2: "section", 3: "subsection", 4: "subsubsection"}.get(level, "paragraph")
            text = re.sub(r"^\d+(?:\.\d+)*\.?\s+", "", heading.group(2).strip())
            output.extend([rf"\{command}{{{inline(text)}}}", ""])
            index += 1
            continue
        bullet = re.match(r"^-\s+(.+)$", line)
        numbered = re.match(r"^\d+\.\s+(.+)$", line)
        if bullet or numbered:
            flush_paragraph()
            wanted = "itemize" if bullet else "enumerate"
            if list_env != wanted:
                close_list()
                list_env = wanted
                output.append(rf"\begin{{{wanted}}}")
            output.append(r"\item " + inline((bullet or numbered).group(1)))
            index += 1
            continue
        if not stripped:
            flush_paragraph()
            close_list()
            index += 1
            continue
        paragraph.append(line)
        index += 1
    flush_paragraph()
    close_list()
    if in_math:
        raise ValueError("unclosed display math")
    return preamble + "\n".join(output) + "\n\\end{document}\n"


def main() -> None:
    text = SOURCE.read_text(encoding="utf-8-sig")
    TARGET.write_text(convert(text), encoding="utf-8", newline="\n")
    print(TARGET)


if __name__ == "__main__":
    main()
