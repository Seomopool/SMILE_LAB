"""Generate simulated instrument records for code I and verify the complete computer pipeline."""
from model import *
import json,sys
from PIL import Image
from collections import defaultdict
from tempfile import TemporaryDirectory
import subprocess
sys.path.insert(0,str(BASE/'acquisition'))
from pose_estimate import rawfeat,linear_score,LABELS
from decode import parse, decode
from pose import simulate,render
out=BASE/'acquisition'/'examples'
def burst(rate,path,seed):
    rng=np.random.default_rng(seed);duration=500000;states=defaultdict(int)
    init=0
    for ch,f in enumerate(rate):
        if f<=0:continue
        period=1e6/f
        start=rng.random()*period-period
        while start<duration:
            t=round(start/4)*4;a=t+40;mask=1<<ch
            if 0<=t<duration:states[t]^=mask
            if 0<=a<duration:states[a]^=mask
            if t<0 and a>=0:init|=mask
            start+=period*(1+rng.normal(0,.008))
    w=init;lines=['NE2,500000,%X,%d,124999,4,0'%(init,len(states))]
    for t,m in sorted(states.items()):
        w^=m;lines+=['%d,%X'%(t,w)]
    data='\n'.join(lines+['END'])+'\n'
    fr=parse(data);res,_,flags=decode(fr,'I')
    assert not flags
    path.write_text(data)
    return [r['decoded_Hz'] for r in res]
def fixtures():
    rng=np.random.default_rng(758)
    for key in ['flat','dark']:(out/key).mkdir(parents=True,exist_ok=True)
    I=light('I',300,.30)
    for i in range(4):
        burst(rate('I',I),out/'flat'/('%d.ne2'%i),i+41)
        burst(np.zeros(16),out/'dark'/('%d.ne2'%i),i+56)
    burst(rate('I',I),out/'empty.ne2',500)
    for i,(k,key) in enumerate(zip([0,1,2,5],['stand','wide','up','sit'])):
        a,_,_=simulate.scene(k,rng);rr,cc=np.nonzero(a);x=int((cc.min()+cc.max())*.5)
        masks=np.pad(a,((0,0),(200,200)))[:,200+x-150:200+x+150][None,...]
        oc=render(masks,'synthetic','I',np.array([2.]),np.array([0]),np.array([.0]),np.array([.515]),depth=11)
        burst(rate('I',I*(1-.62*oc[0])),out/(key+'.ne2'),400+i)
def export():
    source=BASE/'acquisition';models=json.loads((source/'linear.json').read_text())
    vec=json.loads((BASE/'checks/vectors.json').read_text())
    c=['#pragma once','#include <stdint.h>',
       '// Each input is in physical channel order. Quantize the two feature blocks',
       '// with nearest-even rounding x127, append 127 for bias. Do not include raw rates.',
       '// See pose_estimate.rawfeat. Choose a single array for an embedded build.',
       'template <int N> static inline int ne2_class(const int8_t (&x)[N],const int16_t (&w)[N][4]){',
       '  int32_t a[4]={0,0,0,0}; int best=0;',
       '  for(int k=0;k<N;++k)for(int t=0;t<4;++t)a[t]+=(int32_t)x[k]*w[k][t];',
       '  for(int t=1;t<4;++t)if(a[t]>a[best])best=t;',
       '  return best;',
       '}']
    for name,model in models.items():
        w=model['weights']
        c+=['static constexpr int16_t NE2_'+name+'['+str(len(w))+'][4]={',*['  {'+','.join(map(str,row))+'},' for row in w],'};']
    (source/'linear.h').write_text('\n'.join(c)+'\n')
    unit=['#include "linear.h"','#include <cassert>','int main(){']
    for row in vec:
        key=row['id'];m=models[key]
        x=rawfeat(row['hz'],row['flat'],row['dark'],m['ms'])
        v=[round(xx*127) for xx in x]+[127]
        score=linear_score(x,m);assert score.index(max(score))==row['pred']
        unit+=['{const int8_t x[]={'+','.join(map(str,v))+'}; assert(ne2_class(x,NE2_'+key+')=='+str(row['pred'])+');}']
    with TemporaryDirectory() as tmp:
        name=Path(tmp)/'unit.cpp';name.write_text('\n'.join(unit+['}']))
        subprocess.run(['c++','-std=c++17','-I',str(source),str(name),'-o',str(name.parent/'unit')],check=True)
        subprocess.run([str(name.parent/'unit')],check=True)
    print('Passed',len(vec),'Python / C++ classifier vectors in',len(models),'options × windows')
    for s in ['stand','wide','up','sit','empty']:
        v=subprocess.run([sys.executable,str(source/'pose_estimate.py'),'--demo',s],capture_output=True,text=True)
        if s=='empty':assert 'REJECT' in v.stderr
        else:assert v.returncode==0
        print(v.stdout.strip(),v.stderr.strip())
if __name__=='__main__':fixtures();export()
