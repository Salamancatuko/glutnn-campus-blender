"""Non-destructive Cycles field inspections and the eight existing showcase views."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths10 import O as OUT,T as TEMP9,js,S as S10
from stage import *
D=OUT
from common import final_lighting as fl
args=sys.argv[sys.argv.index('--')+1:]
tag,mode,engine,samples,width,*views=args
samples=int(samples);width=int(width)
dest=(TEMP9 if not tag.startswith("release") else D)/tag;dest.mkdir(parents=True,exist_ok=True)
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
viewspec=js(S10/'views10.json')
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
        pos,target,mm=viewspec[key][:3]
        cam.data.shift_y=viewspec[key][3] if len(viewspec[key])>3 else 0.0
        cam.data.lens=mm
        cam.location=pos;cam.rotation_euler=(V(target)-V(pos)).to_track_quat('-Z','Y').to_euler()
        dusk=name.endswith('_dusk')
    fl.switch_dusk(dusk)
    # Matched exposure per inspection camera. A darker, shaded north facade needs a different stop.
    # The same compensation applies to both P09 and P10 stills. Existing showcase lighting is untouched.
    if mode!='final' and dusk:scene.view_settings.exposure=.47
    if mode!='final' and not dusk:
        fallback=1.12 if key.startswith(('lib','teaE','teaI','teaF','teaK','teaG')) else .69 if key.startswith(('arch','bridge','b03','tower','stone','portal','gymSign')) else .46
        scene.view_settings.exposure=viewspec[key][4] if len(viewspec[key])>4 else fallback
    scene.camera=cam
    C.view_layer.update()
    scene.render.filepath=str(dest/(name+'.png'))
    log('render',tag,name,key,scene.cycles.device,samples,width,scene.view_settings.exposure)
    bpy.ops.render.render(write_still=True)
    log('complete',name)