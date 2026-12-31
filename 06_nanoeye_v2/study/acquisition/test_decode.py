"""Unit and end-to-end digital wiring tests. Uses a host C++ compiler and Python stdlib only."""
import sys,re,subprocess,tempfile,random
from collections import defaultdict
from hashlib import sha256
from decode import *
def pincheck(variant):
    if variant:
        text=Path(variant).read_text().split('PinDescription g_APinDescription[] = {',1)[1].split('};')[0]
        gpios=re.findall(r'^\s*\{ P([A-K])_(\d+),',text,re.M)[22:46]
        assert len(gpios)==24
        print('Arduino mbed_giga 4.6.0 variant.cpp SHA256',sha256(Path(variant).read_bytes()).hexdigest())
        Path(__file__).with_name('variant_pins.csv').write_text('D,port,pin\n'+''.join(f'{i},{s},{v}\n' for i,(s,v) in enumerate(gpios,22)))
    else:
        with Path(__file__).with_name('variant_pins.csv').open() as f:
            gpios=[(a['port'],a['pin']) for a in csv.DictReader(f)]
    assert len(set(gpios))==24
    with (ROOT/'data'/'end_to_end.csv').open() as f:rows=list(csv.DictReader(f))
    assert len(rows)==sum(OPTIONS.values())
    def lookup(board):
        with (ROOT/'electronics'/board/'pinmap.csv').open() as f:
            return {r['component']+'.'+r['pad']:r['net'] for r in csv.DictReader(f)}
    boards={b:lookup(b) for b in ['S16','S24','P16','V24','CORE24','READ24','TEST24']}
    for r in rows:
        m=int(r['channel']);g=int(r['GIGA_D']);assert g==m+21
        assert r['gpio']=='P'+''.join(gpios[m-1])
        hd=boards[r['head']];co=boards['CORE24'];out=boards['READ24'];fx=boards['TEST24']
        a=r['head_to_core'];ts=r['level_shifter']
        assert hd[r['anode']]==hd[a]==co[a]==co[f'U{m}.1']==co[f'U{m+100}.2']==fx[a]==f'M{m:02d}'
        assert co[f'U{m}.4']==co[f'U{m+100}.4']==f'Q{m:02d}'
        assert {co[f'R{m+100}.1'],co[f'R{m+100}.2']}=={f'Q{m:02d}',f'OUT{m:02d}'}
        assert co[r['core_output']]==out[r['READ_input']]==out[ts+'.'+r['A_pin']]==f'OUT{m:02d}'
        assert out[r['READ_output']]==out[ts+'.'+r['B_pin']]==f'B{m:02d}'
        assert int(r['A_pin'])+int(r['B_pin'])==24
        assert r['READ_input']==a and r['READ_output']==r['core_output']
        rot=r['code'] not in 'ACHI'
        ch=(int(r['scene_row'])-1)*4+int(r['scene_col'])
        assert ch==(OPTIONS[r['code']]-m+1 if rot else m)
    print('Verified',len(rows),'paths from scene and diode through PCB, dummy, translator, GPIO.')
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/'walk.cpp';binary=Path(td)/'walk'
        p.write_text('#include "map24.h"\n#include <iostream>\nint main(){uint32_t a,b,c,d,e;while(std::cin>>a>>b>>c>>d>>e)std::cout<<pack24(a,b,c,d,e)<<"\\n";}\n')
        subprocess.run(['c++','-std=c++14','-I',str(Path(__file__).parent/'NE2_GIGA'),str(p),'-o',str(binary)],check=True)
        rng=random.Random(63)
        vec=[1<<i for i in range(80)]+[0,2**80-1]+[rng.getrandbits(80) for _ in range(4096)]
        inputs=[];expected=[]
        for i in vec:
            ports={k:(int(i)>>(16*pos))&0xffff for pos,k in enumerate('EGIJK')}
            inputs.append(' '.join(map(str,ports.values()))+'\n')
            expected.append(sum(((ports[p]>>int(k))&1)<<b for b,(p,k) in enumerate(gpios)))
        actual=subprocess.check_output([str(binary)],input=''.join(inputs),text=True)
        assert list(map(int,actual.split()))==expected
        print('Host C++ pack24 passed',len(vec),'single-bit, full-port and random tests.')
def fixture(n=24):
    toggle=defaultdict(int)
    for j in range(n):
        for t in range(500,100000,2000+500*j):
            toggle[t]|=1<<j;toggle[t+40]|=1<<j
    lines=[f"NE2,100000,0,{len(toggle)},100000,3,0"];state=0
    for t,change in sorted(toggle.items()):
        state^=change
        lines.append(f'{t},{state:X}')
    return '\n'.join(lines)+'\nEND\n'
def test():
    demo=fixture()
    for code,n in OPTIONS.items():
        q,e,bad=decode(parse(fixture(n)),code);assert not bad
        assert len(e)==2*sum(r['rises'] for r in q)
        assert sum(a['t_us']==500 and a['edge'] for a in e)==n
        for j,r in enumerate(q):
            assert r['median_high_us']==r['min_high_us']==40 and r['decoded_Hz']==1e6/(2000+500*j)
    Path(__file__).with_name('synthetic_24.ne2').write_text(demo)
    assert decode(parse(demo),'A')[2]
    assert decode(parse(demo.replace(',3,0\n',',3,2\n')),'C')[2]
    assert decode(parse(demo.replace(',3,0\n',',25,0\n')),'D')[2]
    for txt in (demo[:-7],demo.replace('500,FFFFFF','500,1000000'),demo.replace('500,FFFFFF','500,0'),demo.replace('540,0','400,0'),demo.replace('100000,0,','90000,0,')):
        try:parse(txt)
        except ValueError:continue
        raise RuntimeError('malformed input accepted')
    fr=parse('NE2,100000,3,2,100000,2,0\n10,2\n150,3\nEND')
    r,_,flags=decode(fr,'A')
    assert r[0]['median_high_us']=='' and r[0]['rises']==1 and r[0]['source']=='count' and flags==['channel 2 held high']
    print('Bench decoder passed. All 9 options, partial highs, simultaneous and independent edges, invalid streams, overflow, gap and spare-input detection.')
    print('Software only. Delay, amplitude and dropped pulses before the GPIO were not measured.')
if __name__=='__main__':
    pincheck(sys.argv[1] if len(sys.argv)>1 else None);test()
