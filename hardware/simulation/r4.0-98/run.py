# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=2.2,<3", "matplotlib>=3.10,<4", "shapely>=2.0,<3"]
# ///
"""Fornaxxshriker 98 mm, nominal passive BTL output only. Run with uv and ngspice."""

import csv
import hashlib
import itertools
import json
import math
import subprocess
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from shapely import LineString, Point, unary_union

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
(BOARD,) = (HERE.parents[1] / "reviews" / "r4.0-98").rglob("*.epcb2")
FSW = 480000
LOAD = 8
VBUS = 24
TARGET = 10


def export(name, header, data):
    with (OUT / name).open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header.split())
        for row in data:
            w.writerow([x if isinstance(x, str) else f"{x:.10g}" for x in row])


def xy(x, y):
    return (round(0.0254 * x, 3), round(98 + 0.0254 * y, 3))


def read_board():
    attrs, refs, shapes, pins, lines = (
        defaultdict(dict),
        {},
        {},
        {},
        defaultdict(list),
    )
    parts = {}
    outline = False
    for line in BOARD.read_text().splitlines():
        a, _, b = line.partition("||")
        if not (b := b.removesuffix("|")):
            continue
        h, d = json.loads(a), json.loads(b)
        kind, key = h["type"], h.get("id")
        if kind == "DOCHEAD":
            doc, uid = d["docType"], d["uuid"]
        if doc == "FOOTPRINT" and kind == "PAD":
            shapes[uid, str(d["num"])] = complex(d["centerX"], d["centerY"])
        if doc == "DEVICE" and kind == "META":
            parts[uid] = d["title"]
        if doc != "PCB":
            continue
        if kind == "POLY" and d["layerId"] == 11:
            outline = all(abs(axis * 0.0254 - 98) < 1e-5 for axis in d["path"][3:5])
        if kind == "COMPONENT":
            refs[key] = d
        elif kind == "ATTR":
            attrs[d["parentId"]][d["key"]] = d["value"]
        elif kind == "PAD_NET":
            _, cid, num, _ = json.loads(key)
            pins[cid, int(num)] = d["padNet"]
        elif kind == "LINE":
            lines[d["netName"]].append(
                (
                    d["layerId"],
                    xy(d["startX"], d["startY"]),
                    xy(d["endX"], d["endY"]),
                    round(0.0254 * d["width"], 4),
                )
            )
    assert outline
    pads, names = {}, {}
    for (cid, num), net in pins.items():
        comp, spec = refs[cid], attrs[cid]
        r = spec["Designator"]
        names[r] = parts[spec["Device"]]
        pt = complex(comp["x"], comp["y"]) + shapes[spec["Footprint"], str(num)] * (
            1j ** round(comp["angle"] / 90)
        )
        pads[r, num] = (net, xy(pt.real, pt.imag))
    return pads, names, lines


def sections(raw, terminals):
    """Split at T junctions, take the wider trace on retraced intervals."""
    pieces = [(LineString((a, b)), w) for _, a, b, w in raw]
    union = unary_union([line for line, _ in pieces])
    graph = defaultdict(dict)
    for s in getattr(union, "geoms", [union]):
        for a, b in zip(s.coords, list(s.coords)[1:]):
            midpoint = Point(np.mean([a, b], axis=0))
            width = max(w for l, w in pieces if l.distance(midpoint) < 1e-6)
            graph[a][b] = graph[b][a] = width
    assert set(terminals) <= set(graph)
    nodes = dict(terminals)
    for pt, neighbours in graph.items():
        if len(neighbours) != 2 and pt not in nodes:
            nodes[pt] = "tee" + str(len(nodes))
    seen = set()
    for orig, tag in nodes.items():
        for p in graph[orig]:
            if (orig, p) in seen:
                continue
            a, b = orig, p
            length = squares = 0.0
            while True:
                seen.update([(a, b), (b, a)])
                span = math.dist(a, b)
                length += span
                squares += span / graph[a][b]
                if b in nodes:
                    break
                a, b = b, next(q for q in graph[b] if q != a)
            yield tag, nodes[b], length, squares * 1.724e-5 / 0.035
    assert len(seen) == sum(map(len, graph.values()))


