"""Light step recovery with TI OPA2379. Reference is the final steady-state value, not the last sample at 6 s."""
import sys, tempfile, subprocess, csv
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
base=Path(__file__).resolve().parents[1]
out=base/'validation/analog'
out.mkdir(exist_ok=True,parents=True)
deck=Path(__file__).with_name('eye.cir').read_text().split('.control')[0]
assert 'R8 hp ref 4.7meg' in deck
cases=[('open',0,8.47),('HP_6M8',0,8.47),('INV_4M7',0,8.47),('HP_3M3',0,8.47),
       ('A1',0,8.47),('A1',0,24),('A1',24,0),('A1',8.47,3),('A1',35,8.47)]
def run(item):
    name,off,on=item
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        (d/'OPA2379.LIB').write_bytes(Path(sys.argv[1]).read_bytes())
        r8={'open':'* omitted','HP_6M8':'R8 hp ref 6.8meg','INV_4M7':'R8 inv ref 4.7meg',
            'A1':'R8 hp ref 4.7meg','HP_3M3':'R8 hp ref 3.3meg'}[name]
        cfg=deck.replace('R8 hp ref 4.7meg',r8).replace('DC 8.47n AC 1',f'PULSE({off}n {on}n 1 1m 1m 140 300) AC 1').replace('8.47p','0').replace('423.5p','0')
        cfg=cfg.replace('abstol=1e-15 reltol=1e-6 vntol=1e-8','method=gear maxord=2 abstol=5e-15 reltol=2e-5 vntol=1e-7')
        cfg+='.control\nset wr_singlescale\nac lin 5 0.4 2\nlet z=mag(v(ppg))\nwrdata z.dat z\ntran 1m 18 0 1m\nwrdata a.dat v(light) v(ppg) v(gain) v(ref)\nquit\n.endc\n.end\n'
        (d/'x.cir').write_text(cfg)
        p=subprocess.run(['ngspice','-b','x.cir'],cwd=d,capture_output=True,errors='replace',timeout=420)
        if p.returncode or 'aborted' in p.stderr+p.stdout:raise ValueError((name,p.stderr[-250:]))
        t,l,y,g,r=np.loadtxt(d/'a.dat').T
        assert t[-1]>=17.999 and np.ptp(y[t>=16])<1e-5
        ii=np.where((t>=1)&(abs(y-y[-1])>.003))[0]
        elapsed=round(t[ii[-1]]-1,4) if len(ii) else 0.
        f,z=np.loadtxt(d/'z.dat').T
        assert abs(f[2]-1.2)<1e-6
        if name=='A1':assert elapsed<6
        print(name,off,on,elapsed,flush=True)
        return (dict(option=name,initial_nA=off,final_nA=on,initial_Z1p2_Gohm=z[2]*1e-9,final_PPG_V=y[-1],
            settle_s_3mV=elapsed),np.interp(grid,t-1,y))
grid=np.arange(-.25,12.001,.005)
with ThreadPoolExecutor(2) as pool:results=list(pool.map(run,cases))
with (out/'recovery.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=results[0][0]); w.writeheader();w.writerows(x for x,_ in results)
names=[f'{a}_{b}_{c}' for a,b,c in cases]
np.savetxt(out/'recovery_traces.csv',np.column_stack([grid]+[x for _,x in results]),header=','.join(['s']+names),comments='',delimiter=',',fmt='%.8g')
