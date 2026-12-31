"""Draw the component-level schematic with matplotlib."""
from matplotlib import pyplot as plt
from matplotlib.patches import Polygon,Circle
import re
from pathlib import Path
C6=re.search('C6 base ref (.*)n',Path('weak_ppg.cir').read_text())[1]
fig,ax=plt.subplots(figsize=(16,8.5))
fig.subplots_adjust(0,0,1,1)
ax.axis('off')
ax.set(xlim=(0,1600),ylim=(850,0))
N='#132e48'; G='#007769'; A='#ad461f'; B='#557080'; L='#cfdee4'
def label(x,y,s,sz=13,c=N,b=False,align='center'):
    ax.text(x,y,s,fontsize=sz,color=c,weight='bold' if b else 'normal',ha=align,va='center')
def wire(*p,col=N,lw=1.75):
    ax.plot(*zip(*p),color=col,lw=lw,solid_capstyle='round')
def dot(x,y):ax.add_patch(Circle((x,y),4,color=N,zorder=4))
def node(x,y,s):
    dot(x,y); label(x,y-19,s,12,G,True)
def ref(x,y):
    wire((x-11,y),(x+11,y),col=G);label(x,y+17,'REF',11,G,True)
def part(x,y,u,v,name,cap=False,side=1):
    dx,dy=(1,0) if y==v else (0,1)
    cx,cy=(x+u)/2,(y+v)/2
    def xy(a,b=0):return cx+dx*a+dy*b,cy+dy*a+dx*b
    d=5 if cap else 31
    wire((x,y),xy(-d));wire(xy(d),(u,v))
    if cap:
        for i in (-5,5):wire(xy(i,-15),xy(i,15),lw=2.5)
    else:wire(xy(-31),*[xy(-26+i*10.4,8*(-1)**i) for i in range(6)],xy(31))
    if dx:label(cx,cy-side*27,name,12)
    else:label(cx+side*23,cy,name,11,align='left' if side==1 else 'right')
def amp(x,y,id,pins,comp=False):
    ax.add_patch(Polygon([(x,y-78),(x,y+78),(x+134,y)],facecolor='#eef6f6',edgecolor=N,lw=1.9))
    for j,sign in enumerate('＋−' if comp else '−＋'):
        yy=y-36+72*j
        label(x+15,yy,'+' if sign=='＋' else '−',16,N,True)
        label(x-14,yy-14,pins[j],10,B)
    label(x+145,y-14,pins[2],10,B)
    label(x+54,y,id,13,N,True)
    label(x+61,y+90,'TLV3691' if comp else 'OPA2379',11,B)
def feedback(x,u,r,c):
    wire((x,344),(x,180));wire((u,380),(u,180))
    part(x,180,u,180,c,True);part(x,261,u,261,r)
    for i in (x,u):dot(i,261)
    dot(x,344);dot(u,380)
label(42,48,'NanoEye   /   Weak PPG receiver',24,N,True,'left')
label(1550,48,'ONE CHANNEL     •     2.0 V     •     REV A',13,G,True,'right')
wire((42,85),(1555,85),col=L)
for x,s in [(44,'01   Photocurrent'),(535,'02   AC gain'),(1000,'03   Filtering'),(1330,'04   Pulse edges')]:
    label(x,113,s,14,G,True,'left')
amp(234,380,'U1A','231')
wire((76,344),(234,344));wire((203,416),(234,416));wire((203,416),(203,480));ref(203,480)
feedback(172,435,'R3   47 MΩ','C2   680 pF')
wire((368,380),(476,380))
# Anode below, cathode bar above. Arrowheads point toward the photodiode.
wire((76,344),(76,397));wire((60,397),(92,397),lw=3)
ax.add_patch(Polygon([(76,397),(60,426),(92,426)],facecolor=N))
wire((76,426),(76,480));ref(76,480)
for k in (0,13):ax.annotate('',(54,405+k),(30,383+k),arrowprops=dict(arrowstyle='-|>',color=A,lw=1.6))
label(106,385,'K',10,B);label(106,438,'A',10,B)
label(82,299,'D1',12,N,True);label(82,318,'SFH 2704',11,B)
label(431,408,'TIA',12,G,True)
part(476,380,561,380,'C3   1 µF',True,-1)
part(561,380,681,380,'R4   470 kΩ')
wire((681,380),(681,344),(769,344));amp(769,380,'U1B','657')
wire((739,416),(769,416));wire((739,416),(739,480));ref(739,480)
feedback(700,959,'R5   47 MΩ','C4   680 pF')
wire((903,380),(969,380));part(969,380,1101,380,'R6   100 kΩ')
wire((1101,380),(1220,380),(1220,344),(1350,344));dot(1101,380);label(1134,350,'PPG',12,G,True)
part(1101,380,1101,491,'C5   330 nF',True,-1);ref(1101,491)
part(1163,380,1163,503,'R7   4.7 MΩ');dot(1163,380)
wire((1163,503),(1309,503),(1309,416),(1350,416));dot(1163,503)
part(1163,503,1163,578,'C6   '+C6+' nF',True);ref(1163,578)
label(1275,485,'BASE',12,G,True)
amp(1350,380,'U2','134',True)
wire((1484,380),(1554,380));node(1554,380,'EDGE')
label(1404,204,'IN+   PPG',12,N,True);label(1404,232,'IN−   BASE',12,N,True)
label(1404,265,'17 mV typical window',11,B)
label(356,548,'TIA rises as light increases',12,B)
label(790,548,'PPG rises as light decreases',12,B)
wire((42,622),(1555,622),col=L)
label(44,654,'Reference',14,G,True,'left')
label(545,654,'Supply bypass',14,G,True,'left')
label(1055,654,'Package connections',14,G,True,'left')
label(51,742,'2 V',12,N,True)
part(82,742,244,742,'R1   1.5 MΩ');node(244,742,'REF')
part(244,742,433,742,'R2   1 MΩ')
part(244,742,244,816,'C1   1 µF',True)
def gnd(x,y):
    for i in range(3):wire((x-12+i*4,y+i*5),(x+12-i*4,y+i*5))
gnd(244,816);wire((433,742),(433,761));gnd(433,761)
wire((547,716),(897,716));label(547,694,'2 V',12,N,True)
for x,s in [(547,'C7  100 nF'),(722,'C8  100 nF'),(897,'C9  4.7 µF')]:
    part(x,716,x,801,s,True);gnd(x,801)
dot(722,716)
for y,s in [(699,'U1   OPA2379  •  SO-8     8 → 2 V     4 → GND'),(735,'U2   TLV3691  •  SC70     5 → 2 V     2 → GND'),(779,'C7 at U1   /   C8 at U2   /   C9 at power entry'),(809,'All REF symbols share the R1–R2 junction.')]:
    label(1055,y,s,12,N if y<750 else B,False,'left')
for ext in ('png','svg'):fig.savefig('schematic.'+ext,dpi=145)
