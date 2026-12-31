"""EarPulse A1. CadQuery 2.6.1 bench fixture. Units mm. +Z faces ambient light.
No patient contact components. STEP trees carry editable reference envelopes.
Usage: python mechanical/fixture.py [optional-render-work-directory]
"""
import cadquery as cq
import json,sys,math,csv
from pathlib import Path
from itertools import combinations
here=Path(__file__).resolve().parent;root=here.parent
sys.path.insert(0,str(root/'tools'))
from layout import boards,body
render=Path(sys.argv[1]) if len(sys.argv)>1 else None
if render:render.mkdir(exist_ok=True,parents=True)
parts=here/'print';parts.mkdir(exist_ok=True)
preview=here/'assemblies';preview.mkdir(exist_ok=True)
report=root/'validation/mechanical';report.mkdir(parents=True,exist_ok=True)
# XY footprint center, Z at base. All curves use millimetres.
def brick(w,d,h,x,y,z,r=0):
    obj=cq.Workplane('XY').box(w,d,h,centered=(True,True,False))
    if r:obj=obj.edges('|Z').fillet(r)
    return obj.translate((x,y,z))
def cyl(d,h,x,y,z):return cq.Workplane('XY').circle(d/2).extrude(h).translate((x,y,z))
def move(a,xyz):return a.translate(xyz)
def holes(a,z,depth):
    for x in [-7,7]:a=a.cut(cyl(2.4,depth+2,x,-14,z-1))
    return a
def output(name,p):
    s=p.val();assert s.isValid() and len(s.Solids())==1 and s.Volume()>0,name
    q=s.BoundingBox()
    for direct,fmt in [(parts,'stl'),(preview,'step')]:
        cq.exporters.export(s.translate((0,0,-q.zmin)),str(direct/(name+'.'+fmt)),tolerance=.03,angularTolerance=.13)
    dimensions.append(dict(part=name,x_mm=round(q.xlen,3),y_mm=round(q.ylen,3),z_mm=round(q.zlen,3),
                           volume_mm3=round(s.Volume(),2),solids=1))
    return p
dimensions=[]
# Two parallel plates. A pair of M2 nylon fasteners with hard spacers controls the gap.
def make_jaws():
    lower=brick(19.8,28,5,0,-4,-5,1.4).cut(brick(16.5,16.5,4.0,0,0,-5.2,.27))
    lower=lower.cut(cyl(5.4,7,0,0,-6)).cut(brick(9,12,3.25,0,-13,-5.3))
    lower=holes(lower,-5,5)
    # Reference cassette is raised .9 mm to put its back cover flush with the upper plate.
    base=brick(19.8,28,2.4,0,-4,0,1.4).union(brick(6,17,1.5,10.25,0,.9,1))
    ref=brick(19.8,20,5.4,21.4,0,.9,1.4)
    upper=base.union(ref).cut(brick(16.5,16.5,4.0,21.4,0,.7,.27))
    upper=upper.cut(cyl(6.6,6,0,0,-1)).cut(cyl(5.4,8,21.4,0,0))
    upper=upper.cut(brick(8.4,8.4,.8,21.4,0,5.85,.35)).cut(brick(9,6,3.25,21.4,-10,.6))
    upper=holes(upper,0,2.4)
    a=output('Tissue_jaw',lower);b=output('Window_reference_jaw',upper)
    cover=output('Eye_lid_2x',brick(19.6,19.6,.8,0,0,0,1.5))
    spacers={}
    for h in [3,5,8]:
        spacer=holes(brick(19.8,7.6,h,0,-14,0,1.4),0,h)
        spacers[h]=output('Gap_'+str(h)+'mm',spacer)
    return a,b,cover,spacers
palette={'teal':'14696A','marine':'163B4C','mint':'76D0B4','board':'196558','metal':'B5BCC1',
    'chip':'25313C','sensor':'372943','light':'F9AE5B','brass':'E1AF51','amber':'D68135',
    'cap':'214461','plastic':'EBF2F0','cell':'2F5371','filter':'554F65','copper':'CD733A','cream':'B8956A'}
def hue(k):
    rgb=palette[k];return tuple((int(rgb[i:i+2],16)/255)**2.2 for i in (0,2,4))
