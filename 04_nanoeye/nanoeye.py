"""NanoEye4x4_VthDiv acquisition. NEVER sources: Keithleys are only queried; scope settings are restored after use.

  discover                                   identify scopes + Keithleys, show settings (read-only)
  check   --scope A --ch 1                   one-channel waveform + rate
  run     --session DIR [--conds dark flat scene]   interactive two-pass capture, then reconstruct
  grab    --session DIR --pass 1 --cond scene       one non-interactive step
  reconstruct --session DIR                  offline: Hz matrix, CSV, image
  selftest                                   offline tests on SIMULATED data
"""
import argparse, contextlib, csv, datetime as dt, fcntl, json, os, socket, sys, tempfile, time
import numpy as np

SCOPES = {"A": "CN62057167", "B": "CN59217257"}
SMUS = {"04685004 (.10)": "169.254.10.10", "04685008 (.11)": "169.254.10.11"}
VCC_IP = "169.254.10.11"
CONDS = ("dark", "flat", "scene")
now = lambda: dt.datetime.now().isoformat(timespec="milliseconds")


def pixel(pas, scope, ch):
    """1-based pixel; J1 pin = pixel + 2. User's wiring (2026-12-28), NOT the handoff's: pass 1 = odd pixels
    (J1 inner row: A = PD1,3,5,7  B = PD9,11,13,15), pass 2 = even pixels (board-edge row, each tip one pin over)."""
    return 2 * (4 * "AB".index(scope) + ch) - 1 + (pas - 1)


# ---------------------------------------------------------------- analysis
def analyse(v, dt_s, vcc):
    v = np.asarray(v, float)
    T = len(v) * dt_s
    r = dict(n=len(v), seconds=T, edges=0, hz=0.0, vmin=None, vmax=None, high_frac=None,
             width_ms=None, width_min_ms=None, interval_ms=None, interval_cv=None, flags=[])
    if len(v) < 100 or not np.isfinite(v).all():
        r["flags"] = ["invalid_data"]
        return r
    s = np.where(v >= 0.7 * vcc, 1, np.where(v <= 0.3 * vcc, 0, -1))
    idx = np.where(s >= 0, np.arange(len(s)), -1)
    idx = np.maximum.accumulate(idx)
    st = np.where(idx >= 0, s[np.maximum(idx, 0)], -1)
    up = np.flatnonzero((st[1:] == 1) & (st[:-1] == 0)) + 1       # armed only after a real low
    dn = np.flatnonzero((st[1:] == 0) & (st[:-1] == 1)) + 1
    hf = float((st == 1).mean())
    r.update(edges=len(up), hz=len(up) / T, vmin=float(v.min()), vmax=float(v.max()), high_frac=hf)
    if len(up):
        j = np.searchsorted(dn, up)
        ok = j < len(dn)
        w = (dn[j[ok]] - up[ok])
        if len(w):
            r["width_ms"], r["width_min_ms"] = float(np.median(w) * dt_s * 1e3), float(w.min() * dt_s * 1e3)
            if w.min() < 20:
                r["flags"].append("short_pulse")
        if len(up) > 2:
            d = np.diff(up) * dt_s
            r["interval_ms"], r["interval_cv"] = float(np.median(d) * 1e3), float(d.std() / d.mean())
    elif hf > 0.5:
        r["flags"].append("stuck_high")
    else:
        r["flags"].append("quiet")
        if v.max() > 0.3 * vcc:
            r["flags"].append("weak_level")
    if hf > 0.9 and "stuck_high" not in r["flags"]:
        r["flags"].append("mostly_high")
    return r


BAD = {"invalid_data", "stuck_high", "mostly_high", "missing", "clipped"}


# ---------------------------------------------------------------- instruments
def retry(fn):
    """The 2450 can reset a connection opened right after the last one closed; every use here is safe to repeat."""
    def g(*a):
        for wait in (0.3, 1.0, None):
            try:
                return fn(*a)
            except OSError:
                if wait is None: raise
                time.sleep(wait)
    return g


