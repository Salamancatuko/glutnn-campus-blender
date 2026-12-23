"""Analyse phase 8 as built. All operations in survey metres, Cartesian north +Y."""
from paths9 import *
import shapely as sh
from shapely import LineString as Line, Point, Polygon, box
from shapely.ops import substring,nearest_points
from shapely.affinity import rotate
from functools import lru_cache
from collections import Counter,defaultdict
from design import streets,buildings,outline,panels,polyroad,stadium,lakes,sites,rect
from matplotlib.tri import Triangulation,LinearTriInterpolator
ter='Campus_Terrain_Graded'
data=np.load(TEMP9/'survey.npz')
rows=read(TEMP9/'layers.json'); frozen=read(TEMP9/'frozen.json')
onsite={i:t for i,t in streets.items() if isinstance(i,int)}
lanes={i:t[0] for i,t in onsite.items()};width={i:t[1] for i,t in onsite.items()}
traffic=read(Q/'traffic.json'); field=read(Q/'site.json')
walks=read(PRE/'route_final.json')['paths']
def parts(g,typ='Polygon',minarea=.001):
    if sh.is_empty(g):return []
    if g.geom_type==typ:return [g] if (g.area if typ=='Polygon' else g.length)>minarea else []
    return [p for h in getattr(g,'geoms',[]) for p in parts(h,typ,minarea)]
def merge(seq):
    return sh.union_all([g for g in seq if g is not None and not g.is_empty])
def simple(g,r=.003):
    return sh.simplify(g.buffer(0),r,preserve_topology=True).buffer(0)
def clean(g,r=.012):
    return sh.set_precision(simple(g,r),.001).buffer(0)
def uniongs(q,r=.005):return clean(merge([clean(m,r) for m in q]),r)
def tf(l,d):
    p=np.array(l.interpolate(max(0,min(l.length,d))).coords[0])
    a=np.subtract(l.interpolate(min(l.length,d+.25)).coords[0],l.interpolate(max(0,d-.25)).coords[0])
    return p,a/np.linalg.norm(a)
def uv(ang):
    a=np.radians(ang);return np.array([np.cos(a),np.sin(a)])
def ang(v):return float(np.degrees(np.arctan2(v[1],v[0])))
def left(v):return np.array([-v[1],v[0]])
def at(k,x,y):
    l=lanes[k];p,u=tf(l,l.project(Point(x,y)));return [*p,ang(u),width[k]]
def strip(coords,w,cap='flat'):
    return Line(coords).buffer(w*.5,quad_segs=6,cap_style=cap)
def path(k,a,b,side=0):
    l=lanes[k];g=substring(l,l.project(Point(a)),l.project(Point(b)))
    return g.offset_curve(side,quad_segs=8) if side else g
@lru_cache(None)
def raw(k,top=True):
    tri=data[k][data[k+'__tri']].astype(float)
    if top:
        a,b,c=tri.transpose(1,0,2)
        tri=tri[np.cross(b-a,c-a)[:,2]>1e-8]
    return tri
@lru_cache(None)
def topo():
    v=data[ter];t=data[ter+'__tri']
    return LinearTriInterpolator(Triangulation(*v[:,:2].T,triangles=t),v[:,2])
def z0(xy):
    xy=np.asarray(xy);return topo()(xy[...,0],xy[...,1]).filled(np.nan)
def height(x,y):return float(z0([x,y]))
def collect(k):
    v=raw(k)
    if not len(v):return Polygon()
    g=sh.polygons(v[:,:,:2])
    # Disjoint ground triangles give the actual mesh perimeter (including cutouts).
    if k.startswith(('P08_Stair','Env_Pad','SG_','P07_Connections','P07_Retaining','P07_Terrace_Links','Env_Huizhi_Garden','Env_SpeedHumps','P07_D04','P07_Parking','P08_Arcade','P08_Beds')):
        return sh.union_all(g)
    try:u=sh.coverage_union_all(g)
    except sh.errors.GEOSException:u=sh.union_all(g)
    if not u.is_valid:u=sh.union_all(g)
    return u
