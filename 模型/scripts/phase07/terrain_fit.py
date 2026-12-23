"""Shared constrained terrain and civil TIN. Source DEM and P06 mesh stay immutable.
Run outside Blender, following profiles.py. Uses a weakly screened multiscale height field
with fixed breaklines at pads, treads and shore edges. All dimensions are metres.
"""
from civilplan import *
from profiles import rawheight
from scipy.ndimage import gaussian_filter, distance_transform_edt
import triangle as tr
import time
tic=time.time()
def tick(*args):print(round(time.time()-tic,2),*args,flush=True)
bounds=box(x0[0],y0[0],x0[-1],y0[-1])
X=np.arange(x0[0],x0[-1]+1.,1.)
Y=np.arange(y0[0],y0[-1]+1.,1.)
meshx,meshy=np.meshgrid(X,Y)
def near(x,y,g,r):
    a,b,c,d=g.bounds
    return np.flatnonzero((x>=a-r)&(x<=c+r)&(y>=b-r)&(y<=d+r))
def inside(x,y,g,eps=.001):
    idx=near(x,y,g,eps)
    m=g.buffer(eps,quad_segs=2) if eps else g;sh.prepare(m)
    return idx[sh.intersects_xy(m,x[idx],y[idx])]
def flight_z(f,y):
    cnt,n,land=f['count'],f['n'],f['landing']
    run=(f['y1']-f['y0']-(cnt-1)*land)/cnt
    rise=(f['z1']-f['z0'])/cnt
    dy=y-f['y0'];i=np.clip(np.floor(dy/(run+land)),0,cnt-1)
    fac=np.clip((dy-(run+land)*i)/run,0.,1.)
    # The fill never extends above the first nosing or a landing.
    return f['z0']+rise*(i+fac)-.105-.09*np.sin(np.pi*fac)
def road_grid(x,y):
    # Weight overlapping road cross-sections consistently, without averaging over parallel streets.
    q,h=np.zeros_like(x),np.zeros_like(x)
    for k,(l,w,t) in streets.items():
        idx=near(x,y,l,w*.5+3.2)
        pt=sh.points(x[idx],y[idx]);d=sh.distance(l,pt);ok=d<w*.5+3.2
        idx=idx[ok];d=d[ok]
        a=sh.line_locate_point(l,pt[ok]);p=P[str(k)]
        z=np.interp(a,p['s'],p['z'])
        wt=smoothstep((w*.5+2.25-d)/2.25)**2/(1.+.038*d*d)
        q[idx]+=wt;h[idx]+=wt*z
    ok=q>0.
    h[ok]/=q[ok]
    return h,q
def fit_road():
    z,w=road_grid(meshx.ravel(),meshy.ravel())
    z=z.reshape(meshx.shape);w=w.reshape(meshx.shape)
    # One smooth function at intersections and T junctions, also used for the road-edge vertices.
    support=np.clip(w*1.45,0,1.)
    h=np.divide(gaussian_filter(z*support,1.02),np.maximum(1.e-10,gaussian_filter(support,1.02)))
    g=gate.buffer(.04);h[sh.intersects_xy(g,meshx,meshy)]=0
    return h,support
road_h,road_w=fit_road()
tick('rasterised roads')
# The wall under the north stand is part of the existing grandstand, with steps above.
# Smoothly raise the backfill below it only.
allpads=platforms+additional
def levels(x,y,raster=False):
    fixed=np.full(x.shape,np.nan)
    for k,p,z in allpads:
        idx=inside(x,y,p,.007)
        if k=='D03':
            r=np.hypot(x[idx]+111.1,y[idx]+135.0)
            fixed[idx]=3.11+np.clip((r-141.72)*.409,0,3.5)
        elif k=='library':
            fixed[idx]=6.025
        else: fixed[idx]=z
    # A small retaining step between library wings occupies an existing stone skirt.
    for i,(g,level) in enumerate(zip(lakes,(-1.19,10.24))):
        idx=near(x,y,g,5.9)
        dist=osd(g,np.column_stack([x[idx],y[idx]]))
        sel=dist<=5.12
        idx=idx[sel];dist=dist[sel]
        v=np.interp(dist,[-14,-5.8,-1.,-.33,.03,.61,1.26,2.14,4.52,5.2],
            [-2.52 if not i else -1.38,-1.34,-.66,-.56,-.44,.18,.38,.545,.608,.65])
        if not i:
            r=np.hypot(x[idx]-338.,y[idx]+150.)
            v=np.maximum(v,np.interp(r,[0.,6.0,9.54,10.,11.,15.],[.42,.38,.12,-.11,-1.09,-2.58]))
        fixed[idx]=level+v
    # Protect the full width of the existing library entry concourse against a floating back edge.
    j=inside(x,y,portico,.004)
    fixed[j]=np.minimum(6.025,2.6+np.clip((y[j]+7.4)/3.55,0.,1.)*3.425)
    # Supporting ground under the gym's existing stair and dormitory portal.
    idx=inside(x,y,box(-137.4,47.2,-122.6,52.45))
    fixed[idx]=np.interp(y[idx],[47.2,49.84,52.45],[9.93,10.61,10.89])
    idx=inside(x,y,box(61.4,41.65,72.6,47.52))
    fixed[idx]=np.interp(y[idx],[41.65,47.52],[15.33,18.43])
    idx=inside(x,y,box(-233.,-104.2,-221.,-102.35))
    fixed[idx]=np.interp(y[idx],[-104.2,-102.35],[3.29,3.55])
    for f in flights:
        idx=inside(x,y,stair_poly(f),.005)
        fixed[idx]=flight_z(f,{'N':y,'W':-x,'E':x}[f['axis']][idx])
    # South fan and axial walk arrive flush at the existing art and stone pavement.
    jj=inside(x,y,fan)
    r=np.hypot(x[jj]-250.5,y[jj]+83.)
    fixed[jj]=3.43+(r-10.)*.109
    sh.prepare(asphalt)
    j=np.flatnonzero(sh.intersects_xy(asphalt,x,y))
    fixed[j]=bilinear(x[j],y[j],road_h,X,Y)
    return fixed
