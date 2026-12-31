"""Use: python simulation/spice.py /path/to/OPA2379.LIB. Vendor archive https://www.ti.com/lit/zip/sbom496"""
import sys,re,subprocess,tempfile
from pathlib import Path
import numpy as np
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parents[1]
dest=root/'validation'/'analog'
dest.mkdir(parents=True,exist_ok=True)
deck=Path(__file__).with_name('eye.cir').read_text()
parts={'Nominal':{},'Low':{'abstol=1e-15 reltol=1e-6 vntol=1e-8':'method=gear maxord=2 abstol=5e-15 reltol=2e-5 vntol=1e-7','8.47n':'1.694n','8.47p':'1.694p','423.5p':'84.7p'},
       'Strong':{'8.47p':'42.35p'},'Flicker':{'8.47p':'0'},'Motion':{'8.47p':'84.7p','1.2)':'1.4)'},
       'Step':{'SIN(0 8.47p 1.2)':'PULSE(0 -423.5p 4 .01 .01 50 100)','0.25m 8':'0.25m 10'},
       'Overload':{'8.47n':'35n','8.47p':'35p','423.5p':'1.75n'}}
def run(case):
    cfg=deck
    for k,v in parts[case].items():cfg=cfg.replace(k,v)
    with tempfile.TemporaryDirectory() as tmp:
        q=Path(tmp)
        (q/'OPA2379.LIB').write_bytes(Path(sys.argv[1]).read_bytes())
        (q/'s.cir').write_text(cfg)
        cp=subprocess.run(['ngspice','-b','s.cir'],cwd=q,capture_output=True,errors='replace',timeout=600)
        log=cp.stdout+cp.stderr
        if cp.returncode or any(t in log for t in ('aborted','Error:','failed!')):
            print(log[-1000:]);raise RuntimeError(case)
        entries={k:float(x) for k,x in re.findall(r'^(v\(\w+\)|i\(vreg\)|onoise_total) = ([-.0-9e+]+)',log,re.M)}
        f,z,_=np.loadtxt(q/'ac.dat',skiprows=1).T
        t,l,y,g,ref=np.loadtxt(q/'trace.dat',skiprows=1).T
        assert t[-1]>=7.999
        # Sinusoidal fit for the last 5 s. Values on clipped or step cases are diagnostics only.
        grid=np.arange(3,8,0.00025)
        y0=np.interp(grid,t,y)
        amp=lambda a:abs(np.mean(y0*np.exp(-2j*np.pi*a*grid)))*2e3
        current={'Low':1.694,'Overload':35}.get(case,8.47)*1e-9
        shot=np.sqrt(2*1.602176634e-19*current*np.trapezoid(z*z,f))
        noise=np.hypot(shot,entries['onoise_total'])
        if case=='Nominal':
            assert abs(amp(1.2)*1e-3/np.interp(1.2,f,z)/8.47e-12-1)<.02
            assert .012<amp(1.2)/1e3<.018 and 1.25<entries['v(light)']<1.31
            np.savetxt(dest/'gain.csv',np.c_[f,z],delimiter=',',header='Hz,ohm',comments='',fmt='%.8g')
            np.savetxt(dest/'noise.csv',np.loadtxt(q/'noise.dat',skiprows=1),delimiter=',',header='Hz,V_per_root_Hz',comments='',fmt='%.8g')
        np.savetxt(dest/(case+'.csv'),np.c_[t,l,y,g,ref][::20],delimiter=',',header='s,light,ppg,gain,ref',comments='',fmt='%.8g')
        recovery=''
        if case=='Step':
            after=np.flatnonzero((t>=4)&(abs(y-y[-1])>.003))
            recovery=round(t[after[-1]]-4,4) if len(after) else 0
        result={'case':case,**entries,'Z1p2_Gohm':np.interp(1.2,f,z)*1e-9,'shot_rms_mV':shot*1e3,'total_rms_mV':noise*1e3,
                'mV_pk_1p2':amp(1.2),'mV_pk_1p4':amp(1.4),'mV_pk_120':amp(120),'gain_min':g.min(),'gain_max':g.max(),
                'step_settle_s_3mV':recovery}
        # No periodic amplitude is meaningful during a step or a hard overload.
        if case in ('Step','Overload'):
            for k in ('mV_pk_1p2','mV_pk_1p4','mV_pk_120'):result[k]=''
        print(case,{k:round(float(v),5) for k,v in result.items() if k!='case' and v!=''},flush=True)
        return result
if __name__=='__main__':
    import csv
    with ThreadPoolExecutor(2) as pool:rows=list(pool.map(run,parts))
    with (dest/'summary.csv').open('w',newline='') as file:
        w=csv.DictWriter(file,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
