"""Create a portable archive of the EarPulse project without private data or temp files."""
import re,hashlib,subprocess,sys,zipfile,os,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def sha(data):return hashlib.sha256(data).hexdigest()
def include():
    folders=('bench','design','docs','firmware','hardware','mechanical','output','reader','simulation','tests','tools','validation')
    for name in ('README.md','.gitignore','EarPulse.html','requirements.txt'):yield root/name
    for name in folders:
        for p in sorted((root/name).rglob('*')):
            if not p.is_file() or p.is_symlink():continue
            if any(d.startswith('.') or d.startswith('~') or d.endswith('-backups') or d=='__pycache__' for d in p.relative_to(root).parts):continue
            if p.suffix in ('.kicad_prl','.kicad_lock','.lck','.pyc','.DS_Store','.tmp','.log'):continue
            if p.suffix=='.bin' and not (p.parent==root/'validation/fixture' and p.name.startswith('synthetic_')):continue
            assert p.suffix.lower() not in ('.pem','.keystore','.key','.p12','.jks'),p
            if p.name.startswith('bidmc_') and p.name.endswith(('_Signals.csv','_Numerics.csv')):continue
            yield p
def build():
    assert __debug__
    log=subprocess.check_output([sys.executable,str(root/'tests/project.py')],cwd=root)
    (root/'validation/release.txt').write_bytes(log)
    package=root/'EarPulse-A1.zip'
    prefix='EarPulse-A1/'
    manifest={}
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        path=Path(tmp)/package.name
        with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
            for p in include():
                n=p.relative_to(root).as_posix()
                assert n not in manifest
                b=p.read_bytes()
                assert not re.search(rb'/(?:Users|home)/[^/\s]+/|/(?:private/)?tmp/(?:earpulse|ppgdesign)\.\w+',b),n
                if b'\x00' not in b:assert not re.search(rb'-----BEGIN [A-Z ]*PRIVATE KEY-{5}',b)
                manifest[n]=sha(b)
                z.write(p,prefix+n)
            lines=''.join(f'{manifest[k]}  {k}\n' for k in sorted(manifest))
            z.writestr(prefix+'SHA256SUMS.txt',lines)
        with zipfile.ZipFile(path) as z:
            assert z.testzip() is None
            assert len(z.namelist())==len(manifest)+1
            for k,v in manifest.items():assert sha(z.read(prefix+k))==v
        os.replace(path,package)
    print('Archive verified with',len(manifest),'project files and internal SHA256SUMS.txt')
    print(package.name,package.stat().st_size,'bytes',sha(package.read_bytes()))
if __name__=='__main__':build()
