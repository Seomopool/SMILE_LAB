"""Render mechanical/fixture.py scene geometry in Blender 4.2, CPU only.
blender -b --factory-startup -t 4 -P mechanical/render.py -- path/to/render-work-directory
"""
import bpy,sys,json,math
from mathutils import Vector
from pathlib import Path
args=sys.argv[sys.argv.index('--')+1:];folder=Path(args[0])
data=json.loads((folder/'assemblies.json').read_text())
out=Path(__file__).resolve().parents[1]/'docs/mechanical';out.mkdir(exist_ok=True,parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=16;s.cycles.use_denoising=True
s.cycles.max_bounces=5
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
s.render.film_transparent=True;s.render.resolution_percentage=100
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Studio');s.world.use_nodes=True
s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.61,.69,.82,1.)
s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.64
camd=bpy.data.cameras.new('Ortho');cam=bpy.data.objects.new('Ortho',camd)
s.collection.objects.link(cam);camd.type='ORTHO';s.camera=cam
def aim(obj,t):obj.rotation_euler=(Vector(t)-obj.location).to_track_quat('-Z','Y').to_euler()
for i,(co,w,p,col) in enumerate([((52,32,98),65,160000,(1,.98,.92)),((-48,44,50),55,73000,(.75,.9,1)),((5,-90,65),75,145000,(1,1,1))]):
    a=bpy.data.lights.new('Area'+str(i),'AREA');a.energy=p;a.shape='DISK';a.size=w;a.color=col
    lamp=bpy.data.objects.new(a.name,a);s.collection.objects.link(lamp);lamp.location=co;aim(lamp,(6,-8,0))
mats={}
def material(c):
    if c in mats:return mats[c]
    m=bpy.data.materials.new(c);m.use_nodes=True
    bs=m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=(*[(int(c[j:j+2],16)/255)**2.2 for j in (0,2,4)],1.)
    bs.inputs['Metallic'].default_value=.6 if c in ('B5BCC1','E1AF51','CD733A') else .045
    bs.inputs['Roughness'].default_value=.28 if c in ('554F65','372943') else .4
    mats[c]=m;return m
def scene(kind):
    for o in list(s.objects):
        if o.type=='MESH':bpy.data.objects.remove(o,do_unlink=True)
    index={}
    for file,c,g in data[kind]:
        bpy.ops.wm.stl_import(filepath=str(folder/file))
        o=bpy.context.active_object;o.data.materials.append(material(c))
        # Small edge highlights are for illustration only. STL dimensions remain unchanged.
        b=o.modifiers.new('Edge finish','BEVEL');b.width=.07 if min(o.dimensions)>.5 else .016;b.segments=3;b.harden_normals=True
        o.modifiers.new('Face weighted normals','WEIGHTED_NORMAL')
        index.setdefault(g,[]).append(o)
    return index
def render(name,center,offset,span,width,height):
    cam.location=Vector(center)+Vector(offset);aim(cam,center);camd.ortho_scale=span
    if name.startswith('tag-'):
        # Fit the full assembly in the image, in camera axes.
        bpy.context.view_layer.update()
        inv=cam.matrix_world.inverted()
        pts=[inv @ (o.matrix_world @ Vector(v)) for o in s.objects if o.type=='MESH' for v in o.bound_box]
        lo=[min(v[j] for v in pts) for j in (0,1)]
        hi=[max(v[j] for v in pts) for j in (0,1)]
        cam.location+=cam.matrix_world.to_quaternion() @ Vector(((hi[0]+lo[0])/2,(hi[1]+lo[1])/2,0))
        camd.ortho_scale=1.093*max(hi[1]-lo[1],(hi[0]-lo[0])*height/width)
    s.render.resolution_x=width;s.render.resolution_y=height;s.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
if len(args)==1 or 'clip' in args[1:]:
    items=scene('Clip_5mm')
    render('clip',(10.6,-2.7,2.35),(55,112,68),55,1440,970)
    for g,z in dict(upper=14,filter=20,R_board=6,R_lid=2,lower=-6,T_board=-13,T_lid=-17,bolts=-22,nuts=21).items():
        for o in items[g]:o.location.z+=z
    render('exploded',(10,-3,2.7),(53,106,51),82,1090,1440)
for model,name,y in [('NFC_carrier','nfc',-15),('Solar_carrier','solar',-12),('Solar_storage','storage',0)]:
    if len(args)>1 and name not in args[1:]:continue
    scene(model)
    render(name,(0,y,2),(29,-52,105),81,1050,1250)
for model,name in [('Tag_NFC','tag-nfc'),('Tag_PV','tag-pv')]:
    if len(args)>1 and name not in args[1:]:continue
    scene(model)
    center=(7,-38,1) if model=='Tag_NFC' else (12,-35,1)
    render(name,center,(18,-64,182),120,1180,1500)
