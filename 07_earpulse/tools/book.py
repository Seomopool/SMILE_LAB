"""Build the illustrated engineering booklet. Run tools/book.sh to export KiCad sheets first."""
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4
from pypdf import PdfReader,PdfWriter
import matplotlib
import csv
root=Path(__file__).resolve().parents[1]
tmp=root/'tmp/pdfs'
out=root/'output/pdf'
out.mkdir(exist_ok=True,parents=True)
fdir=Path(matplotlib.get_data_path())/'fonts/ttf'
for name,f in [('B','DejaVuSans-Bold'),('R','DejaVuSans'),('M','DejaVuSansMono')]:
    fm.registerFont(TTFont(name,str(fdir/(f+'.ttf'))))
w,h=A4
c=canvas.Canvas(str(tmp/'front.pdf'),pagesize=A4,pageCompression=1)
ink='#102E39';smoke='#44636E';teal='#006B61';mint='#CAEFE6';paper='#F2F7F5'
line='#C8DAD9';amber='#A4471E';white='#FFFFFF'
left=37;right=w-left;inner=right-left
def box(x,y,width,height,color):
    c.setFillColor(HexColor(color));c.rect(x,h-y-height,width,height,fill=1,stroke=0)
def ln(x,y,x2,y2,color=line,size=.65):
    c.setStrokeColor(HexColor(color));c.setLineWidth(size);c.line(x,h-y,x2,h-y2)
def txt(x,y,s,sz=10,font='R',color=ink,align=0,maxw=None):
    length=fm.stringWidth(s,font,sz)
    if maxw:assert length<=maxw+1,(s,length,maxw)
    assert x-align*length>=0 and x+(1-align)*length<=w+.1 and y<h-6,(x,y,s)
    c.setFont(font,sz);c.setFillColor(HexColor(color));c.drawString(x-align*length,h-y,s)
def words(s,width,sz,font):
    rows=[];buf=''
    for t in s.split():
        q=buf+' '+t if buf else t
        if buf and fm.stringWidth(q,font,sz)>width:rows.append(buf);buf=t
        else:buf=q
    if buf:rows.append(buf)
    return rows
def text(x,y,s,width=inner,sz=10.2,lead=15.3,color=smoke,font='R',bottom=784):
    for r in words(s,width,sz,font):
        txt(x,y,r,sz,font,color,maxw=width);y+=lead
    assert y-lead<bottom,(s,y-lead,bottom)
    return y
def image(path,x,y,ww,hh,where='center'):
    b=ImageReader(str(root/'docs'/path));pw,ph=b.getSize()
    k=min(ww/pw,hh/ph);X=x+(ww-pw*k)/2;Y=y+(0 if where=='top' else (hh-ph*k)/2)
    c.drawImage(b,X,h-Y-ph*k,pw*k,ph*k,mask='auto')
def heading(x,y,label):txt(x,y,label,14,'B')
def href(x,y,tag,url):
    tw=fm.stringWidth(tag,'R',8.0)
    txt(x,y,tag,8,'R',teal)
    ln(x,y+1.6,x+tw,y+1.6,teal,.4)
    c.linkURL(url,(x,h-y-3,x+tw,h-y+9),relative=0,thickness=0)
    return x+tw+15
def page(n,category,title,deck):
    txt(left,34,'EARPULSE    /    A1',9,'B',teal)
    txt(right,34,category.upper(),8.3,'M',smoke,1)
    ln(left,46,right,46)
    txt(left,83,title,23.5,'B',maxw=inner)
    text(left,105,deck,sz=10.5,lead=15.5,bottom=145)
def end(n,source,refs=()):
    if refs:
        x=left
        for k,url in refs:x=href(x,782,k,url)
    ln(left,795,right,795)
    txt(left,814,source,8,'M',smoke,maxw=inner-40)
    txt(right,814,f'{n:02d}',9,'B',teal,1)
    c.showPage()
def tab(y,widths,headers,rows,fs=9,lead=12.5):
    assert abs(sum(widths)-inner)<2
    x=left
    box(left,y,inner,22,ink)
    for wd,lab in zip(widths,headers):
        txt(x+7,y+14.4,lab,8.45,'B',white,maxw=wd-12);x+=wd
    y+=22
    for j,row in enumerate(rows):
        cells=[words(s,a-14,fs,'B' if k==0 else 'R') for k,(s,a) in enumerate(zip(row,widths))]
        height=max(map(len,cells))*lead+11
        if j%2==0:box(left,y,inner,height,paper)
        x=left
        for k,(wd,cell) in enumerate(zip(widths,cells)):
            for idx,n in enumerate(cell):
                txt(x+7,y+13.5+idx*lead,n,fs,'B' if k==0 else 'R',teal if k==0 else ink,maxw=wd-12)
            x+=wd
        y+=height
        ln(left,y,right,y)
    return y
