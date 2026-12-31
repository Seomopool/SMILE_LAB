"""Vector layout maps, stack, bracket and mask drawings from the same CAD coordinates."""
from reportdata import *
from boards import all_boards,BANKS,OSI
from verify import copper
from itertools import product
brds=all_boards()
gold='#EFB663';sil='#ADD2CB';boardc='#E8F4F0';pcolor='#385968';tint='#FAE8D5';ng='#CCD9DF'
class Assembly(Doc):
    def __init__(self):
        super().__init__(BASE/'Assembly_Drawings.pdf',landscape(A3),'NanoEye V2 | Assembly and mechanical drawings','ASSEMBLY DRAWINGS',42)
    def hdr(self,t,s,m):
        self.title('DIMENSIONS IN mm    /    '+t,s,m)
    def sub(self,x,y,s,w=440,color=teal):
        self.txt(x,y,s,11,'MB',color,mw=w)
        self.ln(x,y+12,x+w,y+12)
    def note(self,x,y,w,t,b,col=teal):
        self.txt(x,y,t,12.7,'B',col,mw=w)
        return self.para(x,y+22,w,b,11.7,16.2)
    def end(self,s='UNBUILT    /    dimensions control, do not scale    /    X right, Y down on the front'):
        self.foot('R12    /    '+s)
def hdim(d,x,u,y,lab,extr=None,sz=10.5):
    if u<x:x,u=u,x
    d.ln(x,y,u,y,grey)
    for t in (x,u):
        if extr is not None:d.ln(t,extr,t,y+(4 if extr<y else -4),rule,.75)
        d.ln(t-3,y+3,t+3,y-3,grey,1)
    w=length(lab,'MB',sz)+9
    if u-x>w+8:d.box((u+x-w)/2,y-7,w,14,white);z=y
    else:z=y-11
    d.txt((u+x)/2,z,lab,sz,'MB',ink,'c')
def vdim(d,x,y,v,lab,extr=None,sz=10.5):
    if y>v:y,v=v,y
    d.ln(x,y,x,v,grey)
    for t in (y,v):
        if extr is not None:d.ln(extr,t,x+(4 if extr<x else -4),t,rule,.75)
        d.ln(x-3,t+3,x+3,t-3,grey,1)
    w=length(lab,'MB',sz)+9
    d.pdf.saveState();d.pdf.translate(x,d.h-(y+v)*.5);d.pdf.rotate(90)
    d.box(-w/2,d.h-7,w,14,white)
    d.pdf.setFillColor(HexColor(ink));d.pdf.setFont('MB',sz);d.pdf.drawCentredString(0,-sz*.32,lab);d.pdf.restoreState()
