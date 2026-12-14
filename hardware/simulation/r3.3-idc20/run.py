# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=2.2,<3", "matplotlib>=3.10,<4"]
# ///
"""Post-layout passive BTL model for the 175 mm R3.3 IDC20 carrier."""

import csv
import json
import math
import re
import runpy
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / "reviews" / "r3.3-idc20"
OUT = HERE / "results"
common = runpy.run_path(str(HERE.parent / "r2.7" / "run.py"))
run_spice, plt = common["run_spice"], common["plt"]
LOADS = {"8R": (8, 0), "8R+150uH": (8, 150), "8R+300uH": (8, 300), "open": (1e9, 0)}
CORNERS = [(1, 1), *product((.9, 1.1), (.95, 1.05))]
CARRIERS = (384000, 480000, 576000)


def read_board():
    board, = SRC.rglob("*.epcb2")
    refs, nodes, locations = {}, defaultdict(dict), {}
    shapes, tracks = defaultdict(dict), defaultdict(list)
    nets = {side + suffix for side in "LR" for suffix in
            ("_SW_P", "_SW_N", "_SPK_P", "_SPK_N", "_RC1", "_RC2")}
    for line in board.read_text().splitlines():
        header, _, body = line.partition("||")
        if not (body := body.removesuffix("|")):
            continue
        h, d = json.loads(header), json.loads(body)
        kind = h["type"]
        if kind == "DOCHEAD":
            doc, uuid = d["docType"], d["uuid"]
        if doc == "FOOTPRINT" and kind == "PAD":
            shapes[uuid][d["num"]] = d["centerX"], d["centerY"]
        if doc != "PCB":
            continue
        if kind == "COMPONENT":
            locations[h["id"]] = d
        if kind == "ATTR" and d["key"] in ("Footprint", "Designator"):
            refs.setdefault(d["parentId"], {})[d["key"]] = d["value"]
        if kind == "PAD_NET":
            _, cid, pin, _ = json.loads(h["id"])
            nodes[cid][pin] = d["padNet"]
        if kind in ("LINE", "VIA") and d["netName"] in nets:
            if kind == "VIA" or d["layerId"] != 1:
                raise ValueError("Output topology requires a single top-layer copper path")
            start = d["startX"], d["startY"]
            end = d["endX"], d["endY"]
            tracks[d["netName"]].append((start, end, d["width"] * .0254))

    terminals = {}
    for cid, pins in nodes.items():
        comp = locations[cid]
        angle = math.radians(comp["angle"])
        rot = complex(math.cos(angle), math.sin(angle))
        for k, net in pins.items():
            offset = complex(*shapes[refs[cid]["Footprint"]][k]) * rot
            terminals[refs[cid]["Designator"], int(k)] = (
                net, (comp["x"] + offset.real, comp["y"] + offset.imag)
            )

    with (SRC / "R3.3-IDC20-BOM.csv").open(encoding="utf-8-sig") as file:
        bom = {ref: row for row in csv.DictReader(file) for ref in row["位号"].split("、")}

    def value(ref, unit):
        match = re.search(r"([0-9.]+) " + unit, bom[ref]["规格与核对事项"])
        if not match:
            raise ValueError(f"Missing {unit} for {ref}")
        return float(match[1])

    def path(net, *chain):
        # The pad centres split each unbranched copper chain into series sections.
        remaining = list(tracks[net])
        sections = []
        for a, b in zip(chain, chain[1:]):
            origin_net, point = terminals[a]
            target_net, target = terminals[b]
            if net != origin_net or net != target_net:
                raise ValueError(f"Pad net mismatch on {net}: {a}, {b}")
            length = squares = 0.
            while math.dist(point, target) > .01:
                choices = [(i, q, width) for i, (u, v, width) in enumerate(remaining)
                           for p, q in [(u, v), (v, u)] if math.dist(point, p) < .01]
                if len(choices) != 1:
                    raise ValueError(f"Broken or branched {net} at {point}")
                i, end, width = choices[0]
                span = math.dist(point, end) * .0254
                length += span
                squares += span / width
                point = end
                remaining.pop(i)
            sections.append((length, squares * 1.724e-5 / .035))
        if remaining:
            raise ValueError(f"Unused copper on {net}")
        return sections

    legs = {}
    for index, side in enumerate("LR", 1):
        for leg, polarity in enumerate("PN", 1):
            coil = f"L{index}{leg}"
            clamp = f"D{index}{leg}"
            main = f"C{index}{leg+2}"
            damp = f"C{index}{leg+4}"
            resistor = f"R{index}{leg+6}"
            if bom[coil]["型号或标识"] != "PD17A-103KL":
                raise ValueError("Update the coil DCR model")
            for ref in [main, damp, clamp]:
                if terminals[ref, 2][0] != "GND":
                    raise ValueError(f"Unexpected return at {ref}")
            sw = path(f"{side}_SW_{polarity}", (f"U{index}", 17 if leg == 1 else 15),
                      (clamp, 1), (coil, 1))
            out = path(f"{side}_SPK_{polarity}", (coil, 2), (main, 1), (resistor, 1),
                       (f"J{index+6}", leg))
            rc = path(f"{side}_RC{leg}", (resistor, 2), (damp, 1))
            legs[side, polarity] = (value(coil, "µH"), value(main, "nF"),
                                    value(resistor, "Ω"), value(damp, "nF"), sw + out + rc)
    return legs


