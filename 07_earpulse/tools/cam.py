"""Reconstruct connectivity from this release's plotted copper and plated holes.

This is deliberately a strict reader for the KiCad metric, positive, straight
segment, circle/rectangle and region subset present here. It refuses unknown
geometry. Gerber net attributes are ignored. Connectivity comes from the artwork.
"""
from pathlib import Path
import json,re,math
from itertools import combinations
from collections import defaultdict
from shapely.geometry import Point,LineString,Polygon,box
from shapely import union_all,make_valid
root=Path(__file__).resolve().parents[1]
def areas(a):
    if a.is_empty:return
    if a.geom_type=='Polygon':yield a
    elif a.geom_type.startswith('Multi') or a.geom_type=='GeometryCollection':
        for k in a.geoms:yield from areas(k)
def copper(path):
    text=path.read_text()
    assert '%FSLAX46Y46*%' in text and '%MOMM*%' in text and '%TF.FilePolarity,Positive*%' in text
    pieces=[];parts={};attr=None;cur=None;ap={};active=None;zone=None
    for line in text.splitlines():
        if line.startswith(('%TF','%TA','%TD','%TO.','G04 ')):
            match=re.match(r'%TO.P,([^,]+),([^,*]+)',line)
            if match:attr=match[1]+'.'+match[2]
            continue
        if line in ('G01*','M02*','%FSLAX46Y46*%','%MOMM*%','%LPD*%',''):continue
        m=re.fullmatch(r'%ADD(\d+)([RC]),([0-9.X]+)\*%',line)
        if m:
            ap[m[1]]=m[2],list(map(float,m[3].split('X')))
            continue
        if re.fullmatch(r'D[0-9]+\*',line):
            active=ap[line[1:-1]]
            continue
        if line=='G36*':
            assert zone is None;zone=[];continue
        if line=='G37*':
            assert zone and len(zone)>2
            pieces.extend(areas(make_valid(Polygon(zone))))
            zone=None;continue
        m=re.fullmatch(r'X(-?\d+)Y(-?\d+)D0([123])\*',line)
        assert m,(path,line)
        x=int(m[1])/1e6;y=int(m[2])/1e6
        if zone is not None:
            assert m[3]==('1' if zone else '2')
            zone.append((x,y))
        elif m[3]=='3':
            fmt,d=active
            if fmt=='R':pieces.append(box(x-d[0]/2,y-d[1]/2,x+d[0]/2,y+d[1]/2))
            else:pieces.append(Point(x,y).buffer(d[0]/2,quad_segs=32))
            if attr:
                assert attr not in parts
                parts[attr]=Point(x,y);attr=None
        elif m[3]=='1':
            assert active[0]=='C'
            pieces.append(LineString([cur,(x,y)]).buffer(active[1][0]/2,quad_segs=32))
        cur=(x,y)
    assert zone is None and not attr
    return union_all(pieces),parts
def check(board):
    folder=root/'hardware/review'/board
    drill=(folder/(board+'.drl')).read_text()
    assert 'Plated,PTH' in drill and re.findall('T[0-9]+C([0-9.]+)',drill)==['0.250']
    centers=[Point(float(x),float(y)) for x,y in re.findall(r'^X([0-9.]+)Y(-?[0-9.]+)$',drill,re.M)]
    assert centers
    holes=union_all([p.buffer(.125,quad_segs=32) for p in centers])
    nodes={};join={};lands={};copper_layers=[];groups={}
    def find(i):
        while i!=join[i]:i=join[i]
        return i
    for file in sorted(folder.glob('*_Cu.gbr')):
        art,parts=copper(file)
        islands=list(areas(art.difference(holes)))
        assert all(i.is_valid for i in islands)
        keys=[]
        for poly in islands:
            j=len(nodes);nodes[j]=poly;join[j]=j;keys.append(j)
        def hit(p):
            found=[i for i in keys if nodes[i].contains(p)]
            assert len(found)==1,(file,p,found)
            return found[0]
        for ref,p in parts.items():
            assert ref not in lands;lands[ref]=hit(p)
        # For each plated barrel, sample the full annulus outside the bore.
        for k,p in enumerate(centers):
            idx=hit(Point(p.x+.16,p.y))
            assert art.contains(p.buffer(.245,quad_segs=32)),(file,k)
            for t in range(0,360,45):
                ang=math.radians(t)
                assert hit(Point(p.x+.205*math.cos(ang),p.y+.205*math.sin(ang)))==idx
            if k in groups:join[find(idx)]=find(groups[k])
            else:groups[k]=idx
        copper_layers.append(keys)
    netlist=json.loads((root/'hardware'/board/'expected.json').read_text())
    pin_to_net={p:n for n,v in netlist.items() for p in v}
    assert set(pin_to_net)<=set(lands)
    observed=defaultdict(set);target=defaultdict(set)
    for pin,i in lands.items():
        observed[find(i)].add(pin)
        target[pin_to_net.get(pin,'NC_'+pin)].add(pin)
    actual={frozenset(v) for v in observed.values()};wanted={frozenset(v) for v in target.values()}
    assert actual==wanted,(board,'split or short',actual-wanted,wanted-actual)
    stray=[i for i in nodes if find(i) not in observed]
    extra=sum(nodes[i].area for i in stray)
    assert extra<1e-6,(board,'isolated copper',len(stray),extra)
    gaps=[nodes[i].distance(nodes[j]) for keys in copper_layers for i,j in combinations(keys,2) if find(i)!=find(j)]
    assert not gaps or min(gaps)>.149,(board,min(gaps))
    return dict(board=board,layers=len(copper_layers),pads=len(lands),vias=len(centers),nets=len(netlist),
                isolated_NC_pads=len(lands)-len(pin_to_net),opens=0,shorts=0,orphan_copper_mm2=round(extra,6),
                min_different_net_mm=round(min(gaps),4) if gaps else None)
if __name__=='__main__':
    assert __debug__
    reports=[]
    for name in ['Eye','Link','Sun','Loop']:
        row=check(name);reports.append(row);print(row,flush=True)
    (root/'validation/plots/connectivity.json').write_text(json.dumps(reports,indent=2)+'\n')
