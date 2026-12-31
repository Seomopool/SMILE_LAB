import csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter
from model import HERE, state
with (HERE/'recovery.csv').open() as f:
    data=list(csv.DictReader(f))
ink='#132e42'
teal='#007e72'
orange='#c7521d'
plt.rcParams.update({'text.color':ink,'axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink,
                     'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#c8d4da','font.size':10})
fig=plt.figure(figsize=(12,6.4))
fig.text(.067,.923,'Can NanoEye recover a pulse without an LED?',fontsize=21,weight='bold')
fig.text(.068,.87,'One SFH 2704 pixel behind a finger   /   0.5% peak modulation   /   covered background retained   /   10 µs timestamps',fontsize=11)
ax=fig.add_axes([.068,.225,.35,.52])
ax.set_title('A   Light reaching the pixel',loc='left',fontsize=14,weight='bold',pad=19)
lx=np.geomspace(50,100000,100)
for name,s,col in [('Solar spectrum','sun',teal),('White LED','LED',orange)]:
    for i in [0,1,2]:
        y=[state(l,s,100,curve=i)['photo_nA'] for l in lx]
        if i==0: low=y
        if i==2: ax.fill_between(lx,low,y,alpha=.14,color=col,lw=0)
        if i==1: ax.loglog(lx,y,label=name,c=col,lw=2.5)
    x=500 if s=='LED' else 5000
    v=state(x,s,100)['photo_nA']
    ax.scatter([x],[v],s=48,c=col,edgecolor='white',zorder=4)
    ax.annotate(f'{v:.2g} nA',(x,v),xytext=(6,-16),textcoords='offset points',color=col,weight='bold')
ax.set(xlim=(50,100000),ylim=(.025,3000),ylabel='Photocurrent (nA)',xlabel='Illuminance at the finger (lux)')
ax.set_xticks([50,500,5000,50000],labels=['50','500','5,000','50,000'])
ax.set_yticks([.1,1,10,100,1000])
ax.yaxis.set_major_formatter(FuncFormatter(lambda x,p:f'{x:g}'))
ax.minorticks_off()
ax.grid(which='major',color='#e0e8eb')
ax.legend(loc='upper left',frameon=False)
ax=fig.add_axes([.57,.225,.399,.52])
ax.set_title('B   Pulse recovered within 3 bpm',loc='left',weight='bold',fontsize=14,pad=19)
groups=[('LED',100),('LED',300),('LED',500),('LED',1000),('sun',500),('sun',2000),('sun',5000),('sun',10000)]
caps=[100,33,10,3.3,1,.1]
def score(s,l,c):
    r=next(row for row in data if row['group']=='main' and row['tick_us']=='10' and row['source']==s
           and float(row['lux'])==l and float(row['cm_nF'])==c)
    return np.nan if float(r['mean_Hz'])<=5 else int(r['recovered'])/int(r['n'])
a=np.array([[score(s,l,c) for c in caps] for s,l in groups])
cmap=LinearSegmentedColormap.from_list('s',['#f2f4f5','#7bcbc0','#00635e'])
cmap.set_bad('#e2e6ec')
ax.imshow(a,aspect='auto',vmin=0,vmax=1,cmap=cmap)
ax.set_xticks(range(len(caps)),['100 (V1)','33','10','3.3','1','0.1'])
ax.set_yticks(range(len(groups)),[('LED' if s=='LED' else 'Solar')+f'   {l:,} lx' for s,l in groups])
ax.set_xlabel('Integration capacitor (nF)',labelpad=8)
for sp in ax.spines.values(): sp.set_visible(False)
ax.tick_params(length=0,pad=7)
for (i,j),v in np.ndenumerate(a):
    ax.text(j,i,'slow' if np.isnan(v) else f'{v:.0%}',color='white' if v>.68 else ink,
            ha='center',va='center',weight='bold' if v>.65 else 'normal')
ax.axhline(3.5,lw=3,color='white')
fig.text(.068,.075,'Simulation only. Shading spans three tissue curves at 25% assumed optical coupling. Each cell uses 64 stationary, 20-second trials.',fontsize=10)
fig.text(.068,.037,'“Slow” means under 5 spikes/s for the 45–150 bpm search. Moving shadows can mimic a pulse. No RF link or human data were tested.',fontsize=10)
fig.savefig(HERE/'feasibility.png',dpi=155)