@retry
def smu_state(ip):
    s = socket.create_connection((ip, 5025), 3)
    s.settimeout(5)
    f = s.makefile("rw", newline="\n")
    out = {}
    for k, q in dict(idn="*IDN?", output=":OUTP?", func=":SOUR:FUNC?", v_set=":SOUR:VOLT?", i_limit=":SOUR:VOLT:ILIM?",
                     tripped=":SOUR:VOLT:ILIM:TRIP?", measuring=":SENS:FUNC?").items():
        f.write(q + "\n"); f.flush()
        out[k] = f.readline().strip()
        if not out[k]: raise ConnectionError(f"{ip}: empty reply to {q}")
    s.close()
    return out


def supplies():
    out = {}
    for n, ip in SMUS.items():
        try:
            out[n] = smu_state(ip)
        except OSError as e:
            out[n] = dict(error=str(e))
    return out


SAVE = [":TIM:MODE", ":TIM:REF", ":TIM:SCAL", ":TIM:POS", ":ACQ:TYPE", ":TRIG:MODE", ":TRIG:EDGE:SOUR",
        ":TRIG:EDGE:SLOP", ":TRIG:EDGE:LEV", ":TRIG:SWE"] + \
       [f":CHAN{k}:{x}" for k in range(1, 5) for x in ("DISP", "COUP", "BWL", "SCAL", "OFFS")]


class Scope:
    def __init__(self, rm, role):
        self.role, self.sn = role, SCOPES[role]
        self.d = rm.open_resource(f"USB0::10893::918::{self.sn}::0::INSTR", timeout=30000)
        self.d.chunk_size = 1 << 20
        self.w("*CLS")
        self.idn = self.q("*IDN?")
        self.saved = {c: self.q(c + "?") for c in SAVE}
        self.saved["probe"] = [self.q(f":CHAN{k}:PROB?") for k in range(1, 5)]
        self.was_running = bool(int(self.q(":OPER:COND?")) & 8)

    def q(self, c): return self.d.query(c).strip()
    def w(self, c): self.d.write(c)

    def check_err(self, where):
        e = self.q(":SYST:ERR?")
        if not e.lstrip("+").startswith("0"):
            raise RuntimeError(f"scope {self.role} {where}: {e}")

    def setup(self, window, vcc):
        self.window = window
        for c in [":STOP", ":TIM:MODE MAIN", ":TIM:REF LEFT", f":TIM:SCAL {window / 10:.6g}", ":TIM:POS 0",
                  ":ACQ:TYPE NORM", ":TRIG:MODE EDGE", ":TRIG:EDGE:SOUR CHAN1", ":TRIG:EDGE:SLOP POS"]:
            self.w(c)
        for k in range(1, 5):
            for c in ("DISP 1", "COUP DC", "BWL 1", f"SCAL {vcc / 4:.4g}", f"OFFS {vcc / 2:.4g}"):
                self.w(f":CHAN{k}:{c}")
        self.w(f":TRIG:EDGE:LEV {vcc / 2:.4g}")
        self.w(":TRIG:SWE AUTO")
        self.check_err("setup")

    def start(self):
        self.d.timeout = int(self.window * 1500) + 30000
        self.t0 = now()
        self.w(":DIGitize CHAN1,CHAN2,CHAN3,CHAN4")

    def read(self, points="MAX"):
        self.q("*OPC?")
        raw, pre = [], []
        for k in range(1, 5):
            for c in (f"SOUR CHAN{k}", "FORM WORD", "UNS 1", "BYT LSBF", "POIN:MODE RAW", f"POIN {points}"):
                self.w(":WAV:" + c)
            pre.append([float(x) for x in self.q(":WAV:PRE?").split(",")])
            raw.append(self.d.query_binary_values(":WAV:DATA?", datatype="H", container=np.array).astype(np.uint16))
            if len(raw[-1]) != int(pre[-1][2]):
                raise RuntimeError(f"scope {self.role} CH{k}: got {len(raw[-1])} points, preamble says {pre[-1][2]}")
        self.check_err("read")
        return np.vstack(raw), np.array(pre)

    def restore(self):
        for c, v in self.saved.items():
            if c != "probe":
                self.w(f"{c} {v}")
        self.w(":RUN" if self.was_running else ":STOP")
        self.check_err("restore")
        self.d.close()


