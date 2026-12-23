"""Stage a verified release, verify it by opening it in a fresh Blender process, then publish.
Do not run the master promotion before checking the state of the live editor.
"""
from paths10 import *
def check(tag,prepare=False):
    protected()
    p=candidate(tag)
    b=js(T/(tag+'_receipt.json'))
    h=b['sha256'];require(p,h)
    assert b['source']==ORI and b['objects']>2661 and b['materials']==79
    rpt=dict(build=b)
    for destfile,key in [('geometry','audit'),('walk','walk'),('drive','drive'),('plants','collisions')]:
        v=js(T/(key+'_'+tag+'.json'))
        assert v['sha256']==h
        rpt[destfile]=v
    a,w,d,t=[rpt[n]for n in ('geometry','walk','drive','plants')]
    assert a['passed'] and all(a['same'].values()) and not a['duplicates']+a['missing']
    assert a['unchanged_roots']==31 and a['packed']==75 and a['preserved_materials']==77
    assert len(a['retained'])==22 and all(a['retained'].values())
    assert w['original']==169 and w['new']==18 and not w['issues']
    assert len(w['results'])==187 and all(not (m['gaps']or m['jumps']or m['low'])for m in w['results'].values())
    assert d['total']==45 and d['samples']==83295 and not (d['gaps'] or d['jumps'] or d['changes_clearance']['hits'])
    assert t['buildings']>=337 and not t['overlaps'] and not t['origin_violations']
    assert t['counts']['gate']==1571 and t['plants']>40000
    if prepare:
        for key,v in rpt.items():save(O/(key+'.json'),v)
    return h
def copy_checked(src,target,h,guard=None):
    assert src.is_file() and target.parent==M and target in [master,dest]
    if target.exists():
        if sha(target)==h:return
        assert guard and sha(target)==guard
    else:assert not guard
    assert shutil.disk_usage(M).free>src.stat().st_size+200*1024**2
    swap=target.with_suffix('.blend.writing')
    assert not swap.exists()
    shutil.copy2(src,swap)
    require(swap,h)
    if guard:require(target,guard)
    else:assert not target.exists()
    os.replace(swap,target)
    require(target,h)
    assert not target.samefile(src)
def evidence(tag,h):
    report=js(T/('audit_'+tag+'.json'))
    assert report['sha256']==h and report['passed'] and report['parity_fingerprint']==js(O/'geometry.json')['parity_fingerprint']
    save(O/('readback_'+tag+'.json'),report)
def main(mode,tag):
    h=check(tag,mode=='stage')
    if mode=='stage':
        require(master)
        copy_checked(candidate(tag),dest,h)
    elif mode=='verify':
        require(dest,h);evidence('delivery',h)
    elif mode=='replace':
        require(master);require(dest,h);evidence('delivery',h)
        for name in ['overview.jpg','index.html','gallery.json','webcheck.json','pano.json']:
            assert (O/name).is_file(),name
        assert js(O/'webcheck.json')['passed'] and js(O/'pano.json')['sha256']==h
        assert js(O/'gallery.json')['sha256']==h and len(js(O/'pano.json')['rows'])==19
        assert all((O/'showcase'/('%02d.png'%i)).exists()for i in range(1,9))
        copy_checked(dest,master,h,ORI)
        save(O/'published.json',dict(promoted=stamp(),source=ORI,sha256=h,bytes=master.stat().st_size,
            rollback=(START/master.name).relative_to(M).as_posix(),independent=dest.name,master=master.name,blend_copies_independent=not dest.samefile(master)))
    elif mode=='finish':
        require(dest,h);require(master,h);evidence('master',h)
        v=js(O/'published.json');assert v['sha256']==h
        v.update(verified=stamp(),reopened=True,parity_fingerprint=js(O/'readback_master.json')['parity_fingerprint'])
        save(O/'published.json',v)
    else:raise ValueError(mode)
    say('Phase 10',mode,h)
if __name__=='__main__':main(*args())