def source(freq, tone, sign):
    if not freq:
        return f"DC 0 AC 0.5 {0 if sign == 1 else 180}"
    # Centre-aligned ideal BD PWM. 10 W into 8 ohms corresponds to 12.65 V peak.
    result = ["PWL(0 0"]
    for cycle in range(round(.002 * freq)):
        t = (cycle + .5) / freq
        level = min(1, t / .0005) * math.sin(2 * math.pi * tone * t)
        half = (.5 + sign * level * math.sqrt(160) / 48) / (2 * freq)
        result.append(f"+ {t-half-5e-9:.12g} 0 {t-half+5e-9:.12g} 24 "
                      f"{t+half-5e-9:.12g} 24 {t+half+5e-9:.12g} 0")
    return "\n".join(result) + ")"


def deck(legs, side, load="8R", scales=(1, 1), freq=0, tone=0):
    lines = [f"R3.3 IDC20 {side} BTL output, {load}"]
    for pol, sign in (("P", 1), ("N", -1)):
        inductance, cap, rd, cd, sections = legs[side, pol]
        lines.append(f"V{pol} sw{pol} 0 " + source(freq, tone, sign))
        for i, ((a, b), (length, resistance)) in enumerate(zip(
            [("sw", "k"), ("k", "in"), ("post", "cap"), ("cap", "tap"),
             ("tap", "out"), ("rc", "damp")], sections, strict=True
        )):
            lines += [f"Rt{i}{pol} {a}{pol} x{i}{pol} {resistance:.9g}",
                      f"Lt{i}{pol} x{i}{pol} {b}{pol} {length*.5:.9g}n"]
        lines += [
            f"L{pol} in{pol} dc{pol} {inductance*scales[0]:g}u",
            f"Rdc{pol} dc{pol} post{pol} 10.3m",
            f"Lc{pol} cap{pol} esr{pol} 20n", f"Rc{pol} esr{pol} c{pol} 10m",
            f"C{pol} c{pol} 0 {cap*scales[1]:g}n",
            f"Rd{pol} tap{pol} rc{pol} {rd:g}", f"Ld{pol} damp{pol} z{pol} 12n",
            f"Res{pol} z{pol} d{pol} 30m", f"Cd{pol} d{pol} 0 {cd:g}n",
        ]
    r, l = LOADS[load]
    if l:
        lines += [f"Rload outP vc {r}", f"Lload vc outN {l}u"]
    else:
        lines.append(f"Rload outP outN {r}")
    lines += [".control", "set wr_singlescale", "set wr_vecnames"]
    if freq:
        lines += ["tran 10n 2m 1m 10n", "let diff = v(outP,outN)",
                  "wrdata wave.dat diff i(LP) i(LN) i(LdP) i(LdN)"]
    else:
        lines += ["ac dec 480 20 2Meg", "let gain = db(v(outP,outN))",
                  "wrdata wave.dat gain"]
    return "\n".join(lines + ["quit", ".endc", ".end", ""])


def ac(legs, case):
    side, load, scales = case
    f, gain = run_spice(deck(legs, side, load, scales)).T
    band = (f >= 2e4) & (f <= 2e5)
    peak = np.argmax(gain[band])
    vals = np.interp(np.log([1000, 20000, *CARRIERS]), np.log(f), gain)
    return (side, load, *scales, *vals, f[band][peak], gain[band][peak]), (f, gain)


