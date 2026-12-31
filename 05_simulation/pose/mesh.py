"""Generate the default fan.scad geometries directly as binary STL, rear face on bed."""
import numpy as np, struct
from collections import Counter
from pathlib import Path
for n in (4,8):
    faces=[]
    def quad(a,b,c,d): faces.extend([(a,b,c),(a,c,d)])
    half=(n-1)*(3.3+8*1.2/n)/2+2.2
    def grid(z):
        p=3.3+z*1.2/n
        s=[-half]+[(i-(n-1)/2)*p+j for i in range(n) for j in (-1.2,1.2)]+[half]
        return [[(x,y,z-.5) for y in s] for x in s]
    lo,hi=grid(.5),grid(8)
    for i in range(2*n+1):
        for j in range(2*n+1):
            if i%2 and j%2: continue
            corners=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
            a,b=[[g[x][y] for x,y in corners] for g in (lo,hi)]
            quad(*a[::-1]); quad(*b)
            for k,(u,v) in enumerate([(i,j-1),(i+1,j),(i,j+1),(i-1,j)]):
                if min(u,v)<0 or max(u,v)>2*n or (u%2 and v%2):
                    t=(k+1)%4
                    quad(a[k],a[t],b[t],b[k])
    edges=Counter((f[i-1],f[i]) for f in faces for i in range(3))
    assert all(c==1 and edges[y,x]==1 for (x,y),c in edges.items())
    V=sum(np.linalg.det(f)/6 for f in faces)
    assert abs(V-7.5*((2*half)**2-n*n*2.4**2))<1e-6
    print(n,2*half,V,len(faces))
    with Path(__file__).with_name(f'fan{n}.stl').open('wb') as out:
        out.write(struct.pack('<80sI',b'NanoEye test coupon millimeters',len(faces)))
        for f in faces:
            a,b,c=np.array(f); normal=np.cross(b-a,c-a)
            out.write(struct.pack('<12fH',*(normal/np.linalg.norm(normal)),*a,*b,*c,0))
