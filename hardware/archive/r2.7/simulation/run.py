# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=2.2,<3", "matplotlib>=3.10,<4"]
# ///
"""Run the Fornaxxshriker R2.7 SPICE models using a local ngspice binary."""

import csv
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
import shutil
from string import Template
import subprocess
from tempfile import TemporaryDirectory

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
RESULT = HERE / "results"
BTL = Template((HERE / "models" / "btl.cir").read_text())
POWER = Template((HERE / "models" / "power.cir").read_text())
NGSPICE = shutil.which("ngspice")

CAPS = {
    "470": [(470, "10m", "20n")],
    "517": [(470, "10m", "20n"), (47, "54m", "12n")],
    "940": [(470, "10m", "20n"), (470, "10m", "20n")],
    "987": [(470, "10m", "20n"), (470, "10m", "20n"), (47, "54m", "12n")],
}
LOADS = {
    "4R": ("4", "1p"),
    "8R": ("8", "1p"),
    "16R": ("16", "1p"),
    "open": ("1G", "1p"),
    "8R+0.15mH": ("8", "150u"),
    "8R+0.30mH": ("8", "300u"),
}
COLORS = {"470": "#176a98", "987": "#b04731"}


def run_spice(netlist):
    with TemporaryDirectory(prefix="fornaxx-spice-") as path:
        path = Path(path)
        (path / "model.cir").write_text(netlist)
        task = subprocess.run(
            [NGSPICE, "-b", "model.cir"],
            cwd=path,
            capture_output=True,
            text=True,
            timeout=40,
        )
        data = path / "wave.dat"
        if task.returncode or not data.exists():
            raise RuntimeError(task.stdout + task.stderr)
        result = np.loadtxt(data, skiprows=1)
        if result.ndim != 2 or not np.isfinite(result).all():
            raise RuntimeError("ngspice returned invalid samples")
        return result


def btl_netlist(cap, load, inductance, damp, transient=False):
    shunts = []
    for i, (value, esr, esl) in enumerate(CAPS[cap], 1):
        shunts.extend([
            f"Lc{i} pre cl{i} {esl}",
            f"Rc{i} cl{i} cr{i} {esr}",
            f"C{i} cr{i} 0 {value}n",
        ])
    damping = "\n".join((
        "Rd pre dr 10.03", "Ld dr dl 12n", "Cd dl 0 100n"
    )) if damp else ""
    resistance, voice_inductance = LOADS[load]
    plus, minus = "DC 0 AC 0.5", "DC 0 AC 0.5 180"
    analysis = """ac dec 80 10 10Meg
let amplitude_db = db(v(differential))
let phase_deg = cph(v(differential))*180/pi
wrdata wave.dat amplitude_db phase_deg"""
    if transient:
        # Synchronous, representative fixed duty at one audio instant (55%/45%).
        plus = "PULSE(0 24 100n 10n 10n 1.135833u 2.083333u)"
        minus = "PULSE(0 24 100n 10n 10n .927500u 2.083333u)"
        analysis = """tran 20n 1.2m 0 20n
let lp_a = i(l.xp.l1)
let ln_a = i(l.xn.l1)
let c_p_a = i(l.xp.lc1)
wrdata wave.dat v(differential) v(common) lp_a ln_a c_p_a"""
    return BTL.substitute(
        inductor=f"{inductance}u",
        load=resistance,
        load_ind=voice_inductance,
        plus=plus,
        minus=minus,
        shunts="\n".join(shunts),
        damping=damping,
        analysis=analysis,
    )


def scan_ac(case):
    cap, load, inductance, damp = case
    wave = run_spice(btl_netlist(*case))
    f, gain, phase = wave.T
    audio = (f >= 20) & (f <= 20_000)
    scan = (f >= 20_000) & (f <= 200_000)
    within_scan = np.flatnonzero(scan)
    peak = within_scan[np.argmax(gain[scan])]
    at = lambda value: np.interp(np.log(value), np.log(f), gain)
    row = {
        "cap_nf_per_leg": cap,
        "load": load,
        "inductance_uh_per_leg": inductance,
        "rc_fitted": damp,
        "db_1khz": at(1000),
        "db_20khz": at(20_000),
        "db_480khz": at(480_000),
        "audio_band_max_db": np.max(gain[audio]),
        "peak_20k_to_200k_hz": f[peak],
        "peak_20k_to_200k_db": gain[peak],
    }
    return case, row, (f, gain, phase)


