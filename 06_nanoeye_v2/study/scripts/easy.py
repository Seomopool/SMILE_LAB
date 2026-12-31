"""Write separate local EasyEDA Pro 4.x design archives from reviewed board objects.
No edits to V1, no network calls. All geometry flattened in component-local mm,
converted once to mil. The anonymized layer/config scaffold came from V1.
"""
from verify import *
from drawing import draw_symbol,sheets,getvalue,bounds
from hashlib import sha256
import zipfile,time,io
def ident(s):return sha256(('NanoEyeV2-r12-'+s).encode()).hexdigest()[:16]
def js(a):return json.dumps(a,ensure_ascii=False,separators=(',',':'))
def mil(v):return round(float(v)/.0254,5)
prefs=json.loads((BASE/'scripts/easyeda_settings.json').read_text())
parts={
'TLV3691IDCKR':('Texas Instruments','TLV3691IDCKR','C180352'),
'TMUX1101DCKR':('Texas Instruments','TMUX1101DCKR','C2673506'),
'SFH2704':('ams OSRAM','SFH 2704','C27316962'),
'VEMD4010X01':('Vishay','VEMD4010X01','C3211077'),
'PIN-4X4D':('OSI Optoelectronics','PIN-4X4D',''),
'SN74LXC8T245PWR':('Texas Instruments','SN74LXC8T245PWR','C4363995'),
'1n':('Murata','GRM1885C1H102JA01D',''),
'100n':('Yageo','CC0603KRX7R9BB104','C14663'),
'10u':('Samsung','CL21A106KPFNNNE',''),
'75p':('Murata','GRM1885C1H750JA01D',''),
'10M':('Yageo','RC0603FR-0710ML',''),
'300k':('Yageo','RC0603FR-07300KL',''),
'1k':('Yageo','RC0603FR-071KL',''),
'1M':('Yageo','RC0603FR-071ML',''),
'100M_OPT':('Yageo','RC0805JR-07100ML',''),
'220R':('Yageo','RC0603FR-07220RL',''),
'100M':('Yageo','RC0805JR-07100ML',''),
'51M':('Yageo','RC0805JR-0751ML',''),
'PIN14':('Samtec','TSW-114-07-G-S',''),
'PIN15':('Samtec','TSW-115-07-G-S',''),
'SOCKET14':('Samtec','SSW-114-01-G-S',''),
'SOCKET15':('Samtec','SSW-115-01-G-S',''),
'OUT14':('Samtec','TSW-114-07-G-S',''),
'GIGA14':('Samtec','TSW-114-07-G-S','')}
for k in ('SUPPLY2','REF2','TEST2','VA2','VB2'):parts[k]=('Samtec','TSW-102-07-G-S','')
# LCSC numbers were resolved against exact MPNs in the EasyEDA catalog. Library IDs are not linked.
catalog=json.loads((BASE/'parts/catalog.json').read_text())
for k,(mf,num,sku) in list(parts.items()):
    if num in catalog:
        assert not sku or sku==catalog[num][0]
        parts[k]=mf,num,catalog[num][0]
    else:assert num=='PIN-4X4D'
def role(c,p):
    if c.part=='TLV3691IDCKR':
        return {1:'IN',3:'IN',4:'OUT'}.get(p.n,'Undefined')
    if c.part=='TMUX1101DCKR' and p.n==4:return 'IN'
    if c.part=='SN74LXC8T245PWR':
        if p.n in [2,22] or 3<=p.n<=10:return 'IN'
        if 14<=p.n<=21:return 'OUT'
    return 'Undefined'
def body(c):
    if c.fp.startswith('P254'):return 2.54,2.54*len(c.pads)
    return {'DCK5':(1.3,2.1),'0603':(1.6,.8),'0805':(2.,1.25),'SFH2704':(2.,1.8),'VEMD4010':(2,1.25),'LCC48_REVIEW':(14.224,14.224),'PW24':(4.4,7.8)}[c.fp]
