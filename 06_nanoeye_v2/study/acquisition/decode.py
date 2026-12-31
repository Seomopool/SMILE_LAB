#!/usr/bin/env python3
"""Decode one GIGA burst, without connecting to USB unless --port was requested.
Only Python >=3.10 is needed for files. Live capture also needs pyserial.
"""
import csv
import argparse
from pathlib import Path
from statistics import median
import time
from dataclasses import dataclass
ROOT=Path(__file__).resolve().parent.parent
OPTIONS={"A":16,"B":16,"C":24,"D":24,"E":16,"F":16,"G":16,"H":16,"I":16}
COMMAND={100:"1",250:"2",500:"5"}
@dataclass
class Frame:
    window:int
    initial:int
    changes:list
    polls:int
    max_gap:int
    dropped:int
def parse(text):
    x=text.strip().splitlines()
    if len(x)<2 or x[-1]!="END":
        raise ValueError("partial or unterminated burst")
    a=x[0].split(',')
    if len(a)!=7 or a[0]!="NE2":raise ValueError("expected NE2 header")
    w,init,n,p,g,overflow=int(a[1]),int(a[2],16),*map(int,a[3:])
    if w not in (100000,250000,500000) or not 0<=init<2**24 or not (0<=n<=12288 and p>0 and g>0 and overflow>=0 and p>=n+overflow) or p*g+g<w:
        raise ValueError("impossible header fields")
    if len(x)!=n+2:raise ValueError("record count mismatch")
    prev=init;t0=0;changes=[]
    for item in x[1:-1]:
        t,b=item.split(',')
        t=int(t);b=int(b,16)
        if t<t0 or t>=w or b==prev or not 0<=b<2**24:
            raise ValueError("invalid change")
        changes.append((t,b));prev=b;t0=t
    return Frame(w,init,changes,p,g,overflow)
def decode(fr,code,limit=10):
    """Expand changed bit masks into coincident edges. Ignore partial pulses for widths."""
    n=OPTIONS[code]
    with (ROOT/'data'/'end_to_end.csv').open() as fd:
        pins={int(r["channel"]):r for r in csv.DictReader(fd) if r['code']==code}
    issues=[]
    if fr.dropped:issues.append("capture overflow")
    if fr.max_gap>limit:issues.append("gap exceeds qualification setting")
    state=fr.initial;ups=[[] for i in range(24)];wid=[[] for i in range(24)]
    edges=[];res=[]
    if state>>n:issues.append("unexpected input on spare channel")
    for t,b in fr.changes:
        delta=b^state; state=b
        if b>>n and "unexpected input on spare channel" not in issues:issues.append("unexpected input on spare channel")
        while delta:
            lsb=delta&-delta;i=lsb.bit_length()-1;delta^=lsb
            rising=bool(state&lsb)
            if rising:ups[i].append(t)
            elif ups[i]:wid[i].append(t-ups[i][-1])
            k=pins.get(i+1,{})
            edges.append(dict(t_us=t,channel=i+1,GIGA_D=i+22,scene_row=k.get('scene_row',''),scene_col=k.get('scene_col',''),edge=int(rising)))
    for i in range(n):
        k=pins[i+1]
        intervals=len(ups[i])-1
        span=ups[i][-1]-ups[i][0] if intervals>=1 else 0
        if intervals>0 and not span:issues.append(f'channel {i+1} timing ambiguity')
        if wid[i] and min(wid[i])<3*fr.max_gap:issues.append(f'channel {i+1} insufficient width margin')
        if (fr.initial&state&(1<<i)) and not ups[i]:issues.append(f'channel {i+1} held high')
        fcount=len(ups[i])*1e6/fr.window
        res.append(dict(code=code,channel=i+1,GIGA_D=i+22,scene_row=int(k['scene_row']),scene_col=int(k['scene_col']),
           rises=len(ups[i]),count_Hz=fcount,intervals=max(0,intervals),
           decoded_Hz=intervals*1e6/span if span else fcount,source='interval' if span else 'count',
           first_rise_us=ups[i][0] if ups[i] else '',median_high_us=median(wid[i]) if wid[i] else '',
           min_high_us=min(wid[i]) if wid[i] else '',initial_high=(fr.initial>>i)&1,final_high=(state>>i)&1))
    for item in res:item['capture_qualified']=int(not issues)
    return res,edges,issues
def acquire(port,ms):
    import serial
    # Single operator-selected board/port. Do not scan or choose a device by proximity.
    with serial.Serial(port,115200,timeout=2) as ser:
        time.sleep(2);ser.reset_input_buffer();ser.write(COMMAND[ms].encode('ascii'))
        buf=[];start=time.monotonic()
        while time.monotonic()-start<35 and len(buf)<12291:
            line=ser.readline().decode('ascii').strip()
            if not line:continue
            buf.append(line)
            if line=='END':return '\n'.join(buf)+'\n'
        raise RuntimeError('missing END')
def run():
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument('--input',type=Path);g.add_argument('--port')
    p.add_argument('--code',choices=tuple(OPTIONS),required=True)
    p.add_argument('--ms',type=int,choices=tuple(COMMAND),default=100,help='live only')
    p.add_argument('--out',type=Path,help='new directory for raw trace, edges and rates')
    p.add_argument('--limit-us',type=int,default=10,help='maximum interpoll gap allowed in this screening')
    args=p.parse_args()
    if args.port and not args.out:p.error("use --out to save a live acquisition")
    if args.limit_us<1:p.error('invalid gap')
    if args.out:args.out.mkdir(parents=True,exist_ok=False)
    data=args.input.read_text() if args.input else acquire(args.port,args.ms)
    if args.out:(args.out/'burst.ne2').write_text(data)
    fr=parse(data)
    if args.port and fr.window!=args.ms*1000:raise ValueError('wrong duration')
    res,edges,issues=decode(fr,args.code,args.limit_us)
    print('%d us, %d changes, %d polls, worst poll gap %d us, %d dropped'%(fr.window,len(fr.changes),fr.polls,fr.max_gap,fr.dropped))
    print('Scene view in Hz. c indicates count-only fallback.')
    table=sorted(res,key=lambda row:(row['scene_row'],row['scene_col']))
    for k in range(0,len(res),4):print(" ".join(f"{r['decoded_Hz']:8.2f}{'c' if r['source']=='count' else ' '}" for r in table[k:k+4]))
    if args.out:
        for file,rr in [('edges',edges),('rates',res)]:
            with (args.out/(file+'.csv')).open('w',newline='') as fh:
                wr=csv.DictWriter(fh,list(rr[0]) if rr else ['t_us','channel','GIGA_D','scene_row','scene_col','edge'])
                wr.writeheader();wr.writerows(rr)
        (args.out/'quality.txt').write_text('\n'.join(issues or ['No software screening flags. Bench qualification remains necessary.'])+'\n')
    if issues:raise SystemExit("REJECT • "+' / '.join(issues))
    print('No software screening flags. Check pulse widths and losses against an independent instrument.')
if __name__=='__main__':run()
