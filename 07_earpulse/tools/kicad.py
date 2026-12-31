"""Generate native KiCad files, embedded schematics, local libraries and verification netlists."""
from layout import *
import csv,sys,uuid,os,re
from math import ceil
def u(label):return str(uuid.uuid5(uuid.NAMESPACE_URL,'earpulse/revA/'+label))
def f(x):return f'{x:.5f}'.rstrip('0').rstrip('.') or '0'
def coord(x,y):return f(x)+' '+f(y)
def q(s):return json.dumps(str(s),ensure_ascii=False)
def effect(sz=1.27,hide=False,justify=''):
    return f'(effects (font (size {sz} {sz})) '+ ('(justify '+justify+') ' if justify else '')+ ('(hide yes)' if hide else '')+')'
def prop(name,value,x,y,visible=True,sz=1.27):
    return f'(property "{name}" {q(value)} (at {coord(x,y)} 0) {effect(sz,not visible)})'
def sline(a,b):return f'(polyline (pts (xy {a}) (xy {b})) (stroke (width 0.254) (type default)) (fill (type none)))'
def symbol(p,nick):
    short=p.ref[0] in 'RCLDY'
    count=len(p.nets)
    left=ceil(count/2) if not p.pkg.startswith('P') else count
    if p.pkg=='RGT16':left=8
    part=p.ref[0]
    hh=2.54 if short else (max(left,count-left)+1)*2.54/2
    ww=3.81 if short else (12.7 if count>6 else 10.16)
    h=f(hh)
    head=f'(symbol "{nick}" (pin_names (offset 1.016) '+('(hide yes)' if short else '')+') '+('(pin_numbers (hide yes))' if short else '')+f' (exclude_from_sim no) (in_bom yes) (on_board yes) {prop("Reference",part,0,hh+2.54)} {prop("Value",p.value,0,-hh-2.54)} {prop("Footprint","EP:"+p.pkg,0,0,False)}'
    sub=nick.split(':')[-1]
    geo=f'(symbol "{sub}_0_1" '
    if short:
        if part=='C':
            for sign in (-1,1):
                geo+=sline(f'{sign*0.635} 2.54',f'{sign*0.635} -2.54')+sline(f'{sign*3.81} 0',f'{sign*.635} 0')
        elif part=='D':
            geo+=sline('-3.81 0','-1.8 0')+sline('1.8 0','3.81 0')+sline('-1.8 -2','-1.8 2')
            geo+='(polyline (pts (xy -1.8 0) (xy 1.8 2) (xy 1.8 -2) (xy -1.8 0)) (stroke (width 0.254) (type default)) (fill (type outline)))'
        elif part=='Y':
            geo+='(rectangle (start -1.3 2.2)(end 1.3 -2.2)(stroke(width 0.254)(type default))(fill(type none)))'
            for j in (-1,1):geo+=sline(f'{2*j} 1.5',f'{2*j} -1.5')+sline(f'{j*3.81} 0',f'{j*2} 0')
        elif part=='L':
            for i in range(4):
                x=-3.81+i*1.905
                geo+=f'(arc (start {f(x)} 0)(mid {f(x+.9525)} .9525)(end {f(x+1.905)} 0)(stroke(width .25)(type default))(fill(type none)))'
        else:geo+='(rectangle (start -3.81 1.27) (end 3.81 -1.27) (stroke (width 0.254)(type default)) (fill (type none)))'
    else:geo+=f'(rectangle (start -{ww} {h}) (end {ww} -{h}) (stroke (width 0.254)(type default)) (fill(type background)))'
    pins=[];pintext=f'(symbol "{sub}_1_1" '
    for i,(pin,net) in enumerate(zip(p.pins,p.nets)):
        sign=-1 if i<left else 1
        y=0 if short else hh-2.54*((i+1) if sign==-1 else (count-i))
        x=sign*(ww+2.54);pins.append((x,y,sign))
        ty='passive'
        if p.ref[0] in ['U','M']:
            if pin in ('OUTA','OUTB','OUT','REF','V_EH','VRDIV'):ty='output'
            elif pin in ('IN+A','IN+B','IN-A','IN-B','IN+','IN-','SENSE','EN','XL1','VREF_SAMP','VOC_SAMP','VBAT_OV','VBAT_UV','OK_HYST','OK_PROG','OT_PROG','CLK','A4','A5','A6','A7'):ty='input'
            elif pin in ('SCL','SDA','DIO'):ty='bidirectional'
            elif pin=='VDD' or pin in ('VCC','V+','V-','GND','VSS','AVSS','EP'):ty='passive'
        pintext+=f'(pin {ty} line (at {coord(x,y)} {0 if sign<0 else 180})(length 2.54)(name {q(pin)} {effect(1.016)})(number "{i+1}" {effect(1.016)}))'
    return head+geo+')'+pintext+'))',pins,hh

