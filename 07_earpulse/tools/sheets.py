"""Connected KiCad circuit sheets for EarPulse A1. Coordinates on a 50 mil grid."""
from layout import boards,root,turn
from kicad import u,coord,q,effect,prop,symbol,f
from pathlib import Path
from collections import defaultdict
from itertools import combinations
import sys
P=1.27
def xy(x,y):return coord(P*x,P*y)
def graphic(a,b,layer='default'):
    return f'(polyline(pts(xy {xy(*a)})(xy {xy(*b)}))(stroke(width .254)(type default))(fill(type none)))'
def custom(p,nick,units):
    # Unit content is (relative drawing, list of terminal numbers and ends).
    short=nick.split(':')[-1]
    data=f'(symbol "{nick}" (pin_names(offset .65)'+ ('(hide yes)' if len(units)>1 else '')+f')(exclude_from_sim no)(in_bom yes)(on_board yes){prop("Reference",p.ref[0],0,10)}{prop("Value",p.value,0,-10)}{prop("Footprint","EP:"+p.pkg,0,0,False)}'
    index=1;seen=set()
    for geo,ps in units:
        data+=f'(symbol "{short}_{index}_1" '+geo
        for k,(x,y,ang,length) in ps.items():
            assert k not in seen;seen.add(k)
            pin=p.pins[k-1];ty='passive'
            if pin in ('OUTA','OUTB','OUT','REF','V_EH','VRDIV','XL2'):ty='output'
            if pin in ('IN+A','IN+B','IN-','IN+','IN-A','IN-B','EN','VREF_SAMP','VOC_SAMP','VBAT_OV','VBAT_UV','OT_PROG','OK_HYST','OK_PROG','A4','A5','A6','A7','XL1','CLK'):ty='input'
            if pin in ('SDA','SCL','DIO'):ty='bidirectional'
            data+=f'(pin {ty} line(at {xy(x,-y)} {ang})(length {f(length*P)})(name {q(pin)} {effect(1.06)})(number "{k}" {effect(1.0)}))'
        data+=')';index+=1
    assert seen==set(range(1,len(p.pins)+1)),(p.ref,seen)
    return data+')'
def rect(p,nick,w,h,left,right):
    g=f'(rectangle(start {xy(-w,h)})(end {xy(w,-h)})(stroke(width .254)(type default))(fill(type background)))'
    ps={k:(sign*(w+3),y,0 if sign<0 else 180,3) for sign,points in [(-1,left),(1,right)] for k,y in points.items()}
    assert all(abs(y)<h for _,y,_,_ in ps.values())
    return custom(p,nick,[(g,ps)]),ps
