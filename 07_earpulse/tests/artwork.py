"""Corrupt copies in a temporary directory to exercise the artwork connectivity check."""
from pathlib import Path
import sys,re,tempfile,shutil
project=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(project/'tools'))
import cam
def attempt(name,fault):
    with tempfile.TemporaryDirectory() as temp:
        cam.root=Path(temp)
        d=cam.root/'hardware/review'/name
        shutil.copytree(project/'hardware/review'/name,d)
        target=cam.root/'hardware'/name/'expected.json'
        target.parent.mkdir(exist_ok=True)
        shutil.copyfile(project/'hardware'/name/'expected.json',target)
        f=d/(name+'-F_Cu.gbr')
        src=f.read_text()
        if fault=='open':
            # Remove one complete long vertical stroke from the antenna.
            pat=r'X(\d+)Y(-?\d+)D02\*\nX\1Y(-?\d+)D01\*\n'
            segment=next(m[0] for m in re.finditer(pat,src) if abs(int(m[2])-int(m[3]))>5e6)
            src=src.replace(segment,'',1)
        elif fault=='short':
            # Add a real copper bridge between the LIGHT and PPG pads.
            a=next(re.finditer(r'%ADD(\d+)C,0\.160000\*%',src))[1]
            p=[re.search(r'%TO.P,J1,'+str(i)+r',.*\n%TO.N,.*\n(X\d+Y-?\d+)D03',src)[1] for i in [2,3]]
            src=src.replace('M02*',f'D{a}*\n{p[0]}D02*\n{p[1]}D01*\nM02*')
        f.write_text(src)
        try:cam.check(name)
        except AssertionError as error:
            assert 'split or short' in str(error),error
            print(name,'correctly rejected intentional',fault)
        else:raise RuntimeError('Bad artwork accepted')
if __name__=='__main__':
    attempt('Loop','open');attempt('Eye','short')
