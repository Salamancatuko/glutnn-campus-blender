"""Publish after the full Blender readback, native plant checks, and contact audit.
This command will not overwrite a master that has diverged from the archived seed.
"""
from pathlib import Path
from datetime import datetime
import hashlib,json,os,shutil,sys,tempfile
from PIL import Image
S=Path(__file__).resolve().parent
R=S.parents[2];M=R/'模型';D=M/'renders/phase07';docs=R/'開發文檔'
history=M/'backups/phase07'
master=M/'campus_final_master.blend';src=M/'campus_phase07_optimized.blend'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def stamp():return datetime.now().isoformat(timespec='seconds')
def replace_text(p,txt):
    tmp=p.with_name(p.name+'.p07.tmp')
    with tmp.open('x',encoding='utf-8',newline='\n') as f:f.write(txt)
    os.replace(tmp,p)
def dump(p,x):replace_text(p,json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def backup_audit(full=True):
    result=[]
    for manifest in sorted(history.glob('*/checksums.json')):
        entry=read(manifest)
        for q in entry['files']:
            path=manifest.parent/q['file']
            assert path.is_file() and q['size']==path.stat().st_size,path
            if full:assert sha(path)==q['sha256'].lower(),path
        result.append(dict(name=manifest.parent.name,count=len(entry['files']),source=entry['source'],sha256=entry['original'].lower(),date=entry['date']))
    assert len(result)>=8
    dump(D/'backups_verified.json',dict(time=stamp(),backups=result,all_verified=full))
    print(len(result),'backup sets checked',sum(q['count'] for q in result))
def approval():
    digest=sha(src)
    log=read(D/'readback_delivery.json');hits=read(D/'collisions_delivery.json')
    assert log['sha256']==hits['sha256']==digest
    assert log['clean'] and not log['missing'] and not log['duplicate_materials'] and all(log['asset_equivalence'].values())
    assert not hits['overlaps'] and not hits['origin_violations'] and hits['counts']['gate']==1571
    assert all(not k['open_edges'] for k in log['water'].values())
    qa=read(D/'contacts.json');grade=read(D/'grade_report.json')
    assert qa['changed_locked']==0 and qa['peak_after']<0 and grade['protrusions']==0 and grade['road_surface_max_grade']<.15
    assert sha(docs/'footprints.json')==grade['original_footprints_sha256']
    assert sha(R/'素材/references/terrain_dem.json')==grade['source_dem_sha256']
    return digest
def publish():
    digest=approval()
    fixed=history/'06_before_master'
    old=read(fixed/'checksums.json')['original'].lower()
    assert sha(fixed/master.name)==old==sha(M/'campus_phase0661_pond_fixed.blend')
    if (D/'bridge_delta.json').is_file() and read(D/'readback_delivery.json').get('verified_mesh_edits'):
        archive=history/'08_before_bridge'
        prev=read(archive/'checksums.json')['original'].lower()
        assert prev==sha(archive/src.name)==read(D/'bridge_delta.json')['previous']
        assert read(D/'readback_delivery.json')['verified_mesh_edits']==read(D/'bridge_delta.json')
        if sha(master)==prev:old=prev
    if read(D/'readback_delivery.json').get('verified_perimeter'):
        archive=history/'09_before_perimeter'
        prev=read(archive/'checksums.json')['original'].lower()
        assert prev==sha(archive/src.name)==read(D/'perimeter_patch.json')['source']
        assert read(D/'readback_delivery.json')['verified_perimeter']==read(D/'perimeter_patch.json')
        if sha(master)==prev:old=prev
    assert sha(master) in (old,digest),'Unpublished changes in the master. Preserving the separate optimized output.'
    if sha(master)!=digest:
        # A same-volume replacement keeps the previous file intact on a failed copy or lock.
        temp=master.with_name('campus_phase07_verified_copy.tmp')
        with src.open('rb') as input_file,temp.open('xb') as output_file:
            shutil.copyfileobj(input_file,output_file,4*1024*1024);output_file.flush();os.fsync(output_file.fileno())
        assert sha(temp)==digest
        assert sha(master)==old
        os.replace(temp,master)
    assert sha(master)==sha(src)==digest
    spec=read(D/'footprints_phase07.json')
    spec['phase07']['grade_model']='模型/renders/phase07/terrain_delivery.npz'
    spec['phase07']['blend_sha256']=digest
    dump(docs/'footprints_phase07.json',spec);dump(D/'footprints_phase07.json',spec)
    dump(D/'published.json',dict(time=stamp(),source=src.name,master=master.name,sha256=digest,old=old))
    print('Published',master,digest)
if __name__=='__main__':
    for op in sys.argv[1:]:
        if op=='backups':backup_audit()
        elif op=='publish':publish()
        elif op=='verify':print(approval())
        else:raise ValueError(op)
