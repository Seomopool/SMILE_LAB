"""Vector schematic book generated from the same graphic objects and wire nets as EasyEDA."""
from ink import *
from drawing import *
from collections import Counter
from audit import writefile
from model import designs,save
def tone(n):
    if n==G:return grey
    if n in [V,'V33']:return rust
    if n==T:return violet
    if n.startswith(('Q','OUT','B')):return blue
    if n.startswith(('Z','INJ')):return amber
    return teal
def ohm(c,t):
    if c.ref[0]=='R':
        a=t.replace('220 R','220 ').replace('  DNP','  DNP')
        return ((a.split('   ')[0]+'Ω')+('   DNP' if 'DNP' in t else '')).replace('RΩ','Ω')
    return t.replace('10 uF','10 µF')
def circuit(d,sh,bbox):
    left,top,dx,dy=bbox;k=min(dx/sh.w,dy/sh.h)
    x0=left+.5*(dx-sh.w*k);y0=top+.5*(dy-sh.h*k)
    def point(x,y):return (x0+x*k,y0+y*k)
    for x,y,s,sz,al in sh.texts:d.txt(*point(x,y),s,k*sz,'B' if sz>=12 else 'R',ink if sz>=12 else grey)
    if sh.page.startswith('Pixel'):
        d.ln(*point(679,14),*point(679,777),rule);d.ln(*point(12,396),*point(1350,396),rule)
    for n,paths,lab in sh.wires:
        ct=Counter()
        for line in paths:
            for a,b in zip(line,line[1:]):ct[a]+=1;ct[b]+=1
            d.path([point(*p) for p in line],tone(n),k*1.25)
        for p,t in ct.items():
            if t>2:d.dot(*point(*p),k*2.75,tone(n))
        if lab:d.txt(*point(lab[0],lab[1]-7),n,9*k,'MB',tone(n),'c')
    for r,c in sh.cs.items():
        a=draw_symbol(c);cx,cy,rot=sh.pos[r];m=-1 if rot else 1
        def pt(x,y):return point(cx+x*m,cy+y*m)
        cc=grey if c.dnp else ink
        for v in a.paths:d.path([pt(*xy) for xy in v],cc,1.45*k)
        for x,y,radius in a.circles:d.dot(*pt(x,y),radius*k,white,cc,1.25*k)
        for x,y,s,sz in a.labels:d.txt(*pt(x,y),s,k*sz,'MB',cc,'c')
        for n,(x,y,ang,ll) in a.pins.items():
            dx,dy={0:(ll,0),180:(-ll,0),90:(0,-ll),270:(0,ll)}[ang]
            d.ln(*pt(x,y),*pt(x+dx,y+dy),cc,1.25*k)
            if not c.pads[n-1].net:
                d.ln(*pt(x-2.5,y-2.5),*pt(x+2.5,y+2.5),amber,1.2*k)
                d.ln(*pt(x-2.5,y+2.5),*pt(x+2.5,y-2.5),amber,1.2*k)
        for j,(x,y,t,sz) in enumerate(sh.labels[r]):
            txt=ohm(c,t) if j else t
            d.txt(*point(x,y),txt,k*sz,('B' if j==0 else 'R'),amber if c.dnp else cc)
