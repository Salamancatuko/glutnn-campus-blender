"""Constrained native TIN fit. Road, sports, pond, and remote vertices are pinned.
Only the native vertices move. Independent finish meshes sample the same surface.
"""
from scheme8 import *
import scipy.sparse as sp
from scipy.sparse.linalg import factorized
from scipy.spatial import cKDTree
tr,tri,_=mesh(ter);xy=tr[:,:2].astype(float);z=tr[:,2].astype(float)
lookup=cKDTree(xy);n=len(z)
def xytri(points):
    x,y=points.T;face=approx(ter)._triangulation.get_trifinder()(x,y)
    assert face.min()>=0
    return bary(points,tri[face])
def bary(points,ids):
    a,b,c=xy[ids].transpose(1,0,2)
    u,v,w=b-a,c-a,points-a
    cross=lambda f,g:f[:,0]*g[:,1]-f[:,1]*g[:,0]
    det=cross(u,v)
    alpha=cross(w,v)/det;beta=cross(u,w)/det
    weights=np.clip(np.column_stack([1.-alpha-beta,alpha,beta]),0,1)
    return mat(ids,weights)
def mat(ids,weights):
    return sp.csr_matrix((weights.ravel(),(np.repeat(np.arange(len(ids)),ids.shape[1]),ids.ravel())),shape=(len(ids),n))
def cross(x,y):return x[:,0]*y[:,1]-x[:,1]*y[:,0]
def gradient(ids):
    p,q,r=xy[ids].transpose(1,0,2)
    det=cross(q-p,r-p)
    return mat(ids,np.stack([q[:,1]-r[:,1],r[:,1]-p[:,1],p[:,1]-q[:,1]],1)/det[:,None]),mat(ids,np.stack([r[:,0]-q[:,0],p[:,0]-r[:,0],q[:,0]-p[:,0]],1)/det[:,None]),np.abs(det)*.5
def inside(poly):
    lo,ly,hi,hy=poly.bounds;x,y=xy.T
    i=np.flatnonzero((x>=lo)&(x<=hi)&(y>=ly)&(y<=hy))
    return i[sh.intersects_xy(poly,x[i],y[i])]
def union(q):return sh.union_all(list(q))
def region(poly,buffer=.0):
    if buffer:poly=poly.buffer(buffer,join_style=2)
    poly=sh.segmentize(poly,max_segment_length=.34)
    return np.unique(np.vstack((sh.get_coordinates(poly),xy[inside(poly)])),axis=0)
def landings():
    for k,p,t,_,mode in pads:
        if mode=='deck':continue
        pts=region(p);yield k,pts,np.full(len(pts),t-.077),6.3
    for k,f in flights.items():
        if f['openbase']:continue
        a,b,u,w=f['y0'],f['y1'],f['x'],f['width']*.5+.02
        pts=region(stairbox(k,f,.02))
        Y=[a];Z=[f['z0']]
        for a,b,h,i,m in treads(k):Y.append(b);Z.append(h)
        yield k,pts,np.interp(-pts[:,0] if k=="B02a_W" else pts[:,1],Y,Z)-.11,4.25
    # A natural level approach to the curved training stair, open under the gallery.
    for p,h in [(box(391.9,-80.1,396.58,-75.32),3.802),(box(396.55,-120,405.03,-80.05),3.802),
       (box(404.63,-116.98,413.48,-112.45),3.802),
       (box(186.4,-48.91,193.9,-44.9),2.628),
       (box(144.9,-90.65,154.07,-89.19),2.872),
       (box(-232.,-118.03,-226.,-115.88),3.0),
       (box(439.,-178.15,441.65,-177.74),3.125)]:
        pts=region(p);yield 'approach',pts,np.full(len(pts),h),4.55
def oldstairs():
    for f in read(Q/'flight_data.json'):
        if f['name'] in ('Dorm9','Boya','Training_E'):continue
        a=f['y0'];b=f['y1'];w=f['width']*.5+.01
        r=(b-a-(f['count']-1)*f['landing'])/f['count'];h=(f['z1']-f['z0'])/f['count']
        for i in range(f['count']):
            y=a+i*(r+f['landing'])
            for j in range(f['n']):
                v=y+(j+1)*r/f['n']
                if i+1<f['count'] and j==f['n']-1:v+=f['landing']
                p=af.rotate(box(f['x']-w,y+j*r/f['n'],f['x']+w,v),{'N':0,'W':90,'E':-90}[f['axis']],origin=(0,0))
                yield f['name'],p,f['z0']+h*(i+(j+1)/f['n'])
