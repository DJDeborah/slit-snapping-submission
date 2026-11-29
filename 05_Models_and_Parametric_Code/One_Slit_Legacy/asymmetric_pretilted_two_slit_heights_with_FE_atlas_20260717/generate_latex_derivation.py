#!/usr/bin/env python3
"""Convert the complete Chinese Markdown derivation to standalone LaTeX.

The source deliberately uses LaTeX display-math delimiters already, so this
converter only handles document structure, prose, lists, headings, and tables.
It does not rewrite the mathematical expressions.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path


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


def escape_text(text: str) -> str:
    return "".join(SPECIALS.get(ch, ch) for ch in text)


INLINE_TOKEN = re.compile(r"(`[^`]*`|\*\*[^*]+\*\*)")


def inline_tex(text: str) -> str:
    """Convert the small Markdown inline subset used by the derivation."""
    out: list[str] = []
    cursor = 0
    for match in INLINE_TOKEN.finditer(text):
        out.append(escape_text(text[cursor : match.start()]))
        token = match.group(0)
        if token.startswith("`"):
            payload = token[1:-1]
            out.append(r"\texttt{" + escape_text(payload) + "}")
        else:
            out.append(r"\textbf{" + inline_tex(token[2:-2]) + "}")
        cursor = match.end()
    out.append(escape_text(text[cursor:]))
    return "".join(out)


def split_table_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def is_separator_row(cells: list[str]) -> bool:
    return all(re.fullmatch(r":?-{3,}:?", cell) is not None for cell in cells)


def table_spec(columns: int) -> str:
    if columns == 4:
        return r"@{}llll@{}"
    if columns == 3:
        return (
            r"@{}>{\raggedright\arraybackslash}p{0.26\textwidth}"
            r">{\raggedright\arraybackslash}p{0.25\textwidth}"
            r">{\raggedright\arraybackslash}p{0.41\textwidth}@{}"
        )
    width = 0.92 / columns
    return "@{}" + "".join(
        rf">{{\raggedright\arraybackslash}}p{{{width:.3f}\textwidth}}"
        for _ in range(columns)
    ) + "@{}"


def convert_table(lines: list[str]) -> list[str]:
    rows = [split_table_row(line) for line in lines]
    if len(rows) < 2 or not is_separator_row(rows[1]):
        raise ValueError("Malformed Markdown table")
    columns = len(rows[0])
    if any(len(row) != columns for row in rows):
        raise ValueError("Inconsistent Markdown table column count")
    header = rows[0]
    body = rows[2:]
    spec = table_spec(columns)
    header_tex = " & ".join(r"\textbf{" + inline_tex(c) + "}" for c in header)
    out = [
        r"\begingroup",
        r"\small",
        rf"\begin{{longtable}}{{{spec}}}",
        r"\toprule",
        header_tex + r" \\",
        r"\midrule",
        r"\endfirsthead",
        r"\toprule",
        header_tex + r" \\",
        r"\midrule",
        r"\endhead",
        r"\midrule",
        rf"\multicolumn{{{columns}}}{{r}}{{\footnotesize 接下页}} \\",
        r"\endfoot",
        r"\bottomrule",
        r"\endlastfoot",
    ]
    out.extend(" & ".join(inline_tex(c) for c in row) + r" \\" for row in body)
    out.extend([r"\end{longtable}", r"\endgroup"])
    return out


def strip_manual_number(title: str) -> str:
    return re.sub(r"^\d+(?:\.\d+)*\.?\s+", "", title)


def convert(markdown: str) -> tuple[str, dict[str, int]]:
    lines = markdown.splitlines()
    title = "非对称预倾斜单 slit 模型：完整推导"
    if lines and lines[0].startswith("# "):
        title = lines[0][2:].strip()
        lines = lines[1:]

    preamble = rf"""% !TeX program = xelatex
% Generated from COMPLETE_DERIVATION_中文.md. UTF-8 source.
% XeLaTeX/LuaLaTeX use ctexart; pdfLaTeX uses the CJKutf8 fallback.
\ifdefined\XeTeXversion
  \documentclass[UTF8,11pt,a4paper]{{ctexart}}
\else
  \ifdefined\directlua
    \documentclass[UTF8,11pt,a4paper]{{ctexart}}
  \else
    \def\UsingPdfTeX{{1}}
    \documentclass[11pt,a4paper]{{article}}
  \fi
\fi

\usepackage[a4paper,margin=24mm,headheight=15pt]{{geometry}}
\usepackage{{amsmath,amssymb,mathtools,bm}}
\usepackage{{booktabs,longtable,array,tabularx}}
\usepackage{{enumitem}}
\usepackage{{xcolor}}
\ifdefined\UsingPdfTeX
  \usepackage{{CJKutf8}}
\fi
\usepackage{{hyperref}}
\usepackage{{microtype}}
\usepackage{{fancyhdr}}