def write_rows(filename, rows):
    with (RESULT / filename).open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                key: f"{value:.7g}" if isinstance(value, (float, np.floating)) else value
                for key, value in row.items()
            })


def finish(fig, name):
    fig.tight_layout()
    fig.savefig(RESULT / name, dpi=180)
    plt.close(fig)


def plot_ac(waves):
    fig, (ax, ph) = plt.subplots(2, 1, figsize=(9, 6.5), sharex=True)
    for cap, load in product(("470", "987"), ("8R", "open")):
        f, gain, phase = waves[cap, load, 10, True]
        style = "--" if load == "open" else "-"
        label = f"{cap} nF / {load}"
        ax.semilogx(f, gain, style, color=COLORS[cap], label=label)
        ph.semilogx(f, phase, style, color=COLORS[cap])
    ax.legend(loc="lower left", ncol=2)
    ax.set(title="R2.7 BTL LC response — L = 10 µH per leg, RC fitted", ylabel="Differential gain (dB)", ylim=(-60, 30))
    ph.set(xlabel="Frequency (Hz)", ylabel="Phase (deg)", xlim=(20, 1e6))
    for panel in (ax, ph):
        panel.axvline(20_000, color="0.65", ls=":")
        panel.axvline(480_000, color="0.65", ls=":")
        panel.grid(alpha=.25, which="both")
    finish(fig, "lc-response.png")


def pwm_results():
    fig, (ax, iax) = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
    rows = []
    for cap in ("470", "987"):
        wave = run_spice(btl_netlist(cap, "8R", 10, True, transient=True))
        time, differential, common, lp, ln, cap_a = wave.T
        if time[-1] < .00119:
            raise RuntimeError("Incomplete PWM simulation")
        period = 1 / 480_000
        times = np.linspace(time[-1] - 20 * period, time[-1], 4001)
        ripple = np.interp(times, time, differential)
        rms_cap = np.sqrt(np.mean(np.interp(times, time, cap_a) ** 2))
        rows.append({
            "cap_nf_per_leg": cap,
            "load": "8R",
            "differential_ripple_vpp": np.ptp(ripple),
            "common_mode_ripple_vpp": np.ptp(np.interp(times, time, common)),
            "inductor_peak_a": max(np.max(np.abs(np.interp(times, time, i))) for i in (lp, ln)),
            "first_470nf_cap_ripple_rms_a": rms_cap,
        })
        last = time > time[-1] - 5 * period
        axis = (time[last] - time[-1]) * 1e6
        ax.plot(axis, (differential[last] - ripple.mean()) * 1000, color=COLORS[cap], label=f"{cap} nF")
        iax.plot(axis, lp[last], color=COLORS[cap])
    ax.legend()
    ax.set(title="Fixed-duty ideal BD PWM, 480 kHz, 8 Ω, RC fitted", ylabel="Differential ripple (mV)")
    iax.set(xlabel="Time relative to end (µs)", ylabel="P-leg inductor current (A)")
    for panel in (ax, iax):
        panel.grid(alpha=.25)
    finish(fig, "lc-pwm.png")
    write_rows("lc-pwm.csv", rows)


