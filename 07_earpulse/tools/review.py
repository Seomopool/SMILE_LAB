"""Cross-check KiCad X2 pad and Excellon locations with board definition.
Create separate per-variant assembly files. Top-view coordinates are in KiCad export axes.
"""
from layout import root,boards
import csv,re,json
from collections import Counter
folder=root/'hardware/review'
vp=root/'validation/plots'
def csvfile(path):return list(csv.DictReader(path.open()))
def table(path,rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
bom=csvfile(root/'design/bom.csv')
def xy(x,y):return (round((80+x)*1e6),-round((60+y)*1e6))
def flashes(text):return re.findall(r'^X(-?\d+)Y(-?\d+)D03\*',text,re.M)
def x2(text):
    pads={};current=None
    for line in text.splitlines():
        m=re.match(r'%TO.P,([^,]+),([^,*]+)',line)
        if m:current=m[1]+'.'+m[2]
        if current and line.endswith('D03*'):
            x,y=flashes(line)[0];assert current not in pads
            pads[current]=(int(x),int(y));current=None
    return pads
audit=[]
for name,b in boards.items():
    d=folder/name;spec=json.loads((d/(name+'-job.gbrjob')).read_text())
    assert spec['GeneralSpecs']['BoardThickness']==b.thick
    assert spec['GeneralSpecs']['LayerNumber']==(4 if name=='Link' else 2)
    listed={f['Path'] for f in spec['FilesAttributes']}
    assert listed=={f.name for f in d.glob('*.gbr')}
    def gerber(layer):
        text=(d/(name+'-'+layer+'.gbr')).read_text()
        assert '%MOMM*%' in text and '%FSLAX46Y46*%' in text and text.rstrip().endswith('M02*')
        return text
    path=[(int(x),int(y)) for x,y in re.findall(r'^X(-?\d+)Y(-?\d+)D0[12]\*',gerber('Edge_Cuts'),re.M)]
    assert len(path)==5 and path[0]==path[-1] and set(path)=={xy(x,y) for x in (0,b.w) for y in (0,b.h)}
    num=0;paste=0
    for side,face in enumerate(('F','B')):
        expected={ref+'.'+str(i):xy(x,y) for ref,p in b.parts.items() if p.side==side for i,_,x,y,*_ in p.pads()}
        actual=x2(gerber(face+'_Cu'))
        assert expected==actual,(name,face,set(expected.items())^set(actual.items()))
        num+=len(actual)
        if (d/(name+'-'+face+'_Paste.gbr')).exists():
            text=gerber(face+'_Paste')
            count=len(flashes(text))
            est=sum((4 if p.pkg=='SFH2704' else 20 if p.pkg=='RGT16' else len(p.nets)) for r,p in b.parts.items()
                if not r.startswith(('J','TP')) and p.side==side)
            assert count==est,(count,est)
            paste+=count
    drill=(d/(name+'.drl')).read_text()
    assert 'METRIC' in drill and 'T1C0.250' in drill and drill.rstrip().endswith('M30')
    observed=Counter((round(float(x)*1e6),round(float(y)*1e6)) for x,y in re.findall(r'^X([-0-9.]+)Y([-0-9.]+)',drill,re.M))
    exp=Counter(xy(x,y) for _,x,y in json.loads((root/'design'/(name+'.routes.json')).read_text())['vias'])
    assert observed==exp
    placement=csvfile(vp/(name+'.csv'))
    assert len(placement)==len(b.parts)
    for rec in placement:
        p=b.parts[rec['Ref']]
        assert round(1e6*float(rec['PosX']))==xy(p.x,p.y)[0] and round(1e6*float(rec['PosY']))==xy(p.x,p.y)[1]
        assert rec['Side']==('bottom' if p.side else 'top')
    audit.append(dict(board=name,x2_pads=num,holes=sum(observed.values()),nominal_paste_flashes=paste,plots=len(listed),profile='pass',xy='pass'))
    for mode in ['NFC','PV']:
        if (mode=='PV' and name=='Loop') or (mode=='NFC' and name=='Sun'):continue
        dest=folder/'assembly'/mode;dest.mkdir(exist_ok=True,parents=True)
        parts={r['Ref']:r for r in bom if r['Board']==name and int(r[mode+' build qty'])}
        population=[]
        for rec in placement:
            ref=rec['Ref']
            if ref not in parts:continue
            rec=rec.copy()
            if mode=='PV' and parts[ref]['Solar value override']:rec['Val']=parts[ref]['Solar value override']
            population.append(rec)
        if population:table(dest/(name+'-placement.csv'),population)
        if name=='Link':
            allowed={xy(x,y) for ref in parts for i,n,x,y,*_ in b.parts[ref].pads()}
            lines=[];seen=set();group=None
            # DNP apertures are omitted only in the separate review stencils. Keep X2 metadata.
            for line in gerber('F_Paste').splitlines():
                m=re.match(r'%TO.C,([^*]+)',line)
                if m:group=m[1]
                if line.endswith('D03*'):
                    assert group is not None
                    pos=tuple(map(int,flashes(line)[0]))
                    if group not in parts:assert pos not in allowed;continue
                    seen.add(pos)
                if line=='%TD*%':group=None
                lines.append(line)
            assert seen==allowed and len(seen)==len(flashes('\n'.join(lines)))
            (dest/'Link-F_Paste.gbr').write_text('\n'.join(lines)+'\n')
            audit[-1][mode+'_paste']=len(seen)
        if name=='Eye':audit[-1].update(NFC_paste=paste,PV_paste=paste)
for mode in ('NFC','PV'):
    rows=[]
    for r in bom:
        quantity=int(r[mode+' build qty'])
        if not quantity:continue
        value=(r['Solar value override'] if mode=='PV' else '') or r['Value or MPN']
        rows.append(dict(Board=r['Board'],Ref=r['Ref'],Qty=quantity,Value=value,Footprint=r['Footprint'],Specification=r['Specification']))
    assert next(r for r in rows if r['Board']=='Link' and r['Ref']=='R7')['Value']==('2.49M' if mode=='PV' else '1.87M')
    table(folder/'assembly'/mode/'BOM.csv',rows)
(vp/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
for r in audit:print(r)
