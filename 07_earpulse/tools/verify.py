"""Audit saved KiCad output and assembly variants, including same-net coil spacing.
Run after check.sh. Assertions are deliberate release blockers for this prototype.
"""
from pathlib import Path
from collections import Counter,defaultdict
from itertools import combinations
import math,json,os,csv,xml.etree.ElementTree as ET
from sexpdata import loads
from shapely.geometry import box,LineString,Point
from layout import boards,root,turn,fp,body
from math import isclose
assert __debug__,'Do not run with -O'
def rows(x,k):return [q for q in x if isinstance(q,list) and str(q[0])==k]
def attr(x,k):return rows(x,k)[0][1:]
def prop(x,k):return next(r[2] for r in rows(x,'property') if r[1]==k)
def pack(q):return tuple(round(float(i),5) if isinstance(i,(int,float)) else i for i in q)
def pinmap(a):
    # normalized dimensions and coordinates in the PCB view
    x,y,*r=attr(a,'at');r=r[0] if r else 0
    for p in rows(a,'pad'):
        if p[1]=='': continue
        dx,dy,*ar=attr(p,'at');dx,dy=turn(dx,dy,r)
        w,h=attr(p,'size')
        if ar and ar[0]%180:w,h=h,w
        yield int(p[1]),p,pack([x+dx-80,y+dy-60,w,h])
# A separate pin ledger from the IC and connector pin tables.
ledger={
'Eye':{'U1':'TIA SUM REF GND REF INV GAIN VDD','D1':'SUM REF','J1':'VDD LIGHT PPG GND',
'R3':'SUM TIA','C2':'SUM TIA','C3':'TIA HP','C4':'TIA HP','R8':'HP REF','R4':'HP INV','R5':'INV GAIN','C5':'INV GAIN','R6':'GAIN PPG','C6':'REF PPG'},
'Link':{'U1':'VEH AC0 AC1 GND SDA SCL - VDD','U2':'EN GND SENSE BAND BAND VIN','U3':'VIN GND EN - VDD',
'D1':'VIN AN','R5':'VIN PVOUT','R6':'VEH AN','R7':'SENSE VIN','R8':'SENSE GND','R9':'EN SENSE',
'J1':'VT LT PT GND','J2':'VR LR PR GND','J3':'GND SWDIO SWDCLK RESET VDD','J4':'AC0 AC1','J5':'PVOUT GND',
'M1':'GND - - - LT PT LR PR - - VDD GND X1 X2 - - - - - - - - - GND - - - SDA SCL - - - - - RESET SWDCLK SWDIO - GND - -'},
'Sun':{'U1':'GND PV OC HOLD GND OV DIV UV GND GND - GND GND CAP STORE SW GND','J1':'PV GND','J2':'GND MID CAP','J3':'STORE GND',
'R1':'PV OC','R2':'GND OC','R3':'OV DIV','R4':'GND OV','R5':'UV DIV','R6':'UV GND','R7':'CAP MID','R8':'GND MID','L1':'PV SW'},
'Loop':{'J1':'WIND WIND'}}
def check_winding(wires,via,lands):
    trace=[[],[]];degrees=Counter(); gaps=[]
    for _,z,x,y,X,Y,w in wires:
        degrees[z,x,y]+=1;degrees[z,X,Y]+=1
        trace[int(z)].append(LineString([(x,y),(X,Y)]))
        assert w==.25
    for _,x,y in via:
        for z in (0,1):
            degrees[z,x,y]+=1
            p=Point(x,y)
            for line in trace[z]:
                if p.distance(line)>.3:gaps.append(p.distance(line)-.375)
    for q in lands:
        x,y=q.centroid.coords[0];degrees[1,x,y]+=1
        for line in trace[1]:
            if line.distance(q)>.01:gaps.append(line.distance(q)-.125)
    assert set(degrees.values())=={2}
    for layer in trace:
        for a,b in combinations(layer,2):
            # Adjacent segments form elbows. Non-neighbors must be isolated.
            if set(a.coords)&set(b.coords):continue
            gaps.append(a.distance(b)-.25)
    # Each terminal via must meet only one trace on each face.
    for _,x,y in via:
        for layer in trace:
            # Merge the short 45-degree exit stub into its own adjoining trace.
            touching=[t for t in layer if t.distance(Point(x,y))<.375]
            assert len(touching) in (1,2)
            if len(touching)==2:assert touching[0].touches(touching[1])
    assert min(gaps)>=.15-1e-6,min(gaps)
    return round(min(gaps),4)
