"""Repeated integration lane layout. Rebuild without altering any other board."""
from lane import *
best=[('VZTMGQO',30.6,26.7,31.,-1,-1),('VMZQTGO',29.8,26.2,29.8,-1,-1)]
def layout(exe,b=None,opts=best):
    b=b or main()
    tx=[];pinned=set();targets=defaultdict(list)
    def put(tag,x,y,w,h,l,circ=0):
        targets[tag].append((round(x+b.w/2,3),round(y+b.h/2,3),w,h,l,circ))
    locks=[];lands=[]
    for j,bank in enumerate(BANKS):
        sign=2*j-1
        d=pattern(exe,lane(b,j),*opts[j])
        assert type(d)==dict,d
        for row,m in enumerate(bank):
            cy=round((row-5.5)*6.1-Y0,2)
            pinned.update(pins_for(m))
            for tag,z,*v in d['routes']:
                if tag not in (G,T,V):tag+=f'{m:02d}'
                tx.append([tag,z,*[round(x*sign if k%2==0 else x+cy,2) for k,x in enumerate(v)]])
        for tag,(x,l) in d['rails'].items():
            x*=sign
            tx.append([tag,l,x,-33.6,x,33.5])
            put(tag,x,-33.6,.16,.16,l)
    # Join only one pad for each local M/OUT net. Other, already joined pads remain obstacles.
    for c in b.components:
        if not c.fp.startswith('P254'):lands.append((c.x+b.w/2,c.y+b.h/2,*body(c),-1))
        for p in c.actual():
            if c.ref not in pinned or (c.ref[0]=='C' and p.net.startswith('M')) or p.net.startswith('OUT'):
                put(p.net,p.x,p.y,p.w,p.h,-1 if p.drill else 0,int(p.shape=='circle'))
            else:locks.append((0,p.net,0,round(b.w/2+p.x,4),round(b.h/2+p.y,4),p.w,p.h))
    for k,(x,y,dr,r) in enumerate(b.holes):put(f'fix{k}',x,y,2*r-.3,2*r-.3,-1,1)
    for n,z,x,y,*uv in tx:
        more=(0,0) if z<0 else (round(uv[0]+b.w/2,2),round(uv[1]+b.h/2,2))
        locks.append((1 if z<0 else 2,n,z,round(x+b.w/2,2),round(y+b.h/2,2),*more))
    # Compute fixed nets for the routing grid. No source or target is added to prejoined pins.
    for l,n,*v in locks:targets[n]
    def rank(n):
        if n.startswith('M'):return 0
        if n.startswith('OUT'):return 1
        return 2
    keys=sorted(targets,key=rank)
    rng=random.Random(3943)
    for trial in range(12):
        order=dict(zip(keys,range(1,len(keys)+1)))
        inp=f'{round(b.w*10)+1} {round(b.h*10)+1} {len(keys)}\n'
        for tag in keys:
            inp+=f'{tag} {len(targets[tag])}\n'+''.join(map(fmt,targets[tag]))
        inp+=str(len(lands))+'\n'+''.join(map(fmt,lands))
        inp+=str(len(locks))+'\n'+''.join(fmt([kind,order[n],*p]) for kind,n,*p in locks)
        a=subprocess.run([str(exe)],input=inp,text=True,capture_output=True)
        if a.returncode==0:break
        print(trial,a.stderr[:160],flush=True)
        for ln in a.stderr.splitlines():
            n=ln.split()[1];keys.remove(n);keys.insert(0,n)
            if trial>0:rng.shuffle(targets[n])
    if a.returncode:raise RuntimeError('could not complete fans')
    for l in a.stdout.splitlines():
        typ,n,*args=l.split();z=-1 if typ=='V' else int(args.pop(0))
        uv=[round(.1*int(u)-(b.w if i%2==0 else b.h)/2,3) for i,u in enumerate(args)]
        tx.append([n,z,*uv])
    ck,err,ll=check(b,tx);print(ck,err[:10])
    assert not err
    assert all(n==G for n,z,*_ in tx if z==1)
    return tx
def save_analog(dest):
    with tempfile.TemporaryDirectory() as t:
        exe=Path(t)/'route'
        subprocess.run(['c++','-std=c++17','-O3',str(BASE/'scripts/route.cpp'),'-o',str(exe)],check=True)
        b=main();tx=layout(exe,b)
        Path(dest).write_text(json.dumps(tx,separators=(',',':')))
if __name__=='__main__':save_analog(sys.argv[1] if len(sys.argv)>1 else DIR/'CORE24/copper.json')