\definecolor{{linkblue}}{{RGB}}{{20,78,140}}
\setcounter{{secnumdepth}}{{3}}
\setcounter{{tocdepth}}{{2}}
\setlist{{nosep,leftmargin=2em}}
\allowdisplaybreaks[3]
\setlength{{\parindent}}{{2em}}
\setlength{{\parskip}}{{0.35em}}

\begin{{document}}
\ifdefined\UsingPdfTeX
  \begin{{CJK*}}{{UTF8}}{{gbsn}}
  \renewcommand{{\contentsname}}{{目录}}
  \hypersetup{{pdftitle={{Asymmetric pretilted slit complete derivation}}}}
\else
  \hypersetup{{pdftitle={{{escape_text(title)}}}}}
\fi
\hypersetup{{
  unicode=true,
  colorlinks=true,
  linkcolor=linkblue,
  urlcolor=linkblue,
  citecolor=linkblue
}}
\pagestyle{{fancy}}
\fancyhf{{}}
\fancyhead[L]{{非对称预倾斜单 slit 模型}}
\fancyhead[R]{{完整推导}}
\fancyfoot[C]{{\thepage}}
\title{{{escape_text(title)}}}
\author{{}}
\date{{2026年7月17日}}
\maketitle
\tableofcontents
\clearpage
"""

    body: list[str] = []
    paragraph: list[str] = []
    list_env: str | None = None
    in_math = False
    math_blocks = 0
    table_count = 0
    section_count = 0
    subsection_count = 0

    def flush_paragraph() -> None:
        if paragraph:
            body.append(inline_tex(" ".join(part.strip() for part in paragraph)))
            body.append("")
            paragraph.clear()

    def close_list() -> None:
        nonlocal list_env
        if list_env is not None:
            body.append(rf"\end{{{list_env}}}")
            body.append("")
            list_env = None

    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if in_math:
            body.append(line)
            if stripped == r"\]":
                in_math = False
            i += 1
            continue

        if stripped == r"\[":
            flush_paragraph()
            close_list()
            body.append(line)
            in_math = True
            math_blocks += 1
            i += 1
            continue

        if line.startswith("|"):
            flush_paragraph()
            close_list()
            table_lines: list[str] = []
            while i < len(lines) and lines[i].startswith("|"):
                table_lines.append(lines[i])
                i += 1
            body.extend(convert_table(table_lines))
            body.append("")
            table_count += 1
            continue

        heading = re.match(r"^(#{2,6})\s+(.+)$", line)
        if heading:
            flush_paragraph()
            close_list()
            level = len(heading.group(1))
            heading_text = strip_manual_number(heading.group(2).strip())
            if level == 2:
                command = "section"
                section_count += 1
            elif level == 3:
                command = "subsection"
                subsection_count += 1
            elif level == 4:
                command = "subsubsection"
            else:
                command = "paragraph"
            body.append(rf"\{command}{{{inline_tex(heading_text)}}}")
            body.append("")
            i += 1
            continue

        bullet = re.match(r"^-\s+(.+)$", line)
        numbered = re.match(r"^\d+\.\s+(.+)$", line)
        if bullet or numbered:
            flush_paragraph()
            wanted = "itemize" if bullet else "enumerate"
            if list_env != wanted:
                close_list()
                list_env = wanted
                body.append(rf"\begin{{{wanted}}}")
            body.append(r"\item " + inline_tex((bullet or numbered).group(1)))
            i += 1
            continue

        if list_env is not None and line.startswith(("  ", "\t")) and stripped:
            body[-1] += " " + inline_tex(stripped)
            i += 1
            continue

        if stripped == "---":
            flush_paragraph()
            close_list()
            i += 1
            continue

        if not stripped:
            flush_paragraph()
            close_list()
            i += 1
            continue

        paragraph.append(line)
        i += 1

    flush_paragraph()
    close_list()
    if in_math:
        raise ValueError("Unclosed display-math block in Markdown source")

    ending = r"""
\clearpage
\section*{可复现性说明}
\addcontentsline{toc}{section}{可复现性说明}
本文档由同目录的 \mbox{\texttt{\detokenize{generate_latex_derivation.py}}}
从完整 Markdown 推导机械转换生成。独立公式内容未经重写；几何坐标表、线段角度表和
闭式导数审计表位于成果包的 \mbox{\texttt{\detokenize{tables}}} 子目录。

\ifdefined\UsingPdfTeX
  \end{CJK*}
\fi
\end{document}
"""
    metrics = {
        "sections": section_count,
        "subsections": subsection_count,
        "display_math_blocks": math_blocks,
        "tables": table_count,
    }
    return preamble + "\n".join(body) + ending, metrics


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    markdown = args.source.read_text(encoding="utf-8-sig")
    latex, metrics = convert(markdown)
    args.target.parent.mkdir(parents=True, exist_ok=True)
    args.target.write_text(latex, encoding="utf-8", newline="\n")
    print(args.target)
    print(" ".join(f"{key}={value}" for key, value in metrics.items()))


if __name__ == "__main__":
    main()
