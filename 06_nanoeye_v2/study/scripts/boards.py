"""Authoritative NanoEye V2 prototype pin/placement definitions.
All geometry in mm, coordinates of mating faces projected through the stack,
front view from the scene, +X right, +Y down. Pin 1 square on through headers.
"""
from dataclasses import dataclass,field,asdict
from pathlib import Path
import json,sys,math
from model import BASE,heads,grid
DIR=BASE/'electronics'
OSI=[45,38,35,33,47,40,28,26,2,4,16,23,9,11,14,21] # A-P, OSI p.2. SD=1,25 K=18
# Left two columns land on JL, right two on JR. First 16 stay fixed across all.
BANKS=[[1,2,5,6,9,10,13,14,17,18,21,22],[3,4,7,8,11,12,15,16,19,20,23,24]]
def vm(i):return f'M{i:02}'
def out(i):return f'OUT{i:02}'
def bit(i):return f'B{i:02}'
G='GND';V='VCORE';T='VTH'
@dataclass
class Pad:
    n:int;x:float;y:float;w:float;h:float;net:str;fn:str
    drill:float=0;shape:str='rect'
@dataclass
class Component:
    ref:str;part:str;fp:str;x:float;y:float;pads:list;page:str
    side:str='F';dnp:bool=False
    def actual(self):
        for p in self.pads:yield Pad(**dict(asdict(p),x=round(self.x+p.x,6),y=round(self.y+p.y,6)))
@dataclass
class Board:
    name:str;w:float;h:float
    components:list=field(default_factory=list);holes:list=field(default_factory=list)
    def add(self,ref,part,fp,x,y,pads,page='Interface',side='F',dnp=False):
        assert ref not in [c.ref for c in self.components]
        self.components.append(Component(ref,part,fp,x,y,pads,page,side,dnp))
    def hole(self,x,y,d,keep=0):self.holes.append((x,y,d,keep or d/2+.6))
    def row(self,ref,part,x,y,nets,page='Interface',side='F',dir=1):
        self.add(ref,part,'P254x'+str(len(nets))+('R' if dir<0 else ''),x,y,
            [Pad(i+1,0,(i-(len(nets)-1)/2)*dir*2.54,1.72,1.72,n,str(i+1),1.05,'circle' if i else 'rect') for i,n in enumerate(nets)],page,side)
    def rc(self,ref,part,x,y,a,b,page='Interface',dnp=False,flip=False):
        size='0805' if part in ['10u','100M','51M','100M_OPT'] else '0603'
        delta,width,height=(1.,1.,1.35) if size=='0805' else (.8,.85,.9)
        # Always orient pin 1 to left. Parts using this helper are nonpolar.
        if flip:a,b=b,a
        self.add(ref,part,size,x,y,[Pad(i+1,(2*i-1)*delta,0,width,height,n,str(i+1)) for i,n in enumerate([a,b])],page,dnp=dnp)
    def dck(self,ref,part,x,y,nets,pins,page):
        self.add(ref,part,'DCK5',x,y,[Pad(i+1,xx,yy,.95,.4,nets[i],pins[i]) for i,(xx,yy) in enumerate([(-1.1,-.65),(-1.1,0),(-1.1,.65),(1.1,.65),(1.1,-.65)])],page)
def face(b,channels=24,main=False):
    for x in (-19.5,19.5):
        for y in (-20.5,20.5):b.hole(x,y,2.8,2.6)
    b.hole(0,-20.5,2.8,2.5)
    for j,bank in enumerate(BANKS):
        names=[G]+[vm(i) if i<=channels else G for i in bank]+[G]*(1+j)
        b.row('J'+str(j+1),('SOCKET' if main else 'PIN')+str(len(names)),[-16,16][j],1.27*j,names,side='F' if main else 'B')
