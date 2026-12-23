from pathlib import Path
import numpy as np, json,sys,bpy,bmesh
from mathutils import Vector
S=Path(__file__).resolve().parent
D=S.parents[2]/'模型/renders/phase07'
sys.path.insert(0,str(S.parent))
from buildings.errata_720yun import components
B=bpy.data
t={}
for o in B.objects:
    if o.type!='MESH' or not o.name.startswith(('A0','B0','D0','C0','C1','P065_','P066_','SG_')):continue
    groups=[]
    def take(k,c,dim,l,h,vs):
        if dim.x*dim.y<.5 or dim.z>8 or l.z>6: return
        groups.append([k.split('MAT_')[-1],*[round(a,3) for a in (o.matrix_world@c)[:]],*[round(float(a),3) for a in dim]])
    components(o,take)
    t[o.name]=groups
(D/'landings.json').write_text(json.dumps(t),encoding='utf-8')
for n in ['Lamp_001','Warm_Lamp_001','SG_Apron_Plaza','C01_Canteen','B02a_Library_SignText']:
    o=B.objects[n];print(n,o.location[:],o.matrix_world.translation[:])
