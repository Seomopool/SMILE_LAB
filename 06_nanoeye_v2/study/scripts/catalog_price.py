"""Optional public LCSC listings refresher. Requires network, curl and bs4. Does not modify the released snapshot."""
from pathlib import Path
import json,datetime,subprocess,time,sys,re
from bs4 import BeautifulSoup
from hashlib import sha256
root=Path(__file__).resolve().parents[1]
def walk(x,sku):
    if isinstance(x,dict):
        if x.get('productCode')==sku and 'productPriceList' in x and 'minBuyNumber' in x:
            yield x
        else:
            for v in x.values():yield from walk(v,sku)
    if isinstance(x,list):
        for v in x:yield from walk(v,sku)
def get(part,sku):
    assert re.fullmatch(r'C[0-9]+',sku)
    url='https://www.lcsc.com/product-detail/'+sku+'.html'
    raw=subprocess.check_output(['curl','--fail','--location','--max-time','22','-sS',url])
    page=BeautifulSoup(raw,'html.parser')
    d=json.loads(page.find('script',type='application/json').text)
    x=next(walk(d,sku))
    assert x['productModel'].replace(' ','').casefold()==part.replace(' ','').casefold()
    assert x.get('currencyType','USD')=='USD'
    tiers={v['ladder']:v['usdPrice'] for v in (x['productPriceList'] or []) if v['usdPrice']}
    return dict(sku=sku,url=url,stock=x.get('stockNumber'),tiers=tiers,MOQ=x.get('minBuyNumber'),
                split=x.get('split'),package=x.get('encapStandard'),manufacturer=x.get('brandNameEn'),mpn=x['productModel'],
                source_sha256=sha256(raw).hexdigest(),fetched=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'))
if __name__=='__main__':
    output=Path(sys.argv[1]);assert not output.exists(),str(output)
    data={}
    for part,(sku,*_) in json.loads((root/'parts/catalog.json').read_text()).items():
        try:
            r=get(part,sku)
            print(part,sku,r['stock'],r['MOQ'],list(r['tiers'].items())[:2],flush=True)
            data[part]=r
        except Exception as ex:print(part,repr(ex),flush=True)
        time.sleep(.6)
    output.write_text(json.dumps(data,indent=1,ensure_ascii=False)+'\n')
