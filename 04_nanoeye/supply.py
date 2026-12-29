"""Live V/I from the two Keithley 2450s. Changes only the MEASURE function/range (current, fixed range), never
the source voltage, current limit or output state."""
import socket, time
import nanoeye as N
IPS = dict(vcc="169.254.10.11", vth="169.254.10.10")


class Conn:
    def __init__(self, ip):
        self.s = socket.create_connection((ip, 5025), 3); self.s.settimeout(5)
        self.f = self.s.makefile("rw", newline="\n")
    def w(self, c): self.f.write(c + "\n"); self.f.flush()
    def q(self, c):
        self.w(c); r = self.f.readline().strip()
        if not r: raise ConnectionError("empty reply to " + c)
        return r
    def __enter__(self): return self
    def __exit__(self, *a): self.s.close()


@N.retry
def prepare(name):
    """Fixed range just big enough for the present limit: auto-range starves a pulsing load while it hunts."""
    with Conn(IPS[name]) as c:
        lim = float(c.q(":SOUR:VOLT:ILIM?"))
        rng = next(r for r in (1e-4, 1e-3, 1e-2, 1e-1, 1.0) if lim <= 1.055 * r)
        same = "CURR" in c.q(":SENS:FUNC?") and c.q(":SENS:CURR:RANG:AUTO?") == "0" and abs(float(c.q(":SENS:CURR:RANG?")) / rng - 1) < .01
        if not same:
            before = [c.q(x) for x in (":OUTP?", ":SOUR:VOLT?", ":SOUR:VOLT:ILIM?")]
            for x in (':SENS:FUNC "CURR"', ":SENS:CURR:RANG:AUTO OFF", f":SENS:CURR:RANG {rng}"): c.w(x)
            after = [c.q(x) for x in (":OUTP?", ":SOUR:VOLT?", ":SOUR:VOLT:ILIM?")]
            if before != after: raise RuntimeError(f"{name}: source settings changed {before} -> {after}")
            if c.q(":SENS:CURR:RANG:AUTO?") != "0" or "CURR" not in c.q(":SENS:FUNC?"): raise RuntimeError(name + ": range not applied")
        return dict(changed=not same, range_A=rng, limit_A=lim)


@N.retry
def measure(name, secs):
    """Mean V and I over ~secs, or on=False when the output is off."""
    with Conn(IPS[name]) as c:
        if c.q(":OUTP?") not in ("1", "ON"): return dict(on=False)
        V, I, t = [], [], time.time()
        while not V or time.time() - t < secs:
            v, i = map(float, c.q(':READ? "defbuffer1", SOUR, READ').split(",")[:2]); V.append(v); I.append(i)
        return dict(on=True, v=sum(V) / len(V), i=sum(I) / len(I), imin=min(I), imax=max(I), n=len(I),
                    trip=c.q(":SOUR:VOLT:ILIM:TRIP?") in ("1", "ON"))
