"""Non-destructive Cycles field inspections and the eight existing showcase views."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths9 import OUT,TEMP9
from stage import *
D=OUT
from common import final_lighting as fl
args=sys.argv[sys.argv.index('--')+1:]
tag,mode,engine,samples,width,*views=args
samples=int(samples);width=int(width)
dest=(TEMP9 if tag.startswith("test") else D)/tag;dest.mkdir(parents=True,exist_ok=True)
if engine=='gpu':
    conf=fl.configure_cycles_optix(scene,samples,(width,round(width*9/16)))
    assert conf['backend']=='OPTIX'
else:
    scene.render.engine='CYCLES';scene.cycles.device='CPU'
    scene.render.resolution_x=width;scene.render.resolution_y=round(width*9/16)
scene.render.resolution_percentage=100
scene.cycles.samples=samples
scene.cycles.max_bounces=6 if samples>=32 else 3
scene.cycles.transparent_max_bounces=16 if samples>=32 else 10
scene.cycles.diffuse_bounces=2 if samples>=32 else 1
if samples>=32:
    scene.cycles.glossy_bounces=4;scene.cycles.transmission_bounces=6
scene.cycles.sample_clamp_indirect=4.0
scene.cycles.use_denoising=True
scene.cycles.use_adaptive_sampling=True;scene.cycles.adaptive_threshold=.020 if samples>=32 else .064
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGB'
scene.render.film_transparent=False
scene.render.use_persistent_data=True
if engine!='gpu':
    scene.cycles.denoiser='OPENIMAGEDENOISE'
    if hasattr(scene.cycles,'denoising_use_gpu'):scene.cycles.denoising_use_gpu=False
if mode=='civil':
    # Hide old positions temporarily before landscape registration. Never save this state.
    for name in ['Env_Props_HillForest','Env_Props_PalmsShrubs','Env_Props_StreetTrees','Env_Props_Furniture','P06_Native_planting']:
        B.collections[name].hide_render=True
viewspec={
 'stadium':((-12.,-264.,133.),(-121.,-68.,4.),33.),
 'stand':((-61.,-55.,24.),(-113.,8.,5.4),39.),
 'courts':((-127.,-26.,106.),(-232.,79.,10.),37.),
 'hoops':((-228.,31.,11.35),(-205.,54.,11.),27.),
 'tennis':((119.,160.,110.),(26.,223.,25.),40.),
 'gym':((-159.,-3.,15.),(-130.,48.,15.),30.),
 'steps':((101.,-75.,15.),(84.,-27.,9.9),36.),
 'steps_top':((24.,-88.,82.),(70.,-25.,5.),36.),
 'library':((190.,50.,22.),(152.,-7.,12.),26.),
 'pond':((220.,92.,22.),(172.,51.,14.2),32.),
 'pond_west':((145.,33.,17.),(178.,59.,11.5),37.),
 'lake':((401.,-227.,39.),(328.,-152.,.1),32.),
 'pavilion':((343.,-180.,9.),(305.,-130.,2.),46.),
 'edge':((306.,-183.,1.3),(344.,-143.,.7),28.),
 'axis':((259.,-188.,45.),(250.,-42.,4.2),40.),
 'grove':((227.,-82.,8.6),(251.,-47.,6.6),27.),
 'dorm':((149.,-9.,116.),(57.,108.,18.),35.),
 'west':((-460.,-181.,130.),(-285.,-8.,5.),31.),
 'weststreet':((-274.,-126.,8.75),(-277.,18.,8.6),29.),
 'gate':((214.,-303.,18.),(251.,-232.,4.7),32.),
 'north':((-407.,270.,129.),(-196.,94.,10.1),38.),
 'east':((572.,-214.,97.),(464.,-116.,7.2),30.),
 'underpass':((483.5,-113.,8.),(484.,-89.,11.),28.),
 'campus':((357.,-686.,468.),(30.,3.,3.),25.),
 'hill':((-250.,-234.,249.),(-29.,102.,10.),28.),
 'library_air':((157.,-182.,148.),(148.,-10.,6.),33.),
 'south':((243.,-336.,91.),(254.,-193.,2.5),36.),
 'canteen':((-125.,-50.,35.),(-204.,-9.,7.),44.),
 'entrance':((-88.,-78.,52.),(-112.,-197.,0.),39.)}
if (D/'cameras.json').exists():viewspec.update(read(D/'cameras.json'))
save(D/'viewspec.json',viewspec)
if mode!='final':
    cam=bpy.data.objects.new('ReviewCam',bpy.data.cameras.new('ReviewCam'))
    scene.collection.objects.link(cam);cam.data.clip_end=5000.;cam.data.clip_start=.1
if not views and mode=='final':views=[str(i) for i in range(1,9)]
for name in views:
    if mode=='final':
        j=int(name);key=fl.SHOWCASE_SPECS[{7:0,8:2}.get(j,j-1)][0]
        cam=B.objects[key];dusk=j>=7;name='%02d'%j
    else:
        key=name.removesuffix('_dusk')
        pos,target,mm=viewspec[key]
        cam.data.lens=mm
        cam.location=pos;cam.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler()
        dusk=name.endswith('_dusk')
    fl.switch_dusk(dusk)
    scene.camera=cam
    C.view_layer.update()
    scene.render.filepath=str(dest/(name+'.png'))
    log('render',tag,name,key,scene.cycles.device,samples,width,scene.view_settings.exposure)
    bpy.ops.render.render(write_still=True)
    log('complete',name)
