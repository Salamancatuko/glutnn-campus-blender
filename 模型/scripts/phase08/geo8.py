"""Actual top triangle sampling for pedestrian and entrance audits. North-up, ENU metres."""
from paths8 import *
import math,shapely as sh
from shapely import Point,Polygon,LineString,box
from scipy.spatial import cKDTree
from functools import lru_cache
from matplotlib.tri import Triangulation,LinearTriInterpolator
survey=np.load(D/'survey.npz');names=read(D/'layers.json')
ter='Campus_Terrain_Graded'
flat=list(read(Q/'surface_lifts.json'))+['P07_Bays','P07_Connections','SG_Apron_Plaza','Env_Track_And_Pitch','Env_Sports_Courts','Env_Huizhi_Garden']
steps=['Env_Pad_Stairs','P07_D04_Threshold','P07_Terrace_Links']
@lru_cache(None)
def mesh(k):
    return survey[k],survey[k+'__tri'],survey[k+'__mat']
@lru_cache(None)
def tfaces(k):
    p,t,c=mesh(k)
    a,b,d=p[t].astype(float).transpose(1,0,2)
    n=np.cross(b-a,d-a);area=n[:,2]*.5
    grade=np.linalg.norm(n[:,:2],axis=1)/np.maximum(1.e-12,np.abs(n[:,2]))
    cen=(a+b+d)/3
    return area,grade,cen
def grid(p,t):return LinearTriInterpolator(Triangulation(*p[:,:2].T,triangles=t),p[:,2])
@lru_cache(None)
def approx(k):
    p,t,c=mesh(k)
    return grid(p,t)
def ground(x,y):return np.asarray(approx(ter)(x,y))
def height(x,y):return float(ground(x,y))
@lru_cache(None)
def indexed(k):
    a,g,m=tfaces(k)
    select=(a>1e-7)&(g<4)
    p,t,c=mesh(k)
    F=p[t[select]].astype(float)
    n=np.cross(F[:,1]-F[:,0],F[:,2]-F[:,0])
    return sh.STRtree(sh.polygons(F[:,:,:2])),F[:,0],n,c[select]
def sample(x,y,keys=flat,base=None):
    x,y=np.broadcast_arrays(x,y);shp=x.shape;x=x.ravel();y=y.ravel()
    z=ground(x,y).copy() if base is None else np.broadcast_to(base,x.shape).copy().astype(float)
    top=np.zeros(len(x),'i')
    pts=sh.points(x,y)
    for j,k in enumerate(keys):
        index,a,n,c=indexed(k)
        ii,jj=index.query(pts,predicate='intersects')
        zz=a[jj,2]-((x[ii]-a[jj,0])*n[jj,0]+(y[ii]-a[jj,1])*n[jj,1])/n[jj,2]
        top[ii[zz>z[ii]]]=j+1
        np.maximum.at(z,ii,zz)
    return z.reshape(shp),top.reshape(shp)
def hot(k):
    ar,g,center=tfaces(k)
    bad=(ar>.00005)&(g>.18)
    p,t,c=mesh(k)
    merged=sh.union_all(sh.polygons(p[t[bad],:2]))
    return sorted(sh.get_parts(merged),key=lambda o:-o.area)
if __name__=='__main__':
    for k in ['P07_Footways','P07_Entry_Terraces','P07_Connections','P07_Xiuya_Walk','Env_Feimeng_Walkway','Env_Huizhi_Paths','P07_Bays','Env_Road_SidewalkCurbs']:
        ar,g,m=tfaces(k);sel=ar>1e-5
        print(k,'m², >18%, >30%, max',*list(round(x,2) for x in [sum(ar[sel]),sum(ar[sel&(g>.18)]),sum(ar[sel&(g>.3)]),max(g[sel])]))
        print([(int(q.area),tuple(map(round,q.bounds))) for q in hot(k)[:15] if q.area>.5])
