"""Check the inexpensive time-domain model against ngspice small-signal sweep."""
import csv,numpy as np
from replay import root,channel
dest=root/'validation/analog'
f,z=np.loadtxt(dest/'gain.csv',skiprows=1,delimiter=',').T
rows=[]
for hz in (40/60,.8,1,1.2,1.5,1.8,2,2.4,2.5,2.75,3,4,5,8,10):
    s=2j*np.pi*hz
    tau=.2/(1/2.2+1/4.7)
    h=47e6/(1+s*.03196)*(s*tau)/(1+s*tau)
    rel=-h*(100/2.2)/(1+s*.033)**2
    ref=(1+h/4.7e6+s*100e-9*rel)/(1/600e3+s*1e-6)
    ng=np.interp(hz,f,z)
    fs=125;t=np.arange(30*fs)/fs
    _,v=channel(.001*np.sin(2*np.pi*hz*t),8.47,fs,np.random.default_rng(1),analog_only=True)
    fit=np.stack([np.ones_like(t),np.cos(2*np.pi*t*hz),np.sin(2*np.pi*t*hz)],axis=1)
    a,b,c=np.linalg.lstsq(fit[10*fs:],v[10*fs:],rcond=None)[0]
    discrete=np.hypot(b,c)/8.47e-12
    rows.append(dict(Hz=hz,stiff_REF_Gohm=abs(rel)*1e-9,moving_REF_Gohm=abs(rel+ref)*1e-9,ngspice_Gohm=ng*1e-9,
                     replay125_Gohm=discrete*1e-9,replay_error_pct=100*(discrete/ng-1)))
    if hz<=2.75:assert abs(discrete/ng-1)<.04,(hz,rows[-1])
print('Max difference 40 to 165 bpm at tested points, %',max(abs(v['replay_error_pct']) for v in rows if v['Hz']<=2.75))
with (dest/'transfer.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
