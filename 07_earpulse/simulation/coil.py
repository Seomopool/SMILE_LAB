"""Geometric estimates only. Pass assembled inductance (uH), existing trim (pF)
and observed peak (MHz) to estimate a new trim with the same fixture and tag.
"""
from pathlib import Path
import math,csv,json,sys
root=Path(__file__).resolve().parents[1];dest=root/'validation/rf'
dest.mkdir(exist_ok=True,parents=True)
d=json.loads((root/'design/Loop.routes.json').read_text())
traces=d['wires'];assert all(t[-1]==.25 for t in traces)
top=[t for t in traces if not t[1]]
nf=sum(1 for _,_,x,y,X,Y,_ in top if y<Y and x==X);assert nf==9
out=max(t[2] for t in top)-min(t[2] for t in top)+.25
inner=out-2*(nf*.25+(nf-1)*.20)
assert abs(out-24.75)<1e-6 and abs(inner-17.05)<1e-6
length=sum(math.hypot(X-x,Y-y) for _,_,x,y,X,Y,_ in traces)
mu=math.pi*4e-7
rho=(out-inner)/(out+inner);avg=(out+inner)/2000
L=mu*nf**2*avg*1.27/2*(math.log(2.07/rho)+.18*rho+.13*rho*rho)
# Second estimate from the actual F.Cu path. Parallel segment integrals of
# 1/r with effective strip self-distance. Ignores terminal stubs, vias, return, eddy currents.
segments=[]
for _,_,x,y,X,Y,_ in top:
    if x==X:segments.append([1,y,Y,x])
    if y==Y:segments.append([0,x,X,y])
def partial(g):
    terms=0
    for i,(k,a,b,x) in enumerate(segments):
        for j,(l,c,d,y) in enumerate(segments):
            if k!=l:continue
            gap=abs(x-y) if i!=j else g
            def F(s):return s*math.asinh(s/gap)-math.hypot(s,gap)
            terms+=F(b-c)-F(a-c)-F(b-d)+F(a-d)
    return terms*1e-10
freq=13.56e6
def C(uh,mhz=13.56):return 1e12/((2*math.pi*mhz*1e6)**2*uh*1e-6)
def F(uh,pf):return 1e-6/(2*math.pi*math.sqrt(uh*1e-6*pf*1e-12))
facts={'turns':nf,'outer_mm':out,'inner_mm':inner,'trace_length_mm':round(length,4),
       'Rdc_35um_copper_excl_vias_ohm':1.724e-8*length*.001/(.00025*35e-6),
       'Mohan_uH':L*1e6,'strip_approx_uH':partial(.2235*(.25+.035))*1e6,
       'C_total_pF':C(L*1e6),'C_extra_beyond_IC_pF':C(L*1e6)-28.5,
       'C_stray_for_6p8_pF':C(L*1e6)-28.5-6.8}
assert 3<L*1e6<3.7 and abs(facts['strip_approx_uH']/facts['Mohan_uH']-1)<.2
(dest/'coil.json').write_text(json.dumps(facts,indent=2)+'\n');print(facts)
with (dest/'trim.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['L_uH','IC_pF','stray_pF','trim_required_pF','peak_with_6p8_MHz'])
    for uh in [2.9,3.1,L*1e6,3.5,3.7]:
        for tag in [26.5,28.5,30.5]:
            for stray in [2,4,6,8,10]:
                w.writerow([round(v,4) for v in (uh,tag,stray,C(uh)-tag-stray,F(uh,tag+stray+6.8))])
if len(sys.argv)>1:
    uh,old,peak=map(float,sys.argv[1:])
    assert uh>0 and old>=0 and peak>0
    new=old+C(uh)-C(uh,peak)
    print('Proposed total external pF',round(new,2) if new>=0 else 'negative, reduce L or parasitic C')
