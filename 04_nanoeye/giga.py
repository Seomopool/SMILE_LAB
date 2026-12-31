"""Reader for the GIGA R1 sampler (giga_nanoeye/): gap-free 16-pixel windows. `giga.py` prints rates, `giga.py selftest` runs offline."""
import struct, sys, time
import numpy as np
import nanoeye as N

HDR = struct.Struct("<4sIIIHHIHHI")
PINS = [f"A{i}" for i in range(14)] + ["D2", "D3"]        # ADC channel order sent by the sketch
SENSOR = [2, 4, 6, 8, 10, 12, 14, 16, 1, 3, 5, 7, 9, 11, 13, 15]   # sensor wired to each of PINS (even row, then odd row)
CH = [SENSOR.index(p) for p in range(1, 17)]              # channel of sensor 1..16
VREF = 3.3


def find():
    from serial.tools import list_ports
    for p in list_ports.comports():
        if p.vid == 0x2341 and p.pid in (0x0266, 0x0466): return p.device
    return None


class Parser:
    """Bytes in, whole checked blocks out. Resynchronises after garbage."""
    def __init__(self): self.buf, self.bad = bytearray(), 0
    def feed(self, data):
        self.buf += data; out = []
        while True:
            k = self.buf.find(b"NEY1")
            if k < 0:
                del self.buf[:-3]; return out
            del self.buf[:k]
            if len(self.buf) < HDR.size: return out
            _, seq, scan0, t, ns, nc, missed, scan_us, rate, chk = HDR.unpack_from(self.buf)
            size = HDR.size + ns * nc * 2
            if nc != 16 or not 0 < ns <= 500 or not rate:
                del self.buf[:4]; self.bad += 1; continue
            if len(self.buf) < size: return out
            d = bytes(self.buf[HDR.size:size])
            if int(np.frombuffer(d, np.uint8).sum()) & 0xffffffff != chk:
                del self.buf[:4]; self.bad += 1; continue
            del self.buf[:size]
            out.append(dict(seq=seq, scan0=scan0, t_us=t, missed=missed, scan_us=scan_us, rate=rate, x=np.frombuffer(d, "<u2").reshape(ns, 16)[:, CH]))   # columns are now sensor 1..16


def rises(v, vcc):
    """Sample indices of counted pulses: same 0.3/0.7 x VCC hysteresis as nanoeye.analyse."""
    s = np.where(v >= 0.7 * vcc, 1, np.where(v <= 0.3 * vcc, 0, -1))
    i = np.maximum.accumulate(np.where(s >= 0, np.arange(len(s)), -1))
    st = np.where(i >= 0, s[np.maximum(i, 0)], -1)
    return np.flatnonzero((st[1:] == 1) & (st[:-1] == 0)) + 1


def analyse(tail, win, rate, vcc):
    """Per-pixel results. Pulses are counted in `win` only (`tail` = samples just before it, so none is lost or doubled
    at the boundary); level, width and flags describe the last second."""
    out, full = [], np.vstack([tail, win]) if len(tail) else win
    for c in range(16):
        r = N.analyse(full[-rate:, c], 1 / rate, vcc)
        r["flags"] = [f for f in r["flags"] if f != "short_pulse"]
        k = rises(full[:, c], vcc) - len(tail); k = k[k >= 0]
        r["edges"], r["seconds"], r["at"] = len(k), len(win) / rate, (k / rate).round(6).tolist()
        r["hz"] = r["edges"] / r["seconds"]
        out.append(r)
    return out


class Giga:
    def __init__(self, port=None):
        import serial
        port = port or find()
        if not port: raise RuntimeError("GIGA not found on USB")
        self.s, self.p, self.last, self.lost = serial.Serial(port, 115200, timeout=0.1, exclusive=True), Parser(), None, 0
        self.reset()
    def reset(self): self.parts, self.tail = [], np.zeros((0, 16))
    def close(self):
        """The sketch restarts when the port closes; wait for it so the next open finds it."""
        try: self.s.close()
        finally:
            time.sleep(1); t = time.time()
            while not find() and time.time() - t < 6: time.sleep(.1)
            time.sleep(.5)
    def window(self, secs, abort=lambda: False):
        """(tail, window, rate, info) in volts, or None if aborted. A lost block restarts the window, never hides a gap."""
        t = time.time()
        while not abort():
            for b in self.p.feed(self.s.read(max(1, self.s.in_waiting))):
                t = time.time()
                key = (b["seq"], b["missed"], b["rate"])
                if self.last and key != ((self.last[0] + 1) & 0xffffffff, *self.last[1:]):
                    self.lost += 1; self.reset()
                if self.last is None:
                    self.elapsed_us = 0
                else:
                    self.elapsed_us += (b["t_us"] - self.prev_us) & 0xffffffff
                self.prev_us = b["t_us"]
                self.last = key
                if not self.parts: self.start = self.elapsed_us / 1e6
                self.parts.append(b["x"] * (VREF / 65535)); self.info = b
            if time.time() - t > 3: raise RuntimeError("GIGA is connected but sends no NanoEye data (is the sketch uploaded?)")
            if self.parts and sum(map(len, self.parts)) >= round(secs * self.info["rate"]):
                x = np.vstack(self.parts); n = round(secs * self.info["rate"])
                w, tail, t0 = x[:n], self.tail, self.start
                self.start += n / self.info["rate"]
                self.parts, self.tail = [x[n:]], np.vstack([tail, w])[-self.info["rate"]:]
                return tail, w, self.info["rate"], dict(rate=self.info["rate"], scan_us=self.info["scan_us"], missed=self.info["missed"], lost=self.lost, t0=t0)
        return None


