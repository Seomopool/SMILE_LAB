"""Estimate a higher-resolution image from the 16 sensors.

  estimate.py                         newest live log, last 5 s -> PNG next to the log
  estimate.py LOG.csv --seconds 10    a chosen log
  estimate.py selftest                accuracy on SIMULATED scenes against simpler methods

upscale(values16) is the function to import. It returns the smoothest likely image whose average over each sensor's real
1.23 mm light-sensitive square matches the readings (kriging, 3.30 mm pitch), limited to the range of the neighbouring sensors. Detail that falls between sensors is not
recovered: it was never measured.
"""
import argparse, csv, functools, glob, os
import numpy as np

PITCH, ACTIVE, LENGTH, NOISE = 3.30, 1.23, 0.7 * 3.30, 1e-3           # mm, mm, mm, relative variance
CENTRES = (np.arange(4) - 1.5) * PITCH
HALF = 1.5 * PITCH + ACTIVE / 2                                       # image spans the outer edges of the outer sensors


def axis(n): return (np.arange(n) + .5) / n * 2 * HALF - HALF


@functools.lru_cache(64)
def weights(mask=0xffff, n=64, length=LENGTH):
    """(n*n, 16) matrix: image = weights @ readings. Bit i of mask = sensor i+1 is usable; unusable ones get weight 0."""
    ok = np.array([mask >> i & 1 for i in range(16)], bool)
    if not ok.any(): raise ValueError("no usable sensors")
    q = (np.arange(7) + .5) / 7 * ACTIVE - ACTIVE / 2                 # points across one sensor
    k = lambda d: np.exp(-d ** 2 / (2 * length ** 2))
    s = CENTRES[:, None] + q
    K1 = k(s[:, :, None, None] - s[None, None]).mean((1, 3))
    c1 = k(axis(n)[:, None, None] - s[None]).mean(2)
    K, c = np.kron(K1, K1)[np.ix_(ok, ok)], np.kron(c1, c1)[:, ok]     # row-major: sensor 1 is upper left
    m = int(ok.sum())
    A = np.ones((m + 1, m + 1)); A[:m, :m] = K + NOISE * np.eye(m); A[m, m] = 0      # weights sum to 1
    W = np.zeros((n * n, 16))
    W[:, ok] = np.linalg.solve(A, np.hstack([c, np.ones((n * n, 1))]).T).T[:, :m]
    return W


def upscale(values, valid=None, n=64):
    """16 readings (sensor 1..16) -> n x n image. valid: optional 16 booleans.
    Works on display brightness (value ** 1/2.2) and keeps each point within the range of the usable sensors around it:
    without both, a bright sensor next to a dark one creates false black patches. live.html does the same."""
    v = np.asarray(values, float).ravel(); ok = np.isfinite(v)
    if valid is not None: ok &= np.asarray(valid, bool).ravel()
    v = np.maximum(0, np.where(ok, v, 0)) ** (1 / 2.2)
    e = (weights(sum(1 << i for i in range(16) if ok[i]), n) @ v).reshape(n, n)
    i = np.clip(np.floor((axis(n) - CENTRES[0]) / PITCH).astype(int), 0, 2)
    lo, hi = np.zeros((3, 3)), np.zeros((3, 3))
    for r in range(3):
        for c in range(3):
            k = [j for j in (4 * r + c, 4 * r + c + 1, 4 * r + c + 4, 4 * r + c + 5) if ok[j]] or np.flatnonzero(ok)
            lo[r, c], hi[r, c] = v[k].min(), v[k].max()
    return np.clip(e, lo[np.ix_(i, i)], hi[np.ix_(i, i)]) ** 2.2


def scenes(n, rng, count=60):
    """SIMULATED test images: soft spots, edges, bars and the L, blurred by about 0.8 mm."""
    x, y = np.meshgrid(axis(n), axis(n)); soft = lambda d: 1 / (1 + np.exp(-d / .45))
    yield "L", np.maximum(soft(-HALF + 3.6 - x + 0), soft(y - HALF + 3.6))
    for i in range(count):
        a, o = rng.uniform(0, np.pi), rng.uniform(-3, 3); d = x * np.cos(a) + y * np.sin(a) - o
        yield "spot", np.exp(-((x - rng.uniform(-4, 4)) ** 2 + (y - rng.uniform(-4, 4)) ** 2) / (2 * rng.uniform(1.5, 3) ** 2))
        yield "edge", soft(d)
        yield "bar", soft(d + 1.8) * soft(1.8 - d)


