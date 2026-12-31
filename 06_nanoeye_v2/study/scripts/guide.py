"""Compact visual decision guide. Generate after data and render scripts."""
from reportdata import *
from reportlab.lib.pagesizes import landscape,A4
from reportlab.lib.colors import HexColor
from pathlib import Path
class Guide(Doc):
    def __init__(self):super().__init__(BASE/'Decision_Guide.pdf',landscape(A4),'NanoEye V2 | Nine prototype choices','PROTOTYPE OPTIONS')
    def tab(self,name,k):
        self.txt(36,24,'NANOEYE    /    R12      '+name,9.5,'MB',ink)
        for i,t in enumerate('='+order):
            cbox(self,475+i*33,13,30,21,'All' if t=='=' else t,'menu' if t=='=' else t,k==t)
        self.ln(36,43,806,43,ink,1.1)
    def big(self,x,y,w,label,value,desc,col=ink):
        self.txt(x,y,label,9.1,'MB',grey,mw=w)
        self.txt(x,y+26,value,21.8,'B',col,mw=w)
        self.txt(x,y+50,desc,9.35,'R',grey,mw=w)
    def tag(self,x,y,s,col=teal):
        self.txt(x,y,s,9.25,'MB',col)
    def end(self,s):
        self.foot(s)
    def cover(self):
        self.page('The short answer','start')
        self.box(0,0,self.w,self.h,'#F7FAF9')
        self.box(0,0,12,self.h,teal)
        self.txt(40,29,'NANOEYE     /     V2      +      HARDWARE STUDY     /     R12',10,'MB',teal)
        self.txt(802,29,'31 DEC 2026     •     UNBUILT',9.4,'MB',grey,'r')
        self.ln(40,47,802,47,ink)
        self.txt(40,96,'One head, two useful speeds',32,'B',ink,mw=690)
        self.txt(40,137,'Start with option I for the lowest sensor power.',16,'B',teal,mw=462)
        y=self.para(40,173,352,'Use sixteen SFH 2704 photodiodes under a removable lensless mask. Fit 2.2 nF on the first sixteen channels of the shared mainboard. Allow 500 ms for each pose.',12.1,18)
        y=self.para(40,y+17,350,'For a 100 ms response, choose H and fit 470 pF. The detector board, printed mask, pin assignments and mounting hardware stay the same.',12.1,18)
        self.img(FIG/'exploded.png',399,66,421,359)
        self.txt(611,416,'Exploded CAD view of H / I with layers separated',9.1,'R',grey,'c')
        self.big(40,357,160,'I   /   500 ms','1.77 µW','73.2% pose proxy',teal)
        self.big(216,357,155,'H   /   100 ms','2.03 µW','72.1% pose proxy',teal)
        for i,(label,key) in enumerate([('Compare all nine','menu'),('Inspect option I','I'),('Inspect option H','H'),('Check 49 µW','energy'),('See failure cases','field')]):
            cbox(self,40+i*153,453,149,30,label,key,i==0)
        self.para(40,511,759,'Model outputs for a centered indoor person, 100–500 lx and 1–3 m. Sensor-rail power excludes the host. The 49 µW budget is evaluated at harvested DC. Pose scores use simulated readings from 308 COCO silhouettes. No V2 hardware has been tested.',10.15,15,grey)
        self.end('DECISION GUIDE    /    Pair with Circuit_Atlas.pdf and Engineering_Review.pdf')
    def menu(self):
        self.page('Compare all nine','menu');self.tab('CHOICE TABLE','=')
        self.txt(36,74,'Which combination is worth building?',23.7,'B')
        self.txt(36,102,'Select a letter above or a row below. Rail power is the modeled mean across the same nine indoor conditions.',10.7,'R',grey)
        rows=[]
        for k in order:
            p=score(k);h=geo(k)
            rows.append([k,h['head'],optic(k),cc(k),fmt(p['mean_uW'],2),*(fmt(acc(k,t),1) for t in (100,250,500)),fmt(rf(k)['input_DC_uW'],2),'$'+fmt(costs(k)['stack_USD_buy'],0),kind(k)])
        ew=[33,51,120,58,62,56,56,56,68,67,142]
        end=self.tbl(36,125,ew,['ID','Head','Optics','C ext','Rail µW','100 ms','250 ms','500 ms','DC µW¹','Parts²','Reason to try'],rows,29,10.25,'clllrrrrrrl',(0,1),(0,1),9.2)
        for i,k in enumerate(order):
            by=self.h-125-(i+2)*29
            self.pdf.linkRect('',k,(36,by,805,by+29),relative=0,thickness=0)
        self.para(36,end+21,766,'The three time columns show percent correct for four balanced pose proxies using interval timing with a count fallback. Chance is 25%. The best PIN estimate, G, leads I by 0.94 percentage points at 500 ms. Its paired 95% interval spans −0.87 to +2.78 points.',10.35,15.35)
        self.para(36,end+66,765,'¹ DC includes a 30 µW host allowance, 12 pF per output, 75% conversion and 2 µW overhead at 500 lx on an 80% diffuse target. ² Add £1.46 per stack. PCBs, assembly, tax, freight, RFID hardware, bench tools and unpriced holder screws are excluded.',9.8,14,grey)
        self.end('SIMULATED    /    16 lanes on S16 and P16    •    24 lanes on S24 and V24    •    Full purchase quantities in parts/')
    def matrix(self,k,t,x,y):
        self.tag(x,y,'POSE SCORE   /   % CORRECT')
        for i,delta in enumerate([1,2,3]):
            self.txt(x+70+i*54,y+23,str(delta)+' m',9,'B',grey,'c')
        for j,l in enumerate([100,300,500]):
            self.txt(x,y+47+j*28,str(l)+' lx',9.25,'R',ink)
            for i,delta in enumerate([1,2,3]):
                v=acc(k,t,L=l,d=delta);u=x+44+i*54;g=y+34+j*28
                self.box(u,g,51,25,heat(v,40,80),2)
                self.txt(u+25.5,g+12.5,fmt(v),10.1,'MB',white if v>61 else ink,'c')
        self.txt(x,y+133,'308 silhouettes per cell',9.35,'R',grey)
    def option(self,k):
        hd,op,p,cm=designs[k];g=geo(k);c=costs(k);s=one('envelope',code=k);t=window(k);pc=score(k,t)
        lens=op.startswith('CIL')
        self.page(k+'    '+tag(k),k);self.tab('OPTION    /    '+k,k)
        self.txt(36,76,k+'    '+tag(k),23.2,'B',ink,mw=558)
        self.txt(36,104,hd+'    /    '+headlabel(k)+'    /    '+cdetail(k),10.3,'R',grey,mw=755)
        self.txt(805,77,kind(k),11.9,'B',teal,'r',180)
        self.box(36,124,249,213,'#F1F6F6',6)
        self.img(FIG/(k+'.png'),36,117,249,220)
        self.txt(160,350,'Lens and holder are placeholders' if lens else 'CAD assembly  •  dark printed mask',9.1,'R',grey,'c')
        self.big(306,133,122,'SENSOR RAIL',fmt(pc['mean_uW'],2,' µW'),'mean, mixed scenes',teal)
        self.big(446,133,115,'AT '+str(t)+' ms',fmt(pc['accuracy_pct'],1,'%'),'timing decoder',teal)
        self.big(578,133,112,'DC INPUT',fmt(rf(k)['input_DC_uW'],2,' µW'),'bright case¹')
        self.big(708,133,98,'PARTS²','$'+fmt(c['stack_USD_buy'],0),'+ £1.46')
        self.ln(306,201,805,201)
        self.matrix(k,t,306,220)
        self.tag(541,220,'SIGNAL   /   18% DIFFUSE TARGET')
        rows=[]
        for l in [100,300,500]:
            a=lux(k,l)
            rows.append([str(l),fmt(a['edge_pA']/1000,2),fmt(a['edge_Hz']),fmt(a['center_Hz']),fmt(a['first_edge_ms'],0)])
        self.tbl(541,233,[39,57,54,55,59],['lx','Edge nA','Edge Hz','Peak Hz','First ms'],rows,25.2,9.15,'rrrrr',(),(),8.1)
        self.txt(541,353,'First rise from 0 mV at the dimmest pixel.',9.05,'R',grey)
        self.ln(36,370,805,370,ink,.85)
        self.tag(36,388,'ASSEMBLY')
        n=int(g['channels'])
        line=[('Fit',str(n)+' × '+cc(k)),('View',fov(k)),('At 2 m','%.2f × %.2f m'%(g['span_x_2m'],g['span_y_2m'])),('Stack','92 × 84 × %.1f mm%s'%(s['stack_depth_with_2mm_tail_allowance_mm'],'*' if lens else '')),('Circuit',c['core']),('Buy list','Buy_'+k+'.csv')]
        for j,(a,b) in enumerate(line):
            self.txt(36,409+j*17,a,9.2,'R',grey)
            self.txt(95,409+j*17,b,9.55,'B',ink,mw=185)
        self.tag(306,388,'WHY CHOOSE IT')
        v=self.para(306,409,229,why[k][0],10.3,14.5)
        self.tag(556,388,'WHAT COULD CHANGE THE CHOICE',amber)
        v=max(v,self.para(556,409,249,why[k][1],10.3,14.5))
        assert v<512,(k,v)
        self.txt(306,504,'Count only at %d ms   %.1f%%      •      Timing at 100 / 250 / 500 ms   %.1f / %.1f / %.1f%%'%(t,acc(k,t,'count'),*[acc(k,time) for time in (100,250,500)]),9.18,'B',teal,mw=499)
        self.txt(36,535,'¹ 500 lx, 80% target and 30 µW host.    ² Exclusions on p. 2.    '+('* Depth depends on lens travel. Confirm fit with vendor data.' if lens else 'Stack includes a rear allowance and the key screw.'),9.28,'R',grey,mw=767)
        self.end('MODEL ONLY    /    1.2 V IAF    /    '+('OSI PIN and land pattern on hold' if hd=='P16' else 'Verify threshold, offset, shunt and reset by measurement'))
    def energy(self):
        self.page('Is 49 µW enough?','energy');self.tab('DC INPUT','')
        self.txt(36,76,'What has to fit inside 49 µW?',24,'B')
        self.txt(36,103,'Budget the power at the rectifier output. The unselected RFID host has a provisional 30 µW allocation.',10.7,'R',grey)
        self.tag(36,137,'I    /    500 lx ON A BRIGHT WALL    /    INPUT-REFERRED POWER')
        blocks=[('Host + tag',40.,teal),('Sensor',rf('I')['input_DC_uW']-42,blue),('Overhead',2,amber),('Margin',49-rf('I')['input_DC_uW'],lime)]
        x=36
        for i,(label,w,col) in enumerate(blocks):
            self.box(x,158,769*w/49,31,col)
            if i==0:self.txt(x+14,173,'30 µW on the host rail consumes 40 µW at 75% conversion',10.6,'B',white)
            xx=36+193*i
            self.box(xx,205,9,9,col,1)
            self.txt(xx+15,209.5,label+'   %.2f µW'%w,10.15,'B',ink)
            x+=769*w/49
        self.tbl(36,240,[58,67,87,74,75,89],['Option','Events/s','Sensor rail','75% DC','60% DC','Min. η¹'],[[k,fmt(rf(k)['events_per_s'],0),fmt((rf(k)['input_DC_uW']-2)*.75-30,2),fmt(rf(k)['input_DC_uW'],2),fmt(rf(k,eff=.60)['input_DC_uW'],2),fmt(100*(rf(k)['input_DC_uW']-2)*.75/47,1,'%')] for k in 'IHACDG'],27,10,'lrrrrr',(0,),(0,1))
        self.para(36,449,450,'Power columns are in µW. Assume 12 pF per digital output and 250 pJ of internal switching per event. The 60% case also increases overhead from 2 to 4 µW.',10.15,15,grey)
        self.para(36,510,445,'¹ With 2 µW overhead, 30 µW host and the listed sensor load, this is the minimum conversion efficiency to stay within 49 µW.',9.5,14,grey)
        y=item(self,511,245,294,'No guaranteed power margin','The estimate fails in the 60% scenario. Measure efficiency and the cost of counting, computing and backscattering at the actual input power.',amber,10.6)
        y=item(self,511,y+15,294,'Allow startup time','Charging 23.3 µF to 1.2 V stores 16.8 µJ. For I, the idealized charge time is about 0.50 s with the host held off. Allow another 146 ms for the threshold reference.',teal,10.6)
        y=item(self,511,y+15,294,'Separate bench power','READ24 and the GIGA run on external supplies. The CAD ends at regulated DC in and logic pulses out. No antenna, harvester or tag is included.',teal,10.6)
        assert y<555,y
        self.end('data/rf_requirements.csv     /     data/acquisition_budget.csv     /     data/startup.csv')
    def field(self):
        self.page('What breaks the prediction?','field');self.tab('ROBUSTNESS','')
        self.txt(36,76,'Lighting changes can dominate the choice',23,'B')
        self.txt(36,103,'The classifier below stays fixed during each test. It sees new placements and a second simulated device.',10.65,'R',grey)
        self.tag(36,137,'FOUR-CLASS ACCURACY   /   %')
        hows=['new device','offset 0.18','off axis','ambient drift','moving shadows','dim contrast','brighter person','stale 300 lux','one lane lost']
        titles=['Recalibrated device','Optics shifted ±0.18 mm','Twice the lateral range','13% light drift','Moving shadow','¼ of original contrast','Person brighter than wall','300 lx flat used everywhere','One missing channel']
        rows=[[a]+[fmt(stress(k,window(k),b)) for k in 'IHCG'] for a,b in zip(titles,hows)]
        self.tbl(36,154,[190,54,54,54,54],['Test','I 500','H 100','C 100','G 500'],rows,26.3,10,'lrrrr',(),(0,4,6))
        self.para(36,438,400,'Columns show design and window in ms. The ordinary training scene has a darker subject, no moving shadows and a fresh flat field. A brighter subject reverses the signal.',10.25,15)
        aug=one('augmentation',code='I',ms=500,test='brighter person')
        sh=one('augmentation',code='I',ms=500,test='moving shadows')
        bad=one('augmentation',code='I',ms=500,test='empty shadows')
        y=item(self,472,139,330,'First, stabilize the scene','Place the head about 1 m high and aim perpendicular to a matte wall. Start around 2 m. At 1 m the frame can cut hands and feet. A missing interval in a dark pixel has several possible causes.',teal,10.75)
        y=item(self,472,y+16,330,'Teach both contrast directions','In a separate exploratory model, training with changed light and polarity brought I to %.1f%% on brighter subjects and %.1f%% with a moving shadow. The same masks are used across these stress tests.'%(aug['accuracy_pct'],sh['accuracy_pct']),teal,10.75)
        y=item(self,472,y+16,330,'Add an empty-room test','The four classes assume someone is present. Even a 60%% vote gate accepted %.1f%% of shadowed empty scenes as a pose in the augmented I test. Include empty rooms and moving curtains in the first real capture set.'%bad['coverage_vote60_pct'],amber,10.75)
        assert y<539,y
        self.txt(36,532,'A flat field records each pixel with an empty scene at the same lighting. Repeat after moving or changing the optics.',9.9,'B',teal)
        self.end('data/transfer.csv    /    data/augmentation.csv    /    No real-world validation')
    def closeout(self):
        self.page('Build order and reading map','finish');self.tab('BUILD ORDER','')
        self.txt(36,76,'What to inspect before a prototype run',23.5,'B')
        self.txt(36,103,'All seven PCBs opened in EasyEDA Pro. The checks support layout review. Manufacturing remains on hold.',10.7,'R',grey)
        steps=[('01','Review one pixel','Open Circuit_Atlas.pdf, pages 1–3. Follow the anode through the integrator, comparator, switch, translator and GIGA pin. Then choose one assembly population in parts/.'),('02','Test without detectors','Build TEST24 first with the selected CORE population. Check the 1.2 V rail, 35 mV threshold, negative reset excursion, dark drift and channel mapping. Run the 24-lane test with all lanes fitted.'),('03','Check fit before soldering','Dry-fit stack hardware and the relevant dummy. Inspect the SFH split paste requirement. Hold the PIN land pattern, SD pin use and lens stack for confirmation.'),('04','Measure real power and pose','Measure a clean single pixel, then the whole stack. Compare windows at the same lighting and target distance. Include the intended tag and conversion losses before claiming battery-free operation.')]
        for i,(num,a,b) in enumerate(steps):
            y=143+i*91;self.txt(36,y+1,num,14,'MB',teal)
            j=item(self,72,y,420,a,b,ink,10.2)
            assert j<y+90,(num,j)
        self.box(520,128,284,378,light,8)
        self.tag(538,151,'OPEN IN THE STUDY FOLDER')
        links=[('electronics/','NE2_Review_r12.eprj2'),('parts/','Buy_shortlist.csv'),('mechanical/assemblies/','I_S16.step  or  H_S16.step'),('mechanical/print/','cap_H.step  and  cap_H.stl'),('acquisition/','NE2_GIGA/  and  decode.py'),('Checks and calculations','Engineering_Review.pdf'),('Reproduce or change assumptions','README.md  and  scripts/')]
        for i,(s,b) in enumerate(links):
            self.txt(538,180+i*46,s,9.4,'B',grey,mw=244);self.txt(538,197+i*46,b,10.3,'M',ink,mw=242)
        self.txt(36,529,'Projected I + H + A kit with one reworkable core and the bench PCBs’ components   •   $102.99 + £1.46 before exclusions on p. 2.',9.4,'B',teal,mw=770)
        self.end('MODELLED OPTIONS    /    Use the engineering review for sources and open items')
if __name__=='__main__':
    d=Guide();d.cover();d.menu()
    for k in order:d.option(k)
    d.energy();d.field();d.closeout();d.close()
