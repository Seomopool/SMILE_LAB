"""Parametric review geometry. mm. CAD +Y is UP, +Z faces the target.
The optical PCB top surface is Z=0. Through-hole posts project backwards.
Vendor parts in assembly STEP files are clearance envelopes. No printed thread.
"""
import cadquery as cq, trimesh
from boards import *
from model import *
from itertools import product
from cadquery import exporters,importers
root=BASE/'mechanical';printable=root/'print';review=root/'assemblies'
for d in (printable,review):d.mkdir(parents=True,exist_ok=True)
gap=11.05
dieZ={'S16':.45,'S24':.45,'P16':1.35,'V24':.50}
limitZ={'S16':.85,'S24':.85,'P16':2.65,'V24':.95}
holes=[(x,y) for x in (-11.,11.) for y in (-11.,11.)]
parts=[];axes=[];fit=[];stacks=[]
def box(w,h,t,z=0.,x=0.,y=0.):
    return cq.Workplane('XY').box(float(w),float(h),float(t),centered=(True,True,False)).translate((float(x),float(y),float(z)))
def cyl(d,h,z=0.,x=0.,y=0.):
    return cq.Workplane('XY').circle(d/2).extrude(h).translate((x,y,z))
def section(x,y,z,w,h):
    return cq.Workplane('XY',origin=(float(x),float(y),float(z))).rect(float(w),float(h)).val()
def taper(a,b):return cq.Workplane('XY').newObject([cq.Solid.makeLoft([section(*a),section(*b)],ruled=True)])
def cutter(a,b,lower=.05,upper=.05):
    x=np.array(a);y=np.array(b);v=(y-x)/(y[2]-x[2]);return taper(x-lower*v,y+upper*v)
def convert(s,name,notes):
    a=s.val();assert a.isValid() and len(s.solids().vals())==1
    sp=printable/(name+'.step');st=printable/(name+'.stl')
    exporters.export(s,str(sp));exporters.export(s,str(st),tolerance=.012,angularTolerance=.13)
    v=a.Volume();b=a.BoundingBox();y=importers.importStep(str(sp)).val()
    assert y.isValid() and abs(v-y.Volume())<.001
    mesh=trimesh.load_mesh(str(st))
    assert mesh.is_volume and mesh.is_watertight and mesh.is_winding_consistent and mesh.body_count==1
    assert abs(v-mesh.volume)<.004*v
    parts.append(dict(id=name,width_mm=round(mesh.extents[0],4),height_mm=round(mesh.extents[1],4),depth_mm=round(mesh.extents[2],4),net_cm3=v/1000,mesh_cm3=mesh.volume/1000,faces=len(mesh.faces),watertight=int(mesh.is_watertight),valid_STEP=int(y.isValid()),print_cost_model_USD=.4*v/1000+1,notes=notes))
    print('valid',name,round(v/1000,3),'cm3',flush=True)
def pocket(name):
    return dict(A=(10.4,10.2),H=(10.4,10.2),C=(13.4,19.9),E=(16.3,16.3))[name]
