"""Lower VCC from 1.6 V until no sensor pulses (or 0.1 V, kept above VTH). Stop live.py first.
Changes ONLY the VCC setpoint and returns it to the starting value on any exit. Saves CSV plus the raw waveforms (npz)."""
import argparse, csv, signal, sys, threading, time
import numpy as np
import giga as G
import sweep_vcc as S
S.LO, S.HI = 0.1, 1.6
STEPS = [round(1.6 - .1 * k, 3) for k in range(8)] + [round(.8 - .025 * k, 3) for k in range(29)]


def step(K, g, v, secs):
    m = {}
    ts = [threading.Thread(target=lambda k=k: m.update({k: S.measure(K[k], secs)})) for k in K]
    for t in ts: t.start()
    tail, win, rate, _ = g.window(secs)
    for t in ts: t.join()
    hz = np.array([len(k) / secs for k in ((lambda r: r[r >= len(tail)])(G.rises(np.vstack([tail, win])[:, c], v)) for c in range(16))])
    lo, hi = np.percentile(win, [1, 99], axis=0)
    c = m["vcc"]
    print(f"{v:.3f} V  {c['v']:.4f} V {c['i']*1e6:7.3f} uA trip={int(c['trip'])} on={int((hz > 0).sum()):2} | Hz", *(f"{h:.0f}" for h in hz),
          "| p99 V", *(f"{h:.2f}" for h in hi), "| p1 V", *(f"{h:.2f}" for h in lo), flush=True)
    return [v, secs, c["v"], c["i"], int(c["trip"]), m["vth"]["v"], m["vth"]["i"], *hz, *hi.round(4), *lo.round(4)], win


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--secs", type=float, default=1.5, help="time per step; use 3 or more for slow (dark) pulses")
    p.add_argument("--tag", default="", help="added to the file name, e.g. covered")
    p.add_argument("--reach", type=float, default=1.6, help="keep going at least down to this VCC even if silent"); a = p.parse_args()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    K = dict(vcc=S.connect("vcc", "04685008"), vth=S.connect("vth", "04685004"))
    v0, vth = float(K["vcc"].q(":SOUR:VOLT?")), float(K["vth"].q(":SOUR:VOLT?"))
    assert vth < S.LO, "VTH must stay below the lowest VCC"
    base, g, raw, quiet = time.strftime("runs/vcc_down_%Y%m%d_%H%M%S") + (a.tag and "_" + a.tag), G.Giga(), {}, 0
    try:
        with open(base + ".csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["vcc_set", "seconds", "vcc_V", "vcc_A", "limit_tripped", "vth_V", "vth_A"] + [f"PD{i}_{k}" for k in ("Hz", "p99_V", "p1_V") for i in range(1, 17)])
            for v in STEPS:
                S.set_vcc(K["vcc"], v); S.settle(g, .7)
                row, x = step(K, g, v, a.secs); w.writerow(row); f.flush(); raw[f"{v:.3f}"] = x.astype("f4")
                quiet = 0 if any(row[7:23]) else quiet + 1
                if quiet >= 3 and v <= a.reach:
                    print("silent for 3 steps; longer look:"); row, x = step(K, g, v, 6.0); w.writerow(row); raw["last_long"] = x.astype("f4")
                    if not any(row[7:23]): break
                    quiet = 0
    finally:
        try: S.set_vcc(K["vcc"], v0)
        except OSError: time.sleep(2); K["vcc"] = S.connect("vcc", "04685008"); S.set_vcc(K["vcc"], v0)
        print("VCC back to", v0); np.savez_compressed(base + ".npz", **raw)
        try: S.settle(g, 1.5); step(K, g, v0, a.secs)      # do the sensors come back?
        finally: g.close(); print(base)