def boardmap(d,n,cx,cy,s,back=False,lim=24,net=True,refs=True):
    b=brds[n];a=-1 if back else 1
    X=lambda x:cx+a*x*s;Y=lambda y:cy+y*s
    d.box(cx-s*b.w/2,cy-s*b.h/2,s*b.w,s*b.h,boardc,line=teal,lw=1.3)
    if net:
        for name,l,x,y,*t in copper(b):
            if l==(3 if back else 0):
                d.ln(X(x),Y(y),X(t[0]),Y(t[1]),sil if name.startswith('M') else '#D0E5DD',s*.13)
            elif l==-1:d.dot(X(x),Y(y),s*.19,'#C4DCD8')
    for x,y,h,_ in b.holes:
        d.dot(X(x),Y(y),h*s/2,white,grey)
        d.ln(X(x)-4,Y(y),X(x)+4,Y(y),ng,.75);d.ln(X(x),Y(y)-4,X(x),Y(y)+4,ng,.75)
    if n in heads or n=='TEST24':
        d.txt(X(0),Y(-17.7),'KEY',min(8,s),'MB',teal,'c')
    for c in b.components:
        u,v=X(c.x),Y(c.y);k=c.ref;side=c.side
        if back and side=='F' and not c.pads[0].drill:continue
        j=int(k[1:]);dnp=c.dnp or (n=='CORE24' and not k.startswith('J') and (j<300 or j>400) and j%100>lim)
        if k[0]=='J':
            h=s*len(c.pads)*2.54
            filler=ink if (side=='B')==back else '#B9D9D4'
            d.box(u-1.27*s,v-h/2,s*2.54,h,filler,s*.12,grey,.45)
        for p in c.actual():
            x,y=X(p.x),Y(p.y);co=gold if p.net else ng
            if p.drill:
                if p.n==1:d.box(x-p.w*s/2,y-p.h*s/2,p.w*s,p.h*s,'#FFB042',line=amber)
                else:d.dot(x,y,p.w*s/2,co)
                d.dot(x,y,p.drill*s/2,white)
            else:d.box(x-p.w*s/2,y-p.h*s/2,p.w*s,p.h*s,co,line='#B89960',lw=.35)
        if k[0]=='J':
            d.txt(u,v-h/2-7,k+(' ¹' if c.side=='B' and not back else ''),min(9.3,s*1.4),'MB',ink,'c')
            if n=='CORE24' and k in ('J3','J4'):
                for i,c1 in enumerate(BANKS[int(k[-1])-3]):d.txt(u+math.copysign(2.58*s,u-cx),v+(i-5.5)*s*2.54,str(c1),8.2,'MB',ink,'c')
            continue
        if k[0]=='D':
            if c.fp=='LCC48_REVIEW':
                d.box(u-6.55*s,v-6.55*s,13.1*s,13.1*s,ink,4)
                for j,(xx,yy) in enumerate(grid(n)[1]):
                    d.box(X(xx)-s*.7,Y(yy)-s*.7,s*1.4,s*1.4,teal,1)
                    d.txt(X(xx),Y(yy),chr(j+65),.75*s,'MB',white,'c')
                d.dot(X(-8.15),Y(.508),s*.23,rust)
            else:
                sf=c.fp=='SFH2704';w=1.95;h=1.32 if sf else 1.1
                d.box(u-w*s/2,v-h*s/2,w*s,h*s,ink,1)
                if sf:d.ln(u-.8*s,v-.53*s,u+.8*s,v-.53*s,white,1.2)
                else:d.ln(u+.82*s,v-.47*s,u+.82*s,v+.47*s,white,1.2)
                d.txt(u,v+.02*s,k[1:],.7*s,'MB',white,'c',1.56*s)
            continue
        if k[0]=='U':
            w,h=(4.4,7.8) if c.fp=='PW24' else (1.4,2.08)
            d.box(u-w*s/2,v-h*s/2,w*s,h*s,ink,1)
            d.dot(u-s*w*.30,v-s*h*.32,min(1.2,s*.15),gold)
            if c.fp=='PW24':d.txt(u,v,k,10,'MB',white,'c')
            else:d.txt(u,v+s*1.64,k,7.55,'MB',ink,'c')
            continue
        w,h=(2,1.25) if c.fp=='0805' else (1.6,.8)
        d.box(u-s*w/2,v-s*h/2,s*w,s*h,white if dnp else teal if k[0]=='C' else pcolor,.5,grey,.5)
        if dnp:d.ln(u-s*w/2,v+s*h/2,u+s*w/2,v-s*h/2,amber,1)
        if refs:
            if n=='READ24' and k.startswith('R'):d.txt(u+s*1.53,v,k,7.1,'MB',ink)
            elif n=='TEST24':
                dx=1 if c.x>0 else -1
                d.txt(u,v-s*.99,k,7.55,'MB',ink,'c')
            elif n=='CORE24':
                if 100<j<300 or j>=400:continue
                d.txt(u,v+(-1.02 if (k[0]=='C' and j<=24) or j in [301,302,303] else 1.22)*s,k,7.1,'MB',amber if dnp else grey,'c')
            else:d.txt(u,v-s*1.12,k,7.45,'MB',grey,'c')
def overview(d):
    d.hdr('01   /   STACK','Build the optical head as one replaceable unit','The H/I assembly is shown separated for clarity. The detector remains under the mask when the electronics change.')
    d.img(FIG/'exploded.png',36,118,593,580)
    d.sub(651,144,'BUILD SEQUENCE',497)
    steps=[
        ('01    Identify the population','Use the CORE24 board for every design. Fit the exact population in parts/Option_<letter>.csv. Each head has separate buy and drawing files.'),
        ('02    Align the sockets','Install SSW-114 on the left, SSW-115 on the right. Place the matching TSW pins on the rear of the head. Square pads point to the marked top edge.'),
        ('03    Test without sensors','Mate TEST24 for current injection. Then check polarity, land dimensions, mask fit and terminal voltages with sockets unpowered.'),
        ('04    Mount the mask','Load four 4 mm across-flats M2 nuts from the sides. Fit four M2×6 screws through the rear of the head before mating. Keep the cap clear of the package.'),
        ('05    Mate parallel and unpowered','Seat the long keyed screw first and guide the five spacers. Support both headers and press evenly. Secure the five front nuts only after both connectors seat.'),
        ('06    Unmate by the board edges','Discharge VCORE and VTH first. Remove the front nuts, pull evenly beside the two connector rows and never lever on the lens or the sensor window.')]
    y=182
    for a,b in steps:y=d.note(651,y,490,a,b,ink)+24
    assert y<791,y
    d.txt(56,728,'Stack reference   /   H and I share one mask and one head PCB',12,'B',teal,mw=534)
    d.txt(56,752,'Full clearance envelopes are in mechanical/assemblies/. Component bodies are approximations.',10.3,'R',grey,mw=569)
    d.end()