def sch(b,d,codes):
    from sheets import draw
    draw(b,d)

def foot(b,p,codes,standalone=False):
    side=0 if standalone else p.side
    lr='FB'[side];rot=0 if standalone else p.rot
    ref='REF**' if standalone else p.ref
    name=p.pkg if standalone else 'EP:'+p.pkg
    def pos(x,y):return coord(x,y)
    def pu(s):return '(uuid "'+u(b.name+ref+s)+'")'
    if standalone:
        t=[f'(footprint "{name}" (version 20240108)(generator "earpulse")(layer "F.Cu")']
    else:
        t=[f'(footprint "{name}"(layer "{lr}.Cu"){pu("fp")}(at {coord(p.x+80,p.y+60)} {rot})']
    def txt(n,v,y):
        return f'(property "{n}" {q(v)}(at 0 {y} 0)(layer "{lr}.Fab")(hide yes){pu(n)}(effects (font(size .65 .65)(thickness .11))))'
    t.append(txt('Reference',ref,0))
    t.append(txt('Value',p.pkg if standalone else p.value,1))
    if not standalone:t.append(f'(path "/{u(b.name)}/{u(b.name+p.ref)}")(sheetname "/")(sheetfile "{b.name}.kicad_sch")')
    nodata=p.pkg.startswith('P') or p.pkg=='TP'
    t.append('(attr smd'+(' dnp' if p.dnp and not standalone else '')+')')
    # Side-independent footprints. Rear parts have pads symmetric about local Y.
    if side:assert p.pkg in ('P2','SFH2704')
    pads=fp[p.pkg]
    # KiCad flips a reference footprint about the X axis for a zero-degree B.Cu instance.
    if standalone and p.side:pads=[(x,-y,a,h) for x,y,a,h in pads]
    w,h,z=body.get(p.pkg,(max(abs(x)+a/2 for x,y,a,b in pads)*2,max(abs(y)+b/2 for x,y,a,b in pads)*2,0))
    for nm,ext in [('Fab',0),('CrtYd',.06)]:
        xa,ya=w/2,h/2
        if ext:
            xa=max(xa,max(abs(x)+a/2 for x,y,a,b in pads))
            ya=max(ya,max(abs(y)+b/2 for x,y,a,b in pads))
        xa+=ext;ya+=ext
        t.append(f'(fp_rect(start {coord(-xa,-ya)})(end {coord(xa,ya)})(stroke(width .04)(type default))(fill none)(layer "{lr}.{nm}"){pu(nm)})')
    if not nodata and p.ref[0] in 'UMD':
        x0,y0,*_=pads[0]
        t.append(f'(fp_circle(center {coord(x0,y0)})(end {coord(x0+.14,y0)})(stroke(width .08)(type default))(fill none)(layer "{lr}.Fab"){pu("dot")})')
    for i,(x,y,a,h2) in enumerate(pads):
        net=p.nets[i]
        pin=p.pins[i]
        paste=not(nodata or p.pkg=='SFH2704' or (p.pkg=='RGT16' and i==16))
        pstr=f'(pad "{i+1}" smd rect (at {coord(x,y)} {rot})(size {coord(a,h2)})(layers "{lr}.Cu" "{lr}.Mask"'+(f' "{lr}.Paste"' if paste else '')+')'
        if not standalone:
            n=net or f'unconnected-({ref}-{pin}-Pad{i+1})'
            pstr+=f'(net {codes[n]} "{netname(n)}")'
            if pin!='~':pstr+=f'(pinfunction "{pin}")'
            pstr+='(pintype "passive")'
        t.append(pstr+pu(str(i))+')')
    if p.pkg in ('SFH2704','RGT16'):
        x,y,sw,sh=(.525,.7,.75,.30) if p.pkg=='SFH2704' else (.4,.4,.64,.64)
        for j,(a,h1) in enumerate([(x,y),(x,-y),(-x,y),(-x,-y)]):
            t.append(f'(pad "" smd rect (at {coord(a,h1)} {rot})(size {coord(sw,sh)})(layers "{lr}.Paste"){pu("paste"+str(j))})')
    if not nodata:
        t.append('(model "${KIPRJMOD}/../models/'+p.pkg+'.step"(offset(xyz 0 0 0))(scale(xyz 1 1 1))(rotate(xyz 0 0 0)))')
    return '\n'.join(t)+'\n)' 
