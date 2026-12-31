"""Map assigned weak sinusoidal contrast to C SNN output across usable DC. This is not a physical limit of detection."""
import numpy as np
from replay import FS,make,replay,stats,save
from itertools import product
amps=[0,.005,.01,.015,.02,.025,.03,.04,.05,.075,.1,.15,.2]
dc=[1.0,1.694,2.,3.,4.235,6.,8.47,12.,16.94,20.,24.,35.]
rates=[48,72,120,150]
def sweep():
    rows=[];all_rows=[]
    t=np.arange(30*128)/128
    for na,pct in product(dc,amps):
        every=[];alltruth=[]
        for bpm in rates:
            pred=[];truth=[]
            # Matched random draws across contrasts for the same rate.
            rng=np.random.default_rng(3081+bpm)
            for i in range(8):
                tone=pct/100*np.sin(2*np.pi*t*bpm/60+rng.uniform(0,2*np.pi))
                adc=make(tone,tone*0,128,rng,na,tol=True,ratio=rng.uniform(.9,1.1))
                x=replay(adc)[12*FS::FS,5]
                pred.extend(x);truth.extend([bpm]*len(x))
            def line(b,y,x):
                q=stats(np.array(y),np.array(x))
                if not pct:q.update(median_error='',mae='',within3_all_pct='',bad10='')
                return dict(dc_nA=na,peak_pct=pct,ac_pA=round(na*pct*10,4),bpm=b if pct else 0,**q)
            rows.append(line(bpm,truth,pred))
            every.extend(pred);alltruth.extend(truth)
        all_rows.append(line('all',alltruth,every))
    save('sensitivity_by_rate.csv',rows);save('sensitivity.csv',all_rows)
    for na in dc:
        good=[r for r in all_rows if r['dc_nA']==na and r['peak_pct'] and r['within3_all_pct']>=95]
        false=[r for r in all_rows if r['dc_nA']==na and not r['peak_pct']][0]['reports']
        print('DC nA',na,'first tested contrast % at >=95% within 3 bpm',good[0]['peak_pct'] if good else 'none','null reports',false)
if __name__=='__main__':sweep()