def stack(d):
    d.hdr('02   /   CROSS SECTION','Stack section, connectors and key','The front surface of the detector board is Z = 0. Positive Z faces the target. Mounts and connectors project into this section at different Y positions.')
    x0=593;z0=271;s=10.4
    X=lambda x:x0+s*x;Z=lambda z:z0-s*z
    def rect(left,z,w,h,c,line=None):d.box(X(left),Z(z+h),w*s,h*s,c,line=line)
    for v in [0,-1.6,-12.65,-14.25]:d.ln(66,Z(v),1123,Z(v),rule,.6,[3,3])
    rect(-46,-14.25,92,1.6,teal);rect(-23,-1.6,46,1.6,teal)
    for side in (-1,1):
        x=side*16;post=19.5*side
        rect(x-1.27,-12.65,2.54,8.51,ink)
        rect(x-1.27,-4.14,2.54,2.54,pcolor)
        rect(x-.31,-9.98,.62,10.92,gold)
        rect(post-2.05,-12.65,4.1,11.05,ng,grey)
        rect(post-1,-14.25,2,18,grey)
        rect(post-1.9,-16.25,3.8,2,pcolor)
        rect(post-2,0,4.,1.6,pcolor)
        for pos,col,w,h in [(23.8,teal,1.6,.85),(28,ink,1.3,1.1),(33,ink,1.3,1.1),(37.2,pcolor,1.6,.65),(42,ink,2.54,2.54)]:rect(side*pos-w/2,-12.65,w,h,col)
        rect(side*42-.32,-15.19,.64,10.92,gold)
    rect(-13.6,0,27.2,7.95,light,pcolor)
    rect(-5.20,0,10.4,1.08,white)
    for x in [-3.45,-1.15,1.15,3.45]:
        rect(x-.845,0,2.,.69,ink)
        a=x+.18*x/2.3*.63;b=x+.18*x/2.3*7.5
        d.path([(X(a-.91),Z(1.08)),(X(b-1.),Z(7.95)),(X(b+1.),Z(7.95)),(X(a+.91),Z(1.08))],teal,.85,True,white)
    hdim(d,X(-23),X(23),144,'46.00   /   head',Z(0))
    hdim(d,X(-16),X(16),173,'32.00   /   socket axes',Z(0))
    hdim(d,X(-46),X(46),477,'92.00   /   CORE24',Z(-14.25))
    vdim(d,91,Z(0),Z(-14.25),'14.25')
    vdim(d,1094,Z(-1.6),Z(-12.65),'11.05')
    vdim(d,1123,Z(7.95),Z(-16.25),'24.20')
    d.txt(136,Z(.8),'S16    •    1.60',10,'MB',teal)
    d.txt(191,Z(-9.4),'CORE24    •    1.60',10,'MB',teal)
    d.txt(222,Z(-6.1),'M2×18',10.5,'MB',grey)
    d.ln(262,Z(-6.1),X(-22),Z(-6.1),grey)
    d.txt(875,Z(-.23),'TSW tail ≈ 0.94 above head',9.75,'MB',grey)
    d.txt(916,Z(-6.1),'J4',11,'MB',ink)
    d.ln(938,Z(-6.1),X(41),Z(-6.1),grey)
    d.txt(593,353,'11.05 = 8.51 socket + 2.54 insulator',10.1,'MB',grey,'c',280)
    d.txt(593,376,'TSW post 5.84 • allowable insertion 3.68–6.35',9.6,'M',grey,'c',280)
    d.sub(42,511,'HOLE COORDINATES   /   COMMON CENTER ORIGIN',509)
    d.tbl(42,538,[167,74,82,70,116],['Use','X','Y down','Bore','Fastener'],[
        ['Head + core corners','±19.50','±20.50','2.80','4 × M2×18'],['Head + core key','0','−20.50','2.80','1 × M2×22'],['Mask to head','±11','±11','2.30','4 × M2×6'],['M12 holder to head','±11','0','2.10','M1.7 TBD'],['CORE24 frame','±42','±38','3.20','M3 optional'],['READ24 frame','±31','±27','3.20','M3 optional']],27,11.1)
    d.sub(583,511,'TOLERANCE AND LOAD CHECKS',565)
    y=d.note(583,548,565,'Check the five tubes against the actual mated height','Nominal ID 2.25, OD 4.10, L 11.05. Match all five within 0.05. A 5.84 post has about 0.51 mm before the listed maximum insertion. Do not force an overlong or short spacer.')
    y=d.note(583,y+19,565,'Install the long guide before engaging either row','The 22 mm screw extends 7.75 above the head face at seat. With the boards parallel it reaches the head about 3.51 mm before pins reach the socket body. Verify by dry fitting.')
    d.note(583,y+19,565,'Support the board at the connectors','At an assumed 0.5–1.5 N per contact, plan for 14.5–43.5 N over 29 positions. These are fixture loads to check. Measure actual insertion and keep force off the optics.',amber)
    d.end()

