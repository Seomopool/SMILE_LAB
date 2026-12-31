"""Verbatim scene() from the project 05_simulation/pose/simulate.py. No sensor log read here."""
import numpy as np
from PIL import Image, ImageDraw
def scene(k,r,fixed=False):
    def rand(a,b): return (a+b)/2 if fixed else r.uniform(a,b)
    h=rand(1.54,1.9); x=rand(-.32,.32); z=rand(1.8,2.6)
    w=rand(.85,1.14)*np.cos(np.deg2rad(rand(-30,30)))
    im=Image.new('L',(400,300)); d=ImageDraw.Draw(im)
    def point(a,b): return round(200+100*(x+a*h*w)),round(280-100*b*h)
    def bone(a,b,c,e,t):
        p,q=point(a,b),point(c,e); radius=round(50*h*t)
        d.line([p,q],1,width=2*radius)
        for u,v in [p,q]: d.ellipse((u-radius,v-radius,u+radius,v+radius),1)
    hip=[.52]*5+[.29,.16]; y=hip[k]+rand(-.02,.02)
    lean=rand(-.035,.035)
    bone(0,y,lean,y+.26,rand(.175,.225))
    bone(lean,y+.32,lean,y+.405,.14)
    for s in [-1,1]:
        knee=s*(rand(.045,.11) if k<5 else rand(.09,.17))
        ky=rand(.23,.29)
        bone(.056*s,y,knee,ky,.089); bone(knee,ky,knee+s*rand(-.04,.04),.04,.066)
        up=k==2 or k==3 and s==-1 or k==4 and s==1
        angle=rand(53,88) if up else rand(-12,12) if k==1 else rand(-90,-69)
        a,b=lean+s*.105,y+.285
        for length in [.17,.20]:
            t=np.deg2rad(angle); u,v=a+s*np.cos(t)*length,b+np.sin(t)*length
            bone(a,b,u,v,.059); a,b=u,v; angle+=rand(-15,15)
    return np.array(im),z,rand(.4,.8)