def transient(legs, case):
    side, freq, tone = case
    t, *data = run_spice(deck(legs, side, freq=freq, tone=tone)).T
    if t[-1] < .00199999 or t[0] > .00100001:
        raise ValueError("Incomplete transient")
    times = np.linspace(.001, .002, 100000, endpoint=False)
    diff, ip, inn, rp, rn = [np.interp(times, t, x) for x in data]
    spectrum = np.fft.rfft(diff) / len(diff)
    audio = np.sqrt(2) * abs(spectrum[tone // 1000]) if tone else 0.
    spectrum[:100] = 0  # 1 ms capture, bins are 1 kHz
    hf = np.fft.irfft(spectrum, n=len(diff)) * len(diff)
    watts = [legs[side, pol][2] * np.mean(i*i) for pol, i in zip("PN", (rp, rn))]
    return (side, freq, tone, audio**2 / 8, np.ptp(hf), np.sqrt(np.mean(hf*hf)),
            max(np.max(abs(ip)), np.max(abs(inn))), *watts)


def export(name, header, rows):
    with (OUT / name).open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header.split())
        for row in rows:
            writer.writerow([v if isinstance(v, str) else f"{v:.8g}" for v in row])


def main():
    legs = read_board()
    OUT.mkdir(exist_ok=True)
    export("copper.csv", "side leg section mm milliohm",
           [(s, p, name, length, r*1000) for (s, p), leg in legs.items()
            for name, (length, r) in zip(("switch-clamp", "clamp-L", "L-C", "C-R", "R-terminal", "R-Cd"), leg[-1])])
    cases = list(product("LR", LOADS, CORNERS))
    with ThreadPoolExecutor(max_workers=4) as pool:
        runs = list(pool.map(lambda c: ac(legs, c), cases))
        pwm = list(pool.map(lambda c: transient(legs, c), product("LR", CARRIERS, (0, 1000, 20000))))
    export("lc-ac.csv", "side load L_scale C_scale gain1k_dB gain20k_dB gain384k_dB gain480k_dB gain576k_dB peak20to200k_Hz peak_dB",
           [row for row, _ in runs])
    export("lc-pwm.csv", "side switching_Hz tone_Hz fundamental_W hf_Vpp hf_Vrms peak_L_A Rd_P_W Rd_N_W", pwm)
    for side in "LR":
        (OUT / f"btl-{side}.cir").write_text(deck(legs, side))
    fig, axes = plt.subplots(2, 1, figsize=(9, 7), layout="constrained")
    # Show an envelope for matched L/C corners on the nominal resistive load.
    curves = [wave[1] for case, (_, wave) in zip(cases, runs) if case[:2] == ("L", "8R")]
    grid = runs[0][1][0]
    axes[0].fill_between(grid, np.min(curves, axis=0), np.max(curves, axis=0),
                         color="#267cb0", alpha=.18, label="8R corners")
    for (s, load, scale), (_, (f, gain)) in zip(cases, runs):
        if s == "L" and scale == (1, 1):
            for ax in axes:
                ax.semilogx(f, gain, label=load)
    axes[0].set(title="R3.3 IDC20   /   Left BTL output, nominal values", xlim=(20, 20000), ylim=(-.6, 1.1))
    axes[1].set(title="Ultrasonic resonance and rejection", xlim=(2e4, 1e6), ylim=(-55, 29))
    for freq in CARRIERS:
        axes[1].axvline(freq, color="0.5", ls=":", lw=.8)
    for ax in axes:
        ax.set(xlabel="Frequency (Hz)", ylabel="Differential gain (dB)")
        ax.grid(True, which="both", alpha=.22)
        ax.legend(fontsize=8, loc="upper left", ncols=2)
    fig.savefig(OUT / "lc-response.png", dpi=170)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.7), layout="constrained")
    for tone, label in [(1000, "1 kHz"), (20000, "20 kHz")]:
        batch = [r for r in pwm if r[0] == "L" and r[2] == tone]
        x = np.array(CARRIERS) / 1000
        axes[0].plot(x, [r[5]*1000 for r in batch], "o-", label=label)
        axes[1].plot(x, [max(r[7:])*1000 for r in batch], "o-", label=label)
    for ax, title, unit in zip(axes, ["Differential residual above 100 kHz", "Hotter damping resistor"],
                               ["mV RMS", "Mean power (mW)"]):
        ax.set(title=title, xlabel="Switching frequency (kHz)", ylabel=unit, xticks=x)
        ax.set_ylim(bottom=0)
        ax.legend()
        ax.grid(alpha=.25)
    fig.suptitle("R3.3 IDC20   /   24 V, 8 Ω, 10 W target, left channel")
    fig.savefig(OUT / "lc-pwm.png", dpi=170)
    plt.close(fig)
    print(f"{len(runs)} AC sweeps, {len(pwm)} PWM transients")


if __name__ == "__main__":
    main()