def silk(b,c):
    # Let the printed assembly map carry crowded references inside the optical array.
    a=c.ref
    if b.name in heads and a.startswith('D'):return None
    if a.startswith('J'):
        if b.name=='TEST24' and a=='J3':return (-3,19)
        if b.name=='CORE24' and a in ['J5','J6']:return (c.x,-31.9)
        if b.name=='READ24' and a in ['J5','J6']:return (c.x,-28.2)
        return (c.x,c.y-len(c.pads)*1.27-1)
    if b.name=='TEST24':return (c.x,c.y-.995)
    if c.fp=='DCK5':return (c.x,c.y+1.68)
    if c.fp=='PW24':return (c.x,c.y)
    if b.name=='CORE24' and abs(c.x) in [28,33]:return None
    if c.part=='1k':return (c.x,c.y+1.25)
    if c.part=='1n':return (c.x,c.y-1.06)
    if c.part=='220R':return None
    if c.part=='100M_OPT':return (c.x,c.y+1.32)
    if b.name=='READ24' and c.part=='1M':return (c.x,c.y+1.16)
    return (c.x,c.y+1.12)
def marker(c):
    if c.fp in ('DCK5','PW24','LCC48_REVIEW'):
        if c.fp=='LCC48_REVIEW':return -8.18,.508
        if c.fp=='DCK5':return -1.99,-.65
        return -4.03,-3.575
def smd(p):
    a=mil(p.w);d=mil(p.h);hole=mil(p.drill)
    defaultPad={'padType':'ELLIPSE' if p.shape=='circle' else 'RECT','width':a,'height':d}
    if p.shape!='circle':defaultPad['radius']=0
    return dict(groupId=0,netName='',layerId=12 if hole else 1,num=str(p.n),centerX=mil(p.x),centerY=mil(-p.y),padAngle=0,
        hole=dict(holeType='ROUND',width=hole,height=hole) if hole else None,defaultPad=defaultPad,specialPad=[],padOffsetX=0,padOffsetY=0,relativeAngle=0,plated=True,
        padType='NORMAL',topSolderExpansion=mil(.04),bottomSolderExpansion=mil(.04),topPasteExpansion=None if hole else 0,bottomPasteExpansion=None if hole else 0,locked=False,zIndex=p.n,
        connectMode=None,spokeSpace=None,spokeWidth=None,spokeAngle=None,padLen=0)
def poly(layer,path,w=.12):
    return dict(groupId=0,netName='',layerId=layer,width=mil(w),path=path,locked=False,zIndex=-1,polyType='NORMAL')
def sht_attr(owner,k,value,x=None,y=None,sz=8,align='LEFT_MIDDLE'):
    return dict(x=x,y=y,rotation=0,color=None,fontFamily=None,fontSize=sz,fontWeight=False,italic=False,underline=False,align=align,value=value,keyVisible=False,valueVisible=x is not None,key=k,fillColor=None,parentId=owner,zIndex=1,locked=False)
def part_attrs(c):
    mf,mp,code=parts[c.part]
    a={'Manufacturer':mf,'Manufacturer Part':mp,'Catalog reference':code,'Catalog':'LCSC' if code else '',
       'Add into BOM':'no' if c.dnp else 'yes','Convert to PCB':'yes','Value':c.part,'Fit':'DNP' if c.dnp else 'FIT'}
    return a
