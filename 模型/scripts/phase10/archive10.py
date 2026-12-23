"""Read or extract the lossless working snapshots with no changes to existing files.
Pure Python 3.11+. Full verification hashes both the archive and each decoded member."""
import sys,os,hashlib,json,tarfile,shutil,datetime
from pathlib import Path
M=Path(__file__).resolve().parents[2];D=M/'backups/storage'
def digest(f):
    return hashlib.file_digest(f,'sha256').hexdigest()
def run(target=None,match=None):
    if match and not target:raise ValueError('Choose --out as well')
    if target:
        # Extract only to a new directory, never into the project.
        target=Path(target).resolve()
        if target.is_relative_to(M.parent.resolve()):raise ValueError('Choose a new folder outside GUI.')
        target.mkdir(exist_ok=False,parents=True)
    records=[];dirs=set()
    for key,count in [('auto_saves',11),('early_work',20),('p07_p08_steps',14)]:
        meta=json.loads((D/(key+'.json')).read_text(encoding='utf8'))
        pack=D/(key+'.tar.xz')
        check(meta['archive']==pack.name and meta['bytes']==pack.stat().st_size and len(meta['files'])==count,pack)
        with pack.open('rb') as f:check(digest(f)==meta['sha256'],pack)
        members=set()
        with tarfile.open(pack,mode='r:xz') as tar:
            for m in tar:
                k=m.name
                check(m.isfile() and k in meta['files'] and k not in dirs,(pack,k))
                check('..' not in Path(k).parts and not Path(k).drive and not Path(k).is_absolute(),k)
                info=meta['files'][k]
                check(info['bytes']==m.size,k)
                with tar.extractfile(m) as r:
                    if target and (not match or k==match):
                        dst=(target/k).resolve()
                        check(dst.is_relative_to(target),k)
                        dst.parent.mkdir(exist_ok=True,parents=True)
                        with dst.open('xb') as w:shutil.copyfileobj(r,w)
                        with dst.open('rb') as f:h=digest(f)
                        os.utime(dst,ns=(info['mtime'],info['mtime']))
                    else:h=digest(r)
                check(h==info['sha256'],k);dirs.add(k);members.add(k)
        check(members==set(meta['files']),key)
        records.append(dict(archive=pack.name,count=len(members),sha256=meta['sha256'],original=meta['original_bytes'],packed=meta['bytes']))
        print('Verified',pack.name,len(members),flush=True)
    if match:check(match in dirs,match)
    return dict(archives=records,files=len(dirs),recovered_bytes=sum(z['original']-z['packed']for z in records))
def check(ok,reason):
    if not ok:raise ValueError(str(reason))
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path);p.add_argument('--member')
    a=p.parse_args()
    print(json.dumps(run(a.out,a.member),indent=2))