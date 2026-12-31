"""Electrical source of truth for four independent boards. Units mm from upper-left.
Positive rotation is counterclockwise. Positions are viewed through the board from F.Cu.
"""
from dataclasses import dataclass,field
from math import sin,cos,radians
from itertools import combinations
from collections import defaultdict
import json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
# Pads expressed as (center x, center y, width, height). Pin order follows the part.
def pair(sep,w,h): return [(-sep/2,0,w,h),(sep/2,0,w,h)]
def so(n,p,s,w,h):
    return [(x*s/2,(i-(n/2-1)/2)*p*(-x),w,h) for x in (-1,1) for i in range(n//2)]
def row(n,p,w=1,h=1.65):return [((i-(n-1)/2)*p,0,w,h) for i in range(n)]
def turn(x,y,rot):
    c,s=round(cos(radians(rot))),round(sin(radians(rot)))
    return x*c+y*s,y*c-x*s
ray=[(-4.6,-3.8,1.4,.8)]+[(-4.6,-.8+i*.7,1.4,.4) for i in range(10)]+[(-4.2+i*.7,7.6,.4,1.4) for i in range(13)]+[(4.6,6.2-i*.7,1.4,.4) for i in range(14)]+[(4.6,-3.8,1.4,.8),(2.9,-3.25,1,.4),(2.9,-1.85,1,.4)]
qfn=[(*turn(-1.4,(i-1.5)*.5,a),*( (.6,.24) if a%180==0 else (.24,.6))) for a in (0,90,180,270) for i in range(4)]+[(0,0,1.68,1.68)]
fp={
'0603':pair(1.6,.9,.95),'0805':pair(2,1,1.35),'1206':pair(3.1,1.05,1.75),
'0402':pair(1,.57,.62),'SOD123':pair(3.35,.65,.57),
'DCN8':so(8,.65,2.6,1.1,.4),'TSSOP8':so(8,.65,5.8,1.55,.4),
'DBV6':so(6,.95,2.6,1.1,.6),'DBV5':[v for i,v in enumerate(so(6,.95,2.6,1.1,.6)) if i!=4],
'RGT16':qfn,'MDBT42Q':ray,'SFH2704':[(0,-.7,1.9,.4),(0,.7,1.9,.4)],
'X3215':pair(2.5,1.1,1.9),'L3030':pair(2.03,1,2.9),
'P2':row(2,2,1.35,2),'P3':row(3,2,1.35,2),'P4':row(4,1.55),'P5':row(5,1.6,1.05,1.65),'TP':[(0,0,1,1)],
}
# Body bounds for collision and enclosure checks
body={'0603':(1.6,.8,.85),'0805':(2,1.25,1.35),'1206':(3.2,1.6,1.85),'0402':(1,.5,.6),
'SOD123':(3.75,1.7,1.35),'DCN8':(2.8,3,1.45),'TSSOP8':(6.4,3,1.2),
'DBV6':(2.95,3.05,1.45),'DBV5':(2.95,3.05,1.45),'RGT16':(3.1,3.1,1),
'MDBT42Q':(10,16,2.3),'SFH2704':(2,1.8,.6),'X3215':(3.2,1.5,.95),'L3030':(3.15,3.15,1.8)}
@dataclass
class Part:
    ref:str; value:str; pkg:str; x:float; y:float; nets:list; pins:list
    rot:int=0; side:int=0; spec:str=''; group:str=''; dnp:bool=False
    def pads(self):
        for i,(x,y,w,h) in enumerate(fp[self.pkg]):
            dx,dy=turn(x,y,self.rot)
            if self.rot%180:w,h=h,w
            yield (i+1,self.nets[i],round(self.x+dx,4),round(self.y+dy,4),w,h,self.side)
    def bounds(self):
        pads=list(self.pads())
        w,h,z=body.get(self.pkg,(0,0,0))
        if self.rot%180:w,h=h,w
        return (min([self.x-w/2]+[a-c/2 for _,_,a,b,c,d,l in pads]),min([self.y-h/2]+[b-d/2 for _,_,a,b,c,d,l in pads]),
                max([self.x+w/2]+[a+c/2 for _,_,a,b,c,d,l in pads]),max([self.y+h/2]+[b+d/2 for _,_,a,b,c,d,l in pads]),z)
@dataclass
class Board:
    name:str; title:str; w:float; h:float; thick:float=.8
    parts:dict=field(default_factory=dict); group:str=''; priority:list=field(default_factory=list)
    ink:list=field(default_factory=list); plane:float=0
    def add(self,r,v,p,x,y,n,rot=0,pins='',spec='',side=0,dnp=False):
        n=n.split() if isinstance(n,str) else n
        assert len(n)==len(fp[p]), (r,n,len(fp[p]))
        if not pins:pins={'D':'K A','J':' '.join(n)}.get(r[0],' '.join('~' for _ in n))
        pins=pins.split()
        assert len(n)==len(pins) and r not in self.parts,(r,pins,n)
        self.parts[r]=Part(r,v,p,x,y,[None if k=='-' else k for k in n],pins,rot,side,spec,self.group,dnp)
    def rc(self,r,v,x,y,n,rot=0,p='0603',spec=None,dnp=False):
        self.add(r,v,p,x,y,n,rot,spec=spec or ('1% 50V' if r[0]=='R' else 'X7R 10V 10%'),dnp=dnp)
    def netlist(self):
        a=defaultdict(list)
        for r,p in self.parts.items():
            for i,n,*_ in p.pads():
                if n:a[n].append(f'{r}.{i}')
        return dict(sorted(a.items()))
    def check(self):
        for p in self.parts.values():
            a,b,c,d,z=p.bounds()
            if min(a,b,self.w-c,self.h-d)<.34:print(self.name,'edge',p.ref,a,b,c,d)
        for p,q in combinations(self.parts.values(),2):
            if p.side!=q.side:continue
            a,b,c,d,_=p.bounds(); e,f,g,h,_=q.bounds()
            if min(c-e,g-a,d-f,h-b)>-.145:print(self.name,'close',p.ref,q.ref,round(min(c-e,g-a,d-f,h-b),3))
        for n,ps in self.netlist().items():
            if len(ps)<2:print(self.name,'singleton',n,ps)
def sensor():
    b=Board('Eye','Optical head   /   assemble two',16,16)
    a,r=b.add,b.rc
    b.group='Photodiode and feedback'
    a('D1','SFH 2704','SFH2704',8,8,'SUM REF',spec='K toward board top on rear face',side=1)
    a('U1','OPA2379AIDCNR','DCN8',10.1,7.6,'TIA SUM REF GND REF INV GAIN VDD',pins='OUTA IN-A IN+A V- IN+B IN-B OUTB V+',spec='Pin 1 marker per TI DCN')
    r('R3','47M',6,5.35,'SUM TIA',0,'0805','1% low excess noise')
    r('C2','680p',6,6.85,'SUM TIA',spec='C0G 5% 25V')
    b.group='AC gain and output'
    r('C3','100n',6.6,1.5,'TIA HP',0,'1206','C0G 5% 16V')
    r('C4','100n',6.6,3.5,'TIA HP',0,'1206','C0G 5% 16V')
    r('R4','2.2M',10.7,2.6,'HP INV')
    r('R8','4.7M',13.65,2.65,'HP REF',-90,spec='1% AC recovery path')
    r('R5','100M',13.85,6.95,'INV GAIN',90,'0805','1% low excess noise')
    r('C5','330p',12.15,10.2,'INV GAIN',spec='C0G 5% 25V')
    r('R6','330k',14.65,9.9,'GAIN PPG',-90)
    r('C6','100n',12.85,12.2,'REF PPG',0,'1206','C0G 5% 16V')
    r('R7','4.7k',3.5,10.3,'TIA LIGHT',-90)
    b.group='Bias and harness'
    r('R1','1.5M',1.5,6.4,'VDD REF',-90)
    r('R2','1M',3,6.4,'GND REF',-90)
    r('C1','1u',6.05,9.45,'GND REF')
    r('C7','100n',10.55,4.8,'GND VDD')
    r('C8','2.2u',1.5,10.4,'GND VDD',-90,'0805')
    a('J1','HEAD','P4',8,14.4,'VDD LIGHT PPG GND',spec='4-wire insulated pigtail')
    b.priority='SUM TIA INV GAIN HP REF VDD PPG LIGHT'.split()
    b.ink=[(2,2,'E1',0),(8,12.3,'+ L P –',0),(12.5,2,'EYE',1),(8,5.6,'K',1)]
    return b
def core():
    b=Board('Link','NFC-V and Bluetooth controller',27,33,1)
    a,r=b.add,b.rc
    b.plane=4.15
    b.group='Processor and clock'
    pin='GND P25 P26 P27 A4 A5 A6 A7 DEC4 DCC VDD GND XL1 XL2 P02 P03 P04 P05 P06 P07 P08 NFC1 NFC2 GND P11 P12 P13 P14 P15 P16 P17 P18 P19 P20 RESET CLK DIO P22 GND P24 P23'
    net='GND - - - LT PT LR PR - - VDD GND X1 X2 - - - - - - - - - GND - - - SDA SCL - - - - - RESET SWDCLK SWDIO - GND - -'
    a('M1','MDBT42Q-512KV2','MDBT42Q',13.5,8.45,net,pins=pin,spec='Raytac chip antenna, LDO mode')
    a('Y1','32.768kHz','X3215',11.25,18.15,'X1 X2',spec='ABS07-32.768KHZ-7-T 7pF')
    r('C1','10p',9.95,19.85,'X1 GND',0,'0402','C0G 2% tune for 7pF CL')
    r('C2','10p',12.55,19.85,'GND X2',0,'0402','C0G 2% tune for 7pF CL')
    r('C3','100n',6.7,13.9,'GND VDD')
    r('C4','4.7u',6.25,15.5,'GND VDD',0,'0805')
    a('J3','SWD','P5',25.5,8.8,'GND SWDIO SWDCLK RESET VDD',-90,spec='VTref sense only')
    b.group='Optical harnesses'
    a('J1','TISSUE','P4',1.45,8.6,'VT LT PT GND',-90)
    a('J2','AMBIENT','P4',1.45,16.5,'VR LR PR GND',-90)
    r('R1','220R',4.35,6.3,'VT VDD')
    r('R2','220R',4.35,13,'VR VDD',-90)
    b.group='NFC-V and coil'
    a('U1','ST25DV04KC-IE8T3','TSSOP8',20.4,20.25,'VEH AC0 AC1 GND SDA SCL - VDD',pins='V_EH AC0 AC1 VSS SDA SCL GPO VCC',spec='28.5pF tag')
    r('C5','100n',22.85,17.75,'GND VDD')
    r('R3','10k',21,13.6,'VDD SCL')
    r('R4','10k',21,15.05,'VDD SDA')
    a('J4','13.56MHz','P2',15.45,25.05,'AC0 AC1')
    r('C6','6.8p',15.3,22.8,'AC0 AC1',0,'0603','C0G 0.25pF tune on assembled unit')
    r('C7','1p',15.55,19.95,'AC0 AC1',0,'0402','C0G trim option',True)
    b.group='Harvest and selection'
    a('J5','SOLAR','P2',23.85,31.4,'PVOUT GND')
    r('R5','0R',20.2,30.9,'VIN PVOUT',spec='SOLAR only, omit R6',dnp=True)
    r('R6','2.7k',18.5,17.75,'VEH AN',180,'0603','NFC only, omit R5')
    a('D1','BAT54ZFILM','SOD123',20,24.05,'VIN AN',0,spec='ST SOD-123 K to reservoir')
    r('C8','100u',9.15,23.4,'GND VIN',0,'1206','TDK C3216X5R1A107M160AC, verify combined >=150uF at NFC startup')
    r('C9','100u',9.15,25.7,'GND VIN',0,'1206','TDK C3216X5R1A107M160AC, verify combined >=150uF at NFC startup')
    r('C10','100u',9.15,28,'GND VIN',0,'1206','TDK C3216X5R1A107M160AC, verify combined >=150uF at NFC startup')
    r('C14','100u',23.6,27.5,'VIN GND',0,'1206','TDK C3216X5R1A107M160AC, verify combined >=150uF at NFC startup')
    a('TP1','STORE','TP',11.75,31.3,'VIN')
    b.group='Power qualification'
    a('U2','TLV3012BIDBVR','DBV6',16,28.7,'EN GND SENSE BAND BAND VIN',pins='OUT V- IN+ IN- REF V+')
    r('R7','1.87M',14,31.6,'SENSE VIN',spec='NFC 1.87M, Solar 2.49M, both 1%')
    r('R8','1.62M',17.1,31.6,'SENSE GND')
    r('R9','10M',12.45,28.8,'EN SENSE',-90)
    r('C11','100n',19.55,27.5,'VIN GND',-90)
    a('U3','TPS7A0222PDBVR','DBV5',4,24.9,'VIN GND EN - VDD',180,pins='IN GND EN NC OUT',spec='2.2 V LDO')
    r('C12','2.2u',4,27.9,'GND VIN',0,'0805')
    r('C13','4.7u',3.9,21.95,'VDD GND',0,'0805')
    a('TP2','REG','TP',2.15,30.4,'VDD')
    a('TP3','ZERO','TP',5,30.4,'GND')
    b.priority='X1 X2 AC0 AC1 AN VEH BAND SENSE VIN EN VDD PT PR LT LR SDA SCL SWDCLK SWDIO RESET'.split()
    b.ink=[(13.5,2,'KEEP CLEAR',1),(4.25,9.1,'T',0),(3.9,16.5,'A',0),(21,8,'SWD',0),(21.6,5.6,'1 G',0),(2.15,31.8,'+',0),(5,31.8,'0',0),(9,31.35,'VIN',0),(23.85,29.3,'+  –',0),(13.5,24.8,'LINK  A1',1)]
    return b
def solar():
    b=Board('Sun','Solar boost and storage',20,18)
    a,r=b.add,b.rc
    b.group='Boost and storage'
    a('U1','BQ25504RGTR','RGT16',9.5,8,'GND PV OC HOLD GND OV DIV UV GND GND - GND GND CAP STORE SW GND',pins='VSS VIN_DC VOC_SAMP VREF_SAMP OT_PROG VBAT_OV VRDIV VBAT_UV OK_HYST OK_PROG VBAT_OK AVSS VSS VBAT VSTOR LBST EP')
    a('L1','22uH','L3030',7.1,3.25,'PV SW',spec='Coilcraft XFL3012-223MEC')
    r('C1','10u',5,7.25,'PV GND',90,'0805','X7R 10V verify ≥4.7u effective')
    r('C2','10n',7.05,10.9,'HOLD GND',-90,'0603','C0G low leakage')
    r('C3','100n',10.55,4.7,'STORE GND',0)
    r('C4','10u',10.6,2.95,'STORE GND',0,'0805','X7R 16V verify ≥4.7u effective')
    r('C5','10u',13.9,5.1,'CAP GND',0,'0805','X7R 10V')
    b.group='Maximum power point and limits'
    r('R1','2M',3.85,10.4,'PV OC')
    r('R2','8.06M',3.85,12.05,'GND OC')
    r('R3','5.11M',9,12.15,'OV DIV',-90)
    r('R4','4.75M',7.1,14.6,'GND OV')
    r('R5','4.99M',11,12.15,'UV DIV',-90)
    r('R6','4.87M',13.1,12.15,'UV GND',-90)
    r('R7','200k',14.15,7.8,'CAP MID',spec='0.1% balance upper cell')
    r('R8','200k',14.15,9.5,'GND MID',spec='0.1% balance lower cell')
    b.group='Off-board connections'
    a('J1','CELL','P2',1.5,4.15,'PV GND',-90)
    a('J2','2x GA109F','P3',18.3,4.3,'GND MID CAP',-90)
    a('J3','TO LINK','P2',18.3,13.7,'STORE GND',-90)
    b.priority='SW PV STORE CAP HOLD OC OV UV DIV'.split()
    b.ink=[(4.3,2.4,'+',0),(16.15,6.3,'+',0),(16.1,4.3,'M',0),(16.1,2.3,'0',0),(15.7,12.6,'+',0),(10,16.5,'SUN  A1',0),(10,8,'CAP ONLY',1)]
    return b
def loop():
    b=Board('Loop','NFC loop   /   single copper winding',26,26,.6)
    b.group='13.56 MHz resonator'
    b.add('J1','A-B','P2',13,19.35,'WIND WIND',side=1,spec='Copper winding connects pads, tune on Link')
    b.ink=[(13,11,'EARPULSE',0),(13,14,'13.56 MHz',0)]
    return b
boards={b.name:b for b in (sensor(),core(),solar(),loop())}
if __name__=='__main__':
    for b in boards.values():
        print(b.name,len(b.parts),len(b.netlist()))
        b.check()
