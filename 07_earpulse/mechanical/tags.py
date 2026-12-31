"""Optional 5 mm ear-tag bench mockups. Keep the radio end clear of the bridge.
All parts reuse the standard trays. Pigtail guides are schematic only.
"""
import cadquery as cq
from math import dist
import csv

def tube(points,r):
    # Guide curves only. The cylinders overlap at bends.
    segments=[]
    for p,q in zip(points,points[1:]):
        v=cq.Vector(*q)-cq.Vector(*p)
        assert v.Length>.05
        segments.append(cq.Solid.makeCylinder(r,v.Length,cq.Vector(*p),v.normalized()))
    for p in points[1:-1]:segments.append(cq.Solid.makeSphere(r,cq.Vector(*p),angleDegrees1=-90))
    return cq.Workplane('XY').newObject([cq.Compound.makeCompound(segments)])

def tags(m):
    brick=m.brick
    harness=[];metrics=[]
    m.palette.update(wire1='D46A30',wire2='EFB841',wire3='077A95',wire4='27394F',wire5='889FAD')
    for solar in (False,True):
        opt='PV' if solar else 'NFC'
        scene=m.Assembly('Tag_'+opt)
        cx,cy=(-6,-64.5) if solar else (-3,-71.8)
        # Adapter replaces no portion of the optical stack. Increase screw length by 2 mm.
        for n,p,c,g,b in m.library['Clip_5mm'].nodes:
            if n.startswith('Screw'):
                x=int(n.split('_')[1])*7
                p=m.cyl(2,17,x,-14,-6.6).union(m.cyl(3.8,1.6,x,-14,-8.2))
            scene.add(n,p,c,g,b)
        def mount(name,x,y,prefix):
            for n,p,c,g,b in m.library[name].nodes:
                q=p.rotate((0,0,0),(0,0,1),180).translate((x,y,-4.8))
                scene.add(prefix+n,q,c,g,b)
        mount('Solar_carrier' if solar else 'NFC_carrier',cx,cy,'C_')
        if solar:mount('Solar_storage',32,-48.8,'S_')
        # A 0.2 mm adhesive gap under each tray. Support the tray on two side rails.
        def rail(x0,x1,y0,y1,r=.8):
            return brick(x1-x0,y1-y0,1.6,(x1+x0)/2,(y1+y0)/2,-6.6,r)
        bridge=m.holes(rail(-9.9,9.9,-20.2,-10.3,1.4),-6.6,1.6)
        bridge=bridge.union(rail(cx-13.5,45 if solar else cx+14,-31,-18.4,1.3))
        bridge=bridge.union(rail(cx-13.5,cx-7,cy-4,-26,1.2))
        bridge=bridge.union(rail(cx+7,cx+13.5,cy-4,-26,1.2))
        bridge=bridge.union(rail(cx-11,cx+11,cy-4,cy+3))
        # Exit and two small tie slots near the jaw. Stay outside the Loop terminal window.
        for x in (cx-5,cx+5):
            bridge=bridge.cut(brick(2.4,5.8,4,x,-23.1,-8,.62))
        if solar:
            for x in [21.8,41.8]:bridge=bridge.union(rail(x-3,x+3,-72,-28))
            bridge=bridge.union(rail(19,44.6,-72,-66))
            bridge=bridge.union(rail(cx,44.6,-64,-58))
            for x in [11.8,16.8]:
                for y in [-24.7,-61]:
                    bridge=bridge.cut(brick(2.2,3.6,4,x,y,-8,.55))
        m.output(opt+'_backplate',bridge);scene.add('Adapter',bridge,'marine')
        # Reference pin locations for a wiring map. The physical harness needs solder fillets,
        # strain relief and bend slack. Check rigid parts and guide segment distances independently.
        def terminal(n,z):
            b=next(v[2] for v in scene.items if v[0]==n)
            return (round((b.xmax+b.xmin)/2,4),round((b.ymax+b.ymin)/2,4),round((b.zmax if z>0 else b.zmin)+z,4))
        paths=[]
        def wire(n,n1,n2,p,r=.19,color=1):
            paths.append((n,p,r))
            length=sum(dist(a,b) for a,b in zip(p,p[1:]))
            harness.append(dict(variant=opt,signal=n,terminal_A=n1,terminal_B=n2,
                                path_mm=round(length,1),start_mm=' '.join(map(str,p[0])),end_mm=' '.join(map(str,p[-1]))))
            scene.add('Guide_'+n,tube(p,r),'wire'+str(color),'guide',False)
        for j,s in enumerate(['VDD','LIGHT','PPG','GND']):
            a='T_J1_'+str(j+1);b='C_J1_'+str(j+1)
            p=terminal(a,-.22);q=terminal(b,.22)
            k=cx+20.0-j*.6
            wire('T_'+s,a,b,[p,(p[0],-17.7,p[2]),(p[0]+1.5,-19.8-.55*j,-2.0),
                 (k-1.8,-20-.55*j,-1.5),(k,-23-.55*j,-1.6),(k,q[1]+2,-1.7),
                 (k-1.2,q[1],-1.8),q],color=j+1)
            a='R_J1_'+str(j+1);b='C_J2_'+str(j+1)
            p=terminal(a,-.22);q=terminal(b,.22)
            k=cx+17.55-j*.59
            wire('A_'+s,a,b,[p,(p[0],-12,p[2]),(p[0]-1,-15.3,6.8),(k,-24,1.4),
                      (k,q[1]+2,-.75),(k-1.2,q[1],-1.2),q],color=j+1)
        if not solar:
            for i in (1,2):
                a='C_Loop_J1_'+str(i);b='C_J4_'+str(i)
                p=terminal(a,-.24);q=terminal(b,.24)
                x=p[0];z=-.55+.70*(i-1)
                wire('AC'+str(i-1),a,b,[p,(x,cy+20.5,-3.84),(x,cy+18.5,-3.5),
                     (x,cy+17,z),(q[0],cy+12,z),(q[0],q[1]+.5,z),q],.20,5 if i==1 else 4)
        else:
            for i in (1,2):
                a='C_Sun_J3_'+str(i);b='C_J5_'+str(i)
                p=terminal(a,.24);q=terminal(b,.24);x=cx-12.8-i*.85
                wire('SUPPLY'+str(i),a,b,[p,(x,p[1],-1.6),(x,q[1]+4,-1.6),(q[0],q[1]+1.5,-1.75),q],.20,1 if i==1 else 4)
            for i,signal in enumerate(('PV','RET','NEG','MID','CAP')):
                a='C_Sun_J'+('1' if i<2 else '2')+'_'+str(i+1 if i<2 else i-1)
                p=terminal(a,.24)
                y=[-69.3,-71.4,-28.8,-33,-50.5][i]
                x=16.7-i*.55
                q=(20.6 if i<2 else 22,y,-1.05 if i<2 else -2.08)
                z=[-1.15,-.50,1.8,2.4,3.0][i]
                path=[p,(p[0]+1,p[1]+1,z),(x,p[1]+1,z),(x,y,z),(q[0]-1.1,y,z),q]
                wire(signal,a,['panel+','panel-','lower-','midpoint','upper+'][i],path,.20,[1,4,4,2,1][i])
                if i==3:wire('JUMPER','midpoint','upper-',[q,(19,-35,-1.8),(19,-43,-1.8),(22,-45,-2.08)],.20,2)
        # Report the full mechanical envelope plus mounting positions.
        boxes=[q[2] for q in scene.items]
        size=[round(max(getattr(v,a+'max') for v in boxes)-min(getattr(v,a+'min') for v in boxes),2) for a in 'xyz']
        metrics.append(dict(variant=opt,X_mm=size[0],Y_mm=size[1],Z_mm=size[2],
             center_Link_x=cx,center_Link_y=cy,carrier_bottom_z=-4.8,storage_center_x=32 if solar else '',storage_center_y=-48.8 if solar else ''))
        metrics[-1].update(collision(scene,paths))
        scene.finish()
    for data,file in [(harness,m.root/'design/harness.csv'),(metrics,m.report/'tags.csv')]:
        with file.open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=data[0]);w.writeheader();w.writerows(data)

