"""North terrace mouths and two reference-led forecourt flares.
The road meshes remain intact. Reuse the P06 plaza finish above the arch roadway."""
from local8 import *
from grade8 import xy,tri,bary,lookup
from pave8 import clean,plus,flatten,triangles2,exact,tris,slope
def patches(site):
    out=site.out;g=site.g;addmesh=site.addmesh;p4=site.p4
    p,t=layer(ter)
    def surface(k):
        if k in out and k+'__tri'in out:return out[k],out[k+'__tri']
        if k in p4:return p4[k],p4[k+'__tri']
        return layer(k)
    def clip(key,bounds):
        p,t=surface(key);a,b,u,v=bounds;x,y=p[:,:2].T
        tt=t[((x>a-7)&(x<u+7)&(y>b-7)&(y<v+7))[t].any(1)]
        if not len(tt):return Polygon()
        aa,bb,cc=p[tt].astype('d').transpose(1,0,2)
        i=np.cross(bb-aa,cc-aa)[:,2]>1.e-8
        return clean(sh.union_all(sh.polygons(p[tt[i],:2])))
    def piece(label,poly,h,avoid,drop=.24):
        a,b,u,v=poly.bounds
        keep=[clip(k,poly.bounds) for k in avoid]
        geo=clean(poly.difference(plus(keep))) if avoid else clean(poly)
        # Overlay the native TIN; this preserves every slope break on the boundary.
        x,y=p[:,:2].T
        tt=t[((x>a-8)&(x<u+8)&(y>b-8)&(y<v+8))[t].any(1)]
        allts=sh.polygons(p[tt,:2])
        sel=allts[sh.intersects(allts,geo)]
        cuts=triangles2(np.concatenate([tris(q) for q in sh.intersection(sel,geo) if q.area>2.e-7]))
        vv,ii=flatten(cuts,h)
        addmesh('P08_Floor_'+label,vv,ii,drop=drop)
        site.extra.append(geo)
        return geo,vv,ii
    for k,x,y in [('A05',118.21,-176.8),('A06',120.79,-129.3)]:
        # Deep forecourt and short radiused transitions in front of the projecting stair.
        a=Polygon([(x-6.9,y-5.2),(x+6.9,y-5.2),(x+6.9,y-7.7),(x+12.8,y-7.7),
                   (x+12.8,y-12.44),(x+6.3,y-12.6),(x+2.37,y-15.73),(x-2.37,y-15.73),
                   (x-6.3,y-12.6),(x-13.05,y-12.55),(x-13.05,y-7.7),(x-6.9,y-7.7)])
        a=a.buffer(-.96,quad_segs=10).buffer(1.0,quad_segs=10)
        if k=='A05':
            # Reconnect the isolated paving stone near the cycle shed.
            a=a.union(box(108.96,-191.05,111.0,-188.55))
        piece(k+'_apron',a,lambda x,y:g(x,y)+.074,
            ['P08_Floor_A_Aprons','P08_Floor_Walks','P07_Footways','P07_Entry_Terraces','P07_Connections'])
    ys=np.array([-154.,-151.,-148.,-144.,-141.,-138.,-135.,-133.,-130.,-126.,-120.,-115.,-114.,-110.,-109.,-102.,-91.,-87.,-80.,-77.])
    # Trace the actual west and east road curbs; extend only to the inside of the bridge piers.
    road=clip('Env_Road_Campus',(475.,-157.,498.,-76.))
    bounds=[]
    for y in ys:
        ln=road.intersection(LineString([(478.,y),(496.,y)]))
        l,r=ln.bounds[0],ln.bounds[2]
        assert 4.8<r-l<5.95,(y,l,r)
        bounds.append([l,r])
    left,right=np.array(bounds).T
    center=(left+right)/2
    w=np.interp(ys,[-154.,-150.,-140.,-130.,-121.,-115.,-114.,-110.,-109.,-100.,-90.,-80.,-77.],
                   [0.,.58,.74,.88,1.13,1.14,.66,.66,1.14,1.04,.76,.65,0.])
    zone=Polygon(np.vstack((np.c_[left-w,ys],np.c_[right+w,ys][::-1])))
    def level(x,y):
        c=np.interp(y,ys,center)
        west=np.interp(y,ys,left)
        ref=g(np.maximum(x,west+.02),y)
        # Retain a level stone sill on the downhill side instead of draping down the embankment.
        lift=np.interp(y,[-154.,-152.,-79.,-77.],[.065,.084,.084,.065])
        return np.maximum(g(x,y)+lift,ref+lift-np.maximum(0,west-x)*.018)
    court,p0,t0=piece('TrainingCourt',zone,level,['P07_Footways','Env_Pad_Stairs'],.77)
    # Follow the outer edge of the marked running lane, preserving the asphalt and lane paint.
    a=np.radians(np.linspace(71.94,108.06,99))
    def ring(r):return np.c_[-111.1+r*np.cos(a),-135.+r*np.sin(a)]
    arc=Polygon(np.vstack([ring(137.18),ring(140.338)[::-1]]))
    track=Point(-111.1,-36.2).buffer(40.74,quad_segs=96)
    west=LineString([(-153.3,-13.32),(-153.44,-8.54),(-153.16,-4.24),(-152.35,-2.86)])
    east=LineString([(-77.23,-5.34),(-76.85,-3.43),(-74.63,-1.18),(-73.6,-.51)])
    q=arc.union(west.buffer(1.32,quad_segs=8)).union(east.buffer(1.24,quad_segs=8)).difference(track)
    def arc_z(x,y):
        s=np.maximum(0.,-3.56-y)
        w=np.where(x<-149,np.clip(s/7.88,0,1),np.where(x>-82,np.clip((-1.12-y+.36*(-75.6-x))/2.19,0,1)*np.clip((-x-71.98)/3.45,0,1),0.))
        return 3.16+w*(g(x,y)+.074-3.16)
    geo,p1,t1=piece('NorthArc',q,arc_z,['P07_Footways','P07_Connections'],.49)
    return localgrade(site,[(p1,t1),(p0,t0)])
