"""Circuit symbols and actual point-to-point wiring used in both the
EasyEDA Pro project and the schematic book. Coordinates increase right/down.
One symbol definition per part. Reversible two-terminal passives rotate 180°.
"""
from boards import *
from collections import defaultdict
def getvalue(c):
    return {'1n':'1 nF','1k':'1 k','1M':'1 M','220R':'220 R','100M_OPT':'100 M   DNP','100M':'100 M','10u':'10 uF','100n':'100 nF','10M':'10 M','300k':'300 k','75p':'75 pF','51M':'51 M   DNP',
      'PIN14':'14 pin  rear','PIN15':'15 pin  rear','SOCKET14':'14 way  socket','SOCKET15':'15 way  socket','OUT14':'14 pin  logic','GIGA14':'14 pin  3V3','SUPPLY2':'1.20 V input','REF2':'VTH sense','VA2':'1.20 V bench','VB2':'3.3 V bench','TEST2':'Injection'}.get(c.part,c.part)
class Graphics:
    def __init__(self):
        self.pins={};self.paths=[];self.circles=[];self.labels=[]
    def path(self,*v):self.paths.append(list(v))
    def rect(self,x0,y0,x1,y1):self.path((x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0))
    def pin(self,n,x,y,ang,length=10):self.pins[n]=(x,y,ang,length)
    def note(self,x,y,label,sz=8):self.labels.append((x,y,label,sz))
def draw_symbol(c):
    w=Graphics();part=c.part
    if c.fp in ('0603','0805'):
        hor=part in ('1k','220R','100M')
        def tr(pts):return [(y,x) if hor else (x,y) for x,y in pts]
        w.pin(1,*tr([(0,-20)])[0],0 if hor else 270)
        w.pin(2,*tr([(0,20)])[0],180 if hor else 90)
        if c.ref[0]=='C':
            w.path((0,-10),(0,-2));w.path((0,2),(0,10))
            for q in [-2,2]:w.path((-9,q),(9,q))
        else:w.path(*tr([(0,-10),(-5,-8),(5,-4),(-5,0),(5,4),(-5,8),(0,10)]))
    elif part in ('SFH2704','VEMD4010X01'):
        an=2 if part=='SFH2704' else 1
        w.pin(an,0,-30,270);w.pin(3-an,0,30,90)
        w.path((0,-20),(0,-9));w.path((0,8),(0,20))
        w.path((-9,-9),(9,-9),(0,8),(-9,-9));w.path((-10,8),(10,8))
        w.note(12,-17,'A'+str(an),7);w.note(12,17,'K'+str(3-an),7)
        for y in (-9,0):
            w.path((-28,y-9),(-15,y));w.path((-17,y-5),(-15,y),(-20,y))
    elif part=='TLV3691IDCKR':
        w.pin(1,-45,-15,0,15);w.pin(2,-5,50,90,25);w.pin(3,-45,15,0,15);w.pin(4,45,0,180,15);w.pin(5,-5,-50,270,25)
        w.path((-30,-40),(-30,40),(30,0),(-30,-40))
        w.path((-5,25),(-5,23));w.path((-5,-25),(-5,-23))
        for y in [-15,15]:w.path((-24,y),(-14,y))
        w.path((-19,-20),(-19,-10))
        for q in [(1,-37,-22),(2,2,41),(3,-37,8),(4,38,-7),(5,2,-40)]:w.note(q[1],q[2],str(q[0]))
    elif part=='TMUX1101DCKR':
        w.pin(1,40,0,180);w.pin(2,-40,0,0);w.pin(3,20,40,90,15);w.pin(4,0,40,90,15);w.pin(5,0,-40,270,15)
        w.rect(-30,-25,30,25);w.path((-30,0),(-11,0),(10,-10));w.path((11,0),(30,0))
        for n in (-10,10):w.circles.append((n,0,1.5))
        w.path((0,1),(0,8));w.note(0,15,'SEL');w.note(-20,-9,'S');w.note(20,-9,'D')
        for a in [(1,35,-7),(2,-35,-7),(3,27,33),(4,-7,33),(5,7,-32)]:w.note(a[1],a[2],str(a[0]),7)
    elif part=='PIN-4X4D':
        w.rect(-75,-242,75,242)
        for q in c.pads:
            side=-1 if q.n<=24 else 1
            y=((q.n if side<0 else 49-q.n)-12.5)*20
            w.pin(q.n,90*side,y,0 if side<0 else 180,15)
            w.note(54*side,y,q.fn,9);w.note(83*side,y-6,str(q.n),7)
    elif c.fp=='PW24':
        w.rect(-70,-325,70,325)
        for t in range(8):
            y=-245+70*t
            w.pin(t+3,-90,y,0,20);w.pin(21-t,90,y,180,20)
            for side,n,func in [(-1,t+3,'A'),(1,21-t,'B')]:
                w.note(side*80,y-6,str(n),8);w.note(side*53,y,func+str(t+1),10)
            w.path((-26,y),(26,y),(18,y-4));w.path((26,y),(18,y+4))
        for n,x in [(1,-50),(23,20),(24,50)]:
            w.pin(n,x,-345,270,20);w.note(x,-308,'VA' if n==1 else 'VB');w.note(x+7,-337,str(n))
        for n,x in [(11,-30),(12,0),(13,30)]:
            w.pin(n,x,345,90,20);w.note(x,313,'GND');w.note(x+8,336,str(n))
        w.pin(2,-90,-295,0,20);w.note(-53,-295,'DIR',9);w.note(-80,-301,'2')
        w.pin(22,90,295,180,20);w.note(51,295,'OE_N',9);w.note(80,289,'22')
    elif c.fp.startswith('P254'):
        # Header anchor is the terminal of pin 1, to ease bus drawings.
        side=-1 if part=='REF2' else 1
        w.rect(-40*side,-10,-15*side,(len(c.pads)-1)*20+10)
        for q in c.pads:
            y=(q.n-1)*20;w.pin(q.n,0,y,180 if side==1 else 0,15)
            w.note(-27*side,y,str(q.n),9)
    else:raise KeyError(c)
    assert set(w.pins)=={q.n for q in c.pads}
    return w
