"""Regenerate static engineering figures from local validation reports only."""
from pathlib import Path
import csv
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
root=Path(__file__).resolve().parents[1]
out=root/'docs/plots'
out.mkdir(parents=True,exist_ok=True)
ink='#143442'; soft='#476370';teal='#05746b';gold='#b85822';slate='#507797';light='#d7e5e4'
mpl.rcParams.update({'font.size':9.5,'axes.edgecolor':light,'axes.spines.right':False,'axes.spines.top':False,
    'text.color':ink,'axes.labelcolor':soft,'xtick.color':soft,'ytick.color':soft,'axes.titlecolor':ink,
    'axes.titlesize':12.5,'axes.titleweight':'bold','axes.titlelocation':'left','axes.titlepad':12,
    'axes.grid':True,'grid.color':'#e3eceb','grid.linewidth':.7,'axes.axisbelow':True,'lines.linewidth':2.,
    'legend.frameon':False,'legend.fontsize':8.5,'font.family':'DejaVu Sans'})
def read(file):
    with (root/'validation'/file).open() as f:return list(csv.DictReader(f))
def vec(d,k):return np.array([float(r[k]) for r in d])
def pair(ratio=(1,1),height=3.2):
    f,a=plt.subplots(1,2,figsize=(10.8,height),gridspec_kw={'width_ratios':ratio})
    f.subplots_adjust(left=.071,right=.982,top=.824,bottom=.19,wspace=.29)
    return f,a
def output(f,n):
    f.savefig(out/(n+'.png'),dpi=190,facecolor='white')
    plt.close(f)
def optical():
    f,(a,b)=pair()
    d=read('analog/transfer.csv')
    z=read('analog/gain.csv')
    a.axvspan(40/60,165/60,color='#eaf4f1')
    a.plot(vec(z,'Hz'),vec(z,'ohm')*1e-9,c=teal,label='TI model')
    a.scatter(vec(d,'Hz'),vec(d,'replay125_Gohm'),s=27,marker='o',facecolor='white',edgecolor=gold,linewidths=1.25,zorder=4,label='Replay')
    a.set(xlim=(0,6),ylim=(0,2.2),xlabel='Modulation frequency (Hz)',ylabel='Gain (GΩ)')
    a.set_title('Weak-signal gain')
    a.text(1.71,.19,'40–165 bpm',color=teal,ha='center',size=9)
    a.legend(loc='upper right')
    v=read('analog/recovery_traces.csv')
    b.plot(vec(v,'s'),vec(v,'open_0_8.47'),c=gold,label='Without R8',lw=2.4)
    b.plot(vec(v,'s'),vec(v,'A1_0_8.47'),c=teal,label='4.7 MΩ at HP')
    b.set(xlim=(-.2,12),ylim=(-.03,1.2),xlabel='Seconds after switching on light',ylabel='PPG output (V)')
    b.set_title('Recovery from darkness')
    b.axvline(6,ls='--',lw=1,color=soft)
    b.text(6.15,.12,'6 s warm-up',ha='left',fontsize=8.5)
    b.text(4.3,.59,'4.28 s',ha='left',color=teal,weight='bold')
    b.text(9.08,.43,'9.11 s',ha='left',color=gold,weight='bold')
    b.legend(ncol=2,loc='upper center')
    output(f,'analog')
def weak():
    d=read('signal/sensitivity.csv');values=[.015,.02,.025,.03,.04,.05,.075,.1,.15,.2]
    dc=[1.694,2,3,4.235,6,8.47,12,16.94,20,24]
    keys={(float(r['dc_nA']),float(r['peak_pct'])):float(r['within3_all_pct']) for r in d if r['within3_all_pct']}
    x=np.array([[keys[n,a] for a in values] for n in dc])
    f,ax=plt.subplots(figsize=(10.8,4.45))
    f.subplots_adjust(left=.097,right=.97,bottom=.17,top=.84)
    ax.grid(False)
    ax.imshow(x,cmap=LinearSegmentedColormap.from_list('acc',['#edf3f4','#badad5','#559e94','#05685f']),vmin=0,vmax=100,aspect='auto')
    for i,j in np.ndindex(x.shape):
        n=x[i,j]
        label='0' if n==0 else '100' if n==100 else '<1' if n<1 else '>99' if n>99 else f'{n:.0f}'
        ax.text(j,i,label,ha='center',va='center',weight='bold' if i==5 else 'normal',color='white' if n>64 else ink)
    ax.set_xticks(range(len(values)),[str(x) for x in values])
    ax.set_yticks(range(len(dc)),[str(x) for x in dc])
    ax.set_xlabel('Peak modulation as a fraction of DC (%)',labelpad=7)
    ax.set_ylabel('Mean photocurrent (nA)')
    ax.set_title('Percent of all checks within 3 bpm, including missing estimates in the denominator',pad=17)
    ax.add_patch(plt.Rectangle((4.52,4.52),.96,.96,linewidth=2,edgecolor='#fabe64',facecolor='none'))
    for v in np.arange(.5,len(dc),1):ax.axhline(v,color='white',alpha=.52,lw=.8)
    for v in np.arange(.5,len(values),1):ax.axvline(v,color='white',alpha=.52,lw=.8)
    output(f,'sensitivity')
