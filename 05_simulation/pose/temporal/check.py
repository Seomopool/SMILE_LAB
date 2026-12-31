from run import *
# Deterministic optical field, constant drive. A 500 ms window must yield the
# floor or ceiling of the expected event total, including carried reset state.
for cm in [100,10,1]:
    G=np.linspace(.01,.028,16)
    B=G*(drive(134.75)-drive(3.75)); D=drive(dark)
    shape=(120,16)
    data=G,np.full((11,*shape),.4),np.full((120,1),.6),None
    e,v,x=simulate(data,cm,drift=0,jitter=0,scan=1e-8)
    f=(B*.76+D)*100/cm
    expected=.5*f/(1+.00185*f)
    assert np.max(abs(x['timing500']-.24))<1e-5
    assert np.all((x['count500']>=-1)&(x['count500']<=1))
    flux=(D+B*(1-x['count500']))*100/cm
    counts=.5*flux/(1+.00185*flux)
    good=abs(x['count500'])<.999
    assert good.any() and np.all(abs(counts[good]-np.broadcast_to(expected,shape)[good])<1+1e-9)
    assert np.max(abs(counts[good]-np.rint(counts[good])))<1e-8
    print(cm,v,e.mean(),abs(x['timing500']-.24).max())
