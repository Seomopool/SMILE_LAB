"""plot_vcc_down.py [runs/vcc_down_*.csv] : current and per-sensor pulse rate from the falling-VCC sweep (default: newest)."""
import csv, glob, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
path = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob("runs/vcc_down_*.csv"))[-1]
R = [r for r in csv.DictReader(open(path)) if float(r["seconds"]) < 5]          # the long confirmation repeats the last VCC
V, I = (np.array([float(r[k]) for r in R]) for k in ("vcc_set", "vcc_A")); I = I * 1e6
H = np.array([[float(r[f"PD{i}_Hz"]) for i in range(1, 17)] for r in R]); n = (H > 0).sum(1)
INK, SUB, GRID, BLUE = "#191919", "#666666", "#e7e7e7", "#257de0"
plt.rcParams.update({"font.size": 11, "text.color": INK, "axes.labelcolor": SUB, "xtick.color": SUB, "ytick.color": SUB})
fig, (a, b) = plt.subplots(2, 1, figsize=(9, 8), sharex=True)
last, dead = V[n == 16].min(), V[n == 0].max()
for ax in (a, b):
    ax.axvspan(.34, dead, color="#efefef", lw=0, zorder=0); ax.axvline(last, color=SUB, lw=1.5, ls=(0, (6, 4)), zorder=1)
    ax.grid(axis="y", color=GRID, lw=1); ax.set_axisbelow(True); ax.tick_params(length=0, which="both")
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#c2c2c2")
a.plot(V, I, color=BLUE, lw=2, marker="o", ms=7, mec="white", mew=1.5, zorder=3); a.set_yscale("log"); a.set_ylim(.1, 150)
a.set_yticks([.1, 1, 10, 100], ["0.1", "1", "10", "100"]); a.set_ylabel("Average current (µA, log scale)")
for v in (1.6, 1.2, .9, .7, .5):
    k = int(np.argmin(abs(V - v))); a.annotate(f"{I[k]:.1f} µA", (V[k], I[k]), (0, -19), textcoords="offset points", ha="left")
a.text(last + .012, 85, f"{last:.3f} V: lowest with all 16 pulsing", color=SUB, va="center")
a.text(.345, 25, "no\npulses", color=SUB)
b.plot(V, H, color=BLUE, lw=1, alpha=.35, zorder=2); b.plot(V, np.median(H, 1), color=INK, lw=2, zorder=3)
b.plot([], [], color=BLUE, lw=1, alpha=.5, label="each of the 16 sensors"); b.plot([], [], color=INK, lw=2, label="median")
b.legend(frameon=False, loc="lower right"); b.set_ylim(0, 175); b.set_ylabel("Pulse rate (Hz)"); b.set_xlabel("VCC (V)")
b.set_xlim(.34, 1.64); b.set_xticks(np.arange(.4, 1.61, .1))
a.set_title("Lowering VCC until the sensors stop\n", loc="left", fontweight="bold", fontsize=14)
a.text(0, 1.03, f"All 16 sensors facing the light, VTH {float(R[0]['vth_V'])*1e3:.0f} mV, whole-board current", transform=a.transAxes, color=SUB)
fig.tight_layout(); out = path[:-4] + ".png"; fig.savefig(out, dpi=150); print(out)
ref = H[np.argmin(abs(V - 1.2))]
for v, i, h, k in zip(V, I, H, n):
    d = 100 * (h / ref - 1); print(f"{v:.3f} V {i:.3f} uA {v*i:.3f} uW on={k} mean {h.mean():.1f} Hz, change from 1.2 V: {d.min():+.0f}..{d.max():+.0f} %, energy/pulse {v*i/h.sum()*1e3 if h.sum() else 0:.2f} nJ")
