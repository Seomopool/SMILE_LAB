"""Live viewer (all 16 pixels with the GIGA R1, else 8 with the scopes): http://127.0.0.1:8765  (local only). The page's slider changes ONLY the VTH setpoint
(0.02-0.20 V); it never touches VCC or any output on/off state. VTH stays where it was left when this stops.
Stop with Ctrl-C / SIGTERM: scope settings are restored. Rates are logged to runs/live_*.csv."""
import argparse, collections, csv, json, os, signal, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import numpy as np
import nanoeye as N
import estimate as E
import giga as G
import supply as SU
import sweep_vth as SV

HERE = os.path.dirname(os.path.abspath(__file__))
HOP = 0.05                                    # GIGA mode: seconds per page update
recent = dict(x=None)                         # GIGA mode: last second of samples, for the waveform
frames, lock, stop = collections.deque(maxlen=1400), threading.Lock(), threading.Event()
info = dict(error=None, supplies=None, window=None, vth_error=None, pas=1, source=None, giga=None)   # pas: 1 = probes on odd pixels, 2 = even; frames from the GIGA use 0 = all 16
SETFILE = os.path.join(HERE, "runs", "probe_set.txt")      # remembers the odd/even choice across restarts
VMIN, VMAX, pending = 0.02, 0.20, []          # pending: newest requested VTH, applied by worker between captures


def meter(name, secs, out):
    try:
        out[name] = SU.measure(name, secs)
    except Exception as e:
        out[name] = dict(error=f"{type(e).__name__}: {e}")


def apply_vth():
    with lock:
        v = pending[-1] if pending else None
        pending.clear()
    if v is None:
        return
    try:
        trip = SV.set_vth(v)
        info["vth_error"] = "VTH Keithley is at its current limit" if trip else None
        print(N.now(), "VTH set to", v, flush=True)
    except Exception as e:
        info["vth_error"] = f"VTH change failed: {e}"
    info["supplies"] = N.supplies()
    stop.wait(0.7)                                # let the VTH node settle before the next capture


def envelope(v, bins=600):
    n = len(v) // bins * bins
    b = v[:n].reshape(bins, -1)
    return [np.round(b.min(1), 3).tolist(), np.round(b.max(1), 3).tolist()]


def giga_supplies(bench, halt):
    """Keithley side of GIGA mode, in its own thread so a slow or missing Keithley never stops the pulse counting."""
    while not (stop.is_set() or halt.is_set()):
        try:
            sup = N.supplies(); info["supplies"] = sup
            x = sup["04685008 (.11)"]
            if x.get("output") in ("1", "ON") and 0.9 <= float(x["v_set"]) <= 3.6: bench["vcc"] = float(x["v_set"])
            for k, n in (("vcc", "04685008 (.11)"), ("vth", "04685004 (.10)")):
                if "error" not in sup[n]: SU.prepare(k)
            for _ in range(10):
                if stop.is_set() or halt.is_set(): return
                if pending:
                    bench["busy"] = True
                    try: apply_vth()
                    finally: bench["gen"] += 1; bench["busy"] = False
                meas = {}
                ts = [threading.Thread(target=meter, args=(k, 0.8, meas)) for k in SU.IPS]
                for t in ts: t.start()
                for t in ts: t.join()
                bench["meas"] = meas; bench["vth"] = info["supplies"]["04685004 (.10)"].get("v_set")
                halt.wait(0.3)
        except (Exception, SystemExit) as e:
            print("supply reading failed:", type(e).__name__, e, flush=True); halt.wait(3)