def headpages(d):
    opts={'S16':('A  B  H  I','2.30 × 2.20','SFH 2704','K1 at top • A2 at bottom','Body center = die X + 0.155. The package drawing implies about 0.15 mm. Check the optical center of a sample.','A reference 0805 placement rule alone is inadequate. Check the split paste pattern on page 15 before a stencil order.'),
    'S24':('C','3.30 × 3.30','SFH 2704','K1 at top • A2 at bottom','The detector center spacing leaves room for the 24 tapered walls. Use cap_C. This head only has a lensless option.','The 20.93 mm active diagonal exceeds both M12 image circles. Leave the holder holes unused. Check the stencil on page 15.'),
    'V24':('D','2.40 × 1.50 / 1.70','VEMD4010X01','A1 on left • K2 on right','Body center = die X − 0.30. Row Y positions are ±0.75, ±2.45, ±3.95. Keep all large pads facing right.','Adjacent horizontal copper pads are only 0.20 apart. A nominal 0.25 body gap closes at +0.10 size and 0.075 inward placement on each neighbor. Require a placement review.'),
    'P16':('E  F  G','1.55 assumed','PIN-4X4D','Pin 18 common cathode','Read the package from above. Pin 1 is just below the left midpoint. The underside drawing is reflected horizontally to get this PCB view.','Do not populate until OSI confirms the die pitch, pad and center underside treatment, suction diode wiring, shunt data and attachment method. No reflow or vapor-phase solder.')}
    for i,(hd,(codes,pitch,part,pol,how,caution)) in enumerate(opts.items(),3):
        d.hdr('%02d   /   HEAD'%i,hd+'     /     '+part+'     /     option'+('s' if len(codes)>1 else '')+'  '+codes,'Front view from the subject with the key at the top. See the polarity note at right. The lower-right inset shows the rear.')
        x=332;y=442;s=11.5
        boardmap(d,hd,x,y,s)
        hdim(d,x-23*s,x+23*s,130,'46.00',y-24*s)
        vdim(d,50,y-24*s,y+24*s,'48.00',x-23*s)
        d.txt(x,747,'¹ J1 and J2 fit on the rear. Numbering here is through the board.',10.5,'R',grey,'c')
        d.txt(x,768,'PCB center lies on the optical axis. Orient by the long screw at the top.',10.25,'R',grey,'c')
        d.sub(633,140,'DETECTOR ORIENTATION',515)
        d.img(FIG/(hd+'.png'),631,159,235,224)
        d.txt(880,187,'Pitch',10.5,'MB',grey);d.txt(880,210,pitch,14,'B',ink)
        d.txt(880,239,pol,12.1,'B',teal,mw=265)
        d.para(880,266,264,how,11.25,16.3)
        d.sub(633,400,'ELECTRICAL VIEW   /   '+('OSI TOP A–P' if hd=='P16' else 'ACTIVE CENTERS'),515)
        if hd=='P16':
            rows=[[chr(65+j*4+i)+'  p'+str(OSI[j*4+i]) for i in range(4)] for j in range(4)]
            d.tbl(633,427,[78]*4,['Col 1','Col 2','Col 3','Col 4'],rows,25,10.5,'cccc')
            d.para(633,581,314,'SD 1 and 25 are open for review. All 29 NC contacts have isolated lands. A–P map to M01–M16.',11,16)
        else:
            xy=grid(hd)[1]
            rows=[[f'{row+1}']+[f'{row*4+col+1:02}' for col in range(4)]+[fmt(xy[4*row,1],2)] for row in range(heads[hd][1])]
            d.tbl(633,427,[47,43,43,43,43,84],['Row','1','2','3','4','Y (mm)'],rows,23.4,10.6,'cccccr')
            d.txt(633,609,'X   '+'   '.join(fmt(u,2) for u in xy[:4,0]),10.7,'M',grey)
        boardmap(d,hd,1049,522,3.96,True,net=False,refs=False)
        d.txt(1049,633,'REAR   /   J2 left, J1 right',9.1,'MB',grey,'c')
        d.box(633,663,515,112,'#FCF2E6',6)
        d.note(650,686,476,'Review before assembly',caution,amber)
        d.end()
