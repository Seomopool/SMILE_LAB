"""Python 3 + NumPy + Pillow. Run from any directory."""
from pathlib import Path
import sys,csv
import numpy as np
from PIL import Image,ImageDraw
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent))
from simulate import optics, dark, drive, labels, classify
K=len(labels)
y=np.tile(np.arange(K),360)
# A common starting pose would give away the stand class. Choose independently.
def movie(n, *, ranges=None, speed=0, seed=537, targets=y, offset_cm=(0,0), optical_model=None):
    r=np.random.default_rng(seed)
    b,s,w=optics(n,8,2.4,512) if optical_model is None else optical_model
    G=w.mean(1); w=w/w.sum(1,keepdims=True)
    rays={}
    times=[*np.arange(.025,.5,.05),.525] if ranges is None else ([.525] if not speed else np.arange(20)*.05+.025)
    if ranges is not None:
        depths=np.rint(100*(np.asarray(ranges)[:,None]+speed*(np.array(times)-.55))).astype(int)
        assert depths.min()>0
    for z in range(180,261) if ranges is None else np.unique(depths):
        a=np.rint((b+s*z/100)*[100,-100]+[200+offset_cm[0],180-offset_cm[1]]).astype(int)
        rays[z]=a[:,:,1].clip(0,299)*400+a[:,:,0].clip(0,399)
    def U(a,b): return r.uniform(a,b)
    clips=[]; c=[]; start=[]
    for idx,k in enumerate(targets):
        j=r.integers(K); start.append(j)
        h=U(1.54,1.90); width=U(.85,1.14)*np.cos(np.deg2rad(U(-30,30)))
        off=U(-.32,.32); drift=U(-.06,.06); z=r.integers(180,261)
        c.append(U(.4,.8)); torso=U(.175,.225); arm=U(.049,.07)
        def pose(k):
            q=[(.29 if k==5 else .16 if k==6 else .52)+U(-.02,.02),U(-.035,.035)]
            for side in [-1,1]:
                up=k==2 or k==3 and side<0 or k==4 and side>0
                angle=U(53,88) if up else U(-12,12) if k==1 else U(-90,-69)
                knee=side*(U(.045,.11) if k<5 else U(.09,.17))
                q.extend([angle,angle+U(-15,15),knee,U(.23,.29),knee+U(-.04,.04)])
            return np.array(q)
        first,last=pose(j),pose(k)
        dur=U(.25,.45); end=U(.43,.50)
        frames=[]
        for it,t in enumerate(times):
            if ranges is not None: z=depths[idx,it]; t=.525
            p=np.clip(1+(t-end)/dur,0,1); p=p*p*(3-2*p)
            q=first*(1-p)+last*p; hip,lean=q[:2]
            im=Image.new('L',(400,300)); d=ImageDraw.Draw(im)
            def pt(a,b):return round(200+100*(off+p*drift+a*h*width)),round(280-100*b*h)
            def bone(a,b,u,v,size):
                P,Q=pt(a,b),pt(u,v); radius=round(50*h*size)
                d.line([P,Q],1,width=2*radius)
                for x,l in (P,Q):d.ellipse((x-radius,l-radius,x+radius,l+radius),1)
            bone(0,hip,lean,hip+.26,torso);bone(lean,hip+.32,lean,hip+.405,.14)
            for side,ix in [(-1,2),(1,7)]:
                a1,a2,kx,ky,foot=q[ix:ix+5]
                bone(.056*side,hip,kx,ky,.089);bone(kx,ky,foot,.04,.066)
                a,bx=lean+side*.105,hip+.285
                for length,angle in [(.17,a1),(.20,a2)]:
                    rad=np.deg2rad(angle); u=a+side*np.cos(rad)*length; v=bx+np.sin(rad)*length
                    bone(a,bx,u,v,arm); a,bx=u,v
            frames.append((np.asarray(im).ravel()[rays[z]]*w).sum(1))
        clips.append(frames)
    return G,np.array(clips).transpose(1,0,2),np.array(c)[:,None],np.array(start)