def netname(n):return n if n.startswith('unconnected-') else '/'+n

def pcb(b,d,codes):
    name=b.name
    dat=json.loads((root/'design'/(name+'.routes.json')).read_text())
    assert not dat['failed']
    def loc(x,y):return coord(x+80,y+60)
    inner='(4 "In1.Cu" power)(6 "In2.Cu" power)' if b.name=='Link' else ''
    a=[f'''(kicad_pcb(version 20241229)(generator "earpulse")
(general(thickness {b.thick}))(paper "A4")
(layers(0 "F.Cu" signal){inner}(2 "B.Cu" signal)(9 "F.Adhes" user)(11 "B.Adhes" user)
(13 "F.Paste" user)(15 "B.Paste" user)(5 "F.SilkS" user)(7 "B.SilkS" user)(1 "F.Mask" user)(3 "B.Mask" user)
(17 "Dwgs.User" user)(19 "Cmts.User" user)(21 "Eco1.User" user)(23 "Eco2.User" user)(25 "Edge.Cuts" user)
(27 "Margin" user)(29 "F.CrtYd" user)(31 "B.CrtYd" user)(33 "F.Fab" user)(35 "B.Fab" user))
(setup(pad_to_mask_clearance 0)(allow_soldermask_bridges_in_footprints no)(tenting front back))
(net 0 "")''']
    for n,i in codes.items():a.append(f'(net {i} "{netname(n)}")')
    lib=d/'EP.pretty';lib.mkdir(exist_ok=True)
    for p in b.parts.values():
        a.append(foot(b,p,codes))
        (lib/(p.pkg+'.kicad_mod')).write_text(foot(b,p,codes,True))
    def add(s):a.append(s+'(uuid "'+u(name+'pcb'+str(len(a)))+'"))')
    w,h=b.w,b.h
    add(f'(gr_rect(start {loc(0,0)})(end {loc(w,h)})(stroke(width .05)(type default))(fill none)(layer "Edge.Cuts")')
    for x,y,s,l in b.ink:
        add(f'(gr_text {q(s)}(at {loc(x,y)})(layer "{"FB"[l]}.SilkS")(effects(font(size .78 .78)(thickness .13))'+('(justify mirror)' if l else '')+')')
    # Small off-pad dots mark pin 1 on ICs, diodes and connectors.
    dots={'Eye':[(8.08,5.94),(4.61,14.4),(6.5,7.3,1)],
          'Link':[(7.67,4.65),(2.81,6.275),(2.81,14.175),(24.15,5.6),(13.25,25.05),(21.72,31.93),
                  (16.2,19.28),(13.65,27.75),(6.45,25.85),(17.6,24.05)],
          'Sun':[(7.39,6.58),(2.99,3.15),(16.81,2.3),(16.81,12.7)],
          'Loop':[(10.75,19.35,1)]}
    for x,y,*l in dots[name]:
        layer='B' if l else 'F'
        add(f'(gr_circle(center {loc(x,y)})(end {loc(x+.16,y)})(stroke(width .12)(type default))(fill yes)(layer "{layer}.SilkS")')
    for n,l,x,y,xx,yy,width in dat['wires']:
        add(f'(segment(start {loc(x,y)})(end {loc(xx,yy)})(width {width})(layer "{"FB"[l]}.Cu")(net {codes[n]})')
    for n,x,y in dat['vias']:
        add(f'(via(at {loc(x,y)})(size .5)(drill .25)(layers "F.Cu" "B.Cu")(net {codes[n]})')
    planes=[] if name=='Loop' else (['In1.Cu','In2.Cu','B.Cu'] if name=='Link' else ['B.Cu'])
    for layer in planes:
        n='VDD' if layer=='In2.Cu' else 'GND'
        # Internal supply plane needs stitching to a feed and receiver.
        if n=='VDD' and len([v for v in dat['vias'] if v[0]=='VDD'])<2:n='GND'
        pts=''.join('(xy '+loc(*p)+')' for p in [(0,b.plane),(w,b.plane),(w,h),(0,h)])
        add(f'(zone(net {codes[n]})(net_name "/{n}")(layer "{layer}")(hatch edge 0.5)(connect_pads yes(clearance .18))(min_thickness .16)(fill yes (thermal_gap .25)(thermal_bridge_width .25))(polygon(pts {pts}))')
    if name=='Eye':
        # Partial guard at the filtered common-mode voltage, around the high-Z contacts.
        # Solder mask remains intact. These polygons cannot intercept every leakage path.
        for layer,x0,y0,x1,y1 in [('F.Cu',3.85,3.80,14.6,10.3),('B.Cu',5.95,5.6,9.95,9.0)]:
            pts=''.join('(xy '+loc(*p)+')' for p in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
            add(f'(zone(net {codes["REF"]})(net_name "/REF")(layer "{layer}")(hatch edge .5)(priority 1)(connect_pads yes(clearance .18))(min_thickness .16)(fill yes (thermal_gap .25)(thermal_bridge_width .25))(polygon(pts {pts}))')
    if name=='Link':
        for layers,pts in [('(layers "F.Cu" "In1.Cu" "In2.Cu" "B.Cu")',[(0,0),(27,0),(27,4.14),(0,4.14)]),('(layer "F.Cu")',[(13.,4.14),(17.4,4.14),(17.4,7.55),(13.,7.55)])]:
            coords=''.join('(xy '+loc(*pt)+')' for pt in pts)
            add(f'(zone(net 0)(net_name ""){layers}(hatch edge .5)(keepout(tracks not_allowed)(vias not_allowed)(pads allowed)(copperpour not_allowed)(footprints allowed))(polygon(pts {coords}))')
    (d/(name+'.kicad_pcb')).write_text('\n'.join(a)+'\n)\n')
    rules=dict(min_clearance=.15,min_track_width=.15,min_via_annular_width=.115,min_via_diameter=.5,min_through_hole_diameter=.25,min_copper_edge_clearance=.3,min_hole_clearance=.18,min_hole_to_hole=.25,min_text_height=.7,min_text_thickness=.11,min_silk_clearance=.12)
    pro={'meta':{'filename':name+'.kicad_pro','version':1},'board':{'design_settings':{'rules':rules,'defaults':{'zones':{'min_clearance':.18}}}},'net_settings':{'classes':[dict(name='Default',clearance=.15,track_width=.16,via_diameter=.5,via_drill=.25,priority=2147483647)],'meta':{'version':3}},'sheets':[[u(name),'']]}
    (d/(name+'.kicad_pro')).write_text(json.dumps(pro,indent=2)+'\n')
def build(names):
    for name in names:
        b=boards[name];d=root/'hardware'/name;d.mkdir(exist_ok=True)
        nets=b.netlist()
        (d/'expected.json').write_text(json.dumps(nets,indent=2))
        codes={n:i+1 for i,n in enumerate(nets)}
        for ref,p in b.parts.items():
            for i,(pin,n) in enumerate(zip(p.pins,p.nets),1):
                if not n:codes[f'unconnected-({ref}-{pin}-Pad{i})']=len(codes)+1
        sch(b,d,codes)
        pcb(b,d,codes)
    with (root/'design'/'bom.csv').open('w',newline='') as fcsv:
        w=csv.writer(fcsv)
        w.writerow(['Board','Ref','Value or MPN','Footprint','Specification','NFC build qty','PV build qty','Solar value override','Pin order (1..N)','Nets (1..N)'])
        for name,b in boards.items():
            for ref,p in b.parts.items():
                a=2 if name=='Eye' else int(name!='Sun')
                c=2 if name=='Eye' else int(name!='Loop')
                if p.dnp:a=c=0
                if name=='Link' and ref=='R5':c=1
                if name=='Link' and ref in ('U1','R3','R4','C5','C6','C7','R6','D1'):c=0
                if ref.startswith(('J','TP')):a=c=0
                w.writerow([name,ref,p.value,p.pkg,p.spec,a,c,'2.49M' if name=='Link' and ref=='R7' else '',' '.join(p.pins),' '.join(v or 'NC' for v in p.nets)])
if __name__=='__main__':build(sys.argv[1:] or boards)