def pcbpages(d):
    d.hdr('07   /   MAINBOARD','CORE24     /     shared 1.2 V integrate-and-fire circuit','Full population shown. The crossed resistors R1–R24 are normally absent. All connectors face the optical head. Outer mounting positions are optional.')
    cx=393;cy=452;s=7.32
    boardmap(d,'CORE24',cx,cy,s)
    hdim(d,cx-46*s,cx+46*s,126,'92.00',cy-s*42);vdim(d,41,cy-s*42,cy+s*42,'84.00',cx-s*46)
    d.sub(752,135,'POPULATION BY SIGNAL NUMBER',396)
    rows=[['Comparator','U1…24','TLV3691'],['Switch','U101…124','TMUX1101'],['Integrate','C1…24','see option'],['Leak','R1…24','open'],['Series','R101…124','1 kΩ'],['Reset','R401…424','220 Ω'],['IC bypass','C101…124','100 nF'],['IC bypass','C201…224','100 nF']]
    d.tbl(752,162,[134,126,136],['Function','Full set','Value'],rows,23.6,10.7)
    y=d.note(752,400,395,'For 16 channels, omit complete lanes','Leave off every part in the table whose channel is 17 through 24. For example, lane 17 includes U17, U117, C17, R17, R117, R417, C117 and C217.')
    y=d.note(752,y+21,395,'Reference and bulk stay fitted','R301 10 MΩ, R302 300 kΩ, C301 100 nF. Fit C302 and C303, each 10 µF. Check J5 pin 1 before power. Use J6 only for the threshold.')
    y=d.note(752,y+21,395,'The left and right banks interleave','Numbers at the outer headers give output channel order. The same channel sequence runs from top to bottom in each analog bank. Match one lane to the circuit atlas.')
    y=d.note(752,y+21,395,'Power and mask variants','R302 = 300 kΩ at 1.2 V for every option here. A 1.8 V experiment requires a new divider and interface review. Keep it separate.',amber)
    assert y<799,y
    d.end()
    for j,(n,scale) in enumerate([('TEST24',11.55),('READ24',9.5)],8):
        read=n=='READ24';b=brds[n]
        d.hdr('%02d   /   BENCH'%j,n+'     /     '+('capture adapter with two supplies' if read else 'electrical head for sensor-free testing'),'Bench equipment only. Use a shared ground and independent regulated supplies. Do not hot-plug or power an output pin.')
        cx,cy=395,450
        boardmap(d,n,cx,cy,scale)
        hdim(d,cx-b.w*scale/2,cx+b.w*scale/2,132,fmt(b.w,2),cy-b.h*scale/2)
        vdim(d,47,cy-b.h*scale/2,cy+b.h*scale/2,fmt(b.h,2),cx-b.w*scale/2)
        d.sub(759,136,'WIRING AND FIT',389)
        d.img(FIG/(n+'.png'),791,147,320,244)
        if read:
            notes=[
            ('J1 / J2 inputs on the left','Connect CORE24 J3 to J1 and J4 to J2 one pin at a time, including both grounds. J5 pin 1 receives 1.2 V from a separate metered bench branch.'),
            ('J3 / J4 outputs on the right','Use the channel table on Circuit Atlas p. 2. Tie J6 pin 1 to the GIGA-compatible 3.3 V domain. Power first, then verify levels before connecting the data pins.'),
            ('Preflight all 24 channels','U1–U3 use PW-24 land patterns. DIR high and OE low. R1–R24 are 1 MΩ on the A side. Disconnect and ground unused A inputs at the adapter if they float. Never short driven outputs.')]
        else:
            notes=[
            ('Rear headers like a detector board','Fit J1 and J2 underneath. Input J3 is on the front. Pin 1 is INJ, pin 2 is GND. Start at zero with the injection source limited to 10 µA.'),
            ('Default fixture load','Fit 100 MΩ R1–R24 in series from INJ and 75 pF C1–C24 to ground. R101–R124 are open. Optional 51 MΩ shunts simulate the PIN scenario.'),
            ('One common input','One INJ step excites all fitted channels. For a single-lane test, start with only its injection resistor fitted and ground inactive inputs safely. Use a pattern source separately for independent digital walking tests.')]
        y=416
        for i,(a,b2) in enumerate(notes):y=d.note(759,y,389,a,b2,amber if i==2 else teal)+18
        assert y<820,y
        d.end()

