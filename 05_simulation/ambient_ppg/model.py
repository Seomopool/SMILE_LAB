"""LED-free NanoEye fingertip transmission, offline design study. SI units internally."""
from pathlib import Path
import csv
import numpy as np
HERE = Path(__file__).resolve().parent
def save(name, rows):
    rows = list(rows)
    with (HERE / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def table(name):
    return np.loadtxt(HERE / name, delimiter=',', skiprows=1).T

nm, eye, led, solar, response = table('optics.csv')
wl, *bounds = table('finger.csv')
spectra = {'LED':led, 'sun':solar}
def light(source, curve=1, band='full'):
    # Current per lux *at finger*, before geometry factor. Bands use incident broadband lux.
    sp = spectra[source]
    T = np.interp(nm, wl, bounds[curve]) * .01 if curve is not None else 1.
    bandpass = {'full':np.ones_like(nm), 'IR':nm>=800, '940':np.clip((10-abs(nm-940))/5+.5,0,1)}[band]
    return 1.51e-6 * np.trapezoid(sp*response*T*bandpass, nm)/(683*np.trapezoid(eye*sp,nm))

with (HERE/'../../04_nanoeye/analysis/vcc_20261229.csv').open() as f:
    bench = next(row for row in csv.DictReader(f) if float(row['set_V'])==1)
DEAD = float(bench['lit_width_ms'])*1e-3
V = .035
PAR = (13.4+20)*1e-12
DARK = float(bench['covered_mean_Hz'])
BG = 100e-9 * V / (1/DARK - DEAD)
ENERGY = float(bench['incremental_nJ'])*1e-9
BASE = float(bench['covered_uW'])*1e-6 - 16*DARK*ENERGY
def state(lux, source, cm_nf, coupling=.25, curve=1, bg=1, loss=50, r=1, band='full'):
    # loss in pA, r in Gohm. bg=1 transfers the V1 covered drive as constant current.
    photo = lux*light(source,curve,band)*coupling
    dc = photo + bg*BG - loss*1e-12
    cap = cm_nf*1e-9+PAR
    R = r*1e9
    def interval(i):
        if i<=V/R: return np.inf
        return DEAD-cap*R*np.log1p(-V/(i*R))
    period = interval(dc)
    f = 1/period
    delta = (period-interval(dc+.005*photo))*1e6 if f else None
    return dict(photo_nA=photo*1e9,pulse_peak_pA=photo*.005e12,rate_Hz=f,
                reset_fraction=f*DEAD,peak_shift_us=delta,
                VCC_uW_one_active_15_covered=(BASE+ENERGY*(15*DARK+f))*1e6,
                VCC_uW_16_equal=(BASE+ENERGY*16*f)*1e6)

if __name__=='__main__':
    print('V1 equivalent covered nA',BG*1e9)
    for s in spectra:
        print(s,'pA/lx',np.array([light(s,k) for k in [None,0,1,2]])*1e12)
        for b in ['full','IR','940']:
            print(s,b,light(s,band=b)*500*.25e9,'nA at 500 lux')
        for cm in [100,10,1,.1]:
            print(cm, state(500,s,cm))
