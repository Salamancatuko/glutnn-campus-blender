"""Export tiny foot rings for each retained street tree from actual Blender assets."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths9 import *
from kit8 import *
def export():
    protected();assert sha(B.filepath)==BASE9
    cached={};n=0;out={};seen=set()
    for o in B.collections['Env_Props'].all_objects:
        if o.hide_render or not o.name.startswith(('Tree_','HillTree_','Palm_')):continue
        if o.data not in cached:
            v=coords(o);z=v[:,2].min()
            # Measured upper limit of the wide scan base. The narrower asset
            # has no external disk. Use only its irregular lower trunk vertices.
            bot=v[v[:,2]<=z+.026].astype(float)
            plate=np.linalg.norm(bot[:,:2],axis=1).max()>.42
            p=v[v[:,2]<=z+.083].astype(float) if plate else bot
            cached[o.data]=p
            if len(cached)<=12:log(o.name,o.data.name,len(v),len(bot),len(p),np.round(p.min(0),3),np.round(p.max(0),3))
        foot=cached[o.data]@np.array(o.matrix_world)[:3,:3].T
        out[o.name]=foot.astype('f');n+=len(foot)
    log('trees',len(cached),len(out),n)
    np.savez_compressed(TEMP9/'root_rings.npz',**out)
if __name__=='__main__':export()