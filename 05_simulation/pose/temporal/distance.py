"""Controlled distance test. Positive velocities move away. All ranges in m."""
from learned import *
groups=[tuple(range(7)),(0,1,2,5),(0,5)]
def capture(targets,ranges,speed,seed):
    data=movie(8,ranges=ranges,speed=speed,seed=seed,targets=targets)
    reads=simulate(data,10,noise_seed=seed+111)[-1]
    return {t:norm(reads['timing'+str(t)]) for t in (100,500)}
def main():
    train,test=y[:1680],y[1680:]
    models={}
    for name,lo,hi in [('original',1.8,2.6),('wide',1.,5.)]:
        dist=np.random.default_rng(42).uniform(lo,hi,len(train))
        for t,A in capture(train,dist,0,537).items():
            for g in groups:
                keep=np.isin(train,g)
                models[name,t,g]=fit(A[keep],train[keep])
    with open(out/'distance.csv','w') as f:
        w=csv.writer(f); w.writerow(['distance_m_at_550ms','speed_mps','training','ms','seven','four','stand_seat',*labels])
        for speed in (0,-1,1):
            for z in ([.75,1,1.25,1.5,1.75,2,2.2,2.5,3,3.5,4,5,6] if not speed else [1.5,2.2,3,4]):
                for t,X in capture(test,np.full(len(test),z),speed,9801).items():
                    for name in ('original','wide'):
                        scores=[]
                        for g in groups:
                            A,W=models[name,t,g]
                            use=np.isin(test,g)
                            pred=np.array(g)[(kernel(X[use],A)@W)[:,g].argmax(1)]
                            ok=pred==test[use];scores.append(ok.mean())
                            if len(g)==7:recall=[ok[test==i].mean() for i in g]
                        w.writerow([z,speed,name,t,*np.round(100*np.array(scores+recall),2)])
                f.flush()
if __name__=='__main__': main()