def survey():
    shapes={}
    for k in rows:
        if k.startswith(('P08_Stair','P08_Floor','P08_Beds','P08_Arcade','P07_','SG_','Env_Huizhi','Env_Road_','Env_Pad_','Env_Speed','Env_Feimeng_Walkway')) and not k.startswith(('SG_Plaque','P07_Live','P07_Track_Footing','P07_Court_Footings','Env_Huizhi_Inlays')):
            g=collect(k)
            shapes[k]=sh.to_wkb(g,hex=True)
    save(TEMP9/'base_shapes.json',shapes)
    print('plan layers',len(shapes),flush=True)
deck_names=['Env_Road_'+s for s in ('Campus','MainAxis','Tertiary','Primary','Secondary')]
if __name__=='__main__': survey()
shapes={k:sh.from_wkb(v) for k,v in read(TEMP9/'base_shapes.json').items()}
campus=merge([shapes[k] for k in deck_names[:2]])
decks=merge([shapes[k] for k in deck_names])
foot_names=[k for k in shapes if k.startswith(('P08_Floor','P07_Entry_Terraces','P07_Footways','P07_Xiuya_Walk','P07_Connections','Env_Feimeng_Walkway','Env_Huizhi_Paths'))]
paving=uniongs([shapes[k] for k in foot_names])
apron=shapes['SG_Apron_Plaza'];sidewalk=shapes['Env_Road_SidewalkCurbs']
bays=shapes['P07_Bays'];crossing=shapes['Env_Road_Crosswalks'];yellow=shapes['Env_SpeedHumps']
stairs=uniongs([g for k,g in shapes.items() if k.startswith(('P08_Stair','P07_Terrace','Env_Pad_','P07_D04_Threshold'))])
facade=uniongs([g for k,g in outline.items() if k!='B01'])
no_pave=uniongs([facade,stadium,*[t[0] for t in panels.values()],*lakes,shapes['P07_Retaining_Stone'],stairs,apron,shapes['Env_Huizhi_Garden']])
hard=uniongs([decks,paving,apron,sidewalk,bays,stairs,shapes['Env_Huizhi_Garden']])
props={k:np.array(frozen['matrices'][k])[:3,3] for k,v in frozen['collections'].items() if v and v[0].startswith('Env_Props') and k in frozen['bbox']}
@lru_cache(None)
def propfoot(k):
    m=np.array(frozen['matrices'][k]);v=np.array(frozen['bbox'][k])@m[:3,:3].T+m[:3,3]
    return sh.MultiPoint(v[:,:2]).convex_hull
def leg(p,t,l):
    return np.array(p)+uv(t)*l
def crossline(x,y,t,w,d=1):
    p=np.array([x,y]);n=left(uv(t))*(w*.5+d);return Line([p-n,p+n])
def gaps(g):
    return list(zip([x.area for x in parts(g)], [x.bounds for x in parts(g)]))
def show():
    print('campus/walk/curb',round(campus.area),round(paving.area),round(sidewalk.area))
    print('covered:',[(k,round(campus.intersection(shapes[k]).area,2))for k in foot_names+['Env_Pad_Stairs','P07_Retaining_Stone','P07_Bays','P07_Terrace_Links'] if campus.intersection(shapes[k]).area>.1])
    print('hard veh incl apron',[(round(g.area),np.round(g.bounds)) for g in parts(uniongs([decks,apron]).buffer(.02),minarea=.3)])
    print('network length',sum(v.length for v in lanes.values()))
    fieldp=merge([paving,sidewalk,bays,stairs,apron])
    for i,(x,y,t,w) in enumerate(traffic['zebra']):
        p=np.array([x,y]);n=left(uv(t))
        edges=[Point(p+s*n*(w*.5+.80)) for s in [-1,1]]
        band=rect(x,y,3.25,w+1.8,t)
        print('%02d %4d,%4d'% (i,x,y),'side gaps',np.round([a.distance(fieldp) for a in edges],2),'under',round(band.intersection(crossing).intersection(paving).area,2),'of',round(band.intersection(crossing).area,1),'nearest path',round(min(Point(p).distance(Line(v['points']))for v in walks.values()),1))
if __name__=='__main__':show()