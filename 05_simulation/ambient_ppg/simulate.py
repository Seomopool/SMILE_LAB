"""Deterministic Monte Carlo for a single stationary finger. Run with numpy 2 and matplotlib."""
import numpy as np
from model import HERE, light, state, save, spectra, V, BG, PAR, DEAD, DARK, ENERGY, BASE, bench

def measured_jitter():
    path=HERE/'../../04_nanoeye/runs/vcc_down_20261229_144141_covered.npz'
    x=np.load(path)['1.000']
    data=[]
    for j,s in enumerate(x.T):
        edges=np.flatnonzero(np.diff((s>.5).astype(int))>0)
        dt=np.diff(edges)*500.
        data.append(dict(raw_channel=j,intervals=len(dt),mean_us=dt.mean(),sd_us=dt.std(ddof=1),
                         CV_pct=dt.std(ddof=1)/dt.mean()*100))
    save('covered.csv',data)
    print('Median covered SD (us) and CV (%)',*[np.median([d[k] for d in data]) for k in ('sd_us','CV_pct')])

def static():
    save('sensitivity.csv',(dict(source=s,lux=l,cm_nF=c,coupling=k,tissue=t,covered_scale=b,band=a,
        **state(l,s,c,k,t,b,band=a)) for s in spectra for l in [0,50,100,300,500,1000,2000,5000,10000,30000,100000]
        for c in [100,33,10,3.3,1,.47,.1] for k in [.025,.25,1] for t in [0,1,2] for b in [0,1]
        for a in ['full','IR','940']))
    results=[]
    for s in spectra:
        for c in [100,33,10,3.3,1,.47,.1]:
            for b in [0,1]:
                for r,loss in [(10,0),(1,50),(.1,500)]:
                    for f in [0,5,20,100,200]:
                        for band in ['full','IR','940']:
                            R=r*1e9
                            minimum=V/R if f==0 else V/R/(-np.expm1(-(1/f-DEAD)/((c*1e-9+PAR)*R)))
                            req=max(minimum+loss*1e-12-b*BG,0)
                            scale=light(s,band=band)*.25
                            results.append(dict(source=s,band=band,cm_nF=c,covered_scale=b,shunt_Gohm=r,
                                loss_pA=loss,target_Hz=f,required_nA=req*1e9,
                                lux_at_25pct=req/scale if scale else (0 if req==0 else 'unmodeled')))
    save('thresholds.csv',results)
    measured_jitter()

# Time series in continuous seconds. Under constant current integrate C dV/dt = I - V/R
# exactly within each block. dt below reset duration guarantees <= 1 edge per block.
def events(photo, cap, bg, amp, flick, motion, bpm, noise, seed=314, T=20., dt=.001, *, channels=1, phase_out=None):
    rng=np.random.default_rng(seed)
    n=len(photo)
    assert dt < DEAD-50e-6
    tau=cap*1e9
    level=V*rng.uniform(size=n)
    start=np.zeros(n)
    threshold=np.full(n,V)
    phase,phase2,phase3=rng.uniform(0,2*np.pi,(3,n))
    move_hz=rng.uniform(.85,2.2,n)
    # Optional groups observe the same pulse, flicker and shadow, with independent pixel noise.
    if channels > 1:
        assert n % channels == 0
        for a in (phase, phase2, phase3, move_hz):
            a[:] = np.repeat(a[::channels], channels)
    if phase_out is not None:
        phase_out[:] = phase
    f=bpm/60
    times=np.full((n,int(T/(DEAD-50e-6))+2),np.nan)
    counts=np.zeros(n,int)
    # Interpolate 10 Hz control points for small changes in light level.
    y=rng.normal(size=n)
    for k in range(round(T/dt)):
        t=k*dt
        frac=(t*10+1e-8)%1
        if frac<1e-7: x,y=y,rng.normal(size=n)
        mid=2*np.pi*(t+dt/2)
        env=1+noise*(.002*(x+(y-x)*frac))+motion*np.sin(mid*move_hz+phase3)
        incident=photo*(1-amp*np.sin(mid*f+phase))*env*(1+flick*np.sin(120*mid+phase2))
        asymptote=(incident+BG*bg-50e-12)*1e9
        dur=np.maximum(0,t+dt-np.maximum(t,start))
        end=level-(asymptote-level)*np.expm1(-dur/tau)
        hit=np.flatnonzero(end>=threshold)
        if len(hit):
            h=hit
            remain=(threshold[h]-level[h])/(asymptote[h]-level[h])
            edge=np.maximum(t,start[h])-tau[h]*np.log1p(-remain)
            times[h,counts[h]]=edge
            counts[h]+=1
            # Reset jitter, cycle variation, kT/C, approximate shot noise at sampled charge.
            start[h]=edge+DEAD+noise[h]*np.clip(rng.normal(0,5e-6,len(h)),-50e-6,50e-6)
            var=(.002*V)**2+(1.38e-23*300+1.602e-19*V)/cap[h]
            threshold[h]=V+noise[h]*rng.normal(size=len(h))*np.sqrt(var)
            end[h]=0
        level=np.maximum(0,end)
    return [row[:m].copy() for row,m in zip(times,counts)]

