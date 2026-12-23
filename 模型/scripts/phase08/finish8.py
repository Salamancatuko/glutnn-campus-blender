from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from kit8 import *

def split_fans(v,idx):
    # Patches can share a single point at a kerb corner. Make each incident fan a
    # separate closed shell without moving any surface or changing face order.
    shares=Counter(tuple(sorted((a,b))) for tri in idx.tolist() for a,b in zip(tri,tri[1:]+tri[:1]))
    degree=Counter(a for edge,n in shares.items() if n==1 for a in edge)
    ids=list(range(len(v)));idx=idx.copy()
    for a,n in degree.items():
        if n==2:continue
        left=set(np.flatnonzero(np.any(idx==a,axis=1)).tolist())
        groups=[]
        while left:
            group=[left.pop()]
            for i in group:
                neigh=[j for j in left if len(set(idx[i]) & set(idx[j]))==2]
                group.extend(neigh);left.difference_update(neigh)
            groups.append(group)
        assert n==len(groups)*2
        for group in groups[1:]:
            idx[group]=np.where(idx[group]==a,len(ids),idx[group]);ids.append(a)
    return v[ids].copy(),idx
def edges():
    """Straight down, including along near-degenerate boundary triangles at TIN seams."""
    rec={}
    for name in ['A05_apron','A06_apron','C10Seam','ClinicEnd','Gate_West','TrainingCourt','Walks','NorthArc']:
        o=get('P08_Floor_'+name)
        mod=next(q for q in o.modifiers if q.type=='SOLIDIFY')
        depth=mod.thickness
        v,t=split_fans(coords(o),triangles(o));N=len(v)
        p=v.copy();p[:,2]-=depth
        count=Counter();edges={}
        for f in t.tolist():
            for a,b in zip(f,f[1:]+f[:1]):
                k=tuple(sorted([a,b]));count[k]+=1;edges[k]=(a,b)
        assert max(count.values())<=2
        side=[[a,a+N,b+N,b] for k,(a,b) in edges.items() if count[k]==1]
        o.modifiers.remove(mod);d=o.data;d.clear_geometry()
        d.from_pydata(np.vstack((v,p)).tolist(),[],t.tolist()+(t[:,::-1]+N).tolist()+side)
        d.update();assert not d.validate(verbose=False)
        assert np.array_equal(coords(o)[:N],v) and np.array_equal(triangles(o)[:len(t)],t)
        o['P08_drop']=float(depth)
        rec[o.name]=dict(top_vertices=N,top_faces=len(t),side_faces=len(side),drop=depth)
    save(D/'edge_fixes.json',rec)
def plaza():
    o=get('Env_Huizhi_Garden')
    v=coords(o);pre=v.copy();x,y,z=v.T
    r=np.hypot(x-250.5,y+83.)
    count=0
    for rad,was,new,n in [(14,3.998,4.047,15),(14,4.108,4.058,15),(19,4.543,4.675,15),(19,4.653,4.837,15),(22,4.87,4.844,17)]:
        mask=(abs(r-rad)<.01)&(abs(z-was)<.002)&(y<-60.)
        assert mask.sum()==n,(rad,was,mask.sum())
        if rad==19:
            x[mask]=250.5+(x[mask]-250.5)*(20.85/19.)
            y[mask]=-83.+(y[mask]+83.)*(20.85/19.)
        z[mask]=new;count+=n
    update(o,v)
    # Retain the existing circular plinth, add one low half-rise at its outer lip.
    b=BuildingBM()
    with b.wing(250.5,-49.,0,0):
        b.arc_tier(8.491,9.013,0,360,64,4.78,4.980,st)
        b.arc_tier(8.959,8.992,0,360,64,4.977,4.984,base)
    publish_mesh(b,'P08_Stair_Square')
    log('square apron',count,np.max(abs(v[:,2]-pre[:,2])))
def run():
    plaza();edges();C.view_layer.update()
