"""Shared document styles. All geometry in points, top left origin."""
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.lib.pagesizes import A4,A3,landscape
from reportlab.lib import utils
from pathlib import Path
import csv,math
from model import BASE,DATA,FIG
import matplotlib
fontdir=Path(matplotlib.get_data_path())/'fonts'/'ttf'
for fam,ff in [('R','DejaVuSans'),('B','DejaVuSans-Bold'),('M','DejaVuSansMono'),('MB','DejaVuSansMono-Bold')]:
    pdfmetrics.registerFont(TTFont(fam,str(fontdir/(ff+'.ttf'))))
ink='#102B3C';light='#F0F5F6';pale='#E4F3F0';teal='#006F66';sea='#087C76';amber='#A64B0B';rust='#A7362F';grey='#476475';rule='#CFDEE1';blue='#24538E';white='#FFFFFF';violet='#6A4486';lime='#BDE9D5'
def readrows(filename):return list(csv.DictReader((DATA/(filename+'.csv')).open()))
def wrap(text,w,size,font='R'):
    line='';arr=[]
    for word in text.split(' '):
        box=(line+' '+word).strip()
        if length(box,font,size)>w and line:arr.append(line);line=word
        else:line=box
    if line:arr.append(line)
    return arr
def length(s,font,size):return pdfmetrics.stringWidth(str(s),font,size)
class Doc:
    def __init__(self,path,size=A4,title='NanoEye V2',kind='DESIGN REVIEW',pad=36):
        self.w,self.h=size;self.m=pad;self.span=self.w-2*pad
        self.pdf=canvas.Canvas(str(path),pagesize=size,pageCompression=1,initialFontName='R')
        self.pdf.setTitle(title);self.pdf.setAuthor('NanoEye • prototype study');self.n=0;self.header=kind
        self.pdf.setSubject('Engineering review R12 • No manufacturing release')
        self.flags=[];self.sections={}
    def box(self,x,y,w,h,color=light,r=0,line=None,lw=.7):
        p=self.pdf;p.setFillColor(HexColor(color or white));p.setLineWidth(lw)
        if line:p.setStrokeColor(HexColor(line))
        p.roundRect(x,self.h-y-h,w,h,r,stroke=bool(line),fill=bool(color))
    def ln(self,x,y,u,v,color=rule,lw=.75,dash=None):
        p=self.pdf;p.setLineWidth(lw);p.setStrokeColor(HexColor(color));p.setDash(dash or []);p.line(x,self.h-y,u,self.h-v);p.setDash([])
    def path(self,pts,c=ink,lw=1.0,close=False,fill=None):
        p=self.pdf;p.setStrokeColor(HexColor(c));p.setLineWidth(lw);p.setLineJoin(1);p.setLineCap(1)
        b=p.beginPath()
        b.moveTo(pts[0][0],self.h-pts[0][1])
        for x,y in pts[1:]:b.lineTo(x,self.h-y)
        if close:b.close()
        if fill:p.setFillColor(HexColor(fill))
        p.drawPath(b,fill=bool(fill),stroke=1)
    def dot(self,x,y,r,fill=ink,stroke=None,lw=1.):
        p=self.pdf;p.setLineWidth(lw);p.setFillColor(HexColor(fill or white));p.setStrokeColor(HexColor(stroke or white));p.circle(x,self.h-y,r,fill=bool(fill),stroke=bool(stroke))
    def txt(self,x,y,text,sz=11,font='R',c=ink,align='l',mw=None,link=None):
        text=str(text)
        if mw and length(text,font,sz)>mw:sz=min(sz,mw/length(text,font,1))
        wd=length(text,font,sz);x=x-(wd/2 if align=='c' else (wd if align=='r' else 0))
        p=self.pdf;p.setFont(font,sz);p.setFillColor(HexColor(c));p.drawString(x,self.h-y-.33*sz,text)
        if link:
            coords=(x,self.h-y-.6*sz,x+wd,self.h-y+.6*sz)
            if link.startswith('http'):p.linkURL(link,coords,relative=0,thickness=0)
            else:p.linkRect('',link,coords,relative=0,thickness=0)
        if x<-.01 or x+wd>self.w+.1 or y<0 or y>self.h:self.flags.append((self.n,round(x),round(y),text))
        return wd
    def para(self,x,y,w,txt,sz=10.5,lead=None,c=ink,font='R'):
        lead=lead or 1.47*sz
        for t in wrap(txt,w,sz,font):
            self.txt(x,y,t,sz,font,c);y+=lead
        return y
    def img(self,path,x,y,w,h):
        obj=ImageReader(str(path));a,b=obj.getSize();t=min(w/a,h/b)
        self.pdf.drawImage(obj,x+.5*(w-a*t),self.h-y-h+.5*(h-b*t),a*t,b*t,mask='auto')
    def title(self,section,heading,sub='',mark=None):
        self.page(heading,mark)
        m=self.m
        self.txt(m,25,'NANOEYE    /    '+self.header,9,'MB',teal)
        self.txt(self.w-m,25,section,9,'MB',grey,'r')
        self.ln(m,39,self.w-m,39,ink,1.3)
        self.txt(m,66,heading,24,'B',ink,mw=self.span)
        if sub:self.txt(m,92,sub,10,'R',grey,mw=self.span)
    def page(self,title,key=None):
        if self.n:self.pdf.showPage()
        self.n+=1;k=key or f's{self.n}'
        self.pdf.bookmarkPage(k);self.pdf.addOutlineEntry(title,k,level=0)
        self.sections[k]=self.n
    def foot(self,label='R12    /    LAYOUT REVIEW    /    UNBUILT'):
        m=self.m;self.ln(m,self.h-39,self.w-m,self.h-39)
        self.txt(m,self.h-23,label,8.3,'M',grey)
        self.txt(self.w-m,self.h-23,'%02d'%self.n,9,'MB',teal,'r')
    def tbl(self,x,y,widths,header,rows,rh=23,sz=9.1,align=None,fixed=(),emph=(),hsize=None):
        width=sum(widths);align=align or ['l']*len(widths)
        for i,row in enumerate([header]+list(rows)):
            assert len(row)==len(widths)
            fill=ink if not i else (pale if i-1 in emph else (light if i%2 else white))
            self.box(x,y,width,rh,fill)
            u=x
            for j,(v,w,a) in enumerate(zip(row,widths,align)):
                p=u+6 if a=='l' else (u+w/2 if a=='c' else u+w-6)
                clr=white if not i else (teal if i-1 in emph else ink)
                self.txt(p,y+rh/2,v,(hsize or sz*.91) if not i else sz,('B' if not i else ('MB' if j in fixed else 'R')),clr,a,w-11)
                u+=w
            y+=rh
        self.ln(x,y,x+width,y);return y
    def close(self):
        self.pdf.save()
        if self.flags:raise ValueError('page boundaries '+str(self.flags[:6]))
        print(self.header,self.n,'pages, no out of bounds text')