def extract():
    pads, names, tracks = read_board()
    traces, pairs = defaultdict(list), {}
    for idx, side in enumerate("LR", 1):
        for j, pol in enumerate("PN", 1):
            L, D = f"L{idx}{j}", f"D{idx}{j}"
            C, Z, R = f"C{idx}{j + 2}", f"C{idx}{j + 4}", f"R{idx}{j + 6}"
            assert names[L] == "PD17A-103KL" and names[C] == "C322E474J60C000"
            assert names[Z] == "MMKP82 104F630" and names[R].startswith("10 Ω")
            sw, sp, rc = (
                side + "_SW_" + pol,
                side + "_SPK_" + pol,
                side + "_RC" + str(j),
            )
            for ref in [D, C, Z]:
                assert pads[ref, 2][0] == "GND"

            def point(ref, pin, net):
                name, pt = pads[ref, pin]
                assert name == net, (ref, pin, net, name)
                return pt

            for pin in [33, 34, 35, 36, 42] if j == 1 else [19, 25, 26, 27, 28]:
                point(f"U{idx}", pin, sw)
            # Ideal source at the beginning of the merged 1.65 mm switch trace.
            power = [e for e in tracks[sw] if e[0] == 1 and e[3] >= 1.5]
            (trunk,) = [e for e in power if e[3] == 1.65]
            assert trunk[2] == point(D, 1, sw)
            for net, edges, ends in [
                (sw, power, {trunk[1]: "sw", point(L, 1, sw): "in"}),
                (
                    sp,
                    tracks[sp],
                    {
                        point(L, 2, sp): "post",
                        point(C, 1, sp): "cap",
                        point(R, 1, sp): "tap",
                        point(f"J{idx + 6}", j, sp): "out",
                    },
                ),
                (rc, tracks[rc], {point(R, 2, rc): "rc", point(Z, 1, rc): "damp"}),
            ]:
                for a, b, mm, res in sections(edges, ends):
                    traces[side].append((pol, net, a + pol, b + pol, mm, res))
            segs = [(a, b) for layer, a, b, w in tracks[sp] if layer == 2]
            start = point(L, 2, sp)
            path = [start]
            while segs:
                (segment,) = [e for e in segs if path[-1] in e]
                segs.remove(segment)
                path.append(next(v for v in segment if v != path[-1]))
            assert path[-1] == point(f"J{idx + 6}", j, sp)
            pairs[side, pol] = path
    return traces, pairs


def source(sign, tone):
    if not tone:
        return f"DC 0 AC 0.5 {0 if sign == 1 else 180}"
    result = ["PWL(0 0"]
    for n in range(round(0.002 * FSW)):
        t = (n + 0.5) / FSW
        sine = np.sin(2 * np.pi * tone * t) * min(1, t / 0.0005)
        duty = 0.5 + sign * math.sqrt(2 * LOAD * TARGET) * sine / (2 * VBUS)
        a, b = t - duty / (2 * FSW), t + duty / (2 * FSW)
        result.append(
            f"+ {a - 5e-9:.13g} 0 {a + 5e-9:.13g} {VBUS} {b - 5e-9:.13g} {VBUS} {b + 5e-9:.13g} 0"
        )
    return "\n".join(result) + ")"


