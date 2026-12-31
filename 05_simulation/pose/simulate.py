"""Run with Python 3, numpy and Pillow. Distances in m, optical parts in mm."""
import numpy as np, csv
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
root=Path(__file__).resolve().parent
dark=np.genfromtxt(root/'../../04_nanoeye/runs/live_20261229_144401.csv',delimiter=',',skip_header=1)[:,4:20].mean(0)
labels=['Stand','Arms out','Both up','Left up','Right up','Seated','Crouch']
K=len(labels)
def scene(k,r,fixed=False):
    def rand(a,b): return (a+b)/2 if fixed else r.uniform(a,b)
    h=rand(1.54,1.9); x=rand(-.32,.32); z=rand(1.8,2.6)
    w=rand(.85,1.14)*np.cos(np.deg2rad(rand(-30,30)))
    im=Image.new('L',(400,300)); d=ImageDraw.Draw(im)
    def point(a,b): return round(200+100*(x+a*h*w)),round(280-100*b*h)
    def bone(a,b,c,e,t):
        p,q=point(a,b),point(c,e); radius=round(50*h*t)
        d.line([p,q],1,width=2*radius)
        for u,v in [p,q]: d.ellipse((u-radius,v-radius,u+radius,v+radius),1)
    hip=[.52]*5+[.29,.16]; y=hip[k]+rand(-.02,.02)
    lean=rand(-.035,.035)
    bone(0,y,lean,y+.26,rand(.175,.225))
    bone(lean,y+.32,lean,y+.405,.14)
    for s in [-1,1]:
        knee=s*(rand(.045,.11) if k<5 else rand(.09,.17))
        ky=rand(.23,.29)
        bone(.056*s,y,knee,ky,.089); bone(knee,ky,knee+s*rand(-.04,.04),.04,.066)
        up=k==2 or k==3 and s==-1 or k==4 and s==1
        angle=rand(53,88) if up else rand(-12,12) if k==1 else rand(-90,-69)
        a,b=lean+s*.105,y+.285
        for length in [.17,.20]:
            t=np.deg2rad(angle); u,v=a+s*np.cos(t)*length,b+np.sin(t)*length
            bone(a,b,u,v,.059); a,b=u,v; angle+=rand(-15,15)
    return np.array(im),z,rand(.4,.8)
