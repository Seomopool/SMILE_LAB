"""Exploratory decoder. Train on photometric changes, test with new devices and placements.
Evaluate four known classes only. Score empty-room rejection separately. No threshold tuning.
"""
from robust import *
from sklearn.metrics import balanced_accuracy_score
def descriptor(X):
    d=X.shape[1]//2;nx=d//4
    v=X[:,:d]
    u=v-np.median(v,axis=1,keepdims=True)
    a=u.reshape(len(v),nx,4)
    row=a.mean(axis=2);col=a.mean(axis=1)
    high=a-a.mean(axis=2,keepdims=True)
    scale=np.maximum(.04,np.linalg.norm(u,axis=1))[:,None]
    # Both lighter and darker subjects appear in training. Include polarity-invariant features.
    return np.column_stack([X,abs(u)/scale,abs(row)/scale,abs(col)/scale,abs(high.reshape(u.shape))/scale])
def training(code,t,oc,oc2,oc3,cases):
    train=[]
    for i,(key,patch) in enumerate([('new device',oc),('new device',oc2),('brighter person',oc),('moving shadows',oc2),('off axis',oc3),('ambient drift',oc3),('dim contrast',oc),('threshold drift',oc2),('stale 300 lux',oc3),('brighter person',oc3)]):
        train.append(descriptor(trial(code,patch,cases,t,key,9302+i)[0]))
    return np.stack(train,axis=1)
def forest(f):
    return ExtraTreesClassifier(n_estimators=64,min_samples_leaf=4,max_features='sqrt',random_state=105+f,n_jobs=2)
def run():
    y,fold,cases,ix,place=geometry()
    rr=[]
    for code in 'HIAGCEDFB':
        oc=place(code,2401);oc2=place(code,992);oc3=place(code,930,w=.57)
        scene=place(code,301);wide=place(code,301,w=.60)
        for t in ([.1,.5] if code in 'HI' else [.5] if code=='G' else [.1]):
            xx=training(code,t,oc,oc2,oc3,cases)
            tests={}
            for what in ['new device','off axis','ambient drift','moving shadows','brighter person','stale 300 lux','dim contrast','one lane lost','empty','empty shadows']:
                patch=wide if what=='off axis' else np.zeros_like(scene) if 'empty' in what else scene
                zz=trial(code,patch,cases,t,'moving shadows' if what=='empty shadows' else what)[0]
                tests[what]=descriptor(zz)
            prob={k:np.zeros((len(y),4)) for k in tests}
            for f in range(5):
                tr=fold!=f;te=~tr
                fit=forest(f).fit(xx[tr].reshape(-1,xx.shape[-1]),np.repeat(y[tr],xx.shape[1]))
                for key,z in tests.items():prob[key][te]=fit.predict_proba(z[te])
            for key,a in prob.items():
                ok=(a.argmax(1)==y)
                clear=a.max(1)>=.60
                rr.append(dict(code=code,ms=int(1000*t),test=key,accuracy_pct=100*ok.mean() if 'empty' not in key else '',coverage_vote60_pct=100*clear.mean(),correct_if_vote60_pct=100*ok[clear].mean() if 'empty' not in key and clear.any() else ''))
            print(code,t,round(rr[-10]['accuracy_pct'],1),flush=True)
            save('augmentation',rr)
if __name__=='__main__':
    with threadpool_limits(limits=1):run()
