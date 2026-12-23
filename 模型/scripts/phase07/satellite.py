"""Run the project orthographic check in a disposable background process.
Use a temporary collection of the real meshes to exclude distant terrain from the crop."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *
from common import verify_render as vr
args=sys.argv[sys.argv.index('--')+1:]
tag=args[0]
scene.render.engine='CYCLES';scene.cycles.device='CPU'
scene.cycles.max_bounces=2;scene.cycles.transparent_max_bounces=8
scene.cycles.use_denoising=True
scene.render.use_compositing=False
c=cole('P07_registration')
chosen=set()
keys=set(read(D/'surface_lifts.json'))-{'Env_Road_Primary','Env_Road_Secondary','Env_Road_Tertiary','Env_Road_SidewalkCurbs'}
keys.update(['Env_Huizhi_Garden','Env_Feimeng_Lake','Env_Feimeng_Pavilion','Env_Xiuya_Pond','Env_Track_And_Pitch'])
if tag!='ground':
    keys.update(['Env_Pad_Stairs','Env_Sports_Courts'])
for n in keys:chosen.add(get(n))
for o in list(B.objects):
    if o.hide_render or o.type not in ('MESH','CURVE','FONT'):continue
    if re.match(r'^[A-D]\d{2}',o.name) or any(col.name.startswith(('Zone_','B01_SouthGate')) for col in o.users_collection):chosen.add(o)
    elif o.name.startswith(('SG_','P065_','P066_','P06_Trim_','P07_Retaining','P07_D04_','P07_Terrace_Links','P07_Connections','P07_Bays')):chosen.add(o)
for o in chosen:c.objects.link(o)
C.view_layer.update()
log('orthographic',len(chosen))
vr.render_satellite_diff(c.name,D/'sat'/tag,max_panel_px=int(args[1]) if len(args)>1 else 1260,samples=4,show_context=False)
log('checked',tag)