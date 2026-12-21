# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=2.2,<3", "matplotlib>=3.10,<4"]
# ///
"""Compare the two R2.9 BTL LC populations with a local ngspice binary."""

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from itertools import product
import json
from pathlib import Path
import re
import runpy

import numpy as np

HERE = Path(__file__).resolve().parent
HW = HERE.parent
OUT = HERE / "results"
COMMON = runpy.run_path(str(HERE.parents[1] / "r2.7" / "simulation" / "run.py"))
run_spice = COMMON["run_spice"]
plt = COMMON["plt"]

LEGS = (
    ("L11", ("C13", "C31", "C32"), "R17", "C15", "D11"),
    ("L12", ("C14", "C33", "C34"), "R18", "C16", "D12"),
    ("L21", ("C23", "C35", "C36"), "R27", "C25", "D21"),
    ("L22", ("C24", "C37", "C38"), "R28", "C26", "D22"),
)
LOADS = {
    "8 ohm": (8, 0),
    "8 ohm + 150 uH": (8, 150e-6),
    "8 ohm + 300 uH": (8, 300e-6),
    "Open": (1e9, 0),
}
COLORS = {470: "#2078a3", 987: "#a74236"}
CARRIER = 480_000
CORNERS = {"nominal": (1, 1), **{
    f"L{l:+d}% C{c:+d}%": (1 + l / 100, 1 + c / 100)
    for l, c in product((-20, 20), (-10, 10))
}}


def board_nets():
    board = HW / "Fornaxxshriker-ACM8816-R2.9" / "pcb" / "Carrier 4L.epcb2"
    refs, pads = {}, defaultdict(dict)
    active = False
    for line in board.read_text().splitlines():
        header, _, data = line.partition("||")
        if not (data := data.removesuffix("|")):
            continue
        header, data = json.loads(header), json.loads(data)
        if header["type"] == "DOCHEAD":
            active = data["docType"] == "PCB"
        if not active:
            continue
        if header["type"] == "ATTR" and data.get("key") == "Designator":
            refs[data["value"]] = data["parentId"]
        if header["type"] == "PAD_NET":
            _, component, pin, _ = json.loads(header["id"])
            pads[component][pin] = data["padNet"]
    return {ref: pads[component] for ref, component in refs.items()}


def load_build(total_nf):
    suffix = "" if total_nf == 987 else "-470nf"
    with (HW / f"acm8816-carrier-r2.9-bom{suffix}.csv").open(encoding="utf-8-sig") as f:
        bom = {row["Reference"]: row for row in csv.DictReader(f)}

    def value(ref, unit):
        return float(re.search(rf"([0-9.]+) {re.escape(unit)}\b", bom[ref]["Part or specification"])[1])

    nets = board_nets()
    populations = []
    for (ind, caps, rd, cd, diode), (side, pol) in zip(LEGS, product("LR", "PN")):
        sw, spk = f"{side}_SW_{pol}", f"{side}_SPK_{pol}"
        rc = f"{side}_RC{'12'['PN'.index(pol)]}"
        pair = lambda a, b: {"1": a, "2": b}
        expected = {
            ind: pair(sw, spk), rd: pair(spk, rc), cd: pair(rc, "GND"),
            diode: pair(sw, "GND"), **{cap: pair(spk, "GND") for cap in caps},
        }
        for ref, pins in expected.items():
            if nets[ref] != pins:
                raise ValueError(f"{ref} PCB nets differ from the LC model: {nets[ref]}")
        fitted = tuple(value(cap, "nF") for cap in caps if bom[cap]["Assembly"] == "FIT")
        if sum(fitted) != total_nf or any(bom[ref]["Assembly"] != "FIT" for ref in (ind, rd, cd)):
            raise ValueError(f"Unexpected assembly on {side} {pol}")
        populations.append((value(ind, "uH"), fitted, value(rd, "ohm"), value(cd, "nF")))

    for side, terminal, module in (("L", "J7", "U1"), ("R", "J8", "U2")):
        if nets[terminal] != {"1": f"{side}_SPK_P", "2": f"{side}_SPK_N"}:
            raise ValueError(f"{terminal} does not match the floating BTL load")
        if (nets[module]["17"], nets[module]["15"]) != (f"{side}_SW_P", f"{side}_SW_N"):
            raise ValueError(f"{module} does not match the modeled switch nodes")
    if len(set(populations)) != 1:
        raise ValueError("P/N or L/R component values differ")
    return populations[0]


