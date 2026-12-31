"""Regular lane route study. Copy two 6.1 mm cells, once per side, preserving physical package
orientation. All traces are checked again at board scale. +x in this module = away from the detector.
"""
from routing import *
from easy import body,check
from itertools import permutations
from collections import Counter
import time
P0=20.5
Y0=3.05
def pins_for(m):
    return [f'U{m}',f'U{m+100}',f'R{m}',f'R{m+100}',f'R{m+400}',f'C{m}',f'C{m+100}',f'C{m+200}']
def lane(b,bank):
    sign=2*bank-1;ch=BANKS[bank][0];nets=defaultdict(list);lands=[]
    base=(0-5.5)*6.1
    for c in b.components:
        if c.ref not in pins_for(ch):continue
        for p in c.actual():
            tag=p.net if p.net in [G,T,V] else p.net[:-2]
            nets[tag].append((round(sign*p.x-P0,3),round(p.y-base+Y0,3),p.w,p.h,0,0))
        lands.append((round(sign*c.x-P0,3),round(c.y-base+Y0,3),*body(c)))
    return nets,lands
def fmt(vals):
    return ' '.join(map(str,vals))+'\n'
def signal(key):
    return dict(V=V,G=G,T=T,O='OUT').get(key,key)
def pattern(exe,u,order,gx,tx,vx,unfilled=-1,chiplaw=-1):
    ns,lands=u
    # Each virtual pad is an inner-layer spine. A vertical segment joins centres of neighbouring rows.
    rails={G:(gx,1),T:(tx,2),V:(vx,2)}
    inp='201 62 7\n'
    for k in order:
        tag=signal(k);l=ns[tag].copy()
        if tag in rails:
            x,layer=rails[tag]
            l.append((round(x-P0,3),3.,.16,6.2,layer,0))
        inp+=f'{tag} {len(l)}\n'+''.join(map(fmt,l))
    inp+=str(len(lands))+'\n'+''.join(fmt([*v,(chiplaw if v[2]==1.3 else unfilled if v[2]==2. else -1)]) for v in lands)
    r=subprocess.run([str(exe)],input=inp,text=True,capture_output=True)
    if r.returncode:return r.stderr.splitlines()
    routes=[]
    for s in r.stdout.splitlines():
        a,n,*w=s.split();z=-1 if a=='V' else int(w.pop(0));v=[round(.1*int(x)+[P0,0][j%2],3) for j,x in enumerate(w)]
        if z==1 and n!=G:return ['non-ground']
        routes.append([n,z,*v])
    return dict(rails=rails,routes=routes,params=(order,gx,tx,vx,unfilled,chiplaw))
def score(d):
    traces=d['routes'];points=sum(l[1]==-1 for l in traces);m=sum(l[1]==-1 and l[0]=='M' for l in traces)
    lines=sum(math.hypot(l[2]-l[4],l[3]-l[5])*(2 if l[0]=='M' else 1) for l in traces if l[1]>=0)
    return (m*12+points*4+lines,len(traces),points,m)
def optimize(exe):
    rng=random.Random(725604);b=main()
    baseorders=['QZMGTVO','QMGTVZO','MZQTGVO','MZQGTV O'.replace(' ',''),'TZMGQVO','GTVMQZO','TMZQGVO','QTGMVZO','MGVTQZO','GTZMVQO','TGMVQZO']
    for j in (0,1):
        data=lane(b,j);fails=Counter();tested=0;good=[]
        for n in range(680):
            order=(rng.choice(baseorders) if n%2 else ''.join(rng.sample(list("GTVMZQ"),6))+'O')
            d=pattern(exe,data,order,rng.choice([25.8,26.2,29.8,30.6,34.8,35.5]),rng.choice([25.3,25.6,25.9,26.2,26.7,29.8,30.3,31.0]),rng.choice([29.8,30.2,30.6,31.0,34.8,35.3,35.9]),-1,-1 if n<480 else 120)
            tested+=1
            if isinstance(d,list):fails.update([s.split(' ')[1] if ' ' in s else s for s in d]);continue
            good.append(d)
            if len(good)==1 or score(d)<min(score(t) for t in good[:-1]):print(j,n,d['params'],score(d),flush=True)
            if len(good)>=15 and n>100:break
        print('BANK',j,'good',len(good),'tested',tested,'failed',fails,flush=True)
        if good:
            best=min(good,key=score);print('BEST',j,best['params'],score(best),flush=True)
            (exe.parent/f'cell{j}.json').write_text(json.dumps(best,indent=1))
if __name__=='__main__':optimize(Path(sys.argv[1]))
