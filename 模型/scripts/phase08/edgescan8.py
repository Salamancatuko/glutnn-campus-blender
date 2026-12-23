from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit8 import *

def run():
    v=C.evaluated_depsgraph_get()
    for k in args():
        name,px,py=k.split('/')
        dat=read(D/'arc10'/(name+'.json'))
        eye=V(dat['cam']);aim=V(dat['aim'])
        u=(aim-eye).to_track_quat('-Z','Y')
        for xx,yy in [(int(px),int(py)),(int(px),int(py)-10),(int(px),int(py)+9),(int(px)-8,int(py))]:
            f=math.tan(math.radians(dat['hfov']/2))
            x=(xx*2./dat['w']-1.)*f;y=(.625-yy*2./dat['w'])*f
            ray=u@V((x,y,-1))
            h,p,n,i,o,mat=scene.ray_cast(v,eye,ray)
            if h:log('hit',xx,yy,o.name,i,tuple(round(c,4) for c in p),tuple(round(c,4) for c in n))
    out={}
    for o in B.objects:
        if not (o.name.startswith('P08_Floor_') or o.name in ['P07_Footways','P07_Entry_Terraces','P07_Connections','P07_Bays']):continue
        e=o.evaluated_get(v);p=world(e);v0=world(o);m=len(v0)
        if len(p)!=2*m:continue
        top=p[:m];base=p[m:]
        dz=base[:,2]-top[:,2]
        drift=np.linalg.norm(base[:,:2]-top[:,:2],axis=1)
        g=dz>0
        out[o.name]=dict(up=int(sum(g)),dz=float(dz.max()),drift=float(drift.max()),n=m)
        if g.any() or dz.max()>-.01 or drift.max()>.27:log(o.name,m,sum(g),'worst',round(dz.max(),3),top[dz.argmax()],'drift',drift.max())
    save(D/'solidify_review.json',dict(**logsrc(),results=out))
run()