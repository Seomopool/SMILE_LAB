"""End-to-end tests of the compiled firmware detector. No raw human recordings are redistributed."""
import sys,csv,ctypes as ct,tempfile,subprocess,hashlib
from pathlib import Path
import numpy as np
from scipy import signal as sp
root=Path(__file__).resolve().parents[1]; dest=root/'validation'/'signal'
dest.mkdir(exist_ok=True,parents=True)
tmp=tempfile.TemporaryDirectory()
dll=tmp.name+'/snn.so'
subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-o',dll,'snn.c','host.c'],cwd=root/'firmware',check=True)
lib=ct.CDLL(dll); lib.replay.argtypes=[ct.c_void_p,ct.c_size_t,ct.c_int,ct.c_void_p];lib.replay.restype=None
FS=32
def replay(adc,off=False):
    adc=np.ascontiguousarray(adc,dtype=np.int16)
    assert adc.shape==(len(adc),4)
    raw=np.zeros((len(adc),14),dtype=np.uint8)
    lib.replay(adc.ctypes.data,len(adc),int(off),raw.ctypes.data)
    assert np.all(raw[:,1]==0xa1) and np.all(raw[:,1:].sum(1)%256==0)
    assert np.all((raw[:,2]==1)==(raw[:,5]!=0))
    return raw
