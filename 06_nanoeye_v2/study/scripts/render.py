"""Blender 4.2 background render of design coordinates and CAD. No UI, network, or plug-ins.
Run from the study root with --factory-startup --background --python scripts/render.py -- MESH_DIR H C ...
Optional token selects S16, P16, V24, S24, TEST24, CORE24, READ24, A...I, exploded or preview.
Models simplify packages, plating, fasteners, lens and assembly. Render is for identification only.
"""
import os,sys,math,json
from pathlib import Path
import bpy,bmesh
from mathutils import Vector
base=Path(__file__).resolve().parents[1];args=sys.argv[sys.argv.index('--')+1:];md=Path(args[0])
heads={'A':'S16','B':'S16','C':'S24','D':'V24','E':'P16','F':'P16','G':'P16','H':'S16','I':'S16'}
steel='steel';black='ink';gold='gold'
palette={'board':(.008,.124,.108,.21,.29),'head':(.011,.166,.157,.22,.30),'traces':(.025,.19,.154,.24,.31),'coretrace':(.023,.143,.115,.20,.29),'steel':(.44,.50,.53,.79,.24),'gold':(.88,.52,.167,.85,.23),'solder':(.44,.45,.49,.70,.35),'white':(.81,.89,.88,.04,.36),'ink':(.022,.029,.040,.04,.40),'aperture':(.0015,.003,.005,.005,.73),'mask':(.028,.045,.062,.02,.59),'glass':(.021,.106,.154,.62,.095),'blue':(.022,.065,.163,.42,.24),'cera':(.438,.265,.131,.18,.25),'die':(.023,.046,.065,.63,.14),'frame':(.014,.032,.040,.48,.24)}
def mat(n):
    if n in bpy.data.materials:return bpy.data.materials[n]
    r,g,b,m,rough=palette[n]
    obj=bpy.data.materials.new(n);obj.use_nodes=True;bs=obj.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=(r,g,b,1);bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=m
    return obj
def compo(name,mesh,material=None,bevel=0):
    o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o)
    if material:o.data.materials.append(mat(material))
    if bevel:
        b=o.modifiers.new('edge','BEVEL');b.width=bevel;b.segments=2;b.harden_normals=True
    return o
def stl(path,m,z,bevel=.01):
    bpy.ops.wm.stl_import(filepath=str(path))
    ob=bpy.context.selected_objects[0]
    ob.data.materials.append(mat(m));ob.location.z=z
    if bevel:
        b=ob.modifiers.new('edge','BEVEL');b.width=bevel;b.segments=2;b.harden_normals=True
    bpy.ops.object.select_all(action='DESELECT')
def store(m,r):
    return collections.setdefault((m,r),([],[]))
def shape(m,v,f,r=0):
    verts,faces=store(m,r);off=len(verts);verts.extend(v);faces.extend([tuple(off+i for i in a) for a in f])
def box(m,x,y,z,w,h,d,r=.02,rot=0):
    # z is bottom surface
    c=math.cos(rot);s=math.sin(rot)
    v=[(x+i*c-j*s,y+j*c+i*s,z+k) for k in (0,d) for i,j in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]]
    shape(m,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],r)
def cylinder(m,x,y,z,r,d,n=24,bevel=.005,a=0):
    pts=[(x+r*math.cos(i*math.tau/n+a),y+r*math.sin(i*math.tau/n+a),h) for h in (z,z+d) for i in range(n)]
    f=[tuple(range(n-1,-1,-1)),tuple(range(n,n*2))]
    f+=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    shape(m,pts,f,bevel)
def text(x,y,z,s,sz=1,m='white'):
    f=bpy.data.curves.new('silk','FONT');f.body=s;f.align_x='CENTER';f.align_y='CENTER';f.size=sz*1.27;f.resolution_u=3;f.extrude=.002
    ob=compo('silk',f,m);ob.location=(x,y,z+.039)
def finish():
    for (m,r),(v,f) in collections.items():
        obj=bpy.data.meshes.new(m);obj.from_pydata(v,[],f);obj.update();compo(m,obj,m,r)