def deck(rows, side, tone=0):
    lines = [f"R4.0 98 mm {side}, 470 nF, 8 ohms BTL, tone={tone} Hz"]
    for k, (_, _, a, b, mm, res) in enumerate(rows):
        lines.extend([f"Rt{k} {a} m{k} {res:.12g}", f"Lt{k} m{k} {b} {mm * 0.5:.12g}n"])
    for p, sign in zip("PN", [1, -1]):
        lines.extend(
            [
                f"V{p} sw{p} 0 " + source(sign, tone),
                f"L{p} in{p} dc{p} 10u",
                f"Rdc{p} dc{p} post{p} 10.3m",
                f"Lc{p} cap{p} esr{p} 20n",
                f"Rc{p} esr{p} c{p} 10m",
                f"C{p} c{p} 0 470n",
                f"Rd{p} tap{p} rc{p} 10",
                f"Ld{p} damp{p} z{p} 12n",
                f"Res{p} z{p} d{p} 30m",
                f"Cd{p} d{p} 0 100n",
            ]
        )
    lines += [
        f"Rload outP outN {LOAD}",
        ".control",
        "set wr_singlescale",
        "set wr_vecnames",
        "set numdgt=13",
    ]
    if tone:
        lines += [
            "tran 10n 2m 1m 5n",
            "let diff=v(outP,outN)",
            "wrdata wave.dat diff i(LP) i(LN) i(LdP) i(LdN)",
        ]
    else:
        lines += [
            "ac dec 1000 20 2Meg",
            "let h=v(outP,outN)",
            "let gain=db(h)",
            "let phase=180/pi*cph(h)",
            "wrdata wave.dat gain phase",
        ]
    return "\n".join(lines + ["quit", ".endc", ".end", ""])


def spice(text):
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / "test.cir").write_text(text)
        s = subprocess.run(
            ["ngspice", "-b", "test.cir"],
            cwd=path,
            capture_output=True,
            check=False,
            text=True,
            timeout=100,
        )
        if s.returncode or not (path / "wave.dat").exists() or "Error:" in s.stderr:
            raise RuntimeError((s.stderr + s.stdout)[:900])
        a = np.loadtxt(path / "wave.dat", skiprows=1)
        assert np.isfinite(a).all()
        return a.T