def save(name,rows):
    with (dest/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def filt(x,f0,fs,high=False):
    num,den=sp.bilinear([1,0] if high else [2*np.pi*f0],[1,2*np.pi*f0],fs)
    return sp.lfilter(num,den,x,zi=sp.lfilter_zi(num,den)*x[0])[0]
def channel(mod,na,fs,rng,tol=False,analog_only=False):
    # Positive mod = fractional light loss, no time compression.
    # Input waveform is baseband. Residual 120 Hz ripple is applied at the ADC.
    def part(n,std):return n*rng.uniform(1-std,1+std) if tol else n
    r3=part(47e6,.01); r4=part(2.2e6,.01); r5=part(100e6,.01)
    f0=lambda r,c:1/(2*np.pi*r*part(c,.05))
    t=np.arange(len(mod))/fs
    vref=.88+na*.0006
    delta=filt(na*1e-9*r3*mod,f0(r3,680e-12),fs)
    light=np.clip(vref+na*1e-9*r3-delta,.01,2.19)
    r8=part(4.7e6,.01)
    swing=filt(-light,f0(1/(1/r4+1/r8),200e-9),fs,True)*r5/r4
    drive=np.clip(vref+filt(swing,f0(r5,330e-12),fs),.01,2.19)
    r6=part(330e3,.01); c6=part(100e-9,.05)
    ppg=filt(drive,1/(2*np.pi*r6*c6),fs)
    # Relative to the moving REF node. C6 returns current to the 600 kohm
    # divider so Vref includes a high-passed fraction of the output voltage.
    # R8 also returns HP current. Include light-current injection into REF.
    rb=600e3;cb=part(1e-6,.10)
    fc=1/(2*np.pi*rb*cb)
    iref=-na*1e-9*mod-swing*(r4/r5)/r8
    ripple=rb*filt(iref,fc,fs)+(c6/cb)*filt(ppg,fc,fs,True)
    light=np.clip(light+ripple,.01,2.19);ppg=np.clip(ppg+ripple,.01,2.19)
    if analog_only:return light,ppg
    x=np.arange(0,t[-1],1/FS)
    light=np.interp(x,t,light)
    ppg=np.interp(x,t,ppg)
    phase=rng.uniform(0,6.28);flick=2*np.pi*120*x+phase
    light+=.00082*na/8.47*np.sin(flick)
    ppg+=.000067*na/8.47*np.sin(flick)
    # 0.2 mV electronics + shot, 0.60 mV input-referred ADC noise (assumptions)
    ppg+=rng.normal(0,.0002,len(x))
    code=np.stack([light,ppg],axis=1)+rng.normal(0,.0006,(len(x),2))
    return np.clip(np.rint(code*4096/2.4),0,4095).astype(np.int16)
def make(mod,shadow,fs,rng,na=8.47,ref_shadow=None,tol=False,ratio=1.0):
    a=channel(mod+shadow,na,fs,rng,tol)
    b=channel(shadow if ref_shadow is None else ref_shadow,na*ratio,fs,rng,tol)
    return np.column_stack((a,b))
def median(x):return round(float(np.median(x)),3) if len(x) else ''
def stats(truth,pred):
    ok=(pred>0)
    err=abs(pred[ok]-truth[ok])
    return dict(seconds=len(pred),reports=int(sum(ok)),coverage_pct=round(100*np.mean(ok),2),
                median_error=median(err),mae=round(float(err.mean()),3) if len(err) else '',
                within3_all_pct=round(100*np.sum(err<=3)/len(pred),2) if len(pred) else '',
                bad10=int(sum(err>10)))
def smoke():
    off=np.zeros((30*FS,4),np.int16)
    assert not replay(off)[:,5].any()
    for val in (0,1498,3520,4010):
        assert not replay(off+val)[:,5].any()
    # Real ngspice waveforms replayed after periodic extension to settle the detector.
    rows=[]
    for case in ['Nominal','Flicker','Strong']:
        def arr(which):
            a=np.loadtxt(root/'validation'/'analog'/(which+'.csv'),delimiter=',',skiprows=1)
            return np.array([np.interp(3+np.arange(5*FS)/FS,a[:,0],v) for v in a.T[1:3]]).T
        data=np.tile(np.c_[arr(case),arr('Flicker')],(8,1))
        adc=np.rint(data*4096/2.4)
        y=replay(adc)
        r=y[15*FS:]
        rows.append(dict(case=case,seconds=25,spikes=int(sum(r[:,0].astype(int))),valid_pct=round(np.mean(r[:,2]==1)*100,1),median_bpm=int(np.median(r[:,5]))))
        if case=='Flicker':assert not r[:,5].any()
        else:assert abs(np.median(r[:,5])-72)<=2
    save('spice_replay.csv',rows)
def synthetic():
    rng=np.random.default_rng(20261231);fs=128
    t=np.arange(fs*45)/fs
    rows=[]
    # 60, 90 and 120 are not assumed by the algorithm.
    for case,amp,na,shadow,mismatch in [
        ('stationary',.001,8.47,0.,1.),('half contrast',.0005,8.47,0.,1.),('dim',.001,1.694,0.,1.),
        ('shadow matched',.001,8.47,.001,1.),('shadow 20pct mismatch',.001,8.47,.001,.8),
        ('large shadow',.001,8.47,.010,.9),('bright overload',.001,35.,0.,1.),
        ('null',0.,8.47,0.,1.),('null shared shadow',0.,8.47,.001,1.),
        ('null local motion',0.,8.47,.001,0.)]:
        preds=[[],[]];truth=[]
        for j in range(64):
            rate=rng.uniform(50,146)
            tone=np.sin(2*np.pi*t*rate/60+rng.uniform(0,6.28))
            drift=shadow*np.sin(2*np.pi*t*rng.uniform(.82,2.25)+rng.uniform(0,6.28))
            data=make(amp*tone,drift,fs,rng,na,drift*mismatch,True,rng.uniform(.78,1.23))
            for k in (0,1):
                pred=replay(data,k)[12*FS::FS,5]
                preds[k].extend(pred)
            truth.extend([rate if amp else 0]*len(pred))
        for k,p in enumerate(preds):
            row=stats(np.array(truth),np.array(p))
            if amp==0:
                row.update(median_error='',mae='',within3_all_pct='',bad10='')
            rows.append(dict(case=case,reference='disabled' if k else 'enabled',trials=64,**row))
    save('synthetic.csv',rows)
    for r in rows[::2]:print(r['case'],r['coverage_pct'],r['mae'],r['within3_all_pct'])
def public(cache,limit=53):
    rows=[];trial=[];sw=[]
    for i in range(1,limit+1):
        def load(s,column):
            f=cache/f'bidmc_{i:02d}_{s}.csv'
            with f.open() as fh:
                names=[x.strip() for x in next(csv.reader(fh))]
                assert names.count(column)==1,(f,names)
                return np.loadtxt(fh,delimiter=',',usecols=(0,names.index(column)),dtype=float,converters=lambda s:float(s) if s.strip() not in ('','NA') else np.nan)
        sig=load('Signals','PLETH');mon=load('Numerics','HR')
        a=sig[:,1]
        assert np.isfinite(a).all(),i
        assert len(a)>=60000 and len(mon)==481
        assert np.max(abs(sig[:,0]-np.arange(len(a))/125))<.01
        # Record 23 numerics begin at -1 s. Join on time, never row index.
        assert np.all(np.diff(mon[:,0])==1),i
        amp=(np.percentile(a,95)-np.percentile(a,5))/2
        if amp<1e-8:raise ValueError(i)
        a=(a-a.mean())/amp
        rng=np.random.default_rng(995+i)
        adc=make(.001*a,np.zeros_like(a),125,rng)
        q=replay(adc)
        # Evaluate per second from 12 s to 479 s against monitor HR, no label shifting.
        k=np.arange(12,480)
        pos=np.searchsorted(mon[:,0],k)
        assert np.array_equal(mon[pos,0],k),i
        target=mon[pos,1]
        use=np.isfinite(target)&(target>0)
        y=q[k*FS,5].astype(float)
        rows.append(dict(record=i,numeric_start_s=int(mon[0,0]),missing_hr=int(sum(~use)),split='development' if i<=10 else 'held_out',**stats(target[use],y[use])))
        trial.extend([(i,v,w) for v,w in zip(target[use],y[use])])
        # Compare identical frames with and without event inhibition. No retuning.
        no_ref=replay(adc,True)[k*FS,5].astype(float)
        sw.extend([(i,v,w) for v,w in zip(target[use],no_ref[use])])
    save('bidmc_records.csv',rows)
    idx,a,b=np.asarray(trial).T
    other=np.asarray(sw)[:,2]
    result=[];ablate=[]
    for tag,keep in [('development',idx<=10),('held_out',idx>10),('all',idx>0)]:
        if keep.any():
            result.append(dict(group=tag,records=len(set(idx[keep])),**stats(a[keep],b[keep])))
            ablate.append(dict(group=tag,records=len(set(idx[keep])),**stats(a[keep],other[keep])))
    save('bidmc_no_reference.csv',ablate)
    save('bidmc_summary.csv',result);print(result)
if __name__=='__main__':
    smoke();synthetic()
    if len(sys.argv)>1:public(Path(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else 53)
