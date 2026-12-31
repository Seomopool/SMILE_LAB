"""Shared numeric lookups for the decision guide and offline selector."""
from ink import *
from model import designs,heads,settings,grid,light as ph,oscillator,power,source,vref,hyst,dead,qinj,bias
import numpy as np
from functools import lru_cache
def num(s):
    try:return float(s)
    except:return s
@lru_cache(maxsize=None)
def dat(name):
    p=BASE/('parts' if name in ['option_costs','board_costs','package_costs'] else 'checks' if name in ['layout','lengths','archives'] else 'data')/(name+'.csv')
    with p.open(encoding='utf-8-sig') as f:return [{k:num(v) for k,v in r.items()} for r in csv.DictReader(f)]
def many(file,**kwargs):return [r for r in dat(file) if all(r[k]==v for k,v in kwargs.items())]
def one(file,**kwargs):
    a=many(file,**kwargs)
    if len(a)!=1:raise KeyError(str((file,kwargs,len(a))))
    return a[0]
def score(k,t=100,decoder='timing',L='mix',d='mix',test='nominal',source='COCO'):
    return one('pose',design=k,source=source,scenario=test,window_ms=t,decoder=decoder,lux=L,distance_m=d)
def rf(k,l=500,r=.80,h=30,eff=.75):
    return one('rf_requirements',code=k,lux=l,rho=r,host_rail_uW=h,eff=eff)
def lux(k,l,r=.18,spd='LED'):
    return one('illumination',code=k,lux=l,rho=r,spd=spd)
def stress(k,t,what,model='trees'):
    return one('transfer',code=k,ms=t,test=what,classifier=model)['accuracy_pct']
def geo(k):return one('geometry',code=k)
def costs(k):return one('option_costs',code=k)
def fmt(n,places=1,unit=''):
    if isinstance(n,str):return n or '–'
    if not math.isfinite(n):return 'none'
    return f'{n:.{places}f}'+unit
def fov(k):
    g=geo(k)
    return '%d° × %d°'%(round(g['horizontal_deg']),round(g['vertical_deg']))
def acc(k,t=100,mode='timing',**kw):return score(k,t,mode,**kw)['accuracy_pct']
def cc(k):
    return {470:'470 pF',1000:'1 nF',2200:'2.2 nF'}[designs[k][3]]
def heat(v,lo,hi):
    f=max(0,min(1,(v-lo)/(hi-lo)))
    return '#'+''.join('%02x'%round(c*(1-f)+d*f) for c,d in zip((235,244,242),(3,98,96)))
def strip(d,y,s,color=teal,x=36):
    d.txt(x,y,s,9.3,'MB',color)
def item(d,x,y,w,tag,body,col=teal,sz=10.3):
    d.txt(x,y,tag,10.7,'B',col,mw=w)
    return d.para(x,y+18,w,body,sz,sz*1.45)
def cbox(d,x,y,w,h,s,key,chosen=False):
    d.box(x,y,w,h,teal if chosen else light,5)
    d.txt(x+w/2,y+h/2,s,10,'B',white if chosen else ink,'c',w-9)
    d.pdf.linkRect('',key,(x,d.h-y-h,x+w,d.h-y),relative=0,thickness=0)
def headlabel(k):
    return {'S16':'16 × SFH 2704','S24':'24 × SFH 2704','P16':'OSI PIN-4X4D','V24':'24 × VEMD4010X01'}[designs[k][0]]
def capletter(k):return 'H' if k=='I' else k
def optic(k):
    op=designs[k][1]
    return {'fan':'Fan mask '+capletter(k),'hole':'One square aperture','CIL081':'8 mm   f/2   M12','CIL060':'6 mm   f/2.8   M12'}[op]
def tag(k):
    return dict(I='Lowest modeled sensor power',H='Fast lensless readout',A='Wide lensless coverage',B='Same detector with a lens',C='Six rows without a lens',D='Compact 24-diode image plane',E='PIN array with one aperture',F='PIN array with the 6 mm lens',G='PIN array with the 8 mm lens')[k]
def kind(k):
    return dict(I='Start here',H='Fast alternative',A='Wider room',B='Optical control',C='24 spikes out',D='Vishay baseline',E='PIN control',F='Wider PIN view',G='Best point score')[k]
def window(k):return 500 if k in 'IDEFG' else 100
def cdetail(k):
    hd,op,p,c=designs[k]
    if op.startswith('CIL'):
        return ('%s-%s-M12A650   /   CLA024-LCP   /   %.1f mm trial shim'%(op,'F2.0' if op=='CIL081' else 'F2.8',3.2 if hd=='P16' else 1.))
    return ('cap_%s   /   %.2f × %.2f mm opening   /   %.2f mm active plane to exit'%(capletter(k),p[1],p[2],p[0]))
why={
'I':('The same optical head as H fires less often because each channel stores more charge. At 500 ms this preserves most of the useful spatial information and reduces the event load.','Use the longer window. With 100 ms, many dim pixels produce one or zero pulses. The nominal score drops to 53.6%.'),
'H':('A 470 pF capacitor makes time between events measurable sooner. Choose this population if a 100 ms response matters or if I loses dim corners.','The smaller capacitor magnifies reset charge injection and parasitic coupling. Check the negative trough, then test 24 simultaneous pulses on the fixture.'),
'A':('The field spans approximately 2.51 m at a 2 m range. Fit this mask if arms leave the narrow H/I view or if the wearer moves sideways.','The wider field spreads the body across fewer effective samples at long range. Compare at the same distance, then retake a flat field for this mask.'),
'B':('B changes just the optics relative to A. Use it to determine whether a focused image helps on the same detector grid, electronics and nominal capacitor.','The lens is marked end of life. Confirm image circle, flange clearance, rear travel and focus with the shim before committing.'),
'C':('Six rows retain more vertical samples and all 24 independent outputs. The 3.30 mm pitch gives room for an opaque wall between adjacent channels.','This larger mask limits comparison with compact lenses. Static current is higher for 24 lanes and the projected tag budget has little headroom.'),
'D':('This is the compact 4 × 6 Vishay route from the earlier plan. Offsetting each body by 0.30 mm and staggering row gaps keeps the active axes centered.','The small active area costs dim-light signal. Only about 0.20 mm nominal radial reserve remains before decenter, cover glass and assembly tolerance.'),
'E':('One square opening tests a conventional lensless pinhole camera using the expensive monolithic array. It separates the optical question from the custom fan masks.','The image reverses in both axes. Blur and shunt loss can dominate. Do the electrical acceptance tests before considering the array.'),
'F':('The 6 mm lens gives the PIN array a wider view and costs less than the 8 mm lens. This option addresses framing if G crops too much of the body.','The f/2.8 lens passes less light. The taller shim is a clearance trial. The small CLA019 holder is a poor fit for this package.'),
'G':('The strongest nominal point estimate uses a bright lens and tightly spaced elements. The gap versus I is smaller than the paired simulation uncertainty.','The 8 mm lens crops at short range. The published shunt figures conflict and the fitted CAD land pattern is provisional. Hold purchasing.')}
order='IHABCDEFG'

