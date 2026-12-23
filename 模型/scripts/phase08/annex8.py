"""Second walking pass. Local TIN cuts for the command building, the east gate of the
west stand and the training court. Production input is the verified entrance checkpoint."""
from local8 import *
from grade8 import xy,tri,bary,lookup
from pave8 import clean,plus,flatten,triangles2,exact,tris,slope
from shapely import affinity as af
import scipy.sparse as sp
p4=np.load(D/'joins.npz');site=read(D/'joins.json')
out={};extra=[];props={};runs={};controls=[]
v0,t0=layer(ter)
local=(xy[:,0]>-175)&(xy[:,0]<-60)&(xy[:,1]>-224)&(xy[:,1]<-180)
ids=np.where(local[tri].any(1))[0]
tri_clip=tri[ids];faces=sh.polygons(xy[tri_clip]);index=sh.STRtree(faces)
def addmesh(k,p,t,mat='concrete_plaza',mode='new',drop=.32):
    assert np.isfinite(p).all() and (k+'__tri') not in out
    a,g,c=slope(p,t)
    props[k]=dict(mat=mat,mode=mode,drop=drop,area_m2=float(a.sum()),peak=float(max(g[a>.003],default=0)),over18=float(sum(a[g>.18])))
    out[k]=p;out[k+'__tri']=t
def add(k,g,z,mat='concrete_plaza',drop=.31,check=False):
    g=clean(g)
    if callable(z):h=z
    else:h=lambda x,y:x*0.+z
    p,t=flatten(exact(g),h)
    addmesh('P08_Floor_'+k,p,t,mat,drop=drop);extra.append(g)
    if check:
        for i in t:
            a,b,c=p[i].astype('d');n=np.cross(b-a,c-a)
            controls.append((k,Polygon(p[i,:2]),(a,n)))
def pad(k,g,z,depth=.46):
    add(k,g,z,drop=depth,check=True)
def flight(k,x,w,y0,y1,z0,z1,count,rest=0.,rails=True):
    run=(y1-y0-rest*(len(count)-1))/sum(count)
    rise=(z1-z0)/sum(count)
    assert .261<=run<=.57 and .1<rise<.18,(k,run,rise)
    runs[k]=dict(x=x,width=w,y0=y0,y1=y1,z0=z0,z1=z1,counts=count,rest=rest,rails=rails,rise=rise,run=run)
    y=y0;z=z0
    for j,r in enumerate(count):
        for i in range(r):
            z+=rise;controls.append((k,box(x-w/2-.16,y,x+w/2+.16,y+run),z));y+=run
        if j+1<len(count):
            controls.append((k,box(x-w/2-.16,y,x+w/2+.16,y+rest),z));y+=rest
    extra.append(box(x-w/2-.16,y0,x+w/2+.16,y1))
def edge(k,x,w,road,inner,z,south=True):
    # Intersect the oblique carriageway edge; the first margin at the stairs is perfectly level.
    xlo,xhi=x-w/2,x+w/2
    q=(box(xlo,inner-2.8,xhi,inner) if south else box(xlo,inner,xhi,inner+1.28)).difference(road)
    q=sh.segmentize(clean(q),.65)
    def zs(xx,yy):
        out=[]
        for u,v in zip(xx,yy):
            seg=road.intersection(LineString([(u,inner-4. if south else inner),(u,inner if south else inner+3.)]))
            vy=seg.bounds[3 if south else 1]
            t=(v-inner)/(vy-inner)
            edgez=float(g(u,vy))+.062
            out.append(z+(edgez-z)*np.clip(t,0.,1.))
        return np.array(out)
    pad(k,q,zs)
def command():
    for roadkey in ['Env_Road_Campus','Env_Road_Tertiary']:
        p,t=layer(roadkey);c=p[t].mean(1)
        idx=(abs(c[:,0]+110)<61)&(abs(c[:,1]+198)<21)
        road=clean(sh.union_all(sh.polygons(p[t[idx],:2])))
        if roadkey.endswith('Tertiary'):south=road
        else:north=road
    for label,x,w,z0,step in [('West',-141.5,4.32,-3.415,[6,6]),('East',-85.5,5.51,-3.50,[6,7])]:
        k='D04_'+label
        edge(k+'_toe',x,w+.32,south,-211.15,z0)
        flight(k,x,w,-211.15,-205.97,z0,-1.34,step,1.24)
        pad(k+'_porch',box(x-w/2-.24,-205.977,x+w/2+.24,-204.374),-1.34,.91)
        # These portals face the upper road and formerly sat behind a continuous retaining wall.
        ww=4.58 if label=='West' else 3.54
        right=x+ww/2;left=x-ww/2
        # Lower the terrain under the existing landing as well, preserving the original stone and doors.
        controls.append((k+'_northporch',box(x-(2.64 if label=='West' else 3.39),-193.84,x+(2.64 if label=='West' else 3.39),-192.34),-1.315))
        end=-191.565 if label=='West' else -191.595
        z1=-1.043 if label=='West' else -.931
        flight(k+'N',x,ww,-192.443,end,-1.315,z1,[2 if label=='West' else 3],0.,False)
        edge(k+'N_exit',x,ww+.26,north,end,z1,False)
