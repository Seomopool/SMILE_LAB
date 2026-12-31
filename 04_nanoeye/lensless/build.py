"""Run with Python 3. Coordinates in mm, +Y toward PD1 row."""
from collections import Counter
from pathlib import Path
import struct, math

pitch = 130 * .0254
half = 830 * .0254
seat = .8
opening = 2.4
pocket = 2.6

def build(name, coupon=False):
    faces = []
    def quad(a,b,c,d):
        faces.extend([(a,b,c),(a,c,d)])
    def grid(z,p,w,r):
        ticks = [-r] + [i*p+s*w/2 for i in (-1.5,-.5,.5,1.5) for s in (-1,1)] + [r]
        return [[(x,y,z) for y in ticks] for x in ticks]
    def cap(g,up):
        for i in range(9):
            for j in range(9):
                if i%2 and j%2: continue
                q=[g[i][j],g[i+1][j],g[i+1][j+1],g[i][j+1]]
                quad(*(q if up else q[::-1]))
    def walls(a,b,outer=True,holes=True):
        def ring(i,j,n,inside):
            pts=([(i+k,j) for k in range(n)]+[(i+n,j+k) for k in range(n)]
                 +[(i+n-k,j+n) for k in range(n)]+[(i,j+n-k) for k in range(n)])
            if inside: pts.reverse()
            for (x,y),(u,v) in zip(pts,pts[1:]+pts[:1]):
                quad(a[x][y],a[u][v],b[u][v],b[x][y])
        if outer: ring(0,0,9,False)
        if holes:
            for i in range(1,9,2):
                for j in range(1,9,2): ring(i,j,1,True)
    r=8
    base=grid(0,pitch,pocket,r)
    recess=grid(seat,pitch,pocket,r)
    cap(base,False)
    walls(base,recess,outer=False)
    if coupon:
        cap(recess,True)
        top=recess
    else:
        top=grid(1.2,pitch+.12,opening,r)
        lip=grid(8.8,pitch+2.4,opening,11.6)
        walls(recess,top,outer=False)
        walls(top,lip)
        cap(lip,True)
    # Extend both faces out to the four mounting pads.
    edge=36-half
    h=top[0][0][2]
    low=grid(0,pitch,pocket,edge)
    high=grid(h,pitch,pocket,edge)
    walls(base,low,holes=False)
    walls(high,top,holes=False)
    for k in range(4):
        def pt(x,y,z):
            for _ in range(k): x,y=-y,x
            return x,y,z
        ticks=[row[0][0] for row in low]
        for x,u in zip(ticks,ticks[1:]):
            for z in (0,h):
                q=[pt(x,-half,z),pt(u,-half,z),pt(u,-edge,z),pt(x,-edge,z)]
                quad(*(q if z else q[::-1]))
            quad(pt(x,-half,0),pt(u,-half,0),pt(u,-half,h),pt(x,-half,h))
        corners=[(edge,-half),(half,-half),(half,-edge),(edge,-edge)]
        def bore(i,z):
            a=math.pi*(i%48)/24-3*math.pi/4
            return pt(18+1.25*math.cos(a),-18+1.25*math.sin(a),z)
        for j,c in enumerate(corners):
            d=corners[(j+1)%4]
            if j<2: quad(pt(*c,0),pt(*d,0),pt(*d,h),pt(*c,h))
            for z in (0,h):
                a,b=pt(*c,z),pt(*d,z)
                def triangle(p,q,t):
                    faces.append((p,q,t) if z else (p,t,q))
                triangle(a,b,bore(j*12+6,z))
                for i in range(j*12,j*12+12):
                    triangle(a if i%12<6 else b,bore(i+1,z),bore(i,z))
        for i in range(48):
            quad(bore(i+1,0),bore(i,0),bore(i,h),bore(i+1,h))
    edges=Counter((a,b) for f in faces for a,b in zip(f,f[1:]+f[:1]))
    assert all(n==edges[b,a]==1 for (a,b),n in edges.items())
    def cross(a,b):
        return tuple(a[i]*b[j]-a[j]*b[i] for i,j in [(1,2),(2,0),(0,1)])
    volume=0
    with Path(__file__).with_name(name+'.stl').open('wb') as out:
        out.write(struct.pack('<80sI',b'NanoEye V1 mm',len(faces)))
        for a,b,c in faces:
            normal=cross([x-y for x,y in zip(b,a)],[x-y for x,y in zip(c,a)])
            length=math.sqrt(sum(x*x for x in normal))
            volume+=sum(x*y for x,y in zip(a,normal))/6
            out.write(struct.pack('<12fH',*[x/length for x in normal],*a,*b,*c,0))
    assert volume>0
    print(name,len(faces),round(volume,2),'mm^3')
build('fit',True)
build('V1_fan')