def introduction(d):
    d.title('01   /   SIGNAL PATH','One pixel, from light to pulse','This example uses the S16 head and channel 1. The wiring, reference designators and polarities follow CORE24.','first')
    sh=Sheet(main(),'One',[],1)
    sh.cs={c.ref:c for c in main().components if c.ref in ['U1','U101','R1','R101','R401','C1','C101','C201']}
    sh.cs['D1']=head('S16').components[2]
    sh.off=(184,30);cell(sh,1);sh.texts=sh.texts[1:]
    sh.off=(0,0);sh.w=820;sh.h=398
    sh.add('D1',72,184,(30,-5),True,9)
    sh.wire('M01',[(72,154),(72,130),(184,130)])
    sh.wire(G,[(72,214),(72,250),(136,250)],(103,250))
    sh.note(16,30,'HEAD   /   S16',13);sh.note(187,30,'CORE24   /   CH 01',13)
    sh.note(40,315,'J1.2  to  J1.2',10);sh.note(40,331,'K on pad 1',10)
    sh.note(650,75,'J3.2  to  READ24 J1.2',10)
    sh.validate()
    d.box(39,115,d.w-78,462,'#F7FAFA',8)
    circuit(d,sh,(47,126,d.w-94,440))
    d.ln(343,139,343,543,rule,.94,[4,4])
    d.txt(55,604,'FOLLOW THE LOOP',10,'MB',teal)
    notes=[('1   Integrate',teal,'Light drives D1 from cathode to anode internally. Its anode charges the M01 node. C1 sets most of the charge per pulse. R1 is open by default.'),
      ('2   Compare',violet,'U1 compares M01 at pin 1 with VTH at pin 3. A 34.95 mV reference and 17 mV typical hysteresis give a modeled rising threshold of 43.45 mV.'),
      ('3   Reset',amber,'Q01 goes high and closes U101. C1 discharges via switch pins 2 and 1 through R401 to ground. Below the lower trip point the switch reopens.'),
      ('4   Read',blue,'R101 isolates the output cable from the feedback path. Measure pulse intervals at OUT01. READ24 sends the translated bit to GIGA D22.')]
    for j,(head0,clr,body) in enumerate(notes):
        x=55+274*j;d.ln(x,623,x+247,623,clr,2.2);d.txt(x,645,head0,15,'B',clr)
        d.para(x,672,248,body,11.6,17,ink)
    d.txt(55,781,'DNP means leave open. An isolated label joins other occurrences on that board. Use the connector table on the next page to cross between boards.',10.8,'R',grey)
    d.foot()
def mapping(d):
    d.title('02   /   PIN MAP','Trace all 24 channels','Projection from the front of the assembled stack. The head connectors are on the rear. Pin 1 is square.','pins')
    rows=[];exp=[]
    gpios=['PJ12','PG13','PG12','PJ0','PJ14','PJ1','PJ15','PJ2','PK3','PJ3','PK4','PJ4','PK5','PJ5','PK6','PJ6','PJ7','PI14','PE6','PK7','PI15','PI10','PG10','PI13']
    for m in range(1,25):
        j=int(m in BANKS[1]);pin=2+BANKS[j].index(m);pos=sum(BANKS,[]).index(m)
        translator=pos//8+1;leg=pos%8;row,col=divmod(m-1,4)
        left=f'J{1+j}.{pin}';right=f'J{3+j}.{pin}'
        ptxt=(chr(64+m)+' / '+str(OSI[m-1])) if m<=16 else '—'
        rows.append([str(m),f'{row+1}, {col+1}',ptxt,left,f'U{m} / U{100+m}',right,left,f'U{translator}   {leg+3} → {21-leg}',right,'D'+str(m+21),gpios[m-1]])
        for code,(hd,opt,_,_) in designs.items():
            ny=heads[hd][1]
            if m>4*ny:continue
            flip=opt!='fan'
            exp.append(dict(code=code,head=hd,channel=m,physical_row=row+1,physical_col=col+1,scene_row=(ny-row if flip else row+1),scene_col=(4-col if flip else col+1),P16_pin=OSI[m-1] if hd=='P16' else '',anode=('D1.'+str(OSI[m-1]) if hd=='P16' else 'D%d.%d'%(m,1 if hd=='V24' else 2)),head_to_core=left,membrane=vm(m),comparator=f'U{m}',reset_switch=f'U{m+100}',reset_resistor=f'R{m+400}',pulse=out(m),core_output=right,READ_input=left,level_shifter=f'U{translator}',A_pin=leg+3,B_pin=21-leg,READ_output=right,GIGA_D=m+21,gpio=gpios[m-1]))
    save('end_to_end',exp)
    widths=[54,84,106,94,125,91,94,136,98,82,75]
    d.tbl(76,118,widths,['Ch','Row, col','P16 / pin','Head = core','Cmp / reset','Core out','Read in','Translator pins','Read out','GIGA','MCU'],rows,rh=22.8,sz=11.2,align=['c']*11,fixed=(0,3,5,6,8,9,10),emph=[0,3,12,15,16,23])
    d.txt(76,716,'GROUNDS',10.5,'MB',teal)
    d.para(76,740,483,'Pins 1 and 14 on both banks are ground. J2 on the head and core has a fifteenth ground. On S16 and P16 the final eight membrane positions return to ground.',11.2,16)
    d.txt(625,716,'ORIENTATION',10.5,'MB',teal)
    d.para(625,740,492,'The fans A, C, H and I preserve order. The common aperture and lenses rotate the scene by 180°. To look at the rear header, reverse left and right while keeping the top edge up.',11.2,16)
    d.foot()