def make_height():
    x,y=meshx.ravel(),meshy.ravel()
    control=levels(x,y,True).reshape(meshx.shape)
    known=np.isfinite(control)
    # Blend out to the archived five-metre grid outside the solved area.
    prior=rawheight(meshx,meshy)
    old=bilinear(meshx,meshy)
    support=distance_transform_edt(~known)
    weight=smoothstep((support-26)/45)
    h0=prior*(1.-weight)+old*weight
    h0=road_h*.85*road_w+h0*(1.-.85*road_w)
    h0[known]=control[known]
    h=h0.copy()
    # Diffuse at multiple scales to prevent the slope spikes of hard-edged rectangle stamps.
    for sigma,steps in [(12,3),(6.,5),(3.,7),(1.55,10),(.81,12)]:
        stay=np.clip(sigma*sigma/(48**2)*1.32+.016*road_w+weight**2*.62,0,1)
        for j in range(steps):
            h=gaussian_filter(h,sigma,mode='nearest',truncate=2.65)*(1.-stay)+h0*stay
            h[known]=control[known]
        tick('fit',sigma)
    h=h*(1.-weight)+old*weight
    np.savez_compressed(D/'support.npz',h=h.astype('f4'),control=control.astype('f4'),rh=road_h.astype('f4'))
    return h
def curves_for_tin():
    # Insert all pavement outlines in a common noded PSLG before collecting free interior points.
    seg=[]
    for g,z in surfaces.values():
        seg.append(g.boundary)
    for k,p,z in allpads:
        if not p.is_empty:seg.append(tidy(p).boundary)
    for f in flights:
        seg.append(stair_poly(f).boundary)
        run=(f['y1']-f['y0']+f['landing'])/f['count']
        for j in range(1,f['count']):
            for d in [0.,-f['landing']]:
                y=f['y0']+run*j+d
                x=f['x'];w=f['width']/2+f['plinth']
                seg.append(af.rotate(path((x-w,y),(x+w,y)),{'N':0,'W':90,'E':-90}[f['axis']],origin=(0,0)))
    for g in lakes:
        for rad in (-1.0,-.32,.06,.69,1.30,2.1):
            seg.append(g.buffer(rad,quad_segs=3).boundary)
    for g in [portico,box(61.4,41.65,72.6,47.52),box(-137.4,47.2,-122.6,52.45),fan]:
        seg.append(g.boundary)
    net=sh.union_all(seg,grid_size=.04)
    lines=sh.get_parts(net)
    lines=sh.segmentize(lines,1.56)
    lines=np.append(lines,bounds.boundary.segmentize(5.0))
    pts,idx=sh.get_coordinates(lines,return_index=True)
    v,unique=np.unique(np.round(pts,6),axis=0,return_inverse=True)
    a=unique.ravel()
    seg=np.column_stack([a[:-1],a[1:]])[np.diff(idx)==0]
    seg=seg[seg[:,0]!=seg[:,1]]
    return v,seg
