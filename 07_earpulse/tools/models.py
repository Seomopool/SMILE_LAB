"""Lightweight package envelopes for the portable KiCad library. Not vendor MCAD."""
from layout import body,fp,root
from pathlib import Path
import cadquery as cq
models=root/'hardware/models'
models.mkdir(exist_ok=True)
def block(w,h,z,x=0,y=0,dz=0,r=0):
    a=cq.Workplane('XY').box(w,h,z,centered=(True,True,False))
    if r:a=a.edges('|Z').fillet(r)
    return a.translate((x,y,dz))
def build(pkg):
    w,h,z=body[pkg]
    a=cq.Assembly(name='Package_'+pkg)
    def add(x,c):
        a.add(x,name='feature_'+str(len(a.children)),color=cq.Color(*c))
    silver=(.69,.72,.75);gold=(.87,.68,.32);black=(.105,.132,.16)
    alum=(.8,.8,.81);ceramic=(.68,.53,.34);pads=fp[pkg]
    def leads(tt=.1):
        for x,y,u,v in pads:
            add(block(u*.88,v*.8,tt,x,-y),silver)
    if pkg=='MDBT42Q':
        add(block(w,h,.62,dz=.1,r=.12),(.07,.26,.235))
        for x,y,u,v in pads:
            add(block(min(u,.75),min(v,.75),.1,x,-y),gold)
        add(block(9.45,12.18,z-.72,0,-1.56,.72,.35),silver)
        add(block(3.6,1.47,.94,-1,6.42,.72,.12),(.9,.87,.73))
        for x in (-2.58,.58):add(block(.37,1.53,.08,x,6.42,1.66),gold)
        add(block(1.32,.9,.66,2.5,6.28,.72),black)
        for i in range(4):
            add(block(.35,.47,.3,(i-1.5)*.75,4.97,.72),ceramic)
    elif pkg=='SFH2704':
        add(block(w,h,z-.10,dz=.06,r=.06),black)
        add(block(1.22,1.22,.04,0,0,z-.04),(.2,.16,.29))
        add(block(1.44,.112,.02,0,-.744,z-.04),gold)
    elif pkg in ('X3215','L3030'):
        leads(.1)
        add(block(w,h,z-.1,dz=.1,r=.12),silver if pkg=='X3215' else (.29,.30,.33))
        if pkg=='X3215':add(block(2.95,1.27,.02,dz=z,r=.14),alum)
    elif pkg in ('DCN8','DBV5','DBV6','TSSOP8','SOD123','RGT16'):
        leads(.19)
        ww={'TSSOP8':4.38,'DCN8':1.7,'SOD123':2.62,'DBV5':1.65,'DBV6':1.65}.get(pkg,3.0)
        add(block(ww,h-.09,z-.20,dz=.19,r=.13),black)
        if pkg=='SOD123':
            add(block(.36,1.58,.01,-.93,0,z-.01),alum)
        else:
            add(cq.Workplane('XY').circle(.145).extrude(.01).translate((-ww*.32,h*.32,z-.01)),silver)
    else:
        d=w*.17
        add(block(w-2*d,h*.94,z-.09,dz=.045),ceramic if pkg in ('0402','1206') else black)
        for t in (-1,1):add(block(d,h,z,t*(w-d)/2),silver)
    a.export(str(models/(pkg+'.step')))
if __name__=='__main__':
    for pkg in body:build(pkg)
