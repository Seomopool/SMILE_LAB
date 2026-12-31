from run import *
from simulate import render,scene
from PIL import ImageFont
im=Image.new('RGB',(1160,790),'#F7F8FA'); d=ImageDraw.Draw(im)
def label(x,y,s,size=20,color='#162F46',bold=False,anchor='la'):
    font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',size)
    d.text((x,y),s,fill=color,font=font,anchor=anchor)
label(44,25,'How far can NanoEye distinguish seven poses?',35,bold=True)
label(44,79,'8 × 8   /   10 nF   /   840 synthetic trials at each distance   /   Stationary subjects',22)
rows=list(csv.DictReader(open(out/'distance.csv')))
def x(z):return 100+(z-.75)*187
def h(a):return 466-2.80*a
for a in range(0,101,20):
    d.line((100,h(a),1083,h(a)),fill='#D3DCE4')
    label(85,h(a),f'{a}%',17,anchor='rm')
for z in [1,1.5,2,2.5,3,3.5,4,4.5,5,5.5,6]:label(x(z),483,f'{z:g} m',17,anchor='ma')
for i,(model,t,color,name) in enumerate([('original',100,'#A9512D','1.8–2.6 m training, 100 ms'),('wide',100,'#1664BA','1–5 m training, 100 ms'),('wide',500,'#087C69','1–5 m training, 500 ms')]):
    a=58+i*366; d.line((a,133,a+36,133),fill=color,width=5);label(a+48,120,name,19)
    pts=[(x(float(v['distance_m_at_550ms'])),h(float(v['seven']))) for v in rows if v['training']==model and int(v['ms'])==t and v['speed_mps']=='0']
    assert len(pts)==13
    d.line(pts,fill=color,width=4)
    for a,b in pts:d.ellipse((a-5,b-5,a+5,b+5),fill=color)
label(44,536,'Arms extended   /   Simulated optical coverage before noise, same color scale at every distance',21,bold=True)
I,_,c=scene(1,None,True)
for j,z in enumerate([.75,1.25,1.75,2.2,3,4,5]):
    left=55+155*j
    for k,v in enumerate(render([(I,z,c)],optics(8,8,2.4,4096))[0]):
        a=left+16*(k%8);b=585+16*(k//8)
        d.rectangle((a,b,a+14,b+14),fill=tuple((np.array([12,32,57])+v*np.array([231,165,43])).astype(int)))
    label(left+64,729,f'{z:g} m',20,anchor='ma')
im.save(out/'distance.png')
