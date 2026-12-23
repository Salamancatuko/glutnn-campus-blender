from paths8 import *
import bpy,bmesh,re,math
from stage import B,C,scene,get,coords,update,V,Matrix,BVHTree,BuildingBM,getmat,cole,fetch,sign,collider,hit,ter
from collections import Counter
from common import final_lighting as fl
def world(o):return np.asarray(coords(o)@np.array(o.matrix_world)[:3,:3].T+np.array(o.matrix_world)[:3,3],dtype='f')
def triangles(o):
    d=o.data;d.calc_loop_triangles()
    t=np.empty(len(d.loop_triangles)*3,'i');d.loop_triangles.foreach_get('vertices',t)
    return t.reshape(-1,3)
def signature(o):
    m=o.data;p=coords(o);idx=np.empty(len(m.loops),'i');m.loops.foreach_get('vertex_index',idx)
    mid=np.empty(len(m.polygons),'i');m.polygons.foreach_get('material_index',mid)
    return hashlib.sha256(p.tobytes()+idx.tobytes()+mid.tobytes()+str([q.name if q else '' for q in m.materials]).encode()).hexdigest()
def logsrc():return dict(source=Path(B.filepath).name,sha256=sha(B.filepath))
def isbuild(n):return bool(re.match(r'^(P06[56]_)?([ABC]\d\d|D0\d|SG_)',n))
def mesh(o):return o.type=='MESH' and not o.hide_render
def inventory():return [o for o in B.objects if mesh(o) and (o.name.startswith(('P07_','Env_','P06_Pav','P08_')) or o.name==ter or isbuild(o.name))]
C.view_layer.update()
