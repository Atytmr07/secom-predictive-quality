#!/usr/bin/env bash
# Rebuild tables, figures, number macros and the PDF of the paper from results/stats.json.
set -e
cd "$(dirname "$0")/src" && python build_paper.py && cd ../paper_latex
export PATH="$PATH:/c/Program Files/MiKTeX/miktex/bin/x64"
X="xelatex -interaction=nonstopmode main.tex"
$X >/dev/null || true; bibtex main; $X >/dev/null || true; $X >/dev/null || true
grep -E "^!|Overfull|undefined|Output written" main.log || true
