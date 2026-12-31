"""Screen additional SFH masks only on a separate synthetic sample.
Selection rule is in pick(). The COCO proxy labels are not used for selection.
"""
from pose import *
from itertools import product
from threadpoolctl import threadpool_limits
def pick():
    n=100;rng=np.random.default_rng(67029);arr=[]
    for k in (0,1,2,5):
        for j in range(n):
            im,_,_=simulate.scene(k,rng);rr,cc=np.nonzero(im)
            mid=int((cc.min()+cc.max())/2)
            arr.append(np.pad(im,((0,0),(200,200)))[:,200+mid-150:200+mid+150])
    masks=np.asarray(arr);labels=np.repeat(np.arange(4),n)
    ix=np.tile(np.arange(4*n),3)
    y=labels[ix];split=np.tile(np.arange(n)%5,12);test=split==0
    distances=rng.choice([1.,2.,3.],size=len(ix))
    cases=np.column_stack([np.repeat([100,300,500],n*4),distances])
    x=rng.uniform(-.30,.30,len(ix));h=np.full_like(x,.515)
    store=[];best=None
    # Custom narrow apertures share the existing head, root cut, pitch and fasteners.
    for dx,dy,a in product([.14,.18,.22,.26,.30],[.18,.22,.26,.30],[1.6,2.,2.35,2.65,2.95]):
        if (2.2+7.5*dy-a)<.55 or (2.3+7.5*dx-a)<.55:continue
        p=(7.5,a,a,dx,dy)
        designs['screen']=('S16','fan',p,1000)
        oc=render(masks,'synthetic','screen',distances,ix,x,h,7)
        for cm in (470,1000,2200):
            event=[];acc=[];dim=[];power1=0
            for t in [.1,.5]:
                X,av,power1,ev,quiet=features('screen',oc,cases,t,'timing','nominal',seed=256,cm=cm)
                model=ExtraTreesClassifier(n_estimators=32,max_features='sqrt',min_samples_leaf=3,random_state=1,n_jobs=1)
                pr=model.fit(X[~test],y[~test]).predict(X[test])
                match=(pr==y[test]);acc.append(100*match.mean())
                dim.append(100*match[cases[test,0]==100].mean());event.append(av[test].mean())
            rec=dict(depth_mm=p[0],opening_mm=a,dx=dx,dy=dy,pF=cm,rail_uW=power1.mean(),acc_100=acc[0],acc_500=acc[1],dim_100=dim[0],dim_500=dim[1],interval_100_pct=event[0]*100,interval_500_pct=event[1]*100)
            store.append(rec)
    # Pick the lowest estimated rail power above both screens, with 0.02 uW resolution.
    valid=[r for r in store if r['acc_100']>=85 and r['acc_500']>=91 and r['dim_500']>=88 and r['interval_500_pct']>=95]
    valid.sort(key=lambda r:(round(r['rail_uW']*50),-r['acc_100']-r['acc_500'],-r['dim_100']))
    # No member passed the 91% screen on this sample. Exploratory fallback:
    # maximize the sum of two windows and 0.25 x dim-100, then re-use that
    # same mask at the largest capacitance. Evaluate separately on COCO.
    lead=valid[0] if valid else max(store,key=lambda r:r['acc_100']+r['acc_500']+.25*r['dim_100'])
    for r in store:
        r['strict_screen']=int(r in valid)
        r['selected']=('H' if r['pF']==470 else 'I' if r['pF']==2200 else 'mid') if all(r[z]==lead[z] for z in ('opening_mm','dx','dy')) else ''
    print('paired mask',lead)
    for r in valid[:5]:print(r)
    print('screens',len(store),'passing',len(valid))
    save('mask_screen',store)
if __name__=='__main__':
    with threadpool_limits(limits=1):pick()