def netlist(build, load, scales=(1, 1), pwm_duty=None):
    inductance, caps, rd, cd = build
    l_scale, c_scale = scales
    r_load, l_load = load
    lines = ["R2.9 dual HA-816 carrier, one channel BTL"]
    for leg, trace_r, duty_sign, phase in (("p", "16.7m", 1, 0), ("n", "17.9m", -1, 180)):
        source = f"DC 0 AC 0.5 {phase}"
        if pwm_duty is not None:
            duty = .5 + pwm_duty * duty_sign
            period = 1 / CARRIER
            source = f"PULSE(0 24 100n 10n 10n {duty*period-10e-9:.10g} {period:.10g})"
        lines.extend((
            f"V_{leg} sw_{leg} 0 {source}",
            f"L_{leg} sw_{leg} ld_{leg} {inductance*l_scale:g}u",
            f"R_{leg} ld_{leg} pre_{leg} 27m",
            f"Rt_{leg} pre_{leg} t_{leg} {trace_r}",
            f"Lt_{leg} t_{leg} out_{leg} 30n",
            f"Rd_{leg} pre_{leg} rd_{leg} {rd:g}",
            f"Ld_{leg} rd_{leg} dl_{leg} 12n",
            f"Resrd_{leg} dl_{leg} cd_{leg} 30m",
            f"Cd_{leg} cd_{leg} 0 {cd:g}n",
        ))
        for i, cap in enumerate(caps):
            esr, esl = ("10m", "20n") if cap == 470 else ("54m", "12n")
            name = f"{leg}{i}"
            lines.extend((
                f"Lc_{name} pre_{leg} lc_{name} {esl}",
                f"Rc_{name} lc_{name} cc_{name} {esr}",
                f"C_{name} cc_{name} 0 {cap*c_scale:g}n",
            ))
    if l_load:
        lines += [f"Rload out_p voice {r_load}", f"Lload voice out_n {l_load:g}"]
    else:
        lines.append(f"Rload out_p out_n {r_load}")
    lines += [".control", "set wr_singlescale", "set wr_vecnames"]
    if pwm_duty is None:
        lines += ["ac dec 240 20 2Meg", "let gain_db = db(v(out_p,out_n))",
                  "let phase_deg = cph(v(out_p,out_n))*180/pi", "wrdata wave.dat gain_db phase_deg"]
    else:
        lines += ["tran 10n 1.2m 0 10n", "let diff_v = v(out_p,out_n)",
                  "let common_v = (v(out_p)+v(out_n))/2",
                  "wrdata wave.dat diff_v common_v i(L_p) i(L_n) i(Ld_p) i(Ld_n)"]
    return "\n".join(lines + ["quit", ".endc", ".end", ""])


def at(f, gain, target):
    return float(np.interp(np.log(target), np.log(f), gain))


def ac(case, builds):
    cap, load, corner = case
    f, gain, phase = run_spice(netlist(builds[cap], LOADS[load], CORNERS[corner])).T
    ultra = np.flatnonzero((f >= 20_000) & (f <= 200_000))
    peak = ultra[np.argmax(gain[ultra])]
    row = dict(cap_nf_per_leg=cap, load=load, corner=corner,
               gain_1khz_db=at(f, gain, 1_000), gain_10khz_db=at(f, gain, 10_000),
               gain_20khz_db=at(f, gain, 20_000), gain_480khz_db=at(f, gain, CARRIER),
               max_20_to_200khz_hz=float(f[peak]), max_20_to_200khz_db=float(gain[peak]))
    return case, row, (f, gain, phase)


