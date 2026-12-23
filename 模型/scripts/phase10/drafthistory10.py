"""Lossless backup of numbered work files and matching geometry sources. Archive only.
A clean extraction with the standard Windows tar must pass all digest checks before release.
"""
from paths10 import *
import lzma,subprocess,tarfile,time
def run():
    source=T/'revisions'
    r=js(A/'checkpoints.json');stages=r['staging']
    meta={}
    for e in stages:
        d=Path(e['directory']);assert d.parent==source
        group=dict(e['support']);group[e['file']]=e['sha256'];group['snapshot.json']=sha(d/'snapshot.json')
        assert {g.relative_to(d).as_posix() for g in d.rglob('*') if g.is_file()}==set(group)
        for k,h in group.items():
            p=d/k
            require(p,h)
            meta[p.relative_to(source).as_posix()]=dict(sha256=h,bytes=p.stat().st_size)
    out=T/'working_copies.tar.xz';ex=T/'extracted_phase10'
    assert not out.exists() and not ex.exists()
    opts=dict(id=lzma.FILTER_LZMA2,dict_size=384<<20,mode=lzma.MODE_FAST,nice_len=96,mf=lzma.MF_HC4,depth=6)
    start=time.monotonic()
    with lzma.open(out,'xb',filters=[opts]) as writer,tarfile.open(fileobj=writer,mode='w|',bufsize=2**20,format=tarfile.PAX_FORMAT) as arc:
        for name in sorted(meta):
            if name.endswith('.blend'):say(name,out.stat().st_size,round(time.monotonic()-start,1))
            arc.add(source/name,arcname=name,recursive=False)
    ex.mkdir()
    subprocess.run(['tar.exe','-xkf',str(out),'-C',str(ex)],check=True)
    assert {p.relative_to(ex).as_posix()for p in ex.rglob('*')if p.is_file()}==set(meta)
    for name,v in meta.items():
        require(ex/name,v['sha256']);assert (ex/name).stat().st_size==v['bytes']
    save(T/'working_copies.json',dict(archive=out.name,bytes=out.stat().st_size,sha256=sha(out),restored=stamp(),stages=[v['tag']for v in stages],
        original_bytes=sum(v['bytes']for v in meta.values()),files=meta,method='Windows tar.exe -xkf and SHA-256 comparison of every restored member'))
    say(out.name,out.stat().st_size,len(meta),'entries restored')
if __name__=='__main__':run()