"""Lightweight street-view tree proxies. Cluster original leaf locations with
a fixed seed. Keep the decimated trunk plus twigs fitted to each tree.
Leaves and bark use the existing packed materials. No new images or shaders."""
from paths9 import *
from scipy.spatial import cKDTree
from scipy.cluster.vq import kmeans2
def unit(a):
    return a/np.maximum(1e-9,np.linalg.norm(a,axis=-1,keepdims=True))
def build(key):
    seed=17321+(key=='Copse')
    rng=np.random.default_rng(seed)
    src=np.load(TEMP9/('source_preview_'+key+'.npz'))
    xyz=src['v'];bounds=(xyz.min(0),xyz.max(0))
    pts=xyz[src['t'][src['idx']==1]]
    weight=np.linalg.norm(np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0]),axis=1).astype(float)
    sample=pts[rng.choice(len(pts),size=22000,p=weight/weight.sum())].mean(1).astype(float)
    trunk=src['core'].astype(float)
    trunk[:,2]=np.maximum(0.,trunk[:,2])
    vert=trunk.tolist();faces=src['tri'].tolist()
    tex=[1]*len(faces)
    uv=src['uv'].tolist()
    def tri(idx,mat,u=None):
        faces.append(list(idx));tex.append(mat);uv.append(u if u is not None else [[0.,0.]]*3)
    def branch(a,b):
        w=unit(b-a)
        ref=np.eye(3)[np.argmin(abs(w))]
        ea=unit(np.cross(w,ref));eb=np.cross(w,ea)
        begin=len(vert)
        for d,r in [(a-.038*w,.046),(b,.017)]:
            for angle in np.arange(3)*2.*np.pi/3:
                vert.append((d+r*(ea*np.cos(angle)+eb*np.sin(angle))).tolist())
        for i in range(3):
            j=(i+1)%3
            tri([begin+i,begin+j,begin+3+j],0)
            tri([begin+i,begin+3+j,begin+3+i],0)
    count=35 if key=='Canopy' else 31
    cl,g=kmeans2(sample,count,iter=13,minit='++',seed=seed)
    # Attach outer tufts to nearby trunk forks or a nearer tuft.
    done=trunk.copy()
    unplaced=list(range(len(cl)))
    while unplaced:
        d,ix=cKDTree(done).query(cl[unplaced])
        i=d.argmin();x=cl[unplaced.pop(i)];anchor=done[ix[i]]
        if d[i]>.32:branch(anchor,x)
        done=np.vstack([done,x])
    # Preserve the seeded distribution of card widths. The first six
    # random samples of each tuft are reserved for the initial alignment.
    total=252 if key=='Canopy' else 318
    clusters,_=kmeans2(sample[::3],total,iter=6,minit='++',seed=seed+43)
    for center in clusters:
        root=cl[np.argmin(np.linalg.norm(cl-center,axis=1))]
        d=unit(center-root)
        rng.standard_normal(6)
        w=(rng.uniform(.90,1.38) if key=='Canopy' else rng.uniform(.79,1.19))*.54
        high=w*1.87
        b=unit(d+rng.normal(0,.26,3))
        a=unit(np.cross(b,rng.normal(size=3)))
        center=.70*center+.30*(root+.365*b*high)
        k=len(vert)
        plate=np.array([center+a*w*s+b*high*t for s,t in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]])
        vert.extend(np.clip(plate,*bounds).tolist())
        # Left group of leaf sprays on tree_small_02. Slot 3 of the trial
        # layout is remapped to slot 2 during import to avoid unused slots.
        A=[.001,.014];B=[.409,.014];C=[.409,.987];D=[.001,.987]
        tri([k,k+1,k+2],3,[A,B,C]);tri([k,k+2,k+3],3,[A,C,D])
    v=np.array(vert,'f');f=np.array(faces,'i');t=np.array(tex,'i')
    assert np.isfinite(v).all()
    area=np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)
    assert area.min()>1.e-9
    log(key,len(v),len(f),np.bincount(t))
    np.savez(TEMP9/('street_'+key+'.npz'),v=v,f=f,t=t,uv=np.array(uv,'f'))
if __name__=='__main__':
    for k in ('Canopy','Copse'):build(k)
