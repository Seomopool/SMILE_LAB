"""Independent vector-geometry net continuity, clearances, drill and interface audit.
Checks the unpoured copper (does not depend on pours). Re-read from output files.
"""
from boards import *
from shapely import Point,LineString,box,STRtree
from collections import defaultdict,Counter
import csv
def copper(b):
    return json.loads((DIR/b.name/'copper.json').read_text())
def viadim(b):
    return (.5,.30) if b.name=='V24' else (.55,.30)
def shape(p):
    if p.shape=='circle':return Point(p.x,p.y).buffer(p.w/2,quad_segs=48)
    return box(p.x-p.w/2,p.y-p.h/2,p.x+p.w/2,p.y+p.h/2)
def check(b,tracks=None,quiet=False):
    geometry=[];which=[];layers=[];net=[];padmap={};length=defaultdict(float)
    cnt=Counter();drills=[];errors=[]
    def add(q,obj,n,ly):
        geometry.append(q);which.append(obj);net.append(n);layers.append(set(range(4)) if ly==-1 else {ly})
        return len(which)-1
    for c in b.components:
        for p in c.actual():
            name=f'{c.ref}.{p.n}';sh=shape(p)
            padmap[name]=add(sh,name,p.net or 'nc_'+name,(-1 if p.drill else (0 if c.side=='F' else 3)))
            if p.drill:drills.append((p.x,p.y,p.drill,name))
    for i,(x,y,d,r) in enumerate(b.holes):
        add(Point(x,y).buffer(d/2,quad_segs=48),f'HOLE{i}',f'fix{i}',-1)
        drills.append((x,y,d,'H'+str(i)))
    traces=copper(b) if tracks is None else tracks
    for i,(name,l,x,y,*z) in enumerate(traces):
        if l<0:
            od,d=viadim(b)
            add(Point(x,y).buffer(od/2,quad_segs=48),'via'+str(i),name,-1)
            drills.append((x,y,d,'via'+str(i)))
            cnt[name]+=1
        else:
            line=LineString([(x,y),tuple(z)])
            add(line.buffer(.080,quad_segs=24),'trace'+str(i),name,l)
            length[name]+=line.length
    tree=STRtree(geometry)
    parent=list(range(len(which)))
    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]];i=parent[i]
        return i
    gap=1e6;vpgap=1e6;mindrill=1e6
    for i,q in enumerate(geometry):
        l,t,u,v=q.bounds
        if min(l+b.w/2,t+b.h/2,b.w/2-u,b.h/2-v)<.3-1e-5:errors.append(['edge',which[i]])
        for j in tree.query(q,predicate='dwithin',distance=.55):
            if j<=i or not (layers[i]&layers[j]):continue
            a=which[i];c=which[j]
            dp=q.distance(geometry[j])
            via=(a.startswith('via') or c.startswith('via'))
            vip=(via and (a in padmap or c in padmap))
            if vip:
                vpgap=min(vpgap,dp)
                if dp<.0999:errors.append(['via too close to pad',a,c,dp])
            if net[i]==net[j]:
                if dp<1e-6:parent[root(i)]=root(j)
                continue
            gap=min(gap,dp)
            if dp<.15235:
                errors.append(['clearance',net[i],net[j],a,c,round(dp,5)])
    for idx,(x,y,d,n) in enumerate(drills):
        for u,v,s,m in drills[:idx]:
            g=math.hypot(x-u,y-v)-(s+d)/2
            mindrill=min(mindrill,g)
            if g<.25-1e-5:errors.append(['drill spacing',n,m,g])
    islands=defaultdict(set)
    for i,n in enumerate(net):
        if n.startswith(('nc_','fix')):continue
        islands[n].add(root(i))
    for n,parts in islands.items():
        if len(parts)!=1:errors.append(['open',n,len(parts)])
    if not quiet:print(b.name,'pads',len(padmap),'vias',sum(cnt.values()),'nets',len(islands),'min gap',round(gap,4),'min drill gap',round(mindrill,4),'flags',len(errors),errors[:4])
    result=dict(board=b.name,components=len(b.components),pads=len(padmap),nets=len(islands),tracks=len(traces)-sum(cnt.values()),vias=sum(cnt.values()),min_copper_mm=round(gap,4),min_via_pad_mm=round(vpgap,4),min_drill_gap_mm=round(mindrill,4),flags=len(errors),unresolved_islands=sum(len(x)-1 for x in islands.values()))
    return result,errors,[(b.name,n,round(length[n],3),cnt[n]) for n in sorted(islands)]
def match():
    boards=all_boards()
    def pins(name,r):return {p.n:p for c in boards[name].components if c.ref=='J'+str(r) for p in c.actual()}
    for j in [1,2]:
        a=pins('CORE24',j)
        for h in [*heads,'TEST24']:
            f=pins(h,j)
            assert f.keys()==a.keys()
            for k,p in f.items():
                want=a[k]
                assert (p.x,p.y)==(want.x,want.y)
                expected=want.net
                if h in ['P16','S16'] and expected.startswith('M') and int(expected[1:])>16:expected=G
                assert p.net==expected
        for k,p in pins('CORE24',j+2).items():assert p.net==pins('READ24',j)[k].net
    # Confirm every logical IC net independently of physical route order.
    def nets(b,r):return [p.net for c in boards[b].components if c.ref==r for p in c.pads]
    for i in range(1,25):
        m='M%02d'%i;q='Q%02d'%i;o='OUT%02d'%i
        assert nets('CORE24','U'+str(i))==[m,'GND','VTH',q,'VCORE']
        assert nets('CORE24','U'+str(i+100))==[f'Z{i:02}',m,'GND',q,'VCORE']
        assert set(nets('CORE24','R'+str(i+400)))=={f'Z{i:02}',G}
        assert set(nets('CORE24','R'+str(i+100)))=={q,o}
        for hd in ['S16','S24','V24']:
            if i<=heads[hd][1]*4:assert nets(hd,'D'+str(i))==([m,G] if hd=='V24' else [G,m])
    pin=nets('P16','D1')
    assert pin[17]=='GND' and pin[0]==pin[24]==''
    for j,num in enumerate((45,38,35,33,47,40,28,26,2,4,16,23,9,11,14,21),1):assert pin[num-1]==vm(j)
    for i in range(3):
        rx=nets('READ24','U'+str(i+1))
        assert rx[0:2]==[V,V] and rx[10:13]==[G]*3 and rx[21:]==[G,'V33','V33']
        assert [x[3:] for x in rx[2:10]]==[x[1:] for x in rx[13:21][::-1]]
def run():
    records=[];paths=[];flags={}
    match()
    for b in all_boards().values():
        assert json.loads(json.dumps(asdict(b)))==json.loads((DIR/b.name/'board.json').read_text())
        s,e,r=check(b);records.append(s);paths+=r;flags[b.name]=e
    with (BASE/'checks/layout.csv').open('w') as f:
        w=csv.DictWriter(f,records[0]);w.writeheader();w.writerows(records)
    with (BASE/'checks/lengths.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['board','net','total_trace_mm','vias']);w.writerows(paths)
    (BASE/'checks/flags.json').write_text(json.dumps(flags,indent=1))
    assert not any(flags.values())
if __name__=='__main__':run()
