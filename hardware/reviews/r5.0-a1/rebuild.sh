#!/bin/sh
# Run from a fresh copy of the review package. Only generated files in out/ are overwritten.
set -eu
cd "$(dirname "$0")"
mkdir -p out
cp ./*.py ./A0-geometry.json ./baseline.json ./R4.3-references.csv out/
cd out
python3 draft.py
kicad-cli pcb drc R50-A1.kicad_pcb --refill-zones --save-board --all-track-errors -o R50-drc.txt
python3 verify.py > network-check.txt
python3 scan.py
python3 render.py
python3 balance.py
python3 compare.py
