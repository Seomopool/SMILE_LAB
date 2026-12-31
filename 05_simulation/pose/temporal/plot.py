from run import *
from PIL import ImageFont
img=Image.new('RGB',(1200,664),'#F5F7FA'); d=ImageDraw.Draw(img)
def txt(x,y,s,size=22,col='#162F46',bold=False):
    path='/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf'
    d.text((x,y),s,fill=col,font=ImageFont.truetype(path,size))
txt(42,28,'NanoEye   /   Does a faster pixel recognize more poses?',35,bold=True)
txt(42,85,'8 × 8 lensless array     •     Seven simulated poses     •     840 held-out sequences',23)
colors=['#087F79','#BC592F']
for j,name in enumerate(['10 nF','1 nF']):
    x=840+150*j
    d.rectangle((x,133,x+23,152),fill=colors[j]);txt(x+34,129,name,22,bold=True)
rows=list(csv.DictReader(open(out/'learned.csv')))
for i,(case,mode,label) in enumerate([('nominal','count100','100 ms counts'),('nominal','endpoint','100 ms timing'),('reset2pct','endpoint','Timing, 2% reset variation'),('reset5pct','endpoint','Timing, 5% reset variation'),('nominal','hold500','500 ms timing')]):
    y0=187+83*i
    txt(42,y0+12,label,22,bold=i==1)
    for j,cm in enumerate(['10','1']):
        val=float(next(a['seven'] for a in rows if a['side']=='8' and a['test']==case and a['decoder']==mode and a['Cm_nF']==cm))
        top=y0+j*27; w=val*7.3
        d.rectangle((342,top,1072,top+20),fill='#E3E9F0')
        d.rectangle((342,top,342+w,top+20),fill=colors[j])
        txt(1084,top-3,f'{val:.1f}%',21,colors[j],True)
txt(42,612,'Reset variation is applied in 50 ms blocks. Both stress tests use 100 ms of spike timing.',20)
img.save(out/'comparison.png')