def optics(n,L,A,N=128):
    # Stratified marginal sampling of both squares. Outward fan, no lens inversion.
    r=np.random.default_rng(12)
    p=np.stack(np.meshgrid(np.arange(n)-(n-1)/2,(n-1)/2-np.arange(n)),axis=-1).reshape(-1,1,2)
    q=np.stack([(r.permutation(N//4)+.5)/(N//4)-.5 for _ in range(4)],1)
    q=np.vstack([q[:N//4]*[i,j,i,j] for i in (-1,1) for j in (-1,1)])
    back=p*3.3+1.23*q[:,:2]
    slope=p*(1.2/n)+(A*q[:,2:]-1.23*q[:,:2])/L
    weights=(A/L)**2/np.pi/(1+(slope*slope).sum(2))**2
    return back*.001,slope,weights
def render(data,o):
    b,s,g=o; out=[]
    for im,z,c in data:
        xy=(b+s*z)*[100,-100]+[200,180] # sensor 1 m above floor
        i,j=np.rint(xy).astype(int).transpose(2,0,1)
        out.append((im[j.clip(0,299),i.clip(0,399)]*g).sum(1)/g.sum(1))
    return np.array(out)
def rate(f): return f/(1+.00185*f)
def drive(f): return f/(1-.00185*f)
def classify(X,y):
    # cosine 9-nearest neighbors, independent synthetic train/test
    X=X/np.maximum(np.linalg.norm(X,axis=1,keepdims=True),1e-12)
    cut=len(y)*2//3
    scores=X[cut:]@X[:cut].T
    votes=np.eye(K)[y[np.argpartition(-scores,8,axis=1)[:,:9]]].sum(1)
    pred=(votes+np.random.default_rng(20).random(votes.shape)*.01).argmax(1)
    return np.eye(K,dtype=int)[y[cut:]].T@np.eye(K,dtype=int)[pred]
def test(n,L,A,data,y,writer):
    o=optics(n,L,A,1024 if (L,A)==(8,2.4) else 128); G=o[2].mean(1)
    F=render(data,o); C=G.max()
    base=drive(np.resize(dark,n*n))
    for mode,T,mult in [('ideal',0,1),('count',.1,1),('count',1,1),('count',5,1),('count',1,.2),('count',1,5),('count',.1,10),('poisson',1,1),('period',1,1),('period',.1,1),('period',1,.2),('precise',1,1),('lowcontrast',1,1),('period',.5,1),('period',.1,5)]:
        rng=np.random.default_rng(71)
        B=mult*(drive(134.75)-drive(3.75))*G
        ref=rate(base+B); span=ref-rate(base)
        c=np.array([v[2] for v in data])[:,None]
        if mode=='lowcontrast': c=c/3
        f=rate(base+B*(1-F*c+rng.normal(0,.02,F.shape)))
        if mode=='ideal': X=F
        else:
            phase=rng.random(f.shape)
            count=np.floor(f*T+phase)
            if mode=='count': obs=count/T
            if mode=='poisson': obs=rng.poisson(f*T)/T
            if mode in ('period','precise','lowcontrast'):
                obs=np.where(count>=2,f*(1+rng.normal(0,.005 if mode=='precise' else .02,F.shape)),ref)
            X=(ref-obs)/span
        M=classify(X,y); acc=100*M.trace()/M.sum()
        subset=[]
        for group in ([0,5],[0,1,2,5]):
            keep=np.isin(y,group)
            sub=classify(X[keep],y[keep])
            subset.append(round(100*sub.trace()/sub.sum(),2))
        writer.writerow([n,L,A,mode,T,mult,round(100*C,3),round(span.max(),3),round(acc,2),*subset,*np.round(100*M.diagonal()/M.sum(1),1)])
        if n==8 and L==8 and A==2.4 and mult==1 and (mode=='ideal' or T==1):
            np.savetxt(root/f'{mode}.csv',M,delimiter=',',fmt='%d',header=','.join(labels),comments='')
def plot():
    ims=[scene(k,None,True) for k in range(K)]
    img=Image.new('RGB',(1350,705),'#f4f6f9'); d=ImageDraw.Draw(img)
    def title(x,y,t,h):
        d.text((x,y),t,font=ImageFont.truetype('Arial.ttf' if not Path('/System/Library/Fonts/Supplemental').exists() else '/System/Library/Fonts/Supplemental/Arial.ttf',h),fill='#132e45')
    title(28,20,'NanoEye   /   What survives the aperture?',35)
    title(28,72,'Simulated at 2.2 m   •   60% darker subject   •   Brighter cells indicate a larger drop from the empty background.',21)
    for k,l in enumerate(labels): title(200+k*164,124,l,22)
    for row,(n,L,A,label) in enumerate([(4,8,2.4,'4 × 4'),(8,8,2.4,'8 × 8'),(8,8,2.4,'8 × 8')]):
        o=optics(n,L,A,1024); X=render(ims,o); y=168+row*168
        title(28,y+39,label,25); title(28,y+76,'Optical' if row<2 else '1 s counts',19)
        if row==2:
            b=drive(np.resize(dark,64)); B=(drive(134.75)-drive(3.75))*o[2].mean(1)
            X=(rate(b+B)-np.floor(rate(b+B*(1-.6*X))+np.random.default_rng(33).random(X.shape)))/(.6*(rate(b+B)-rate(b)))
        for k,a in enumerate(X):
            for i,v in enumerate(a):
                h=144//n; x=193+k*164+i%n*h; t=y+i//n*h
                color=tuple((np.array([12,32,57])+np.clip(v,0,1)*np.array([231,165,43])).astype(int))
                d.rectangle((x,t,x+h-2,t+h-2),fill=color)
    title(28,676,'8 mm depth   /   2.4 mm square openings   /   Count example assumes the bench-equivalent uniform background and random reset phase.',17)
    img.save(root/'poses.png')
if __name__=='__main__':
    rng=np.random.default_rng(53); y=np.tile(np.arange(K),360)
    data=[scene(k,rng) for k in y]
    plot()
    with open(root/'sweep.csv','w') as file:
        writer=csv.writer(file); writer.writerow(['side','depth_mm','opening_mm','mode','seconds','light_factor','peak_throughput_pct','peak_added_Hz','accuracy_pct','stand_seat_pct','four_pose_pct',*labels])
        for n in [4,8]:
            for L,A in [(10,2.4),(8,3.2),(12,1.8),(8,2.4),(10,3.2),(10,1.6)]:
                test(n,L,A,data,y,writer)
