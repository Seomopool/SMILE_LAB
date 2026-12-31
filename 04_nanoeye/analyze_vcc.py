"""Offline checks for the 29 Dec 2026 NanoEye sweeps. Run with Python, NumPy and Matplotlib."""
import argparse
import csv
from pathlib import Path

import numpy as np

from giga import rises

ROOT = Path(__file__).resolve().parent
RUNS = ROOT / "runs"
OUT = ROOT / "analysis"
SWEEP = "vcc_sweep_20261229_143305"
LIT = "vcc_down_20261229_143624"
COVERED = "vcc_down_20261229_144141_covered"
PIXELS = range(1, 17)


def rows(path):
    with path.open(newline="") as f:
        yield from csv.DictReader(f)


def divider_error_nA(vcc, vth, ith):
    expected = vth / 2.2e6 - (vcc - vth) / 7.5e6
    return (ith - expected) * 1e9


def check_supplies():
    all_rows = [r for name in (SWEEP, LIT, COVERED) for r in rows(RUNS / f"{name}.csv")]
    v, t, i = np.array([[float(r[k]) for k in ("vcc_V", "vth_V", "vth_A")] for r in all_rows]).T
    print(f"{len(t)} sweep steps, VTH {t.min()*1e3:.4f}–{t.max()*1e3:.4f} mV, "
          f"max divider residual {abs(divider_error_nA(v, t, i)).max():.3f} nA")
    currents = {"up": {}, "down": {}}
    for r in all_rows:
        if int(r["limit_tripped"]):
            print("Compliance flag:", r.get("pass"), r["vcc_set"], "V")
        elif "pass" in r:
            currents[r["pass"]][float(r["vcc_set"])] = float(r["vcc_A"])
    errors = [abs(i / currents["up"][v] - 1) for v, i in currents["down"].items()]
    print(f"{len(errors)} unflagged pairs, max current difference relative to ascent {max(errors):.2%}")


def descent(name):
    """Check every window, retaining the original step for each setpoint."""
    result = {}
    with np.load(RUNS / f"{name}.npz") as traces:
        for r in rows(RUNS / f"{name}.csv"):
            v, sec = float(r["vcc_set"]), float(r["seconds"])
            repeat = v in result
            x = traces["last_long" if repeat else f"{v:.3f}"]
            if x.shape != (round(sec * 2000), 16):
                raise ValueError(f"{name} {v} V: unexpected sampling rate or channel count")
            hz = np.array([len(rises(y, v)) / sec for y in x.T])
            saved = [float(r[f"PD{k}_Hz"]) for k in PIXELS]
            if not np.allclose(hz, saved, rtol=0, atol=1e-8):
                raise ValueError(f"{name} {v} V: edge counts differ from log")
            if repeat:
                continue
            # Discard runs already high at the start or still high at the end.
            high = x >= v / 2
            lengths = []
            for y in high.T:
                edges = np.flatnonzero(y[1:] != y[:-1])
                lengths.extend(np.diff(edges)[int(y[0])::2])
            rail, ua = float(r["vcc_V"]), float(r["vcc_A"]) * 1e6
            ref = float(r["vth_V"])
            result[v] = dict(V=rail, uA=ua, uW=rail * ua, Hz=hz,
                             active=int((hz > 0).sum()), duty_pct=100 * high.mean(),
                             width_ms=np.mean(lengths) * 0.5 if lengths else None,
                             held_high=" ".join(map(str, np.flatnonzero(high.all(axis=0)) + 1)),
                             VTH_mV=ref * 1e3, VTH_nW=ref * float(r["vth_A"]) * 1e9,
                             trip=int(r["limit_tripped"]))
    return result


def compare(lit, covered):
    for v in sorted(lit.keys() | covered.keys()):
        row = {"set_V": v}
        for prefix, sweep in (("lit", lit), ("covered", covered)):
            if v in sweep:
                for key, value in sweep[v].items():
                    if key == "Hz":
                        row[prefix + "_mean_Hz"] = value.mean()
                    else:
                        row[prefix + "_" + key] = value
        if v in lit:
            change = 100 * (lit[v]["Hz"] / lit[1.2]["Hz"] - 1)
            row.update(lit_min_change_pct=change.min(), lit_max_change_pct=change.max())
        if v in lit and v in covered:
            a, b = lit[v], covered[v]
            df = (a["Hz"] - b["Hz"]).sum()
            if df > 0 and a["active"] == b["active"] == 16 and not (a["trip"] or b["trip"]):
                row["incremental_nC"] = 1000 * (a["uA"] - b["uA"]) / df
                row["incremental_nJ"] = 1000 * (a["uW"] - b["uW"]) / df
        yield {k: round(float(z), 7) if isinstance(z, (float, np.floating)) else z
               for k, z in row.items()}


def live_check():
    """Use live measurements separately from the paired illumination experiment."""
    points = {0.9: [], 1.2: []}
    stuck = []
    for path in sorted(RUNS.glob("live_20261229_*.csv")):
        for r in rows(path):
            v = float(r["vcc_set"])
            if v not in points or r["vth_set"] != "0.035" or not r["vcc_meas_A"] or not r["vth_meas_V"]:
                continue
            rail, ref = float(r["vcc_meas_V"]), float(r["vth_meas_V"])
            if abs(rail - v) >= .01 or abs(ref - .035) >= .001:
                continue
            if "stuck_high" in r["flags"]:
                stuck.append((r["time"], divider_error_nA(rail, ref, float(r["vth_meas_A"]))))
            if not r["flags"]:
                rate = sum(float(r[f"PD{k}_edges"]) for k in PIXELS) / float(r["seconds"])
                points[v].append((rate, float(r["vcc_meas_A"]) * 1e6))
    if stuck:
        print(f"{len(stuck)} stuck-high windows, {stuck[0][0]} to {stuck[-1][0]}, "
              f"{sum(abs(e)>5 for _, e in stuck)} with |VTH current residual| > 5 nA")
    for v, data in points.items():
        x, y = np.array(data).T
        slope, base = np.polyfit(x, y, 1)
        print(f"{v:.1f} V, n={len(x)}, intercept {base:.3f} µA, {1000*slope:.3f} nC/event, "
              f"R²={np.corrcoef(x, y)[0, 1]**2:.4f}")
        yield v, x, y, slope, base