def collision(scene,paths):
    axes='xyz'
    def clash(a,b,gap):
        return all(min(getattr(a,t+'max'),getattr(b,t+'max'))-max(getattr(a,t+'min'),getattr(b,t+'min'))+gap>=0 for t in axes)
    lines={};tests=0
    faults=[]
    for name,points,r in paths:
        es=[cq.Edge.makeLine(cq.Vector(*a),cq.Vector(*b)) for a,b in zip(points,points[1:])]
        for j,e in enumerate(es):
            bb=e.BoundingBox()
            for n,s,bounds in scene.items:
                if not clash(bb,bounds,r+.01):continue
                d=e.distance(s)-r;tests+=1
                if d< -1e-5:faults.append((name,j,n,round(d,3)))
            for (n,i),(other,bounds,rad) in lines.items():
                if {name,n}=={'MID','JUMPER'} or n==name or not clash(bb,bounds,r+rad+.02):continue
                d=e.distance(other)-r-rad;tests+=1
                if d< -1e-5:faults.append((name,j,n,i,round(d,3)))
            lines[name,j]=e,bb,r
    print(scene.name,len(paths),len(lines),tests,len(faults),faults,flush=True)
    assert not faults,faults
    return dict(paths=len(paths),segments=len(lines),clearance_tests=tests,interferences=len(faults))
