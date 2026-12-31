"""Additional numerical checks and narrower rate search on V1."""
import numpy as np
from model import *
from simulate import events,decode
def narrow(t,tick):
    t=np.rint(t/tick)*tick
    if len(t)<2 or (len(t)-1)/(t[-1]-t[0]) <= 3.6: return np.nan,0
    rate=np.diff(np.interp(np.arange(t[0],t[-1],.05),t,np.arange(len(t))))/.05
    power=abs(np.fft.rfft((rate-rate.mean())*np.hanning(len(rate)),1200)[45:109])**2
    return 45+np.argmax(power), power.max()/(np.median(power)+1e-25)
def run():
    ns=48
    cfg=[('LED',500,100,.05),('LED',500,100,0),('LED',500,10,.05),('sun',5000,100,0)]
    def arr(k):return np.repeat([x[k] for x in cfg],ns*2)
    photo=np.repeat([light(s)*l*.25 for s,l,*_ in cfg],ns*2)
    bpm=np.tile(np.random.default_rng(718).uniform(55,105,ns),len(cfg)*2)
    pulse=np.tile(np.repeat([.005,0],ns),len(cfg))
    z=np.zeros_like(photo)
    for dt in [.001,.00025]:
        out=events(photo,arr(2)*1e-9+PAR,z+1,pulse,arr(3),z,bpm,z+1,seed=501,dt=dt)
        for j,(s,l,c,fl) in enumerate(cfg):
            ts=out[2*ns*j:2*ns*(j+1)]
            for tick in [10,500]:
                est,conf=np.array([narrow(t,tick*1e-6) for t in ts]).T
                pos=(conf>=20)
                n=np.sum((abs(est[:ns]-bpm[:ns])<=3)&pos[:ns])
                yield dict(source=s,lux=l,cm_nF=c,flicker=fl,step_ms=dt*1e3,tick_us=tick,
                           n=ns,recovered=n,false_on_null=pos[ns:].sum())
if __name__=='__main__':
    save('check.csv',run())