def scan_power():
    cases = [
        ("cold_0p05ohm", ".05", "1940u", 0, 2, False),
        ("cold_nominal", ".20", "1940u", 0, 2, False),
        ("cold_0p50ohm_cap_plus20", ".50", "2328u", 0, 2, False),
        ("step_10w", ".20", "1940u", 10, 2, False),
        ("step_20w", ".20", "1940u", 20, 2, False),
        ("stress_72w_limit2a", ".20", "1940u", 72, 2, False),
        ("stress_72w_limit4a_reference", ".20", "1940u", 72, 4, False),
        ("input_off_at_10w", ".20", "1940u", 10, 2, True),
    ]
    ramp = 20.8e3 * 24 * 220e-9  # TI equation, nominal accumulated time
    rows, waves = [], {}
    for key, source, cap, power, limit, off in cases:
        supply_tail = "170m 24 171m 0 220m 0" if off else "220m 24"
        load_wave = f"0 0 139m 0 140m {power} 190m {power} 191m 0 220m 0"
        wave = run_spice(POWER.substitute(
            resistance=source, bulk=cap, limit=limit,
            ramp_finish=f"{.002+ramp:.8f}",
            supply_tail=supply_tail, load_wave=load_wave,
        ))
        time, src, entry, efuse_in, pvdd, current, dissipation, _ = wave.T
        if time[-1] < .2199:
            raise RuntimeError(f"Incomplete power simulation: {key}")
        cold = time < .13
        window = (time >= .140) & (time < (.1699 if off else .190))
        crossing = time[cold & (pvdd >= 21.6)]
        hit = time[window & (current >= .999 * limit)]
        fnreached = time[(time > .17) & (pvdd <= 18)] if off else []
        rows.append({
            "case": key, "rsource_ohm": source, "bulk_f": float(cap[:-1])*1e-6,
            "speaker_total_w": power, "limit_a": limit,
            "startup_peak_a": np.max(current[cold]),
            "startup_peak_efuse_w": np.max(dissipation[cold]),
            "startup_efuse_j": np.trapezoid(dissipation[cold], time[cold]),
            "time_to_90pct_ms": crossing[0]*1000 if len(crossing) else "",
            "step_min_pvdd_v": np.min(pvdd[window]),
            "step_peak_a": np.max(current[window]),
            "limit_first_ms": hit[0]*1000 if len(hit) else "",
            "pvdd_18v_after_source_off_ms": (fnreached[0]-.170)*1000 if len(fnreached) else "",
        })
        waves[key] = time, src, entry, efuse_in, pvdd, current, dissipation
    write_rows("power-summary.csv", rows)
    fig, axes = plt.subplots(2, 2, figsize=(10, 6.5), sharex="col")
    for key, label in (
        ("cold_0p05ohm", "0.05 Ω"),
        ("cold_nominal", "0.20 Ω"),
        ("cold_0p50ohm_cap_plus20", "0.50 Ω / bulk +20%"),
    ):
        time, src, entry, efuse_in, pvdd, current, loss = waves[key]
        axes[0, 0].plot(time*1000, pvdd, label=label)
        axes[1, 0].plot(time*1000, current)
    for key, label in (
        ("step_10w", "10 W"), ("step_20w", "20 W"),
        ("stress_72w_limit2a", "72 W / 2 A"),
        ("stress_72w_limit4a_reference", "72 W / 4 A ref."),
    ):
        time, src, entry, efuse_in, pvdd, current, loss = waves[key]
        axes[0, 1].plot(time*1000, pvdd, label=label)
        axes[1, 1].plot(time*1000, current)
    for column, title, extent in [(0, "24 V cold startup", (0, 130)), (1, "Load step (total speaker power)", (125, 217))]:
        axes[0, column].set(title=title, ylabel="PVDD (V)")
        axes[1, column].set(xlabel="Time (ms)", ylabel="Input current (A)", xlim=extent)
        axes[0, column].legend(fontsize=8)
        for panel in axes[:, column]:
            panel.grid(alpha=.25)
    finish(fig, "power-transient.png")


def main():
    if not NGSPICE:
        raise SystemExit("Install ngspice and make it available on PATH.")
    RESULT.mkdir(exist_ok=True)
    cases = list(product(CAPS, LOADS, (8, 10, 12), (False, True)))
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(scan_ac, cases))
    if any(wave[0][-1] < 9.9e6 for _, _, wave in results):
        raise RuntimeError("Incomplete frequency sweep")
    write_rows("lc-ac.csv", [row for _, row, _ in results])
    plot_ac({case: wave for case, _, wave in results})
    pwm_results()
    scan_power()
    print(f"Completed {len(results)} AC, 2 PWM, and 8 power cases in {RESULT}")


if __name__ == "__main__":
    main()
