"""Check the committed KiCad 10 A2 snapshot against A1, no external Python modules."""
import collections
import csv
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parent
source = Path(sys.argv[1]) if len(sys.argv) > 1 else root.parent / "r5.0-a1"
board = root / "R50-A2.kicad_pcb"
a1 = (source / "R50-A1.kicad_pcb").read_text(encoding="utf-8")
a2 = board.read_text(encoding="utf-8")


def blocks(text, kind):
    return re.findall(r'^\t\(' + kind + r'(?=\s).*?^\t\)$', text, re.M | re.S)


def net(block):
    result = re.search(r'\(net "([^"]+)"\)', block)
    return result[1] if result else ""


def point(block, attr):
    m = re.search(r'\(' + attr + r' ([-.\d]+) ([-.\d]+)', block)
    return float(m[1]), float(m[2])


def fps(text):
    return {re.search(r'\(property "Reference" "([^"]+)"', b)[1]: b
            for b in blocks(text, "footprint")}


def copper(text, suffix):
    return collections.Counter(b for b in blocks(text, "segment") if net(b).endswith(suffix))


def check(test, msg):
    if not test:
        raise ValueError(msg)


original, current = fps(a1), fps(a2)
check(len(current) == 118 and current.keys() == original.keys(), "References differ")
for name, block in current.items():
    old = original[name]
    if name == "TP7":
        old = old.replace("(at 25.2 34.2)", "(at 26.51 34.51)", 1)
    check(old == block, "Footprint mismatch " + name)
check(blocks(a1, "gr_rect") == blocks(a2, "gr_rect"), "Outline changed")
sw = ("_SW_N", "_SW_P")
check(copper(a1, sw) == copper(a2, sw), "Switch node geometry changed")
pin_nets = {}
gnd = []
for ref, block in current.items():
    x, y = point(block, "at")
    for part in block.split('\n\t\t(pad "')[1:]:
        pad = part.split('\n\t\t)', 1)[0]
        key = (ref, pad.split('"', 1)[0])
        n = net(pad)
        if n:
            check(pin_nets.setdefault(key, n) == n, "Conflicting pad assignment")
        if n == 'GND' and 'thru_hole' in pad:
            u, v = point(pad, "at")
            gnd.append((x+u, y+v))
check(len(pin_nets) == 385 and len(set(pin_nets.values())) == 61, "Net count")
via = blocks(a2, "via")
seg = blocks(a2, "segment")
gnd += [point(v, "at") for v in via if net(v) == 'GND']
zones = [(net(b), re.search(r'\(layer "([^"]+)"', b)[1]) for b in blocks(a2,"zone")]
check(sorted(zones) == sorted([("GND","In1.Cu"), ("GND","In4.Cu"),
      ("PVDD_24V","In2.Cu"), ("ESP_IO_3V3","In3.Cu"), ("AMP_3V3","In3.Cu")]), "Zone mismatch")
print("Footprints identical to A1 except TP7 position:",len(current))
print("Assigned logical pins / named nets:",len(pin_nets),len(set(pin_nets.values())))
print("Matched SW segments:",sum(copper(a2,sw).values()))
print("Segments / vias / zones:",len(seg),len(via),len(zones))
for name in ("ESP_BCLK","ESP_LRCK","ESP_SDIN","BCLK_DRV","LRCK_DRV","SDIN_DRV","BCLK","LRCK","SDIN"):
    length = sum(math.dist(point(b,"start"),point(b,"end")) for b in seg if net(b)==name)
    nearest = [min(math.dist(point(v,"at"),p) for p in gnd) for v in via if net(v)==name]
    print(f"{name:10s} total planar copper {length:6.2f} mm, vias {len(nearest)}, nearest GND hole (mm) "
          + (", ".join(f"{d:.2f}" for d in sorted(nearest)) or "-"))
for filename in ["R50-BOM.csv","R50-pads.csv"]:
    with (source / filename).open(encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    for row in rows:
        if row[0]=="TP7":
            i = 5 if filename=="R50-BOM.csv" else 4
            row[i:i+2] = ["26.51","34.51"]
    with (root / filename.replace('R50-', 'R50-A2-')).open(encoding="utf-8-sig") as f:
        check(rows==list(csv.reader(f)), "A2 coordinate list mismatch")
print("Placement and pad table delta verified.")
with tempfile.TemporaryDirectory() as tmp:
    for refill in (False,True):
        subprocess.run(["kicad-cli","pcb","drc","--all-track-errors","--exit-code-violations",
                        *(["--refill-zones"] if refill else []),"-o",str(Path(tmp)/"check.txt"),
                        str(board)],check=True,stdout=subprocess.DEVNULL)
        print("KiCad DRC passed", "after zone refill" if refill else "as saved")