def step(y,k,name,details,bottom=779):
    txt(left,y,k,10.5,'M',teal)
    txt(left+35,y,name,11.5,'B')
    return text(left+35,y+16,details,inner-35,9.8,14,bottom=bottom)+14
def note(y,head,body,bg=paper,bottom=766):
    ht=len(words(body,inner-32,9.6,'R'))*14.4+37
    box(left,y,inner,ht,bg)
    txt(left+15,y+18,head,10,'B',amber if bg!=paper else teal)
    text(left+15,y+35,body,inner-32,9.6,14.4,bottom=bottom)
    assert y+ht<bottom+6,(head,y+ht)
    return y+ht

st='https://www.st.com/resource/en/datasheet/st25dv04kc.pdf'
bq='https://www.ti.com/lit/ds/symlink/bq25504.pdf'
sfh='https://look.ams-osram.com/m/51eecf4b7ad02da5/original/SFH-2704.pdf'
opa='https://www.ti.com/lit/ds/symlink/opa2379.pdf'
data='https://physionet.org/content/bidmc/1.0.0/'
cap='https://www.cap-xx.com/products/ga109f'
def cover():
    box(0,0,w,203,ink)
    txt(left,41,'HARDWARE DESIGN REVIEW     /     REV A1',9.2,'M',mint)
    txt(left,106,'EarPulse',50,'B',white)
    txt(left,140,'Weak-light pulse detection for an ear-clip fixture',16,'B',white,maxw=inner)
    txt(left,166,'Two optical paths, a digital spiking network and two battery-free power options.',10.9,'R',mint,maxw=inner)
    box(0,203,w,347,paper)
    image('mechanical/tag-nfc.png',39,218,238,311)
    image('mechanical/tag-pv.png',299,218,260,311)
    txt(left,579,'01    Reader-powered NFC-V',12.3,'B',teal)
    txt(304,579,'02    Solar-powered BLE',12.3,'B',teal)
    text(left,600,'The reader supplies power through the coil and receives a short report every second while the field holds.',244,10,14.5,bottom=650)
    text(304,600,'A separate panel charges two series supercapacitors. The controller broadcasts a report about every two seconds.',251,10,14.5,bottom=650)
    ln(left,662,right,662)
    txt(left,691,'Start on the bench',13,'B')
    text(left,711,'The small clip can be tested separately. The two full tag mockups shown above are CAD renders. No physical measurements have been made. Use only with a supported, inert sample. These exposed prototypes are unsuitable for people or livestock.',sz=10.2,lead=15.2)
    end(1,'Design guide    01-08       /       Native KiCad schematics    09-12')
def sensing():
    page(2,'Optical front end','A pulse inside a larger signal','At 8.47 nA of steady photocurrent, a 0.1% peak change is only 8.47 pA. Two matched heads separate small changes in transmitted light from changes in the source.')
    image('mechanical/exploded.png',left,139,225,248)
    x=277
    heading(x,164,'Stack the heads side by side')
    y=text(x,185,'Light travels through the round opening, then the sample, to the lower detector. The second detector sits beside the sample and faces the same source through a neutral-density filter.',right-x,bottom=260)
    y=text(x,y+9,'Start with OD 2 film over the reference. Match mean photocurrents within 10%. Shield the sides to prevent light bypassing the sample.',right-x,bottom=313)
    text(x,y+9,'The two boards are identical. Their rear photodiodes face the light. Their component sides face the covers.',right-x,bottom=384)
    heading(left,409,'From the photodiode to the ADC')
    y=tab(423,[112,207,202],['Stage','Eye components','Design purpose'],[
        ['Bias','R1 1.5 MΩ, R2 1 MΩ, C1 1 µF','REF is near 0.88 V on a 2.2 V rail.'],
        ['Photocurrent','SFH 2704, OPA2379A, 47 MΩ || 680 pF','LIGHT rises by about 47 mV per nA.'],
        ['DC removal','C3 + C4 = 200 nF, R4 2.2 MΩ and R8 4.7 MΩ','Corner near 0.53 Hz. R8 improves recovery after saturation.'],
        ['AC gain','OPA2379B, 100 MΩ || 330 pF','Inverting midband gain of 45.45.'],
        ['Output','330 kΩ and 100 nF to REF','4.82 Hz low-pass. PPG rises as less light reaches the photodiode.']])
    note(y+20,'Measure the current before interpreting the rate','A dark enclosure disables this ambient-light approach. Excess light can also clip the amplifier. Match the two heads under each source spectrum and verify a quiet signal with no imposed pulse.')
    end(2,'Circuit values    /    hardware/Eye    /    docs/Design.md',[('ams OSRAM SFH 2704',sfh),('TI OPA2379',opa)])