class Bundle:
    def __init__(self,stem):
        self.stem=stem;self.records=[];self.ticket=0
        self.saved={};self.epoch=int(time.time()*1000)
    def head(self,kind,name):
        key=ident(self.stem+kind+name) if kind!='CONFIG' else 'CONFIG'
        self.doc=key
        self.put('DOCHEAD',dict(docType=kind,client=ident('ne2'),uuid=key,updateTime=self.epoch,version=str(self.epoch),editVersion='4.1.148'))
        return key
    def put(self,kind,body,id=None):
        self.ticket+=1
        h=dict(type=kind,ticket=self.ticket)
        if kind!='DOCHEAD':h['id']=id if id else ident(str(self.ticket)+self.doc)
        self.records.append(js(h)+'||'+js(body))
        return h.get('id')
    def meta(self,**kw):self.put('META',kw,'META')
    def fp(self,c):
        a=self.head('FOOTPRINT',c.fp)
        for k,i,d in prefs:
            if k in ('LAYER','CANVAS','ACTIVE_LAYER'):self.put(k,d,i)
        self.meta(title='NE2_'+c.fp,description='NanoEye review land pattern in mm',tags=[],source='')
        w,h=body(c)
        self.put('POLY',poly(48,['R',mil(-w/2),mil(h/2),mil(w),mil(h),0,0],.05))
        if marker(c):
            x,y=marker(c)
            self.put('POLY',poly(3,[mil(x-.18),mil(-y),'L',mil(x+.18),mil(-y)],.16))
        for p in c.pads:self.put('PAD',smd(p),'p'+str(p.n))
        return a
    def sym(self,c):
        a=self.head('SYMBOL',c.part);self.put('CANVAS',dict(originX=0,originY=0),'CANVAS')
        name='NE2_'+c.part;part=name+'.1';s=draw_symbol(c)
        self.put('PART',dict(BBOX=bounds(s),title=part),part)
        def attr(pid,k,val):
            d=sht_attr(pid,k,val,sz=8)
            d.update(partId=part,groupId='',version='2.0',strikeout=False)
            self.put('ATTR',d)
        attr('','Symbol',name);attr('','Designator',c.ref[0]+'?')
        for j,pts in enumerate(s.paths):
            self.put('POLY',dict(partId=part,groupId='',locked=False,zIndex=1+j,points=[{'x':x,'y':y} for x,y in pts],closed=False,strokeColor=None,strokeStyle='SOLID',fillColor=None,strokeWidth=1.2,fillStyle='SOLID',startShape=None,endShape=None))
        for j,(x,y,r) in enumerate(s.circles):
            self.put('CIRCLE',dict(partId=part,groupId='',locked=False,zIndex=50+j,centerX=x,centerY=y,radius=r,strokeColor=None,strokeStyle=None,fillColor=None,strokeWidth=None,fillStyle=None))
        for j,(x,y,text,size) in enumerate(s.labels):
            self.put('TEXT',dict(partId=part,groupId='',locked=False,zIndex=60+j,x=x,y=y,rotation=0,value=text,color=None,fillColor=None,fontFamily=None,fontSize=size,strikeout=False,underline=False,italic=False,fontWeight=False,align='CENTER_MIDDLE',version='2.0'))
        for pp in c.pads:
            u,v,ang,ln=s.pins[pp.n]
            pin=self.put('PIN',dict(partId=part,groupId='',locked=False,zIndex=200+pp.n,display=True,x=u,y=v,length=ln,rotation=ang,color=None,pinShape='NONE'))
            attr(pin,'Pin Name',pp.fn);attr(pin,'Pin Number',str(pp.n));attr(pin,'Pin Type',role(c,pp))
        self.meta(title=name,description=parts[c.part][1],tags=[],docType=2,source='')
        return a
    def lib(self,boards):
        fps={};symbols={};items={}
        for b in boards:
            for c in b.components:
                if c.part in items:continue
                items[c.part]=c
                if c.fp not in fps:fps[c.fp]=self.fp(c)
        for k,c in items.items():symbols[k]=self.sym(c)
        for k,c in items.items():
            a=self.head('DEVICE',k)
            self.meta(title='NE2_'+k,tags=[],source='',images=None,attributes={'Symbol':symbols[k],'Footprint':fps[c.fp],'Designator':c.ref[0]+'?',**part_attrs(c)})
            self.saved[k]=dict(Symbol=symbols[k],Footprint=fps[c.fp],Device=a)
    def pages(self,b,sch):
        for sh in sheets(b):
            self.head('SCH_PAGE',b.name+sh.page);self.meta(title=sh.page,schematic=sch,source='',zIndex=sh.index)
            def txt(x,y,s,f,align='LEFT_MIDDLE'):
                self.put('TEXT',dict(groupId='',locked=False,zIndex=0,x=x,y=y,rotation=0,value=s,color=None,fillColor=None,fontFamily=None,fontSize=f,strikeout=False,underline=False,italic=False,fontWeight=f>=12,align=align,version='2.0'))
            txt(28,-57,'NanoEye V2     /     '+b.name+'     /     '+sh.page,20)
            txt(28,-28,sh.subtitle,11)
            txt(28,sh.h+10,'R12     |     DESIGN REVIEW ONLY     |     NET NAMES JOIN SHEETS ON THE SAME BOARD     |     DNP = LEAVE OPEN',9)
            for line in sh.texts:txt(*line)
            for ic,(ref,c) in enumerate(sh.cs.items()):
                x,y,rot=sh.pos[ref]
                cid=self.put('COMPONENT',dict(partId='NE2_'+c.part+'.1',x=x,y=y,rotation=180 if rot else 0,isMirror=False,attrs={},zIndex=ic+1),'px0z'+ident(b.name+'/'+c.ref))
                for k,v in {**self.saved[c.part],**part_attrs(c),'Unique ID':ident(b.name+c.ref)}.items():self.put('ATTR',sht_attr(cid,k,v))
                for (u,v,t,sz),k in zip(sh.labels[ref],('Designator','Name')):self.put('ATTR',sht_attr(cid,k,t,u,v,sz))
            for j,(net,paths,lab) in enumerate(sh.wires):
                line=self.put('WIRE',dict(groupId='',locked=False,zIndex=200+j))
                for path in paths:
                    for (sx,sy),(ex,ey) in zip(path,path[1:]):
                        self.put('LINE',dict(fillColor=None,fillStyle=None,strokeColor=None,strokeStyle=None,strokeWidth=None,startX=sx,startY=sy,endX=ex,endY=ey,lineGroup=line))
                if lab:self.put('ATTR',sht_attr(line,'NET',net,*lab,9,'CENTER_BOTTOM'))

    def pcb(self,b,board):
        self.head('PCB',b.name);self.meta(title=b.name+'_PCB',parent='',source='',board=board,zIndex=1)
        for k,i,d in prefs:self.put(k,d,i)
        names=sorted(set(p.net for c in b.components for p in c.pads)|{''})
        for net in names:self.put('NET',dict(netType=None,specialColor=None,retLine=True,differentialName=None,isPositiveNet=False,equalLengthGroupName=None),js(['NET',net]))
        bypage=defaultdict(int)
        for c in b.components:
            bypage[c.page]+=1
            ch_id='$%dI%d'%(list(bypage).index(c.page)+1,bypage[c.page])
            a=self.put('COMPONENT',dict(partitionId='',groupId=0,layerId=1 if c.side=='F' else 2,x=mil(c.x),y=mil(-c.y),angle=(180 if c.side=='B' else 0),attrs={'Unique ID':ident(b.name+c.ref),'Reuse Block':'','Group ID':'','Channel ID':ch_id,'Name':getvalue(c)},locked=False,zIndex=-1))
            for p in c.pads:
                self.put('PAD_NET',dict(partitionId='',padNet=p.net,padLen=None,attrsMap={}),js(['PAD_NET',a,str(p.n),'p'+str(p.n)]))
            for k,v in [('Footprint',self.saved[c.part]['Footprint']),('Device',self.saved[c.part]['Device']),('Designator',c.ref)]:
                loc=silk(b,c) if k=='Designator' else None
                self.put('ATTR',dict(partitionId='',groupID=0,parentId=a,layerId=3 if c.side=='F' else 4,x=mil(loc[0]) if loc else None,y=mil(-loc[1]) if loc else None,key=k,value=v,keyVisible=False,valueVisible=bool(loc),fontFamily='default',fontSize=mil(.72),strokeWidth=mil(.11),bold=0,italic=0,origin='CENTER_MIDDLE',angle=0,reverse=False,expansion=0,mirror=c.side=='B',locked=False,zIndex=10,specialColor=None))
        # Fixed labels on the front of the stack. Projection is as seen by the person.
        def legend(x,y,t,sz=.91):
            self.put('STRING',dict(partitionId='',groupId=0,layerId=3,x=mil(x),y=mil(-y),text=t,fontFamily='default',fontSize=mil(sz),strokeWidth=mil(.13),bold=False,italic=False,origin='CENTER_MIDDLE',angle=0,reverse=False,expansion=0,mirror=False,locked=False,zIndex=54))
        if b.name in heads:
            legend(0,20.7,'NE2   '+b.name+'   R12',1.2)
            legend(-7,-16.1,'1    TOP',.87);legend(0,-17.6,'KEY',.74)
            legend(-13.2,-16.51,'1');legend(13.2,-16.51,'1')
            if b.name in ('S16','S24'):legend(0,16.6,'K   TOP')
            if b.name=='V24':legend(0,16.6,'K   RIGHT')
            if b.name=='P16':legend(0,16.6,'LCC   FIT CHECK')
        if b.name=='CORE24':
            legend(0,27,'NE2   CORE24   R12',1.3)
            legend(-13,-37.27,'1V2');legend(-13,-34.73,'GND')
            legend(13,-37.27,'VTH');legend(13,-34.73,'GND')
            legend(0,-28,'IAF      R1-R24 DNP',.87)
            legend(0,-24,'TOP   /   KEY',.8)
            legend(-42,-21.0,'PULSE',.78)
            legend(42,-21.0,'PULSE',.78)
            for j,bank in enumerate(BANKS):
                for k,i in enumerate(bank):legend(44.7*(2*j-1),(k-5.5)*2.54,str(i),.82)
        if b.name=='TEST24':
            legend(0,-17.65,'NE2   TEST24   R12')
            legend(4,17.93,'INJ');legend(4,20.47,'GND')
        if b.name=='READ24':
            legend(0,27,'NE2   READ24   R12',1.05)
            for a,t in [(-1,'1V2'),(1,'3V3')]:
                legend(a*15,-26.27,t);legend(a*15,-23.73,'GND')
                legend(a*24,22.1,'FROM CORE' if a<0 else 'TO GIGA')
        self.put('POLY',dict(partitionId='',**poly(11,['R',mil(-b.w/2),mil(b.h/2),mil(b.w),mil(b.h),0,0],.1)))
        for i,(x,y,d,r) in enumerate(b.holes):
            pd=smd(Pad(i+1,x,y,d,d,'','',d,'circle'))
            pd.update(num='H'+str(i+1),plated=False,partitionId='',unusedInnerLayers=[],attrsMap={})
            self.put('PAD',pd)
        for net,l,x,y,*z in copper(b):
            if l==-1:
                od,dr=viadim(b)
                self.put('VIA',dict(partitionId='',groupId=0,netName=net,ruleName='',centerX=mil(x),centerY=mil(-y),holeDiameter=mil(dr),viaDiameter=mil(od),viaType='NORMAL',topSolderExpansion=None,bottomSolderExpansion=None,locked=False,unusedInnerLayers=[]))
            else:
                self.put('LINE',dict(partitionId='',groupId=0,netName=net,layerId=[1,15,16,2][l],startX=mil(x),startY=mil(-y),endX=mil(z[0]),endY=mil(-z[1]),width=mil(.16),locked=False,zIndex=-1))
        self.put('POUR',dict(partitionId='',groupId=0,netName='GND',layerId=15,width=.2,name='GND_IN1',order=1,path=[['R',mil(-b.w/2+.5),mil(b.h/2-.5),mil(b.w-1),mil(b.h-1),0,0]],pourType=dict(pourType='SOLID',fineness=8),keepIsland=False,locked=False,zIndex=-1))
    def save(self,boards,dest):
        self.lib(boards)
        for i,b in enumerate(boards,1):
            a=self.head('BOARD',b.name);self.meta(title=b.name,zIndex=i)
            s=self.head('SCH',b.name);self.meta(title=b.name+'_SCH',source='',board=a,zIndex=1)
            self.pages(b,s)
            self.pcb(b,a)
        self.head('CONFIG','');self.meta(defaultSheet='')
        with zipfile.ZipFile(dest,'w',compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr('project2.json',js(dict(title=self.stem,cbb_project=False,editorVersion='4.1.148',introduction='',description='NanoEye V2. Layout review only.',custom_tags='[]')))
            z.writestr(self.stem+'.epru','|\n'.join(self.records))
        print(dest.name,len(self.records),dest.stat().st_size)
if __name__=='__main__':
    bs=all_boards()
    for k,b in bs.items():
        name='NE2_'+k+'_r12'
        Bundle(name).save([b],DIR/k/(name+'.epro2'))
    Bundle('NE2_Review_r12').save(list(bs.values()),DIR/'NE2_Review_r12.epro2')
