"""Run from this directory. Supply --ti /path/to/OPA2379.LIB for TI SBOM496."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse, csv, re, subprocess
import numpy as np
import matplotlib.pyplot as plt

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--ti',type=Path)
args=parser.parse_args()
model='TI SBOM496' if args.ti else 'one-pole approximation'
deck=Path('weak_ppg.cir').read_text()
out=Path('results' if args.ti else 'approx')
out.mkdir(exist_ok=True)
if args.ti:
    deck=re.sub(r'\* BEGIN SURROGATE.*?\* END SURROGATE','.include OPA2379.LIB',deck,flags=re.S)


def simulate(template):
    with TemporaryDirectory() as path:
        path=Path(path)
        if args.ti:
            (path/'OPA2379.LIB').write_bytes(args.ti.read_bytes())
        (path/'test.cir').write_text(template)
        p=subprocess.run(['ngspice','-b','test.cir'],cwd=path,capture_output=True,errors='replace')
        log=p.stdout+'\n'+p.stderr
        if p.returncode or 'aborted' in log.lower() or 'Error:' in log:
            raise ValueError(log[-3000:])
        ac,trace=[np.loadtxt(path/name,skiprows=1).T for name in ('ac.dat','trace.dat')]
        return ac,trace,log


def schmitt(d,offset=0.):
    level=0
    y=np.zeros(len(d))
    for i,x in enumerate(d-offset):
        if x>8.5e-3: level=1
        if x<-8.5e-3: level=0
        y[i]=level
    return y


def edges(t,d,offset=0):
    y=schmitt(d, offset)
    return t[1:][np.diff(y)>0]


def tabulate(name,rows):
    with (out/name).open('w',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


(f,z,stage),(t,tia,ppg,base,gain),log=simulate(deck)
diff=ppg-base
assert t[-1]>6.999 and .030 < np.ptp(diff)/2 < .035
dc=[line for line in log.splitlines() if re.match(r'^(v\(|i\(|onoise_total)',line)]
assert len(dc)==7
electrical=float(dc[-1].split()[-1])
shot=np.sqrt(2*1.602176634e-19*8.47e-9*np.trapezoid(z**2,f))
total=np.hypot(electrical,shot)
notes=[model,*dc, f'Shot RMS at comparator (V) {shot:.6g}',f'Combined RMS estimate (V) {total:.6g}']
for off in [-.015,0,.015]:
    count=len(edges(t,diff,off))
    notes.append(f'Rising edges in 5 s at offset {off*1000:+g} mV = {count}')
    assert count==6
rows=[]
for freq in (.1,.5,.75,1,1.2,1.5,2,2.5,3,4,5,10,50,60,100,120):
    g=np.interp(freq,f,z)
    rows.append(dict(Hz=freq,Gohm=g*1e-9,mV_at_8p47pA=g*8.47e-9,mV_at_423p5pA=g*423.5e-9))
tabulate('response.csv',rows)
# Vary optical DC and modulation while operating in the TIA linear region.
rows=[]
for dcna in (1,2,4,8.47,12,18,25):
    for pct in (.01,.025,.05,.1,.2,.5):
        peak_mV=np.interp(1.2,f,z)*dcna*pct*1e-8
        rows.append(dict(photo_nA=dcna,modulation_pct=pct,TIA_V=.8+.0476*dcna,
                         linear_peak_mV=round(peak_mV,4),TIA_below_1V9=.8+.0476*dcna<1.9,
                         exceeds_nominal_half_hyst=peak_mV>8.5,
                         exceeds_half_hyst_plus_15mV=peak_mV>23.5))
tabulate('sensitivity.csv',rows)
# Exercise actual network with 120 Hz interference but no pulse. Add 1% light
# modulation at 1.4 Hz, then separately a sustained 5% increase in photocurrent.
null=deck.replace('SIN(0 8.47p 1.2)','SIN(0 0 1.2)')
for case,src in [('flicker','SIN(0 0 1.2)'),('shadow','SIN(0 84.7p 1.4)'),
                 ('step','PULSE(0 -423.5p 2.5 0.01 0.01 50 100)')]:
    sub=null.replace('SIN(0 0 1.2)',src)
    if case=='step': sub=sub.replace('0.25m 7 2','0.25m 16 2')
    _,(ts,_,ps,bs,gs),_=simulate(sub)
    ds=ps-bs
    notes.append(f'{case}: rising edges {len(edges(ts,ds))}, max abs input {max(abs(ds))*1000:.3f} mV')
    if case=='flicker': assert len(edges(ts,ds))==0
    if case=='shadow':
        assert len(edges(ts,ds))==7
        motion_t,motion_v=ts,ds
    if case=='step':
        k=np.flatnonzero(abs(ds)>.0085)
        assert k[-1]<len(ts)-1
        notes.append(f'5% step: last excursion outside ±8.5 mV at +{ts[k[-1]]-2.5:.3f} s, min U1B {gs.min():.4f} V')
(out/'checks.txt').write_text('\n'.join(notes)+'\n')
print(*notes,sep='\n')
np.savetxt(out/'trace.csv',np.c_[t[::8],tia[::8],ppg[::8],base[::8],schmitt(diff)[::8]],
           fmt='%.9g',delimiter=',',comments='',header='seconds,TIA_V,PPG_V,BASE_V,ideal_logic')
navy,green,red,grid='#132e48','#007970','#b54c21','#dbe4e7'
plt.rcParams.update({'text.color':navy,'axes.labelcolor':navy,'axes.spines.top':False,
                     'axes.spines.right':False,'axes.edgecolor':grid,'ytick.color':navy,
                     'xtick.color':navy,'font.size':10})
fig,axs=plt.subplots(3,1,figsize=(10,6.4),height_ratios=[2,1,2],sharex=True)
fig.subplots_adjust(left=.102,right=.975,top=.82,bottom=.115,hspace=.46)
fig.text(.102,.94,'What reaches the pulse detector?',fontsize=20,weight='bold')
fig.text(.102,.89,'Simulated  •  '+model+'  /  8.47 nA DC  /  5% flicker at 120 Hz in both tests',fontsize=11)
for ax,xx,yy,title,col in zip(axs,[t,t,motion_t],[diff*1000,schmitt(diff),motion_v*1000],
    ['0.1% pulse at 1.2 Hz','Comparator output   /   nominal 17 mV hysteresis','1% shadow at 1.4 Hz   /   no pulse'],[green,navy,red]):
    ax.set_title(title,loc='left',fontsize=11,color=col,weight='bold')
    ax.plot(xx-2,yy,color=col,lw=1.8)
    ax.grid(True,color=grid,lw=.6)
    ax.set_xlim(0,5)
    if ax!=axs[1]:
        ax.set_ylabel('ΔV (mV)')
        ax.axhspan(-8.5,8.5,color=navy,alpha=.09)
    else: ax.set(yticks=[0,1],ylim=(-.2,1.2))
axs[-1].set_xlabel('Time after settling (s)')
fig.savefig(out/'signal.png',dpi=170)