meta={};check=[];library={}
class Assembly:
    def __init__(self,name):
        self.name=name;self.items=[];self.nodes=[];self.cad=cq.Assembly(name=name);self.tr=[]
    def add(self,n,p,col,group='fixed',solid=True):
        s=p.val()
        assert s.isValid(),n
        self.nodes.append((n,p,col,group,solid))
        self.cad.add(p,name=n,color=cq.Color(*hue(col)))
        if solid:self.items.append((n,s,s.BoundingBox()))
        if render:
            file=self.name+'_'+n+'.stl'
            cq.exporters.export(s,str(render/file),tolerance=.025,angularTolerance=.15)
            self.tr.append([file,palette[col],group])
    def validate(self):
        # Broad phase axis-aligned boxes. Then exact solid intersections for candidates.
        possible=0;hit=[]
        for (n,a,b),(m,c,d) in combinations(self.items,2):
            if min(min(getattr(b,t+'max'),getattr(d,t+'max'))-max(getattr(b,t+'min'),getattr(d,t+'min')) for t in 'xyz')<=1e-6:continue
            possible+=1
            v=a.intersect(c).Volume()
            if v>1e-5:hit.append((n,m,round(v,6)))
        assert not hit,(self.name,hit)
        check.append(dict(assembly=self.name,items=len(self.items),pairs=len(self.items)*(len(self.items)-1)//2,solid_tests=possible,intersections=len(hit)))
    def finish(self):
        library[self.name]=self
        self.validate();self.cad.export(str(preview/(self.name+'.step')))
        meta[self.name]=self.tr
        print(check[-1],flush=True)
def electronics(scene,name,cx,cy,z,pre='',flip=False,pv=False,group='fixed',spin=False):
    # Standard orientation faces +Z, flip is a 180 degree Y rotation.
    b=boards[name];t=b.thick
    scene.add(pre+name,brick(b.w,b.h,t,cx,cy,z),'board',group)
    sx=(-1 if flip else 1)*(-1 if spin else 1);sy=1 if spin else -1
    for ref,p in b.parts.items():
        if ref.startswith(('J','TP')):
            for i,net,x,y,w,h,side in p.pads():
                top=flip==bool(side)
                scene.add(pre+ref+'_'+str(i),brick(w,h,.027,cx+sx*(x-b.w/2),cy+sy*(y-b.h/2),z+t if top else z-.027),'brass',group)
            continue
        if name=='Link':
            if pv and ref in ('U1','R3','R4','C5','C6','C7','R6','D1'):continue
            if not pv and ref in ('C7','R5'):continue
        x=cx+sx*(p.x-b.w/2);y=cy+sy*(p.y-b.h/2)
        u,v,h=body[p.pkg]
        if p.rot%180:u,v=v,u
        top=flip==bool(p.side);level=z+t if top else z-h
        color='sensor' if p.pkg=='SFH2704' else ('metal' if ref[0] in 'MY' else 'cream' if ref[0]=='C' else 'chip')
        scene.add(pre+ref,brick(u,v,h,x,y,level,min(.13,min(u,v)*.15)),color,group)
        if p.pkg=='MDBT42Q':
            scene.add(pre+'antenna_hint',brick(4,1.5,.01,x-.9,y+6.35,level+h,.1),'plastic',group)
    if name=='Loop':
        traces=json.loads((root/'design/Loop.routes.json').read_text())['wires']
        for j,(_,face,x,y,X,Y,w) in enumerate(traces):
            length=math.hypot(x-X,y-Y)
            a=brick(length,w,.035,0,0,0).rotate((0,0,0),(0,0,1),math.degrees(math.atan2(sy*(Y-y),sx*(X-x))))
            a=move(a,(cx+sx*((x+X)/2-13),cy+sy*((y+Y)/2-13),z+t if not face else z-.035))
            # Overlay shows windings. Adjacent tracks share joints and are not housing solids.
            scene.add(pre+'turn_'+str(j),a,'copper',group,False)
def clip():
    a,b,lid,spacers=make_jaws()
    for gap in [3,5,8]:
        asm=Assembly('Clip_'+str(gap)+'mm')
        asm.add('Lower',a,'marine','lower')
        asm.add('Window',move(b,(0,0,gap)),'teal','upper')
        asm.add('T_lid',move(lid,(0,0,-5.9)),'mint','T_lid')
        asm.add('R_lid',move(lid,(21.4,0,gap)),'mint','R_lid')
        asm.add('Spacer',spacers[gap],'light','spacer')
        asm.add('ND_film',brick(8,8,.2,21.4,0,gap+5.88,.25),'filter','filter')
        electronics(asm,'Eye',0,0,-2.1,'T_',True,group='T_board')
        electronics(asm,'Eye',21.4,0,gap+3.8,'R_',True,group='R_board')
        for s in (-1,1):
            x=s*7
            asm.add('Screw_'+str(s),cyl(2,gap+10,x,-14,-5).union(cyl(3.8,1.6,x,-14,-6.6)),'plastic','bolts')
            nut=cq.Workplane('XY').polygon(6,4.62).extrude(1.6).translate((x,-14,gap+2.4)).cut(cyl(2.05,2,x,-14,gap+2.2))
            asm.add('Nut_'+str(s),nut,'plastic','nuts')
        # A removable 17 x 19 mm phantom with 0.2 mm play on each side.
        sample=brick(17,19,gap-.4,0,.25,.2,.9)
        for nm,solid,bb in asm.items:
            assert sample.val().intersect(solid).Volume()<1e-6,nm
        # Envelope for four thin pigtails. No block in the exit path of either sensor.
        for x,z in [(0,-3.4),(21.4,gap+2.4)]:
            cable=brick(7.8,15,1,x,-14,z)
            for nm,solid,bb in asm.items:assert cable.val().intersect(solid).Volume()<1e-6,(nm,x)
        asm.finish()
def carrier():
    # Open beds take thin transfer adhesive. Keep the antenna end cantilevered in free space.
    for nfc in (True,False):
        name='NFC' if nfc else 'Solar'
        asm=Assembly(name+'_carrier')
        end=-47.8 if nfc else -40.5
        tray=brick(31.6,11.4-end,2.0,0,(end+11.4)/2,0,2.0)
        tray=tray.cut(brick(27.6,31,1.3,0,-1.3,1.2,.4))
        # Low rails leave pad tops and edge exits accessible.
        tray=tray.cut(brick(4,16,1.5,-14.7,2.8,1.1)).cut(brick(4,11,1.5,14.7,6.9,1.1))
        electronics(asm,'Link',0,0,1.32,pv=not nfc)
        if nfc:
            tray=tray.cut(brick(26.6,26.6,1.65,0,-33,1.2,.4))
            # A through slot takes the two Loop rear leads onto Link J4.
            tray=tray.cut(brick(8,14,4,0,-22.7,-1,1.5))
            electronics(asm,'Loop',0,-33,1.42,'Loop_',spin=True)
        else:
            tray=tray.cut(brick(20.6,18.6,1.25,2,-29,1.2,.35))
            tray=tray.cut(brick(6,7,1.5,-10,-24,1.10)).cut(brick(5,17,1.5,13.8,-29,1.1))
            electronics(asm,'Sun',2,-29,1.32,'Sun_')
        output(name+'_carrier',tray);asm.add('Bed',tray,'marine')
        asm.finish()
    # Detached PV and capacitor bed. Terminal keepouts must be checked with the purchased lot.
    asm=Assembly('Solar_storage')
    tray=brick(28,59,2.4,0,0,0,2.4)
    for j,y in enumerate((-17.4,4.4,21.8)):
        if j<2:
            tray=tray.cut(brick(21.6,19.8,1.6,0,y,1.25,.8)).cut(brick(7,13,2,11.9,y,1))
            asm.add('Cell_'+str(j+1),brick(20,18,1,0,y,1.45,1),'cap')
        else:
            tray=tray.cut(brick(24.3,9.3,1.6,0,y,1.25,.8)).cut(brick(7,6,3,10.8,y,-.2))
            asm.add('PV',brick(23,8,1.8,0,y,1.45,.2),'cell')
            for k in (-1,1):
                asm.add('Interconnect_'+str(k),brick(.17,7.85,.03,3.83*k,y,3.25),'metal')
    output('Storage_carrier',tray);asm.add('Bed',tray,'teal');asm.finish()
def save():
    (report/'interference.json').write_text(json.dumps(check,indent=2)+'\n')
    with (report/'print.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=dimensions[0]);w.writeheader();w.writerows(dimensions)
    if render:(render/'assemblies.json').write_text(json.dumps(meta,indent=2))
if __name__=='__main__':
    from tags import tags
    clip();carrier();tags(sys.modules[__name__]);save()