def masks(d):
    for page,k in enumerate('HACE',10):
        hd,op,p,cap=designs[k];name='H / I' if k=='H' else k
        W,H=27.2,(29.6 if k=='C' else 27.2)
        data=many('channels',code=k);e=data[0]
        r=e['root_mm'];zz=e['z_exit_mm'];x0=322;y0=419
        ww,hh={'C':(13.4,19.9),'A':(10.4,10.2),'H':(10.4,10.2),'E':(16.3,16.3)}[k]
        hole=k=='E';size=17.25
        d.hdr('%02d   /   LENSLESS'%page,'cap_'+k+'     /     '+name+' on '+hd+'     /     '+('common aperture' if hole else 'independent channels'),'Solid CAD for fit checks. The front view shows the exit openings. Blue outlines show hidden cavities, bore centers and nut pockets.')
        d.sub(42,128,'FRONT   /   KEEP THE BOARD KEY AT THE TOP',556)
        u=lambda x:x0+size*x;v=lambda y:y0+size*y
        d.box(u(-W/2),v(-H/2),W*size,H*size,'#E4E9ED',size*1.2,pcolor,1.15)
        d.box(u(-ww/2),v(-hh/2),ww*size,hh*size,None,line=blue)
        for x,y in product([-11.,11.],repeat=2):
            d.dot(u(x),v(y),size*1.16,None,blue)
            d.ln(u(x)-5,v(y),u(x)+5,v(y),blue)
            d.ln(u(x),v(y)-5,u(x),v(y)+5,blue)
            d.box(u(-13.6 if x<0 else 8.505),v(y-2.13),5.095*size,4.26*size,None,line=blue)
        for c in data:
            x,y,w,h=[c[q] for q in ['x_exit_mm','y_exit_mm','exit_w_mm','exit_h_mm']]
            if not hole:
                d.box(u(c['x_root_mm']-r/2),v(c['y_root_mm']-r/2),size*r,size*r,None,line=blue)
            d.box(u(x-w/2),v(y-h/2),w*size,h*size,ink,line=grey)
            if not hole:d.txt(u(x),v(y),int(c['channel']),10,'MB',white,'c')
        hdim(d,u(-W/2),u(W/2),152,'27.20',v(-H/2))
        vdim(d,62,v(-H/2),v(H/2),fmt(H,2),u(-W/2))
        hdim(d,u(-11.),u(11.),704,'22.00   /   M2 axes',None)
        d.txt(322,744,'4× blind bore Ø2.32 from rear   •   5.15 deep   •   outer radius 1.20',10.45,'MB',grey,'c')
        d.txt(322,767,'Print part   /   mechanical/print/cap_'+k+'.stl   •   one piece',11,'MB',teal,'c')
        d.sub(635,128,'X–Z SECTION   /   PROJECTED THROUGH ONE ROW',513)
        x0=887;y0=335;size=16.
        U=lambda x:x0+x*size;V=lambda z:y0-z*size
        d.box(U(-W/2),V(zz),W*size,zz*size,pcolor)
        d.box(U(-ww/2),V(e['z_root_mm']),ww*size,e['z_root_mm']*size,white)
        d.box(U(-14.5),V(0),29*size,size*1.6,teal)
        if hole:d.box(U(-7.112),V(2.38),size*14.224,size*2.38,tint,2,amber)
        else:
            for xx,yy in grid(hd)[1][:4]:d.box(U(xx-.845),V(.69),2*size,.69*size,ink)
        for c in data[:4]:
            a,b=c['x_root_mm'],c['x_exit_mm'];p1,p2=c['z_root_mm'],zz
            ww1,ww2=c['root_mm'],c['exit_w_mm']
            d.path([(U(a-ww1/2),V(p1)),(U(b-ww2/2),V(p2)),(U(b+ww2/2),V(p2)),(U(a+ww1/2),V(p1))],white,.5,True,white)
            if not hole:d.ln(U(grid(hd)[1][int(c['channel'])-1,0]),V(.45),U(b),V(zz),amber,.9,[3,2])
        for a in [-11.,11.]:
            d.box(U(a-1.16),V(5.15),size*2.32,size*5.15,white)
            d.box(U(-13.6 if a<0 else 8.505),V(3.35),size*5.095,size*1.95,white)
            d.box(U(a-2.15),V(3.),size*4.30,size*1.60,gold)
            d.box(U(a-1),V(4.4),size*2,6*size,grey)
            d.box(U(a-1.9),V(-1.6),size*3.8,size*2,grey)
        vdim(d,644,V(0),V(zz),fmt(zz,2))
        hdim(d,U(-e['exit_w_mm']/2+e['x_exit_mm']),U(e['exit_w_mm']/2+e['x_exit_mm']),V(zz)-25,fmt(e['exit_w_mm'],2),V(zz))
        d.txt(887,406,'M2×6 from rear   /   0.75 nominal screw-tip clearance',10.9,'M',grey,'c')
        px,py=heads[hd][2:]
        rows=[['Optical plane Z',fmt(zz-p[0],2),'assumed'],['Exit size',fmt(p[1],2)+' × '+fmt(p[2],2),'one' if hole else 'each'],['Root at Z = '+fmt(e['z_root_mm'],2),fmt(r,2)+' square','internal profile'],['Clear pocket',fmt(ww,1)+' × '+fmt(hh,1),'above detector'],['Exit pitch X / Y','single' if hole else '%.3f / %.3f'%(px+p[3]*p[0],py+p[4]*p[0]),'center to center'],['Nut slot','4.26 × 1.95','Z = 1.40 to 3.35']]
        d.tbl(635,430,[181,148,184],['Feature','Dimension','Reference'],rows,25.2,10.85)
        if hole:y=d.note(635,632,513,'Keep the aperture centered','Window refraction and the die plane are unresolved. The rear pocket is 3.10 deep. Use the dummy_P16 block with the flat mounting face before the actual package.')
        else:
            m=one('mask_tolerance',code=k,offset_each_axis_mm=.15)
            y=d.note(635,632,513,'Align before tightening','Control cap offset to ±0.10 per axis. The 0.15 shift scenario retained at least %.1f%% of nominal throughput with the other listed errors. Inspect for scatter and test all openings.'%(100*m['lowest_throughput_ratio']))
        d.para(635,y+12,512,'Use matte black opaque resin. Keep supports outside channels. Inspect, wash and cure away from the sensors. Insert the nuts with flats parallel to the slot walls.',11.35,16.2,grey)
        d.end()
