"""Build review layouts. Run from study. C++17 and Python 3.12."""
from boards import *
from collections import defaultdict
import subprocess,random,tempfile
def group(b):
    nets=defaultdict(list)
    for c in b.components:
        for p in c.actual():
            name=p.net or 'nc_'+c.ref+'_'+str(p.n)
            nets[name].append((p.x+b.w/2,p.y+b.h/2,p.w,p.h,-1 if p.drill else (0 if c.side=='F' else 3),int(p.shape=='circle')))
            if b.name=='P16' and c.ref=='D1' and p.net:
                # Reserve an escape stub before routing neighbouring leads.
                x,y=p.x,p.y;u=abs(x)>abs(y)
                if u:x=math.copysign(8.0,x)
                else:y=math.copysign(8.0,y)
                nets[name].append((x+b.w/2,y+b.h/2,.98 if u else .17,.17 if u else .98,0,0))
    if b.name=='P16':nets['internal_clearance']=[(b.w/2,b.h/2,11.34,11.34,0,0)]
    for k,(x,y,d,r) in enumerate(b.holes):
        nets[f'fix{k}']=[(x+b.w/2,y+b.h/2,2*r-.3,2*r-.3,-1,1)]
    return nets
def priority(n):
    if n.startswith('Q'):return 0
    if n.startswith('M'):return 2
    if n=='GND':return 3
    if n.startswith('V'):return 4
    return 5
def run(exe,b):
    path=DIR/b.name
    nets=group(b)
    rng=random.Random(672)
    key=sorted(nets,key=priority)
    for trial in range(36):
        inp=f'{round(b.w*10)+1} {round(b.h*10)+1} {len(nets)}\n'
        for n in key:
            inp+=f'{n} {len(nets[n])}\n'
            inp+=''.join(' '.join(map(str,p))+'\n' for p in nets[n])
        from easy import body
        lands=[(c.x+b.w/2,c.y+b.h/2,*body(c), -1) for c in b.components if b.name!='CORE24' and not c.fp.startswith('P254')]
        inp+=str(len(lands))+'\n'+''.join(' '.join(map(str,land))+'\n' for land in lands)
        a=subprocess.run([str(exe)]+(["V24"] if b.name=="V24" else []),input=inp,text=True,capture_output=True)
        if a.returncode:
            print(b.name,trial,a.stderr[:270].strip(),flush=True)
            if not a.stderr:raise RuntimeError(a.returncode)
            for entry in a.stderr.splitlines():
                n=entry.split()[1];key.remove(n);key.insert(0,n)
                if trial>0:rng.shuffle(nets[n])
            if trial%6==5:rng.shuffle(key)
        else:break
    else:raise RuntimeError('failed to route '+b.name)
    routes=[]
    for l in a.stdout.splitlines():
        ty,net,*args=l.split()
        if ty=='T':layer=int(args.pop(0))
        else:layer=-1
        coords=[round(int(u)*.1-(b.w if j%2==0 else b.h)/2,3) for j,u in enumerate(args)]
        routes.append([net,layer,*coords])
    (path/'board.json').write_text(json.dumps(asdict(b),indent=1))
    (path/'copper.json').write_text(json.dumps(routes,separators=(',',':')))
    print('ROUTED',b.name,trial,len(routes),'vias',sum(t[1]==-1 for t in routes),flush=True)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as t:
        exe=Path(t)/'route'
        subprocess.run(['c++','-std=c++17','-O3',str(BASE/'scripts/route.cpp'),'-o',str(exe)],check=True)
        for name,b in all_boards().items():
            if len(sys.argv)>1 and name not in sys.argv[1:]:continue
            (DIR/name).mkdir(exist_ok=True)
            if name=='CORE24':
                from core_route import layout
                traces=layout(exe,b)
                (DIR/name/'board.json').write_text(json.dumps(asdict(b),indent=1))
                (DIR/name/'copper.json').write_text(json.dumps(traces,separators=(',',':')))
            else:run(exe,b)
