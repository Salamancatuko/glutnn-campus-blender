"""Verify the Phase 10 solid archive. Optionally unpack one revision in a new directory."""
from paths10 import *
import tarfile
import argparse
IDX='working_copies.json'
def inspect(folder,out=None,tag=None):
    q=js(folder/IDX);p=folder/q['archive']
    require(p,q['sha256'])
    assert p.stat().st_size==q['bytes'] and len(q['stages'])==19
    left=dict(q['files'])
    if out is not None:
        assert tag in q['stages'] and not out.exists()
        out.mkdir(parents=True,exist_ok=False)
    else:assert not tag
    with tarfile.open(p,mode='r|xz',bufsize=1<<20) as arc:
        for item in arc:
            assert item.isfile() and item.name in left
            v=left.pop(item.name)
            assert item.size==v['bytes'] and '..' not in Path(item.name).parts
            src=arc.extractfile(item)
            if out and item.name.startswith(tag+'_'):
                target=(out/item.name).resolve()
                assert target.is_relative_to(out)
                target.parent.mkdir(parents=True,exist_ok=True)
                with target.open('xb')as dst:shutil.copyfileobj(src,dst,1<<20)
                require(target,v['sha256'])
            else:assert hashlib.file_digest(src,'sha256').hexdigest()==v['sha256']
    assert not left
    return q
def install():
    protected()
    q=js(T/IDX)
    assert q['restored'] and len(q['files'])==626
    index=js(A/'checkpoints.json')
    assert [e['tag']for e in index['staging']]==q['stages']
    for item in index['staging']:
        key=Path(item['directory']).name
        assert key==item['tag']+'_'+item['before']
        assert q['files'][key+'/'+item['file']]['sha256']==item['sha256']
        for name,h in item['support'].items():assert q['files'][key+'/'+name]['sha256']==h
        item['directory']=key
    for name,h in [(q['archive'],q['sha256']),(IDX,sha(T/IDX))]:
        dst=A/name;src=T/name;require(src,h)
        if dst.exists(): require(dst,h)
        else:
            stage=dst.with_suffix(dst.suffix+'.writing')
            assert not stage.exists()
            shutil.copy2(src,stage);require(stage,h)
            os.replace(stage,dst);require(dst,h)
    inspect(A)
    index.update(archive=q['archive'],sha256=q['sha256'],restored=q['restored'],verified=stamp(),manifest=IDX,
        paths='directory values are relative member prefixes inside working_copies.tar.xz')
    save(A/'checkpoints.json',index)
    return q
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--install',action='store_true')
    a.add_argument('--out',type=Path)
    a.add_argument('--tag')
    opts=a.parse_args()
    if opts.install:assert not opts.out and not opts.tag
    q=install()if opts.install else inspect(A,opts.out.resolve()if opts.out else None,opts.tag)
    say('Verified',len(q['files']),'backup members',q['original_bytes'],q['bytes'],q['sha256'])
