"""Retrieve deidentified, open PhysioNet BIDMC PPG + monitor recordings into supplied cache."""
from pathlib import Path
import concurrent.futures as cf,hashlib,sys,subprocess
BASE="https://physionet.org/files/bidmc/1.0.0/"
def fetch(paths):
    name,sha=paths
    out=cache/Path(name).name
    if out.is_file() and digest(out)==sha:return
    tmp=out.with_suffix('.part')
    subprocess.run(['curl','-sSLf','--max-time','250','--retry','3','--compressed',BASE+name,'-o',str(tmp)],check=True)
    if digest(tmp)!=sha: raise ValueError(name)
    tmp.replace(out)
    print('Verified',name,flush=True)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if __name__=='__main__':
    cache=Path(sys.argv[1]);cache.mkdir(exist_ok=True,parents=True)
    m=cache/'SHA256SUMS.txt'
    subprocess.run(['curl','-sSfL',BASE+'SHA256SUMS.txt','-o',str(m)],check=True)
    inputs=[]
    for line in m.read_text().splitlines():
        sha,name=line.split(None,1)
        name=name.lstrip('*')
        if name.startswith('bidmc_csv/') and name.endswith(('_Signals.csv','_Numerics.csv')):inputs.append((name,sha))
    assert len(inputs)==106,len(inputs)
    with cf.ThreadPoolExecutor(3) as pool:list(pool.map(fetch,sorted(inputs)))
