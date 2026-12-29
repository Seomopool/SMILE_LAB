"""plot_light_dark.py LIT.csv COVERED.csv : compare two sweep_vcc_down.py runs. Saves <COVERED>_vs_lit.png."""
import csv, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
def load(p):
    R = list(csv.DictReader(open(p))); seen, out = set(), []
    for r in R:                                             # skip the long repeat of the last VCC
        if r["vcc_set"] not in seen: seen.add(r["vcc_set"]); out.append(r)
    return (np.array([float(r["vcc_set"]) for r in out]), np.array([float(r["vcc_A"]) for r in out]) * 1e6,
            np.array([[float(r[f"PD{i}_Hz"]) for i in range(1, 17)] for r in out]), float(R[0]["vth_V"]))
lit, cov = load(sys.argv[1]), load(sys.argv[2])
INK, SUB, GRID = "#191919", "#666666", "#e7e7e7"
plt.rcParams.update({"font.size": 11, "text.color": INK, "axes.labelcolor": SUB, "xtick.color": SUB, "ytick.color": SUB})
fig, (a, b) = plt.subplots(2, 1, figsize=(9, 8), sharex=True)
for (V, I, H, _), c, name in ((lit, "#f47230", "facing the light"), (cov, "#257de0", "covered")):
    k = dict(color=c, lw=2, marker="o", ms=7, mec="white", mew=1.5, label=name, zorder=3)
    a.plot(V, I, **k); m = H.mean(1); on = m > 0; b.plot(V[on], m[on], **k)
    for v in (1.6, 1.2, .9, .5):
        j = int(np.argmin(abs(V - v)))
        a.annotate(f"{I[j]:.1f} µA", (V[j], I[j]), (0, 9 if c == "#f47230" else -19), textcoords="offset points", ha="right" if c == "#f47230" else "left")
        if v in (1.2, .5): b.annotate(f"{m[j]:.0f} Hz", (V[j], m[j]), (0, 10) if v > 1 or m[j] > 50 else (9, 2), textcoords="offset points", ha="center" if v > 1 or m[j] > 50 else "left")
for ax, lim, t in ((a, (.1, 200), (.1, 1, 10, 100)), (b, (1, 300), (1, 10, 100))):
    ax.set_yscale("log"); ax.set_ylim(*lim); ax.set_yticks(t, [f"{x:g}" for x in t]); ax.grid(axis="y", color=GRID, lw=1); ax.set_axisbelow(True); ax.tick_params(length=0, which="both")
    for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#c2c2c2")
a.set_ylabel("Average current (µA, log scale)"); b.set_ylabel("Mean pulse rate (Hz, log scale)"); b.set_xlabel("VCC (V)")
b.set_xlim(.33, 1.66); b.set_xticks(np.arange(.4, 1.61, .1)); a.legend(frameon=False, loc="upper left")
b.text(1.64, 1.15, "points at 0 Hz are not drawn", color=SUB, fontsize=10, ha="right")
a.set_title("NanoEye: sensors lit and covered\n", loc="left", fontweight="bold", fontsize=14)
a.text(0, 1.03, f"Whole-board current and mean of 16 sensors, VTH {lit[3]*1e3:.0f} mV", transform=a.transAxes, color=SUB)
fig.tight_layout(); out = sys.argv[2][:-4] + "_vs_lit.png"; fig.savefig(out, dpi=150); print(out)
D = {v: (i, h) for v, i, h in zip(*cov[:3])}
for v, i, h in zip(*lit[:3]):
    if v not in D: continue
    i2, h2 = D[v]; f, f2 = h.sum(), h2.sum()
    q = (i - i2) / (f - f2) if f > f2 else np.nan               # uC per pulse; intercept = current with no pulses
    r = h[h2 > 0] / h2[h2 > 0]
    print(f"{v:.3f} V lit {i:.2f} uA {h.mean():.1f} Hz | covered {i2:.2f} uA {v*i2:.2f} uW {h2.mean():.2f} Hz on={(h2>0).sum()} | rate ratio {h.mean()/h2.mean() if f2 else 0:.0f} (sensors {r.min() if len(r) else 0:.0f}-{r.max() if len(r) else 0:.0f}) | idle {i2-q*f2:.2f} uA, {q*1e3:.2f} nC/pulse")
