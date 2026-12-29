"""Step the VTH Keithley and measure 8 pixel rates. Changes ONLY the VTH setpoint; returns to the starting value on any exit."""
import argparse, json, os, socket, time
import nanoeye as N
VTH_IP, VMAX = "169.254.10.10", 0.3

@N.retry
def smu(*cmds):
    s = socket.create_connection((VTH_IP, 5025), 3); s.settimeout(5)
    f = s.makefile("rw", newline="\n"); out = []
    for c in cmds:
        f.write(c + "\n"); f.flush()
        if c.endswith("?"): out.append(f.readline().strip())
        if c.endswith("?") and not out[-1]: raise ConnectionError("empty reply to " + c)
    s.close(); return out

def set_vth(v):
    if not 0 <= v <= VMAX: raise ValueError(f"VTH {v} outside 0-{VMAX} V")
    back, trip = smu(f":SOUR:VOLT {v:.4f}", ":SOUR:VOLT?", ":SOUR:VOLT:ILIM:TRIP?")
    if abs(float(back) - v) > 1e-3: raise RuntimeError(f"VTH readback {back}, wanted {v}")
    return trip == "1"

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--vth", type=float, nargs="+", default=[0.1, 0.08, 0.06, 0.04, 0.03, 0.02, 0.1])
    p.add_argument("--window", type=float, default=4.0); a = p.parse_args()
    idn, on, v0 = smu("*IDN?", ":OUTP?", ":SOUR:VOLT?")
    assert "04685004" in idn and on == "1", (idn, on)
    vcc, v0, rows = N.get_vcc(a := argparse.Namespace(vcc=None, **vars(a))), float(v0), []
    t00 = time.time()
    try:
        with N.scopes("AB") as ss:
            for s in ss: s.setup(a.window, vcc)
            for v in a.vth:
                trip = set_vth(v); time.sleep(1)
                for s in ss: s.start()
                res = []
                for s in ss: res += N.analyse_record(*s.read(), vcc)
                rows.append(dict(vth=v, tripped=trip, t0=ss[0].t0, pixels=res))
                print(f"VTH {v:.3f} trip={int(trip)} Hz " + " ".join(f"{r['hz']:7.2f}" for r in res) + "  high " +
                      " ".join(f"{r['high_frac']:.3f}" for r in res) + "  " +
                      " ".join(f"{'AB'[i//4]}{i%4+1}:{'+'.join(r['flags'])}" for i, r in enumerate(res) if r["flags"]), flush=True)
    finally:
        set_vth(v0); print("VTH back to", smu(":SOUR:VOLT?")[0])
        os.makedirs("runs", exist_ok=True)
        json.dump(rows, open(time.strftime("runs/vth_sweep_%Y%m%d_%H%M%S.json"), "w"), indent=1)
    print(f"{time.time()-t00:.0f} s; max V " + " ".join(f"{r['vmax']:.2f}" for r in rows[0]["pixels"]))
