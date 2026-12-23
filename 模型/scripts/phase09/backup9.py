"""Create once and verify byte-identical pre-change backup and evidence.
The original stage 8 and all earlier render/dataset folders are read only."""
from paths9 import *
def take():
    d=ARCH/'00_before_roads'
    if (d/'receipt.json').exists():
        protected()
        for name,digest in read(d/'receipt.json')['sha256'].items():assert sha(d/name)==digest
        return
    assert sha(master)==sha(ORIG9)==BASE9
    d.mkdir(exist_ok=True,parents=True)
    records={}
    for p in [master,W/'08_行人視角巡查.md',W/'refine_log.md',W/'errata_720yun.md',W/'footprints_phase07.json',Q/'profiles.json',Q/'site.json',Q/'traffic.json',PRE/'route_final.json']:
        dst=d/p.name
        if not dst.exists():shutil.copy2(p,dst)
        assert sha(dst)==sha(p);records[p.name]=sha(dst)
    assert sha(master)==records[master.name]==BASE9
    save(d/'receipt.json',dict(created=stamp(),sha256=records,source=master.name,duplicate=ORIG9.name))
    log(d,records[master.name],shutil.disk_usage(M).free)
def archive(tag,fn):
    """A distinct full local snapshot for each broad pass during staging."""
    root=TEMP9/'revisions'/tag;root.mkdir(parents=True,exist_ok=True)
    dst=root/fn.name
    assert not dst.exists()
    shutil.copy2(fn,dst);assert sha(dst)==sha(fn)
    for k in S9.glob('*.py'):shutil.copy2(k,root/k.name)
    for k in OUT.glob('*.json'):shutil.copy2(k,root/k.name)
    save(root/'receipt.json',dict(created=stamp(),name=fn.name,sha256=sha(dst)))
    log('snapshot',dst,sha(dst))
if __name__=='__main__':
    if len(sys.argv)>1:archive(sys.argv[1],TEMP9/(sys.argv[2]+'.blend'))
    else:take()