def lens(d):
    d.hdr('14   /   LENS','M12 stack     /     fit and focus study','Provisional. Dashed values refer to a clearance model. No vendor-approved focus position or mechanical stack is implied.')
    d.sub(42,134,'B AND D   /   CENTER SECTION WITH 1.0 SHIM',555)
    cx,cy,s=324,512,15.
    X=lambda x:cx+x*s;Y=lambda z:cy-z*s
    def panel(x,z,w,h,col):d.box(X(x),Y(z+h),w*s,h*s,col,line=grey)
    panel(-15,0-1.6,30,1.6,teal)
    for sign in [-1,1]:
        panel(sign*10.775-2.625,0,5.25,1,ng)
        panel(sign*9.65-3.55,1,7.10,2,ink)
        panel(sign*7.05-.95,3,1.9,10,ink)
        panel(sign*6.975-.925,13,1.85,2,gold)
        panel(sign*11-.85,-1.6,1.7,6.,grey)
        panel(sign*11-1.75,-3.1,3.5,1.5,pcolor)
    panel(-6,5,12,12,pcolor);panel(-8.5,17,17,5,pcolor)
    panel(-5.5,21.5,11,1.0,blue)
    panel(-5.075,0,10.15,.95,tint)
    d.ln(X(0),Y(-1.6),X(0),Y(22),white,.7,[4,3])
    d.ln(X(0),Y(.95),X(0),Y(5),amber,.9,[4,3])
    vdim(d,71,Y(1),Y(13),'12.00 holder')
    vdim(d,513,Y(5),Y(17),'12 thread*')
    hdim(d,X(-11),X(11),573,'22.00   /   M1.7 centers',Y(-3.1))
    d.txt(324,605,'* Barrel and glass are dimensional assumptions.',10.3,'R',grey,'c')
    y=d.note(42,643,555,'Assembly access and screw length','Fit the two screws through the rear before stacking. 6 mm with 1.0 shim implies 3.4 mm of thread, 8 mm with 3.2 implies 3.2 mm. The drawn 2 mm flange cannot establish usable depth. Check the bosses before choosing either screw.',amber)
    d.para(42,y+7,553,'* For the surrogate, reserve at least 3 mm engagement, 2.5 mm of spare thread above the holder and 0.4 mm between the lens and the dummy.',11,15.5,grey)
    d.sub(632,134,'COVERAGE   /   RADIAL MARGIN BEFORE DECENTER',515)
    rows=[]
    for k in 'BDFG':
        g=geo(k);f=one('focus',code=k,range_m=1,cover_mm_assumed=0,tilt_deg=0)
        rows.append([k,designs[k][1],fmt(g['diag_mm'],2),fmt(g['margin_mm'],2),fmt(f['extension_vs_infinity_mm'],3),fmt(f['extension_deg_at_05mm'],1,'°')])
    d.tbl(632,163,[51,94,91,83,110,86],['ID','Lens','Active Ø','Margin','1 m shift¹','Turn¹'],rows,27,11.25,'llrrrr')
    d.para(632,318,511,'¹ Thin-lens extension versus infinity at 0.5 mm per turn. The absolute lens position requires the mechanical back focal length and the actual optical plane.',10.95,15.3,grey)
    d.sub(632,378,'FOCUS CHECK   /   VENDOR INPUT STILL NEEDED',514)
    y=d.note(632,419,515,'Use the CLA024-LCP as the candidate','The 12 mm mount plus a 1.0 shim gives a 13.0 mm shoulder on S16 and V24. For P16 start with 3.2 to clear the package. Its 15.2 shoulder may exceed the lens recommendation. The 2.0 shim is for empty dry fits on P16.')
    y=d.note(632,y+17,515,'Measure the real limits','Obtain the rear mechanical reference, front-to-image distance, shoulder diameter, inner throat, usable threads and M1.7 pilot. Sweep with a dummy. Measure the actual stop positions and slip a gauge under the rear element before fitting detectors.')
    y=d.note(632,y+17,515,'Lock focus under a flat field','Center with the key up, then check edges with a checkerboard. Refocus at 2 m in 5° steps. Tighten the M12×0.5 ring without moving the barrel and repeat at 1 m, 3 m and infinity. Mark the position only after repeatability testing.')
    assert y<796,y
    d.end('HOLD    /    holder and lens are envelopes only    /    see data/focus_clearance.csv')

def lands(d):
    d.hdr('15   /   LANDS','Assembly details     /     custom detector footprints','Face up, key at top. Orange indicates copper. Green overlay indicates the SFH split stencil proposed for process review. Do not use automatic paste unchanged.')
    for a,x,w in [('S16 / S24   •   SFH 2704',42,535),('V24   •   VEMD4010X01',620,526)]:
        d.sub(x,141,a,w)
    for n,x,y,s in [('S16',317,349,141.),('V24',877,349,146.)]:
        c=next(c for c in brds[n].components if c.ref=='D1')
        for p in c.pads:d.box(x+(p.x-p.w/2)*s,y+(p.y-p.h/2)*s,p.w*s,p.h*s,gold,line=amber)
        d.ln(x-189,y,x+189,y,rule,.8,[4,3])
        d.ln(x,y-152,x,y+152,rule,.8,[4,3])
        if n=='S16':
            for a,b in product([-.525,.525],[-.7,.7]):d.box(x+(a-.375)*s,y+(b-.15)*s,.75*s,.3*s,teal)
            for z,label in [(-.7,'K1'),(.7,'A2')]:d.txt(x,y+s*z,label,9.6,'MB',ink,'c')
            d.dot(x-.155*s,y,4,blue);d.txt(x-.155*s,y+21,'die axis',10.65,'MB',blue,'c')
            hdim(d,x-.95*s,x+.95*s,185,'1.90',y-.90*s)
            vdim(d,x-166,y-.7*s,y+.7*s,'1.40')
            d.box(x-s,y-.9*s,2*s,1.8*s,None,line=ink,lw=1.15)
        else:
            d.box(x-s,y-.625*s,2*s,1.25*s,None,line=ink,lw=1.15)
            d.txt(x-.80*s,y,'A1',13.7,'MB',ink,'c');d.txt(x+.68*s,y,'K2',13.7,'MB',ink,'c')
            d.dot(x+.3*s,y,4.5,blue);d.txt(x+.3*s,y+21,'die axis',10.65,'MB',blue,'c')
            hdim(d,x-1.1*s,x-.5*s,209,'0.60',y-.45*s)
            hdim(d,x-.2*s,x+1.1*s,209,'1.30',y-.45*s)
            hdim(d,x-.5*s,x-.2*s,482,'0.30',y+.45*s,9)
            vdim(d,1079,y-.45*s,y+.45*s,'0.90')
    y=d.note(42,528,529,'SFH package and stencil','The body is 2.0 × 1.8 mm. Both lands measure 1.90 × 0.40 mm and center at Y ±0.70. Each land has two 0.75 × 0.30 mm stencil apertures separated by 0.30 mm. Use 120 µm as the vendor starting foil.')
    y=d.note(42,y+18,529,'Inspect the actual tooling','Two windows total 0.45 mm², 59.2% of each 0.76 mm² land. Check 64 openings on S16 or 96 on S24 against data/stencil_review.csv. The native default paste remains a process hold.',amber)
    d.para(42,y+12,522,'Source    /    ams OSRAM SFH 2704 v1.6, pp. 9–10.',10.9,14,grey)
    y=d.note(620,528,521,'Vishay package','The body is 2.0 × 1.25 mm. Centers are X −0.80 on the anode and +0.45 on the cathode. The optical center is +0.30 from the nominal body center. An orientation error shifts the intended axis by 0.60.')
    y=d.note(620,y+18,521,'Manufacturing screen','Use assembly drawings, an actual sample and a low-energy diode check to verify polarity. Do not infer polarity from package number alone. Confirm both parts with the assembly house before procurement.',amber)
    d.para(620,y+12,522,'Source    /    Vishay document 80134, Rev. 1.5, dimensions and pad layout.',10.9,14,grey)
    d.end('REVIEW ONLY    /    footprint center in crosshairs    /    body outline in navy')