def flip(c):
    if c.fp not in ('0603','0805'):return False
    # Top/left of the passive in the schematic should be the source or signal.
    n=c.pads[0].net
    if c.part=='100M':return n!='INJ'
    if c.part=='1k':return not n.startswith('Q')
    return n=='GND'
def bounds(s):
    pts=[p[:2] for p in s.pins.values()]+sum(s.paths,[])
    xx,yy=zip(*pts);return [min(xx),min(yy),max(xx),max(yy)]
class Sheet:
    def __init__(self,b,page,cs,index):
        self.name=b.name;self.page=page;self.index=index;self.cs={c.ref:c for c in cs}
        self.pos={};self.labels={};self.texts=[];self.wires=[];self.w=0;self.h=0;self.off=(0,0)
        self.subtitle=''
    def note(self,x,y,s,sz=10,align='LEFT_MIDDLE'):
        self.texts.append((x+self.off[0],y+self.off[1],s,sz,align))
    def add(self,r,x,y,label=(15,-5),vertical=True,sz=10):
        c=self.cs[r];assert r not in self.pos
        self.pos[r]=(x+self.off[0],y+self.off[1],flip(c))
        xx=x+label[0]+self.off[0];yy=y+label[1]+self.off[1]
        self.labels[r]=[(xx,yy,r,sz+1),(xx+(0 if vertical else 34),yy+(13 if vertical else 0),getvalue(c),sz)]
    def wire(self,net,points,lab=None):
        # One WIRE record can have multiple branches. Branch nodes are explicit endpoints.
        if type(points[0])==tuple:points=[points]
        x,y=self.off
        paths=[[(u+x,v+y) for u,v in path] for path in points]
        self.wires.append((net,paths,((x+lab[0],y+lab[1]) if lab else None)))
    def term(self,r,n):
        xx,yy,rot=self.pos[r]
        u,v,*_=draw_symbol(self.cs[r]).pins[n];k=-1 if rot else 1
        return (xx+k*u,yy+k*v)
    def snap(self):
        # EasyEDA default 0.05 in grid. Pins already have local offsets in multiples of 5.
        def g(z):return round(z/5)*5
        def v(pt):return (g(pt[0]),g(pt[1]))
        for ref,(x,y,rot) in self.pos.items():
            self.pos[ref]=(g(x),g(y),rot)
            self.labels[ref]=[(u+g(x)-x,t+g(y)-y,l,h) for u,t,l,h in self.labels[ref]]
        self.wires=[(n,[[v(pt) for pt in line] for line in paths],v(lab) if lab else None) for n,paths,lab in self.wires]
        return self
    def validate(self):
        assert set(self.pos)==set(self.cs),(self.name,self.page,set(self.cs)-set(self.pos))
        nodes={};segments=[]
        for net,paths,lab in self.wires:
            for path in paths:
                for pos in path:
                    assert nodes.setdefault(pos,net)==net,(self.name,self.page,pos,net)
                for a,b in zip(path,path[1:]):
                    assert (a[0]==b[0])^(a[1]==b[1]),(self.page,a,b)
                    segments.append((net,a,b))
        for r,c in self.cs.items():
            for p in c.pads:
                t=self.term(r,p.n)
                assert nodes.get(t,'')==p.net,(self.name,self.page,r,p.n,t,nodes.get(t),p.net)
        for n,a,b in segments:
            for p,m in nodes.items():
                if min(a[0],b[0])<=p[0]<=max(a[0],b[0]) and min(a[1],b[1])<=p[1]<=max(a[1],b[1]):
                    assert m==n and p in [a,b],('wire intersection',self.name,self.page,m,n,a,b,p)
        return self
