from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit8 import *

from common import verify_render as vr
from traverse8 import tops,floor
from walk8 import surface_height
# Eye coordinates, target XY, target elevation relative to eye, horizontal field.
# Position and aim are landmark estimates. These are not surveyed camera poses.
cases={
 'Gate':(244.4,-237.6,236.35,-231.4,2.55,53,'B01'),
 'Library':(146,6,158,-5,3.3,78,'B02a'),
 'Dorm':(70.1,36.3,64.5,47.8,3.45,77,'C09'),
 'EastNorth':(485,-111.65,486.2,-89.35,3.8,75,'B04_N'),
 'EastSouth':(485,-111.65,482.01,-141,4.65,75,'B04_S'),
 'Tower':(387.65,-94.85,406.82,-88.6,7.85,86,'B03_tower'),
 'Teaching3':(123.62,-188.3,114.4,-177,2.54,82,'A05'),
 'Teaching4':(125.2,-140.82,116.4,-130,2.73,78,'A06'),
 'Court':(-200.62,39.92,-195,39.81,-.3,87,'3623727/b'),
 'Plaza':(253.1,-63.5,260.3,-49,.53,90,'3623731/b'),
 'Lake':(314,-138,338,-153,-.4,88,'3623734/f'),
 'Garden':(250.5,-29,250.5,-5,.56,87,'3623712/f'),
 'GatePlaza':(244.4,-237.6,226,-237.31,.05,90,'3623718/b'),
 'DormRight':(61.55,38.05,73,44.56,2.45,87,'3623715/b')}
def source(k):
    if '/' in k:
        s,f=k.split('/')
        src=f's_{s}/pano_{f}.jpg'
        return 'Environment',Refs/src,src
    tag='phase066' if k in ['B01','B04_N','B04_S'] else 'phase065'
    d=read(Q.parent/tag/'after'/k/'pano_diff.json')
    return d['collection'],D.parent/Path(d['ref_crop']).relative_to(D.parent),d['source']
def run():
    params=args();g=tops()
    conf=fl.configure_cycles_optix(scene,24,(810,810))
    assert conf['backend']=='OPTIX'
    fl.switch_dusk(False)
    scene.cycles.use_denoising=True;scene.cycles.max_bounces=6
    scene.cycles.transparent_max_bounces=16;scene.render.use_persistent_data=True
    scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.026
    scene.cycles.sample_clamp_indirect=4.;scene.view_settings.exposure=.25
    reg=read(D/'originals.json');inp=logsrc()
    for k in params or cases:
        x,y,u,v,a,fov,label=cases[k]
        col,path,src=source(label)
        assert sha(Refs/src)==reg[src]['sha256']
        z,on=surface_height(g,x,y)
        p=D/'pano'/k/'pano_diff.png'
        log(k,src,on,round(z,3))
        q=vr.render_pano_comparison(col,path,[x,y,z+1.62],[u,v,z+1.62+a],fov,p,
          panel_width=810,samples=24,hide_others=False,use_scene_lighting=True,use_cycles=True)
        q.update(source=src,reference_sha256=sha(Refs/src),ref_crop_sha256=sha(path),ground=z,standing=on,
                 eye_height=1.62,sha256=inp['sha256'],model=inp['source'],png=sha(p),pose='estimated')
        save(p.with_suffix('.json'),q)
if __name__=='__main__':run()