def lanes(d):
    d.hdr('16   /   CORE DETAIL','Assemble a single lane first','Two opposing banks repeat at 6.10 mm pitch. These enlargements show the top row of each bank. Every outline and pad follows the component coordinates.')
    for j,idx in enumerate([1,3]):
        y=254+j*210
        d.sub(42,y-117,'LEFT   /   M01' if not j else 'RIGHT   /   M03',684)
        x0=381;s=37.1;m=30.5*(2*j-1)
        for c in brds['CORE24'].components:
            if c.ref[0]=='J' or int(c.ref[1:])%100!=idx or 300<=int(c.ref[1:])<400:continue
            x=x0+s*(c.x-m);v=y+s*(c.y+33.55)
            for p in c.pads:
                d.box(x+s*(p.x-p.w/2),v+s*(p.y-p.h/2),p.w*s,p.h*s,gold,line=amber,lw=.4)
            if c.fp=='DCK5':
                d.box(x-.65*s,v-1.05*s,1.3*s,2.1*s,ink,3)
                d.dot(x-.38*s,v-.78*s,2.5,gold)
                d.txt(x,v,c.ref,11,'MB',white,'c')
                d.txt(x,v+54,c.part.split('DCK')[0],10,'MB',grey,'c')
            else:
                w,h=(2.,1.25) if c.fp=='0805' else (1.6,.8)
                d.box(x-w*s/2,v-h*s/2,w*s,h*s,white if c.dnp else teal if c.ref[0]=='C' else pcolor,2,grey,.7)
                d.txt(x,v,c.ref+('  ×' if c.dnp else ''),10,'MB',amber if c.dnp else white,'c')
    d.sub(765,136,'WHAT TO FIT   /   LEFT CHANNEL 1',383)
    d.tbl(765,165,[81,153,149],['Ref','Part','Role'],[['U1','TLV3691','comparator'],['U101','TMUX1101','switch'],['C1','see option','membrane'],['R1','DNP','optional loss'],['R101','1 kΩ','output'],['R401','220 Ω','reset path'],['C101 / 201','100 nF each','local bypass']],29,11.25)
    y=d.note(765,436,383,'Orientation','The dot on U1 and U101 marks pin 1. The three leads are on the left. Pin 1 is IN+ on U1 and D on U101. Validate the reel orientation with an actual unit.')
    d.sub(42,571,'CHANNEL-TO-ROW MAP   /   UPPER EDGE FIRST',684)
    rows=[['Left']+list(map(str,BANKS[0])),['Right']+list(map(str,BANKS[1]))]
    d.tbl(42,600,[84]+[50]*12,['Row']+list(map(str,range(1,13))),rows,28.5,11,'l'+'c'*12)
    d.para(42,711,660,'The first eight rows of both banks correspond to channels 1–16. Leave the bottom four rows of each bank empty for a low-power 16-channel build. Reference, bulk and header components stay populated.',11.5,16.5)
    y=d.note(765,584,383,'Prototype order','Start with the shared rails, reference and lane 1. Confirm the high and low trip points with TEST24. Then populate more lanes. Full 24-channel loading changes VTH bias and static power.',amber)
    d.para(765,y+15,377,'The coordinate ledger is in parts/population.csv. It projects the front face. Rear header side is marked B.',11.25,16,grey)
    d.end('CROSSED OR ×   /   leave open for normal integration')
def build():
    d=Assembly();overview(d);stack(d);headpages(d);pcbpages(d);masks(d);lens(d);lands(d);lanes(d);d.close()
if __name__=='__main__':build()