def connector(sh,c,x,y,cap):
    sh.add(c.ref,x,y,(-40,-52));sh.note(x-40,y-76,cap,12)
    for p in c.pads:
        yy=y+(p.n-1)*20;sh.wire(p.net,[(x,yy),(x+88,yy)],(x+40,yy))
def cell(sh,i):
    add=sh.add;wire=sh.wire;note=sh.note
    m=vm(i);q=f'Q{i:02}';z=f'Z{i:02}'
    note(0,0,'PIXEL  %02d'%i,15)
    add(f'U{i}',310,115,(15,-63));add(f'U{100+i}',230,270,(-123,-38),True,9)
    add(f'C{i}',80,145);add(f'R{i}',155,145,(12,-5),True,9)
    add(f'R{100+i}',510,115,(-18,-34));add(f'R{400+i}',340,270,(-17,-34))
    add(f'C{100+i}',490,260,(12,-6),True,9);add(f'C{200+i}',580,260,(12,-6),True,9)
    wire(m,[[(0,100),(30,100),(80,100),(155,100),(265,100)],[(80,100),(80,125)],[(155,100),(155,125)],[(30,100),(30,270),(190,270)]],(40,100))
    wire(T,[(212,130),(265,130)],(238,130))
    wire(G,[[(80,165),(80,185),(155,185),(305,185),(355,185)],[(155,165),(155,185)],[(305,165),(305,185)]],(330,185))
    wire(V,[(305,65),(305,35),(245,35)],(274,35))
    wire(q,[[(355,115),(427,115),(490,115)],[(427,115),(427,348),(230,348),(230,310)]],(390,115))
    wire(out(i),[(530,115),(615,115)],(577,115))
    wire(V,[(230,230),(230,214),(291,214)],(264,214))
    wire(G,[(250,310),(250,325),(310,325)],(283,325))
    wire(z,[(270,270),(320,270)],(293,270))
    wire(G,[(360,270),(408,270)],(385,270))
    wire(V,[[(490,240),(490,210),(580,210),(580,240)]],(530,210))
    wire(G,[(490,280),(490,310),(580,310),(580,280)],(530,310))
    note(462,185,'LOCAL BYPASS',10)
    note(0,321,'RESET  /  HIGH = ON',9)
