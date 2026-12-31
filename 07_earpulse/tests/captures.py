"""Construct example captures with a controlled waveform. These are synthetic fixtures."""
import sys,contextlib,io
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
from check_capture import read,screen,FS
out=root/'validation/fixture';out.mkdir(exist_ok=True,parents=True)
def sp(which):
    a=np.loadtxt(root/'validation/analog'/(which+'.csv'),skiprows=1,delimiter=',')
    return np.array([np.interp(3+(np.arange(30*FS)/FS)%5,a[:,0],v) for v in a.T[1:3]]).T
ref=sp('Flicker')
rng=np.random.default_rng(91)
for case,signal,expect,null in [('tone',sp('Nominal'),True,False),('null',ref,True,True),('local_motion',sp('Motion'),False,True)]:
    array=np.c_[signal,ref]+rng.normal(0,.0006,(960,4))
    path=out/('synthetic_'+case+'.bin')
    np.rint(array*4096/2.4).astype('<i2').tofile(path)
    with io.StringIO() as log:
        with contextlib.redirect_stdout(log):result=screen(read(path),null=null)
        path.with_suffix('.txt').write_text('Synthetic SPICE replay, repeated and noise added. Expected '+('pass' if expect else 'failure')+'.\n'+log.getvalue())
    assert result==expect,(case,result)
    print('Verified',case,'expected','pass' if expect else 'rejection')
