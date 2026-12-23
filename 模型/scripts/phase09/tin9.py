"""Float32-aware planar registration. All new surfaces are clipped to the native TIN.
A split map is evaluated barycentrically; avoid extrapolation over holes or stairs."""
from levels9 import *
def det(p,q):return p[...,0]*q[...,1]-p[...,1]*q[...,0]
def orient(t):return det(t[:,1,:2]-t[:,0,:2],t[:,2,:2]-t[:,0,:2])
def inside(g,xy):
    sh.prepare(g)
    return sh.intersects_xy(g,*xy.T)
def directed_clean(xy,t):
    # At the 32-bit coordinate limit the rounded intersection of two long
    # edges can fold a tiny sliver over its neighbour. A pair then traverses
    # one shared edge in the same direction. Reject only its thinner triangle.
    n=len(xy)
    i=t.astype(np.int64)
    key=i.ravel()*n+np.roll(i,-1,axis=1).ravel()
    sort=np.argsort(key,kind='stable');r=np.flatnonzero(np.diff(key[sort])==0)
    if not len(r):return t
    tri=xy[t].astype(float)
    ht=orient(tri)/np.linalg.norm(tri-np.roll(tri,-1,axis=1),axis=2).max(1)
    pairs=np.column_stack([sort[r],sort[r+1]])//3
    cut=np.unique(pairs[np.arange(len(r)),np.argmin(ht[pairs],1)])
    assert ht[cut].max()<.000025,(len(cut),ht[cut].max())
    log('trim folded slivers',len(cut),'height um',round(1.e6*ht[cut].max(),2))
    return np.delete(t,cut,axis=0)
def xyz(trips):
    # Snap shared cut points to the exact float32 vertices Blender will store.
    a=trips.astype('f')
    xy,ix=np.unique(a.reshape(-1,2),return_inverse=True,axis=0)
    t=ix.reshape(-1,3).astype('i')
    s=orient(xy[t].astype(float));t[s<0]=t[s<0,::-1]
    t=t[np.abs(s)>3.6e-8]
    t=directed_clean(xy,t)
    keep,ix=np.unique(t,return_inverse=True)
    return xy[keep],ix.reshape(-1,3).astype('i')
def triangles2(g):
    p=sh.get_parts(g)
    p=p[(sh.get_type_id(p)==3)&(sh.area(p)>1.9e-8)]
    n=sh.get_num_coordinates(p)
    a=sh.get_coordinates(p[n==4]).reshape(-1,4,2)[:,:3].copy()
    if np.any(n>4):
        b=sh.get_coordinates(sh.constrained_delaunay_triangles(p[n>4])).reshape(-1,4,2)[:,:3].copy()
        a=np.vstack([a,b])
    return a
class TIN:
    def __init__(self,vertices,triangles):
        self.v=vertices;self.f=triangles
        self.p=vertices[triangles].astype('d')
        self.polys=sh.polygons(self.p[:,:,:2])
        self.tree=sh.STRtree(self.polys)
    def sample(self,xy,strict=True):
        pts=sh.points(xy)
        i,j=self.tree.query(pts,predicate='intersects')
        z=np.full(len(xy),np.nan)
        missing=np.ones(len(xy),dtype=bool);missing[i]=False
        if missing.any() and not strict:
            jj=self.tree.nearest(pts[missing])
            assert sh.distance(pts[missing],self.polys[jj]).max()<.000048
            i=np.r_[i,np.flatnonzero(missing)];j=np.r_[j,jj]
        a,b,c=self.p[j].transpose((1,0,2))
        u,v,q=b-a,c-a,xy[i]-a[:,:2]
        z[i]=a[:,2]+(u[:,2]*det(q,v)+v[:,2]*det(u,q))/det(u,v)
        if strict:assert np.isfinite(z).all(),(missing.sum(),xy[missing][:2])
        return z
    def clip(self,geom,offset=.0,mode=None):
        # Intersections on boundary triangles only. Nested islands are allowed.
        parts0=np.array(parts(geom,minarea=1e-6))
        sh.prepare(parts0)
        i,j=self.tree.query(parts0,predicate='intersects')
        whole=sh.covers(parts0[i],self.polys[j])
        allin=self.p[j[whole],:,:2]
        a=sh.intersection(self.polys[j[~whole]],parts0[i[~whole]])
        pieces=triangles2(a)
        xy,idx=xyz(np.vstack((allin,pieces)))
        xy=xy.astype(float)
        z=self.sample(xy,strict=False)
        if mode is not None:z=mode(xy,z)
        return np.column_stack([xy,z+offset]).astype('f'),idx
@lru_cache(None)
def ground9():
    src=np.load(TEMP9/'ground.npz')
    return TIN(src['v'],src['t'])
def height9(xy):
    return ground9().sample(np.asarray(xy,dtype=float).reshape(-1,2))
def area(v,t):
    return float(orient(v[t].astype(float)).sum()*.5)
def slopes(v,t):
    p=v[t].astype('d')
    a,b,c=p.transpose(1,0,2);n=np.cross(b-a,c-a)
    return n[:,2]*.5,np.linalg.norm(n[:,:2],axis=1)/np.maximum(1.e-10,n[:,2]),p.mean(1)
def pack(data,key,v,t):
    data[key]=v;data[key+'__tri']=t
    log('mesh',key,len(v),len(t),round(area(v,t),2))
if __name__=='__main__':
    g=ground9()
    sub=read_shapes('design')
    for k in ['ext','walk','add']:
        v,f=g.clip(sub[k],.055)
        print(k,len(v),len(f),area(v,f),sub[k].area)
