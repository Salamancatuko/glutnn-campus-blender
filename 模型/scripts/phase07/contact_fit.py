"""Exact overlay of finish slabs and stair footprints with the final terrain triangles.
A linear height difference reaches its maximum at a vertex of the clipped polygon.
Project only offending heights down, pinning all wearing-course vertices.
"""
from measure import *
from scipy.spatial import cKDTree
src=np.load(D/'terrain.npz')
vertices=src[ter].astype(float);t=src[ter+'__tri'];xy=vertices[:,:2];z=vertices[:,2].copy()
before=z.copy()
samples=sampler(vertices,t)
lookup=cKDTree(xy)
lock=np.zeros(len(z),bool)
for k in list(cols)[:5]:
    sep,idx=lookup.query(src[k][:,:2])
    assert sep.max()<.00005
    lock[idx]=True
areas=[]
def add(k,p,h,clearance):areas.append((k,p,h,clearance))
for k,x,y,w,d,ang,h in [('west',-252.13,49.83,32.10,60.,-.62,8.65),('east',-213.4,55.3,32.7,60.,-1.30,9.20),
    ('upper',-232.3,117.95,60.,57.4,.90,11.45),('tennis',17.872,209.693,68.25,34.65,37.68736,22.27),
    ('north',63.392,288.423,56.46,67.19,-8.88973,25.79)]:
    add(k,rect(x,y,w,d,ang).buffer(.006),h+.06,.031)
add('track',oval,3.125,.017)
for f in flights:
    run=(f['y1']-f['y0']-(f['count']-1)*f['landing'])/f['count']
    dz=(f['z1']-f['z0'])/f['count']
    for i in range(f['count']):
        y=f['y0']+i*(run+f['landing']);w=f['width']*.5+.01
        for j in range(f['n']):
            a=y+j*run/f['n'];b=a+run/f['n']
            if j==f['n']-1 and i+1<f['count']:b+=f['landing']
            add(f['name'],af.rotate(box(f['x']-w,a,f['x']+w,b),{'N':0,'W':90,'E':-90}[f['axis']],origin=(0,0)),
                f['z0']+dz*(i+(j+1)/f['n']),.023)
for name,(x,y,y1,w,n) in zip(['D04_track','C05_link','C07_link'],read(D/'extra_steps.json')):
    ys=np.linspace(y,y1,401)
    level=np.maximum.accumulate(np.max([samples(np.full(401,x+side),ys) for side in [-.5*w,0,.5*w]],axis=0))
    edges=np.interp(np.linspace(level[0],level[-1],n+1),level,ys)
    edges[0]=y;edges[-1]=y1
    for i in range(n):
        add(name,box(x-w*.5,edges[i],x+w*.5,edges[i+1]),level[0]+(level[-1]-level[0])*(i+1)/n+.075,.02)
for i in range(9):
    add('D04_portal',box(-114.695,-194.19+i*3.23/9,-109.305,-194.19+(i+1)*3.23/9),-1.347+(i+1)*.16,.018)
ts=sh.polygons(xy[t])
tree=sh.STRtree(ts)
groups=[a[0] for a in areas]
ii,jj=tree.query([a[1] for a in areas],predicate='intersects')
pieces=sh.intersection(np.array([a[1] for a in areas])[ii],ts[jj])
pts,l=sh.get_coordinates(pieces,return_index=True)
idx=t[jj[l]]
x,y=pts.T
a,b,c=xy[idx].transpose(1,0,2)
u,v,w=b-a,c-a,pts-a
cross=lambda a,b:a[:,0]*b[:,1]-a[:,1]*b[:,0]
alpha=cross(w,v)/cross(u,v);beta=cross(u,w)/cross(u,v)
weights=np.clip(np.column_stack([1.-alpha-beta,alpha,beta]),0,1)
weights/=weights.sum(axis=1)[:,None]
limits=np.array([a[2] for a in areas])[ii[l]]
free=np.array([a[3] for a in areas])[ii[l]]
category=np.array(groups)[ii[l]]
error=lambda heights:np.sum(heights[idx]*weights,axis=1)-limits
initial=error(z)
want=initial+free
active=np.flatnonzero(want>0.)
# Weighted one-sided projections onto all offending planes. Monotonicity preserves earlier passes.
for j in active[np.argsort(-want[active])]:
    ids=idx[j];ww=weights[j];bad=z[ids]@ww-limits[j]+free[j]
    if bad<=0.:continue
    can=ww*(~lock[ids]);den=can@can
    if den<.01:continue
    z[ids]-=np.minimum(.7,can*(bad+.0007)/den)
assert np.all(z[lock]==before[lock])
last=error(z)
by={}
for k in sorted(set(groups)):
    sel=category==k
    by[k]=dict(peak_before_m=float(initial[sel].max()),peak_after_m=float(last[sel].max()),vertices=int(sel.sum()))
    if np.max(initial[sel])>0 or np.max(last[sel])>-.007:print(k,round(initial[sel].max(),3),round(last[sel].max(),4))
change=np.flatnonzero(before-z>1.e-6)
print('exact test',len(pts),len(areas),'n',len(change),'max drop',max(before-z),'peak',max(last),'bad',sum(last>.001))
report=dict(overlay_vertices=len(pts),controls=len(areas),individual=by,peak_after=float(max(last)),before_peak=float(max(initial)),edited=len(change),max_drop=float(max(before-z)),locked=int(lock.sum()),changed_locked=int(np.count_nonzero(z[lock]!=before[lock])))
dump(D/'contacts.json',report)
assert max(last)<.001 and np.max(before-z)<1.
out={}
vertices[:,2]=z
out[ter]=vertices.astype('f');out[ter+'__tri']=t
for k in surfaces:
    p=src[k].copy();dist,ind=lookup.query(p[:,:2]);assert max(dist)<.001
    p[:,2]+=(z-before)[ind].astype('f')
    out[k]=p;out[k+'__tri']=src[k+'__tri']
    if k+'__RoadV' in src:out[k+'__RoadV']=src[k+'__RoadV']
np.savez_compressed(D/'terrain_delivery.npz',**out)
dump(D/'contacts_delta.json',[dict(i=int(i),xyz=vertices[i],old=before[i]) for i in change])