def controls():
    out=list(oldstairs())
    for k,p,h,_,kind in pads:out.append((k,p,h))
    for k,f in flights.items():
        w=f['width']*.5
        for a,b,h,_,__ in treads(k):out.append((k,placed(k,box(f['x']-w,a,f['x']+w,b)),h))
    for k,x,y,w,d,ang,h in [('west',-252.13,49.83,32.10,60.,-.62,8.65),('east',-213.4,55.3,32.7,60.,-1.30,9.20),
        ('upper',-232.3,117.95,60.,57.4,.90,11.45),('tennis',17.872,209.693,68.25,34.65,37.68736,22.27),
        ('north',63.392,288.423,56.46,67.19,-8.88973,25.79)]:
        out.append((k,square(x,y,w,d,ang).buffer(.006),h+.06))
    out.append(('track',LineString([(-111.1,-136.2),(-111.1,-36.2)]).buffer(43.,quad_segs=24),3.125))
    return out
def overlay():
    rec=controls()
    ts=sh.polygons(xy[tri])
    i,j=sh.STRtree(ts).query([g for k,g,h in rec],predicate='intersects')
    pieces=sh.intersection(np.array([q[1] for q in rec])[i],ts[j])
    pts,ix=sh.get_coordinates(pieces,return_index=True)
    A=bary(pts,tri[j[ix]])
    target=np.array([h for k,g,h in rec])[i[ix]]
    return A,target,np.array([k for k,g,h in rec])[i[ix]],pts