class Sheet:
    def __init__(self,b):
        self.b=b;self.n=b.name;self.uid=u(b.name);self.shapes={};self.items=[];self.pos={};self.angles={}
        self.labels={};self.segs=[];self.titles=[];self.single=set()
    def uidof(self,kind):return u(self.n+'v2'+kind+str(len(self.items)))
    def note(self,x,y,t,s=1.43,center=False):
        self.items.append(f'(text {q(t)}(exclude_from_sim no)(at {xy(x,y)} 0){effect(s,False,"" if center else "left")}(uuid "{self.uidof("text")}"))')
    def header(self,title,aside,groups):
        self.note(14,12,'EARPULSE   /   '+title.upper(),2.55);self.note(14,17,aside,1.33)
        for x,y,t in groups:self.note(x,y,t,1.82)
    def shape(self,r):
        return self.b.parts[r],'EP:'+self.n+'_'+r
    def install(self,r,x,y,ps,hh,rot=0,unit=1,refat=None,valat=None,display=True):
        p,nick=self.shape(r);self.single.add(r)
        sid=u(self.n+r+('' if unit==1 else 'U'+str(unit)))
        block=f'(symbol(lib_id "{nick}")(at {xy(x,y)} {rot})(unit {unit})(exclude_from_sim no)(in_bom yes)(on_board yes)(dnp {"yes" if p.dnp else "no"})(uuid "{sid}")'
        for name,v,where in [('Reference',r,refat or (0,-hh-2)),('Value',p.value,valat or (0,hh+2))]:
            a,c=where
            lx={90:'right',270:'left'}.get(rot,'')
            block+=f'(property "{name}" {q(v)}(at {xy(x+a,y+c)} {rot%180}){effect(1.24,not display,lx)})'
        block+=prop('Footprint','EP:'+p.pkg,P*x,P*y,False)+prop('Datasheet','',P*x,P*y,False)
        for k,(dx,dy,ang,_) in ps.items():
            dx,dy=turn(dx,dy,rot)
            pin=r+'.'+str(k);assert pin not in self.pos
            self.pos[pin]=(round(x+dx,6),round(y+dy,6));self.angles[pin]=(ang+rot)%360
            block+=f'(pin "{k}"(uuid "{u(self.n+"pin"+pin)}"))'
            if p.nets[k-1] is None:self.items.append(f'(no_connect(at {xy(*self.pos[pin])})(uuid "{self.uidof("nc")}"))')
        self.items.append(block+f'(instances(project "{self.n}"(path "/{self.uid}"(reference "{r}")(unit {unit})))))')
    def put(self,r,x,y,rot=0,**kwargs):
        p,nick=self.shape(r)
        dat,pins,hh=symbol(p,nick);self.shapes[r]=dat
        v={k:(round(dx/P,6),round(-dy/P,6),0 if sign<0 else 180,2) for k,(dx,dy,sign) in enumerate(pins,1)}
        self.install(r,x,y,v,round(hh/P,5),rot,**kwargs)
    def v(self,r,x,y,flip=False):
        self.put(r,x,y,90 if flip else 270,refat=(2.25,-1.08),valat=(2.25,1.08))
    def ic(self,r,x,y,w,h,ls,rs):
        p,nick=self.shape(r)
        self.shapes[r],ps=rect(p,nick,w,h,ls,rs)
        self.install(r,x,y,ps,h)
    def opamps(self,xa,xb,xp):
        p,nick=self.shape('U1')
        tri=f'(polyline(pts(xy {xy(-7,-8)})(xy {xy(-7,8)})(xy {xy(9,0)})(xy {xy(-7,-8)}))(stroke(width .254)(type default))(fill(type background)))'
        tri+=graphic((-6,4),(-4,4))+graphic((-6,-4),(-4,-4))+graphic((-5,-5),(-5,-3))
        pa={2:(-10,-4,0,3),3:(-10,4,0,3),1:(12,0,180,3)}
        pb={6:(-10,-4,0,3),5:(-10,4,0,3),7:(12,0,180,3)}
        pc={8:(-8,-3,0,3),4:(-8,3,0,3)}
        power=f'(rectangle(start {xy(-5,6)})(end {xy(5,-6)})(stroke(width .254)(type default))(fill(type background)))'
        power+=graphic((-3,3),(-1,3))+graphic((-2,2),(-2,4))+graphic((-3,-3),(-1,-3))
        self.shapes['U1']=custom(p,nick,[(tri,pa),(tri,pb),(power,pc)])
        for i,(loc,pins) in enumerate(zip([xa,xb,xp],[pa,pb,pc]),1):
            self.install('U1',*loc,pins,8 if i<3 else 6,unit=i,refat=(1,-9 if i<3 else -8),valat=(1,10 if i<3 else 8))
    def net(self,p):
        r,k=p.split('.');return self.b.parts[r].nets[int(k)-1]
    def point(self,v):return self.pos[v] if isinstance(v,str) else v
    def wire(self,*points):
        nodes=[self.point(v) for v in points]
        assert len({self.net(v) for v in points if isinstance(v,str)})<=1,points
        for a,b in zip(nodes,nodes[1:]):
            assert a[0]==b[0] or a[1]==b[1],(a,b,points)
            if a!=b:self.segs.append((a,b))
    def label(self,node,net,ang=0):
        a=self.point(node)
        if isinstance(node,str):assert net==self.net(node)
        assert a not in self.labels or self.labels[a][0]==net
        self.labels[a]=(net,ang)
    def stub(self,*pins,length=4):
        for pin in pins:
            x,y=self.pos[pin];ang=self.angles[pin];dx,dy=turn(-length,0,ang)
            end=(x+dx,y+dy)
            self.wire(pin,end);self.label(end,self.net(pin),(ang+180)%360)
    def finish(self,d):
        # Add explicit junctions at branches and split through wires only on endpoints.
        assert self.single==set(self.b.parts),(self.n,self.single^set(self.b.parts))
        assert len(self.pos)==sum(len(p.nets) for p in self.b.parts.values())
        allpoints={a for ab in self.segs for a in ab}|set(self.pos.values())|set(self.labels)
        lines=set();neighbors=defaultdict(set)
        for a,b in self.segs:
            (x,y),(X,Y)=sorted([a,b]);pts=sorted(p for p in allpoints if x<=p[0]<=X and y<=p[1]<=Y)
            for v,w in zip(pts,pts[1:]):
                if (v,w) in lines:continue
                lines.add((v,w));neighbors[v].add(w);neighbors[w].add(v)
                self.items.append(f'(wire(pts(xy {xy(*v)})(xy {xy(*w)}))(stroke(width .2032)(type default))(uuid "{self.uidof("wire")}"))')
        for p in self.pos.values():neighbors[p].add('pin')
        for p,n in neighbors.items():
            if len(n)>2:self.items.append(f'(junction(at {xy(*p)})(diameter 1.05)(color 0 0 0 0)(uuid "{self.uidof("junction")}"))')
        for p,(s,a) in self.labels.items():
            justify='right bottom' if a in (180,270) else 'left bottom'
            self.items.append(f'(label {q(s)}(at {xy(*p)} {a}){effect(1.12,False,justify)}(uuid "{self.uidof("label")}"))')
        for pin,x in self.pos.items():
            if self.net(pin) is not None:assert len(neighbors[x])>1 or x in self.labels,(pin,x,self.net(pin))
        paper='A3' if self.n=='Link' else 'A4'
        title=self.b.title.replace('   /   ','    ·    ')
        header=f'(kicad_sch(version 20231120)(generator "earpulse")(uuid "{self.uid}")(paper "{paper}")(title_block(title "EarPulse  /  {title}")(rev "A1")(comment 1 "Research prototype     |     Bench review only")))'
        items=list(self.shapes.values())
        (d/(self.n+'.kicad_sch')).write_text(header[:-1]+'\n(lib_symbols\n'+'\n'.join(items)+')\n'+'\n'.join(self.items)+'\n(sheet_instances(path "/"(page "1"))))\n')
        (d/'EP.kicad_sym').write_text('(kicad_symbol_lib(version 20231120)(generator "earpulse")\n'+'\n'.join(s.replace('symbol "EP:','symbol "',1) for s in items)+')\n')
        for kind,suffix in [('sym','kicad_sym'),('fp','pretty')]:
            (d/(kind+'-lib-table')).write_text('('+kind+'_lib_table\n  (lib (name "EP")(type "KiCad")(uri "${KIPRJMOD}/EP.'+suffix+'")(options "")(descr "EarPulse local library")))\n')
