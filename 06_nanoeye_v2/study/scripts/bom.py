"""Create option-specific and consolidated bills of materials. No order interface.
All estimates use timestamped local snapshots. Missing figures stay blank.
"""
from easy import parts
from model import *
from collections import defaultdict,Counter
import json,itertools,re
directory=BASE/'parts'
def load(p):
    return json.loads((directory/p).read_text())
def dump(file,rows):
    rows=list(rows)
    with (directory/(file+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
lc=load('lcsc_snapshot.json');dk=load('digikey_snapshot.json')
date='2026-12-30'
parts=dict(parts,**{'470p':('Murata','GRM1885C1H471JA01D','C85979'),'2n2':('Murata','GRM1885C1H222JA01D','C77033'),'200k':('Yageo','RC0603FR-07200KL','C105574')})
rating={
'TLV3691IDCKR':'Push-pull nano-power comparator 0.9–6.5 V, DCK-5',
'TMUX1101DCKR':'SPST NO, active high, 1.08–5.5 V DCK-5',
'SFH2704':'1.51 mm² Si PIN, nominal 13.4 pF, near 0 V',
'VEMD4010X01':'0.42 mm² Si PIN, nominal 7 pF, near 0 V',
'PIN-4X4D':'4×4 Si PIN, 1.96 mm²/element. Common K. Rsh unresolved',
'SN74LXC8T245PWR':'8-bit Schmitt translator 1.1–5.5 V VA/VB, PW-24',
'1n':'1.0 nF','2n2':'2.2 nF','470p':'470 pF','75p':'75 pF',
'100n':'100 nF 50 V ±10% X7R','10u':'10 µF 10 V ±10% X5R. Check effective C',
'10M':'10 MΩ','300k':'300 kΩ','200k':'200 kΩ','1k':'1 kΩ','1M':'1 MΩ','100M':'100 MΩ','100M_OPT':'100 MΩ','220R':'220 Ω','51M':'51 MΩ'}
for k in ('1n','2n2','470p','75p'):rating[k]+=' 50 V ±5% C0G'
for k in ('10M','300k','200k','1k','1M','220R'):rating[k]+=' ±1%, 0.1 W'
for k in ('51M','100M','100M_OPT'):rating[k]+=' ±5%, 0.125 W. Characterize leakage'
def select(s):
    if s in dk and (s.startswith(('SSW','TSW')) or s in ['SFH 2704','PIN-4X4D','TMUX1101DCKR','VEMD4010X01','GRM1885C1H102JA01D','CC0603KRX7R9BB104','RC0805JR-0751ML']):
        return 'DigiKey',dk[s]
    return 'LCSC',lc[s]
def alt(k):
    if k in ('1n','2n2','470p'):return 'Use only population in option map. Changes timing and power.'
    if k=='100n':return 'Samsung CL10B104KB8NNNC matches rating. Check stock and pad.'
    if k=='PIN-4X4D':return 'HOLD for pin and shunt confirmation. PIN-4X4 is a different package.'
    if k=='SFH2704':return 'Verify footprint and stencil. VEMD uses a different PCB.'
    if k=='VEMD4010X01':return 'Use V24 only. SFH needs S16 or S24.'
    if k=='SN74LXC8T245PWR':return 'Do not fit AXC without a slew-rate review.'
    if k=='TMUX1101DCKR':return '1102 has opposite logic. Not a substitute.'
    if k=='TLV3691IDCKR':return 'Check offset, output drive and hysteresis before any change.'
    if k in ('300k','200k'):return '300 k at 1.2 V, 200 k only for 1.8 V experiment.'
    if 'M' in k:return 'Same tolerance, package and bias class only after leakage test.'
    return 'No other MPN qualified.'
def item(mpn,maker,spec,pack,supplier,sku,url,stock,tiers,moq,split,note,asof=date,evidence='public listing',currency='USD',lcsc=''):
    return dict(manufacturer=maker,mpn=mpn,rating=spec,package=pack,supplier=supplier,sku=sku,url=url,optional_LCSC=lcsc,as_of_UTC=asof,evidence=evidence,stock_units=stock,MOQ=moq,pack_increment=split,currency=currency,tiers=tiers,review=note)
def comp(k,pack):
    mf,mpn,sku=parts[k]
    sp,x=select(mpn)
    assert x['mpn'].replace(' ','').upper()==mpn.replace(' ','').upper()
    if sku and mpn in lc:assert lc[mpn]['sku']==sku
    if k in rating:spec=rating[k]
    else:spec='1×%d, 2.54 mm, THT, '%int(pack.split('x')[1])+('female top entry 8.51 mm' if mpn.startswith('SSW') else 'male straight post 5.84 mm')
    return item(mpn,mf,spec,pack,sp,x['sku'],x['url'],x['stock'],x['tiers'],x['MOQ'],x['split'],alt(k),x.get('fetched',date),'indexed US listing, '+x['source_age'] if 'source_age' in x else 'US listing snapshot',lcsc=sku)
def line(x,ref,fit,skip=0,group='',section=''):
    # Never price a DNP as fitted. Show the first priced tier even for a spare.
    y=x.copy();prices={int(i):float(v) for i,v in y.pop('tiers').items()}
    moq=y['MOQ'] or 1;s=y['pack_increment'] or 1
    q=math.ceil(max(fit,moq,min(prices,default=1))/s)*s if fit else 0
    tier=max((i for i in prices if i<=q),default=min(prices,default=0))
    unit=prices.get(tier,'')
    if fit>0 and isinstance(y['stock_units'],int) and q>y['stock_units']:
        y['review']+=' Check quantity, limited stock.'
    return dict(group=group,purpose=section,ref=ref,fit=fit,DNP=skip,buy_units=q,**y,tier_at_qty=tier or '',unit=unit,extended_fit=round(unit*fit,5) if unit!='' else '',extended_buy=round(unit*q,5) if unit!='' else '')
def board_rows(board,n=24,cap='1n',tag=None):
    group=tag or board
    fp=BASE/'electronics'/board
    with (fp/'pinmap.csv').open() as f:collected={r['component']:r for r in csv.DictReader(f)}
    assert len(collected)==len(json.loads((fp/'board.json').read_text())['components'])
    grouped=defaultdict(list);ll=[];refmap=[]
    for ref,c in collected.items():
        assert parts[c['part']][1]==c['mpn']
        k=c['part'];fit=c['fit']=='FIT'
        if board=='CORE24' and not ref.startswith('J'):
            idx=int(ref[1:])
            # Rails and connector functions stay fitted across all variants.
            if idx<300 or idx>400:fit&=idx%100<=n
            if k=='1n' and fit:k=cap
        if board=='CORE24' and n==16:
            if ref.startswith('U'):assert fit==(int(ref[1:])%100<=16)
        grouped[k,c['package'],fit].append(ref)
        refmap.append(dict(population=group,pcb=board,ref=ref,fit=int(fit),mpn=parts[k][1],CAD_baseline=c['mpn'],value=k,side=c['side'],x_mm=c['x_mm'],y_down_mm=c['y_mm'],package=c['package']))
    assert len(refmap)==len(collected)
    for (k,pack,f),refs in grouped.items():
        it=comp(k,pack)
        ll.append((it,' '.join(sorted(refs,key=lambda x:int(x[1:]))),len(refs) if f else 0,0 if f else len(refs),group,'populated PCB'))
    assert sum(rec[2]+rec[3] for rec in ll)==len(collected)
    if board=='CORE24':assert sum(rec[2] for rec in ll)==11+7*n
    return ll,refmap
# Snapshot of optics (public Commonlands product feed) and small hardware.
extra={}
def add(id,maker,mpn,spec,pack,vendor,sku,url,stock,price,review,curr='USD',evidence='public listing, verify',moq=1):
    extra[id]=item(mpn,maker,spec,pack,vendor,sku,url,stock,{} if price=='' else {1:price},moq,1,review,evidence=evidence,currency=curr)
for k,mpn,spec,pg,qty,usd,note in [
 ('CIL081','CIL081-F2.0-M12A650','8 mm f/2.0, M12A, 650 nm IRC, 12 mm circle','8mm-m12-lens',84,79,'EOL. Confirm rear clearance, focus and travel.'),
 ('CIL060','CIL060-F2.8-M12A650','6 mm f/2.8, M12A, 650 nm IRC, 9.3 mm circle','portrait-6mm-m12-lens',102,19,'Check focus and clearance. CLA019 base conflicts with P16.'),
 ('holder','CLA024-LCP','M12×0.5, H12 mm, 22 mm screw pitch','m12-lens-holder-cla024',438,4.5,'HOLD. Verify throat, flange, screw engagement, barrel length and shim.')]:
    add(k,'Commonlands',mpn,spec,'M12','Commonlands',mpn,'https://commonlands.com/products/'+pg,qty,usd,note,evidence='mcp.commonlands.com/products/'+mpn+' at 15:16 UTC')
add('ring','M12 Lenses','PT-LRM12-2.0M','M12×0.5 aluminum Ø15.3 × 2','lock ring','M12Lenses','PT-LRM12-2.0M','https://www.m12lenses.com/M12x0-5-Lock-Ring-CNC-Machined-Aluminum-p/pt-lrm12-2.0m.htm',965,6.95,'Check free thread. Lensation LRM12V2 Ø15.8 is envelope alternate.')
for key,sku,desc,stock,usd,pg in [('nut','MNFHX020CSS','M2×0.4 DIN 934 A2',215,.12,'m2-4-finished-hex-nuts-stainless-steel-a2-din-934'),('bolt','MSH020CF006SS','M2×6 DIN 912 A2',380,.19,'m2-0-4x6mm-metric-socket-head-cap-screw-a2-stainless-steel-din-912-full-thread')]:
    add(key,'Verify maker',sku,desc,'piece','MacDonald',sku,'https://macdonaldindustrial.com/product/'+pg+'/',stock,usd,'Supplier SKU. Verify 4 AF × 1.6 nut and 3.8 × 2 screw head.')
for l,gbp in [(18,.19),(22,.70)]:
    sku='CAPSKTMS-MA2-02'+str(l)
    add('stack'+str(l),'Verify maker',sku,'M2×%d DIN 912 A2'%l,'piece','Fusion Fixings',sku,'https://www.fusionfixings.co.uk/products/m2-x-%dmm-socket-cap-head-screw-a2-stainless-steel-din-912'%l,'check',gbp,'Supplier SKU. GBP ex VAT. Check length after actual mating.','GBP')
for l,pn in [(6,'TR00036676-117'),(8,'TR00036677-117')]:
    add('lens'+str(l),'TR Fastenings',pn,'M1.7×%d candidate for plastic'%l,'piece','TR Fastenings',pn,'https://www.trfastenings.com/Products/Catalogue/Fasteners-for-Plastic/Screws-for-Plastic/1000/JCIS-B-Type-M1-point-4-to-M2-point-6/Pan-Head/'+pn,'RFQ','','HOLD. Confirm holder pilot, locking method and thread depth before choosing length.',moq='')
for sku,style,why in [('794','40 × F-F 75 mm','CORE to READ. 28 including grounds. Check capacitive load.'),('826','40 × F-M 150 mm','READ to GIGA 24 + grounds. Establish common reference first.')]:
    add(sku,'Adafruit',sku,style,'40 leads','Adafruit',sku,'https://www.adafruit.com/product/'+sku,'check',3.95,why)
for r in csv.DictReader((DATA/'mechanical_parts.csv').open()):
    k=r['id'];price=round(float(r['print_cost_model_USD']),4)
    add(k,'NE2','PRINT-'+k,r['notes'],'resin','Internal',k,'../mechanical/print/'+k+'.step','custom',price,'Assume $1 per item + $0.40/cm³. No shipping, support, labor, waste or curing.',evidence='scenario only')
for k in ['CORE24','READ24','TEST24',*heads]:
    add('pcb'+k,'NE2',k+'-R12','1.60 mm, 4 copper layers. Quote separately.','PCB','Unselected',k,'../electronics/'+k+'/', 'RFQ','','Layout review only. Includes no stencil, assembly or freight.',evidence='no quote',moq='')
def pack(group,items,section='hardware'):
    return [(extra[k],k,n,0,group,section) for k,n in items]
def lines(ll):
    return [line(*r) for r in ll]
def combine(ll,title):
    out=[];group=defaultdict(list)
    for rec in ll:group[rec[0]['mpn']].append(rec)
    for mpn,z in sorted(group.items()):
        t=z[0][0]
        assert all(x[0]['sku']==t['sku'] and x[0]['supplier']==t['supplier'] for x in z)
        ref=' | '.join(x[4]+' '+x[1]+(' [DNP]' if not x[2] else '') for x in z)
        out.append(line(t,ref,sum(x[2] for x in z),sum(x[3] for x in z),title,'combined'))
    return out
def dollars(ll,key='extended_buy',currency='USD'):
    return round(sum(v[key] or 0 for v in ll if v['currency']==currency),4)
def run():
    by={};pick=[];summ=[];poprows=[]
    for group,br,n,p in [(b,b,24,'1n') for b in [*heads,'TEST24','READ24','CORE24']]+[('CORE16_1n','CORE24',16,'1n'),('CORE16_470p','CORE24',16,'470p'),('CORE24_470p','CORE24',24,'470p'),('CORE16_2n2','CORE24',16,'2n2')]:
        ll,mm=board_rows(br,n,p,group)
        ll+=pack(group,[('pcb'+br,1)],'board')
        v=lines(ll);by[group]=ll;pick.extend(mm)
        dump('BOM_'+group,v)
        summ.append(dict(group=group,components=sum(t[2] for t in ll[:-1]),dnp=sum(t[3] for t in ll),USD_parts=dollars(v,'extended_fit'),USD_buy=dollars(v),GBP_buy=dollars(v,currency='GBP'),unpriced=' '.join(row['mpn'] for row in v if row['fit'] and row['unit']=='')))
    dump('population',pick)
    stack=pack('STACK',[('stack_tube_11p05',5),('stack18',4),('stack22',1),('nut',5)])
    bench=by['TEST24']+by['READ24']+pack('LINK',[('794',1),('826',1)])
    dump('BOM_stack',lines(stack));dump('BOM_reusable_bench',combine(bench,'bench'))
    suite=[];options=[];base=by['CORE24']
    for code,(hd,op,p,c) in designs.items():
        n=heads[hd][1]*4;coreName='CORE'+str(n)+{470:'_470p',1000:'_1n' if n==16 else '',2200:'_2n2'}[c]
        mask='cap_'+('H' if code=='I' else code)
        group='optic '+code
        if op.startswith('CIL'):vis=pack(group,[(op,1),('holder',1),('ring',1),('CLA024_shim_'+('3p2' if hd=='P16' else '1p0'),1),('lens8' if hd=='P16' else 'lens6',2)])
        else:vis=pack(group,[(mask,1),('nut',4),('bolt',4)])
        cell=by[coreName]+stack+by[hd]+vis
        target=combine(cell,'option '+code)
        dump('Option_'+code,lines(cell));dump('Buy_'+code,target)
        options.append(dict(code=code,head=hd,core=coreName,cap_pF=c,fit=n,optic=(op if op.startswith('CIL') else mask),core_buy_USD=dollars(combine(by[coreName],'core')),head_buy_USD=dollars(combine(by[hd],'head')),optics_buy_USD=dollars(lines(vis)),frame_USD=dollars(lines(stack)),stack_USD_fit=dollars(target,'extended_fit'),stack_USD_buy=dollars(target),plus_GBP=dollars(target,currency='GBP'),bench_only_USD=dollars(combine(bench,'bench')),stack_and_bench_buy_USD=dollars(combine(cell+bench,'plus bench')),unpriced=' '.join(row['mpn'] for row in target if row['unit']=='' and row['fit'])))
    # One of every PCB, one 24-way 1 nF core, reusable stack and bench. Refit optics sequentially.
    service=[(comp(k,packid),why,n,0,'ALTERNATES','service stock') for k,packid,n,why in [('470p','0603',24,'D or H'),('2n2','0603',16,'I'),('200k','0603',1,'R302 for 1.8 V only'),('51M','0805',24,'TEST24 optional shunts'),('100M','0805',24,'CORE optional leaks')]]
    ancillary=pack('Sequential optics',[(k,1) for k in ['CIL081','CIL060','holder','ring','CLA024_shim_1p0','CLA024_shim_2p0','CLA024_shim_3p2','cap_A','cap_C','cap_E','cap_H']+['dummy_'+k for k in heads]]+[('lens6',2),('lens8',2),('nut',4),('bolt',4)])
    for name,order in [('all_boards',base+sum([by[hd] for hd in heads],[])+bench+stack+service+ancillary),('shortlist',by['CORE16_2n2']+by['S16']+stack+bench+pack('H I A swaps',[('cap_H',1),('cap_A',1),('dummy_S16',1),('nut',4),('bolt',4)])+[(comp(k,'0603'),why,16,0,'SWAP','service stock') for k,why in [('470p','H'),('1n','A')]]),('bench',bench)]:
        tab=combine(order,name)
        if name!='bench':dump('Buy_'+name,tab)
        suite.append(dict(scope=name,USD=dollars(tab),plus_GBP=dollars(tab,currency='GBP'),unpriced=' '.join(row['mpn'] for row in tab if row['unit']=='' and row['fit'])))
    dump('BOM_service',lines(service+ancillary));dump('board_costs',summ);dump('package_costs',suite)
    dump('option_costs',options)
    print('BOM populations',len(pick),'components, grouped purchases',suite)
    for o in options:print(o['code'],o['core'],o['stack_USD_buy'],o['plus_GBP'])
if __name__=='__main__':run()
