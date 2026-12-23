"""Phase 10 evidence. Reuse the unmodified P08 frames and original P06 crops where possible.
Optional trial argument. Never overwrite previous milestones or alter the master.
"""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit10 import *
from common import verify_render as vr,final_lighting as fl
D8=O.parent/'phase08'
reuse=['Dorm','DormRight','EastNorth','EastSouth','Tower','Teaching3','Teaching4','Library','Plaza','Lake']
def measured(source,x,y,aim,dz,deg,standing):
    z=height(x,y,standing)
    assert -1.4<z<30.,(x,y,z,standing)
    src='s_'+source[:7]+'/pano_'+source[-1]+'.jpg'
    return dict(collection='Environment',source=src,ref_crop=str(reference/src),ground=z,standing=standing,eye_height=1.62,
                cam_pos=[x,y,z+1.62],target_pos=[*aim,z+1.62+dz],fov_deg=deg)
def views():
    data={k:js(D8/'pano'/k/'pano_diff.json')for k in reuse}
    data['GateStone']=measured('3623718/l',253.344,-241.613,(253.018,-230.871),.093,89.,'SG_Apron_Plaza')
    data['Pavilion']=measured('3623734/l',309.49,-137.31,(310.41,-126.63),.066,90.,'Env_Feimeng_Walkway')
    a=V((373.515,-25.63,0))
    for k,n,az in [('StoneBook','b',18.8),('Bamboo','r',-71.2),('Gable','l',108.8)]:
        d=V((sin(radians(az)),cos(radians(az)),0))
        data[k]=measured('3623712/'+n,a.x,a.y,list((a+13*d).xy),.0,90.,'P10_Book_Round')
    # In the P10 site the two inner cube faces share the southern station. Move to the NE
    # shoulder for the view of the gable: the newly restored bamboo now obscures the corner.
    data['Gable']=measured('3623712/l',375.643,-24.31,(398.625,-35.838),2.561,83.,'P10_Book_Round')
    data['Lake']=measured('3623734/f',309.49,-137.31,(349.491,-140.366),-.608,88.,'Env_Feimeng_Walkway')
    # The left edge of the east pergola and cube are visible together in the 3731 station.
    data['Plaza']['cam_pos']=[253.55,-61.278,6.491]
    data['Plaza']['ground']=4.871
    data['Plaza']['target_pos']=[262.35,-48.345,6.639]
    data['Training']=js(O.parent/'phase065/after/B03/pano_diff.json')
    data['LibraryAir']=js(O.parent/'phase066/after/B02a/pano_diff.json')
    data['Residence']=js(O.parent/'phase065/after/C05_C07/pano_diff.json')
    data['TeachingEast']=js(O.parent/'phase065/after/A07_A08/pano_diff.json')
    data['Training'].update(cam_pos=[229.,-149.,45.4],target_pos=[453.,-120.,12.4],fov_deg=51.)
    return data
def run():
    mode,*wanted=args()
    assert mode in ('trial','release')
    trial=mode=='trial'
    data=views()
    scope=T/'pano_scout' if trial else O/'pano'
    samples=9 if trial else 32
    conf=fl.configure_cycles_optix(scene,samples,(870,870));assert conf['backend']=='OPTIX'
    fl.switch_dusk(False)
    scene.cycles.use_denoising=True;scene.cycles.max_bounces=4 if trial else 6
    scene.cycles.transparent_max_bounces=16;scene.render.use_persistent_data=True
    scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.059 if trial else .024
    scene.cycles.sample_clamp_indirect=4.;scene.render.resolution_percentage=100
    old=js(D8/'originals.json')
    current=sha(B.filepath)
    if not trial:assert current==js(O/'build.json')['sha256']
    for k in wanted or data:
        v=data[k]
        path=Path(v['ref_crop'])
        if not path.exists():
            path=R/Path(str(path).split('GUI')[-1].lstrip('/\\'))
        src=v['source']
        assert old[src]['sha256']==sha(reference/src)
        if v.get('ref_crop_sha256'):assert sha(path)==v['ref_crop_sha256']
        p=scope/k/'pano_diff.png'
        scene.view_settings.exposure={'Library':1.36,'EastSouth':.84,'Tower':.69,'StoneBook':.64,'Gable':.67}.get(k,.51)
        say('P10',k,src,p)
        report=vr.render_pano_comparison(v['collection'],path,v['cam_pos'],v['target_pos'],v['fov_deg'],p,
            panel_width=584 if trial else (1320 if k in ['Training','TeachingEast','LibraryAir','Residence'] else 960),
            samples=samples,hide_others=False,use_scene_lighting=True,use_cycles=True)
        report.update(source=src,reference_sha256=sha(reference/src),ref_crop_sha256=sha(path),sha256=current,
            model=dest.name if not trial else Path(B.filepath).name,png=sha(p),pose='estimated',samples=samples,exposure=scene.view_settings.exposure)
        for item in ['standing','eye_height','ground','box']:
            if item in v:report[item]=v[item]
        save(p.with_suffix('.json'),report)
        say('done',k)
if __name__=='__main__':run()