def head(name):
    det,ny,px,py=heads[name]
    b=Board(name,46,48);face(b,ny*4)
    for x in (-11,11):
        for y in (-11,0,11):b.hole(x,y,2.1 if not y else 2.3,2.0)
    if det=='PIN':
        pads=[]
        for k in range(48):
            # OSI bottom view is reflected horizontally for the PCB. Leads increment CCW on front.
            j=(k+6)%48
            u=(j%12-5.5)*1.016
            edge=6.78
            x,y,w,h=[(-edge,u,1.60,.55),(u,edge,.55,1.60),(edge,-u,1.60,.55),(-u,-edge,.55,1.60)][j//12]
            pin=k+1
            if pin in OSI: net=vm(OSI.index(pin)+1);fun='A_'+chr(65+OSI.index(pin))
            elif pin==18:net=G;fun='K'
            elif pin in (1,25):net='';fun='SD'
            else:net='';fun='NC'
            pads.append(Pad(pin,x,y,w,h,net,fun))
        b.add('D1','PIN-4X4D','LCC48_REVIEW',0,0,pads,'Sensor')
    else:
        for i,(ax,ay) in enumerate(grid(name)[1],1):
            if det=='SFH':
                # Package die offset -0.155 mm X. Top gold bar = cathode.
                b.add('D'+str(i),'SFH2704','SFH2704',ax+.155,ay,
                    [Pad(1,0,-.7,1.9,.4,G,'K'),Pad(2,0,.7,1.9,.4,vm(i),'A')],'Sensor')
            else:
                # Optical axis = +0.30 mm from center toward large cathode pad.
                b.add('D'+str(i),'VEMD4010X01','VEMD4010',ax-.30,ay,
                    [Pad(1,-.80,0,.60,.9,vm(i),'A'),Pad(2,.45,0,1.30,.9,G,'K')],'Sensor')
    return b
def main():
    b=Board('CORE24',92,84);face(b,main=True)
    for x in (-42,42):
        for y in (-38,38):b.hole(x,y,3.2,3.3)
    for j,bank in enumerate(BANKS):
        sign=2*j-1
        b.row('J'+str(j+3),'OUT14',sign*42,0,[G]+[out(i) for i in bank]+[G])
        for a,i in enumerate(bank):
            y=(a-5.5)*6.1
            page='Pixel %02d-%02d'%(((i-1)//4)*4+1,((i-1)//4)*4+4)
            n=vm(i);o=f'Q{i:02}'
            # Both DCK ICs mount pin 1 upper left. CMP and switch have their own bypass.
            b.dck('U'+str(i),'TLV3691IDCKR',sign*28,y,[n,G,T,o,V],['IN+','GND','IN-','OUT','VCC'],page)
            b.dck('U'+str(i+100),'TMUX1101DCKR',sign*33,y,[f'Z{i:02}',n,G,o,V],['D','S','GND','SEL','VDD'],page)
            b.rc('C'+str(i),'1n',sign*23.8,y-1.5,n,G,page,flip=(j==0))
            b.rc('R'+str(i),'100M_OPT',sign*23.8,y+1.0,n,G,page,True,flip=(j==0))
            for z,x in enumerate((28,33),1):
                b.rc('C'+str(i+z*100),'100n',sign*x,y-2.05,G,V,page)
            b.rc('R'+str(i+400),'220R',sign*37.2,y-2.05,f'Z{i:02}',G,page,flip=j==0)
            b.rc('R'+str(i+100),'1k',sign*37.2,y,o,out(i),page,flip=(j==0))
    b.row('J5','SUPPLY2',-9,-36,[V,G])
    b.row('J6','REF2',9,-36,[T,G])
    b.rc('R301','10M',-.5,-36,V,T)
    b.rc('R302','300k',3.5,-36,T,G)
    b.rc('C301','100n',3.5,-33.5,T,G)
    b.rc('C302','10u',-4.5,-36,V,G)
    b.rc('C303','10u',0,34,V,G)
    return b
def dummy():
    b=Board('TEST24',46,48);face(b)
    b.row('J3','TEST2',0,19.2,['INJ',G])
    for side,bank in enumerate(BANKS):
        sign=2*side-1
        for a,i in enumerate(bank):
            y=(a-5.5)*2.65
            page='Fixture '+str(1+i//13)
            b.rc('R'+str(i),'100M',sign*4,y,'INJ',vm(i),page,flip=side==0)
            b.rc('R'+str(i+100),'51M',sign*8.2,y,vm(i),G,page,True)
            b.rc('C'+str(i),'75p',sign*12,y,vm(i),G,page)
    return b
def adapter():
    b=Board('READ24',70,62)
    for x in (-31,31):
        for y in (-27,27):b.hole(x,y,3.2,3.1)
    # Each bank goes straight across a translator, 8 adjacent physical pixels in header order.
    for j,bank in enumerate(BANKS):
        b.row('J'+str(j+1),'OUT14',-30+6*j,0,[G]+[out(i) for i in bank]+[G])
        b.row('J'+str(j+3),'GIGA14',30-6*j,0,[G]+[bit(i) for i in bank]+[G])
    for j in range(3):
        y=(j-1)*17
        bank=sum(BANKS,[])[8*j:8*j+8]
        nets=[V,V]+[out(i) for i in bank]+[G,G,G]+[bit(i) for i in reversed(bank)]+[G,'V33','V33']
        names=['VA','DIR']+['A'+str(i) for i in range(1,9)]+[G,G,G]+['B'+str(i) for i in range(8,0,-1)]+['OE_N','VB','VB']
        pads=[Pad(i+1,-2.9 if i<12 else 2.9,((i if i<12 else 23-i)-5.5)*.65,1.5,.45,n,names[i]) for i,n in enumerate(nets)]
        page='Bus '+str(j+1)
        b.add('U'+str(j+1),'SN74LXC8T245PWR','PW24',0,y,pads,page)
        b.rc('C'+str(j+1),'100n',-3,y-5.8,V,G,page)
        b.rc('C'+str(j+11),'100n',3,y-5.8,G,'V33',page)
        for a,i in enumerate(bank):
            b.rc('R'+str(i),'1M',-10-(a%2)*5,y+(a-3.5)*1.8,out(i),G,page)
    b.row('J5','VA2',-19,-25,[V,G]);b.row('J6','VB2',19,-25,['V33',G])
    return b
def all_boards():
    return {b.name:b for b in [*[head(n) for n in heads],dummy(),main(),adapter()]}
if __name__=='__main__':
    for name,b in all_boards().items():
        print(name,len(b.components),sum(len(c.pads) for c in b.components))
        (DIR/name).mkdir(exist_ok=True)
        (DIR/name/'board.json').write_text(json.dumps(asdict(b),indent=1))