def pwm(cap, builds, duty):
    t, vdiff, vcommon, ip, inn, idp, idn = run_spice(
        netlist(builds[cap], LOADS["8 ohm"], pwm_duty=duty)
    ).T
    if t[-1] < .00119:
        raise RuntimeError("Incomplete PWM run")
    sample = np.linspace(t[-1]-20/CARRIER, t[-1], 8001)
    diff, common, ip, inn, idp, idn = (np.interp(sample, t, x) for x in (vdiff, vcommon, ip, inn, idp, idn))
    row = dict(cap_nf_per_leg=cap, duty_p_pct=100*(.5+duty), duty_n_pct=100*(.5-duty),
               diff_dc_v=float(diff.mean()), diff_ripple_vpp=float(np.ptp(diff)),
               common_ripple_vpp=float(np.ptp(common)),
               inductor_peak_a=float(max(np.max(np.abs(ip)), np.max(np.abs(inn)))),
               max_rc_resistor_mean_w=float(builds[cap][2]*max(np.mean(idp**2), np.mean(idn**2))))
    return row, ((sample-sample[-1])*1e6, (diff-diff.mean())*1000)


def write_csv(name, rows):
    with (OUT / name).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows({k: f"{v:.7g}" if isinstance(v, float) else v for k, v in row.items()} for row in rows)


def plots(waves, pwm_runs):
    fig, axes = plt.subplots(2, 1, figsize=(9, 7.2), layout="constrained")
    top, wide = axes
    for cap in COLORS:
        for load, style in (("8 ohm", "-"), ("8 ohm + 150 uH", "-."), ("Open", "--")):
            f, gain, _ = waves[cap, load, "nominal"]
            label = f"{cap} nF / {load}"
            if load != "Open":
                top.semilogx(f, gain, style, color=COLORS[cap], label=label)
            wide.semilogx(f, gain, style, color=COLORS[cap], label=label)
    top.set(title="R2.9 BTL LC · Audio band", xlim=(20, 20_000), ylim=(-.8, 1.2),
            ylabel="Differential gain (dB)", xlabel="Frequency (Hz)")
    wide.set(title="Ultrasonic resonance and carrier rejection", xlim=(20_000, 1e6), ylim=(-60, 33),
             xlabel="Frequency (Hz)", ylabel="Differential gain (dB)")
    wide.axvline(CARRIER, color="0.45", ls=":", label="480 kHz reference")
    for axis in axes:
        axis.grid(alpha=.25, which="both")
        axis.legend(fontsize=8, loc="lower left" if axis is wide else "upper left", ncols=2)
    fig.savefig(OUT / "lc-response.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(2, 1, figsize=(9, 6), sharex=True, layout="constrained")
    for index, (row, (t, v)) in enumerate(pwm_runs):
        ax = axes[index % 2]
        cap = row["cap_nf_per_leg"]
        ax.plot(t, v, color=COLORS[cap], label=f"{cap} nF")
        ax.set(title=f"24 V / 480 kHz / 8 Ω · {row['duty_p_pct']:.1f}% and {row['duty_n_pct']:.1f}% duty",
               ylabel="Residual (mV)", xlim=(-10.5, 0))
        ax.grid(alpha=.25)
    for ax in axes:
        ax.legend()
    axes[-1].set_xlabel("Time relative to end (µs)")
    ylim = max(abs(y) for axis in axes for y in axis.get_ylim())
    for ax in axes:
        ax.set_ylim(-ylim, ylim)
    fig.savefig(OUT / "lc-pwm.png", dpi=180)
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    builds = {cap: load_build(cap) for cap in COLORS}
    with ThreadPoolExecutor(max_workers=6) as pool:
        runs = list(pool.map(lambda c: ac(c, builds), product(COLORS, LOADS, CORNERS)))
    waves = {case: wave for case, _, wave in runs}
    write_csv("lc-ac.csv", [row for _, row, _ in runs])
    # The second operating point represents the peak differential voltage of a 10 W/8 Ω sine.
    pwm_runs = [pwm(cap, builds, duty) for cap, duty in product(COLORS, (.05, np.sqrt(2*10*8)/48))]
    write_csv("lc-pwm.csv", [row for row, _ in pwm_runs])
    for (cap, build) in builds.items():
        (OUT / f"r29-{cap}nf-8ohm.cir").write_text(netlist(build, LOADS["8 ohm"]))
    plots(waves, pwm_runs)
    print(f"Checked all four PCB filter legs and both BOMs. Ran {len(runs)} AC sweeps and {len(pwm_runs)} PWM transients.")


if __name__ == "__main__":
    main()
