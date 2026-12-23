"""Eye-height views (1.62 m above the actual walking surface). No edits are saved."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene8 import *
from mathutils import Vector
walk=[ter,*read(Q/'surface_lifts.json'),'P07_Bays','P07_Connections','SG_Apron_Plaza','Env_Track_And_Pitch']
def stand():
    # Use top-of-finish elevations and omit objects above head height.
    ks=[*walk,'Env_Pad_Stairs','Env_Huizhi_Garden','P07_D04_Threshold','P07_Terrace_Links','Env_Sports_Courts']
    ks.extend(o.name for o in B.objects if o.name.startswith(('P08_Floor_','P08_Stair_')))
    return [(k,BVHTree.FromPolygons(world(get(k)).tolist(),triangles(get(k)).tolist(),all_triangles=True)) for k in ks]
def surface_height(ground,x,y):
    hits=[]
    for k,t in ground:
        q=t.ray_cast((x,y,170),(0,0,-1))[0]
        if q is not None:hits.append((q.z,k))
    h0=next(z for z,k in hits if k==ter)
    return max((z,k) for z,k in hits if z<h0+1.5)
def views():
    # Name, eye XY, aim XY, aim offset from eye and horizontal field of view.
    data={}
    def add(k,x,y,u,v,a=0,degs=81):data[k]=[x,y,u,v,a,degs]
    add('B01',241,-240,236,-230,.4,86);add('Gate_in',266,-242,264,-219,0,74)
    add('A01',96,0,67,-16,2.1);add('A02',31,-88,36,-74,1.2)
    for k in ['A03','A04','A05','A06','A07','A08']:
        q=build[k];x=q['x'];y=q['y'];add(k,x+(8 if k!='A04' else 12),y-23.5,x,y-10,1.08,86)
    add('B02a',146,6,155,-6,1.6,89);add('B02b',147,-92,151,-72,1.6,80)
    add('Arch',202,-52,181,-48,2,81);add('B03',379,-94,408,-93,2.3)
    add('B04',488,-112,508,-110,2.1,87);add('ArcN',485,-111.65,487,-89,3,85);add('ArcS',485,-111.65,480,-140,3,82)
    add('C01',-226,-119,-227,-99,1.2);add('C01side',-182,-55,-198,-62,1.9)
    add('C02',-229,-196.7,-229,-180,4.4);add('C03',-324,-220.7,-321,-200,6.1)
    add('C04',-284,-150,-313,-150,2);add('C04b',-293,-106,-319,-106,1.6)
    add('C05',-285,-25,-310,-26,2);add('C07',-316,38,-316,57,2)
    add('C09',72,32.8,66,48,3.6,88)
    add('C10',44,75,44,100,4);add('C11',61,115,61,134,3.8)
    add('C12',-254,155.5,-254,174,5.2);add('C13',-176,157,-176,173,3);add('C14',-91,155,-91,165,3.6)
    add('C15',-131,98.4,-131,112,2.6);add('D01',-130,34,-130,52,2.2)
    add('D02',-151,-85,-170,-85,1.3);add('D03',-120,-15,-108,5,.8);add('D04',-111,-177,-111,-194,-2)
    add('D04south',-111,-213,-111,-199,1.9)
    add('Court',-201,54,-198,71,1);add('CourtW',-248,78,-248,92,2.9)
    add('Plaza',250.5,-66,250.5,-49,1,82);add('Square',251,-29,250.5,-76,-.6,78)
    add('Book',250.5,-10,251,4,0);add('Lake',314,-138,338,-153,-.4);add('Pavilion',316,-136,304,-129,.5)
    add('Pond',181,25.7,180,47,2);add('Hill',143,58,126,58,3.9)
    add('LibraryWest',84.3,-42,84.3,-14,5.2,74);add('Landing',84.3,-11,84.3,-44,-8,75)
    add('Qizhi',28,-52.5,28,-32,5);add('CanteenStair',-185,-16,-185,5,4)
    add('EastRise',475,-112,504,-112,4.4);add('Training',536,-158.3,536,-137,5)
    add('SouthAxis',253,-214,250,-158,2);add('WestGate',-281,-182,-282,-122,3);add('EastGate',447,-195,440,-157,2)
    add('EastDorm',-299,37,-343,37,.6);add('Loop',-63,-91,-69,-3,1)
    return data
def run():
    tag,w,samp,*keys=args();w=int(w);samp=int(samp)
    dest=D/tag;dest.mkdir(exist_ok=True,parents=True)
    from traverse8 import tops, floor
    ground=tops();inp=logsrc();specs=views()
    specs.update(read(S/'viewpoints.json'))
    if 'cpu' in keys:
        keys.remove('cpu');scene.render.engine='CYCLES';scene.cycles.device='CPU'
    else:
        device=fl.configure_cycles_optix(scene,samp,(w,round(w*.625)))
        assert device['backend']=='OPTIX'
    scene.render.resolution_x=w;scene.render.resolution_y=round(w*.625);scene.render.resolution_percentage=100
    scene.cycles.max_bounces=4;scene.cycles.diffuse_bounces=2;scene.cycles.transparent_max_bounces=14
    scene.cycles.glossy_bounces=3;scene.cycles.transmission_bounces=5
    scene.cycles.samples=samp;scene.cycles.use_denoising=True;scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.03
    scene.cycles.sample_clamp_indirect=4
    scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB';scene.render.film_transparent=False
    scene.render.use_persistent_data=True
    fl.switch_dusk(False);scene.view_settings.exposure=.25
    cam=B.objects.new('P08 review',B.cameras.new('P08 review'))
    scene.collection.objects.link(cam);scene.camera=cam;cam.data.clip_end=6000.;cam.data.clip_start=.06
    cam.data.sensor_fit='HORIZONTAL'
    for k in (keys or specs):
        x,y,u,v,aim,fov=specs[k]
        level,standon=surface_height(ground,x,y)
        if k in ('SouthDoor','Over','C01turn','B04port','B03port','B04down','B03down','C07side','B03side','WestDoor','WestStart','LibRun','A05door','A08door','C02top','C03look','C11main','C10main','C10rear','C15side','D01top','C12main','C10walk','C13walk','NorthTop'):
            level,standon=floor(ground,x,y)
        if k=='LibGate':level,standon=floor(ground,x,y,4.0)
        eye=level+1.62
        p=dest/(k+'.png');m=p.with_suffix('.json')
        record=dict(key=k,cam=[x,y,eye],aim=[u,v,eye+aim],stand=standon,z=level,hfov=fov,w=w,samples=samp,**inp)
        if p.exists() and m.exists() and read(m)==dict(**record,png=sha(p)):continue
        cam.location=record['cam'];cam.data.angle=math.radians(fov)
        cam.rotation_euler=(V(record['aim'])-cam.location).to_track_quat('-Z','Y').to_euler()
        C.view_layer.update();scene.render.filepath=str(p)
        log(k,standon,round(eye,3))
        bpy.ops.render.render(write_still=True)
        save(m,dict(**record,png=sha(p)))
if __name__=='__main__':run()