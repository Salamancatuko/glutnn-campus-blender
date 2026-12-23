"""Separate the normal at exposed edges from the added vertical Solidify skirts."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths9 import *
from kit8 import *
def check(k):
    o=get(k);ev=o.evaluated_get(C.evaluated_depsgraph_get())
    mesh=ev.data
    n=len(o.data.loops);cn=np.empty((len(mesh.loops),3),'f')
    mesh.corner_normals.foreach_get('vector',cn.ravel())
    print('up',k,np.round(np.percentile(cn[:n,2],[0,.01,1,3,10,90]),4),'not road',int((cn[:n,2]<.88).sum()),'of',n,flush=True)
def harden(o):
    m=o.data
    e=np.empty(len(m.loops),'i');m.loops.foreach_get('edge_index',e)
    edge=np.bincount(e,minlength=len(m.edges))==1
    sharp=m.attributes.get('sharp_edge') or m.attributes.new('sharp_edge','BOOLEAN','EDGE')
    keep=np.empty(len(edge),dtype=bool)
    sharp.data.foreach_get('value',keep)
    sharp.data.foreach_set('value',keep|edge)
    m.update()
    return int(np.count_nonzero(edge&~keep))
def execute(probe=False):
    C.view_layer.update();groups=['Env_Road_Campus','Env_Road_MainAxis']
    if probe:
        for k in groups:check(k)
    stats={k:harden(get(k))for k in groups}
    C.view_layer.update()
    if probe:
        for k in groups:check(k)
    log('rim sharp',stats)
    return stats
if __name__=='__main__':
    execute(True)
    if len(args())>0:
        import show9