def core_supply(sh):
    a=sh.add;w=sh.wire
    sh.note(35,35,'POWER AND THRESHOLD',14)
    a('J5',85,110,(-40,-43));a('J6',755,210,(-16,-43))
    a('C302',205,220);a('C303',300,220);a('R301',440,160);a('R302',440,265);a('C301',575,265)
    w(V,[[(85,110),(205,110),(300,110),(440,110),(440,140)],[(205,110),(205,200)],[(300,110),(300,200)]],(144,110))
    w(G,[[(85,130),(110,130),(110,320),(205,320),(300,320),(440,320),(575,320),(730,320),(730,230),(755,230)],
         [(205,240),(205,320)],[(300,240),(300,320)],[(440,285),(440,320)],[(575,285),(575,320)]],(155,320))
    w(T,[[(440,180),(440,210),(575,210),(755,210)],[(440,210),(440,245)],[(575,210),(575,245)]],(670,210))
    sh.note(565,115,'34.95 mV nominal at 1.20 V',11)
    sh.note(565,137,'Remove R301 and R302 for external drive.',10)
def sheet(b,page,cs,index):
    sh=Sheet(b,page,cs,index);name=b.name
    if page.startswith('Pixel'):
        sh.w,sh.h=1380,798
        sh.subtitle='The comparator closes the reset switch. R1 to R24 are optional. For D and H use 470 pF for integration. For I use 2.2 nF.'
        start=int(page[6:8])
        for ix in range(4):
            sh.off=(35+(ix%2)*680,30+385*(ix//2))
            cell(sh,start+ix)
    elif page=='Interface':
        if name=='CORE24':
            sh.w,sh.h=855,800
            sh.subtitle='Optical head on J1 / J2. Pulses on J3 / J4. Leave channels 17 to 24 empty for 16-pixel builds.'
            core_supply(sh);y=455
        else:
            sh.w,sh.h=(1090,460) if name=='READ24' else (740,455)
            sh.subtitle='All connector numbers refer to the printed square pin 1. Names join sheets within this board.'
            y=110
        hdr=[c for c in cs if len(c.pads)>2]
        notes={'CORE24':['HEAD  LEFT','HEAD  RIGHT','OUT  LEFT','OUT  RIGHT'],'READ24':['CORE J3','CORE J4','GIGA LEFT','GIGA RIGHT']}.get(name,['TO CORE J1','TO CORE J2'])
        for j,c in enumerate(hdr):connector(sh,c,85+j*(208 if len(hdr)>2 else 200),y,notes[j])
        if name=='READ24':
            for j in range(2):connector(sh,sh.cs['J'+str(5+j)],924,150+j*167,'EXTERNAL VA' if not j else 'HOST VB')
        elif name=='TEST24':
            connector(sh,sh.cs['J3'],490,110,'CALIBRATED INPUT')
            sh.note(450,230,'Keep INJ between 0 and 1 V.',12)
            sh.note(450,253,'Begin at zero with both grounds tied.',11)
            sh.note(450,290,'Fit R101 to R124 only for the',11)
            sh.note(450,310,'51 M shunt stress test.',11)
        elif name in heads:
            sh.note(440,70,name+'   /   FRONT VIEW',15)
            for i in range(heads[name][1]):sh.note(440,118+28*i,'     '.join(vm(4*i+j) for j in range(1,5)),13)
            sh.note(440,340,'Rear headers mate with the mainboard.',11)
            if name in ('S16','P16'):sh.note(440,367,'M17 through M24 are grounded on this head.',10)
    elif page=='Sensor' and name=='P16':
        sh.w,sh.h=790,590;sh.subtitle='Provisional OSI LCC48 mapping. Leave SD pins open for review. Never substitute the UDT variant.'
        sh.add('D1',215,303,(-74,-285))
        for p in cs[0].pads:
            if p.net:
                u,v=sh.term('D1',p.n);k=-1 if p.n<=24 else 1
                sh.wire(p.net,[(u,v),(u+k*78,v)],(u+k*38,v))
        sh.note(450,86,'WINDOW VIEW',16)
        for j,n in enumerate(OSI):
            xx=450+(j%4)*79;yy=132+(j//4)*60
            sh.note(xx,yy,f'{chr(65+j)}   {n}',12)
            sh.note(xx,yy+18,vm(j+1),11)
        for j,t in enumerate(['K18 is the common cathode.','SD1 and SD25 need vendor guidance.','NC pins remain open.','Verify the package and shunt before use.']):sh.note(450,405+j*27,t,11)
    elif page=='Sensor':
        ny=heads[name][1]
        sh.w,sh.h=740,152*ny+15
        sh.subtitle='Anode to membrane. Common cathodes return to ground. The arrangement follows the front of the PCB.'
        for row in range(ny):
            sh.off=(0,row*152+5);pts=[]
            for col in range(4):
                i=4*row+col+1;x=68+col*177
                sh.add(f'D{i}',x,78,(35,-6))
                sh.wire(vm(i),[(x,48),(x,22),(x+60,22)],(x+32,22))
                pts.append((x,124))
            sh.wire(G,[pts+[(670,124)]]+[[q,(q[0],108)] for q in pts],(635,124))
    elif page.startswith('Fixture'):
        sh.w,sh.h=1080,772;sh.subtitle='100 M converts the common drive into a test current. The 51 M shunts are optional.'
        off=0 if page.endswith('1') else 12
        for j in range(12):
            i=j+off+1;sh.off=(22+354*(j%3),18+(j//3)*186)
            sh.note(0,0,'TEST %02d'%i,12)
            sh.add('R'+str(i),88,50,(-17,-35));sh.add('C'+str(i),155,96)
            sh.add('R'+str(100+i),239,96,(12,-5),True,9)
            sh.wire('INJ',[(0,50),(68,50)],(31,50))
            sh.wire(vm(i),[[(108,50),(155,50),(239,50),(295,50)],[(155,50),(155,76)],[(239,50),(239,76)]],(270,50))
            sh.wire(G,[(155,116),(155,142),(239,142),(239,116)],(194,142))
    elif page.startswith('Bus'):
        sh.w,sh.h=800,855;sh.subtitle='SN74LXC8T245. DIR high, OE_N low. Schmitt inputs tolerate slow comparator edges. Power this board separately.'
        i=int(page[-1]);sh.add('U'+str(i),377,410,(-4,-390))
        sh.add('C'+str(i),640,107);sh.add('C'+str(i+10),730,107)
        sh.wire(V,[(640,87),(640,66),(594,66)],(617,66))
        sh.wire('V33',[(730,87),(730,66),(775,66)],(751,66))
        sh.wire(G,[(640,127),(640,153),(730,153),(730,127)],(680,153))
        sh.wire(V,[[(327,65),(327,44),(217,44),(217,115),(287,115)]],(266,44))
        sh.wire('V33',[[(397,65),(397,49),(427,49),(482,49)],[(427,65),(427,49)]],(457,49))
        sh.wire(G,[[(347,755),(347,780),(377,780),(407,780),(476,780)],[(377,755),(377,780)],[(407,755),(407,780)]],(440,780))
        sh.wire(G,[(467,705),(543,705)],(500,705))
        for j,n in enumerate(sum(BANKS,[])[8*i-8:8*i]):
            y=165+70*j
            sh.add('R'+str(n),146,y+30,(15,-7),True,9)
            sh.wire(out(n),[[(32,y),(146,y),(287,y)],[(146,y),(146,y+10)]],(73,y))
            sh.wire(G,[(146,y+50),(146,y+57),(210,y+57)],(177,y+57))
            sh.wire(bit(n),[(467,y),(590,y)],(525,y))
            sh.note(620,y,'to GIGA D'+str(n+21),11)
    else:raise ValueError((name,page))
    return sh.snap().validate()
def sheets(b):
    groups=defaultdict(list)
    for c in b.components:groups[c.page].append(c)
    return [sheet(b,p,cs,i+1) for i,(p,cs) in enumerate(groups.items())]
if __name__=='__main__':
    for name,b in all_boards().items():
        for sh in sheets(b):print(name,sh.page,len(sh.pos),len(sh.wires))

