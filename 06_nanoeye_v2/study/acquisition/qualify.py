#!/usr/bin/env python3
"""Offline screening of a TEST24 burst. No electrical instrument control.
Provide one input file or a directory containing repeated .ne2 files.
"""
from pathlib import Path
from statistics import median
from decode import parse,decode,OPTIONS
import csv,sys,argparse
root=Path(__file__).resolve().parents[1]
def test(group,code,inj,shunt):
    def rows(path):
        with path.open(encoding='utf-8-sig') as inp:return list(csv.DictReader(inp))
    bill=rows(root/'parts'/('Option_'+code+'.csv'))
    cap=next(r for r in bill if r['group'].startswith('CORE') and 'C1' in r['ref'].split() and int(r['fit']))
    C={'GRM1885C1H102JA01D':'1000','GRM1885C1H222JA01D':'2200','GRM1885C1H471JA01D':'470'}[cap['mpn']]
    row=next(r for r in rows(root/'data/fixture.csv') if r['Vinj_mV']==str(inj) and r['Rsh_Mohm']==shunt and r['Cext_pF']==C)
    n=OPTIONS[code];audit=[];status=[];obs=[[] for _ in range(n)];wt=[[] for _ in range(n)];counts=[0]*n
    total=0
    for path in group:
        fr=parse(path.read_text());rec,_,flags=decode(fr,code)
        total+=fr.window
        if flags:status.extend([str(path.name)+' / '+x for x in flags])
        for j,r in enumerate(rec):
            obs[j].append(float(r['decoded_Hz']));counts[j]+=r['rises']
            if r['min_high_us']!='':wt[j].append(r['min_high_us'])
    if not total:raise ValueError('no bursts')
    if total<2e6:status.append('need at least 2 s total acquisition')
    rmin=float(row['low_Hz']);rmax=float(row['high_Hz'])
    for j in range(n):
        o=median(obs[j]);issues=[]
        # Timing mode. Nominal screens are expanded by 5% plus one count at 500 ms.
        if rmax==0 and counts[j]:issues+=['nonzero rises']
        if rmin>0 and (counts[j]<3 or o<max(0,rmin*.95-2)):issues+=['low or missing']
        if rmax>0 and o>rmax*1.05+2:issues+=['high rate']
        if rmin>0 and not wt[j]:issues+=['missing complete pulse']
        if wt[j] and min(wt[j])<30:issues+=['high under 30 us']
        audit.append(dict(channel=j+1,code=code,Cext_pF=C,inj_mV=inj,shunt_Mohm=shunt,n_bursts=len(group),
               total_ms=total/1000,nominal_Hz=round(float(row['nominal_Hz']),4),model_low=round(rmin,4),model_high=round(rmax,4),
               observed_median_Hz=round(o,3),rises=counts[j],min_high_us=min(wt[j]) if wt[j] else '',channel_issues=' / '.join(issues),burst_issues=' / '.join(status)))
    return audit
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('--code',required=True,choices=OPTIONS)
    p.add_argument('--mv',required=True,type=int,choices=[0,10,50,100,200,300,500,800,1000])
    p.add_argument('--shunt',default='DNP',choices=['DNP','51'])
    p.add_argument('--out',type=Path)
    args=p.parse_args();p=args.source
    files=sorted(p.rglob('*.ne2')) if p.is_dir() else [p]
    audit=test(files,args.code,args.mv,args.shunt)
    if args.out:
        with args.out.open('x',newline='') as f:
            w=csv.DictWriter(f,list(audit[0]));w.writeheader();w.writerows(audit)
    ok=True
    for r in audit:
        flags=' / '.join(s for s in [r['channel_issues'],r['burst_issues']] if s)
        print('%2d  %8.3f Hz   %s'%(r['channel'],r['observed_median_Hz'],flags or 'no rate or timing flags'))
        if flags:ok=False
    print('Software screening only. Check VTH, reset, leakage, supply current and pulse losses on independent equipment.')
    if not ok:raise SystemExit(2)
if __name__=='__main__':cli()

