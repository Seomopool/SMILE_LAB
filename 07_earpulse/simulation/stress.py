"""Additional analog stress cases. Time-domain sine/step tests with the vendor model."""
import sys,tempfile,subprocess,csv
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
root=Path(__file__).resolve().parents[1]
dest=root/'validation/analog'
deck=Path(__file__).with_name('eye.cir').read_text().split('.control')[0]
# Transients are imposed at the common Link output. No attempt to model the regulator itself.
cases=[
('clean', '2.2','8.47p',''),
('rail 10mV 1.2Hz light steady','SIN(2.2 .01 1.2)','0',''),
('rail 50mV droop 2ms every 2.005s','PULSE(2.2 2.15 3.1 50u 50u 2m 2.005)','0',''),
('rail recovers from 1.90V','PWL(0 1.90 3 1.90 3.002 2.2)','0',''),
('1G rail to SUM static','2.2','8.47p','Rdirty rail sum 1g'),
('100M rail to SUM static','2.2','8.47p','Rdirty rail sum 100meg'),
('1G across both coupling caps','2.2','8.47p','Rdirty tia hp 1g'),
('10pA 1.2Hz electrical pickup light steady','2.2','0','Ipaint rail sum SIN(0 10p 1.2)'),
('LED 100Hz 5pct light steady','2.2','0',''),
('LED 127Hz 5pct light steady','2.2','0',''),
('light turns on from darkness','2.2','0','')]
def run(test):
    case,rail,pulse,extra=test
    cfg=deck.replace('DC 2.2\n',rail+'\n').replace('8.47p',pulse)
    if case.startswith('LED'):cfg=cfg.replace('423.5p 120', '423.5p '+case[4:7])
    else:cfg=cfg.replace('423.5p 120','0 120')
    if case.startswith('light turns'):cfg=cfg.replace('DC 8.47n AC 1','PULSE(0 8.47n 3 1m 1m 20 40)')
    step=case.startswith(('rail recovers','light turns'))
    cfg+='\n'+extra+'\n.control\nset wr_singlescale\ntran .4m 15 2.95 .4m\nwrdata trace.dat v(light) v(ppg) v(gain) v(ref)\nquit\n.endc\n.end\n'
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d);(tmp/'OPA2379.LIB').write_bytes(Path(sys.argv[1]).read_bytes())
        for method in ['default','gear']:
            if method=='gear':cfg=cfg.replace('abstol=1e-15 reltol=1e-6 vntol=1e-8','method=gear maxord=2 abstol=5e-15 reltol=2e-5 vntol=1e-7')
            (tmp/'case.cir').write_text(cfg)
            cp=subprocess.run(['ngspice','-b','case.cir'],cwd=tmp,capture_output=True,errors='replace',timeout=450)
            if not cp.returncode and (tmp/'trace.dat').is_file() and 'aborted' not in cp.stderr+cp.stdout:
                x=np.loadtxt(tmp/'trace.dat')
                if len(x) and x[-1,0]>=14.999:break
        else:raise RuntimeError(case+(cp.stderr+cp.stdout)[-900:])
        t,l,y,g,r=x.T
        read=np.arange(10,15,.0004)
        out=np.interp(read,t,y);med=out.mean()
        def tone(f):return abs(np.mean((out-med)*np.exp(-2j*np.pi*f*read)))*2e3
        restore=''
        if step:
            assert np.std(out)<.0001,case
            j=np.where((t>=3)&(abs(y-y[-1])>.003))[0];restore=round(float(t[j[-1]]-3),4) if len(j) else 0.
        pk=np.max(abs(y[t>=3]-med))*1000
        rec=dict(test=case,solver=method,LIGHT_DC_V=l[t>=10].mean(),PPG_DC_V=med,
            PPG_1p2_mV=None if step else tone(1.2),PPG_AC_rms_mV=np.std(out)*1e3,peak_deviation_mV=pk,
            last_excursion_3mV_s=restore)
        print(case,round(rec['PPG_1p2_mV'] or 0,4),round(pk,3),restore,flush=True)
        return rec
with ThreadPoolExecutor(2) as pool:data=list(pool.map(run,cases))
with (dest/'stress.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=data[0]);w.writeheader();w.writerows(data)