def label(n,z):
    t=lambda x,y,s,h=.88:text(x,-y,z,s,h)
    if n in heads.values():
        t(0,20.7,'NE2    '+n+'    R12',1.2);t(-7,-16.1,'1   TOP');t(0,-17.6,'KEY',.74)
        for x in [-13.2,13.2]:t(x,-16.51,'1')
        t(0,16.6,('LCC   FIT CHECK' if n=='P16' else 'K   RIGHT' if n=='V24' else 'K   TOP'))
    if n=='CORE24':
        t(0,27,'NE2    CORE24    R12',1.3);t(-13,-37.27,'1V2');t(-13,-34.73,'GND');t(13,-37.27,'VTH');t(13,-34.73,'GND')
        t(0,-28,'IAF   R1-R24 DNP');t(0,-24,'TOP   /   KEY');t(-42,-21,'PULSE',.78);t(42,-21,'PULSE',.78)
        for side in [-1,1]:
            for i in range(12):t(44.7*side,(i-5.5)*2.54,str(i//2*4+i%2+1+(side==1)*2),.82)
    if n=='TEST24':t(0,-17.65,'NE2   TEST24   R12');t(4,17.93,'INJ');t(4,20.47,'GND')
    if n=='READ24':
        t(0,27,'NE2    READ24    R12',1.1)
        for a,k in [(-1,'1V2'),(1,'3V3')]:
            t(a*15,-26.27,k);t(a*15,-23.73,'GND');t(a*24,22.1,'FROM CORE' if a<0 else 'TO GIGA')
    for ref,(x,y) in json.loads((md/(n+'.json')).read_text()).items():t(x,y,ref,.71)
def board(n,z,lim=24):
    folder=base/'electronics'/n;b=json.loads((folder/'board.json').read_text())
    stl(md/(n+'.stl'),'head' if n in heads.values() or n=='TEST24' else 'board',z,.05)
    label(n,z)
    for net,l,x,y,*end in json.loads((folder/'copper.json').read_text()):
        if l==0:
            a,b2=end
            box('coretrace' if n=='CORE24' else 'traces',(x+a)/2,(-y-b2)/2,z-.003,math.hypot(a-x,b2-y)+.01,.16,.015,0,math.atan2(y-b2,a-x))
        elif l==-1:
            cylinder('traces',x,-y,z,.26,.018,12,0);cylinder('aperture',x,-y,z+.019,.13,.005,12,0)
    for c in b['components']:
        ref=c['ref'];x,y=c['x'],-c['y'];fp=c['fp'];k=c['part'];idx=int(ref[1:]);side=c['side'];back=side=='B'
        installed=not c['dnp'] and not(n=='CORE24' and ref[0]!='J' and (idx<300 or idx>400) and idx%100>lim)
        for pad in c['pads']:
            px=x+pad['x'];py=y-pad['y'];w,h=pad['w'],pad['h']
            material='solder' if installed else gold
            if pad['shape']=='circle':cylinder(material,px,py,z,w*.5,.046,18,.003)
            else:box(material,px,py,z,w,h,.044,.009)
            if ref[0]=='J':
                socket=k.startswith('SOCKET')
                if back:
                    box(gold,px,py,z-1.6-8.38,.635,.635,1.6+8.38+.94,.048)
                elif socket:
                    box(gold,px,py,z-3.1,.63,.63,3.22,.03)
                    box('aperture',px,py,z+8.51,1.24,1.24,.025,.005)
                else:box(gold,px,py,z-2.54,.635,.635,10.92,.035)
            if fp in ('DCK5','PW24'):
                dd=.3 if fp=='PW24' else .27
                span=1.23 if fp=='PW24' else .71
                box(steel,px+math.copysign(.14,x-px),py,z+.05,span,dd,.2,.045)
                box(steel,px+math.copysign(span*.36,x-px),py,z+.17,.17,dd,.38,.025)
        if not installed:continue
        if ref[0]=='J':
            socket=k.startswith('SOCKET')
            if socket:box(black,x,y,z+.04,2.54,2.54*len(c['pads']),8.47,.12)
            else:
                for p in c['pads']:
                    box(black,x,y-p['y'],z-1.6-2.54 if back else z+.06,2.54,2.54,2.54,.16)
        if fp in ('0603','0805'):
            w,h,d=(1.6,.8,.65) if fp=='0603' else (2.,1.25,1.2 if k=='10u' else .51)
            if ref.startswith('R'):d=.43
            box('cera' if ref[0]=='C' else black,x,y,z+.05,w-.12,h-.03,d,.07)
            for sign in (-1,1):box(steel,x+sign*(w/2-.15),y,z+.05,.32,h,d+.02,.04)
        if fp in ('DCK5','PW24'):
            w,h,d=(1.3,2.1,.88) if fp=='DCK5' else (4.4,7.8,1.)
            box(black,x,y,z+.17,w,h,d,.074)
            cylinder('solder',x-w*.31,y+h*.3,z+.17+d,.12,.006)
        if fp=='SFH2704':
            box('ink',x,y,z+.065,2,1.8,.59,.043)
            box('die',x-.155,y,z+.66,1.23,1.23,.024,.01)
            box(gold,x,y+.78,z+.662,1.9,.12,.025,.01)
        if fp=='VEMD4010':
            box('ink',x,y,z+.052,2,1.25,.69,.052)
            box('die',x+.3,y,z+.745,.65,.65,.03,.009)
            box('steel',x+.85,y,z+.745,.10,1.,.01,0)
        if fp=='LCC48_REVIEW':
            box('white',x,y,z+.08,14.224,14.224,1.75,.24);box('frame',x,y,z+1.83,11.,11.,.38,.2)
            box('glass',x,y,z+2.21,8.4,8.4,.08,.023)
            for i in range(16):box('die',x+(i%4-1.5)*1.55,y+(i//4-1.5)*1.55,z+2.3,1.40,1.40,.06,.02)
            for p in c['pads']:
                a,b2=p['x'],p['y']
                box(gold,x+a,y-b2,z+.09,.51,.51,1.75,.06)
            cylinder('ink',x-6.38,y-.508,z+1.84,.25,.02)
def system(code,explode=False):
    hd=heads[code];board('CORE24',-12.65,16 if hd.endswith('16') else 24)
    z=18 if explode else 0
    board(hd,z)
    for x,y in [(-19.5,-20.5),(-19.5,20.5),(19.5,-20.5),(19.5,20.5),(0,20.5)]:
        cylinder('white',x,y,-12.65,2.05,11.05)
        cylinder(steel,x,y,-16.25,1.9,2.)
        cylinder(steel,x,y,-14.25,1.,22 if not x else 18)
        cylinder(steel,x,y,z,2.31,1.6,6,.09)
        if explode:cylinder('aperture',x,y,z+1.6,1,.01)
    v=z+21 if explode else z
    if code in 'ACEHI':
        stl(base/'mechanical'/'print'/('cap_'+('H' if code=='I' else code)+'.stl'),'mask',v,.03)
        for x in [-11.,11.]:
            for y in [-11.,11.]:
                cylinder(steel,x,y,v+1.4,2.31,1.6,6,.07)
                cylinder(steel,x,y,z-3.6,1.9,2.)
    else:
        h=3.2 if hd=='P16' else 1.
        stl(base/'mechanical'/'print'/('CLA024_shim_'+str(h).replace('.','p')+'.stl'),'mask',v,.04)
        # Placeholder only, no dimensional claims for glass or barrel.
        box(black,0,0,v+h,26.4,22,2.,.68)
        cylinder(black,0,0,v+h+2.,8.,10.,72,.25)
        cylinder('frame',0,0,v+h+12.,7.72,2.,72,.08)
        cylinder('ink',0,0,v+h+14.,6.,2.,72)
        cylinder('frame',0,0,v+h+16.,8.5,5.,84,.14)
        for i in range(48):
            a=i*math.tau/48
            box(black,8.47*math.cos(a),8.47*math.sin(a),v+h+16.55,.27,.33,3.8,.045,a)
        cylinder('ink',0,0,v+h+21.,7.56,.11,72)
        cylinder('aperture',0,0,v+h+21.1,6.18,.055,72)
        cylinder('glass',0,0,v+h+21.17,5.19,.061,72,.018)
def aim(o,t=(0,0,0)):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
def light(x,y,z,p,s,color):
    ob=bpy.data.lights.new('soft','AREA');ob.shape='DISK';ob.energy=p;ob.size=s;ob.color=color
    key=bpy.data.objects.new('key',ob);bpy.context.collection.objects.link(key);key.location=(x,y,z);aim(key)
def render(target):
    global collections
    bpy.ops.wm.read_factory_settings(use_empty=True);collections={}
    preview=target=='preview';exp=target=='exploded';key='H' if preview or exp else target
    if key in heads:system(key,exp)
    else:board(key,0)
    finish()
    scene=bpy.context.scene;scene.world=bpy.data.worlds.new('softbox');scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.79,.89,1,1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value=.48
    light(-86,-90,120,305000,108,(1,.94,.87));light(77,61,90,198000,85,(.91,.96,1));light(20,104,31,73500,64,(1,.93,.8))
    scene.render.engine='CYCLES';scene.cycles.samples=4 if preview else 14;scene.cycles.use_denoising=True
    scene.render.film_transparent=True;scene.cycles.max_bounces=5;scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
    scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
    scene.render.resolution_x=scene.render.resolution_y=(520 if preview else 1420 if exp else 990)
    scene.render.resolution_percentage=100;scene.render.threads_mode='FIXED';scene.render.threads=5
    data=bpy.data.cameras.new('orthographic');data.type='ORTHO';camera=bpy.data.objects.new('camera',data)
    bpy.context.collection.objects.link(camera);scene.camera=camera
    scale=129 if key in heads or key=='CORE24' else 94 if key=='READ24' else 67
    data.ortho_scale=scale;data.clip_end=1200
    camera.location=(110,-162,117) if exp else (68,-158,245) if key in heads else (36,-103,268)
    aim(camera,(0,0,7 if exp else -6 if key in heads else 1))
    scene.render.filepath=str((md if preview else base/'figures')/(target+'.png'))
    bpy.ops.render.render(write_still=True)
for task in args[1:]:render(task)
