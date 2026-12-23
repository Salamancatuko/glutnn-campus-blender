"""Rerender the actual reference crops in the existing P06.5 and P06.6 camera setups."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *
from common import verify_render as vr
scene.render.engine='CYCLES';scene.cycles.device='CPU'
scene.cycles.use_denoising=True;scene.cycles.denoiser='OPENIMAGEDENOISE'
scene.cycles.max_bounces=3;scene.cycles.diffuse_bounces=1
scene.cycles.transparent_max_bounces=11;scene.cycles.sample_clamp_indirect=4.
scene.render.use_persistent_data=False
opts=sys.argv[sys.argv.index('--')+1:]
if 'gpu' in opts:
    from common import final_lighting as fl
    fl.configure_cycles_optix(scene,24,(860,484))
    scene.cycles.max_bounces=6;scene.cycles.transparent_max_bounces=16
    opts.remove('gpu')
cases=['C01','C05_C07','C15','D01','D02','D03','D04','C09','A01','B02a']
for key in (opts or cases):
    base=next(p for z in ['phase066','phase065'] if (p:=D.parent/z/'after'/key/'pano_diff.json').exists())
    data=read(base)
    path=D/'pano'/key/'pano_diff.png'
    path.parent.mkdir(parents=True,exist_ok=True)
    scene.view_settings.exposure=.27
    q=vr.render_pano_comparison(data['collection'],data['ref_crop'],data['cam_pos'],data['target_pos'],data['fov_deg'],
        path,panel_width=776,samples=20,hide_others=False,use_scene_lighting=True,use_cycles=True)
    q.update(previous=base.as_posix(),source=data.get('source',Path(data['ref_crop']).name),sha256=sha(B.filepath))
    save(path.with_suffix('.json'),q)
    log('pano',key)