def decode(t, tick):
    # Require coverage of full 45–150 bpm search band. Reconstruct integrated phase
    # on a uniform grid, then use the phase difference over 50 ms as a rate.
    t=np.rint(t/tick)*tick
    if len(t)<2 or (len(t)-1)/(t[-1]-t[0]) <= 5: return np.nan,0
    x=np.arange(t[0],t[-1],.05)
    rate=np.diff(np.interp(x,t,np.arange(len(t))))/.05
    centered=rate-rate.mean()
    # Long enough to resolve 1 bpm steps. Interpolation does not add data.
    power=abs(np.fft.rfft(centered*np.hanning(len(rate)),1200)[45:151])**2
    peak=np.argmax(power)
    return 45+peak,power[peak]/(np.median(power)+1e-25)

N=64
cases=[]
def add(source,lux,c,*,kind='main',bg=1,coupling=.25,amp=.005,fl=None,motion=0,band='full',noise=1):
    cases.append(dict(group=kind,source=source,lux=lux,cm_nF=c,bg=bg,coupling=coupling,peak=amp,
        flicker=(.05 if source=='LED' else 0) if fl is None else fl,motion=motion,band=band,noise_scale=noise))

for s,l in [('LED',100),('LED',300),('LED',500),('LED',1000),('sun',500),('sun',2000),('sun',5000),('sun',10000),('sun',100000)]:
    for c in [100,33,10,3.3,1,.1]: add(s,l,c)
for s,l,c in [('LED',500,10),('LED',500,1),('sun',5000,100),('sun',5000,10)]:
    for k,kw in [('quiet',dict(fl=0)),('weak',dict(amp=.001)),('strong',dict(amp=.01)),('low coupling',dict(coupling=.025)),
                 ('high coupling',dict(coupling=1)),('motion',dict(motion=.01)),('IR',dict(band='IR')),('940',dict(band='940')),
                 ('no background',dict(bg=0)),('more jitter',dict(noise=3))]:
        add(s,l,c,kind=k,**kw)
for c in [.1,.47,1,3.3,10]:
    add('LED',500,c,kind='clean build',bg=0,fl=0)
    add('LED',500,c,kind='clean build + flicker',bg=0)
def evaluate():
    rng=np.random.default_rng(574)
    rates=rng.uniform(55,115,N)
    results=[]
    for off in range(0,len(cases),10):
        group=cases[off:off+10]
        def vec(k):
            return np.repeat([a[k] for a in group],2*N)
        photo=np.repeat([a['lux']*a['coupling']*light(a['source'],band=a['band']) for a in group],2*N)
        amps=vec('peak')*np.tile(np.r_[np.ones(N),np.zeros(N)],len(group))
        t=events(photo,vec('cm_nF')*1e-9+PAR,vec('bg'),amps,vec('flicker'),vec('motion'),
                 np.tile(rates,2*len(group)),vec('noise_scale'),seed=2718+off)
        for idx,a in enumerate(group):
            tt=t[2*N*idx:2*N*(idx+1)]
            for tick in [10,100,500]:
                bpm,score=np.array([decode(row,tick*1e-6) for row in tt]).T
                ok=score>=20
                hit=(abs(bpm[:N]-rates)<=3)&ok[:N]
                results.append(dict(**a,tick_us=tick,n=N,mean_Hz=np.mean([len(z)/20 for z in tt[:N]]),
                    recovered=hit.sum(),wrong=ok[:N].sum()-hit.sum(),abstain=N-ok[:N].sum(),
                    false_on_null=ok[N:].sum()))
        print(off+len(group),'cases',flush=True)
    save('recovery.csv',results)
def test():
    c=np.array([100.,10.,1.,.1])*1e-9+PAR
    z=np.zeros(4)
    rows=events(np.full(4,light('LED')*125),c,z+1,z,z,z,z,z,T=1)
    for x,t in zip([100,10,1,.1],rows):
        assert np.max(abs(np.diff(t)-1/state(500,'LED',x)['rate_Hz']))<1e-10
    assert len(events(z,c,z,z,z,z,z,z,T=.1)[0])==0
    assert abs((BASE+16*ENERGY*float(bench['lit_mean_Hz']))*1e6-float(bench['lit_uW']))<1e-5
    assert state(50,'LED',1,bg=0)['rate_Hz']==0
    assert abs(light('LED',None)*1e12-1694)<2
    print('Static period, dark, unreachable, bare light and VCC checks passed.')
if __name__=='__main__':
    test()
    static()
    evaluate()
