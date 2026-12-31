"""Fixed models on new placements, flat calibration errors and device corners.
Same folds as pose.py, but paired test domains do not re-train on that change.
Includes a compact int8 feature x int16 weight linear decoder as a lower-cost baseline.
"""
from pose import *
import json
from itertools import combinations
def geometry():
    masks,y,folds=dataset('COCO')
    cells=np.array([(l,d) for l in (100,300,500) for d in (1.,2.,3.)])
    ix=np.tile(np.arange(len(y)),len(cells))
    cases=np.repeat(cells,len(y),axis=0)
    def place(code,seed,off=(0.,0.),w=.30):
        rng=np.random.default_rng(seed)
        x=rng.uniform(-w,w,len(ix))
        h=rng.uniform(.465,.570,len(y))[ix]
        return render(masks,'COCO',code,cases[:,1],ix,x,h,off=off)
    return y[ix],folds[ix],cases,ix,place
def feat_from_hz(obs,flat,dark,T):
    Z=np.clip((flat-obs)/np.maximum(flat-dark,1/T),-1.,1.)
    norm=Z-Z.mean(1,keepdims=True)
    return np.column_stack([Z,norm/np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),.02)])
def trial(code,oc,cases,T,what,seed=1691):
    rng=np.random.default_rng(seed);n,d=oc.shape
    # Unit to unit mismatch. Calibration and observation use the same hardware.
    base=light(code,1,.30)[None,:]*cases[:,0,None]
    g=rng.normal(1.,.05,(1,d));vo=np.clip(rng.normal(0.,3.,(1,d)),-12.,12.)
    loss=rng.normal(40.,16.,(1,d));c,r=settings(code)
    c=c*rng.normal(1,.035,(1,d));contrast=rng.uniform(.40,.80,(n,1))
    illum=rng.normal(1,.025,(n,1));noise=rng.normal(0,.012,oc.shape)
    if what=='dim contrast':contrast*=.25
    if what=='brighter person':contrast*=-1.
    if what=='fresh spatial':
        base=base*rng.uniform(.60,1.40,(n,d))
    if what=='backlight':
        # Bright window behind subject. +4x over 2 central columns, subject blocks window.
        multiplier=np.tile([1,4,4,1],d//4)[None,:]
        contrast=1-(1-contrast)/multiplier
        base=base*multiplier
    if what=='ambient drift':illum+=rng.normal(0,.13,(n,1))
    if what=='moving shadows':
        # Random oblique shadow from a moving object. Stale flat.
        xy=grid(designs[code][0])[0]
        halfplane=(rng.normal(size=(n,2))@xy.T)>rng.uniform(-1,1,(n,1))
        illum=illum*(1-.24*halfplane)
    if what=='scatter':
        # Simple 10% optical/electrical mixing, not a measured coupling coefficient.
        oc=oc*.9+oc.mean(1,keepdims=True)*.1
    def f(I,dv=0,di=0):
        return oscillator(I,c,r,offset=vo+dv,loss=loss+di)[0]
    flat=f(base*g);dark=f(np.zeros_like(base))
    if what=='stale 300 lux':flat=f(base*g*300/cases[:,0,None])
    stray=rng.normal(0,180,(1,d)) if what=='leak drift' else 0.
    dv=rng.normal(0,3.,(1,d)) if what=='threshold drift' else 0.
    target=f(base*g*illum*(1-oc*contrast+noise),dv,stray)
    def measure(freq,w,jitter=.02):
        count=np.floor(freq*w+rng.random(freq.shape))
        periods=1/np.maximum(freq,1e-10)
        m=np.maximum(count-1,1.)
        dt=rng.normal(0,jitter,freq.shape)*periods/np.sqrt(m)+(rng.random(freq.shape)-rng.random(freq.shape))*10e-6/m
        timed=np.where(count>=2,1/np.maximum(periods+dt,1e-6),count/w)
        return timed,count
    obs,num=measure(target,T)
    if what=='one lane lost':obs[:,5]=0.
    if what=='count only':obs=num/T
    # Calibrate from a 2 s empty wall and dark per cell. Recalibrate at new light level unless stale.
    cal=measure(flat,2.)[0];black=measure(dark,2.)[0]
    feat=feat_from_hz(obs,cal,black,T)
    return feat,power(target),obs,cal,black,num
def feat_q(X):
    ix=np.rint(np.clip(X,-1,1)*127).astype(np.int32)
    return np.column_stack([ix,np.full(ix.shape[0],127,np.int32)])
def train_q(X,y):
    m=feat_q(X)/127.
    beta=np.linalg.solve(m.T@m+np.eye(m.shape[1])*4,m.T@np.eye(4)[y])
    return np.rint(beta*30000./abs(beta).max()).astype(np.int32)
def compact_predict(X,W):
    assert W.shape[0]==X.shape[1]+1 and W.shape[0]*127*30000<2**31
    return (feat_q(X)@W).argmax(1)
def evaluate():
    y,fold,cases,ix,place=geometry()
    rr=[];compact={};conf=[];paired={};rng=np.random.default_rng(30025)
    saved={}
    for code in designs:
        oc=place(code,2401);test=place(code,301)
        shifted=place(code,301,(.18,-.18));offaxis=place(code,301,w=.6)
        for t in (.1,.25,.5):
            X=features(code,oc,cases,t,'timing','nominal')[0]
            data={'nominal replay':(X,np.zeros(len(X)))}
            for how in ['new device','offset 0.18','off axis','ambient drift','stale 300 lux','moving shadows','fresh spatial','dim contrast','brighter person','backlight','scatter','threshold drift','leak drift','one lane lost','count only']:
                patch=shifted if how=='offset 0.18' else offaxis if how=='off axis' else test
                obs=trial(code,patch,cases,t,how)
                data[how]=obs[:2]
                if how=='new device':saved[code+str(int(1000*t))]=obs[2:5]
            W=train_q(X,y);name=code+str(int(1000*t))
            compact[name]=dict(code=code,ms=int(1000*t),weights=W.tolist(),bytes=2*W.size)
            preds={(what,clf):np.zeros(len(y),int) for what in data for clf in ['trees','int']}
            for f in range(5):
                te=fold==f;tr=~te
                forest=ExtraTreesClassifier(n_estimators=70,max_features='sqrt',min_samples_leaf=3,random_state=14+f,n_jobs=1).fit(X[tr],y[tr])
                w=train_q(X[tr],y[tr])
                for (key,model),pr in preds.items():
                    inp=data[key][0][te]
                    pr[te]=forest.predict(inp) if model=='trees' else compact_predict(inp,w)
            for (key,model),pr in preds.items():
                ok=pr==y;per=ok.reshape(9,-1).mean(0)
                if key=='nominal replay' and model=='trees':paired[name]=per
                rr.append(dict(code=code,ms=int(1000*t),test=key,classifier=model,accuracy_pct=100*ok.mean(),at_100lx_pct=100*ok[cases[:,0]==100].mean(),se_mask_pct=100*per.std(ddof=1)/np.sqrt(len(per)),sensor_uW=data[key][1].mean() if key!='nominal replay' else ''))
            print(name,round(100*paired[name].mean(),2),flush=True)
    # Check the same nominal scores reproduce before forming paired differences.
    with (DATA/'pose.csv').open() as fd:
        for r in csv.DictReader(fd):
            if (r['source'],r['scenario'],r['decoder'],r['lux'])==('COCO','nominal','timing','mix'):
                assert abs(paired[r['design']+r['window_ms']].mean()*100-float(r['accuracy_pct']))<1e-6
    # Cluster bootstrap within proxy class. Each group draws images, preserving 9 views per image.
    n=len(per);ids=(np.arange(n)//(n//4))*(n//4)+rng.integers(n//4,size=(4096,n))
    for a,b in combinations(paired,2):
        diff=100*(paired[a]-paired[b]);lo,hi=np.percentile(diff[ids].mean(1),[2.5,97.5])
        conf.append(dict(first=a,second=b,delta_pp=diff.mean(),p025_pp=lo,p975_pp=hi))
    save('transfer',rr);save('paired',conf)
    (BASE/'acquisition'/'linear.json').write_text(json.dumps(compact,separators=(',',':'))+'\n')
    # Independent compact-decoder feature vectors, useful for unit testing.
    check=[]
    for key,item in compact.items():
        obs,flat,dark=saved[key]
        X=feat_from_hz(obs,flat,dark,item['ms']/1000)
        W=np.asarray(item['weights'],np.int32)
        for i in [644,1170,1600,2042]:
            check.append(dict(id=key,idx=i,hz=obs[i].tolist(),flat=flat[i].tolist(),dark=dark[i].tolist(),pred=int(compact_predict(X[[i]],W)[0]),label=int(y[i])))
    (BASE/'checks'/'vectors.json').write_text(json.dumps(check,separators=(',',':'))+'\n')
if __name__=='__main__':
    with threadpool_limits(limits=1):evaluate()
