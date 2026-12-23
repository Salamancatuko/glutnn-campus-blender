"""Local verge grading, pinned base and road boundaries.
Split edges locally. Leave existing vertex ordering, coordinates on protected
surfaces, and all off-site triangles untouched. Measurements use final meshes.
"""
from levels9 import *
import time
start=time.perf_counter()
def watch(note):log('timer',note,round(time.perf_counter()-start,2))
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from scipy.spatial import cKDTree
def inside(g,x):
    sh.prepare(g)
    return sh.intersects_xy(g,x[:,0],x[:,1])
d=read_shapes('design')
extra=d['ext'];walk=d['add'];works=uniongs([extra,walk,d['walkpatch'].difference(sidewalk)],.015)
core=uniongs([hard,no_pave,shapes['Env_Track_And_Pitch'] if 'Env_Track_And_Pitch' in shapes else stadium],.007)
special=merge([chunk(f,-f['landing'],frame(f)[-1]+f['landing'],f['width']+.56)for f in flights()])
bank=flights()[-1];bl=frame(bank)[-1]
def subdivide(v,faces,mask,maxlen):
    # Split a shared edge once. Its two neighbouring triangles always get the
    # same new ID. Use 1, 2 or 3 red/green steps as required by the local mask.
    ids=np.flatnonzero(inside(mask,np.mean(v[faces,:2],axis=1)))
    ee=np.vstack([faces[ids][:,[i,(i+1)%3]] for i in range(3)])
    ee=np.unique(np.sort(ee,1),axis=0)
    ee=ee[np.sum((v[ee[:,0],:2]-v[ee[:,1],:2])**2,1)>maxlen**2]
    if not len(ee):return v,faces
    n=len(v)
    mat=sp.csr_matrix((np.arange(n,n+len(ee),dtype='i'),(ee[:,0],ee[:,1])),shape=(n,n))
    mat=mat+mat.T
    mid=np.array(mat[faces.ravel(),np.roll(faces,-1,axis=1).ravel()]).reshape(-1,3)
    ct=(mid>0).sum(1);pieces=[faces[ct==0]]
    q=v[ee].mean(1);v=np.vstack([v,q])
    for k in (1,2,3):
        if not (ct==k).any():continue
        f=faces[ct==k];m=mid[ct==k]
        if k!=3:
            idx=np.argmax(m,1) if k==1 else (np.argmin(m,1)+1)%3
            m=np.take_along_axis(m,(idx[:,None]+np.arange(3))%3,axis=1)
            f=np.take_along_axis(f,(idx[:,None]+np.arange(3))%3,axis=1)
        a,b,c=f.T;e,h,i=m.T
        if k==1:tt=[(a,e,c),(e,b,c)]
        elif k==2:
            ac=np.sum((v[a,:2]-v[h,:2])**2,1)<np.sum((v[e,:2]-v[c,:2])**2,1)
            m1=np.where(ac,a,c);m2=np.where(ac,h,a)
            tt=[(e,b,h),(e,h,m1),(m2,np.where(ac,c,e),np.where(ac,a,c))]
        else:tt=[(a,e,i),(e,b,h),(i,h,c),(h,i,e)]
        pieces.extend([np.column_stack(t) for t in tt])
    return v,np.vstack(pieces).astype('i')
def generate():
    v=data[ter].astype(float);t=data[ter+'__tri'].astype('i')
    for z,w in [(2.7,1.50),(1.62,.89),(.61,.57)]:
        v,t=subdivide(v,t,works.buffer(z,quad_segs=3),w)
    for z,w in [(1.,.295),(.62,.166)]:
        v,t=subdivide(v,t,special.buffer(z),w)
    for r in [.086,.052]:
        v,t=subdivide(v,t,chunk(bank,-2.86,bl+2.85,3.13),r)
    v=v.astype('f').astype('d')
    a,b,c=v[t,:2].transpose(1,0,2)
    det=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(b[:,1]-a[:,1])
    log('local refinement',len(v),len(t),'bad',int((det<=0).sum()),'min area',float(det.min()/2))
    assert np.min(det)>0
    np.savez(TEMP9/'refined.npz',v=v,t=t)
    return v,t