def eye(s):
    a,v,w,l,t=s.put,s.v,s.wire,s.label,s.stub
    s.header('Eye    /    Optical head','Build two identical boards. D1 faces the light on the rear side. Supply each head through its own 220 ohm feed on Link.',
       [(14,25,'01   /   Photodiode and TIA'),(85,25,'02   /   AC gain'),(175,25,'03   /   Output filter'),
        (14,99,'04   /   Bias at 0.4 × VDD'),(85,99,'05   /   Supply bypass'),(163,99,'06   /   Cable to Link')])
    s.opamps((54,65),(146,65),(133,122))
    a('D1',24,61,180);a('R3',53,46);a('C2',53,35)
    w('D1.1','U1.2');w('C2.1',(36,35),(36,61));w('R3.1',(36,46));l((36,61),'SUM')
    w('U1.1',(72,65));w('C2.2',(72,35),(72,90));w('R3.2',(72,46));l((72,65),'TIA');t('U1.3','D1.2')
    a('C3',91,61);a('C4',91,77);a('R4',112,61)
    w('C3.1',(72,61));w('C4.1',(72,77));w('C3.2','R4.1');w('C4.2',(101,77),(101,61));l((101,61),'HP')
    a('R8',112,77);w('R8.1',(101,77));t('R8.2')
    a('R5',145,46);a('C5',145,35)
    w('R4.2','U1.6');w('C5.1',(126,35),(126,61));w('R5.1',(126,46));l((126,61),'INV')
    w('C5.2',(164,35),(164,65));w('R5.2',(164,46));l((164,65),'GAIN');t('U1.5')
    a('R6',181,65);v('C6',199,80,True);w('U1.7','R6.1')
    w('R6.2',(199,65),'C6.2');l((199,65),'PPG');w('C6.1',(199,90));l((199,90),'REF')
    a('R7',91,90);w((72,90),'R7.1');t('R7.2')
    v('R1',34,112);v('R2',34,132,True);v('C1',55,132,True)
    w('R1.1',(34,104));l((34,104),'VDD')
    w('R1.2','R2.2');w((34,122),(55,122),'C1.2');l((55,122),'REF')
    w('R2.1',(34,141),(55,141),'C1.1');l((55,141),'GND')
    v('C7',92,122,True);v('C8',108,122,True)
    w('C7.2',(92,110),(121,110),(121,119),'U1.8');w('C8.2',(108,110));l((92,110),'VDD')
    w('C7.1',(92,134),(121,134),(121,125),'U1.4');w('C8.1',(108,134));l((92,134),'GND')
    a('J1',196,117);t('J1.1','J1.2','J1.3','J1.4',length=8)
    s.note(14,151,'Avoid flux residue around SUM and INV. Test leakage before assembly.')
    s.note(162,105,'Pin 1 is marked with a dot.')
    s.note(162,109,'PPG rises as light falls.')
