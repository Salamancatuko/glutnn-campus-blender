"""Local section exports for the three landmarks and building inspection."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths10 import *
import bpy
B=bpy.data
def xyz(o):
    v=np.empty((len(o.data.vertices),3),np.float32)
    o.data.vertices.foreach_get('co',v.ravel())
    m=np.array(o.matrix_world,dtype=float)
    return (v@m[:3,:3].T+m[:3,3]).astype(np.float32)
def tri(o):
    q=o.data
    q.calc_loop_triangles()
    t=np.empty((len(q.loop_triangles),3),np.int32)
    q.loop_triangles.foreach_get('vertices',t.ravel())
    a=np.empty(len(q.loop_triangles),np.int32)
    q.loop_triangles.foreach_get('material_index',a)
    return t,a
def export():
    require(B.filepath)
    D=T/'site';D.mkdir(exist_ok=True)
    names=[]
    for o in B.objects:
        k=o.name
        if o.type!='MESH' or o.hide_render or o.hide_viewport or k.startswith(('Tree_', 'Hill','Backdrop','Bench_','Lamp_','Palm_','Street','FH_','TG_','PH_')):continue
        if not k.startswith(('P06_Trim','P065_','P066_','C0','C1','A0','B0','D0','Campus_Terrain_Graded','Env_','SG_','P07_','P08_','P09_','GN_')):continue
        t,l=tri(o)
        v=xyz(o)
        np.savez(D/(k+'.npz'),v=v,t=t,m=l,materials=np.array([s.material.name if s.material else '' for s in o.material_slots]))
        names.append(k)
    save(D/'list.json',names)
    save(D/'locations.json',{o.name:list(o.matrix_world.translation) for o in B.objects if o.name.startswith(('Tree_','Palm_','Bench_','Lamp_','flag_','bins_')) and not o.hide_render})
    say(len(names))
if __name__=='__main__':export()