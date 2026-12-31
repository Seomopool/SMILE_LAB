from density import *
from PIL import ImageFont
rows=[]
for n in dims:
    with open(out/f'density{n}.csv') as f:rows.extend(csv.DictReader(f))
assert len(rows)==200
a={(int(r['side']),int(r['nodes']),float(r['range_m']),int(r['ms'])):r for r in rows}
assert len(a)==200
for r in csv.DictReader(open(out/'distance.csv')):
    key=(8,1,float(r['distance_m_at_550ms']),int(r['ms']))
    if key in a and r['speed_mps']=='0' and r['training']=='wide':
        assert all(a[key][l]==r[l] for l in ['seven','four'])
with open(out/'density.csv','w') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
im=Image.new('RGB',(1270,715),'#f6f8fa'); d=ImageDraw.Draw(im)
def text(x,y,s,size=20,b=False,color='#163149',anchor='lm'):
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if b else '')+'.ttf',size)
    d.text((x,y),s,fill=color,anchor=anchor,font=font)
text(40,48,'NanoEye   /   More pixels or more nodes?',35,True)
text(40,96,'Simulated seven-pose accuracy   •   100 ms timing   •   10 nF   •   840 test poses per distance',22)
for j,z in enumerate([2.2,3,5]):
    x=40+408*j
    text(x,160,f'{z:g} m',28,True)
    text(x,213,'Nodes',18,True)
    for col,n in enumerate(dims):
        X=x+112+76*col
        text(X,213,f'{n}×{n}',18,True,anchor='mm')
        for k in range(1,6):
            Y=200+62*k
            if col==0:text(x+25,Y,str(k),22,True,anchor='mm')
            v=float(a[n,k,z,100]['seven'])
            c=tuple(np.rint(np.array([230,239,242])+np.clip((v-25)/70,0,1)*np.array([-225,-139,-139])).astype(int))
            d.rectangle((X-37,Y-30,X+36,Y+29),fill=c)
            text(X,Y,f'{v:.1f}',21,True,'white' if v>=68 else '#0c2a3c','mm')
text(40,582,'Estimated sensor power per node',23,True)
for j,n in enumerate(dims):
    text(40+300*j,627,f'{n}×{n}     {12.15*n*n/16:.0f} µW',22)
text(40,675,'Power scales from V1 measurements at 1.2 V. Capture, local inference, conversion losses and radio are excluded.',18)
im.save(out/'density.png')