def simulate(data,cm,light=1,contrast=1,baseline=1,dt=.00185,scan=.0001,drift=.02,jitter=.02,loss=0,reset_sd=0,noise_seed=88):
    # State is fraction of charge still required plus refractory time remaining.
    G,F,C,start=data; shape=F[0].shape; r=np.random.default_rng(noise_seed)
    scale=100/cm
    B=light*(drive(134.75)-drive(3.75))*G
    D=baseline*drive(np.resize(dark,len(G)))
    ref=scale*(B+D); empty=ref/(1+dt*ref)
    # Uncompensated parasitic loss specified in nA after calibration.
    bias=r.normal(0,drift,shape)*B-loss/3.5
    initial=scale*np.maximum(.001,D+B*(1-F[0]*C*contrast)+bias)
    rr=np.random.default_rng(99)
    remaining=r.random(shape)*(dt+1/initial)
    wait=np.maximum(remaining-1/initial,0); q=np.minimum(remaining*initial,1)
    records=[]
    for step in range(20):
        t=(step%2)*.05
        if step%2==0:
            first=np.full(shape,np.inf); last=np.full(shape,-np.inf); total=np.zeros(shape)
        f=scale*np.maximum(.001,D+B*(1-F[min(step,len(F)-1)]*C*contrast)+bias)
        f*=1+r.normal(0,jitter,shape) # correlated drive error over 50 ms
        dead=dt if not reset_sd else dt*(1+rr.normal(0,reset_sd,shape))
        a=wait+q/f; period=dead+1/f
        m=np.maximum(0,1+np.floor((.05-a)/period))
        end=a+(m-1)*period
        first=np.minimum(first,np.where(m>0,t+a,np.inf))
        last=np.maximum(last,np.where(m>0,t+end,-np.inf))
        total+=m
        wait=np.maximum(0,np.where(m>0,end+dead,wait)-.05)
        q=np.clip((a+m*period-.05-wait)*f,0,1)
        if step%2:records.append((total,first,last))
    def decode(i,j):
        seq=records[i:j]; T=.1*(j-i)
        count=sum(x[0] for x in seq)
        first=np.minimum.reduce([v[1]+.1*k for k,v in enumerate(seq)])
        last=np.maximum.reduce([v[2]+.1*k for k,v in enumerate(seq)])
        elapsed=scan*(np.ceil(last/scan)-np.ceil(first/scan))
        ok=count>=2
        obs=np.where(ok,(count-1)/np.maximum(elapsed,scan),empty)
        def signal(rate):
            inferred=rate/np.maximum(1-dt*rate,.02)
            return np.clip((ref-inferred)/(B*scale),-1,1)
        return signal(count/T),signal(obs),ok.mean()
    cnt,isi,valid=decode(5,6)
    early=[decode(i,i+1)[1] for i in range(5)]
    # Use the same decision time for history vs endpoint.
    hist=np.concatenate([isi,.55*early[-1],.25*early[-2],.15*early[-3]],1)
    full=decode(5,10)
    return empty,valid,{'count100':cnt,'timing100':isi,'history400':hist,'timing300_motion':decode(3,6)[1],
                        'count500':full[0],'timing500':full[1]}
def evaluate(X,group):
    mask=np.isin(y,group)
    M=classify(X[mask],y[mask])
    return M,round(100*M.trace()/M.sum(),2)
cases={'nominal':{},'reset2pct':dict(reset_sd=.02),'reset5pct':dict(reset_sd=.05),'dim':dict(light=.2),'lowContrast':dict(contrast=1/3),
       'lowBaseline':dict(baseline=.1),'slowScan':dict(scan=.001),
       'drifting':dict(drift=.05,jitter=.05),'fastReset':dict(dt=.00025),
       'stable':dict(drift=.005,jitter=.005),'loss1nA':dict(loss=1)}
def main():
    with open(out/'results.csv','w') as f:
        wr=csv.writer(f); wr.writerow(['side','case','Cm_nF','mean_empty_Hz','peak_empty_Hz','peak_reset_pct','two_edges_pct','decoder','seven','four','stand_seat','arms_only',*labels])
        for n in (8,4):
            data=movie(n)
            for case,kw in cases.items():
                for cm in (100,10,1):
                    e,v,reads=simulate(data,cm,**kw)
                    for method,X in reads.items():
                        M,acc=evaluate(X,range(K))
                        scores=[evaluate(X,g)[1] for g in ([0,1,2,5],[0,5],[0,1,2,3,4])]
                        wr.writerow([n,case,cm,round(e.mean(),2),round(e.max(),2),round(100*e.max()*kw.get('dt',.00185),2),round(v*100,2),method,acc,*scores,*np.round(100*M.diagonal()/M.sum(1),1)])
                        if case=='nominal' and method in ('timing100','history400','timing500'):
                            np.savetxt(out/f'{n}x{n}_{cm}nF_{method}.csv',M,delimiter=',',fmt='%d',header=','.join(labels),comments='')
                    f.flush()
if __name__=='__main__': main()
