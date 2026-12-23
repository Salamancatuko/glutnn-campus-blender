"""Inspect the two flat bridge-roof finishes. Does not save the scene."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *
from common import verify_render as vr,final_lighting as fl
def caps():
    o=get('B02a_Library');m=o.data
    polys=[f for f in m.polygons if m.materials[f.material_index].name=='MAT_Roof_FlatGray' and abs(f.center.x)>23 and f.center.y<-17. and f.area>130. and abs(f.center.z-11.48)<.0001]
    assert len(polys)==2
    v=sorted(set(i for p in polys for i in p.vertices))
    assert len(v)==8
    for i in v:m.vertices[i].co.z+=.055
    m.update();C.view_layer.update()
    return v
if __name__=='__main__':
    tag=sys.argv[-1]
    if 'lift' in tag:log('cap',caps())
    if 'gpu' in tag:fl.configure_cycles_optix(scene,16,(800,480))
    else:scene.render.engine='CYCLES';scene.cycles.device='CPU'
    scene.cycles.max_bounces=4;scene.cycles.transparent_max_bounces=12
    scene.cycles.use_denoising=True;scene.render.use_persistent_data=False
    scene.view_settings.exposure=.27
    g=C.evaluated_depsgraph_get()
    for x,y in [(183.,-49.),(185.,-43.),(182.,-54.)]:
        q=scene.ray_cast(g,V((x,y,50)),V((0,0,-1)))
        log('ray',q[1],q[4].name,q[3])
    d=read(D/'pano/B02a/pano_diff.json')
    vr.render_pano_comparison(d['collection'],d['ref_crop'],d['cam_pos'],d['target_pos'],d['fov_deg'],D/('bridge_'+tag+'.png'),panel_width=660,samples=8,use_cycles=True,hide_others=False,use_scene_lighting=True)
