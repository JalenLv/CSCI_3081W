#!/bin/bash
set -e
cd "$(dirname "$0")"

latexmk -xelatex -interaction=nonstopmode -halt-on-error writing_6.tex
latexmk -xelatex -c writing_6.tex