def cap(name):
    hd,opt,p,_=designs[name];depth,ax,ay,dx,dy=p;lower=1.08
    z0=dieZ[hd];z2=z0+depth
    # M2 nut loading slots. Insert from the outside before fitting to the head.
    shell=box(27.2,29.6 if name=='C' else 27.2,z2).edges('|Z').fillet(1.2)
    for x,y in holes:
        slot=box(5.35,4.26,1.95,1.4,math.copysign(11.18,x),y)
        bore=cyl(2.32,5.25,-.1,x,y)
        shell=shell.cut(slot).cut(bore)
    if opt=='fan':
        shell=shell.cut(box(*pocket(name),lower+.2,-.2))
        coords,xy=grid(hd);r={'A':1.90,'H':1.82,'C':2.07}[name]
        # Check both interpolation endpoints. Clearances vary linearly across a loft.
        x0=xy+coords*[dx,dy]*(lower-z0);x1=xy+coords*[dx,dy]*depth
        for z,allpts,size in [(lower,x0,(r,r)),(z2,x1,(ax,ay))]:
            wx,wy=np.diff(np.unique(allpts[:,0])).min()-size[0],np.diff(np.unique(allpts[:,1])).min()-size[1]
            assert min(wx,wy)>.47,(name,wx,wy)
            rad=np.max(np.abs(allpts),0)+np.array(size)*.5
            assert rad[0]<13 and rad[1]<(14.25 if name=='C' else 13)
        for j,(a,b) in enumerate(zip(x0,x1)):
            shell=shell.cut(cutter([a[0],-a[1],lower,r,r],[b[0],-b[1],z2,ax,ay]))
            d=(lower-z0)/depth
            room=(r-((1-d)*1.23+d*max(ax,ay)))/2
            axes.append(dict(code=name,channel=j+1,x_root_mm=a[0],y_root_mm=a[1],z_root_mm=lower,root_mm=r,x_exit_mm=b[0],y_exit_mm=b[1],z_exit_mm=z2,exit_w_mm=ax,exit_h_mm=ay,extra_each_side_mm=room))
            assert room>.22
        # The M2 recess and slots must be isolated from the nearest optical channel.
        for z,l in [(3.35,8.505),(5.15,9.84)]:
            ratio=(z-lower)/(z2-lower)
            nearest=x0[:,0].max()*(1-ratio)+x1[:,0].max()*ratio+(r*(1-ratio)+ax*ratio)/2
            assert l-nearest>.6
    else:
        # Clear the OSI package, then a tapered cavity towards the common square aperture.
        zstep=3.1
        shell=shell.cut(box(*pocket(name),zstep+.15,-.15))
        shell=shell.cut(cutter([0,0,zstep,*pocket(name)],[0,0,z2,ax,ay],.03,.03))
        axes.append(dict(code=name,channel=0,x_root_mm=0,y_root_mm=0,z_root_mm=zstep,root_mm=pocket(name)[0],x_exit_mm=0,y_exit_mm=0,z_exit_mm=z2,exit_w_mm=ax,exit_h_mm=ay,extra_each_side_mm=''))
    return shell
def shim(h):
    obj=box(26.8,21.4,h).edges('|Z').fillet(1.65)
    obj=obj.cut(box(16.3,16.3,h+.2,-.1))
    for x in [-11,11]:obj=obj.cut(cyl(2.1,h+.2,-.1,x,0))
    return obj
def gauge(hd):
    w,h={'S16':(9.65,8.9),'S24':(12.65,18.9),'P16':(14.7,14.7),'V24':(10.15,9.75)}[hd]
    z=limitZ[hd]
    return box(w,h,z)
def race(p):return cq.Workplane('XY').newObject([cq.Compound.makeCompound([a.val() for a in p])])
def pcb(b,front=0):
    panel=box(b.w,b.h,1.6,front-1.6)
    for x,y,d,r in b.holes:panel=panel.cut(cyl(d,2.,front-1.8,x,-y))
    # Include drilled connector patterns in the mechanical board model.
    thr=[cyl(p.drill,2.,front-1.8,p.x,-p.y) for c in b.components for p in c.actual() if p.drill]
    if thr:panel=panel.cut(race(thr))
    return panel
def draw_head(hd):
    b=head(hd);items=[]
    if hd=='P16':
        items=[box(14.224,14.224,2.38)]
    elif hd=='V24':
        items=[box(2.,1.25,.79,0,c.x,-c.y) for c in b.components if c.ref.startswith('D')]
    else:items=[box(2.,1.8,.69,0,c.x,-c.y) for c in b.components if c.ref.startswith('D')]
    return race(items)
def plug(b,top,z):
    return race([box(2.54,len(c.pads)*2.54,8.51 if top else 2.54,z,c.x,-c.y) for c in b.components if c.ref in ['J1','J2']])
def tag(a,shape,title,color):
    a.add(shape,name=title,color=cq.Color(*color))
def interfere(a,b):
    # Sum solid intersection volumes, rather than assuming an intersection returned one solid.
    return sum(s.Volume() for s in a.intersect(b).solids().vals())
green=(.04,.25,.2);slate=(.12,.16,.20);copper=(.79,.49,.15);cream=(.87,.88,.79);blue=(.1,.48,.64);dark=(.2,.22,.22)
def nut(x,y,z):
    # DIN 934 nominal 4 AF x 1.6. Flat sides parallel to X for the retaining slot.
    return cq.Workplane('XY').polygon(6,8/math.sqrt(3)).extrude(1.6).translate((x,y,z)).cut(cyl(2.02,1.8,z-.1,x,y))