def outline(d,sets):
    d.title('03   /   SHEET INDEX','How the boards fit together','Select a row below to jump to that group of sheets. Reference designators restart on each PCB.','sheetindex')
    x=52;Y=175
    for j,(w,title1,sub,co) in enumerate([(204,'Optical head','S16, S24, P16 or V24',teal),(265,'CORE24','1.2 V • integrate and reset',blue),(238,'READ24','External 1.2 V and 3.3 V',violet),(176,'GIGA R1','D22 through D45',ink)]):
        d.box(x,Y,w,82,light,6);d.ln(x,Y,x+w,Y,co,3);d.txt(x+15,Y+28,title1,16,'B',co);d.txt(x+15,Y+55,sub,11,'R',ink)
        if j<3:d.txt(x+w+32,Y+39,'→',25,'B',grey,'c')
        x+=w+64
    d.txt(52,133,'DURING A BENCH TEST',11,'MB',teal)
    d.para(52,286,1080,'TEST24 replaces the head for injection tests. During RF operation only the head and CORE24 are budgeted as sensor hardware. The RF host must accept 1.2 V pulses, capture all fitted channels and stay within the remaining power. READ24 and the GIGA stay on the bench.',12,18)
    desc={'CORE24':'Threshold supply, four-way pixel sheets and 24 independent pulse outputs','S16':'Four by four SFH 2704 array for A, B, H and I','S24':'Four by six SFH 2704 array for option C','V24':'Four by six VEMD4010X01 array for option D','P16':'OSI common-cathode array for options E, F and G. Check SD terminals.','READ24':'Schmitt-input translators, input loads and GIGA headers','TEST24':'Sensor-free injection and optional 51 MΩ shunts'}
    cur=4
    for k,(b,s) in enumerate(sets):
        yy=358+47*k;d.box(52,yy,1084,40,pale if k==0 else light,4)
        key=b+'1'
        d.txt(72,yy+20,b,13,'MB',teal,link=key)
        d.txt(225,yy+20,desc[b],12,'R',ink,link=key)
        d.txt(1112,yy+20,f'{cur:02} – {cur+len(s)-1:02}   →',12,'MB',teal,'r',link=key)
        cur+=len(s)
    d.para(52,724,1084,'CORE24 shows the 1 nF default. Fit C1 through C24 with 470 pF for D. For H and I fit C1 through C16 with 470 pF and 2.2 nF respectively. With a 16-channel build, leave channels 17 through 24 unpopulated. Use the BOM for the selected option.',12.2,18)
    d.foot()
def book():
    d=Doc(BASE/'Circuit_Atlas.pdf',landscape(A3),'NanoEye V2 • circuit atlas','CIRCUIT ATLAS',43)
    boards=all_boards();sets=[(k,sheets(boards[k])) for k in ['CORE24','S16','S24','V24','P16','READ24','TEST24']]
    introduction(d);mapping(d);outline(d,sets)
    for n,ss in sets:
        for sh in ss:
            d.title('SHEET %02d   /   %s'%(sh.index,n),n+'    /    '+sh.page.replace('-', '–'),sh.subtitle,n+str(sh.index))
            circuit(d,sh,(43,114,d.span,d.h-181))
            d.foot('R12    /    '+n+'    /    DNP = LEAVE OPEN    /    LAB PROTOTYPE')
            d.txt(d.w-136,d.h-23,'Index   ↑',9,'B',teal,link='sheetindex')
    d.close()
if __name__=='__main__':book()
