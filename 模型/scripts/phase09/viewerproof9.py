"""Quantify frame differences alongside repeated renders of each unedited file."""
from paths9 import *
from PIL import Image
def diff(a,b):
    with Image.open(a) as pa,Image.open(b) as pb:
        u,v=[np.asarray(q.convert('RGB'),dtype='i') for q in (pa,pb)]
    assert u.shape==v.shape
    delta=abs(u-v)
    return dict(size=[u.shape[1],u.shape[0]],mean_absolute_channel=float(delta.mean()),
        peak=int(delta.max()),changed_pixels=int((delta>0).any(2).sum()),source=sha(a),current=sha(b))
def main():
    root=TEMP9/'revisions/08_before_preview'
    stage=read(TEMP9/'r09_receipt.json')
    prior=read(root/'r08_receipt.json')
    assert sha(TEMP9/'r09.blend')==stage['sha256'] and sha(root/'r08.blend')==prior['sha256']
    assert prior['geometry']==stage['geometry']
    old,new=[np.load(d/'faces_cover9.npz') for d in [root,TEMP9]]
    assert old.files==new.files and str(old['sha'])==prior['sha256'] and str(new['sha'])==stage['sha256']
    assert all(np.array_equal(old[k],new[k])for k in old.files if k!='sha')
    previous=read(root/'audit_r08.json')
    recent=read(OUT/'audit_r09.json')
    for k in ['old_mesh_changes','original_road_vertices','road_normals','water','closed_decks','registry','changed_transforms','south_gate','hdr','lights','materials','packed','gbays']:
        assert previous[k]==recent[k],k
    tests=read(OUT/'viewer_r09.json');assert tests['initial_to_previous_and_back']
    assert tests['sha256']==stage['sha256']==recent['sha256']
    assert set(recent['new_objects'])-set(previous['new_objects'])=={'P09_Viewer_Canopy','P09_Viewer_Copse'}
    data={}
    for shot in ['pondField','eye_S02','eye_C11side']:
        name=shot+'.png'
        gpu=diff((root if shot=='pondField' else TEMP9/'test_finalRoad')/name,TEMP9/'test_pond09_after'/name)
        assert gpu['peak']<=5 and gpu['mean_absolute_channel']<.01
        cpu={k:diff(TEMP9/('cpu_'+a)/name,TEMP9/('cpu_'+b)/name)for k,a,b in [
            ('old_vs_new','r08','r09'),('repeat_original','r08','r08_repeat'),('repeat_revised','r09','r09_repeat'),('revised_vs_toggle','r09','r09_old')]}
        # Float intersection and accumulation order are not identical across
        # separate processes. Report those differences without hiding outliers.
        assert max(row['mean_absolute_channel']for row in cpu.values())<.01
        data[shot]=dict(gpu=gpu,cpu=cpu)
    shutil.copy2(TEMP9/'test_pond09_after/pondField.png',OUT/'pond_north.png')
    report=dict(sha256=stage['sha256'],previous=prior['sha256'],same_road_data=True,same_terrain=True,
        geometry_archives=stage['geometry'],identical_surface_tables=len(old.files)-2,
        settings=dict(cpu_samples=4,cpu_denoise=False,cpu_seed=924,gpu_samples=[48,40,40],
                      gpu_denoise=True,channel_scale=255,exact_rgb_match=False),
        measurements=data,passed=True)
    save(OUT/'preview_render_test.json',report)
    log('consistent',stage['sha256'],len(old.files)-2,sha(OUT/'pond_north.png'))
if __name__=='__main__':main()