def build(h):
    v,seg=curves_for_tin()
    tick('breaklines',len(v),len(seg))
    # Leave the unworked horizon at the original grid spacing. Densify near campus controls.
    g=sh.union_all([asphalt,*[p for k,p,z in allpads],paths,*lakes]).buffer(20,quad_segs=4)
    sh.prepare(g)
    def grid(step):
        return np.array(np.meshgrid(np.arange(X[0],X[-1]+.001,step),np.arange(Y[0],Y[-1]+.001,step))).reshape(2,-1).T
    old=grid(5.);xy=grid(2.5)
    free=xy[sh.intersects_xy(g,*xy.T)]
    old=old[~sh.intersects_xy(g,*old.T)]
    mid=grid(1.25)
    sh.prepare(blocked)
    keep=sh.intersects_xy(blocked,*mid.T)&(((mid[:,0]*.8)%2!=0)|((mid[:,1]*.8)%2!=0))
    # Additional samples at both sides of the roads, stairs, curbs, backfill and the lake banks.
    hh=sh.union_all([paths,asphalt,stair_mask,curb,fan,portico,sites['D03'],*lakes])
    band=sh.union_all([hh.buffer(1.5,quad_segs=2),sh.union_all([p.boundary for k,p,z in allpads]).buffer(1.4,quad_segs=2)])
    sh.prepare(band)
    keep=((mid[:,0]*.8)%2!=0)|((mid[:,1]*.8)%2!=0)
    mid=mid[keep&sh.intersects_xy(band,*mid.T)]
    points=np.concatenate([free,old,mid])
    points=points[cKDTree(v).query(points)[0]>.49]
    # Disallow a free grid point just a few mm from a constraint.
    tree=sh.STRtree(sh.linestrings(v[seg]))
    rm=np.unique(tree.query(sh.points(points),predicate='dwithin',distance=.256)[0])
    points=np.delete(points,rm,axis=0)
    uv=np.concatenate([v,points])
    tick('constrained triangulation',len(uv))
    mesh=tr.triangulate(dict(vertices=uv,segments=seg),'pQ')
    xy=mesh['vertices'];tri=mesh['triangles'].astype(np.int32)
    tick('TIN',len(xy),len(tri))
    x,y=xy.T
    z=bilinear(x,y,h,X,Y)
    fixed=levels(x,y)
    hard=np.isfinite(fixed);z[hard]=fixed[hard]
    center=xy[tri].mean(axis=1)
    faces={};index=np.zeros(len(tri),dtype=np.int16)
    roadvertices=np.zeros(len(z),bool)
    for i,(k,(p,up)) in enumerate(surfaces.items(),1):
        ids=inside(*center.T,p,0.)
        ids=ids[index[ids]==0]; index[ids]=i
        faces[k]=ids
        if k.startswith('Env_Road_') and 'Curbs' not in k:
            roadvertices[tri[ids].ravel()]=True
    i=roadvertices
    z[i]=bilinear(x[i],y[i],road_h,X,Y)
    from relax import adjust
    z=adjust(xy,z,tri,faces,hard,road_h,X,Y)
    data={ter:np.column_stack([x,y,z]).astype('f4'),ter+'__tri':tri}
    for name,ids in faces.items():
        g,up=surfaces[name]
        v,inverse=np.unique(tri[ids],return_inverse=True)
        p=data[ter][v].copy();p[:,2]+=up
        data[name]=p;data[name+'__tri']=inverse.reshape(-1,3).astype(np.int32)
        if name.startswith('Env_Road_') and 'Curbs' not in name:
            data[name+'__RoadV']=road_attr(name,p[:,:2]).astype('f4')
    import os
    np.savez_compressed(D/'terrain-temp.npz',**data)
    os.replace(D/'terrain-temp.npz',D/'terrain.npz')
    dump(D/'flight_data.json',flights)
    dump(D/'surface_lifts.json',{k:u for k,(p,u) in surfaces.items()})
    tick('written')
    return data
def road_attr(name,xy):
    rv=np.full(len(xy),.5);gap=np.full(len(xy),np.inf)
    for k,(l,w,t) in streets.items():
        if t!=name.split('_')[-1]: continue
        j=near(*xy.T,l,w*.5+.1);pt=sh.points(xy[j]);dist=sh.distance(l,pt)
        sel=dist<gap[j];j=j[sel];gap[j]=dist[sel]
        s=sh.line_locate_point(l,pt[sel])
        q=sh.get_coordinates(sh.line_interpolate_point(l,s))
        d=sh.get_coordinates(sh.line_interpolate_point(l,np.minimum(l.length,s+.06)))-sh.get_coordinates(sh.line_interpolate_point(l,np.maximum(0.,s-.06)))
        dx,dy=(xy[j]-q).T;den=np.maximum(1e-6,np.linalg.norm(d,axis=1))
        rv[j]=np.clip(.5+(d[:,0]*dy-d[:,1]*dx)/(w*den),0.,1.)
    return rv
if __name__=='__main__':
    import sys
    h=make_height() if '--mesh-only' not in sys.argv else np.load(D/'support.npz')['h']
    build(h)
