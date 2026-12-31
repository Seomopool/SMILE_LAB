"""Nested cross layout. Reuse timing and learning pipeline at higher density."""
from distance import *
dims=[8,10,12,16]
offsets=[(0,0),(30,0),(-30,0),(0,30),(0,-30)]
def frames(n,targets,dist,seed):
    op=optics(n,8,2.4,512)
    parts={100:[],500:[]}
    for i,off in enumerate(offsets):
        data=movie(n,ranges=dist,seed=seed,targets=targets,offset_cm=off,optical_model=op)
        reads=simulate(data,10,noise_seed=seed+111+i*101)[-1]
        for t in parts:
            parts[t].append(reads['timing'+str(t)])
            yield i+1,t,norm(np.hstack(parts[t]))
def main():
    train,test=y[:1680],y[1680:]
    dist=np.random.default_rng(42).uniform(1,5,len(train))
    for n in dims:
        models={}
        for k,t,A in frames(n,train,dist,537):
            for g in groups[:2]:
                mask=np.isin(train,g)
                models[k,t,g]=fit(A[mask],train[mask])
        with open(out/f'density{n}.csv','w') as f:
            w=csv.writer(f);w.writerow(['side','nodes','channels','range_m','ms','seven','four','sensor_uW_est'])
            for z in [2.2,3,4,5,1.5]:
                for k,t,X in frames(n,test,np.full(len(test),z),9801):
                    scores=[]
                    for g in groups[:2]:
                        A,W=models[k,t,g]; mask=np.isin(test,g)
                        pred=np.array(g)[(kernel(X[mask],A)@W)[:,g].argmax(1)]
                        scores.append((pred==test[mask]).mean())
                    w.writerow([n,k,k*n*n,z,t,*np.round(100*np.array(scores),2),round(12.15*k*n*n/16,1)])
                f.flush()
                print(n,z,flush=True)
if __name__=='__main__':
    if len(sys.argv)>1:dims=list(map(int,sys.argv[1:]))
    main()