def giga_loop(window, port, vcc0, record):
    g, halt = G.Giga(port), threading.Event()
    bench = dict(vcc=vcc0, vth=None, meas={}, busy=False, gen=0)
    th = threading.Thread(target=giga_supplies, args=(bench, halt), daemon=True); th.start()
    try:
        while not stop.is_set():
            gen = bench["gen"]
            r = g.window(HOP, lambda: stop.is_set() or bench["busy"] or bench["gen"] != gen)
            if r is None:                                      # VTH moving: drop samples from both sides of the change
                while bench["busy"] and not stop.is_set(): g.s.read(max(1, g.s.in_waiting)); g.last = None
                g.p, g.last = G.Parser(), None; g.reset(); continue
            tail, w, rate, i = r
            info["giga"] = i; recent["x"] = np.vstack([tail, w])[-rate:]
            px = [dict(edges=q["edges"], seconds=q["seconds"], flags=q["flags"], vmax=round(q["vmax"], 3), width_ms=q["width_ms"],
                       at=q["at"]) for q in G.analyse(tail, w, rate, bench["vcc"])]
            record(px, bench["vcc"], bench["vth"], 0, bench["meas"] or {k: {} for k in SU.IPS}, i["t0"])
    finally:
        halt.set(); g.close(); th.join(6)      # a missing Keithley can take longer to time out; it is a daemon