def localgrade(site,items):
    # Re-check ground clearance on triangle intersections. Trim only the earth beside D03.
    pts=[];values=[];top=[]
    for p,t in items:
        a,b=p.min(0)[:2];u,v=p.max(0)[:2]
        x,y=xy.T
        ids=tri[((x>a-6)&(x<u+6)&(y>b-6)&(y<v+6))[tri].any(1)]
        fs=sh.polygons(xy[ids]);ix=sh.STRtree(fs)
        panels=sh.polygons(p[t,:2].astype('d'))
        i,j=ix.query(panels,predicate='intersects')
        qc,sub=sh.get_coordinates(sh.intersection(panels[i],fs[j]),return_index=True)
        A,B,C=p[t[i[sub]]].astype('d').transpose(1,0,2)
        n=np.cross(B-A,C-A)
        pts.append(qc);top.append(ids[j[sub]])
        values.append(A[:,2]-np.sum((qc-A[:,:2])*n[:,:2],1)/n[:,2])
    pts=np.concatenate(pts);T=np.concatenate(values);A=bary(pts,np.vstack(top))
    pin=np.zeros(len(xy),bool)
    for k in list(read(Q/'surface_lifts.json'))[:5]+['Env_Road_SidewalkCurbs']:
        d,i=lookup.query(mesh(k)[0][:,:2]);assert d.max()<.0005;pin[i]=True
    # Keep the approach elevation of the pre-existing paths at both ends.
    for k in ['P07_Connections','P07_Footways']:
        v,t=layer(k)
        d,i=lookup.query(v[:,:2]);pin[i[d<.05]]=True
    x,y=xy.T;active=(abs(x+111.1)<49)&(y>-12.5)&(y<9)&(~pin)
    a=A[:,active].tocsr();vv=site.out[ter];z=vv[:,2].astype('d');pre=z.copy()
    for _ in range(70):
        h=A@z-T+.023;idx=h>1.e-6
        if not idx.any():break
        sub=a[idx].tocoo();dd=np.bincount(sub.row,weights=sub.data**2,minlength=sum(idx))
        adjust=np.zeros(sum(active));np.maximum.at(adjust,sub.col,sub.data*(h[idx]/np.maximum(dd,.002))[sub.row])
        z[active]-=np.minimum(adjust,.057)
    vv[:,2]=z;excess=A@vv[:,2]-T;worst=excess.argmax()
    log('Arc and training court',len(T),max(A@pre-T),excess[worst],pts[worst],sum(z!=pre),max(pre-z))
    assert max(excess)<-.009 and np.array_equal(vv[~active,2],pre[~active])
    return dict(samples=len(T),old_peak=float(max(A@pre-T)),peak=float(max(excess)),moved=int(sum(z!=pre)),max_cut=float(max(pre-z)))