def volts(raw, pre):
    return (raw.astype(float) - pre[:, 9:10]) * pre[:, 7:8] + pre[:, 8:9]


@contextlib.contextmanager
def scopes(roles="AB"):
    import pyvisa
    lock = open("/tmp/snn-bench.lock", "a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    rm, ss = pyvisa.ResourceManager("@py"), []
    try:
        for r in roles:
            ss.append(Scope(rm, r))
        yield ss
    finally:
        for s in ss:
            try:
                s.restore()
            except Exception as e:
                print(f"WARNING scope {s.role} settings not fully restored: {e}", file=sys.stderr)
        lock.close()


def get_vcc(a, s=None):
    if a.vcc:
        return a.vcc
    s = s or smu_state(VCC_IP)
    if s["output"] not in ("1", "ON"):
        sys.exit("VCC Keithley output is OFF; give --vcc if another supply powers the board")
    v = float(s["v_set"])
    if not 0.9 <= v <= 3.6:
        sys.exit(f"VCC setpoint {v} V is outside 0.9-3.6 V")
    return v


def acquire(roles, window, vcc):
    with scopes(roles) as ss:
        for s in ss: s.setup(window, vcc)
        for s in ss: s.start()
        out = {}
        for s in ss:
            raw, pre = s.read()
            out[s.role] = dict(raw=raw, pre=pre, t0=s.t0, idn=s.idn, previous_settings=s.saved)
    return out


def table(rows):
    for r in rows:
        f = lambda k, n=2: "-" if r.get(k) is None else f"{r[k]:.{n}f}"
        print(f"  {r['name']:<14} {r['hz']:8.2f} Hz  edges {r['edges']:<5d} V {f('vmin')}..{f('vmax')}  "
              f"width {f('width_ms', 3)} ms  high {f('high_frac', 3)}  {' '.join(r['flags'])}")


def analyse_record(raw, pre, vcc):
    V, out = volts(raw, pre), []
    for k in range(4):
        r = analyse(V[k], pre[k, 4], vcc)
        if (raw[k] == 0).any() or (raw[k] >= 65280).any():
            r["flags"].append("clipped")
        out.append(r)
    return out


# ---------------------------------------------------------------- commands
def grab(session, pas, cond, window, vcc):
    """Save one pass/condition; refuses to overwrite."""
    os.makedirs(session, exist_ok=True)
    base = os.path.join(session, f"pass{pas}_{cond}")
    if os.path.exists(base + ".npz"):
        sys.exit(f"{base}.npz exists; use a new --session")
    before = supplies()
    rec = acquire("AB", window, vcc)
    meta = dict(simulated=False, pass_=pas, cond=cond, vcc_V=vcc, window_s=window, supplies_before=before,
                supplies_after=supplies(), scopes={r: {k: x[k] for k in ("t0", "idn", "previous_settings")} for r, x in rec.items()},
                probe_map={f"{r}{c}": dict(pixel=pixel(pas, r, c), j1_pin=pixel(pas, r, c) + 2) for r in "AB" for c in range(1, 5)})
    save(base, rec, meta)
    rows = []
    for r in "AB":
        for c, x in enumerate(analyse_record(rec[r]["raw"], rec[r]["pre"], vcc), 1):
            rows.append(dict(x, name=f"{r}{c} -> PD{pixel(pas, r, c)}"))
    print(f"pass {pas} {cond}  VCC {vcc} V  {rows[0]['seconds']:.3f} s at {1 / rec['A']['pre'][0, 4]:.0f} Sa/s"); table(rows)


def save(base, rec, meta):
    np.savez_compressed(base + ".npz", **{f"{r}_{k}": rec[r][k] for r in rec for k in ("raw", "pre")})
    json.dump(meta, open(base + ".json", "w"), indent=1)


def load_rates(session, cond):
    """16 result dicts; pixels without data are flagged missing."""
    res = [dict(analyse([], 1, 1), flags=["missing"]) for _ in range(16)]
    any_, sim = False, False
    for pas in (1, 2):
        b = os.path.join(session, f"pass{pas}_{cond}")
        if not os.path.exists(b + ".npz"):
            continue
        any_, m = True, json.load(open(b + ".json"))
        sim |= m["simulated"]
        z = np.load(b + ".npz")
        for r in "AB":
            if f"{r}_raw" in z:
                for c, x in enumerate(analyse_record(z[f"{r}_raw"], z[f"{r}_pre"], m["vcc_V"]), 1):
                    res[pixel(pas, r, c) - 1] = x
    return (res if any_ else None), sim


def reconstruct(session, show=True):
    data, sims = {}, False
    for c in CONDS:
        data[c], s = load_rates(session, c)
        sims |= s
    if data["scene"] is None:
        sys.exit("no scene capture in " + session)
    hz = {c: np.array([x["hz"] for x in d]) for c, d in data.items() if d}
    T = {c: np.array([x["seconds"] for x in d]) for c, d in data.items() if d}
    valid = np.array([not BAD & set(x["flags"]) for x in data["scene"]])
    calibrated = "dark" in hz and "flat" in hz
    bright = np.full(16, np.nan)
    if calibrated:
        for c in ("dark", "flat"):
            valid &= np.array([not BAD & set(x["flags"]) for x in data[c]])
        span = hz["flat"] - hz["dark"]
        res = 2 / np.maximum(np.minimum(T["flat"], T["dark"]), 1e-9)       # +-1 count on each rate
        valid &= span > res
        bright[valid] = np.clip((hz["scene"] - hz["dark"])[valid] / span[valid], 0, 1)
    out = os.path.join(session, "result_" + dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    os.makedirs(out)
    with open(os.path.join(out, "pixels.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["pixel", "row", "col", "j1_pin", "valid", "brightness"] + [f"{c}_{k}" for c in hz for k in
                   ("hz", "edges", "seconds", "vmin", "vmax", "high_frac", "width_ms", "width_min_ms", "interval_ms", "interval_cv", "flags")])
        for i in range(16):
            w.writerow([i + 1, i // 4 + 1, i % 4 + 1, i + 3, int(valid[i]), "" if np.isnan(bright[i]) else f"{bright[i]:.4f}"] +
                       [x for c in hz for k in ("hz", "edges", "seconds", "vmin", "vmax", "high_frac", "width_ms", "width_min_ms", "interval_ms", "interval_cv", "flags")
                        for x in [";".join(data[c][i][k]) if k == "flags" else data[c][i][k]]])
    H = np.where([("missing" in x["flags"]) for x in data["scene"]], np.nan, hz["scene"]).reshape(4, 4)
    np.savetxt(os.path.join(out, "scene_hz_4x4.csv"), H, fmt="%.4f", delimiter=",")
    np.savetxt(os.path.join(out, "valid_mask_4x4.csv"), valid.reshape(4, 4).astype(int), fmt="%d", delimiter=",")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    if calibrated:                                                           # RGBA: invalid = transparent, never black
        g = np.nan_to_num(bright).reshape(4, 4)
        plt.imsave(os.path.join(out, "image_4x4.png"), np.dstack([g, g, g, valid.reshape(4, 4).astype(float)]))
    show_m = bright.reshape(4, 4) if calibrated else np.where(valid.reshape(4, 4), H, np.nan)
    top = 1 if calibrated else max(np.nanmax(show_m) if np.isfinite(show_m).any() else 0, 1e-9)
    one = np.isnan(H.ravel()[0::2]).all() or np.isnan(H.ravel()[1::2]).all()
    fig, ax = plt.subplots(figsize=(6, 6.4))
    cm = plt.get_cmap("gray").copy(); cm.set_bad("#e8b4b4")
    im = ax.imshow(np.ma.masked_invalid(show_m), cmap=cm, vmin=0, vmax=top, interpolation="nearest")
    for i in range(16):
        r, c = divmod(i, 4)
        val = show_m[r, c]
        ax.text(c, r, f"PD{i + 1}\n" + ("missing" if np.isnan(H[r, c]) else f"{H[r, c]:.1f} Hz") + ("" if valid[i] else "\nINVALID"),
                ha="center", va="center", color="white" if np.isfinite(val) and val < top / 2 else "black", fontsize=10)
    ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel("J1 edge")
    fig.colorbar(im, shrink=.75, label="relative brightness" if calibrated else "Hz (uncalibrated)")
    kind = "ONE PASS ONLY (8 pixels)" if one else "two-pass static image"
    ax.set_title(("SIMULATED - " if sims else "") + kind + ("" if calibrated else "\nno dark/flat: raw rates"), fontsize=11)
    fig.savefig(os.path.join(out, "preview.png"), dpi=130, bbox_inches="tight"); plt.close(fig)
    if show:
        print(f"{'SIMULATED ' if sims else ''}{kind}; scene Hz:\n{np.round(H, 2)}\ninvalid: "
              f"{[i + 1 for i in range(16) if not valid[i]] or 'none'}\nsaved {out}")
    return dict(H=H, bright=bright, valid=valid, out=out)


def cmd_discover(a):
    for n, s in supplies().items():
        print("SMU", n, s)
    for r in "AB":
        with scopes(r) as (s,):
            print(f"scope {r}", s.idn, "running" if s.was_running else "stopped", "| probe x", s.saved["probe"],
                  "| V/div", [s.saved[f":CHAN{k}:SCAL"] for k in range(1, 5)])


def cmd_check(a):
    vcc = get_vcc(a)
    rec = acquire(a.scope, a.window, vcc)[a.scope]
    rows = [dict(x, name=f"{a.scope} CH{k}") for k, x in enumerate(analyse_record(rec["raw"], rec["pre"], vcc), 1)]
    if a.ch: rows = [rows[a.ch - 1]]
    print(f"VCC {vcc} V, {rec['raw'].shape[1]} points, {1 / rec['pre'][0, 4]:.0f} Sa/s"); table(rows)
    if a.save:
        np.savez_compressed(a.save, raw=rec["raw"], pre=rec["pre"], vcc=vcc, t0=rec["t0"]); print("raw saved", a.save)


def cmd_run(a):
    vcc = get_vcc(a)
    for pas in (1, 2):
        pins = lambda s: ", ".join(str(pixel(pas, s, c) + 2) for c in range(1, 5))
        input(f"\nPASS {pas}: switch board power OFF, put A CH1-4 on J1 pins {pins('A')} and B CH1-4 on J1 pins {pins('B')}, "
              "power ON, wait 1 s. Do not move board/target/light. Enter when done: ")
        for c in a.conds:
            input({"dark": "Cover the array completely", "flat": "Uncover: uniform bright light, no mask",
                   "scene": "Place the masked scene"}[c] + ". Enter to capture: ")
            grab(a.session, pas, c, a.window, vcc)
    reconstruct(a.session)


# ---------------------------------------------------------------- offline tests
def selftest():
    rng, fs, vcc = np.random.default_rng(0), 50000, 1.8
    def train(hz, secs=2.0, noise=0.03):
        t = np.arange(int(fs * secs)) / fs
        v = np.zeros(len(t)) if hz == 0 else vcc * (((t * hz + 0.5) % 1) < 0.0015 * hz)
        return v + rng.normal(0, noise, len(t))
    def count(v): return analyse(v, 1 / fs, vcc)
    assert count(train(40))["edges"] == 80 and abs(count(train(40))["width_ms"] - 1.5) < .05
    assert "quiet" in count(train(0))["flags"] and "stuck_high" in count(train(0) + vcc)["flags"]
    v = np.full(fs, vcc); v[1000:] = 0; assert count(v)["edges"] == 0                        # starts high: no edge
    slow = np.clip(np.interp(np.arange(fs) % 5000, [0, 1000, 2000, 3000, 5000], [0, 0, vcc, 0, 0]), 0, vcc)
    assert count(slow + rng.normal(0, .12, fs))["edges"] == 10                               # noisy slow edges
    assert "invalid_data" in count(np.full(500, np.nan))["flags"]
    assert sorted(pixel(p, s, c) for p in (1, 2) for s in "AB" for c in range(1, 5)) == list(range(1, 17))
    assert [pixel(1, s, c) for s in "AB" for c in range(1, 5)] == [1, 3, 5, 7, 9, 11, 13, 15] and pixel(2, "A", 1) == 2
    pre = np.tile([1, 0, 0, 1, 1 / fs, 0, 0, 1e-4, 0, 10000.0], (4, 1))
    def fake(session, rates, cond, passes=(1, 2), drop=()):
        for p in passes:
            rec = {s: dict(raw=np.vstack([np.round(train(rates[pixel(p, s, c) - 1]) / 1e-4 + 10000).astype(np.uint16)
                                          for c in range(1, 5)]), pre=pre) for s in "AB" if (p, s) not in drop}
            save(os.path.join(session, f"pass{p}_{cond}"), rec, dict(simulated=True, vcc_V=vcc))
    gain = rng.uniform(30, 80, 16); L = np.isin(np.arange(1, 17), [1, 5, 9, 13, 14, 15, 16])
    with tempfile.TemporaryDirectory() as d:
        fake(d, np.full(16, 2.0), "dark"); fake(d, gain, "flat"); fake(d, np.where(L, gain, 2.0), "scene")
        r = reconstruct(d, show=False)
        assert r["valid"].all() and ((r["bright"] > .5) == L).all()
        assert sum(1 for _ in open(os.path.join(r["out"], "pixels.csv"))) == 17
    with tempfile.TemporaryDirectory() as d:                                                 # each pixel lands in its own cell
        ramp = np.arange(1, 17) * 5.0
        fake(d, ramp, "scene"); assert np.allclose(reconstruct(d, False)["H"].ravel(), ramp, atol=.51)
    with tempfile.TemporaryDirectory() as d:                                                 # missing scope and dead flat
        fl = gain.copy(); fl[2] = 2.0
        fake(d, np.full(16, 2.0), "dark"); fake(d, fl, "flat"); fake(d, gain, "scene", drop=[(2, "B")])
        r = reconstruct(d, False)
        assert [i + 1 for i in range(16) if not r["valid"][i]] == [3, 10, 12, 14, 16]
    print("selftest OK (simulated data only)")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    for n in ("discover", "check", "run", "grab", "reconstruct", "selftest"):
        q = sp.add_parser(n)
        if n in ("check", "run", "grab"):
            q.add_argument("--window", type=float, default=2.0); q.add_argument("--vcc", type=float, help="default: VCC Keithley setpoint")
        if n in ("run", "grab", "reconstruct"): q.add_argument("--session", required=True)
        if n == "run": q.add_argument("--conds", nargs="+", choices=CONDS, default=list(CONDS))
        if n == "check":
            q.add_argument("--scope", choices="AB", default="A"); q.add_argument("--ch", type=int, choices=range(1, 5)); q.add_argument("--save")
        if n == "grab":
            q.add_argument("--pass", dest="pas", type=int, choices=(1, 2), required=True); q.add_argument("--cond", choices=CONDS, required=True)
    a = p.parse_args()
    if a.cmd == "discover": cmd_discover(a)
    elif a.cmd == "check": cmd_check(a)
    elif a.cmd == "run": cmd_run(a)
    elif a.cmd == "grab": grab(a.session, a.pas, a.cond, a.window, get_vcc(a))
    elif a.cmd == "reconstruct": reconstruct(a.session)
    else: selftest()
