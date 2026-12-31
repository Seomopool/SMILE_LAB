"""Fixed and growing channel count lensless comparison, fixed frontal poses."""
from distance import *
def mosaic(n,pitch,interleave,k):
    b,s,w=optics(n,8,2.4,512)
    rays=[]
    for i in range(k*k):
        offset=np.array([i%k,i//k])-(k-1)/2
        v=s+.15*offset if interleave else s
        rays.append((b+pitch*offset,v,(2.4/8)**2/np.pi/(1+(v*v).sum(2))**2))
    return tuple(np.concatenate(a) for a in zip(*rays))
def read(opt,targets,dist,seed):
    data=movie(8,ranges=dist,seed=seed,targets=targets,optical_model=opt)
    X=simulate(data,10,noise_seed=seed+111)[-1]
    return {t:norm(X['timing'+str(t)]) for t in (100,500)}
def main(expand=False):
    train,test=y[:1680],y[1680:]
    dist=np.random.default_rng(42).uniform(1,5,len(train))
    with open(out/('larger.csv' if expand else 'distributed.csv'),'w') as f:
        w=csv.writer(f); w.writerow(['nodes','side','spacing_m','interleaved','range_m','ms','seven','four','binary'])
        configs=[(8,0,False),(4,.06,False),(4,.30,False),(4,.06,True),(2,.06,False),(2,.06,True),(4,.30,True)]
        for n,pitch,interleave,k in ([(4,.30,False,k) for k in [1,3,4]] if expand else [(n,p,i,8//n) for n,p,i in configs]):
            opt=mosaic(n,pitch,interleave,k)
            models={}
            for t,A in read(opt,train,dist,537).items():
                for g in groups:
                    mask=np.isin(train,g)
                    models[t,g]=fit(A[mask],train[mask])
            for z in [1.5,2.2,3,4,5]:
                for t,X in read(opt,test,np.full(len(test),z),9801).items():
                    scores=[]
                    for g in groups:
                        A,W=models[t,g]; mask=np.isin(test,g)
                        pred=np.array(g)[(kernel(X[mask],A)@W)[:,g].argmax(1)]
                        scores.append((pred==test[mask]).mean())
                    w.writerow([k*k,n,pitch,int(interleave),z,t,*np.round(100*np.array(scores),2)])
            f.flush()
if __name__=='__main__':main('--expand' in sys.argv)