def screw(x,y,z,length,shaft=2.,head=3.8,height=2.):
    return cyl(head,height,z-height,x,y).union(cyl(shaft,length,z,x,y))
def verify_mount(a,other):
    for b in other:
        assert interfere(a,b)<1e-6,'fastener interference'
def build():
    posts=cyl(4.1,gap).cut(cyl(2.25,gap+.2,-.1));convert(posts,'stack_tube_11p05','Five per stack. Adjust to measured mated length.')
    zc=-gap-1.6
    bb=main();core=pcb(bb,zc)
    sockets=plug(bb,True,zc)
    passive=[]
    for c in bb.components:
        if c.dnp or c.ref in ['J1','J2']:continue
        if c.ref.startswith('J'):w,h,t=2.54,2.54*len(c.pads),8.38
        elif c.fp=='DCK5':w,h,t=1.3,2.1,1.1
        elif c.fp=='0805':w,h,t=2.,1.25,1.4
        else:w,h,t=1.6,.8,.92
        passive.append(box(w,h,t,zc,c.x,-c.y))
    mparts=race(passive)
    supports=race([posts.translate((x,-y,zc)) for x,y,dd,u in bb.holes[:5]])
    assert interfere(supports,sockets)<1e-6
    assert interfere(mparts,sockets)<1e-6 and interfere(mparts,supports)<1e-6
    # The longer fifth screw sits at the +Y edge, projecting before the pins engage.
    tie=race([screw(x,-y,zc-1.6,18 if x else 22) for x,y,d,r in bb.holes[:5]])
    topnuts=race([nut(x,-y,0) for x,y,d,r in bb.holes[:5]])
    verify_mount(tie,[supports,sockets,mparts,core,topnuts])
    maskscrews=race([screw(x,y,-1.6,6) for x,y in holes])
    captive=race([nut(x,y,1.4) for x,y in holes])
    verify_mount(maskscrews,[captive,supports,sockets,mparts,tie])
    heights=[1.,2.,3.2]
    for h in heights:convert(shim(h),'CLA024_shim_'+str(h).replace('.','p'),'Flat unthreaded spacer. Measure holder base and pitch first.')
    masks={}
    boards={};dets={}
    for hd in heads:
        boards[hd]=pcb(head(hd));dets[hd]=draw_head(hd)
        convert(gauge(hd),'dummy_'+hd,'Solid envelope only. Center over board before dry fit.')
    for name in ['A','C','E','H']:
        masks[name]=cap(name)
        convert(masks[name],'cap_'+name,'Four lateral M2 nut slots. Dark opaque resin.')
    masks['I']=masks['H']  # identical physical mask, different capacitor
    for name,(hd,opt,p,cm) in designs.items():
        a=cq.Assembly(name='NE2_'+name)
        tag(a,core,'CORE24',green);tag(a,sockets,'socket_bodies',slate)
        tag(a,mparts,'core_bodies_nominal',dark);tag(a,supports,'five_spacers',cream)
        tag(a,boards[hd],hd,green);tag(a,dets[hd],'detectors',copper)
        contacts=plug(head(hd),False,-1.6-2.54)
        assert interfere(contacts,supports)<1e-6
        tag(a,contacts,'headers',slate)
        tag(a,tie,'M2_stack_screws',cream);tag(a,topnuts,'M2_stack_nuts',cream)
        verify_mount(tie,[boards[hd],contacts]);verify_mount(topnuts,[dets[hd]])
        front_z=0.
        if name in masks:
            sh=masks[name]
            tag(a,sh,'removable_mask',blue);front_z=dieZ[hd]+p[0]
            tag(a,maskscrews,'M2x6',cream);tag(a,captive,'M2_trapped_nuts',copper)
            verify_mount(maskscrews,[sh,boards[hd],contacts]);verify_mount(sh,[captive,topnuts,tie])
            g=interfere(sh,gauge(hd));v=interfere(sh,dets[hd]);assert g+v<1e-6
            fit.append(dict(code=name,shim_mm='',rear_z_mm='',mechanical_min_z=limitZ[hd],window_gap_mm='',engagement_mm='',thread_for_ring_mm='',interference_mm3=g+v,passes_surrogate=1))
        else:
            shimH=3.2 if hd=='P16' else 1.
            st=shim(shimH);assert interfere(st,gauge(hd))<1e-6
            tag(a,st,'shim',dark)
            # Clearance envelopes, not supplier geometry. No threads represented.
            flange=box(26.4,22.,2.,shimH).cut(cyl(12.2,2.2,shimH-.1))
            for x in [-11,11]:flange=flange.cut(cyl(1.7,2.2,shimH-.1,x,0))
            holder=flange.union(cyl(16.,10.,shimH+2.)).cut(cyl(12.2,12.2,shimH-.1))
            tag(a,holder,'holder_ENVELOPE',blue)
            hl=8 if hd=='P16' else 6
            lensscrews=race([screw(x,0,-1.6,hl,1.7,3.5,1.5) for x in [-11,11]])
            verify_mount(lensscrews,[st,boards[hd],gauge(hd),sockets,contacts])
            tag(a,lensscrews,'M1p7_LENGTH_TBC',cream)
            ring=cyl(15.8,2.,shimH+12).cut(cyl(12.1,2.2,shimH+11.9));tag(a,ring,'lock_ring_ENVELOPE',copper)
            for spacer in heights:
                st=shim(spacer);base_hit=interfere(st,gauge(hd))
                # If a flat base at this level spans the sensor it must clear the envelope.
                for rear in np.arange(.5,14.01,.25):
                    gapz=rear-limitZ[hd];engage=max(0,min(4,12+spacer-rear))
                    # Assume 12 mm usable external thread, with a 2 mm lock ring.
                    allowed=rear+12-(12+spacer)
                    barrel=cyl(12.,12.,rear)
                    hit=base_hit+interfere(barrel,gauge(hd))
                    fit.append(dict(code=name,shim_mm=spacer,rear_z_mm=rear,mechanical_min_z=limitZ[hd],window_gap_mm=gapz,engagement_mm=engage,thread_for_ring_mm=allowed,interference_mm3=hit,passes_surrogate=int(hit<.00001 and gapz>=.4 and spacer>=limitZ[hd] and engage>=3 and allowed>=2.5)))
            sample=shimH+4
            barrel=cyl(12.,12.,sample);barrel=barrel.union(cyl(17.,5.,sample+12))
            verify_mount(barrel,[lensscrews,holder]);verify_mount(holder,[gauge(hd),topnuts,tie])
            assert interfere(barrel,gauge(hd))<1e-6 and interfere(barrel,ring)<1e-6
            tag(a,barrel,'lens_PLACEHOLDER',slate)
            front_z=sample+17
        apath=review/(name+'_'+hd+'.step')
        a.export(str(apath))
        imp=importers.importStep(str(apath));assert all(b.isValid() for b in imp.vals())
        stacks.append(dict(code=name,PCB=hd,head_width_mm=46,head_height_mm=48,front_Z_mm=front_z,front_with_key_mm=max(7.75,front_z),head_depth_including_pins_mm=front_z+1.6+8.38,stack_width_mm=92,stack_height_mm=84,stack_depth_through_PCB_mm=front_z+2*1.6+gap,stack_depth_with_2mm_tail_allowance_mm=max(7.75,front_z)+2*1.6+gap+2,depth_is_placeholder=int(name not in masks),step_bodies=len(imp.solids().vals())))
        print('assembly',name,len(imp.solids().vals()),flush=True)
    # Separate verification tools, not part of the battery-free stack.
    for b in [dummy(),adapter()]:
        a=cq.Assembly(name=b.name)
        tag(a,pcb(b),b.name+'_PCB',green)
        for c in b.components:
            if c.dnp:continue
            if c.ref.startswith('J'):
                t=8.38;w=2.54;h=2.54*len(c.pads);z=-1.6-t if c.side=='B' else 0
            elif c.fp=='PW24':w,h,t,z=4.4,7.8,1.2,0.
            elif c.fp=='0805':w,h,t,z=2.,1.25,.75,0.
            else:w,h,t,z=1.6,.8,.75,0.
            tag(a,box(w,h,t,z,c.x,-c.y),c.ref,slate)
        apath=review/(b.name+'.step');a.export(str(apath))
        assert all(s.isValid() for s in importers.importStep(str(apath)).vals())
    for title,rr in [('mechanical_parts',parts),('channels',axes),('focus_clearance',fit),('envelope',stacks)]:save(title,rr)
if __name__=='__main__':build()

