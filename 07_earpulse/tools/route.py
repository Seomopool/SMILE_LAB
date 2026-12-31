from layout import *
import ctypes as ct
import numpy as np
import tempfile,subprocess,sys
from math import hypot
from random import Random
tmp=tempfile.TemporaryDirectory()
fn=tmp.name+'/path.so'
subprocess.run(['c++','-O3','-std=c++17','-shared','-fPIC',str(root/'tools/path.cpp'),'-o',fn],check=True)
trace=ct.CDLL(fn).trace
I,P=ct.c_int,ct.c_void_p
trace.argtypes=[I,I,P,P,P,P,I,P,I,I]
scale=20
def main(b,seed=0):
    W,H=[round(v*scale)+1 for v in (b.w,b.h)]
    N=W*H
    def idx(x,y,z):return round(x*scale)+round(y*scale)*W+z*N
    def xy(i):return (i%W/scale,(i%N//W)/scale,i//N)
    def mask(border):
        a=np.ones((H,W),np.uint8)
        k=round(border*scale);a[:k+round(b.plane*scale),:]=0;a[-k:,:]=0;a[:,:k]=0;a[:,-k:]=0
        return a
    def disk(a,x,y,w,h,r,padcost=0):
        # Rectangle inflated by a disk
        x0=max(0,int((x-w/2-r-.09)*scale));x1=min(W,int((x+w/2+r+.09)*scale)+1)
        y0=max(0,int((y-h/2-r-.09)*scale));y1=min(H,int((y+h/2+r+.09)*scale)+1)
        dx=np.maximum(abs(np.arange(x0,x1)/scale-x)-w/2,0)
        dy=np.maximum(abs(np.arange(y0,y1)/scale-y)-h/2,0)
        d=dx[None,:]**2+dy[:,None]**2
        sl=a[y0:y1,x0:x1]
        if padcost:sl[(d<(r+.08)**2)&(sl>0)]=padcost
        sl[d<r*r-1e-10]=0
    pads=defaultdict(list)
    allpads=[]
    for ref,p in b.parts.items():
        for pin,n,x,y,u,v,z in p.pads():
            allpads.append((n,x,y,u,v,z))
            if n:pads[n].append((idx(x,y,z),f'{ref}.{pin}'))
    wires=[];vias=[];routes={};plan=[];rng=Random(seed)
    # Keep a clear plane on the underside, preferring short top-layer runs.
    def width(n):
        if n in ('SW','PV','STORE','CAP'):return .23
        if n in ('GND','VIN','VDD'):return .2
        if n in ('AC0','AC1'):return .18
        return .16
    def routing_space(n):
        free=np.stack([mask(.45),mask(.45)])
        via=mask(.65)
        if b.name=='Link':
            free[0,int(4.15*scale):int(7.58*scale),int(12.85*scale):int(17.49*scale)]=0
            via[:int(7.71*scale),int(12.6*scale):int(17.65*scale)]=0
        radius=width(n)/2
        for net,x,y,u,v,z in allpads:
            # Reserve at least 0.18 mm from solderable lands to via annulus.
            disk(via,x,y,u,v,.43)
            if net!=n:disk(free[z],x,y,u,v,radius+.17,3)
        for net,x,y in vias:
            disk(via,x,y,0,0,.67)
            if net!=n:
                for f in free:disk(f,x,y,0,0,radius+.25+.17,2)
        for net,(xx,yy,zz) in routes.items():
            if net==n:continue
            r=width(net)/2
            # Apply Euclidean distance to previous path grid vertices.
            for layer in (0,1):
                k=zz==layer
                if not k.any():continue
                xs,ys=xx[k],yy[k]
                for ar,rad in [(free[layer],r+radius+.17),(via,r+.25+.17)]:
                    limit=int(rad*scale)
                    offsets=np.arange(-limit,limit+1)
                    v,u=np.where(offsets[:,None]**2+offsets[None,:]**2<(rad*scale)**2-1e-8)
                    pts=(ys*W+xs)[None,:]+((v-limit)*W+u-limit)[:,None]
                    ar.ravel()[pts.clip(0,N-1)]=0
        return free,via
    results=[]
    def emit(net,path):
        i=0
        while i<len(path)-1:
            j=i+1;d=path[j]-path[i]
            while j+1<len(path) and path[j+1]-path[j]==d:j+=1
            x,y,z=xy(path[i]);x2,y2,z2=xy(path[j])
            if z==z2:wires.append([net,z,x,y,x2,y2,width(net)])
            else:vias.append([net,x,y])
            i=j
    order=list(dict.fromkeys(b.priority+list(pads)))
    order.remove('GND')
    if seed:
        # Vary locally within priority classes after unsuccessful routings
        order=sorted(enumerate(order),key=lambda t:t[0]+rng.uniform(-4,4))
        order=[v for _,v in order]
    # Reserve ground returns first, nearest free via without via-in-pad.
    for n in ['GND']+order:
        free,via=routing_space(n)
        goal=np.zeros(2*N,np.uint8)
        ends=pads[n][:]
        near=[]
        if n!='GND':
            a,_=ends.pop(0);goal[a]=1;near=[a]
        while ends:
            src=np.array([e[0] for e in ends],np.int32)
            buf=np.empty(2*N,np.int32)
            size=trace(W,H,free.ctypes.data,via.ctypes.data,goal.ctypes.data,src.ctypes.data,len(src),buf.ctypes.data,int(n=='GND'),1)
            if size==0:
                results.append((n,[p[1] for p in ends]));break
            path=list(map(int,buf[:size]));emit(n,path)
            ends.remove(next(e for e in ends if e[0]==path[-1]))
            if n=='GND' and not goal[path[0]]:
                x,y,z=xy(path[0]);vias.append([n,x,y])
                disk(via,x,y,0,0,.67)
                goal[idx(x,y,1-z)]=1
            for a,c in zip(path,path[1:]):
                if abs(a-c)==N:
                    x,y,_=xy(a);disk(via,x,y,0,0,.67)
            goal[path]=1;near.extend(path)
        flat=np.asarray(near,dtype=np.int32)
        routes[n]=(flat%W,flat%N//W,flat//N)
    # Preserve explicit branch points even on a long diagonal trunk.
    pins=defaultdict(set)
    for n,z,x,y,X,Y,w in wires:pins[n,z].update(((x,y),(X,Y)))
    split=[]
    for n,z,x,y,X,Y,w in wires:
        norm=(X-x)**2+(Y-y)**2
        def proj(t):return ((t[0]-x)*(X-x)+(t[1]-y)*(Y-y))/norm
        pts=sorted([t for t in pins[n,z] if -1e-8<=proj(t)<=1.0000001
                    and abs((t[0]-x)*(Y-y)-(t[1]-y)*(X-x))<1e-7],key=proj)
        for a,c in zip(pts,pts[1:]):split.append([n,z,*a,*c,w])
    return {'wires':split,'vias':vias,'failed':results,'seed':seed}
def coil(b):
    # Continuous square spiral, no separate lumped inductor. Outer pad returns on back.
    wires=[];vias=[];step=.45;w=.25;turns=9
    def link(a,c,z=0):wires.append(['WIND',z,*a,*c,w])
    start=[13.,25.40];a=[12.85,25.25];link(start,a)
    for j in range(turns):
        low=round(.75+j*step,4);high=round(26-low,4)
        for point in ([low,high],[low,low],[high,low],[high,round(high-step,4)]):
            link(a,point);a=point
    link(a,[16.15,a[1]]);link([16.15,a[1]],[16,21.05]);a=[16,21.05]
    vias=[['WIND',*start],['WIND',*a]]
    link(start,[12,24.40],1);link([12,24.40],[12,19.35],1)
    link(a,[14.3,19.35],1);link([14.3,19.35],[14,19.35],1)
    return dict(wires=wires,vias=vias,failed=[],seed=0)
if __name__=='__main__':
    for name in (sys.argv[1:] or boards):
        b=boards[name]
        for seed in range(25):
            result=coil(b) if name=='Loop' else main(b,seed)
            print(name,seed,len(result['wires']),len(result['vias']),result['failed'],flush=True)
            if not result['failed']:break
        if result['failed']:raise RuntimeError(f'Unrouted {name}, keeping prior routes')
        (root/'design'/f'{name}.routes.json').write_text(json.dumps(result,indent=1))
