from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit8 import *

from routes8 import layout,paths,blockers,route
from traverse8 import tops,floor
def extra():
    # Front of the north stand, square and roads leading past each water feature.
    return dict(NorthTrack=dict(points=[[-111.1+138.76*math.cos(math.radians(u)),-135+138.76*math.sin(math.radians(u))]for u in np.linspace(72.6,107.4,25)],width=.86,cap=20.),
                Sculpture=dict(points=[[250.5,-88],[250.5,-64.8],[244,-60.5],[238.5,-54.3],[238.5,-44.2],[243,-38.7],[250.5,-33.2],[250.5,-27.4]],width=.86,cap=20.))
def trace():
    h=tops();layout()
    ext={};obs=blockers()
    for k,s in ext.items():
        stat=route(k,s,h,obs)
        log(k,*(len(stat[kw])for kw in ('jumps','gaps','low')),stat['jumps'][:1],stat['gaps'][:1],stat['low'][:1])
    out={}
    for k,s in {**paths,**ext}.items():
        pts=np.asarray(s['points']);m=0;res=[]
        for a,b in zip(pts,pts[1:]):
            d=b-a;ll=np.linalg.norm(d);side=np.array([-d[1],d[0]])/ll*s['width']/2
            for q in np.linspace(a,b,1+int(math.ceil(ll/.0809))):
                vals=[floor(h,*p,s['cap'],skip=('P08_Stair_B02a_E','P08_Floor_B02a_E_upper') if k=='B02a_under' else ()) for p in (q,q+side,q-side)]
                res.append([round(float(m+np.linalg.norm(q-a)),4), *q.round(4), *[round(v[0],4)for v in vals],*[v[1] for v in vals]])
            m+=ll
        out[k]=res
    save(D/('profile_'+args()[0]+'.json'),dict(**logsrc(),segments=out))
trace()