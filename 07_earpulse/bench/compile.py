"""Package the offline viewer. All computations are local. No server or CDN."""
import sys,csv,json,base64
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parent
sys.path.insert(0,str(root/'tools'))
from layout import boards,body
def sheet(s):
    with (root/s).open() as f:return list(csv.DictReader(f))
bom={(p['Board'],p['Ref']):p for p in sheet('design/bom.csv')}
info={}
for n,b in boards.items():
    parts={}
    for ref,p in b.parts.items():
        meta=bom[n,ref]
        parts[ref]=dict(value=p.value,solar=meta['Solar value override'] or p.value,foot=p.pkg,spec=p.spec,
             nfc=int(meta['NFC build qty']),pv=int(meta['PV build qty']),bounds=p.bounds()[:4],
             side=p.side,pads=list(p.pads()),pins=p.pins)
    r=json.loads((root/'design'/(n+'.routes.json')).read_text())
    info[n]=dict(parts=parts,w=b.w,h=b.h,thick=b.thick,wires=r['wires'],vias=r['vias'])
v=sheet('validation/power/nfc_traces.csv')[::4]
traces={k:[round(float(p[k]),3) for p in v] for k in v[0]}
bundle=dict(wasm=base64.b64encode((here/'snn.wasm').read_bytes()).decode(),boards=info,traces=traces)
for n,f in [('clip','clip.png'),('tagNfc','tag-nfc.png'),('tagPv','tag-pv.png'),('exploded','exploded.png'),('pv','solar.png')]:
    bundle[n]='data:image/png;base64,'+base64.b64encode((root/'docs/mechanical'/f).read_bytes()).decode()
text=(here/'page.html').read_text().replace('/*DATA*/',json.dumps(bundle,separators=(',',':'))).replace('/*APP*/',(here/'app.js').read_text())
(root/'EarPulse.html').write_text(text)