def worker(window, source, port, vcc0):
    os.makedirs(os.path.join(HERE, "runs"), exist_ok=True)
    seq = 0
    with open(os.path.join(HERE, time.strftime("runs/live_%Y%m%d_%H%M%S.csv")), "w", newline="") as f:
        log = csv.writer(f)
        log.writerow(["time", "seconds", "vcc_set", "vth_set"] + [f"PD{i}_edges" for i in range(1, 17)] + ["vcc_meas_V", "vcc_meas_A", "vth_meas_V", "vth_meas_A", "flags"])
        part = []                                                       # steps not yet logged: one CSV row per second
        def record(px, vcc, vth, pas, meas, t0=None):
            nonlocal seq, part
            seq += 1
            pd = lambda i: 2 * i + pas if pas else i + 1
            with lock:
                if frames: [p.pop("wave", None) for p in frames[-1]["px"]]
                frames.append(dict(seq=seq, t=time.time(), vcc=vcc, vth=float(vth) if vth else None, pas=pas, meas=meas, px=px, t0=t0)); info["error"] = None
            if part and part[0][0] != (vcc, vth, pas): part = []
            part.append(((vcc, vth, pas), px))
            secs = sum(q[0]["seconds"] for _, q in part)
            if secs < 0.999 * window: return
            px = [dict(p, edges=sum(q[i]["edges"] for _, q in part)) for i, p in enumerate(px)]; part = []
            by = {pd(i): p["edges"] for i, p in enumerate(px)}          # unconnected pixels stay blank
            log.writerow([N.now(), round(secs, 4), vcc, vth] +
                         [by.get(k, "") for k in range(1, 17)] + [meas[k].get(x, "") for k in ("vcc", "vth") for x in "vi"] + [";".join(f"PD{pd(i)}:{'+'.join(p['flags'])}" for i, p in enumerate(px) if p["flags"])])
            f.flush()
        while not stop.is_set():
            try:
                if source == "giga" or source == "auto" and (port or G.find()):
                    info["source"] = "giga"; giga_loop(window, port, vcc0, record); continue
                info["source"], info["giga"] = "scopes", None
                with N.scopes("AB") as ss:
                    vcc = None
                    while not stop.is_set():
                        if seq % 10 == 0 or vcc is None:
                            for k in SU.IPS:
                                r = SU.prepare(k)
                                if r["changed"]: print(N.now(), k, "measure range set", r, flush=True)
                            sup = N.supplies(); info["supplies"] = sup
                            x = sup["04685008 (.11)"]
                            v = vcc if vcc and "error" in x else N.get_vcc(argparse.Namespace(vcc=None), None if "error" in x else x)
                            if v != vcc:
                                vcc = v
                                for s in ss: s.setup(window, vcc)
                        apply_vth()
                        vth = info["supplies"]["04685004 (.10)"].get("v_set")
                        pas = info["pas"]
                        for s in ss: s.start()
                        meas = {}                                  # both supplies are read while the scopes record
                        ts = [threading.Thread(target=meter, args=(k, window * 0.8, meas)) for k in SU.IPS]
                        for x in ts: x.start()
                        px = []
                        for s in ss:
                            raw, pre = s.read(50000)
                            V = N.volts(raw, pre)
                            for k, r in enumerate(N.analyse_record(raw, pre, vcc)):
                                px.append(dict(edges=r["edges"], seconds=r["seconds"], flags=r["flags"], vmax=r["vmax"],
                                               width_ms=r["width_ms"], high=r["high_frac"], wave=envelope(V[k])))
                        for x in ts: x.join()
                        record(px, vcc, vth, pas, meas)
            except (Exception, SystemExit) as e:
                info["error"] = f"{type(e).__name__}: {e}"
                print("acquisition error, retrying:", info["error"], flush=True)
                stop.wait(3)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        # JSON type + same-origin check: other web pages open in the browser cannot move VTH
        host = self.headers.get("Host", "")
        try:
            n = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(min(n, 1000))
            ok = (self.path in ("/vth", "/set") and host in (f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}")
                  and self.headers.get("Origin") == "http://" + host and self.headers.get("Content-Type") == "application/json")
            v = float(json.loads(body)["vth" if self.path == "/vth" else "pas"]) if ok else None
        except (ValueError, KeyError, TypeError):
            ok, v = True, None
        good = v is not None and (VMIN <= v <= VMAX if self.path == "/vth" else v in (1, 2))
        code = 403 if not ok else 202 if good else 400
        if code == 202 and self.path == "/set":
            info["pas"] = int(v)
            with open(SETFILE, "w") as f: f.write(str(int(v)))
        elif code == 202:
            with lock: pending.append(round(v, 3))
        self.send_response(code); self.send_header("Content-Length", "0"); self.end_headers()

    def do_GET(self):
        path, _, q = self.path.partition("?")
        if path == "/":
            body, typ = open(os.path.join(HERE, "live.html"), "rb").read(), "text/html; charset=utf-8"
        elif path == "/weights":                                       # float32, 64*64 rows x 16 sensors; page multiplies by the readings
            m = q.partition("=")[2]
            if not m.isdigit() or not 0 < int(m) < 65536: self.send_error(400); return
            body, typ = E.weights(int(m)).astype("<f4").tobytes(), "application/octet-stream"
        elif path == "/data":
            a = dict(x.partition("=")[::2] for x in q.split("&"))
            since, k = (int(a[n]) if a.get(n, "").isdigit() else 0 for n in ("since", "px"))
            x = recent["x"] if info["source"] == "giga" else None
            wave = envelope(x[:, min(k, 15)], 500) if x is not None and len(x) >= 500 else None
            with lock:
                body = json.dumps(dict(info, wave=wave, now=time.time(), frames=[x for x in frames if x["seq"] > since])).encode()
            typ = "application/json"
        else:
            self.send_error(404); return
        self.send_response(200)
        for k, v in (("Content-Type", typ), ("Content-Length", str(len(body))), ("Cache-Control", "no-store")): self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--window", type=float, default=1.0); p.add_argument("--port", type=int, default=8765)
    p.add_argument("--source", choices=("auto", "giga", "scopes"), default="auto", help="auto: the GIGA if it is on USB, else the scopes")
    p.add_argument("--giga-port"); p.add_argument("--vcc", type=float, default=1.2, help="GIGA mode: used until the VCC Keithley answers")
    a = p.parse_args(); info["window"] = a.window
    if os.path.exists(SETFILE) and open(SETFILE).read().strip() == "2": info["pas"] = 2
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), H); srv.daemon_threads = True
    for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP): signal.signal(s, lambda *_: stop.set())
    th = threading.Thread(target=worker, args=(a.window, a.source, a.giga_port, a.vcc)); th.start()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"live view: http://127.0.0.1:{a.port}", flush=True)
    stop.wait(); th.join(); srv.shutdown(); print("stopped, scope settings restored")