def readings(img):
    m = [np.abs(axis(len(img)) - c) <= ACTIVE / 2 for c in CENTRES]
    return np.array([img[np.ix_(r, c)].mean() for r in m for c in m])


def newest_rates(path, seconds):
    rows = list(csv.DictReader(open(path)))
    use, t = [], 0.0
    for r in reversed(rows):
        if use and (r["vcc_set"], r["vth_set"]) != (use[0]["vcc_set"], use[0]["vth_set"]): break
        use.append(r); t += float(r["seconds"])
        if t >= seconds: break
    if not use: raise SystemExit("log has no data: " + path)
    hz = np.array([sum(float(r[f"PD{i}_edges"] or "nan") for r in use) / t for i in range(1, 17)])
    bad = {f.split(":")[0] for r in use for f in r["flags"].split(";") if "stuck_high" in f or "mostly_high" in f or "invalid" in f}
    return hz, np.array([f"PD{i}" not in bad for i in range(1, 17)]) & np.isfinite(hz), t


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("log", nargs="?"); p.add_argument("--seconds", type=float, default=5); p.add_argument("--size", type=int, default=256)
    a = p.parse_args()
    if a.log == "selftest":
        assert np.allclose(upscale(np.full(16, 7.)), 7) and np.allclose(weights().sum(1), 1)
        assert upscale(np.eye(16)[1]).argmax() % 64 < 32 and upscale(np.eye(16)[1]).argmax() // 64 < 12      # sensor 2: top, left half
        v = 5 + np.arange(16.); assert abs(readings(upscale(v, n=256)) / v - 1).max() < .06                 # agrees with every sensor
        spike = np.full(16, 5.); spike[6] = 200; assert upscale(spike).min() > 4.99                          # no false black patches
        hole = np.ones(16); hole[5] = np.nan; assert np.allclose(upscale(hole), 1)                           # filled from neighbours
        near = np.abs(axis(128)[:, None] - CENTRES).argmin(1)
        f = np.clip((axis(128) - CENTRES[0]) / PITCH, 0, 3); i = np.minimum(f.astype(int), 2); B = np.zeros((128, 4))
        B[np.arange(128), i] = 1 - f + i; B[np.arange(128), i + 1] = f - i
        E = {}
        for kind, img in scenes(128, np.random.default_rng(1)):
            img = .03 + .97 * img; r = readings(img); g = r.reshape(4, 4)
            for name, e in [("blocks", g[np.ix_(near, near)]), ("bilinear", B @ g @ B.T), ("upscale", upscale(r, n=128))]:
                E.setdefault(name, {}).setdefault(kind, []).append(np.sqrt(((np.clip(e, 0, 1) ** (1 / 2.2) - img ** (1 / 2.2)) ** 2).mean()))
        assert np.mean(sum(E["upscale"].values(), [])) < .6 * np.mean(sum(E["bilinear"].values(), []))
        print("RMS error of displayed brightness, SIMULATED scenes (0 = perfect, full scale 1)")
        for name, d in E.items(): print(f"  {name:<20}", "  ".join(f"{k} {np.mean(v):.3f}" for k, v in d.items()), f"  mean {np.mean([np.mean(v) for v in d.values()]):.3f}")
        raise SystemExit("estimate selftest OK")
    here = os.path.dirname(os.path.abspath(__file__))
    path = a.log or max(glob.glob(os.path.join(here, "runs", "live_*.csv")), key=os.path.getmtime)
    hz, ok, t = newest_rates(path, a.seconds)
    if not ok.any(): raise SystemExit("no usable sensors in the log")
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    img = upscale(hz, ok, a.size); out = os.path.splitext(path)[0] + "_estimate"; k = 1
    while os.path.exists(f"{out}_{k}.png"): k += 1
    plt.imsave(f"{out}_{k}.png", (img / max(img.max(), 1e-9)) ** (1 / 2.2), cmap="gray", vmin=0, vmax=1)
    print(f"{a.size}x{a.size} estimate from {t:.0f} s of data, brightest {img.max():.1f} Hz -> {out}_{k}.png")
