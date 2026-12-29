"""Step the VCC Keithley and measure supply current plus all 16 pulse rates (GIGA). Stop live.py first.
Changes ONLY the VCC setpoint: current limit, VTH and output on/off are untouched. Returns to the starting VCC on any exit.
Goes up in --step, then back down in 2 x --step to expose drift (e.g. changing light). Ends the climb if the current limit trips."""
import argparse, csv, signal, sys, threading, time
import numpy as np
import giga as G
import nanoeye as N
import supply as SU
LO, HI = 0.7, 1.8


def set_vcc(c, v):
    if not LO <= v <= HI: raise ValueError(f"VCC {v} outside {LO}-{HI} V")
    c.w(f":SOUR:VOLT {v:.4f}"); back = float(c.q(":SOUR:VOLT?"))
    if abs(back - v) > 1e-3: raise RuntimeError(f"VCC readback {back}, wanted {v}")


def measure(c, secs):
    V, I, t = [], [], time.time()
    while not V or time.time() - t < secs:
        v, i = map(float, c.q(':READ? "defbuffer1", SOUR, READ').split(",")[:2]); V.append(v); I.append(i)
    return dict(v=np.mean(V), i=np.mean(I), imin=min(I), imax=max(I), n=len(I), trip=c.q(":SOUR:VOLT:ILIM:TRIP?") in ("1", "ON"))


@N.retry
def connect(name, idn):
    c = SU.Conn(SU.IPS[name])
    assert idn in c.q("*IDN?") and c.q(":OUTP?") == "1", name + " Keithley missing or its output is off"
    return c


def settle(g, secs):
    """Discard samples taken while the supply moves."""
    t = time.time()
    while time.time() - t < secs: g.s.read(max(1, g.s.in_waiting))
    g.p, g.last = G.Parser(), None; g.reset()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--step", type=float, default=0.05); p.add_argument("--secs", type=float, default=2.0); a = p.parse_args()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
    # one connection each for the whole sweep: the 2450 drops connections that are reopened quickly
    K = dict(vcc=connect("vcc", "04685008"), vth=connect("vth", "04685004"))
    v0 = float(K["vcc"].q(":SOUR:VOLT?"))
    n = round((HI - LO) / a.step)
    up = [round(LO + k * a.step, 4) for k in range(n + 1)]
    steps = [("up", v) for v in up] + [("down", v) for v in up[::-2]]
    path, g, top = time.strftime("runs/vcc_sweep_%Y%m%d_%H%M%S.csv"), G.Giga(), HI
    try:
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["pass", "vcc_set", "vcc_V", "vcc_A", "vcc_A_min", "vcc_A_max", "readings", "limit_tripped", "vth_V", "vth_A"]
                       + [f"PD{i}_Hz" for i in range(1, 17)] + [f"PD{i}_high_frac" for i in range(1, 17)])
            for d, v in steps:
                if v > top: continue
                set_vcc(K["vcc"], v); settle(g, 1.0)
                m = {}
                ts = [threading.Thread(target=lambda k=k: m.update({k: measure(K[k], a.secs)})) for k in K]
                for t in ts: t.start()
                tail, win, rate, _ = g.window(a.secs)
                for t in ts: t.join()
                q, c, h = G.analyse(tail, win, rate, v), m["vcc"], m["vth"]
                w.writerow([d, v, c["v"], c["i"], c["imin"], c["imax"], c["n"], int(c["trip"]), h["v"], h["i"]]
                           + [r["hz"] for r in q] + (win > v / 2).mean(0).round(4).tolist()); f.flush()
                print(f"{d:4} {v:.2f} V  {c['v']:.4f} V {c['i']*1e6:7.2f} uA [{c['imin']*1e6:.1f}..{c['imax']*1e6:.1f}] n={c['n']} trip={int(c['trip'])} "
                      f"vth={h['v']:.4f} | Hz", *(f"{r['hz']:.0f}" for r in q), "| high", *np.round((win > v / 2).mean(0), 2), flush=True)
                if c["trip"] and d == "up": top = v; print("current limit reached: not going higher", flush=True)
    finally:
        try: set_vcc(K["vcc"], v0)
        except OSError:                       # connection lost: a fresh one must still put VCC back
            time.sleep(2); K["vcc"] = connect("vcc", "04685008"); set_vcc(K["vcc"], v0)
        g.close(); print("VCC back to", v0, "|", path)
