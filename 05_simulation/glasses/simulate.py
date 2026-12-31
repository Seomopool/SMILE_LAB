"""NanoEye scene-to-spike screening model. Run with Python 3.9+."""
import csv,math,itertools
from pathlib import Path
root=Path(__file__).resolve().parent
with (root/'../../04_nanoeye/analysis/vcc_20261229.csv').open() as f:
    cal=next(x for x in csv.DictReader(f) if float(x['set_V'])==1)
energy=float(cal['incremental_nJ'])
idle=float(cal['covered_uW'])/16-energy*float(cal['covered_mean_Hz'])/1000
for k in ['lit','covered']:
    assert abs(16*(idle+energy*float(cal[k+'_mean_Hz'])/1000)-float(cal[k+'_uW']))<.001
# area, die width, pitch, focal length, f-number, image diameter, total pF
models={'V1_proxy':(1.51,2,3.3,10.78,2,18,100000),
        '20_M4':(.09,.5,.56,1.83,2,3.24,22),
        '32_M6':(.36,.8,1,3.128,2.8,6,22),
        '20_M6':(.09,.5,.65,3.128,2.8,6,22)}
models['20_M6tight']=(.09,.5,.56,3.128,2.8,6,22)
models['SFH_control']=(*models['V1_proxy'][:-1],22)
def save(file,rows):
    with (root/(file+'.csv')).open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(rows[0]))
        out.writeheader();out.writerows(rows)
def rate(i,c,r,bias,dead):
    # pA, pF, Gohm, mV, seconds. I includes signed parasitic current
    end=i+(bias-35)/r
    return 0 if end<=0 else 1/(dead+.001*r*c*math.log1p(35/r/end))
def run(name,n,lux,r=10,bias=17.5,off=0,scale=1,cap=None):
    a,w,p,f,N,d,c=models[name]
    orig=name=='V1_proxy'
    if orig: bias=0
    dead=.001872 if orig else .00005
    # green-equivalent irradiance and common responsivity assumption
    currents=[lux*.18*.8/(4*N*N)*a*1e6*.30/683*scale/
              (1+(p/f)**2*((x-(n-1)/2)**2+(y-(n-1)/2)**2))**2
              for x,y in itertools.product(range(n),repeat=2)]
    for C in ([cap] if cap else [c] if orig else [22,100,470,2200,10000,47000,100000]):
        rates=[rate(i+off,C,r,bias,dead) for i in currents]
        if max(rates)<=120: break
    mean=sum(rates)/n**2
    cost=n*n*((idle if orig else .09)+mean*energy/1000)
    return dict(model=name,n=n,lux=lux,R_Gohm=r,bias_mV=bias,offset_pA=off,light_scale=scale,
        total_pF=C,corner_pA=min(currents),mean_pA=sum(currents)/n**2,corner_Hz=min(rates),
        mean_Hz=mean,inner_Hz=max(rates),array_uW=cost,with_reserve_uW=cost+5)
cases=[('V1_proxy',4),('20_M4',4),('32_M6',4),('20_M6',6),('20_M6tight',7),('SFH_control',4)]
levels=[0,.1,1,3,5,10,20,30,50,100,300,500,1000,10000,100000]
rows=[run(k,n,l) for k,n in cases for l in levels]
save('scene',rows)
save('sensitivity',[run(k,n,l,r,b,o,s) for k,n in cases if k!='V1_proxy'
    for l,r,b,o,s in itertools.product([0,1,10,30,100],[1,10,100],[0,17.5,35,50],[-10,0,10],[.5,1,2])])
geo=[]
for k,n in cases:
    a,w,p,f,N,d,c=models[k]
    for pitch in sorted(set([p,w+.05,w+.15,w+.2])):
        for m in range(4,9):
            need=math.sqrt(2)*((m-1)*pitch+w)
            geo.append(dict(model=k,side=m,pitch_mm=pitch,diameter_mm=need,radial_margin_mm=(d-need)/2,
                nominal_HFOV_deg=math.degrees(2*math.atan(m*pitch/(2*f))),
                budget_mean_Hz=((25/m**2)-.09)*1000/energy))
save('geometry',geo)
def threshold(k,n,target,**args):
    lo,hi=0,1e5
    for _ in range(55):
        mid=(lo+hi)/2
        if run(k,n,mid,cap=models[k][-1],**args)['corner_Hz']>=target:hi=mid
        else:lo=mid
    return hi
for k,n in cases:
    print(k,n,'corner 10Hz lux',*[round(threshold(k,n,10,off=o),2) for o in [0,-10]])
    for x in rows:
        if x['model']==k and x['n']==n and x['lux'] in [1,10,30,100,1000,100000]:
            print(*(round(x[j],4) for j in ['lux','total_pF','corner_Hz','mean_Hz','with_reserve_uW']))
fast=[]
for k,n in cases[1:-1]:
    for c,b in itertools.product([10,22,47,100],[17.5,35,50]):
        x=run(k,n,10,bias=b,cap=c)
        dark=run(k,n,0,bias=b,cap=c)
        fast.append(dict(model=k,n=n,pF=c,mV=b,dark_Hz=dark['mean_Hz'],corner10lux_Hz=x['corner_Hz'],
                         mean10lux_Hz=x['mean_Hz'],power10lux_uW=x['with_reserve_uW']))
save('lowlight',fast)
assert rate(0,22,10,17.5,.00005)==0
assert rate(20,22,10,17.5,.00005)>rate(10,22,10,17.5,.00005)
assert all(x['with_reserve_uW']<30 for x in rows if x['model'] not in ('SFH_control','V1_proxy'))
