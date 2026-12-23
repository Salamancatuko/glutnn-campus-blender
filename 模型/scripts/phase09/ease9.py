"""Small constrained corrections to finished pavement elevations near corner flares.
Pin connected levels, retain tread heights and keep the wearing course above soil.
"""
from tin9 import *
from scipy.spatial import cKDTree
import osqp
import scipy.sparse as sp
from fit9 import gradients
from functools import lru_cache
@lru_cache(None)
def contact():
    a=read_shapes('design')
    return merge([a['roadway'],paving,stairs,a['walk'],bays,apron]).buffer(.03,quad_segs=3)
def relax(v,t):
    area,s,c=slopes(v,t)
    seed=(s>.147)&(area>2.e-6)
    if not np.any(seed):return v
    v=v.astype(float)
    sel=cKDTree(c[seed,:2]).query(v[:,:2])[0]<1.94
    faces=t[np.any(sel[t],1)]
    ids=np.unique(faces.ravel())
    pts=v[ids,:2];F=v[ids].copy()
    f=np.searchsorted(ids,faces)
    de=F[:,2].copy()
    z=height9(pts)
    lo,hi=z+.021,z+.179
    # Allow a few millimetres for alignment where we meet the old pavement.
    fix=inside(contact(),pts)
    lo[fix]=np.maximum(de[fix]-.006,lo[fix]);hi[fix]=np.minimum(de[fix]+.006,hi[fix])
    for fl in flights():
        s0,y=loc(fl,pts);L=frame(fl)[-1]
        act=(np.minimum(np.abs(s0),abs(s0-L))<.078)&(abs(y)<fl['width']*.5+.12)
        lo[act]=de[act];hi[act]=de[act]
    lo=np.minimum(lo,de);hi=np.maximum(hi,de)
    lo[~sel[ids]]=de[~sel[ids]];hi[~sel[ids]]=de[~sel[ids]]
    dx,dy,a=gradients(F,f)
    mass=np.bincount(f.ravel(),np.repeat(a/3.,3),minlength=len(ids))
    # Thin perimeter facets stay in the mesh. Limit stiffness in the
    # near-collinear constraints to keep the solver stable at metre scale.
    height=a*2/np.linalg.norm(pts[f]-pts[np.roll(f,1,1)],axis=2).max(1)
    slim=np.unique(f[height<.0015])
    lo[slim]=de[slim];hi[slim]=de[slim]
    cap=np.minimum(1.,height/.0017)
    W=a*cap*cap
    smooth=np.ones(len(f));z1=de.copy();n=len(ids)
    for it in range(4):
        slope=np.hypot(dx@z1,dy@z1)
        smooth=smooth*.34+np.minimum(16.,np.maximum(.004,(slope/.119)**2.21-.85))*.66
        M=sp.diags(W*smooth,format='csr')
        P=dx.T@M@dx+dy.T@M@dy
        # Solve for displacement, centred to avoid subtraction at z=25 m.
        b=P@de
        H=(P+sp.diags(4.6*mass+.0000001)).tocsc()
        problem=osqp.OSQP()
        problem.setup(P=sp.triu(H,format='csc'),q=b,A=sp.eye(n,format='csc'),l=lo-de,u=hi-de,
            verbose=False,eps_rel=1.e-6,eps_abs=1.8e-5,max_iter=3200,polishing=False)
        sol=problem.solve(raise_error=False)
        assert sol.x is not None and np.isfinite(sol.x).all()
        u=np.clip(de+sol.x,lo,hi)
        z1=.48*z1+.52*u if it else u
    # Suppress spikes on irregular perimeter cells. At a boundary where no
    # displacement is feasible retain the original shared profile.
    gz0=np.hypot(dx@de,dy@de)
    cap0=np.maximum(.185,gz0*1.001)
    delta=z1-de
    for _ in range(32):
        zz=de+delta
        g1=np.hypot(dx@zz,dy@zz)
        b=(g1>cap0+.001)
        if not b.any():break
        u=np.unique(f[b])
        delta[u]*=.58
    z1=de+delta
    v[ids,2]=z1
    log('face fit',len(ids),'max +/-mm',np.round([(z1-de).max()*1000,(z1-de).min()*1000],2),
        'soil cover mm',round(min(z1-z)*1000,2))
    return v.astype('f')
if __name__=='__main__':
    file=np.load(TEMP9/'pave9.npz')
    for k in file:
        if not k.startswith('P09_Walk_') or '__' in k:continue
        v=file[k];t=file[k+'__tri']
        a,s,c=slopes(v,t)
        v1=relax(v,t);_,s1,c1=slopes(v1,t)
        for q in [s,s1]:
            log(k,np.round([a[q>x].sum() for x in (.12,.15,.25,.5)],4),round(q.max(),3),np.round(c[q.argmax(),:2],2))