def solve():
    lock=np.zeros(n,bool)
    for k in list(read(Q/'surface_lifts.json'))[:5]+['Env_Road_SidewalkCurbs']:
        dist,i=lookup.query(mesh(k)[0][:,:2]);assert dist.max()<.0005;lock[i]=True
    road=lock.copy()
    ctrl=list(landings())
    planned=union([w for _,w,_ in walks]+[p for k,p,z0,m,h in pads if h!='deck']+
          [stairbox(k,f) for k,f in flights.items() if not f['openbase']]+[sh.MultiPoint(t).convex_hull for _,t,_,_ in ctrl])
    foot=['P07_Footways','P07_Entry_Terraces','P07_Connections','P07_Xiuya_Walk','Env_Feimeng_Walkway','Env_Huizhi_Paths']
    hotall=[]
    for k in foot:
        ar,g,m=tfaces(k)
        v,t,_=mesh(k)
        bad=(g>.164)&(ar>1.e-5)
        if bad.any():hotall.extend(sh.polygons(v[t[bad],:2]))
    focus=union([planned,*hotall,*(p for k,p in aprons)]).buffer(4.,quad_segs=3)
    mask=np.zeros(n,bool);mask[inside(focus)]=True
    # Protect the terminal strip at each existing stair. Flight controls cover all treads.
    for f in read(Q/'flight_data.json'):
        if f['name'] in ('Dorm9','Boya','Training_E'):continue
        a,b,u,w=f['y0'],f['y1'],f['x'],f['width']/2
        prev=af.rotate(box(u-w-.01,a-.03,u+w+.01,b+.03),{'N':0,'E':-90,'W':90}[f['axis']],origin=(0,0))
        lock[inside(prev)]=True
    for water in read(Q/'site.json')['lakes']:lock[inside(Polygon(water).buffer(2.12))]=True
    mask&=~lock
    ts=tri[mask[tri].any(1)]
    a,b=ts[:,0],ts[:,1]
    edges=np.unique(np.sort(np.concatenate([ts[:,[0,1]],ts[:,[1,2]],ts[:,[2,0]]]),axis=1),axis=0)
    lengths=np.linalg.norm(xy[edges[:,0]]-xy[edges[:,1]],axis=1)
    sl=mat(edges,np.stack([np.ones(len(edges)),-np.ones(len(edges))],axis=1))
    reg=sp.diags(.37/np.sqrt(np.maximum(lengths,.025)))@sl[:,mask]
    idx=np.flatnonzero(mask)
    ctr=xy[ts].mean(1)
    # Include original road-side pedestrian triangles, excluding treads and elevated decks.
    feet=union([p for k,p,_ in walks]+[p for k,p,z0,_,kind in pads if kind=='pad'])
    spring=union([stairbox(k,f,.19) for k,f in flights.items() if not f['openbase']])
    feet=union([feet,*(p for k,p in aprons)])
    sh.prepare(feet)
    select=sh.intersects(feet,sh.polygons(xy[ts])) & ~sh.contains_xy(spring,ctr[:,0],ctr[:,1])
    Gx,Gy,area=gradient(ts[select])
    G=[Gx,Gy];groups=[(Gx,Gy,area)]
    for k in foot:
        p,t,_=mesh(k);V=p[:,:2].astype(float);a0=xytri(V);v=a0[:,mask]
        f=t[(v.getnnz(1)[t]>0).any(1)]
        if not len(f):continue
        x,y,u=V[f].transpose(1,0,2);det=cross(y-x,u-x)
        def df(vals):return sp.csr_matrix(((np.stack(vals,1)/det[:,None]).ravel(),(np.repeat(np.arange(len(f)),3),f.ravel())),shape=(len(f),len(p)))@a0
        groups.append((df([y[:,1]-u[:,1],u[:,1]-x[:,1],x[:,1]-y[:,1]]),df([u[:,0]-y[:,0],x[:,0]-u[:,0],y[:,0]-x[:,0]]),np.abs(det)/2))
    gx,gy,area=[sp.vstack(t).tocsr() if j<2 else np.concatenate(t) for j,t in enumerate(zip(*groups))]
    wt=np.sqrt(np.minimum(3.,np.maximum(area,.0004)))*4.1
    oldx=gx@z;oldy=gy@z
    sx=sp.diags(wt)@gx[:,mask];sy=sp.diags(wt)@gy[:,mask]
    fit=xytri(np.vstack([p for _,p,_,_ in ctrl]))
    desire=np.concatenate([v for _,p,v,_ in ctrl])-fit@z
    weight=np.concatenate([np.full(len(p),wt) for _,p,v,wt in ctrl])
    core=sp.diags(weight)@fit[:,mask]
    system=(core.T@core+reg.T@reg+sp.eye(len(idx))*.046+sx.T@sx+sy.T@sy).tocsc()
    solve=factorized(system);base=core.T@(desire*weight)
    diff=np.zeros(n);log('variables',len(idx),'controls',len(desire),'grades',len(area))
    for it in range(31):
        vx=oldx+gx@diff;vy=oldy+gy@diff
        frac=np.minimum(1,.124/np.maximum(np.hypot(vx,vy),1.e-9))
        diff[idx]=solve(base+sx.T@(wt*(vx*frac-oldx))+sy.T@(wt*(vy*frac-oldy)))
    new=z+diff
    # No ground protrusions: true triangle/footprint intersections, not just grid samples.
    A,T,labels,points=overlay()
    excess=A@new-T
    log('peak',excess.max(),labels[excess.argmax()],points[excess.argmax()])
    j=(excess>-.021)
    sub=A[j][:,mask];margin=A[j]@new-T[j]+.021
    for _ in range(35):
        active=margin>1.e-5
        if not np.any(active):break
        op=sub[active].tocoo();den=np.bincount(op.row,weights=op.data**2,minlength=op.shape[0])
        shift=margin[active]/np.maximum(den,.012)
        dz=np.zeros(len(idx))
        np.maximum.at(dz,op.col,op.data*shift[op.row])
        dz=np.minimum(.07,dz)
        new[idx]-=dz;margin-=sub@dz
    a=tr.copy();a[:,2]=new
    final=A@a[:,2]-T;I=final.argmax()
    log('contact',len(T),final[I],labels[I],points[I])
    if final[I]>-.008:log('at risk',np.unique(labels[final>-.008],return_counts=True))
    log('locked',road.sum(),np.max(abs(a[road,2]-z[road])),'delta',(new-z).min(),(new-z).max())
    assert np.array_equal(a[lock],tr[lock])
    allgeom={ter:a}
    for k in foot+['P07_Bays']:
        m=mesh(k)[0];b=m.copy()
        b[:,2]+=xytri(m[:,:2])@(a[:,2]-z)
        allgeom[k]=b
    np.savez_compressed(D/'grades.npz',**allgeom)
    save(D/'grade_review.json',dict(samples=len(T),old_peak=(A@z-T).max(),final_peak=final.max(),edited=int(np.count_nonzero(a[:,2]!=tr[:,2])),road_pinned=int(road.sum()),max_road_change=float(np.max(abs(a[road,2]-z[road]))),delta_range=[float((a[:,2]-z).min()),float((a[:,2]-z).max())],worst=labels[I],where=points[I],by_object={str(k):float(max(final[labels==k])) for k in np.unique(labels)}))
if __name__=='__main__':solve()
