"""Room-scale evaluations. All sensor readings are simulated, including for COCO masks.
No physical accuracy claims. Uses fixed design choices and image-grouped cross validation.
"""
import numpy as np,sys,os
from PIL import Image
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.metrics import confusion_matrix
from model import *
from threadpoolctl import threadpool_limits
import scene_source as simulate
def dataset(kind):
    if kind=='COCO':
        a=np.load(DATA/'people.npz')
        masks=np.unpackbits(a['packed'],axis=2)
        y=a['labels'];folds=a['folds']
    else:
        rng=np.random.default_rng(5772);arr=[]
        for k in (0,1,2,5):
            for u in range(180):
                im,z,c=simulate.scene(k,rng)
                # V1 generator fits an image of a 4 x 3 m plane. Center the person's bounding box in x.
                j,i=np.nonzero(im);x=int((i.min()+i.max())/2)
                arr.append(np.pad(im,((0,0),(200,200)))[:,200+x-150:200+x+150])
        masks=np.stack(arr);y=np.repeat(np.arange(4),len(masks)//4)
        folds=np.tile(np.arange(len(masks)//4)%5,4)
    return masks,y,folds
def render(mask,kind,code,d,ix,x,h,depth=8,off=(0,0),params=None):
    s,b,w=rays(code,depth,offset=off,params=params)
    res=[];w=w/w.sum(1,keepdims=True).clip(1e-12)
    for q in range(0,len(ix),48):
        a=s[None,...]*d[q:q+48,None,None,None]+b
        a[:,:,:,0]-=x[q:q+48,None,None]
        a[:,:,:,1]-=1.
        if kind=='COCO':
            a*=50/h[q:q+48,None,None,None];a+=[128,240]
        else:a=a*100+[150,280]
        i,j=np.rint(a).astype(int).transpose(3,0,1,2)
        inside=(i>=0)&(i<mask.shape[2])&(j>=0)&(j<mask.shape[1])
        sel=mask[ix[q:q+48,None,None],j.clip(0,mask.shape[1]-1),i.clip(0,mask.shape[2]-1)]
        res.append((w[None,...]*inside*sel).sum(2))
    return np.vstack(res)
def features(code,oc,cases,T,mode,profile,seed=512,cm=None):
    rng=np.random.default_rng(seed);ny,nx=oc.shape
    lu=cases[:,0,None]
    base=light(code,1,.30)[None,:]*lu
    contrast=rng.uniform(.40,.80,(ny,1))
    if profile=='lowContrast':contrast*=.25
    if profile=='reverse':contrast*=-1
    # Background and subject can brighten equally. Fixed spatial gradient is calibrated.
    illum=rng.normal(1,.025,(ny,1))
    if profile=='shift':illum+=rng.normal(0,.13,(ny,1))
    g=rng.normal(1,.05,(1,nx));offset=np.clip(rng.normal(0,3,(1,nx)),-12,12)
    loss=rng.normal(40,16,(1,nx))
    if profile=='leaky':loss+=250
    if profile=='PIN10k' and code in 'EFG': rsh=.01
    else:rsh=None
    c,r=settings(code,cm,rsh,lif=100 if profile=='LIF' else None)
    if profile=='V1':c=100000+c-designs[code][3];r=1/(1/r)
    td=.00185 if profile=='V1' else dead
    if profile=='V1':offset=offset+(35.-vref)
    c=c*rng.normal(1,.035,(1,nx))
    def f(I):
        return oscillator(I,c,r,offset=offset,loss=loss,td=td,injection=(0 if profile=='V1' else qinj))[0]
    flat=f(base*g);dark=f(np.zeros_like(base))
    actual=f(base*g*illum*(1-oc*contrast+rng.normal(0,.012,oc.shape)))
    # Window starts at a random phase. Interval estimate averages full intervals only.
    n=np.floor(actual*T+rng.random(oc.shape))
    count=n/T
    periods=1/np.maximum(actual,1e-10)
    frac=rng.normal(0,.02,oc.shape)/np.sqrt(np.maximum(n-1,1))
    dt=(rng.random(oc.shape)-rng.random(oc.shape))*10e-6/np.maximum(n-1,1)
    timed=np.where(n>=2,1/np.maximum(periods*(1+frac)+dt,1e-6),count)
    obs=timed if mode=='timing' else count
    cal=(flat-dark)*(1+rng.normal(0,.015,oc.shape))
    Z=np.clip((flat-obs)/np.maximum(cal,1/T),-1.,1.)
    if mode=='ideal':Z=oc
    # Spatial pattern and common-mode level. No true target distance or scene brightness in X.
    norm=Z-Z.mean(1,keepdims=True)
    X=np.column_stack([Z,norm/np.maximum(np.linalg.norm(norm,axis=1,keepdims=True),.02)])
    return X,(n>=2).mean(1),(power(actual) if profile!="V1" else np.full(len(oc),np.nan)),n.sum(1),(n==0).mean(1)
def predict(X,yy,folds,nf=5):
    pred=yy*0
    for j in range(nf):
        te=folds==j
        fit=ExtraTreesClassifier(n_estimators=70,max_features='sqrt',min_samples_leaf=3,random_state=14+j,n_jobs=1)
        fit.fit(X[~te],yy[~te]);pred[te]=fit.predict(X[te])
    return pred
def summary(code,kind,prof,T,mode,actual,pred,avail,P,counts,zero,ii,L='mix',d='mix',key=0):
    correct=(pred==actual)
    score=correct[ii].mean()
    # Examples for the same person travel together when computing uncertainty.
    ids,grp=np.unique(key[ii],return_inverse=True)
    means=np.bincount(grp,weights=correct[ii])/np.bincount(grp)
    se=np.std(means,ddof=1)/len(means)**.5
    return dict(design=code,source=kind,scenario=prof,window_ms=int(1000*T),decoder=mode,lux=L,distance_m=d,n=len(ids),views=ii.sum(),accuracy_pct=100*score,se_by_image_pct=100*se,full_interval_pct=100*avail[ii].mean(),quiet_pct=100*zero[ii].mean(),mean_uW=P[ii].mean(),p95_uW=np.percentile(P[ii],95),mean_events=counts[ii].mean(),**{'recall_'+k:100*correct[ii&(actual==j)].mean() for j,k in enumerate(['stand','wide','up','sit'])})
def study():
    bench=[];matrix=[];samples=[];prows=[]
    for kind in ['COCO','synthetic']:
        mask,y,folds=dataset(kind)
        # One independent placement for every shape in each of nine in-range cells.
        groups=np.array([(l,d) for l in (100,300,500) for d in (1.,2.,3.)])
        ix=np.tile(np.arange(len(y)),len(groups))
        yy=y[ix]; split=folds[ix]
        cases=np.repeat(groups,len(y),axis=0)
        rng=np.random.default_rng(2401)
        x=rng.uniform(-.30,.30,len(ix))
        h=rng.uniform(.465,.570,len(y))[ix]
        for code in designs:
            oc=render(mask,kind,code,cases[:,1],ix,x,h)
            if kind=='COCO':
                ids=np.arange(4)*int(len(y)/4)
                example=render(mask,kind,code,np.full(4,2.),ids,np.zeros(4),np.full(4,.515),depth=12)
                for i,arr in enumerate(example):samples.append(dict(code=code,mask_id=ids[i],**{'px'+str(j+1):v for j,v in enumerate(arr)},**{'px'+str(j+1):'' for j in range(len(arr),24)}))
            tests=[('nominal',t,m) for t in (.1,.25,.5) for m in ('count','timing')]+[('optics',.1,'ideal')]
            if kind=='COCO':
                tests+=[(p,.1,'timing') for p in ('lowContrast','shift','leaky','LIF','V1','220p','470p','2200p','10000p')]
                if code in 'EFG':tests+=[('PIN10k',.1,'timing')]
            for profile,T,mode in tests:
                cm=int(profile[:-1]) if profile.endswith('p') else None
                X,avail,P,total,zero=features(code,oc,cases,T,mode,profile,cm=cm)
                pred=predict(X,yy,split)
                add=lambda idx,l='mix',d='mix':bench.append(summary(code,kind,profile,T,mode,yy,pred,avail,P,total,zero,idx,l,d,ix))
                add(ix>=0)
                if profile=='nominal':
                    for l,d in groups:add((cases[:,0]==l)&(cases[:,1]==d),l,d)
                    for n,row in enumerate(confusion_matrix(yy,pred)):
                        matrix.append(dict(code=code,source=kind,window_ms=int(1000*T),decoder=mode,true_class=n,**dict(zip(['stand','wide','up','sit'],row))))
                    if mode=='timing' and kind=='COCO':
                        prows.extend([dict(code=code,window_ms=int(1000*T),mask_index=i,lux=int(l),distance=d,true=t,pred=p) for i,(l,d),t,p in zip(ix,cases,yy,pred)])
                if profile=='nominal' and T==.1 and mode=='timing':print(kind,code,round(100*(yy==pred).mean(),1),flush=True)
        save('pose',bench);save('confusions',matrix);save('examples',samples);save('predictions',prows)
if __name__=='__main__':
    with threadpool_limits(limits=1):study()
