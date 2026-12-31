"""TEST24 synthetic fixture tests for all recommended populations. No serial or instruments."""
import tempfile,sys,math,csv
from qualify import test,root,OPTIONS
from pathlib import Path
from collections import defaultdict
def record(p,fs,high=40):
    toggles=defaultdict(int)
    for i,f in enumerate(fs):
        if f==0:continue
        t=1000+32*i
        while t<500000:
            stamp=round(t/4)*4
            if stamp<500000:toggles[stamp]|=1<<i
            if stamp+high<500000:toggles[stamp+high]|=1<<i
            t+=1e6/f
    state=0;a=['NE2,500000,0,%d,124999,4,0'%len(toggles)]
    for t,k in sorted(toggles.items()):
        state^=k;a.append('%d,%X'%(t,state))
    p.write_text('\n'.join(a+['END'])+'\n')
with tempfile.TemporaryDirectory() as tmp:
    files=[Path(tmp)/(str(j)+'.ne2') for j in range(4)]
    for k,n in OPTIONS.items():
        for fn in files:record(fn,[0]*n)
        m=test(files,k,500,'DNP')
        assert all(x['channel_issues'] for x in m)
        z=test(files,k,10,'DNP')
        assert not any(x['channel_issues'] or x['burst_issues'] for x in z)
        freq=m[0]['nominal_Hz']
        for fn in files:record(fn,[freq]*n)
        m=test(files,k,500,'DNP')
        assert not any(x['channel_issues'] or x['burst_issues'] for x in m)
        for fn in files:record(fn,[0]+[freq]*(n-1))
        m=test(files,k,500,'DNP')
        assert [int(bool(x['channel_issues'])) for x in m]==[1]+[0]*(n-1)
        for fn in files:record(fn,[freq]*n,20)
        m=test(files,k,500,'DNP')
        assert all('under 30' in x['channel_issues'] for x in m)
        print('TEST24   %s    %2d lanes   %.2f Hz   five simulated cases passed'%(k,n,freq))