def audit(b):
    name=b.name;d=root/'hardware'/name;fn=d/(name+'.kicad_pcb')
    val=root/'validation/kicad'/name
    drc=val.with_suffix('.drc').read_text();erc=val.with_suffix('.erc').read_text()
    assert all('Found 0 '+k in drc for k in ('DRC violations','unconnected pads','Footprint errors')),name
    assert 'Errors 0  Warnings 0' in erc and '\n[' not in drc
    nets=json.loads((d/'expected.json').read_text())
    expected={pin:net for net,ps in nets.items() for pin in ps}
    xml=ET.parse(val.with_suffix('.xml'));schematic={}
    for net in xml.findall('./nets/net'):
        key=net.get('name')
        if key.startswith('unconnected-'):continue
        for node in net.findall('node'):
            pin=node.get('ref')+'.'+node.get('pin')
            assert pin not in schematic
            schematic[pin]=key.lstrip('/')
    assert schematic==expected,(name,set(schematic.items())^set(expected.items()))
    pcb=loads(fn.read_text())
    assert attr(attr(pcb,'general'),'thickness')[0]==b.thick
    docs=rows(pcb,'footprint');assert len(docs)==len(b.parts)
    tracks=[];vias=[];real={};lands=[];copper=[];models=0
    allpads=Counter()
    for a in docs:
        r=prop(a,'Reference');p=b.parts[r];assert prop(a,'Value')==p.value
        assert attr(a,'layer')[0]==('B.Cu' if p.side else 'F.Cu')
        if p.pkg in body:
            model=attr(a,'model')[0].replace('${KIPRJMOD}',str(d))
            assert Path(model).is_file(),model
            models+=1
        actual=list(pinmap(a));assert len(actual)==len(p.nets)
        assert len(rows(a,'pad'))-len(actual)==(4 if p.pkg in ['SFH2704','RGT16'] else 0)
        for i,pad,rect in actual:
            pin=r+'.'+str(i);n=attr(pad,'net')[0];allpads[pin]+=1
            if not n.startswith('unconnected-'):real[pin]=n.lstrip('/')
            x,y,u,v=rect
            assert rect==pack(list(p.pads())[i-1][2:6]),(name,r,i,rect)
            area=box(x-u/2,y-v/2,x+u/2,y+v/2)
            lands.append(area);copper.append(area)
    assert set(allpads.values())=={1} and expected==real
    for ref,listing in ledger[name].items():
        seq=listing.split()
        assert len(seq)==len(b.parts[ref].nets)
        for i,v in enumerate(seq,1):assert real.get(ref+'.'+str(i),'-')==v,(name,ref,i)
    for s in rows(pcb,'segment'):
        x,y=attr(s,'start');xx,yy=attr(s,'end');w=attr(s,'width')[0]
        z=int(attr(s,'layer')[0]=='B.Cu')
        tracks.append(pack([attr(s,'net')[0].lstrip('/'),z,x-80,y-60,xx-80,yy-60,w]))
        copper.append(LineString([(x-80,y-60),(xx-80,yy-60)]).buffer(w/2))
    for v in rows(pcb,'via'):
        x,y=attr(v,'at');dia=attr(v,'size')[0]
        assert dia==.50 and attr(v,'drill')[0]==.25
        vias.append(pack([attr(v,'net')[0].lstrip('/'),x-80,y-60]))
        via=Point(x-80,y-60).buffer(dia/2)
        assert min(land.distance(via) for land in lands)>.16
        copper.append(via)
    r=json.loads((root/'design'/(name+'.routes.json')).read_text())
    assert Counter(tracks)==Counter(map(tuple,r['wires']))
    assert Counter(vias)==Counter(map(tuple,r['vias']))
    assert min(min(a.bounds[0],a.bounds[1],b.w-a.bounds[2],b.h-a.bounds[3]) for a in copper)>.2999
    zones=[z for z in rows(pcb,'zone') if rows(z,'filled_polygon')]
    if name=='Link':
        assert min(q.bounds[1] for q in copper)>=4.14
        assert len([v for v in vias if v[0]=='VDD'])>=2
        assert set((attr(z,'layer')[0],attr(z,'net')[0]) for z in zones)=={('In1.Cu','/GND'),('In2.Cu','/VDD'),('B.Cu','/GND')}
        assert all(xy[2]-60>4.14 for z in zones for pol in rows(z,'filled_polygon') for xy in rows(attr(pol,'pts'),'xy'))
    elif name=='Loop':
        assert not zones
    elif name=='Eye':
        assert sorted(attr(z,'net')[0] for z in zones)==['/GND','/REF','/REF']
    else:assert len(zones)==1
    gap=check_winding(tracks,vias,lands) if name=='Loop' else None
    return dict(board=name,footprints=len(docs),physical_pads=len(allpads),connected_pads=len(expected),nets=len(nets),
        tracks=len(tracks),vias=len(vias),envelope_models=models,filled_zones=len(zones),winding_gap_mm=gap,
        erc=0,drc=0,unconnected=0,null_parity_errors=True,ledger='pass')
if __name__=='__main__':
    results=[]
    for b in boards.values():
        r=audit(b);print(r);results.append(r)
    path=os.environ.get('KICAD10_FOOTPRINT_DIR','')
    if path:
        ref=Path(path)/'RF_Module.pretty/Raytac_MDBT42Q.kicad_mod'
        ray=loads(ref.read_text())
        hits=0
        for pad in rows(ray,'pad'):
            i=int(pad[1])-1;x,y,*r=attr(pad,'at');w,h=attr(pad,'size')
            if r and r[0]%180:w,h=h,w
            assert pack([x,y,w,h])==pack(fp['MDBT42Q'][i]),(i,x,y,w,h)
            hits+=1
        assert hits==41
        results[1]['library_land_match']=hits
    parts=list(csv.DictReader((root/'design/bom.csv').open()))
    for m,quantity in [('NFC','NFC build qty'),('PV','PV build qty')]:
        pop={r['Ref'] for r in parts if r['Board']=='Link' and int(r[quantity])}
        assert ('R5' in pop)==(m=='PV')
        for r in ('R6','U1','D1','R3','R4','C5','C6'):assert (r in pop)==(m=='NFC')
        assert 'C7' not in pop
    (root/'validation/kicad/audit.json').write_text(json.dumps(results,indent=2)+'\n')