def plot(lit, covered, paired, fits):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, note, blue, amber, green = "#142637", "#495e70", "#1b61ad", "#ba4a10", "#007766"
    plt.rcParams.update({"font.size": 10, "text.color": ink, "axes.labelcolor": note,
                         "xtick.color": note, "ytick.color": note, "axes.edgecolor": "#aabbc9"})
    fig, ((a, b), (c, d)) = plt.subplots(2, 2, figsize=(12, 8.6))
    fig.subplots_adjust(left=.085, right=.97, top=.835, bottom=.135, wspace=.23, hspace=.52)
    fig.text(.045, .944, "NanoEye 4×4    /    Why power rises with VCC", weight="bold", size=20)
    fig.text(.045, .903, "29 Dec 2026    •    VTH held at 35 mV    •    16 outputs    •    Supply readings cover the VCC rail only", color=note, size=11)
    for ax, title in zip((a, b, c, d), ("Higher VCC increases charge per event",
                                       "Energy rises faster than VCC²",
                                       "Low voltage stretches the output pulse",
                                       "Pixel responses diverge at low voltage")):
        ax.set_title(title, loc="left", pad=12, fontsize=12, fontweight="bold")
        ax.spines[["top", "left", "right"]].set_visible(False)
        ax.tick_params(length=0, pad=6)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#dce5eb")
        ax.set_xlabel("VCC setpoint (V)", labelpad=6)

    for (v, x, y, slope, base), color in zip(fits, (blue, amber)):
        a.scatter(x, y, s=6, color=color, alpha=.15, linewidths=0)
        t = np.array([0, x.max()])
        a.plot(t, t * slope + base, color=color, lw=2, label=f"{v:.1f} V    {slope*1000:.2f} nC/event")
    a.set(xlim=(-35, 2450), ylim=(0, 24), xlabel="Total event rate across 16 pixels (s⁻¹)", ylabel="VCC current (µA)")
    a.legend(loc="upper left", frameon=False)

    vs, energy = np.array([(r["set_V"], r["incremental_nJ"]) for r in paired
                           if r["set_V"] >= .7 and "incremental_nJ" in r]).T
    b.plot(vs, energy, "o-", color=green, lw=2.5, ms=5, label="Lit minus covered")
    b.plot(vs, energy[vs == .9][0] * (vs / .9)**2, "--", color=note, label="Fixed C, matched at 0.9 V")
    b.set(yscale="log", ylim=(.2, 95), xlim=(.67, 1.64), ylabel="Incremental energy (nJ/event)")
    b.set_yticks([.3, 1, 3, 10, 30], ["0.3", "1", "3", "10", "30"])
    b.minorticks_off()
    b.legend(loc="upper left", frameon=False)
    for v in (.9, 1.2, 1.5):
        value = energy[vs == v][0]
        b.annotate(f"{value:.2f}", (v, value), (-5, 8), textcoords="offset points", ha="right", color=green)

    for s, color, tag in ((lit, amber, "Lit"), (covered, blue, "Covered")):
        v, w = np.array([(v, r["width_ms"]) for v, r in sorted(s.items()) if r["active"] == 16]).T
        c.plot(v, w, "o-", lw=2, ms=4, color=color, label=tag)
    c.set(xlim=(.44, 1.63), ylim=(1.4, 5.8), ylabel="Mean OUT high time (ms)")
    c.legend(frameon=False)
    v = np.array(sorted(k for k, r in lit.items() if r["active"] == 16 and k <= 1.2))
    diff = 100 * (np.array([lit[k]["Hz"] for k in v]) / lit[1.2]["Hz"] - 1)
    lines = d.plot(v, diff, color=blue, alpha=.40, lw=1.35)
    mean, = d.plot(v, diff.mean(axis=1), color=ink, lw=2.4)
    d.set(xlim=(.45, 1.22), ylim=(-48, 16), ylabel="Lit rate change from 1.2 V (%)")
    d.legend([lines[0], mean], ["Each pixel", "Mean change"], frameon=False, loc="lower right")
    for ax in (c, d):
        ax.axvline(.9, color=note, lw=1, ls=":", zorder=0)
    fig.text(.045, .05, "Dotted lines mark the comparator’s 0.9 V minimum. Sweep plots show only points where all 16 pixels fired.", color=note)
    fig.savefig(OUT / "vcc_20261229.png", dpi=165)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-plot", action="store_true", help="Check logs and write CSV using NumPy alone")
    args = parser.parse_args()
    check_supplies()
    lit, covered = descent(LIT), descent(COVERED)
    paired = list(compare(lit, covered))
    fits = list(live_check())
    OUT.mkdir(exist_ok=True)
    with (OUT / "vcc_20261229.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in reversed(paired) for k in r)),
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(paired)
    if not args.no_plot:
        plot(lit, covered, paired, fits)
