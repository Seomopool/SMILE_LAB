"""Spectral plausibility check using *antihelix* data only. Run with NumPy 2."""
from pathlib import Path
import io
import subprocess
import sys
import numpy as np
from model import nm, eye, led, response, save, state, DEAD
# CIE 015:2018, Table 12, DOI 10.25039/CIE.DS.vgssnyfg, CC BY-SA 4.0.
URL = 'https://files.cie.co.at/Publications-datasets/CIE_illum_LEDs.csv'
# Approximate visual read-offs of solid curves in Merrick & Hayes, HP Journal
# Oct 1976 p6 Fig 4. No data for the fleshy lobe are assumed here.
CURVES = {'B': [.06,.095,.13], 'A': [.27,.305,.285]}
def estimate(data):
    w, *lamps = np.loadtxt(io.BytesIO(data),delimiter=',').T
    assert np.array_equal(w,np.arange(380,781,5))
    assert np.allclose(lamps[2],led[:len(w)])
    red = w>=650
    R = np.interp(w,nm,response)
    for idx,sp in enumerate(lamps[:5],1):
        weight = sp*R
        total = np.trapezoid(weight,w)
        share = np.trapezoid(weight[red],w[red])/total
        direct = 500*1.51e-6*total/(683*np.trapezoid(sp*np.interp(w,nm,eye),w))
        for sub,points in CURVES.items():
            tr=np.interp(w[red],[650,700,800],points)
            transfer=np.trapezoid(weight[red]*tr,w[red])/total
            assert share*min(points)<=transfer<=share*max(points)
            yield dict(lamp='B'+str(idx),HP_curve=sub,bare_nA_500lx=round(direct*1e9,2),
                fraction_red_pct=round(100*share,3),red_mean_T_pct=round(100*transfer/share,3),
                contribution_pct=round(100*transfer,3),half_collection_pct=round(50*transfer,3),
                quarter_collection_pct=round(25*transfer,3),relative_collection_for_1pct=round(.01/transfer,3),
                red_nA_500lx=round(transfer*direct*1e9,3))
def drive(f):
    return f/(1-DEAD*f)
if __name__=='__main__':
    raw=Path(sys.argv[1]).read_bytes() if len(sys.argv)>1 else subprocess.check_output(['curl','-fsSL','--max-time','20',URL])
    save('ear_led.csv',estimate(raw))
    # Sanity check for the same-pixel calibration under constant reset.
    for c in (100,10):
        dark,bare,clip=[state(500,'LED',c,curve=None,coupling=x)['rate_Hz'] for x in (0,1,.01)]
        est=(drive(clip)-drive(dark))/(drive(bare)-drive(dark))
        assert abs(est-.01)<.00001
        print(c,'nF, dark/bare/1% rates (Hz)',dark,bare,clip,'estimated ratio',est)