def boards():
    page(3,'Board design','Four layouts, two builds','The clip uses two copies of Eye. Link runs the detector in both builds. Choose Loop for a close reader session or Sun for a photovoltaic test.')
    for i,(n,d,mm) in enumerate([('Eye','Optical head, two required','16 × 16 mm   /   2 layers'),('Link','Controller and power gate','27 × 33 mm   /   4 layers'),('Loop','13.56 MHz printed winding','26 × 26 mm   /   2 layers'),('Sun','Boost and storage control','20 × 18 mm   /   2 layers')]):
        x=left+(i%2)*268;y=142+(i//2)*225
        box(x,y,253,213,paper)
        image('boards/'+n+'.png',x+13,y+2,227,153)
        txt(x+12,y+166,n,13,'B',teal)
        txt(x+12,y+183,d,9.6,'R')
        txt(x+12,y+199,mm,8.6,'M',smoke)
    heading(left,618,'What is ready for layout review')
    text(left,638,'All four designs passed the configured KiCad ERC, DRC and schematic parity checks. The exported plots matched 230 physical pads and 72 plated drill locations across one of each design. The spiral has a checked 0.20 mm minimum gap.',sz=10.2,bottom=695)
    text(left,706,'The renders show component envelopes at different scales. Verify footprints, pin 1, antenna exclusion, component height, stencil rules and fabrication constraints before ordering.',sz=10.2,bottom=768)
    end(3,'Review artwork    /    hardware/review    /    validation/kicad')
def wiring():
    page(4,'Assembly','Wire one power option at a time','Link has two alternative input links. The wrong population changes the startup threshold or connects both sources. Check each board with power removed.')
    y=tab(146,[106,203,212],['Link reference','NFC-V','Solar and BLE'],[
        ['R5 / R6','Omit R5. Fit 2.7 kΩ at R6.','Fit 0 Ω at R5. Omit R6.'],
        ['R7','1.87 MΩ','2.49 MΩ'],
        ['U1, D1, R3, R4, C5, C6','Fit. Begin with 6.8 pF at C6.','Omit all six parts.'],
        ['C7','Leave open until tuning.','Leave open.'],
        ['Carrier','Link + Loop on NFC backplate','Link + Sun and storage on PV backplate'],
        ['Gate on / off','2.915 / 2.444 V nominal','3.469 / 2.764 V nominal']])
    heading(left,y+31,'Pin order, starting at pin 1')
    y=tab(y+46,[121,117,283],['From','To','Connections'],[
        ['Eye T J1','Link J1','VDD via 220 Ω, tissue LIGHT, tissue PPG, GND'],
        ['Eye A J1','Link J2','VDD via 220 Ω, reference LIGHT, reference PPG, GND'],
        ['Link J3','SWD probe','GND, SWDIO, SWDCLK, P0.21, VTref sense only'],
        ['Loop J1','Link J4','1 to AC0 and 2 to AC1. Preserve short, fixed leads.'],
        ['Panel','Sun J1','PV positive, GND'],
        ['Two cells','Sun J2','GND, series midpoint, positive end of stack'],
        ['Sun J3','Link J5','STORE to PVOUT, GND to GND']])
    y=note(y+16,'Check before soldering','Use the fitted BOM and Link stencil from the chosen assembly directory. Repeat the Eye placement twice. The two diodes sit on the rear faces. The master front stencil for Link includes both source options.','#fff3e8')
    text(left,y+26,'A 5 mm fixed spacer and two M2 nylon screws join the jaws. The optional tag backplate uses 17 mm threaded length. The separate clip uses 15 mm with the same gap. The full tag mass needs external support.',sz=9.8,lead=14.4,bottom=773)
    end(4,'Wire paths    /    design/harness.csv    /    docs/Assembly.md')

def detector():
    page(5,'Detector','How weak a pulse can it detect?','The 1.2 Hz test signal produces 16.6 mV peak at the ADC in SPICE, about 28 counts. A 4.7 MΩ recovery resistor lets the amplifier settle faster after an abrupt light change.')
    image('plots/analog.png',23,142,w-46,171)
    heading(left,338,'From a voltage sample to a pulse event')
    text(left,360,'At 32 samples per second, signed spiking encoders represent each change from baseline. Reference spikes inhibit the tissue signal in proportion to the light level. A leaky integrate-and-fire neuron must rearm before firing. The program requires at least three consistent intervals to report a rate.',bottom=420)
    image('plots/sensitivity.png',31,425,w-62,219)
    text(left,659,'Each cell pools 576 one-second decisions across 48, 72, 120 and 150 bpm. Pale cells mean few or no correct decisions. The highlighted case is 0.05% at 8.47 nA. This is a model of steady sine waves with component variation and assumed noise.',sz=9.3,lead=13.3,bottom=705)
    text(left,723,'All 576 checks passed at 0.05%. At 0.04%, 483 passed. At 0.03%, only one passed. This trend provides a starting point for a physical sweep.',sz=10,lead=14.5,color=ink,font='B',bottom=773)
    end(5,'Electrical model    /    simulation/eye.cir    /    validation/signal/sensitivity.csv',[('TI SPICE model archive','https://www.ti.com/lit/zip/sbom496')])
def records():
    page(6,'Recorded waveform replay','Read error alongside coverage','The detector received public monitor waveforms scaled to a hypothetical 0.1% optical signal. Of 53 recordings, 10 were set aside for development and 43 for evaluation.')
    for x,val,description in [(left,'67.64%','Seconds with a report'),(left+176,'1.75 bpm','Mean absolute error¹'),(left+351,'61.23%','Within 3 bpm overall')]:
        txt(x,173,val,22,'B',teal)
        txt(x,191,description,9,'R',smoke)
    image('plots/replay.png',24,218,w-48,228)
    text(left,465,'¹ Error uses 13,609 reporting seconds. Coverage and the within-3-bpm result use all 20,120 eligible seconds. There were 363 reported errors over 10 bpm. Record 28 produced an estimate only 14% of the time. On record 41, the mean absolute error reached 12.4 bpm.',sz=9.6,lead=14.5,bottom=527)
    heading(left,552,'Why the second photodiode matters')
    text(left,573,'With a matched synthetic shadow, the share of all checks within 3 bpm rose from 16.38% to 99.95% when reference inhibition was enabled. The public recordings have no paired ambient sensor. Their replay tests shape and timing against ECG-derived monitor rates.',bottom=631)
    note(649,'A false pulse can look convincing','A periodic shadow reaching only the tissue detector produced false estimates at every scored second in the local-motion control. The detector cannot tell two identical optical waveforms apart. This prototype cannot establish the clinical or veterinary origin of a signal.','#fff3e8')
    end(6,'Supplementary data    /    validation/signal/bidmc_records.csv    /    docs/Sources.md',
        [('PhysioNet BIDMC v1.0.0',data),('Pimentel et al.','https://doi.org/10.1109/TBME.2016.2613124'),('ODC-By 1.0','https://opendatacommons.org/licenses/by/1-0/'),('Pollard et al.','https://doi.org/10.1038/s44360-026-00096-z')])
def energy():
    page(7,'Power delivery','Will it stay on?','The two source models estimate energy available to the same controller. Neither a reader field nor a solar panel has been measured with this assembly.')
    image('plots/power.png',22,137,w-44,178)
    heading(left,341,'Reader power and backscatter')
    y=text(left,361,'The nominal NFC load is 133.5 µA at 2.2 V. At a simulated 3.3 V with a 500 µA current limit, the reservoir reached turn-on after 1.58 s. With a 100 µA limit there were ten shutdowns in 24 s. Increasing the diode drop and gate threshold can prevent startup entirely.',bottom=423)
    y=text(left,y+6,'Aim for 150 µF effective near turn-on. Start with 6.8 pF across the coil and leave C7 open. The winding estimate is 3.32 µH. Retune the final assembly for 13.56 MHz and verify the mailbox while harvesting.',bottom=490)
    heading(left,519,'Solar input and storage')
    y=text(left,539,'The nominal load at 2.2 V is 55 µA. At 3.6 V storage and 75% efficiency, the model needs 0.338 mW at the panel. With higher load it needs 0.618 mW. Charging an empty stack at 1 mW may take 67 minutes under the stated startup assumptions.',bottom=602)
    text(left,y+5,'Two 170 mF cells in series give about 85 mF. A full stack holds the electronics above cutoff for an estimated 23 minutes in darkness. Optical sensing still needs light.',bottom=659)
    note(670,'Check each capacitor separately','A mismatched pair can overcharge the smaller cell. Match capacitance and leakage. Measure both voltages during every trial and stop at 2.3 V on either cell. The working rating is 2.5 V. This bench circuit has no independent cell cutoff.','#fff3e8',bottom=770)
    end(7,'Assumptions and model inputs    /    simulation/power.py    /    simulation/coil.py',
        [('ST25DV04KC',st),('TI BQ25504',bq),('CAP-XX GA109F',cap),('Spiral estimate','https://web.stanford.edu/~boyd/papers/pdf/inductance_expressions.pdf')])
def bench():
    page(8,'Commissioning','The first controlled experiment','Start with the clip and controller on an isolated supply. Test the radio and harvester only after the optical paths pass. Record every failure and every missing estimate.')
    y=step(160,'01','Check the rails','Leave the sources disconnected and Link R5 and R6 open. Apply 3.8 V at TP1 with a current limit after checking for shorts. TP3 is ground. Expect 2.2 V at TP2. The SWD reference pin is an input to the probe.')
    y=step(y,'02','Match the two DC readings','Use a steady light and inert coupon. Aim for about 1.28 V on both LIGHT pins and 0.885 V on PPG. Estimate mean photocurrent in nA by dividing the difference in volts by 0.047. Adjust the reference filter.')
    y=step(y,'03','Apply an electrical substitute for a weak pulse','Under steady illumination, connect a low-noise generator through a temporary 10 pF C0G capacitor to SUM on the tissue head. Use a 0.88 V offset relative to ground and check amplitude at high impedance. Never connect the generator directly to SUM.')
    y=tab(y-3,[71,136,158,156],['Tone','Generator peak','Predicted PPG peak','Expected rate'],[
        ['0.8 Hz','168.51 mV','15.90 mV','48 bpm'],
        ['1.2 Hz','112.34 mV','16.54 mV','72 bpm'],
        ['1.2 Hz','56.17 mV','8.27 mV','72 bpm'],
        ['2.0 Hz','67.40 mV','14.74 mV','120 bpm']])
    y=step(y+25,'04','Check a 30-second capture','Use BUILD_CAPTURE. Retrieve the 7,680-byte file with firmware/capture.gdb. Open it in EarPulse.html. Test steady light, the known tone, matched shadows and local motion. Remove the injection capacitor before optical tests.')
    y=step(y,'05','Qualify one source at a time','NFC needs a new tag with its mailbox enabled and a continuous reader field. The solar build needs matched storage cells. Confirm source voltage and packet sequence while the sensor runs. See docs/Bench.md before connecting power.')
    note(y-1,'Evidence available with the project','The four ARM images ran in emulation with simulated peripherals. Both radio paths reached 72 bpm on the nominal input. The Android receiver was built and its decoder tested. Physical tuning, RF range, mechanical fit and accuracy remain unverified.',bottom=770)
    end(8,'Next    /    09  Eye        10  Link        11  Loop        12  Sun')
def generate():
    for fn in [cover,sensing,boards,wiring,detector,records,energy,bench]:fn()
    c.save()
    writer=PdfWriter()
    writer.append(str(tmp/'front.pdf'),import_outline=False)
    for title in ('Eye','Link','Loop','Sun'):
        writer.append(str(tmp/(title+'.pdf')),import_outline=False)
    names=['EarPulse A1','Optical heads','PCB layouts','Wiring','Weak-signal response','Waveform replay','Power budget','Bench validation',
           'Eye schematic','Link schematic','Loop schematic','Sun schematic']
    assert len(writer.pages)==len(names)
    for i,t in enumerate(names):writer.add_outline_item(title=f'{i+1:02d}   {t}',page_number=i)
    writer.add_metadata({'/Title':'EarPulse A1 | Engineering review and schematics','/Subject':'Bench prototype for weak-light pulse detection'})
    path=out/'EarPulse-A1.pdf'
    writer.write(path)
    pages=PdfReader(str(path)).pages
    assert len(pages)==12
    for i,p in enumerate(pages):
        sample=p.extract_text()
        assert len(sample)>80,(i,len(sample))
        print(i+1,len(sample))
if __name__=='__main__':generate()