def pwm(side, rows, tone):
    t, *signals = spice(deck(rows, side, tone))
    assert t[0] <= 0.0010001 and t[-1] >= 0.00199999
    times = np.linspace(0.001, 0.002, 200000, endpoint=False)
    v, ip, inn, dp, dn = [np.interp(times, t, s) for s in signals]
    fft = np.fft.rfft(v) / len(v)
    rms = np.sqrt(2) * abs(fft[tone // 1000])
    hf = np.sqrt(2 * np.sum(np.abs(fft[100:-1]) ** 2) + abs(fft[-1]) ** 2)
    return (
        side,
        tone,
        rms,
        rms * rms / LOAD,
        hf * 1000,
        np.max(np.abs([ip, inn])),
        10 * np.mean(dp * dp) * 1000,
        10 * np.mean(dn * dn) * 1000,
    )


def simulate():
    from concurrent.futures import ThreadPoolExecutor

    OUT.mkdir(exist_ok=True)
    (OUT / "source.sha256").write_text(
        hashlib.sha256(BOARD.read_bytes()).hexdigest() + "  " + BOARD.name + "\n"
    )
    traces, pairs = extract()
    export(
        "copper.csv",
        "side leg net start end mm mOhm",
        [(s, p, n, a, b, m, r * 1e3) for s in "LR" for p, n, a, b, m, r in traces[s]],
    )
    ac = {}
    for s in "LR":
        circuit = deck(traces[s], s)
        (OUT / f"BTL-{s}.cir").write_text(circuit)
        f, g, h = spice(circuit)
        assert len(f) == 5001 and np.all(np.diff(f) > 0)
        ac[s] = g, h
    export("sweep.csv", "Hz L_dB L_deg R_dB R_deg", zip(f, *ac["L"], *ac["R"]))
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [
            pool.submit(pwm, s, traces[s], tone) for s in "LR" for tone in (1000, 20000)
        ]
        export(
            "pwm.csv",
            "side tone_Hz Vrms fundamental_W HF_mVrms peak_coil_A RdP_mW RdN_mW",
            [j.result() for j in jobs],
        )
    return pairs


def fields(pairs, pwm_values):
    """Biot-Savart sum for just the J7/J8 feed traces (the rest of the loop is excluded)."""
    # Top-view coordinates. Plane 5 mm below bottom copper, in millimetres.
    x, y = np.meshgrid(np.arange(0, 98.001, 0.25), np.arange(0, 98.001, 0.25))
    obs = np.dstack([x, y, np.full_like(x, -5.0)])
    maps = {}
    summary = []
    for s in "LR":
        irms = pwm_values[s, 1000] / LOAD
        B = np.zeros_like(obs)
        for pol, sign in [("P", 1), ("N", -1)]:
            path = pairs[s, pol]
            for start, end in itertools.pairwise(path):
                a, b = np.array([*start, 0.0]), np.array([*end, 0.0])
                u = (b - a) / np.linalg.norm(b - a)
                r = obs - a
                t = r @ u
                perp = r - t[..., None] * u
                rho2 = np.sum(perp**2, axis=2)
                end_t = t - np.linalg.norm(b - a)
                geom = (
                    t / np.hypot(t, np.sqrt(rho2))
                    - end_t / np.hypot(end_t, np.sqrt(rho2))
                ) / rho2
                # mu0/(4*pi) * 1e3 (per mm to per m) * 1e6 (T to uT)
                B += 100 * irms * sign * np.cross(u, perp) * geom[..., None]
        norm = np.linalg.norm(B, axis=2)
        maps[s] = norm
        idx = np.unravel_index(norm.argmax(), norm.shape)
        summary.append((s, irms, x[idx], y[idx], norm[idx]))
    export("field.csv", "side Iload_Arms x_mm y_mm trace_only_uTrms_at_5mm", summary)
    fig, axs = plt.subplots(1, 2, figsize=(10.4, 5.55))
    fig.subplots_adjust(left=0.065, right=0.89, bottom=0.16, top=0.80, wspace=0.19)
    for ax, (side, current, x0, y0, peak) in zip(axs, summary):
        image = ax.pcolormesh(
            x,
            y,
            maps[side],
            cmap="magma",
            shading="nearest",
            vmin=0,
            vmax=max(m.max() for m in maps.values()),
        )
        for p in "PN":
            pts = np.array(pairs[side, p])
            ax.plot(*pts.T, lw=1, color="white", alpha=0.75)
            ax.scatter(*pts[[0, -1]].T, s=13, fc="white", ec="#071624", lw=0.4)
        ax.set(
            xlim=(0, 98),
            ylim=(0, 98),
            aspect="equal",
            xlabel="x  (mm)",
            xticks=[0, 25, 50, 75, 98],
            yticks=[0, 25, 50, 75, 98],
        )
        ax.set_title(
            f"{side}   /   {current:.3f} A RMS     ·     max {peak:.1f} µT",
            loc="left",
            fontsize=11,
        )
    axs[0].set_ylabel("y  (mm)")
    fig.colorbar(image, cax=fig.add_axes([0.91, 0.18, 0.015, 0.61]), label="µT RMS")
    fig.suptitle(
        "Magnetic field contribution of the speaker feed traces",
        x=0.064,
        y=0.972,
        ha="left",
        fontsize=16,
        weight="bold",
    )
    fig.text(
        0.065,
        0.897,
        "1 kHz   /   5 mm below bottom copper   /   top view   /   one channel at a time",
        fontsize=10,
    )
    fig.text(
        0.065,
        0.038,
        "Only the highlighted traces are modeled. No coils, planes, external leads, supply loops or switching spectrum.",
        fontsize=9,
    )
    fig.savefig(OUT / "field.png", dpi=175)
    plt.close(fig)


def charts():
    values = np.loadtxt(OUT / "sweep.csv", delimiter=",", skiprows=1).T
    f = values[0]
    audio = f <= 20000
    results = []
    fig, axes = plt.subplots(2, 1, figsize=(10.2, 7.7))
    fig.subplots_adjust(left=0.11, right=0.955, bottom=0.113, top=0.805, hspace=0.58)
    fig.suptitle(
        "Fornaxxshriker    /    98 mm    ·    BTL output filter",
        x=0.11,
        y=0.965,
        ha="left",
        fontsize=17,
        weight="bold",
        color="#13334a",
    )
    fig.text(
        0.11,
        0.888,
        "10 µH + 470 nF per leg     /     10 Ω + 100 nF series damping     /     8 Ω resistive load",
        fontsize=11,
    )
    for ax in axes:
        ax.set_xscale("log")
        ax.tick_params(axis="x", which="minor", labelbottom=False)
        ax.set_facecolor("#f6f9fb")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(color="#d4dfe5", lw=0.7)
        ax.set_ylabel("Gain  (dB)")
    left, right = values[1], values[3]
    for j, (side, color) in enumerate([("L", "#006b76"), ("R", "#d55822")]):
        g, phase = values[1 + j * 2 : 3 + j * 2]

        def gain(freq, curve=g):
            return np.interp(np.log(freq), np.log(f), curve)

        peak = g.argmax()
        k = np.where(g < gain(1000) - 3)[0][0]
        fc = np.exp(np.interp(gain(1000) - 3, g[[k, k - 1]], np.log(f[[k, k - 1]])))
        results.append(
            [
                side,
                *map(gain, [20, 1000, 5000, 10000, 15000, 20000]),
                gain(20000) - gain(1000),
                f[peak],
                g[peak],
                fc,
                gain(FSW),
                np.interp(20000, f, phase),
            ]
        )
        for ax in axes:
            ax.plot(
                f,
                g,
                color=color,
                lw=2.7 if not j else 1.7,
                ls="-" if not j else "--",
                label=side,
            )
    export(
        "response.csv",
        "side dB20Hz dB1k dB5k dB10k dB15k dB20k relative_20k_1k_dB peak_Hz peak_dB rel1k_minus3dB_Hz gain480k_dB phase20k_deg",
        results,
    )
    a, b = axes
    a.set_title(
        "Audio band    /    absolute voltage gain", loc="left", fontsize=12, pad=12
    )
    a.set(ylim=(-0.10, 0.35), xlim=(20, 20000))
    a.set_xticks(
        [20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000],
        ["20", "50", "100", "200", "500", "1k", "2k", "5k", "10k", "20k"],
    )
    a.legend(loc="upper left", ncol=2, frameon=False)
    a.text(
        0.028,
        0.62,
        f"Max channel spread ≈ {np.max(abs(left[audio] - right[audio])):.4f} dB",
        transform=a.transAxes,
    )
    a.text(
        0.53,
        0.79,
        f"20 kHz vs 1 kHz     +{results[0][7]:.3f} dB  (L)",
        transform=a.transAxes,
    )
    b.set_title(
        "Beyond the audio band    /    differential sweep",
        loc="left",
        fontsize=12,
        pad=12,
    )
    b.set(xlim=(20000, 1e6), ylim=(-54, 6), xlabel="Frequency  (Hz)")
    b.set_xticks(
        [2e4, 4e4, 8e4, 1e5, 2e5, 4.8e5, 1e6],
        ["20k", "40k", "80k", "100k", "200k", "480k", "1M"],
    )
    peak, level, knee, carrier = results[0][8:12]
    for hz, label, offset in [
        (peak, f"{peak / 1000:.1f} kHz   /   {level:+.2f} dB", (-95, -44)),
        (knee, f"−3 dB near {knee / 1000:.0f} kHz", (19, 11)),
        (FSW, f"{FSW / 1000:.0f} kHz   /   {carrier:.1f} dB", (-165, -9)),
    ]:
        mag = np.interp(np.log(hz), np.log(f), left)
        b.scatter(hz, mag, s=18, color="#14374b", zorder=3)
        b.annotate(
            label,
            (hz, mag),
            xytext=offset,
            textcoords="offset points",
            arrowprops={"arrowstyle": "-", "color": "#607483"},
            fontsize=10,
        )
    fig.text(
        0.11,
        0.022,
        "ngspice   ·   1 V differential stimulus at the merged switch traces   ·   no amplifier feedback or acoustic model",
        fontsize=9,
    )
    fig.savefig(OUT / "response.png", dpi=175)
    plt.close(fig)
    with (OUT / "pwm.csv").open() as handle:
        return {
            (r["side"], int(r["tone_Hz"])): float(r["Vrms"])
            for r in csv.DictReader(handle)
        }


if __name__ == "__main__":
    paths = simulate()
    fields(paths, charts())