def encode(x, seq, missed=0, rate=2000):
    d = np.asarray(x, "<u2")[:, [p - 1 for p in SENSOR]].tobytes()
    return HDR.pack(b"NEY1", seq, seq * len(x), 0, len(x), 16, missed, 200, rate, int(np.frombuffer(d, np.uint8).sum())) + d


def simulate(t, hz, width=1.7e-3, vcc=1.2, seed=0):
    """SIMULATED ADC codes for pulse trains at hz[0..15]."""
    ph = np.arange(16) / 16
    v = vcc * (((t[:, None] * hz + ph) % 1) < width * hz) + np.random.default_rng(seed).normal(0, .01, (len(t), 16))
    return np.clip(v / VREF * 65535, 0, 65535).astype(np.uint16)


def selftest():
    hz, secs = np.array([0, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 120, 150, 180, 200, 220.]), 20
    x = simulate(np.arange(2000 * secs) / 2000, hz)
    raw = b"junkNEY1" + b"".join(encode(x[i:i + 50], i // 50) for i in range(0, len(x), 50))
    class Port:                                             # hands out awkward chunk sizes
        k, in_waiting = 0, 777
        def read(self, n): d = raw[self.k:self.k + n]; self.k += n; return d
    g = Giga.__new__(Giga); g.s, g.p, g.last, g.lost = Port(), Parser(), None, 0; g.reset()
    tot, at = np.zeros(16), []
    for _ in range(secs * 20):                              # the live page's 50 ms steps
        q = g.window(0.05); r = analyse(*q[:3], 1.2); tot += [z["edges"] for z in r]; at += [q[3]["t0"] + z for z in r[14]["at"]]
    assert len(at) == tot[14] and np.allclose(np.diff(at), 1 / 200, atol=6e-4)      # pulse times run on across steps
    assert np.abs(tot - hz * secs).max() <= 1, (tot, hz * secs)          # windows add up: nothing lost or doubled
    assert g.lost == 0 and "quiet" in r[0]["flags"] and abs(r[14]["width_ms"] - 1.7) < .5
    d = np.arange(16, dtype="<u2").tobytes()                              # raw channel k carries value k
    got = Parser().feed(HDR.pack(b"NEY1", 0, 0, 0, 1, 16, 0, 0, 2000, sum(d)) + d)[0]["x"][0]
    assert {p + 1: PINS[k] for p, k in enumerate(got)} == {2: "A0", 4: "A1", 6: "A2", 8: "A3", 10: "A4", 12: "A5", 14: "A6", 16: "A7",
                                                          1: "A8", 3: "A9", 5: "A10", 7: "A11", 9: "A12", 11: "A13", 13: "D2", 15: "D3"}
    p = Parser(); b = [encode(x[i * 50:i * 50 + 50], i) for i in range(4)]
    bad = bytearray(b[1]); bad[100] ^= 255
    assert [q["seq"] for q in p.feed(b[0] + bytes(bad) + b[2] + b[3])] == [0, 2, 3] and p.bad
    raw = b"".join(encode(x[i * 50:i * 50 + 50], i) for i in range(100) if i != 10)
    g.s, g.p, g.last = Port(), Parser(), None; g.reset(); g.window(1.0)
    assert g.lost == 1 and g.last[0] >= 50                                # window restarted after the gap
    # A speed transition must discard any partial old window.
    raw = encode(x[:50], 0) + b"".join(encode(x[:50], i, rate=25000) for i in range(1, 26))
    g.s, g.p, g.last, g.lost = Port(), Parser(), None, 0; g.reset()
    tail, w, rate, info = g.window(.05)
    assert not len(tail) and len(w) == 1250 and rate == 25000 and info["lost"] == 1
    fast = simulate(np.arange(25000) / 25000, np.full(16, 130.), width=45e-6, vcc=.9)
    assert all(abs(r["edges"] - 130) <= 1 for r in analyse([], fast * (VREF / 65535), 25000, .9))
    print("giga selftest OK (simulated data only)")


if __name__ == "__main__":
    if sys.argv[1:] == ["selftest"]: selftest(); sys.exit()
    vcc = float(sys.argv[1]) if len(sys.argv) > 1 else 1.2
    g = Giga()
    try:
        while True:
            tail, w, rate, i = g.window(1.0)
            print(" ".join(f"{q['hz']:6.1f}" for q in analyse(tail, w, rate, vcc)), "Hz | peak V",
                  " ".join(f"{v:.2f}" for v in w.max(0)), i, flush=True)
    except KeyboardInterrupt: g.close()
