from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit8 import *

from functools import lru_cache
@lru_cache(None)
def radius(o):
    v=coords(o);return float(np.max(np.linalg.norm(v[:,:2],axis=1)))
position={}
out={}
attrs={}
def fields(o):
    r=[]
    for name in ('P06Scale','P06Yaw','P06Slope'):
        a=np.empty(len(o.data.vertices),dtype='f')
        o.data.attributes[name].data.foreach_get('value',a);r.append(a)
    return np.column_stack(r)
if __name__=='__main__':
    pts=np.load(D/'scatter.npz')
    for k,p in pts.items():
        o=get(k);assert np.allclose(o.matrix_world, np.eye(4)) and np.array_equal(p,coords(o))
        out[k]=np.zeros(len(p));attrs[k]=fields(o)
        position[k]={tuple(a):i for i,a in enumerate(p)}
    C.view_layer.update()
    for inst in C.evaluated_depsgraph_get().object_instances:
        if not inst.is_instance or not inst.parent or inst.parent.name not in out:continue
        k=inst.parent.name;T=inst.matrix_world
        i=position[k].get(tuple(T.translation))
        if i is None:
            d,h=min((np.linalg.norm(p-np.array(T.translation)),i) for i,p in enumerate(pts[k]))
            assert d<.01;i=h
        out[k][i]=radius(inst.object.original)*max(T.to_scale()[:2])
    for k,p in out.items():log(k,len(p),sum(p==0),np.percentile(p,[50,90,100]).round(3))
    np.savez_compressed(D/'foliage_radii.npz',**out)
    np.savez_compressed(D/'foliage_attr.npz',**attrs)
    props={k:radius(get(k))*max(get(k).matrix_world.to_scale()[:2]) for k in read(D/'frozen.json')['matrices'] if k.startswith(('Tree_','HillTree_','Palm_','Lamp_','bins_','Bench_','flag_','board_','shed_','Shrub_'))}
    save(D/'prop_radii.json',props)
