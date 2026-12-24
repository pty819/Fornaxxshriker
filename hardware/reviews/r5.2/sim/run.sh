#!/bin/sh
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
test -z "${PYTHONOPTIMIZE:-}"
gzip -dc Y.diff.gz | patch -s -o Y.kicad_pcb ../../r5.1/R51.kicad_pcb
echo "3770f95590228088a9a7e13d5f64ab29c01e2860aaa5ce88c9af9bfb743ba9e2  Y.kicad_pcb" | sha256sum -c -
python3 trials.py
python3 mesh.py R51 Y med R52
python3 pdn.py
python3 rails.py
python3 fields.py
python3 plot.py
