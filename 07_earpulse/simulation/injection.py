"""Predict a bench stimulus through 10 pF into Eye SUM under constant optical DC.
Single-ended generator measured relative to GND, unloaded amplitude at probe.
"""
from pathlib import Path
import numpy as np
import sys,subprocess,tempfile,csv
from concurrent.futures import ThreadPoolExecutor
deck=Path(__file__).with_name('eye.cir').read_text().split('.control')[0]
out=Path(__file__).resolve().parents[1]/'validation/analog'
out.mkdir(exist_ok=True,parents=True)
def test(arg):
    f,current=arg
    mv=current/(2*np.pi*f*10)*1000
    duration=8
    config=deck.replace('8.47p','0').replace('423.5p','0')+f'''
Vstim stim 0 SIN(.88 {mv}m {f})
Cinj stim sum 10p
.control
set wr_singlescale
tran 0.5m {duration} 2.95 0.5m
wrdata res.dat v(light) v(ppg) v(ref)
quit
.endc
.end
'''
    with tempfile.TemporaryDirectory() as folder:
        d=Path(folder);(d/'OPA2379.LIB').write_bytes(Path(sys.argv[1]).read_bytes())
        (d/'inject.cir').write_text(config)
        p=subprocess.run(['ngspice','-b','inject.cir'],cwd=d,capture_output=True,errors='replace',timeout=300)
        assert not p.returncode and 'aborted' not in p.stderr+p.stdout
        t,l,y,r=np.loadtxt(d/'res.dat').T
        assert t[-1]>=7.999
        samples=np.arange(3,8,.0005)
        def phasor(x):return 2*np.mean(np.interp(samples,t,x)*np.exp(-2j*np.pi*f*samples))
        ac=phasor(y)
        act=abs(-1j*mv*.001-phasor(r))*2*np.pi*f*10
        assert abs(act/current-1)<.04
        if f==1.2:assert abs(abs(ac)*1e3/current/1.956-1)<.04
        return dict(tone_Hz=f,target_pA_pk=current,stimulus_mV_pk=round(mv,4),simulated_pA_pk=round(act,4),
                    ppg_mV_pk=round(abs(ac)*1000,4),adc_codes_pk=round(abs(ac)*4096/2.4,2))
with ThreadPoolExecutor(2) as pool:
    data=list(pool.map(test,[(.8,8.47),(1.2,4.235),(1.2,8.47),(2,8.47),(2.4,8.47)]))
with (out/'injection.csv').open('w',newline='') as handle:
    w=csv.DictWriter(handle,fieldnames=data[0]);w.writeheader();w.writerows(data)
