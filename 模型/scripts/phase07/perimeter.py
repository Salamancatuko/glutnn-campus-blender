"""Audit perimeter compatibility with the retained phase 6 mountain ring."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stage import *
from common import final_lighting as fl
def geometry():
    o=next(o for o in B.objects if o.name.startswith('Backdrop |'))
    b=coords(o)
    assert len(b)%74==0
    n=len(b)//74
    a=coords(get(ter))
    ends=np.flatnonzero((a[:,0]==-585)|(a[:,0]==735)|(a[:,1]==-390)|(a[:,1]==480))
    edge=a[ends]
    look={tuple(v[:2]):v for v in edge}
    hz=b[:n].copy()
    log('ring',n,'border',len(ends),len(look))
    top=np.array([look[tuple(v[:2])] for v in hz])
    log('extents',edge.min(0),edge.max(0))
    return hz,top,edge
if __name__=='__main__':
    A,F,E=geometry();dz=F[:,2]-A[:,2]
    log('delta',dz.min(),dz.max(),np.count_nonzero(abs(dz)>.001),np.count_nonzero(abs(dz)>.1))
    for ind in np.argsort(-abs(dz))[:4]:log('max delta',A[ind],F[ind])
    cam=B.objects[fl.SHOWCASE_SPECS[0][0]];g=C.evaluated_depsgraph_get()
    scene.render.resolution_x=1920;scene.render.resolution_y=1080
    corners=cam.data.view_frame(scene=scene)
    a,b,c,d=corners
    def cast(x,y):
        u=x/1920;v=y/1080
        direction=cam.matrix_world.to_quaternion()@d.lerp(a,u).lerp(c.lerp(b,u),v)
        q=scene.ray_cast(g,cam.matrix_world.translation,direction.normalized())
        return q[4].name if q[0] else 'SKY'
    for x,y in [(1096,261),(1130,270),(1174,288),(1535,358),(1560,370)]:
        log('sample',x,y,Counter(cast(x,y+v) for v in range(-12,13)))
