#!/usr/bin/env python3
"""Offline, four-class pose demo for qualified, non-overflow NE2 captures.
One target burst, >=2 s of dark and >=2 s of target-free bursts at matching illumination.
Run --demo for a simulated example. Linear mode is dependency-free on Python >=3.10.
"""
from pathlib import Path
import argparse,sys,math,json,statistics
from decode import parse,decode,OPTIONS
ROOT=Path(__file__).resolve().parents[1]
LABELS=['stand','arms wide','both up','sit-like']
def files(s):
    p=Path(s)
    if p.is_dir():return sorted(p.rglob('*.ne2'))
    if p.is_file():return [p]
    raise ValueError('missing capture '+str(p))
def readset(paths,code,single=False):
    n=OPTIONS[code];acc=[0.]*n;covered=0
    if single and len(paths)!=1:raise ValueError('expected one target burst')
    for path in paths:
        fr=parse(path.read_text())
        res,_,flags=decode(fr,code)
        if flags:raise ValueError('rejected '+path.name+' / '+', '.join(flags))
        covered+=fr.window
        for i,r in enumerate(res):
            acc[i]+=r['decoded_Hz']*fr.window
    if not paths or (not single and covered<2000000):raise ValueError('need at least 2 s for each reference')
    return [x/covered for x in acc],covered//1000
def rawfeat(obs,flat,dark,ms):
    v=[min(1.,max(-1.,(f-o)/max(1000./ms,f-d))) for o,f,d in zip(obs,flat,dark)]
    u=[x-sum(v)/len(v) for x in v];scale=max(.02,math.sqrt(sum(x*x for x in u)))
    return v+[x/scale for x in u]
def linear_score(features,model):
    v=[round(127*x) for x in features]+[127]
    w=model['weights'];assert len(v)==len(w)
    return [sum(x*row[i] for x,row in zip(v,w)) for i in range(4)]
def tree_score(feat,code,ms,augment=False):
    # Train locally from the bundled derived polygon masks. Does not deserialize untrusted models.
    sys.path.insert(0,str(ROOT/'scripts'))
    from robust import geometry,features,ExtraTreesClassifier
    from augment import descriptor,forest,training
    import numpy as np
    y,fold,cases,ix,place=geometry()
    t=ms/1000;oc=place(code,2401)
    if augment:
        xx=training(code,t,oc,place(code,992),place(code,930,w=.57),cases)
        fit=forest(0).fit(xx.reshape(-1,xx.shape[-1]),np.repeat(y,xx.shape[1]))
        return fit.predict_proba(descriptor(np.array([feat])))[0].tolist()
    X=features(code,oc,cases,t,'timing','nominal')[0]
    clf=ExtraTreesClassifier(n_estimators=70,max_features='sqrt',min_samples_leaf=3,random_state=14,n_jobs=2)
    return clf.fit(X,y).predict_proba([feat])[0].tolist()
def run():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--demo',choices=['stand','wide','up','sit','empty'])
    p.add_argument('--code',choices=OPTIONS)
    p.add_argument('--dark',type=Path);p.add_argument('--flat',type=Path);p.add_argument('--sample',type=Path)
    p.add_argument('--method',choices=['linear','trees','augmented'],default='linear')
    args=p.parse_args()
    if args.demo:
        if args.code or args.dark or args.flat or args.sample:p.error('choose demo or explicit captures')
        ex=ROOT/'acquisition/examples'
        args.dark=ex/'dark';args.flat=ex/'flat';args.code='I';args.sample=ex/(args.demo+'.ne2')
        print('Simulated option I, 500 ms, 300 lx, 2 m. Target:',args.demo)
    if not all([args.dark,args.flat,args.sample,args.code]):p.error('use --code, --dark, --flat and --sample together')
    paths=[files(f) for f in (args.dark,args.flat,args.sample)]
    flatpaths=[p.resolve() for group in paths for p in group]
    if len(set(flatpaths))!=len(flatpaths):p.error('use disjoint reference and target captures')
    code=args.code
    dark,_=readset(paths[0],code);flat,_=readset(paths[1],code);obs,ms=readset(paths[2],code,True)
    if any(f-d<1 for f,d in zip(flat,dark)):raise SystemExit('REJECT • dark or blind pixel in flat field')
    z=rawfeat(obs,flat,dark,ms)
    vmax=max(z[:len(obs)]);vmin=min(z[:len(obs)])
    print('Calibrated contrast by physical diode, in front-view order')
    for j in range(0,len(obs),4):print(' '.join(f'{x:+6.2f}' for x in z[j:j+4]))
    if vmax-vmin<.08:raise SystemExit('REJECT • small spatial contrast. Check occupancy and lighting.')
    if args.method=='linear':
        params=json.loads((ROOT/'acquisition/linear.json').read_text())
        scores=linear_score(z,params[code+str(ms)])
        print('Integer scores',scores)
    else:
        scores=tree_score(z,code,ms,args.method=='augmented')
        print('Vote shares',','.join('%.3f'%x for x in scores))
        if max(scores)<.6:print('Low support under the exploratory 60% gate. Abstain on a real decision.')
    print('Highest of four proxy classes:',LABELS[scores.index(max(scores))])
    print('Assumes one person. No validated empty-scene rejection or hardware accuracy.')
if __name__=='__main__':run()
