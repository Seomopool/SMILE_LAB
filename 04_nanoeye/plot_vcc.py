"""plot_vcc.py [runs/vcc_sweep_*.csv] : supply current and mean pulse rate against VCC (default: newest sweep). Saves a PNG beside it."""
import csv, glob, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
path = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob("runs/vcc_sweep_*.csv"))[-1]
R = list(csv.DictReader(open(path)))
col = lambda rows, k: np.array([float(r[k]) for r in rows])
hz = lambda rows: np.array([np.mean([float(r[f"PD{i}_Hz"]) for i in range(1, 17)]) for r in rows])
up, dn = ([r for r in R if r["pass"] == p] for p in ("up", "down"))
INK, SUB, GRID, BLUE, ORANGE = "#191919", "#666666", "#e7e7e7", "#257de0", "#f47230"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 11, "text.color": INK, "axes.labelcolor": SUB, "xtick.color": SUB, "ytick.color": SUB})
fig, (a, b) = plt.subplots(2, 1, figsize=(9, 7.6), sharex=True, height_ratios=[2.4, 1])
for ax, f in ((a, lambda r: col(r, "vcc_A") * 1e6), (b, hz)):
    ax.plot(col(up, "vcc_V"), f(up), color=BLUE, lw=2, marker="o", ms=7, mec="white", mew=1.5, label="VCC going up", zorder=3)
    ax.plot(col(dn, "vcc_V"), f(dn), color=ORANGE, lw=0, marker="D", ms=6, mec="white", mew=1, label="VCC coming back down", zorder=4)
    ax.grid(axis="y", color=GRID, lw=1); ax.set_axisbelow(True); ax.tick_params(length=0); ax.set_ylim(0, 1.12 * f(R).max())
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#c2c2c2")
I = col(up, "vcc_A") * 1e6; V = col(up, "vcc_V"); S = col(up, "vcc_set")
for v in (0.7, 0.9, 1.2, 1.5):
    for k in np.flatnonzero(np.isclose(S, v)): a.annotate(f"{I[k]:.1f} µA", (V[k], I[k]), (-9, 9), textcoords="offset points", ha="right" if v > .9 else "center")
t = [k for k, r in enumerate(up) if r["limit_tripped"] == "1"]
if t:
    k = t[0]; a.annotate(f"{I[k]:.1f} µA average\nshort peaks hit the supply's\n105 µA limit: sweep stopped", (V[k], I[k]), (12, -22), textcoords="offset points", va="top", color=SUB, fontsize=10, backgroundcolor="white")
a.set_ylabel("Average VCC current (µA)"); b.set_ylabel("Mean pulse rate (Hz)"); b.set_xlabel("VCC (V)")
a.legend(frameon=False, loc="upper left"); b.set_xticks(np.arange(.7, 1.81, .1)); b.set_xlim(.66, 1.84)
a.set_title(f"NanoEye supply current against VCC\n", loc="left", fontweight="bold", fontsize=14)
a.text(0, 1.03, f"All 16 sensors facing the light, VTH {float(up[0]['vth_V'])*1e3:.0f} mV, whole-board current", transform=a.transAxes, color=SUB)
fig.tight_layout(); out = path[:-4] + ".png"; fig.savefig(out, dpi=150); print(out)
for r in up: print(r["vcc_set"], f"{float(r['vcc_V']):.4f} V {float(r['vcc_A'])*1e6:.2f} uA {float(r['vcc_V'])*float(r['vcc_A'])*1e6:.2f} uW", f"{hz([r])[0]:.1f} Hz")