def public():
    d=[r for r in read('signal/bidmc_records.csv') if r['split']=='held_out']
    idx=vec(d,'record');good=vec(d,'within3_all_pct');coverage=vec(d,'coverage_pct')
    f,(a,b)=plt.subplots(2,1,sharex=True,figsize=(10.8,4.55),gridspec_kw={'height_ratios':[1.55,1]})
    f.subplots_adjust(left=.079,right=.98,top=.85,bottom=.134,hspace=.16)
    a.bar(idx,good,color=teal,width=.88,label='Within 3 bpm')
    a.bar(idx,coverage-good,bottom=good,color='#e89b55',width=.88,label='Larger error')
    a.bar(idx,100-coverage,bottom=coverage,color='#dae5e7',width=.88,label='No report')
    a.set(ylabel='Seconds (%)',xlim=(10.4,53.6),ylim=(0,100),yticks=[0,25,50,75,100])
    a.set_title('ECG-derived monitor rate vs. SNN estimates',pad=16)
    a.legend(ncol=3,loc='lower right',bbox_to_anchor=(1,1.027))
    b.bar(idx,vec(d,'mae'),width=.64,color=slate)
    b.set(ylim=(0,14),ylabel='MAE (bpm)',xlabel='BIDMC record number',xticks=np.arange(11,54,2),yticks=[0,4,8,12])
    b.axhline(1.747,c=gold,ls='--',lw=1.3)
    b.text(11,10.75,'Only reported seconds enter the error calculation',fontsize=9.2,color=soft)
    b.text(41.7,11.5,'12.4 bpm',color=ink,size=8.5)
    for ax in [a,b]:ax.grid(False,axis='x')
    output(f,'replay')
def power():
    f,(a,b)=pair(height=3.4)
    tr=read('power/nfc_traces.csv')
    t=vec(tr,'time_s')
    a.fill_between(t,2.444,2.915,color='#eaf4f1')
    for k,c,title in [('3.3V_500uA',teal,'500 µA'),('3.3V_100uA',gold,'100 µA')]:
        a.plot(t,vec(tr,k),color=c,lw=1.65,label=title)
    a.axhline(2.915,c=soft,lw=.9,ls='--')
    a.axhline(2.444,c=soft,lw=.9,ls='--')
    a.set(xlim=(0,24),ylim=(0,3.4),xlabel='Time (s)',ylabel='Reservoir voltage (V)')
    a.set_title('NFC at 3.3 V with two current limits')
    a.text(4,1.64,'100 µA repeatedly restarts the MCU',color=gold,size=9.2)
    a.legend(loc='lower right',ncol=2)
    pv=read('power/solar.csv')
    for k,c,title in [('nominal',teal,'Nominal load'),('high',gold,'Higher load')]:
        d=[r for r in pv if r['case']==k and float(r['effective_mF'])==85]
        x=np.linspace(.55,.85,100)
        b.plot(x*100,vec(d,'average_required_at3V6_uW')[1]*.75/x/1e3,color=c,label=title)
        v=vec(d,'average_required_at3V6_uW')[1]*.001
        b.scatter([75],[v],s=30,color=c,zorder=4)
        b.text(75.9,v+.028,f'{v:.3f} mW',weight='bold',color=c,fontsize=8.8)
    b.set(xlim=(55,85),ylim=(.17,.92),xlabel='Assumed boost efficiency (%)',ylabel='Required panel input (mW)')
    b.set_title('PV to maintain 3.6 V at the stack')
    b.legend(loc='lower left',ncol=2)
    output(f,'power')
if __name__=='__main__':optical();weak();public();power()