def fit():
    # Resolve the maximum terrain overlap on exact triangle intersections. Keep every
    # original registered road and curb point, the central steps and all remote areas fixed.
    i,j=index.query([v for k,v,z in controls],predicate='intersects')
    pcs=sh.intersection(np.array([v for k,v,z in controls])[i],faces[j])
    pts,which=sh.get_coordinates(pcs,return_index=True)
    tv=tri_clip[j[which]];ctrl=i[which]
    A=bary(pts,tv);T=np.zeros(len(pts))
    for n0,(k,q,s) in enumerate(controls):
        l=ctrl==n0
        if isinstance(s,tuple):
            a,n=s;T[l]=a[2]-((pts[l]-a[:2])@n[:2])/n[2]
        else:T[l]=s
    pin=np.zeros(len(xy),bool)
    for k in list(read(Q/'surface_lifts.json'))[:5]+['Env_Road_SidewalkCurbs']:
        dist,ii=lookup.query(mesh(k)[0][:,:2]);assert dist.max()<.0005;pin[ii]=True
    near=((abs(xy[:,0]+141.5)<6)|(abs(xy[:,0]+85.5)<7))&(xy[:,1]>-214)&(xy[:,1]<-190)
    active=near&~pin
    a=A[:,active].tocsr();v=v0.copy();z=v[:,2].astype('d')
    before=A@z-T
    for _ in range(48):
        h=A@z-T+.027;idx=h>.000001
        if not idx.any():break
        sub=a[idx].tocoo();dd=np.bincount(sub.row,weights=sub.data**2,minlength=sum(idx))
        change=h[idx]/np.maximum(dd,.002)
        adjust=np.zeros(sum(active));np.maximum.at(adjust,sub.col,sub.data*change[sub.row])
        z[active]-=np.minimum(adjust,.052)
    v[:,2]=z
    excess=A@v[:,2]-T;worst=excess.argmax()
    log('D04 contact',len(excess),before.max(),excess[worst],controls[ctrl[worst]][0],pts[worst],float(min(v[:,2]-v0[:,2])),sum(v[:,2]!=v0[:,2]))
    assert excess[worst]<-.011 and np.array_equal(v[~active],v0[~active])
    out[ter]=v
    return dict(samples=len(excess),old_peak=float(before.max()),peak=float(excess.max()),max_cut=float(max(v0[:,2]-v[:,2])),
                pin=int(sum(pin)),moved=int(sum(v[:,2]!=v0[:,2])))
def more():
    # D02 west-stand lobby. The concrete lip of the track is at Z=3.125.
    add('D02_door',box(-160.83,-87.76,-154.085,-82.24),lambda x,y:3.211-(x+160.83)*.08/6.745)
    extra.append(box(-163.60,-87.9,-160.83,-82.1))
    # Extend the central approach between the two wings. Keep the historic sunken well
    # and the transverse upper structure. Shift the desire line clear of the 413 m pier.
    strip=Polygon([(436.49,-114.41),(441.21,-115.65),(447.02,-116.836),(447.,-112.56),(441.56,-111.51),(436.49,-110.68)])
    pad4=box(531.565,-95.65,537.2,-92.075)
    add('B04_portico',pad4,8.293,drop=.48)
    add('B03_arcade',box(423.98,-114.53,436.5,-110.59),4.015,drop=.63)
    add('B03_ramp',strip,lambda x,y:4.015-.202*np.clip((x-436.5)/10.5,0,1),drop=.53)
    add('B03_lightwell',box(411.56,-114.55,413.505,-110.55),lambda x,y:3.885+.13*(x-411.56)/1.945)
    # Trim the now-hidden path under the building, and the last metres under the B04 portal.
    cut=plus([strip,pad4,box(404.985,-118.,436.502,-110.),box(436.485,-117.4,446.995,-110.)])
    p=p4['P08_Floor_Walks'];t=p4['P08_Floor_Walks__tri'];shapes=sh.polygons(p[t,:2])
    idx=sh.intersects(shapes,cut)
    a=triangles2(np.concatenate([p[t[~idx],:2],*[tris(f) for f in sh.difference(shapes[idx],cut) if f.area>.00001]]))
    v,t=flatten(a,lambda x,y:g(x,y)+.074)
    addmesh('P08_Floor_Walks',v,t,mode='reuse',drop=.21)
