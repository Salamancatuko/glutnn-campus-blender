"""Stage a verified copy, then atomically promote only from the pinned previous
version. The primary and standalone files are always physically independent."""
from paths9 import *
from backup9 import take
from PIL import Image
PUBLISHED_R08='32e8682eb0f7a915563b06050487d1aa2a7dd3d5b1d4b7b8d84c6d88367f2257'
def previous():
    prior=sha(master)
    if prior==BASE9:return prior
    assert prior==PUBLISHED_R08,'Refuse to replace a different master or a later edit'
    root=TEMP9/'revisions/08_before_preview'
    assert sha(root/'r08.blend')==read(root/'receipt.json')['sha256']==prior
    assert read(OUT/'published.json')['sha256']==prior
    return prior
def manifest():
    take()
    check=read(OUT/'accepted.json');tag=check['stage']
    src=TEMP9/(tag+'.blend');digest=check['sha256']
    assert src.parent==TEMP9 and sha(src)==digest
    for k in ['audit_'+tag,'drive_'+tag,'collisions_'+tag,'network','paths_after','footprints_test']:
        assert read(OUT/(k+'.json'))['sha256']==digest,k
    cover=read(OUT/'ground_clearance.json')
    assert cover['sha256']==digest and len(cover['detail'])==98
    assert cover['min_gap_m']>0 and not cover['summary']['faces_without_contact']
    assert read(OUT/'c14_camera_check.json')['sha256']==digest
    assert read(OUT/'c14_level.json')['lip_after']<.001
    assert read(OUT/'c14_verification.json')['sha256']==digest
    mode=read(OUT/('viewer_'+tag+'.json'))
    assert mode['sha256']==digest and mode['initial_to_previous_and_back']
    proof=read(OUT/'preview_render_test.json')
    assert proof['sha256']==digest and proof['same_road_data'] and proof['same_terrain'] and proof['passed']
    panels=read(OUT/'gallery_qa.json')
    assert not panels['errors'] and not panels['loads_failed'] and panels['pairs']==33 and panels['showcase']==panels['reference']==8
    index=read(S9/'catalog9.json')
    assert len(index['pairs'])==33 and len(index['shows'])==len(index['refs'])==8
    assert len(read(OUT/'images_pairs.json')['shots'])==66
    for entry in read(OUT/'images_pairs.json')['shots']:
        assert sha(OUT/entry['kind']/(entry['view']+'.jpg'))==entry['saved']
    for entry in read(OUT/'images_shows.json'):
        assert sha(OUT/'final'/(entry['view']+'.png'))==entry['source']==entry['saved']
    for entry in read(OUT/'images_refs.json'):
        assert sha(Refs/entry['pano'])==entry['source']
    for name in ['plan.png','network.png','before_after.jpg','showcase.jpg','turns.png']:
        with Image.open(OUT/name)as pic:pic.verify()
    return src,digest
def checked_copy(src,dst,digest):
    assert dst.parent==M and dst in (master,DEST9)
    assert shutil.disk_usage(M).free>src.stat().st_size+8*1024*1024,'Not enough space for the promotion'
    path=dst.with_suffix('.'+digest[:10]+'.preparing')
    if not path.exists():
        with src.open('rb')as a,path.open('xb')as b:
            shutil.copyfileobj(a,b,8*1024*1024)
            b.flush();os.fsync(b.fileno())
    assert sha(path)==digest
    if dst==DEST9:
        if dst.exists():
            assert sha(dst)==previous()==PUBLISHED_R08
            os.replace(path,dst)
        else:
            assert previous()==BASE9
            path.rename(dst)
    else:
        assert sha(DEST9)==digest and previous() in (BASE9,PUBLISHED_R08)
        os.replace(path,master)
    assert sha(dst)==digest
    log('placed',dst.name,sha(dst),shutil.disk_usage(M).free)
def stage():
    src,digest=manifest()
    if DEST9.exists() and sha(DEST9)==digest:return
    orig=previous()
    assert (not DEST9.exists() and orig==BASE9) or (DEST9.exists() and sha(DEST9)==orig==PUBLISHED_R08)
    checked_copy(src,DEST9,digest)
def promote():
    src,digest=manifest()
    assert sha(DEST9)==digest
    delivery=read(OUT/'audit_delivery.json')
    assert delivery['sha256']==digest and delivery['source']==DEST9.name
    assert delivery['clean'] and all(delivery['registry'].values())
    inspection=read(OUT/'viewer_delivery.json')
    assert inspection['sha256']==digest and inspection['initial_to_previous_and_back']
    assert inspection['types']==read(OUT/('viewer_'+read(OUT/'accepted.json')['stage']+'.json'))['types']
    if sha(master)!=digest:
        expected=previous()
        assert sha(master)==expected
        checked_copy(src,master,digest)
    assert sha(master)==sha(DEST9)==digest and not master.samefile(DEST9)
    protected()
    receipt=dict(source=BASE9,previous=ORIG9.name,backup='backups/phase09/00_before_roads/'+master.name,
        promoted=stamp(),sha256=digest,bytes=src.stat().st_size,model=DEST9.name,master=master.name,
        independent_files=True,asset_registry=delivery['registry'],objects=delivery['objects'],
        materials=delivery['materials'],packed=delivery['packed'],phase='09')
    save(OUT/'published.json',receipt)
def confirm():
    protected()
    receipt=read(OUT/'published.json')
    c=read(OUT/'accepted.json')
    p=read(OUT/'audit_master.json')
    traced=read(TEMP9/'paths_master.json')
    primary=read(OUT/'paths_after.json')
    assert sha(master)==sha(DEST9)==c['sha256']==p['sha256']==traced['sha256']==receipt['sha256']
    assert p['source']==traced['source']==master.name
    v=read(OUT/'viewer_master.json')
    assert v['sha256']==p['sha256'] and v['initial_to_previous_and_back']
    assert v['types']==read(OUT/('viewer_'+c['stage']+'.json'))['types']
    assert p['clean']and p['materials']==77 and not p['duplicates']and not p['missing']
    assert traced['paths']==primary['paths']and traced['reports']==primary['reports']and not traced['issues']
    assert all(p['registry'].values())and p['old_mesh_changes']==read(OUT/'audit_delivery.json')['old_mesh_changes']
    receipt.update(reopened=stamp(),original_walks=traced['original']['total'],new_walks=traced['new']['total'],
        walk_samples=c['walk_samples'],drive_samples=c['drive_samples'],route_issues=[],free_bytes=shutil.disk_usage(M).free)
    save(OUT/'published.json',receipt)
    log('master reloaded',p['sha256'],receipt['walk_samples'],receipt['drive_samples'],receipt['free_bytes'])
if __name__=='__main__':{'stage':stage,'promote':promote,'confirm':confirm}[sys.argv[1]]()