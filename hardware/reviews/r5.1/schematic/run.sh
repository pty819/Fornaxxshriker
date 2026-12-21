#!/bin/sh
# Validate the actual source on disk. Do not silently regenerate an edited drawing.
set -eu
cd "$(dirname "$0")"
test -z "${PYTHONOPTIMIZE:-}"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
kicad-cli sch erc --severity-all --exit-code-violations -o erc.txt R51.kicad_sch
kicad-cli sch export netlist --format kicadxml -o "$tmp/pins.xml" R51.kicad_sch
python3 check.py "$tmp/pins.xml" > comparison.txt
python3 regression.py >> comparison.txt
kicad-cli sch export pdf -o R51.pdf R51.kicad_sch
cat comparison.txt
