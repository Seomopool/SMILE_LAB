"""Required light transfer for an LED-free earlobe clip. No assumed ear transmission curve."""
import numpy as np
from model import light, state, PAR, save
from simulate import events, decode

def scenarios():
    for s,lx in [('LED',500),('sun',5000)]:
        for transfer in [.001,.003,.01,.03]:
            for c in [100,10,3.3]:
                yield s,lx,transfer,c,.005,0
    for amp,motion in [(.001,0),(.002,0),(.005,.01)]:
        for s,lx,c in [('LED',500,10),('sun',5000,100)]:
            yield s,lx,.01,c,amp,motion
    for s,lx,c in [('LED',100,10),('LED',200,10),('LED',300,10),('sun',500,100)]:
        yield s,lx,.01,c,.005,0
def run(n=48):
    b=np.random.default_rng(704).uniform(55,115,n)
    cases=list(scenarios())
    for off in range(0,len(cases),12):
        batch=cases[off:off+12]
        static=[state(l,s,c,coupling=k,curve=None) for s,l,k,c,_,_ in batch]
        def repeat(xs):return np.repeat(xs,2*n)
        currents=repeat([a['photo_nA']*1e-9 for a in static])
        ones=np.ones_like(currents)
        caps=repeat([r[3] for r in batch])*1e-9+PAR
        peak=repeat([r[4] for r in batch])*np.tile(np.repeat([1,0],n),len(batch))
        flick=repeat([.05 if r[0]=='LED' else 0 for r in batch])
        move=repeat([r[5] for r in batch])
        t=events(currents,caps,ones,peak,flick,move,np.tile(b,2*len(batch)),ones,seed=2500+off)
        for i,(s,l,k,c,a,m) in enumerate(batch):
            st=static[i]
            series=t[2*i*n:2*(i+1)*n]
            assert abs(np.mean([len(q)/20 for q in series])-st['rate_Hz']) < .1
            for tick in [10,500]:
                rate,quality=np.array([decode(q,tick*1e-6) for q in series]).T
                accepted=quality>=20
                hits=np.sum(accepted[:n] & (abs(rate[:n]-b)<=3))
                yield dict(source=s,local_lux=l,effective_transfer_pct=k*100,cm_nF=c,
                    peak_pct=a*100,periodic_shadow_pct=m*100,tick_us=tick,
                    photo_nA=round(st['photo_nA'],4),spikes_s=round(st['rate_Hz'],3),
                    VCC_uW_one_active_15_covered=round(st['VCC_uW_one_active_15_covered'],3),
                    trials_per_arm=n,correct=hits,wrong=accepted[:n].sum()-hits,
                    abstained=n-accepted[:n].sum(),false_on_null=accepted[n:].sum())
if __name__=='__main__':
    save('ear.csv',run())
