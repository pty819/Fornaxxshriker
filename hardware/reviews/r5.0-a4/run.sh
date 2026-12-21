#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 prepare.py
kicad-cli pcb drc --all-track-errors --exit-code-violations -o check-saved.txt R50-A4.kicad_pcb
kicad-cli pcb drc --refill-zones --all-track-errors --exit-code-violations -o DRC.txt R50-A4.kicad_pcb
kicad-cli pcb export gerbers -l F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts,F.Paste,B.Paste -o prod/ R50-A4.kicad_pcb
kicad-cli pcb export drill --excellon-separate-th -o prod/ R50-A4.kicad_pcb
python3 verify.py "$@" > audit.txt
python3 package_job.py >> audit.txt
python3 map.py
python3 proof.py
sha256sum R50-A4.kicad_pcb R50-A4.kicad_pro R50-A4-*.csv R50-A4-*.zip R50-A4-*.png R50-A4-*.pdf > SHA256SUMS.txt
