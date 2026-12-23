"""Read-only snapshot of the actual P06.6.1 geometry in Blender world metres."""
from pathlib import Path
import sys,bpy,bmesh,json,hashlib,math
import numpy as np
from collections import Counter
from mathutils import Vector
from mathutils.bvhtree import BVHTree
S=Path(__file__).resolve().parent
sys.path.insert(0,str(S.parent))
from common.preview_footprints import _load_osm_context,_build_graded_pads,_building_sub_polygons,ARCHIVED_LEISURE_NAMES
from common.build_terrain import TerrainField
from buildings.env_ground_roads import get_adjusted_osm_roads, FEIMENG_LAKE_POLY,XIUYA_POND_POLY,_chaikin_smooth_closed
R=S.parents[2]
D=R/'模型/renders/phase07'
D.mkdir(exist_ok=True,parents=True)
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def save(k,d): (D/(k+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=1,default=lambda a: a.tolist()),encoding='utf-8')
B=bpy.data
C=bpy.context
G=B.objects['Campus_Terrain_Graded']
fp=read(R/'開發文檔/footprints.json')['buildings']
tf=TerrainField(read(R/'素材/references/terrain_dem.json'))
osm=_load_osm_context()
roads=get_adjusted_osm_roads()
active=[it for it in osm[2] if it['name'] not in ARCHIVED_LEISURE_NAMES]
pads=_build_graded_pads(fp,active,tf)
outlines={b['id']:_building_sub_polygons(b) for b in fp}
save('site',dict(buildings=fp,outlines=outlines,pads=pads,fields=active,roads=roads,edge=osm[0],
      lakes=[_chaikin_smooth_closed(p,iterations=2) for p in (FEIMENG_LAKE_POLY,XIUYA_POND_POLY)]))
def xyz(o):
    m=o.data
    p=np.empty((len(m.vertices),3),dtype=np.float32)
    m.vertices.foreach_get('co',p.ravel())
    A=np.asarray(o.matrix_world)
    return (p@A[:3,:3].T+A[:3,3]).astype('f')
def attr(c,k,n=1):
    a=np.empty(len(c)*n,dtype=np.int32)
    c.foreach_get(k,a)
    return a.reshape((-1,n)) if n>1 else a
objects={}
meshes={}
for o in B.objects:
    if o.type not in ('MESH','CURVE','EMPTY','FONT','LIGHT','CAMERA'):continue
    corners=np.array([o.matrix_world@Vector(v) for v in o.bound_box])
    rec=dict(c=[c.name for c in o.users_collection],parent=o.parent.name if o.parent else '',t=o.type,
        p=list(o.matrix_world.translation),scale=list(o.scale),rot=list(o.rotation_euler),
        bbox=np.round([corners.min(0),corners.max(0)],4),render=not o.hide_render,view=not o.hide_viewport)
    objects[o.name]=rec
    if o.type!='MESH':continue
    m=o.data
    rec.update(m=m.name,verts=len(m.vertices),faces=len(m.polygons),mats=[s.name for s in o.material_slots],mod=[s.type for s in o.modifiers])
    if not o.hide_render and (o==G or o.name.startswith(('Env_','P06_Pavers','GN_','SG_','OSM_L'))):
        meshes[o.name]=xyz(o)
        if len(m.polygons):
            meshes[o.name+'__mat']=attr(m.polygons,'material_index')
            meshes[o.name+'__tri']=attr(m.loop_triangles,'vertices',3)
            meshes[o.name+'__face']=attr(m.loop_triangles,'polygon_index')
            meshes[o.name+'__poly']=attr(m.polygons,'loop_total')
        if o.name.startswith('GN_'):
            for a in m.attributes:
                if a.name.startswith('P06'):
                    v=np.empty(len(a.data),'f');a.data.foreach_get('value',v);meshes[o.name+'__'+a.name]=v
save('objects',objects)
save('collections',{c.name:[len(c.objects),len(c.all_objects),not c.hide_render,not c.hide_viewport] for c in B.collections})
np.savez_compressed(D/'baseline.npz',**meshes)
for name,m in objects.items():
    if name.startswith(('Env_','Campus_Terrain','P06_Pavers')):print(name,m.get('verts',''), m.get('faces',''), m['bbox'].round(1).tolist())
print('OSM',len(roads),len(active),len(pads),'props',Counter(o.name.split('_')[0] for o in B.collections['Env_Props'].objects).most_common(16))
print('Survey complete',len(objects),flush=True)