def sun(s):
    a,v,w,l,t=s.put,s.v,s.wire,s.label,s.stub
    s.header('Sun    /    PV boost and storage','Solar build only. Use matched, discharged GA109F cells. Measure each cell relative to its own negative terminal.',
      [(14,24,'01   /   Source and MPPT'),(110,24,'02   /   VSTOR output and supercapacitor stack'),(14,113,'03   /   Threshold dividers')])
    s.ic('U1',80,67,12,37,{16:-33,2:-23,3:-6,4:11,5:15,9:18,10:21,1:24,12:27,13:30,17:33},
      {15:-32,14:-9,7:3,6:12,8:21,11:30})
    a('L1',49,34);w('L1.2','U1.16');w('L1.1',(36,34),(36,44));l((58,34),'SW')
    v('C1',32,53);v('R1',49,52);v('R2',49,69,True);v('C2',29,91)
    w('U1.2',(32,44),'C1.1');l((32,44),'PV',180)
    w('R1.1',(49,44));w('R1.2','R2.2');w((49,61),'U1.3');l((49,61),'OC')
    w('U1.4',(29,78),'C2.1');l((29,78),'HOLD',180)
    w('R2.1',(49,104));w('C2.2',(29,104),(57,104),(57,82))
    for i in (5,9,10,1,12,13,17):
        node='U1.'+str(i);w(node,(57,s.pos[node][1]))
    l((29,104),'GND');w('C1.2',(32,63));l((32,63),'GND')
    a('J1',29,68);t('J1.1','J1.2')
    a('J3',210,36);w('U1.15','J3.1');t('J3.2');l((108,35),'STORE')
    v('C3',117,44);v('C4',139,44)
    for x,r in [(117,'C3'),(139,'C4')]:w(r+'.1',(x,35));w(r+'.2',(x,52))
    w((117,52),(139,52));l((139,52),'GND')
    a('J2',210,56);w('U1.14','J2.3');l((109,58),'CAP');t('J2.1')
    v('C5',130,68);v('R7',160,68);v('R8',180,89,True)
    w('C5.1',(130,58));w('C5.2',(130,78));l((130,78),'GND')
    w('R7.1',(160,58));w('R7.2',(160,78),(180,78));w('J2.2',(180,56),'R8.2');l((180,78),'MID')
    w('R8.1',(180,99));l((180,99),'GND')
    t('U1.6','U1.7','U1.8',length=8)
    s.note(114,91,'J2 pin 3    Upper cell +')
    s.note(114,96,'J2 pin 2    Midpoint')
    s.note(114,101,'J2 pin 1    Lower cell −')
    for j,(r,k,net,voltage) in enumerate([('R3','R4','OV','3.89 V nominal overvoltage cutoff'),('R5','R6','UV','2.53 V nominal cell stack cutoff')]):
        y=123+18*j;a(r,39,y,180);a(k,78,y,180 if j==0 else 0)
        t(r+'.2',k+('.1' if j==0 else '.2'),length=7)
        w(r+'.1',k+('.2' if j==0 else '.1'));l((58,y),net)
        s.note(99,y,voltage,1.22)
    s.note(14,150,'J3 pin 1 feeds Link J5 pin 1. Fit R5 on Link and omit R6. Check the variant BOM.')
