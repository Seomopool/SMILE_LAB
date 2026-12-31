"""Bench screen of a 30 s four-channel nRF52 capture. For a known, stationary input only.
Use the clocked 8.47 nA + 0.1% optical stimulus or electrical injection in docs/Bench.md.
"""
from pathlib import Path
import argparse,sys
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'simulation'))
from replay import replay,FS
def read(p):
    if p.stat().st_size!=30*FS*8:raise ValueError('Expected exactly 7680 bytes')
    adc=np.fromfile(p,dtype='<i2').reshape(-1,4)
    if np.any((adc< -128)|(adc>4224)):raise ValueError('Outside expected 12-bit SAADC range')
    return adc
def screen(adc,f=1.2,null=False,target_mv=16.54):
    assert adc.shape==(960,4)
    result=replay(adc)
    # Last 18 seconds of each capture. Least squares permits test frequencies
    # that do not span an integer number of cycles.
    ts=np.arange(len(adc))[12*FS:]/FS
    v=adc[12*FS:]*2.4/4096
    fit=np.column_stack([np.ones_like(ts),ts-ts.mean(),np.sin(2*np.pi*f*ts),np.cos(2*np.pi*f*ts)])
    b=np.linalg.lstsq(fit,v,rcond=None)[0]
    rms=np.std((v-fit@b),axis=0)*1000
    mv=np.hypot(*b[2:])*1000
    dc=np.array([b[0,0]-b[0,1],b[0,2]-b[0,3]])/.047
    levels=(v.min(axis=0),v.max(axis=0))
    per_sec=result[12*FS::FS]
    bpm=per_sec[:,5].astype(float)
    quality=per_sec[:,6]
    rate=bpm[bpm>0]
    ok=abs(bpm-60*f)<=3
    tests={'ADC headroom':bool(levels[0].min()>.12 and levels[1].max()<2.02),
           'Light near design point':bool(np.all((dc>6.77)&(dc<10.17))),
           'Channel match':bool(abs(dc[0]-dc[1])<.10*max(dc)),
           'Quiet reference':bool(mv[3]<1.7),
           'Residual PPG RMS':bool(max(rms[1],rms[3])<2.5),
           'Drift below 0.5 mV/s':bool(max(abs(b[1,1]),abs(b[1,3]))<.0005)}
    if null:
        tests['Quiet tissue path']=bool(mv[1]<1.7)
        tests['No estimates']=not np.any(result[12*FS:,5])
    else:
        tests['Tone amplitude within 20%']=bool(abs(mv[1]/target_mv-1)<.2)
        tests['Within 3 bpm on at least 15 of 18 ticks']=int(sum(ok))>=15
    print('Channels                    LT        PT        LR        PR')
    for name,values in [('Mean V',b[0]),('Peak at test tone mV',mv),('Residual RMS mV',rms),('Slope mV/s',b[1]*1000)]:
        print(f'{name:22s}',*['%9.4f'%x for x in values])
    print('Approximate mean photocurrent (nA)     %.3f     %.3f'%tuple(dc))
    print('One-second reports    %d of 18'%len(rate),'  median bpm',np.median(rate) if len(rate) else 'none',
          '  median score',np.median(quality[bpm>0]) if len(rate) else 'none')
    for n,ok in tests.items():print('[pass]' if ok else '[FAIL]',n)
    print('Pass criteria apply to a stationary bench fixture only.')
    return all(tests.values())
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('input',type=Path);a.add_argument('--hz',type=float,default=1.2)
    a.add_argument('--target-mv',type=float,default=16.54,help='expected PPG sine peak in mV')
    a.add_argument('--null',action='store_true',help='no pulse or motion expected')
    q=a.parse_args()
    if not 40/60<=q.hz<=165/60 or not 0<q.target_mv<500:a.error('Check test frequency and amplitude')
    try:ok=screen(read(q.input),q.hz,q.null,q.target_mv)
    except (OSError,ValueError) as e:a.error(str(e))
    sys.exit(0 if ok else 1)
