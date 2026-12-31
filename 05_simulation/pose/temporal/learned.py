"""Fixed quadratic kernel ridge model. Train only on nominal data, evaluate on other conditions."""
from run import *
def norm(x):return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-9)
def features(X):
    a=norm(X['timing100'])
    hist=X['history400'].reshape(len(y),4,-1)
    # Single common scale for the trajectory to preserve relative changes.
    raw=hist/np.array([1,.55,.25,.15])[None,:,None]
    delta=(raw[:,:1]-raw[:,1:]).reshape(len(y),-1)
    return dict(count100=norm(X["count100"]),endpoint=a,trajectory=np.hstack((a,.55*norm(delta),.5*norm(X['timing300_motion']))),
                hold500=norm(X['timing500']))
def kernel(a,b):return (1+a@b.T)**2
def fit(A,Y):
    gram=kernel(A,A)
    return A,np.linalg.solve(gram+.1*np.eye(len(gram)),np.eye(K)[Y])
def main():
    cut=1680
    with open(out/'learned.csv','w') as fp:
        w=csv.writer(fp); w.writerow(['side','Cm_nF','test','decoder','seven','four','binary','changed_seven','unchanged_seven',*labels])
        for n in (8,4):
            data=movie(n); changed=data[-1]!=y
            for cm in (10,1,100):
                models={}
                for case in ['nominal','dim','lowContrast','drifting','slowScan','stable','loss1nA','reset2pct','reset5pct']:
                    if cm==100 and case!='nominal': continue
                    X=features(simulate(data,cm,**cases[case])[-1])
                    for name,a in X.items():
                        if cm==100 and name in ("endpoint","trajectory"):continue
                        scores=[]
                        for g in (tuple(range(K)),(0,1,2,5),(0,5)):
                            mask=np.isin(y,g); train=mask & (np.arange(len(y))<cut); test=mask & ~train
                            key=(name,g)
                            if case=='nominal':models[key]=fit(a[train],y[train])
                            A,W=models[key]
                            pred=np.array(g)[(kernel(a[test],A)@W)[:,g].argmax(1)]
                            ok=pred==y[test]
                            scores.append(ok.mean())
                            if len(g)==K:
                                diff=changed[test]
                                extra=[ok[diff].mean(),ok[~diff].mean()]+[ok[y[test]==k].mean() for k in g]
                                if case=='nominal':
                                    M=np.eye(K,dtype=int)[y[test]].T@np.eye(K,dtype=int)[pred]
                                    np.savetxt(out/f'ridge_{n}x{n}_{cm}nF_{name}.csv',M,delimiter=',',fmt='%d',header=','.join(labels),comments='')
                        w.writerow([n,cm,case,name,*np.round(np.array(scores+extra)*100,2)])
                    fp.flush()
if __name__=='__main__': main()
