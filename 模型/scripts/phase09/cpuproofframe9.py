"""Three identical camera probes of the protected render branch, on CPU."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths9 import *
from scene8 import *
def run():
    draft=args()[0];assert Path(B.filepath).stem==draft
    assert bpy.app.background
    mode=args()[1] if len(args())>1 else ''
    if mode=='_old':
        text=B.texts['Toggle_P09_TreePreview.py']
        exec(compile(text.as_string(),text.name,'exec'),{'__name__':'__main__'})
        for k in ('Canopy','Copse'):
            n=next(n for n in B.node_groups['Preview only '+k].nodes if n.type=='OBJECT_INFO')
            assert n.inputs['Object'].default_value.name=='Viewport_'+k
    out=TEMP9/('cpu_'+draft+mode)
    out.mkdir(exist_ok=True)
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.samples=4
    scene.cycles.use_adaptive_sampling=False
    scene.cycles.seed=924
    scene.cycles.use_animated_seed=False
    scene.cycles.use_denoising=False
    scene.cycles.max_bounces=4
    scene.cycles.transparent_max_bounces=12
    scene.render.resolution_x=512
    scene.render.resolution_y=288
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.use_persistent_data=True
    scene.render.dither_intensity=0
    spec=read(OUT/'viewspec.json')
    cam=B.objects.new('Probe',B.cameras.new('Probe'))
    scene.collection.objects.link(cam);cam.data.clip_end=5000.
    scene.camera=cam
    fl.switch_dusk(False)
    for k in ('pondField','eye_S02','eye_C11side'):
        pos,q,mm=spec[k]
        cam.location=pos
        cam.rotation_euler=(V(q)-V(pos)).to_track_quat('-Z','Y').to_euler()
        cam.data.lens=mm
        C.view_layer.update()
        scene.render.filepath=str(out/(k+'.png'))
        bpy.ops.render.render(write_still=True)
        log('probe',k)
if __name__=='__main__':run()