def loop(s):
    import json
    s.header('Loop    /    Printed NFC winding','Nine turns on the front. Return to two rear pads through two vias. No ground plane or continuous conductor behind the winding.',
       [(14,27,'01   /   Terminal continuity'),(110,27,'02   /   Front copper path')])
    s.put('J1',61,57);s.wire('J1.1',(30,56),(30,58),'J1.2');s.label((30,56),'WIND',180)
    for i,t in enumerate(['J1 pin 1   →   Link J4 pin 1    /    AC0','J1 pin 2   →   Link J4 pin 2    /    AC1',
        'Keep leads short. DC continuity is intentional.','A short between turns can pass ordinary DRC.',
        'Check winding resistance and tune with the final carrier.','Use the RF trim tool after measuring resonance.']):
        s.note(14,73+i*6,t)
    d=json.loads((root/'design/Loop.routes.json').read_text())
    for _,side,x,y,X,Y,w in d['wires']:
        if side:continue
        a=xy(110+3.45*x,30+3.45*y);b=xy(110+3.45*X,30+3.45*Y)
        s.items.append(f'(polyline(pts(xy {a})(xy {b}))(stroke(width .68)(type solid))(fill(type none))(uuid "{s.uidof("turn")}"))')
    s.note(155,70,'26 mm × 26 mm',2,True)
    s.note(155,76,'0.25 mm tracks   /   0.20 mm gap',1.36,True)
    s.note(155,82,'Front view   ·   illustrative scale',1.3,True)
    s.note(14,128,'Projected inductance     3.24 to 3.32 µH',1.72)
    s.note(14,136,'Total target capacitance near 41.5 pF. The tag contributes 28.5 pF nominal.')
    s.note(14,142,'Fit trim on Link after including cable and housing parasitics.')
