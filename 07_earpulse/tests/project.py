"""Portable offline checks of the actual deliverables, including printable meshes."""
from pathlib import Path
from collections import Counter
from html.parser import HTMLParser
from pypdf import PdfReader
import sys,os,csv,struct,json,re,hashlib,zipfile,base64
import numpy as np
root=Path(__file__).resolve().parents[1]
def csvrows(file):
    with (root/file).open() as f:
        rows=list(csv.DictReader(f))
    for r in rows:assert None not in r and None not in r.values(),(file,r)
    return rows
def js(file):return json.loads((root/file).read_text())
def expect(page,ref):
    if ref.startswith(('http://','https://','#')):return 0
    p=(page.parent/ref.split('#')[0]).resolve()
    assert p.is_relative_to(root) and p.exists(),(page,ref)
    return 1
class CheckHTML(HTMLParser):
    refs=0
    def handle_starttag(self,tag,attrs):
        for key,item in attrs:
            if key in ['href','src'] and item:self.refs+=expect(root/'EarPulse.html',item)
def links():
    n=0
    for p in [root/'README.md',root/'firmware/NOTICE.md',*(root/'docs').glob('*.md')]:
        for a,b in re.findall(r'\]\(([^)]+)\)|(?:src|href)="([^"]+)"',p.read_text()):
            n+=expect(p,a or b)
    html=CheckHTML();data=(root/'EarPulse.html').read_text();html.feed(data);n+=html.refs
    assert base64.b64encode((root/'bench/snn.wasm').read_bytes()).decode() in data
    assert '/*DATA*/' not in data and '/*APP*/' not in data
    print('Local document links verified',n)
def stl():
    dims=csvrows('validation/mechanical/print.csv')
    assert len(dims)==11
    for row in dims:
        p=root/'mechanical/print'/(row['part']+'.stl')
        b=p.read_bytes()
        n=struct.unpack_from('<I',b,80)[0]
        assert n>0 and 84+50*n==len(b)
        t=np.frombuffer(b,offset=84,dtype=np.dtype([('normal','<f4',3),('p','<f4',(3,3)),('att','<u2')]))['p'].astype('f8')
        assert np.isfinite(t).all()
        v=np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6
        assert abs(v/float(row['volume_mm3'])-1)<.005,(p,v,row)
        assert np.max(abs(np.ptp(t.reshape(-1,3),axis=0)-np.array([float(row[a+'_mm']) for a in 'xyz'])))<.01
        edges=Counter((tuple(q[i-1]),tuple(q[i])) for q in t for i in range(3))
        assert set(edges.values())=={1} and all((b,a) in edges and b!=a for a,b in edges),p
    checks=js('validation/mechanical/interference.json')
    assert len(checks)==8
    for r in checks:
        assert not r['intersections'] and r['solid_tests']>0
        f=root/'mechanical/assemblies'/(r['assembly']+'.step')
        assert f.read_bytes().rstrip().endswith(b'END-ISO-10303-21;')
    tags=csvrows('validation/mechanical/tags.csv')
    assert sum(int(a['paths']) for a in tags)==len(csvrows('design/harness.csv'))==26
    assert all(int(a['interferences'])==0 for a in tags)
    print('Eleven closed oriented meshes with matching bounds and volume, 8 CAD assemblies, 26 wire paths')
def reports():
    pa=js('validation/plots/audit.json');ka=js('validation/kicad/audit.json');geo=js('validation/plots/connectivity.json')
    assert len(pa)==len(ka)==len(geo)==4
    assert sum(r['x2_pads'] for r in pa)==sum(r['pads'] for r in geo)==230
    assert sum(r['holes'] for r in pa)==sum(r['vias'] for r in geo)==72
    assert sum(r['nets'] for r in geo)==46 and not sum(r['shorts']+r['opens'] for r in geo)
    assert all(r['erc']==r['drc']==r['unconnected']==0 for r in ka)
    assert all(not js('design/'+k['board']+'.routes.json')['failed'] for k in ka)
    assert all(len(csvrows(p))>0 for p in ['design/bom.csv','design/external.csv'])
    for variant,exp in [('NFC',63),('PV',72)]:
        bom=csvrows('hardware/review/assembly/'+variant+'/BOM.csv')
        assert sum(int(i['Qty']) for i in bom)==exp
        r={v['Ref']:v['Value'] for v in bom if v['Board']=='Link'}
        assert ('R5' in r)==(variant=='PV') and ('R6' in r)==(variant=='NFC')
        assert r['R7']==('2.49M' if variant=='PV' else '1.87M')
    ac=csvrows('validation/analog/summary.csv')
    assert len(ac)==7 and 16.5<float(ac[0]['mV_pk_1p2'])<16.7
    assert len(csvrows('validation/analog/injection.csv'))==5
    assert len(csvrows('validation/power/stack_screen.csv'))==80
    rows=csvrows('validation/signal/bidmc_records.csv')
    v=csvrows('validation/signal/bidmc_summary.csv')
    assert len(rows)==53 and len(v)==3
    ev=v[1]
    for k in ['seconds','reports','bad10']:
        assert sum(int(r[k]) for r in rows[10:])==int(ev[k]),k
    assert (ev['seconds'],ev['reports'],ev['mae'],ev['bad10'])==('20120','13609','1.747','363')
    assert len(csvrows('validation/signal/sensitivity.csv'))==156
    assert 3.2<js('validation/rf/coil.json')['Mohan_uH']<3.4
    print('Four PCB and manufacturing audits, variant populations, analog, power, RF and replay reports verified')
def binaries():
    for f in ['arm','web','protocol']:
        assert 'PASS' in (root/'validation/firmware'/(f+'.txt')).read_text()
    for n in ('BUILD_SOLAR','BUILD_NFC','BUILD_CAPTURE','FACTORY_FTM'):
        stem=root/'firmware/build'/n
        assert stem.with_suffix('.elf').read_bytes().startswith(b'\x7fELF')
        assert stem.with_suffix('.hex').read_text().rstrip().endswith(':00000001FF')
    with zipfile.ZipFile(root/'reader/android/EarPulse-bench.apk') as z:
        assert not z.testzip() and {'classes.dex','AndroidManifest.xml'}.issubset(z.namelist())
    assert all(p.stat().st_size==7680 for p in (root/'validation/fixture').glob('*.bin'))
    reader=PdfReader(str(root/'output/pdf/EarPulse-A1.pdf'))
    assert len(reader.pages)==len(reader.outline)==12
    for i,page in enumerate(reader.pages):
        body=page.extract_text()
        assert len(body)>160
        if i<8:assert 'EARPULSE' in body.upper()
    assert '67.64%' in reader.pages[5].extract_text()
    print('Four ARM image pairs, packaged Android receiver, WebAssembly and 12 PDF pages verified')
if __name__=='__main__':
    assert __debug__
    links();stl();reports();binaries()
    print('PASS. Artifact consistency only. No physical hardware or biological measurement.')
