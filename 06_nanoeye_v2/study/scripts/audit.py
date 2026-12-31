"""Mechanical/electrical audit of shipped EasyEDA Pro archives vs board definitions
and separate MCP pad, DRC and ERC readbacks. No application or network required.
"""
from easy import *
from PIL import Image
checks=BASE/'checks'
def read(path):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        d=z.read(next(n for n in z.namelist() if n.endswith('.epru'))).decode()
    docs={}; kind=defaultdict(list); data={}
    for l in d.split('|\n'):
        h,b=[json.loads(i) for i in l.split('||',1)]
        if h['type']=='DOCHEAD':
            name=b['uuid'];docs[name]=q=defaultdict(list);kind[b['docType']].append(name)
        else:
            q[h['type']].append((h['id'],b))
            if h['type']=='META':data[name]=b
    return docs,kind,data
def attrs(doc):
    return {(v['parentId'],v['key']):v['value'] for k,v in doc['ATTR']}
def audit(path,bs):
    docs,k,data=read(path); rows=[]
    assert len(k['PCB'])==len(bs)
    for pcb in k['PCB']:
        br=data[pcb]['board'];b=bs[data[br]['title']];q=docs[pcb];at=attrs(q)
        sch=next(s for s in k['SCH'] if data[s]['board']==br)
        conn={};sch_mpn={};component_refs={}
        # Resolve actual symbol-pin endpoint to actual wire and net attribute for every pin.
        for page in [s for s in k['SCH_PAGE'] if data[s]['schematic']==sch]:
            x=docs[page];a=attrs(x);points={}
            for _,z in x['LINE']:
                for xy in [(z['startX'],z['startY']),(z['endX'],z['endY'])]:
                    lab=a[z['lineGroup'],'NET']
                    assert points.setdefault(xy,lab)==lab
            for id,c in x['COMPONENT']:
                ref=a[id,'Designator'];comp=next(t for t in b.components if t.ref==ref)
                assert comp.page==data[page]['title']
                sym=docs[a[id,'Symbol']];sa=attrs(sym)
                assert a[id,'Manufacturer Part']==parts[comp.part][1]
                assert a[id,'Catalog reference']==parts[comp.part][2]
                assert a[id,'Fit']==('DNP' if comp.dnp else 'FIT')
                assert a[id,'Add into BOM']==('no' if comp.dnp else 'yes')
                sch_mpn[ref]=a[id,'Manufacturer Part']
                for pid,p in sym['PIN']:
                    npin=sa[pid,'Pin Number']
                    pad=next(pp for pp in comp.pads if str(pp.n)==npin)
                    assert sa[pid,'Pin Name']==pad.fn and sa[pid,'Pin Type']==role(comp,pad)
                    key=(ref,npin);assert key not in conn
                    krot=-1 if c['rotation']==180 else 1
                    xy=(c['x']+krot*p['x'],c['y']+krot*p['y'])
                    conn[key]=points.get(xy,'')
        for id,v in q['COMPONENT']:
            ref=at[id,'Designator'];component_refs[id]=ref
            dev=data[at[id,'Device']]['attributes']
            assert sch_mpn[ref]==dev['Manufacturer Part']
            comp=next(t for t in b.components if t.ref==ref)
            assert dev['Fit']==('DNP' if comp.dnp else 'FIT')
            assert v['angle']==(180 if comp.side=='B' else 0)
            fp=docs[at[id,'Footprint']]
            for _,p in fp['PAD']:
                spec=next(pp for pp in comp.pads if str(pp.n)==p['num'])
                assert p['defaultPad']['width']==mil(spec.w) and p['defaultPad']['height']==mil(spec.h)
                assert (p['hole'] or {'width':0})['width']==mil(spec.drill)
        nets={}
        for id,v in q['PAD_NET']:
            t,c,no,_=json.loads(id);nets[component_refs[c],no]=v['padNet']
        ext={(c.ref,str(pp.n)):pp for c in b.components for pp in c.actual()}
        assert conn==nets=={k:v.net for k,v in ext.items()}
        assert len(q['VIA'])+len(q['LINE'])==len(copper(b))
        actual=json.loads((checks/f'native_{b.name}.json').read_text())
        dr=actual['drc']; rt=actual['routing']
        assert dr['passed'] and dr['strict'] and not dr['violationsCount']
        assert not rt['unroutedNets'] and rt['totalNets']==len(set(conn.values())-{''})
        assert set(rt['netNames'])==set(conn.values())-{''}
        assert len(actual['pads'])==len(ext)
        assert all(not (t[1]==1 and t[0]!='GND') for t in copper(b))
        dev=0
        for r,no,net,x,y,ly in actual['pads']:
            pt=ext.pop((r,no));assert (net or '')==pt.net
            assert ly==(12 if pt.drill else 1)
            dev=max(dev,abs(x*.0254-pt.x),abs(-y*.0254-pt.y))
        assert not ext and dev<.0015
        stack=actual['stackup'];mm=sum(l['thickness']*.0254 for l in stack)
        assert abs(mm-1.6)<.001 and sum(l['kind']=='copper' for l in stack)==4
        erc=json.loads((checks/'native_erc.json').read_text())
        e=[v for p,v in erc.items() if p.startswith(b.name+'__')]
        assert len(e)==len(set(c.page for c in b.components)) and all(v['passed'] and v['errorsCount']==0 for v in e)
        warns=[w for w in e[0]['violations']]
        if b.name=='P16':
            floats={int(i) for w in warns for i in w['message'].split(': ')[-1].split(', ')}
            assert floats=={i.n for i in b.components[-1].pads if not i.net}
        else:assert all(v['warningsCount']==0 for v in e)
        Image.open(checks/f'view_{b.name}.jpg').verify()
        rows.append(dict(archive=path.name,board=b.name,sha256=sha256(path.read_bytes()).hexdigest(),parts=len(sch_mpn),sheet_count=len(e),pins_matched=len(nets),unpinned=sum(net=='' for net in nets.values()),native_DRC=dr['violationsCount'],native_ERC_errors=0,native_ERC_warnings_groups_per_board=len(warns),native_nets=rt['totalNets'],unrouted=rt['unroutedNets'],copper_layers=4,thickness_mm=round(mm,5),max_readback_diff_um=round(dev*1000,3)))
    return rows
def writefile(path,rr):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,list(rr[0]));w.writeheader();w.writerows(rr)
def run_checks():
    bs=all_boards();rows=audit(DIR/'NE2_Review_r12.epro2',bs)
    print('Checked imported master against independent pad records:',sum(r['pins_matched'] for r in rows),'pins',sum(r['native_nets'] for r in rows),'nets')
    for name,b in bs.items():
        rows+=audit(DIR/name/f'NE2_{name}_r12.epro2',{name:b})
        out=[dict(component=c.ref,part=c.part,mpn=parts[c.part][1],package=c.fp,side=c.side,fit='DNP' if c.dnp else 'FIT',x_mm=c.x,y_mm=c.y,pad=pp.n,role=pp.fn,net=pp.net,x_pad_mm=pp.x,y_pad_mm=pp.y,drill_mm=pp.drill,width_mm=pp.w,height_mm=pp.h) for c in b.components for pp in c.actual()]
        writefile(DIR/name/'pinmap.csv',out)
    writefile(checks/'archives.csv',rows)
    print('Checked all seven individual archives against the same master readback.')
if __name__=='__main__':run_checks()

