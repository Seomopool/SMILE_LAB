"""Co-registered samples from parallel cameras. Offset pairs in cm, x right, y up."""
from distance import *
views={'C':(0,0),'N':(4,0),'R':(30,0),'F':(80,0),'U':(0,40)}
def capture_views(target,dist,seed):
    signals={}
    for name,offset in views.items():
        data=movie(8,ranges=dist,seed=seed,targets=target,offset_cm=offset)
        for key,noise in [(name,111 if name=='C' else 222 if name!='U' else 333)]+([('B',222)] if name=='C' else [])+([('S',111)] if name=='R' else []):
            reads=simulate(data,10,noise_seed=seed+noise)[-1]
            signals[key]={t:reads['timing'+str(t)] for t in (100,500)}
    for t in (100,500):
        for name in ['C','CB','CBstack','CN','CR','CF','CU','CRU','CS']:
            x=[signals[k][t] for k in name.removesuffix("stack")]
            yield t,name,norm(np.mean(x,axis=0) if name=='CB' else np.hstack(x))
def main():
    train,test=y[:1680],y[1680:]
    dist=np.random.default_rng(42).uniform(1,5,len(train))
    models={}
    for t,name,A in capture_views(train,dist,537):
        for g in groups:
            mask=np.isin(train,g)
            models[t,name,g]=fit(A[mask],train[mask])
    with open(out/'multi.csv','w') as f:
        w=csv.writer(f);w.writerow(['distance','ms','views','seven','four','binary',*labels])
        for z in [1,1.5,2.2,3,4,5]:
            for t,name,X in capture_views(test,np.full(len(test),z),9801):
                scores=[]
                for g in groups:
                    A,W=models[t,name,g]; mask=np.isin(test,g)
                    pred=np.array(g)[(kernel(X[mask],A)@W)[:,g].argmax(1)]
                    ok=pred==test[mask];scores.append(ok.mean())
                    if len(g)==7:recall=[ok[test==i].mean() for i in g]
                w.writerow([z,t,name,*np.round(100*np.array(scores+recall),2)])
            f.flush()
if __name__=='__main__':main()