def network():
    # Lead the lane from the west porter lodge to both the teaching-block approach and the axial sidewalk.
    from scheme8 import strip
    g0=plus([strip([(200.8,-206.1),(230.7,-206.10),(235.59,-208.9),(241.93,-208.9)],2.72),
             strip([(231.,-213.60),(231.,-212.71),(227.37,-211.48),(227.37,-205.8)],2.84)])
    # Side gates between the *backs* of the court bleachers. The two red stair aisles on each
    # side remain unchanged, and the links remain narrow only between the existing seat walls.
    g1=Polygon([(-268.10,49.573),(-272.02,49.61),(-273.61,48.93),(-280.2,49.0),(-280.2,51.23),(-273.52,51.15),(-272.03,50.465),(-268.1,50.429)])
    g2=Polygon([(-197.10,54.47),(-193.07,54.39),(-191.87,53.52),(-187.24,53.42),(-187.24,56.04),(-191.97,56.10),(-193.06,55.23),(-197.10,55.33)])
    # The lake connector, the clinic turn and the upper dormitory paving stopped just short.
    g3=box(385.8,-111.59,388.,-108.41)
    g4=box(-279.21,-107.48,-275.8,-104.52)
    g5=box(39.96,97.22,63.70,97.40)
    add('C13_widen',Polygon([(-192.69,173.16),(-177.94,173.16),(-177.94,175.),(-185.3,175.),(-185.3,173.99),(-192.69,173.99)]),17.205,drop=1.46)
    add('GymLink',box(-188.26,1.892,-181.73,1.975),7.823,drop=.44)
    add('D04_middle',box(-113.03,-205.025,-108.96,-204.45),lambda x,y:-1.423+(y+205.025)*.13)
    add('C01_turn',box(-220.807,-108.447,-219.52,-106.94),lambda x,y:3.347+(y+106.94)*.061)
    # Spread the terrace height transition back across the existing path and the closing strip.
    def adjust(p):
        x,y=p[:,:2].T
        a=np.clip(np.minimum(x-37.3,66.-x)/2.34,0.,1.)*np.clip((y-94.56)/.8,0.,1.)
        sel=(y>=94.56)&(y<=97.53)&(a>0)
        p[sel,2]+=np.maximum(0.,22.157-(97.4-np.minimum(y[sel],97.4))*.108-p[sel,2])*a[sel]
    old=p4['P07_Footways'].copy();adjust(old)
    addmesh('P07_Footways',old,p4['P07_Footways__tri'],mode='reuse',drop=.21)
    for k,patch in [('Gate_West',g0),('Court_West',g1),('Court_East',g2),('LakeEnd',g3),('ClinicEnd',g4),('C10Seam',g5)]:
        masks=[]
        r=patch.buffer(1.1);a,b,u,v=r.bounds
        def nearby(x):return (x[:,0]>a-6)&(x[:,0]<u+6)&(x[:,1]>b-6)&(x[:,1]<v+6)
        for label in ['P07_Footways','Env_Road_Campus','Env_Road_MainAxis','Env_Road_SidewalkCurbs','P08_Floor_Walks']:
            p,t=layer(label)
            if label in p4:p,t=p4[label],p4[label+'__tri']
            if label in out:p,t=out[label],out[label+'__tri']
            use=nearby(p)[t].any(1)
            if use.any():masks.extend(sh.polygons(p[t[use],:2]))
        area=clean(patch.difference(sh.union_all(masks)))
        ii=nearby(v0)[t0].any(1)
        ts=sh.polygons(v0[t0[ii],:2]);jj=sh.intersects(ts,area)
        clip=triangles2(np.concatenate([tris(p) for p in sh.intersection(ts[jj],area) if p.area>1.e-6]))
        p,t=flatten(clip,lambda x,y:g(x,y)+.074)
        if k=='C10Seam':
            adjust(p)
        if k=='Court_West':
            x=p[:,0];p[:,2]+=np.clip((x+271.8)/3.70,0,1)*(8.72-p[:,2])*.26
        if k=='Gate_West':
            # Match the upper edge of the existing sidewalk; the shoulder remains untouched.
            x=p[:,0];p[:,2]+=np.clip((x-239.53)/1.63,0.,1.)*.077
        addmesh('P08_Floor_'+k,p,t)
        extra.append(area)
def main():
    global g
    g=grid(v0,t0)
    command();report=fit();more();network()
    from courts8 import patches
    arcs=patches(sys.modules[__name__])
    # Edge review: keep the west pond tie-in above the crossing P07 approach by
    # 7 to 27 mm and finish against the first tread. The water mesh is untouched.
    name='P08_Floor_PondW'
    lip=p4[name].copy()
    lip[:,2]=np.interp(lip[:,0],[129.10,130.001],[16.600,16.482])
    addmesh(name,lip,p4[name+'__tri'],mode='reuse',drop=.34)
    # A single local high sample intersected the west rim of the training south apron.
    vv=out[ter];pt=(vv[:,0]==532.5)&(vv[:,1]==-143.75)
    assert sum(pt)==1 and abs(float(vv[pt,2][0])-8.520738)<.001
    vv[pt,2]=8.447
    hard=plus([sh.from_wkt(site['hardscape']),*extra])
    save(D/'annex.json',dict(geometry=props,hardscape=sh.to_wkt(hard,rounding_precision=5),flights=runs,ground=report,courts=arcs))
    np.savez_compressed(D/'annex.npz',**out)
    for k,r in props.items():
        if r['peak']>.181:log(k,r)
if __name__=='__main__':main()