def link(s):
    a,v,w,l,t=s.put,s.v,s.wire,s.label,s.stub
    s.header('Link    /    Controller','Choose the NFC or solar population before assembly. The drawing shows the NFC values. Both builds use two Eye boards and 2.2 V logic.',
       [(14,22,'01   /   Radio'),(78,22,'02   /   Sensors and clock'),(144,22,'03   /   NFC-V mailbox'),(243,22,'04   /   RF and harvest'),
        (14,121,'05   /   Source and reservoir'),(111,121,'06   /   Supply qualification'),(225,121,'07   /   Linear regulator')])
    right={11:30,5:36,6:38,7:56,8:58,9:64,10:67,13:75,14:87,28:93,29:96,37:102,36:104,35:106}
    rest=[i for i in range(1,42) if i not in right and i not in [1,12,24,39]]+[1,12,24,39]
    assert len(rest)==27
    s.ic('M1',45,67,11,42,{p:28+3*i-67 for i,p in enumerate(rest)},{p:y-67 for p,y in right.items()})
    for i in [1,12,24,39]:
        pin='M1.'+str(i);w(pin,(22,s.pos[pin][1]))
    w((22,97),(22,106));l((22,106),'GND',180)
    t('M1.11','M1.28','M1.29')
    for i,y in [(1,37),(2,57)]:
        r='R'+str(i);j='J'+str(i)
        a(j,115,y);a(r,90,y-8,180);t(r+'.2')
        w(r+'.1',(101,y-8),(101,y-3),j+'.1');l((101,y-8),'VT' if i==1 else 'VR')
        for k in (0,1):
            w('M1.'+str(5+2*(i-1)+k),j+'.'+str(2+k))
            l((76,y-1+2*k),('LT','PT','LR','PR')[2*(i-1)+k])
        t(j+'.4')
    a('Y1',80,81,270,refat=(2.5,-1.2),valat=(2.5,1.2))
    a('C1',105,75);a('C2',105,87,180)
    w('M1.13','C1.1');w('M1.14','C2.2')
    w('Y1.1',(80,75));w('Y1.2',(80,87));l((70,75),'X1');l((70,87),'X2')
    w('C1.2',(118,75),(118,87),'C2.1');l((118,87),'GND')
    a('J3',115,104);t('J3.1','J3.5')
    for i,k in enumerate([37,36,35]):
        pin='M1.'+str(k);w(pin,'J3.'+str(i+2));l((80,102+i*2),s.net(pin))
    s.ic('U1',211,61,13,26,{8:-21,5:1,6:7,7:14,4:21},{1:-21,2:-4,3:17})
    w('U1.8',(143,40));l((143,40),'VDD',180)
    v('R4',146,51);v('R3',163,51);v('C5',182,51,True)
    for n,x in [('R4.1',146),('R3.1',163),('C5.2',182)]:w(n,(x,40))
    w('C5.1',(182,58));l((182,58),'GND')
    w('R3.2',(163,68),'U1.6');l((163,68),'SCL',180)
    w('R4.2',(146,62),'U1.5');l((146,62),'SDA',180);t('U1.4')
    a('R6',251,40);a('D1',282,40,180)
    w('U1.1','R6.1');l((235,40),'VEH');w('R6.2','D1.2');l((264,40),'AN');t('D1.1',length=13)
    a('J4',303,67);v('C6',248,68);v('C7',269,68)
    w('U1.2',(287,57),(287,66),'J4.1')
    w('U1.3',(287,78),(287,68),'J4.2')
    l((235,57),'AC0');l((235,78),'AC1')
    for x,r in [(248,'C6'),(269,'C7')]:
        w(r+'.1',(x,57));w(r+'.2',(x,78))
    s.note(242,87,'J4 goes to Loop. C7 is an unpopulated trim option.')
    s.note(144,98,'NFC     Fit R6 and omit R5. The reader must maintain its field. Use the factory fixture once on a new tag.')
    s.note(144,104,'Solar   Omit U1, R3, R4, R6, C5, C6, C7 and D1. Fit R5. Change R7 to 2.49 M. Leave J4 open.')
    s.note(144,110,'SWD     J3 pin 5 is a sense input to the probe. Do not drive VDD. P0.21 only acts as RESET with separate pin configuration.')
    # Lower half. The disconnected J5 source is populated only for the solar version.
    a('J5',38,138);t('J5.1','J5.2')
    a('R5',68,137,180);t('R5.2');w('R5.1',(104,137));l((104,137),'VIN')
    a('TP1',107,147);w('TP1.1',(89,147),(89,137))
    for x,k in [(24,8),(41,9),(58,10),(75,14)]:
        v('C'+str(k),x,166,k!=14)
        w((x,156),'C'+str(k)+('.2' if k!=14 else '.1'))
        w((x,176),'C'+str(k)+('.1' if k!=14 else '.2'))
    w((24,156),(89,156),(89,147));w((24,176),(75,176));l((75,176),'GND')
    s.ic('U2',171,161,10,17,{6:-13,3:-6,4:3,5:9,2:13},{1:0})
    v('R7',128,145,True);v('R8',128,169);a('R9',164,131,180);v('C11',198,142)
    w('R7.2',(128,135));l((128,135),'VIN')
    w('R7.1','R8.1');w((128,155),'U2.3');l((128,155),'SENSE',180)
    w('R8.2',(128,182));l((128,182),'GND')
    w('R9.1',(185,131),(185,161));w('R9.2',(143,131),(143,155))
    # R9.1 is EN and R9.2 is SENSE, so orientation is reversed.
    w('U2.4',(150,164),(150,170),'U2.5');l((150,164),'BAND',180)
    t('U2.2','U2.6');w('C11.1',(198,134));l((198,134),'VIN')
    w('C11.2',(198,151));l((198,151),'GND')
    s.ic('U3',254,155,10,14,{1:-10,3:6,2:11},{5:-10,4:6})
    w('U2.1','U3.3');l((205,161),'EN');t('U3.2')
    v('C12',222,153,True);w('U3.1',(222,145),'C12.2');l((222,145),'VIN',180)
    w('C12.1',(222,160));l((222,160),'GND',180)
    v('C13',287,157);w('U3.5',(287,145),'C13.1');l((275,145),'VDD')
    w('C13.2',(287,170));l((287,170),'GND',180)
    a('TP2',311,145);a('TP3',311,170)
    w('TP2.1',(287,145));w('TP3.1',(287,170))
    v('C3',26,203,True);v('C4',48,203,True)
    w('C3.2',(26,193),(48,193),'C4.2');l((26,193),'VDD',180)
    w('C3.1',(26,213),(48,213),'C4.1');l((26,213),'GND',180)
    s.note(63,194,'C3 and C4 bypass the module. Its chip antenna needs clear space on every copper layer.')
    s.note(63,201,'Reservoir    Measure the combined C8, C9, C10 and C14 capacitance under bias. Target at least 150 µF near 3 V.')
    s.note(63,208,'NFC     R7 = 1.87 M. Nominal start at 2.915 V and cutoff at 2.444 V.')
    s.note(63,215,'Solar   R7 = 2.49 M. Nominal start at 3.469 V and cutoff at 2.764 V.')
def draw(b,d):
    s=Sheet(b);globals()[b.name.lower()](s);s.finish(d)
if __name__=='__main__':
    for n in sys.argv[1:]:draw(boards[n],root/'hardware'/n)