def gradients(v,t):
    a,b,c=v[t,:2].transpose(1,0,2)
    det=(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(c[:,0]-a[:,0])*(b[:,1]-a[:,1])
    def op(vals):return sp.csr_matrix(((np.stack(vals,1)/det[:,None]).ravel(),(np.repeat(np.arange(len(t)),3),t.ravel())),shape=(len(t),len(v)))
    return op((b[:,1]-c[:,1],c[:,1]-a[:,1],a[:,1]-b[:,1])),op((c[:,0]-b[:,0],a[:,0]-c[:,0],b[:,0]-a[:,0])),det*.5
def solve(v,t):
    pts=v[:,:2];h=v[:,2].copy();n=len(v)
    candidate=inside(works.buffer(4.27,quad_segs=3),pts)
    active=candidate & ~inside(core.buffer(.023,quad_segs=3),pts)
    watch('protected')
    t0=t[active[t].any(1)]
    xy=pts[t0].mean(1)
    gx,gy,area=gradients(v,t0)
    # Variable-coefficient Dirichlet fit. Flatten across the walking strip and
    # allow the longitudinal grade to follow existing roadway control points.
    hardface=inside(works.buffer(.18,quad_segs=3),xy)
    margin=inside(works.buffer(.50,quad_segs=3),xy)
    near=inside(works.buffer(1.25,quad_segs=3),xy)
    pave=inside(works.buffer(.265,quad_segs=3),pts)
    track=inside(works.buffer(1.34,quad_segs=3),pts)
    watch('area classes')
    mass=np.bincount(t0.ravel(),np.repeat(area/3,3),minlength=n)
    w=np.where(hardface,61.,np.where(margin,6.4,np.where(near,2.2,1.30)))
    a=np.where(hardface,.018,np.where(margin,.22,np.where(near,.68,1.)))
    base=np.where(pave,.055,np.where(track,.245,.46))*mass
    weight=area*w
    ids=np.where(active)[0]
    anchor=base*h
    for f in flights():
        lib=f['key']=='Library'
        s,y=loc(f,pts)
        a0,u,vv,L=frame(f)
        land=f['landing']
        m=active&(s>=-land+.11)&(s<=L+land-.11)&(abs(y)<f['width']*.5+.13)
        lower=(s<0);upper=(s>L)
        target=landing_z(f,s)-.074
        # Bury the grade under the stair risers; provide flat end treads.
        target-=.132*np.clip(np.minimum(s,L-s)/.33,0,1)
        # Follow the actual tread envelope, including the long half landing.
        # Previous linear interpolation could pierce the back of a level tread.
        for lo,hi,top in plan(f):
            if hi>lo:
                m0=(s>=lo-.16)&(s<hi+.095)
                target[m0]=np.minimum(target[m0],top-.177)
        target=np.minimum(target, f['upper']-.242+np.clip((s-L-.045)/.27,0.,1.)*.17)
        if f['key'] in ['College','Xiuya']:
            # Intercept the full corner flare on the stair landings.
            m|=active&(s> -land+.27)&(s<L+land-.28)&(abs(y)<2.20)
        if f['key']=='C11':
            m|=active&(s>-.20)&(s<L+.24)&(abs(y)<1.19)
        if f['key']=='Median':
            m=active&inside(walk.buffer(.026),pts)&(s> -1.58)&(s<L+1.6)&((abs(y)<1.75)|(((s<.08)|(s>L-.08))&(abs(y)<3.3)))
        if lib:
            # The transverse ends turn through 90 degrees onto the two roads.
            # Pin the stair cut between both banks, but keep the side landings.
            m=active&inside(walk.buffer(.035),pts)&(s>=-2.88)&(s<=L+2.90)&(abs(y)<1.78)
            m&=((s<0)&(y> -1.39))|((s>L)&(y<1.33))|((s>=0)&(s<=L)&(abs(y)<1.17))
            m|=active&inside(chunk(f,-2.29,L+2.37,2.36),pts)
        strength=np.where((s>.145)&(s<L-.145),43000.,6800.) if not lib else np.full(n,680000.)
        base[m]+=strength[m]*mass[m]
        anchor[m]+=target[m]*strength[m]*mass[m]
        # Protect narrow ground outside the stair cheeks from averaging across the flight.
        iq=inside(chunk(f,-land-.39,L+land+.50,f['width']+.79),xy)
        weight[iq]=area[iq]*1.6
        a[iq]=.24
    link=read_shapes('tracks')['C11Corner']
    zone=inside(link.buffer(.145),pts)&active
    target=np.minimum(25.34,25.28+.014*(143.-pts[:,1]))
    target=np.minimum(target,25.236+np.clip((pts[:,0]-80.9)/3.85,0.,1.)*.118)
    target=np.where(pts[:,1]>140.,np.clip(25.28-.078*(pts[:,0]-93.05),24.91,25.41),target)
    base[zone]+=mass[zone]*3800.;anchor[zone]+=target[zone]*mass[zone]*3800.
    # Regularize the undisturbed slope around the limits of the intervention.
    mv=sp.diags(weight,format='csr')
    A=gx.T@mv@gx+gy.T@mv@gy+sp.diags(base)
    rhs=anchor+gx.T@(weight*a*(gx@h))+gy.T@(weight*a*(gy@h))
    b=rhs-A@h
    watch('system')
    delta=spsolve(A[ids][:,ids].tocsc(),b[ids],permc_spec='COLAMD')
    watch('solved')
    z=h.copy();z[ids]+=delta
    # Suppress isolated steep facets using reweighted Dirichlet energy. Keep
    # stair embankments out: they are supported by independent retaining cheeks.
    if '--polish' in sys.argv:
        free=~inside(special.buffer(.19),xy)
        adj=np.zeros(len(xy))
        for _ in range(7):
            s=np.hypot(gx@z,gy@z)
            ratio=np.where(hardface,.109,np.where(margin,.55,.75))
            adj=.66*adj+.34*np.where(free,np.minimum(32.,np.maximum(1,s/ratio)**2.35)-1.,0.)
            wt=sp.diags(adj*weight,format='csr')
            B=A+gx.T@wt@gx+gy.T@wt@gy
            z[ids]=h[ids]+spsolve(B[ids][:,ids].tocsc(),(rhs-B@h)[ids],permc_spec='COLAMD')
            watch('local easing')
    assert np.isfinite(z).all()
    change=z-h
    log('fit',len(ids),'active vertices',np.round(np.quantile(abs(delta),[.5,.9,.99,.999,1]),4),'volume',round(sum(abs(change)*mass),2))
    # Verify the common deck vertices and all registered slab supports.
    n0=len(data[ter]);assert np.max(abs(change[~active]))<1.e-8
    v[:,2]=z;v=v.astype('f')
    return v,dict(vertices=len(v),base=n0,faces=len(t),active=len(ids),changed_base=int((abs(change[:n0])>1.e-5).sum()),max_change=float(np.max(abs(change))),cut=float(-np.minimum(change,0)@mass),fill=float(np.maximum(change,0)@mass))
def summary(v,t):
    a,b,c=v[t].astype(float).transpose(1,0,2)
    n=np.cross(b-a,c-a);area=n[:,2]*.5
    s=np.hypot(n[:,0],n[:,1])/n[:,2]
    xy=(a[:,:2]+b[:,:2]+c[:,:2])/3.
    for label,g in [('walk',walk.difference(special.buffer(.3))),('corners',extra),('ground',works.buffer(2.5).difference(special.buffer(.4)))]:
        m=inside(g,xy)
        print(label,'m² over .15/.2/.3/.5/1.0',np.round([area[m&(s>q)].sum() for q in [.15,.2,.3,.5,1.]],2),'peak',round(s[m].max(),2))
        m&=s>(.15 if label!='ground' else .86)
        if m.any():
            p,i=np.unique((xy[m]/6.).round().astype(int),axis=0,return_inverse=True);n=np.bincount(i.ravel(),area[m])
            print('worst',np.column_stack([p*6,n]).round(2)[np.argsort(-n)[:8]].tolist())
def main():
    if '--cache' in sys.argv:
        src=np.load(TEMP9/'refined.npz')
        v,t=src['v'],src['t']
    else:v,t=generate()
    watch('refined')
    v,meta=solve(v,t)
    summary(v,t)
    watch('end')
    save(OUT/'grading.json',meta)
    np.savez(TEMP9/'ground.npz',v=v,t=t)
if __name__=='__main__':main()
